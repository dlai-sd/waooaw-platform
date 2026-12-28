# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11: top-up earmark, reversal and recognition by period; G-30 Reading B)
# Constitutional basis: C-059, C-088, C-089
"""The cap entries of a top-up lot, by period (G-30, Reading B, accepted by the Founder 28 Dec 2026).

A reservation funded by a top-up lot earmarks the cap share of the reserved units in the period of its `reserved_at` (source TOP_UP_EARMARK). When the units are consumed
or the reservation is released, the same period gets a reversing entry for exactly that earmark, and the consumed units are recognised, with their permanent cap increment, in
the period of settlement (source TOP_UP_RECOGNITION). Nothing is counted twice: the earmark is reversed in the period that holds it and the increment is written once, by event.

The safeguards the Founder attached are enforced here, not assumed:
- settlement, recognition and reversal are written in one transaction (the caller's), under the period locks, so no reader sees the earmark gone and the recognition not yet written;
- the recognition is written before the reversal, and the whole step is refused (HELD_EXPOSURE or GATED_CROSS_PERIOD, nothing written) when the reservation period's cap, after the reversal, would no longer
  cover its incurred costs and unresolved exposure. The earmark then stays until that is resolved by the existing governed rules; this module never lifts a ceiling and never writes
  a cost off;
- refunds and termination use the lot's own rules (`close_out`, `partial_refund`) and the existing REFUND entry; this module adds nothing to them.
No percentage is a literal here: `period_cost_cap.share_paise` is the one place the 40 percent (and so the 60 percent margin) lives."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from meter.capacity_state import Lot
from meter.period_cost_cap import CapEntry, period_cap_paise, period_exposure_split, record_entry, share_paise

# HELD_EXPOSURE: the reservation period still carries unresolved exposure that a settlement, a late settlement or an authorised resolution may clear, so a retry is meaningful.
# GATED_CROSS_PERIOD: incurred cost (not unresolved exposure) would lose its cover when the earmark moves to another period; no approved rule says who covers it, so the
# transition stays held for the Founder (G-31). Both leave the earmark, the lot and every ceiling exactly as they were.
Outcome = Literal["APPLIED", "REPLAY", "HELD_EXPOSURE", "GATED_CROSS_PERIOD", "NO_EARMARK"]


@dataclass(frozen=True)
class SettleResult:
    """The outcome of one settlement step and, for Option C, the part of the earmark the reservation period keeps (accounted apart from recognised revenue)."""

    outcome: Outcome
    retained_paise: int = 0


@dataclass(frozen=True)
class Plan:
    reversal: int  # taken out of the reservation period (positive amount)
    recognition: int  # cap increment written in the settlement period
    retained: int  # earmark left in the reservation period


def plan_same_period(earmark: int, held: int, incurred: int, unresolved: int, increment: int) -> Plan | Outcome:
    """Reservation and settlement in one period: the earmark is reversed in full and the increment recognised, so the period total is unchanged; it must still cover its cost."""
    if held - earmark + increment < incurred + unresolved:
        return "GATED_CROSS_PERIOD" if held - earmark + increment < incurred else "HELD_EXPOSURE"
    return Plan(earmark, increment, 0)


def plan_cross_period(earmark: int, held: int, incurred: int, unresolved: int, increment: int) -> Plan | Outcome:
    """Option C (G-31.2, ratified): reverse in the reservation period only what keeps it covered; what it keeps is recognised there as retained earmark and is deducted from the
    increment recognised in the settlement period, so the work's total cap is the authorised increment once. The unused part of the earmark is never recognised, so it is always
    released; if keeping the period covered would need more than the authorised increment, nothing is written and the step stays held."""
    need = incurred + unresolved
    allowed = max(held - need, 0)
    if allowed >= earmark:
        return Plan(earmark, increment, 0)
    release_at_least = max(earmark - increment, 0)
    if allowed < release_at_least:
        return "GATED_CROSS_PERIOD" if held - release_at_least < incurred else "HELD_EXPOSURE"
    return Plan(allowed, increment - (earmark - allowed), earmark - allowed)


@dataclass(frozen=True)
class Period:
    start: datetime
    end: datetime


def earmark_event(reservation_id: object) -> str:
    return f"topup-earmark:{reservation_id}"


def reversal_event(reservation_id: object) -> str:
    return f"topup-earmark-reversal:{reservation_id}"


def recognition_event(settlement_event_id: str) -> str:
    return f"topup-recognition:{settlement_event_id}"


async def _lock(session: AsyncSession, tenant_id: object, relationship_id: object, *periods: Period) -> None:
    """The period locks the reserve decision takes, in start order so two settlements cannot wait on each other."""
    for period in sorted({item.start: item for item in periods}.values(), key=lambda item: item.start):
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"period-cost-cap:{tenant_id}:{relationship_id}:{period.start.isoformat()}"},
        )


async def write_earmark(
    session: AsyncSession,
    tenant_id: object,
    relationship_id: object,
    reservation_id: object,
    period: Period,
    lot: Lot,
    reserved_units: int,
) -> bool:
    """Earmark the cap share of the reserved units in the reservation's period. A replay writes nothing."""
    if reserved_units <= 0:
        raise ValueError("an earmark needs reserved units")
    await _lock(session, tenant_id, relationship_id, period)
    entry = CapEntry(
        earmark_event(reservation_id),
        period.start,
        period.end,
        lot.earmark_paise(lot.consumed_units + reserved_units) - lot.earmark_paise(lot.consumed_units),
        "TOP_UP_EARMARK",
    )
    return await record_entry(session, tenant_id, relationship_id, entry)


async def _earmark_paise(session: AsyncSession, tenant_id: object, reservation_id: object) -> int | None:
    row = (
        await session.execute(
            text(
                "SELECT cap_increment_paise FROM business.relationship_period_cost_cap_entries WHERE event_id=:event AND tenant_id=:tenant"
            ),
            {"event": earmark_event(reservation_id), "tenant": str(tenant_id)},
        )
    ).scalar_one_or_none()
    return None if row is None else int(row)


async def settle_earmark(
    session: AsyncSession,
    tenant_id: object,
    relationship_id: object,
    reservation_id: object,
    reserved_period: Period,
    settled_period: Period,
    lot: Lot,
    settlement_event_id: str,
    consumed_units: int,
) -> SettleResult:
    """Reverse the reservation's earmark in its own period and recognise what was consumed in the settlement period, as one step.

    The lot is applied once by event, so a replay recognises nothing and writes nothing. `consumed_units` of 0 is a release: the earmark is reversed and nothing is
    recognised. The caller has already moved the reservation out of its unresolved state, in the same transaction, so its exposure is no longer counted against the earmark."""
    await _lock(session, tenant_id, relationship_id, reserved_period, settled_period)
    earmark = await _earmark_paise(session, tenant_id, reservation_id)
    if earmark is None:
        return SettleResult("NO_EARMARK")
    already = (
        await session.execute(
            text("SELECT 1 FROM business.relationship_period_cost_cap_entries WHERE event_id=:event"),
            {"event": reversal_event(reservation_id)},
        )
    ).scalar_one_or_none()
    if already is not None:
        return SettleResult("REPLAY")
    increment = (
        share_paise(lot.recognised_paise(lot.consumed_units + consumed_units) - lot.recognised_paise(lot.consumed_units))
        if consumed_units
        else 0
    )
    held = await period_cap_paise(session, tenant_id, relationship_id, reserved_period.start)
    incurred, unresolved = await period_exposure_split(
        session, tenant_id, relationship_id, reserved_period.start, reserved_period.end
    )
    if reserved_period.start == settled_period.start:
        plan = plan_same_period(earmark, held, incurred, unresolved, increment)
    else:
        plan = plan_cross_period(earmark, held, incurred, unresolved, increment)
    if isinstance(plan, str):
        return SettleResult(plan)
    if consumed_units:
        lot.consume(settlement_event_id, consumed_units)
        await record_entry(
            session,
            tenant_id,
            relationship_id,
            CapEntry(
                recognition_event(settlement_event_id),
                settled_period.start,
                settled_period.end,
                plan.recognition,
                "TOP_UP_RECOGNITION",
            ),
        )
    await record_entry(
        session,
        tenant_id,
        relationship_id,
        CapEntry(reversal_event(reservation_id), reserved_period.start, reserved_period.end, -plan.reversal, "TOP_UP_EARMARK"),
    )
    return SettleResult("APPLIED", plan.retained)


__all__ = [
    "Outcome",
    "Period",
    "Plan",
    "SettleResult",
    "earmark_event",
    "plan_cross_period",
    "plan_same_period",
    "recognition_event",
    "reversal_event",
    "settle_earmark",
    "write_earmark",
]

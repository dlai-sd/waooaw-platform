# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11: reserve and settle callers for top-up funded reservations)
# Constitutional basis: C-034, C-059, C-089
"""The reserve, settle and release callers of the top-up cap (see top_up_cap), inside the allowance service's own transactions.

Nothing here converts a component's units into a lot's units: the caller states how many lot units a reservation earmarks and how many a settlement consumed, because no approved
rule defines the conversion (G-31). A funded settlement without that statement is refused, not guessed.

A step that cannot complete is recorded, never dropped and never forced. HELD_EXPOSURE is retried whenever exposure of the relationship resolves (a settlement, a late settlement, an
authorised resolution) by repeating exactly the held step. GATED_CROSS_PERIOD is the accounting conflict no approved rule resolves; it is raised as a critical operational log record
and stays held for the Founder. The cost of the work stays against WAOOAW in both cases: nothing is charged to the customer, no exposure is released and no ceiling is lifted."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from meter.capacity_state import Lot
from meter.top_up_cap import Outcome, Period, settle_earmark, write_earmark
from payment.topup_lot_store import TopUpLotStore

logger = logging.getLogger(__name__)

LOT_UNAVAILABLE = "ALLOWANCE_TOP_UP_UNAVAILABLE"
CONSUMPTION_REQUIRED = "ALLOWANCE_TOP_UP_CONSUMPTION_REQUIRED"
_PENDING = ("HELD_EXPOSURE", "GATED_CROSS_PERIOD")


@dataclass(frozen=True)
class TopUpFunding:
    """The funded part of a reservation: which lot. A lot unit is a weighted WORK_CAPACITY unit, identical to the component's unit, so the reservation's own maximum units are what
    is earmarked and the settlement's actual units are what is consumed; no conversion exists (G-31.1, ratified)."""

    lot_id: UUID


class TopUpFundingError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


async def _cap_period(session: AsyncSession, tenant_id: object, relationship_id: object, at: datetime) -> Period | None:
    row = (
        (
            await session.execute(
                text(
                    """SELECT period_start, period_end FROM business.relationship_period_cost_cap_entries
                       WHERE tenant_id=:tenant AND relationship_id=:relationship AND :at >= period_start AND :at < period_end
                       GROUP BY period_start, period_end ORDER BY period_start DESC LIMIT 1"""
                ),
                {"tenant": str(tenant_id), "relationship": str(relationship_id), "at": at},
            )
        )
        .mappings()
        .one_or_none()
    )
    return None if row is None else Period(row["period_start"], row["period_end"])


async def _open_earmarked_units(session: AsyncSession, lot_id: UUID) -> int:
    """Units of the lot earmarked by reservations whose step has not yet completed."""
    return int(
        (
            await session.execute(
                text(
                    """SELECT COALESCE(SUM(f.reserved_units), 0) FROM business.offering_reservation_topup_funding f
                       WHERE f.lot_id=:lot AND NOT EXISTS (
                           SELECT 1 FROM business.offering_topup_cap_steps s
                           WHERE s.reservation_id=f.reservation_id AND s.outcome IN ('APPLIED', 'REPLAY'))"""
                ),
                {"lot": str(lot_id)},
            )
        ).scalar_one()
    )


async def fund_reservation(
    session: AsyncSession,
    tenant_id: UUID,
    relationship_id: UUID,
    reservation_id: UUID,
    funding: TopUpFunding,
    reserved_units: int,
    now: datetime,
) -> None:
    """Earmark the funded units in the reservation's period, in the reserve transaction. Refused when the lot is not the relationship's, is closed, or has fewer units left than
    the units already consumed, refunded and earmarked leave; a period with no cap is refused, never unlimited."""
    lots = await TopUpLotStore(session).load(tenant_id, relationship_id)
    lot = lots.get(str(funding.lot_id))
    period = await _cap_period(session, tenant_id, relationship_id, now)
    if lot is None or lot.closed or period is None or reserved_units <= 0:
        raise TopUpFundingError(LOT_UNAVAILABLE)
    free = lot.units - lot.consumed_units - lot.refunded_units - await _open_earmarked_units(session, funding.lot_id)
    if reserved_units > free:
        raise TopUpFundingError(LOT_UNAVAILABLE)
    await session.execute(
        text(
            """INSERT INTO business.offering_reservation_topup_funding
               (reservation_id,tenant_id,relationship_id,lot_id,reserved_units,reserved_period_start,reserved_period_end)
               VALUES (:reservation,:tenant,:relationship,:lot,:units,:start,:end) ON CONFLICT (reservation_id) DO NOTHING"""
        ),
        {
            "reservation": str(reservation_id),
            "tenant": str(tenant_id),
            "relationship": str(relationship_id),
            "lot": str(funding.lot_id),
            "units": reserved_units,
            "start": period.start,
            "end": period.end,
        },
    )
    await write_earmark(session, tenant_id, relationship_id, reservation_id, period, lot, reserved_units)


async def _funding(session: AsyncSession, reservation_id: UUID):  # noqa: ANN202
    return (
        (
            await session.execute(
                text("SELECT * FROM business.offering_reservation_topup_funding WHERE reservation_id=:reservation"),
                {"reservation": str(reservation_id)},
            )
        )
        .mappings()
        .one_or_none()
    )


async def has_funding(session: AsyncSession, reservation_id: UUID) -> bool:
    return await _funding(session, reservation_id) is not None


async def settle_funded(
    session: AsyncSession,
    reservation_id: UUID,
    settlement_event_id: str,
    consumed_units: int,
    now: datetime,
) -> Outcome | None:
    """Reverse the earmark and recognise the consumption, in the settlement (or release) transaction. None when the reservation was not funded by a lot. A held or gated step is
    recorded with what it would apply, and is retried by `retry_pending`."""
    funding = await _funding(session, reservation_id)
    if funding is None:
        return None
    # the lot funds at most what was earmarked; an overrun beyond it is not the lot's and stays a platform-borne cost
    consumed_units = max(0, min(consumed_units, int(funding["reserved_units"])))
    period = await _cap_period(session, funding["tenant_id"], funding["relationship_id"], now)
    if period is None:
        raise TopUpFundingError(LOT_UNAVAILABLE)
    return await _attempt(session, funding, settlement_event_id, consumed_units, period)


async def _attempt(session: AsyncSession, funding, settlement_event_id: str, consumed_units: int, settled: Period) -> Outcome:  # noqa: ANN001
    tenant_id, relationship_id, reservation_id = (
        funding["tenant_id"],
        funding["relationship_id"],
        UUID(str(funding["reservation_id"])),
    )
    store = TopUpLotStore(session)
    lot: Lot = (await store.load(tenant_id, relationship_id))[str(funding["lot_id"])]
    reserved = Period(funding["reserved_period_start"], funding["reserved_period_end"])
    result = await settle_earmark(
        session, tenant_id, relationship_id, reservation_id, reserved, settled, lot, settlement_event_id, consumed_units
    )
    outcome = result.outcome
    if outcome == "APPLIED" and consumed_units:
        await store.consume(UUID(str(funding["lot_id"])), settlement_event_id, consumed_units)
    attempt = int(
        (
            await session.execute(
                text(
                    "SELECT COALESCE(MAX(attempt), 0) + 1 FROM business.offering_topup_cap_steps WHERE reservation_id=:reservation"
                ),
                {"reservation": str(reservation_id)},
            )
        ).scalar_one()
    )
    await session.execute(
        text(
            """INSERT INTO business.offering_topup_cap_steps
               (reservation_id,attempt,outcome,settlement_event_id,consumed_units,settled_period_start,settled_period_end,retained_paise)
               VALUES (:reservation,:attempt,:outcome,:event,:units,:start,:end,:retained)"""
        ),
        {
            "reservation": str(reservation_id),
            "attempt": attempt,
            "outcome": outcome,
            "retained": result.retained_paise,
            "event": settlement_event_id,
            "units": consumed_units,
            "start": settled.start,
            "end": settled.end,
        },
    )
    if outcome == "GATED_CROSS_PERIOD":
        logger.critical(
            "TOPUP_CROSS_PERIOD_COVERAGE_GATED tenant=%s relationship=%s reservation=%s: incurred cost would lose its cover; held for Founder resolution (G-31)",
            tenant_id,
            relationship_id,
            reservation_id,
        )
    elif outcome == "HELD_EXPOSURE":
        logger.warning(
            "TOPUP_EXPOSURE_HELD tenant=%s relationship=%s reservation=%s: unresolved exposure; retried when it resolves",
            tenant_id,
            relationship_id,
            reservation_id,
        )
    return outcome


async def retry_pending(session: AsyncSession, tenant_id: UUID, relationship_id: UUID) -> list[Outcome]:
    """Repeat each pending step exactly as it was recorded: HELD_EXPOSURE steps, because exposure may have resolved, and GATED_CROSS_PERIOD steps, because the Founder's
    resolution (or a later cap entry) may have changed the cover. A step the rules still do not allow stays held and records one more attempt; nothing is forced."""
    pending = (
        (
            await session.execute(
                text(
                    """SELECT f.*, s.settlement_event_id AS step_event, s.consumed_units AS step_units,
                              s.settled_period_start AS step_start, s.settled_period_end AS step_end
                       FROM business.offering_reservation_topup_funding f
                       JOIN LATERAL (SELECT * FROM business.offering_topup_cap_steps WHERE reservation_id=f.reservation_id ORDER BY attempt DESC LIMIT 1) s ON TRUE
                       WHERE f.tenant_id=:tenant AND f.relationship_id=:relationship AND s.outcome IN ('HELD_EXPOSURE','GATED_CROSS_PERIOD')
                       ORDER BY f.created_at"""
                ),
                {"tenant": str(tenant_id), "relationship": str(relationship_id)},
            )
        )
        .mappings()
        .all()
    )
    return [
        await _attempt(session, row, row["step_event"], int(row["step_units"]), Period(row["step_start"], row["step_end"]))
        for row in pending
    ]


__all__ = [
    "CONSUMPTION_REQUIRED",
    "LOT_UNAVAILABLE",
    "TopUpFunding",
    "TopUpFundingError",
    "fund_reservation",
    "has_funding",
    "retry_pending",
    "settle_funded",
]

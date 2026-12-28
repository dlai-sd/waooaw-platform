# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11: the period cost cap and its writers), WC229-R028, WC229-R030
# Constitutional basis: C-059, C-088, C-089
"""The period cost cap of one relationship, and the only code that writes it (financial-state specification sections 3 and 4, ADR-066 Addendum 1).

The cap is the 40 percent of GST-exclusive revenue that attributes to the period, as append-only entries the reserve statement sums (see allowance_service).
Entries are integer paise and carry an event id, so a replayed payment, consumption or refund changes nothing. No percentage is a literal here: the share is
`capacity_state.CAP_NUMERATOR` over `CAP_DENOMINATOR`, the one place the specification's 40 percent lives, which the I-2 margin record (60 percent) fixes.

What this module does not know is which period a captured payment belongs to: that attribution (P6.1) is the caller's, and a caller that cannot name the period
writes nothing, so a missing period leaves the cap unset and the reserve refuses rather than spending against a cap that was never established."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from meter.capacity_state import CAP_DENOMINATOR, CAP_NUMERATOR, Lot, gst_split_paise

CapSource = Literal["SUBSCRIPTION_PERIOD", "TOP_UP_RECOGNITION", "TOP_UP_EARMARK", "REFUND"]


@dataclass(frozen=True)
class CapEntry:
    event_id: str
    period_start: datetime
    period_end: datetime
    cap_increment_paise: int
    source: CapSource


def share_paise(net_paise: int) -> int:
    """The cap share of a net amount, floored: a refund of the same net amount reverses it exactly."""
    return net_paise * CAP_NUMERATOR // CAP_DENOMINATOR


def subscription_entry(
    event_id: str, period_start: datetime, period_end: datetime, gross_paid_paise: int, rate_basis_points: int
) -> CapEntry:
    """A subscription period's cap: the share of the period's net revenue, which the period owns whole (period attribution)."""
    if gross_paid_paise <= 0 or period_end <= period_start:
        raise ValueError("a period cap needs a positive payment and a period that ends after it starts")
    net, _gst = gst_split_paise(gross_paid_paise, rate_basis_points)
    return CapEntry(event_id, period_start, period_end, share_paise(net), "SUBSCRIPTION_PERIOD")


def top_up_recognition_entry(
    event_id: str, period_start: datetime, period_end: datetime, lot: Lot, consumed_units: int
) -> CapEntry:
    """The cap increment of consuming `consumed_units` of a top-up lot in the period. The lot applies the event once; a replay returns a zero entry."""
    increment = lot.consume(event_id, consumed_units)
    return CapEntry(event_id, period_start, period_end, share_paise(increment), "TOP_UP_RECOGNITION")


def refund_entry(event_id: str, period_start: datetime, period_end: datetime, refunded_net_paise: int) -> CapEntry:
    """A refund lowers the cap by the share of the net amount refunded (refund principal reduces revenue once); never below what was granted for it."""
    if refunded_net_paise < 0:
        raise ValueError("a refund amount cannot be negative")
    return CapEntry(event_id, period_start, period_end, -share_paise(refunded_net_paise), "REFUND")


async def sync_period_cap(
    session: AsyncSession,
    tenant_id: object,
    relationship_id: object,
    period_start: datetime,
    period_end: datetime,
    gross_fee_paise: int,
    refunded_gross_paise: int,
    rate_basis_points: int,
) -> bool:
    """Make the period's cap entries sum to the share of its net revenue after refunds (P6.1 attribution: a captured payment belongs to the period it opened,
    which `business.relationship_periods` records with its fee and refunds). Convergent and replay-safe: the entry id names the step and the target total, so the same state
    writes nothing twice, a changed state writes exactly the difference, and a total reached again after a refund is written again. A positive difference is SUBSCRIPTION_PERIOD, a negative one REFUND. Returns True
    when an entry was written."""
    net, _gst = gst_split_paise(max(gross_fee_paise - refunded_gross_paise, 0), rate_basis_points)
    desired = share_paise(net)
    existing = (
        await session.execute(
            text(
                """SELECT COALESCE(SUM(cap_increment_paise), 0) FROM business.relationship_period_cost_cap_entries
                   WHERE tenant_id=:tenant AND relationship_id=:relationship AND period_start=:start"""
            ),
            {"tenant": str(tenant_id), "relationship": str(relationship_id), "start": period_start},
        )
    ).scalar_one()
    written = (
        await session.execute(
            text(
                """SELECT COUNT(*) FROM business.relationship_period_cost_cap_entries
                   WHERE tenant_id=:tenant AND relationship_id=:relationship AND period_start=:start"""
            ),
            {"tenant": str(tenant_id), "relationship": str(relationship_id), "start": period_start},
        )
    ).scalar_one()
    difference = desired - int(existing)
    if difference == 0:
        return False
    entry = CapEntry(
        # the id names the step (how many entries came before it) and the target total: a replay of the same step is a no-op at the database, while a target
        # reached again after a refund is a new step and is written, so the cap converges every time
        f"period-sync:{tenant_id}:{relationship_id}:{period_start.isoformat()}:{int(written)}:{desired}",
        period_start,
        period_end,
        difference,
        "SUBSCRIPTION_PERIOD" if difference > 0 else "REFUND",
    )
    return await record_entry(session, tenant_id, relationship_id, entry)


async def record_entry(session: AsyncSession, tenant_id: object, relationship_id: object, entry: CapEntry) -> bool:
    """Append one entry; False when the event was already recorded (a replay). Nothing is changed or deleted."""
    inserted = await session.execute(
        text(
            """INSERT INTO business.relationship_period_cost_cap_entries
               (event_id,tenant_id,relationship_id,period_start,period_end,cap_increment_paise,source)
               VALUES (:event,:tenant,:relationship,:start,:end,:increment,:source)
               ON CONFLICT (event_id) DO NOTHING"""
        ),
        {
            "event": entry.event_id,
            "tenant": str(tenant_id),
            "relationship": str(relationship_id),
            "start": entry.period_start,
            "end": entry.period_end,
            "increment": entry.cap_increment_paise,
            "source": entry.source,
        },
    )
    return bool(inserted.rowcount)


async def period_cap_paise(session: AsyncSession, tenant_id: object, relationship_id: object, period_start: datetime) -> int:
    """The sum of the period's append-only cap entries (0 when it has none)."""
    return int(
        (
            await session.execute(
                text(
                    """SELECT COALESCE(SUM(cap_increment_paise), 0) FROM business.relationship_period_cost_cap_entries
                       WHERE tenant_id=:tenant AND relationship_id=:relationship AND period_start=:start"""
                ),
                {"tenant": str(tenant_id), "relationship": str(relationship_id), "start": period_start},
            )
        ).scalar_one()
    )


async def period_exposure_split(
    session: AsyncSession, tenant_id: object, relationship_id: object, period_start: datetime, period_end: datetime
) -> tuple[int, int]:
    """(incurred, unresolved) cost of the period. Incurred is the actual of a settled reservation and the known actual of a late-settled expired one; unresolved is the maximum of a
    reserved one and of an expired one whose outcome is not yet established (ADR-066 Addendum 1 point 12). Unresolved exposure can still resolve; incurred cost cannot go away."""
    row = (
        (
            await session.execute(
                text(
                    """SELECT COALESCE(SUM(CASE
                                  WHEN r.state='SETTLED' THEN r.actual_raw_paise
                                  WHEN r.state='EXPIRED' AND late.actual_raw_paise IS NOT NULL THEN late.actual_raw_paise
                                  ELSE 0 END), 0) AS incurred,
                              COALESCE(SUM(CASE
                                  WHEN r.state='RESERVED' THEN r.reserved_raw_paise
                                  WHEN r.state='EXPIRED' AND late.actual_raw_paise IS NULL AND resolved.reservation_id IS NULL THEN r.reserved_raw_paise
                                  ELSE 0 END), 0) AS unresolved
                       FROM business.offering_component_reservations r
                       LEFT JOIN business.offering_late_settlements late ON late.reservation_id = r.reservation_id
                       LEFT JOIN business.offering_exposure_resolutions resolved ON resolved.reservation_id = r.reservation_id
                       WHERE r.tenant_id=:tenant AND r.relationship_id=:relationship
                         AND r.reserved_at >= :start AND r.reserved_at < :end"""
                ),
                {"tenant": str(tenant_id), "relationship": str(relationship_id), "start": period_start, "end": period_end},
            )
        )
        .mappings()
        .one()
    )
    shared = (
        await session.execute(
            text(
                """SELECT COALESCE(SUM(a.share_paise), 0) FROM business.shared_cost_allocations a
                   JOIN business.shared_cost_events e ON e.event_id = a.event_id
                   WHERE a.tenant_id=:tenant AND a.relationship_id=:relationship
                     AND e.period_start IS NOT NULL AND e.period_start >= :start AND e.period_start < :end"""
            ),
            {"tenant": str(tenant_id), "relationship": str(relationship_id), "start": period_start, "end": period_end},
        )
    ).scalar_one()
    # a cost shared with other relationships, attributed to this one by its recorded share, is incurred in the period its event belongs to (specification section 6)
    return int(row["incurred"]) + int(shared), int(row["unresolved"])


async def period_exposure_paise(
    session: AsyncSession, tenant_id: object, relationship_id: object, period_start: datetime, period_end: datetime
) -> int:
    """Cost exposure of the period, incurred plus unresolved: the one figure the reserve decision and the top-up settlement both use."""
    incurred, unresolved = await period_exposure_split(session, tenant_id, relationship_id, period_start, period_end)
    return incurred + unresolved

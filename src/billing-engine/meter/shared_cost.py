# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R028 (P6.1: a shared cost counts once)
# Constitutional basis: C-059, C-088, C-089
"""A cost shared by several relationships (infrastructure, a provider commitment) is attributed exactly once: one event, its total apportioned across the relationships that
used it so the shares add up to the total to the paisa, each relationship's share recorded once. Replaying the event changes nothing and a different total for the same event
is refused. The apportionment is by stated weights (never guessed), largest remainder, ties broken by the relationship id, so the same inputs always give the same shares.
Where the weights come from (usage, equal split) is the caller's stated basis, recorded with the shares."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class SharedCostError(ValueError):
    """A shared cost that cannot be apportioned or recorded."""


def apportion(total_paise: int, weights: Mapping[UUID, int]) -> dict[UUID, int]:
    """Shares that add up to `total_paise` exactly, in proportion to the positive integer weights; deterministic."""
    if total_paise < 0:
        raise SharedCostError("SHARED_COST_NEGATIVE")
    if not weights or any(weight <= 0 for weight in weights.values()):
        raise SharedCostError("SHARED_COST_WEIGHTS_INVALID")
    weight_total = sum(weights.values())
    shares = {key: total_paise * weight // weight_total for key, weight in weights.items()}
    remainder = total_paise - sum(shares.values())
    by_fraction = sorted(weights, key=lambda key: (-(total_paise * weights[key] % weight_total), str(key)))
    for key in by_fraction[:remainder]:
        shares[key] += 1
    return shares


async def record_shared_cost(
    session: AsyncSession,
    *,
    event_id: str,
    total_paise: int,
    basis: str,
    shares: Mapping[UUID, tuple[UUID, int]],
    period_start: datetime | None = None,
    period_end: datetime | None = None,
) -> bool:
    """Record the event and every share in one transaction scope; `shares` maps a relationship to (tenant, share). False when the event was already recorded with the same
    total (a replay); a different total for the same event is refused. The shares must add up to the total."""
    if (
        not event_id
        or not basis.strip()
        or (period_start is None) != (period_end is None)
        or (period_start and period_end and period_end <= period_start)
    ):
        raise SharedCostError("SHARED_COST_EVENT_INVALID")
    if sum(share for _tenant, share in shares.values()) != total_paise:
        raise SharedCostError("SHARED_COST_SHARES_DO_NOT_ADD_UP")
    inserted = await session.execute(
        text(
            """INSERT INTO business.shared_cost_events (event_id, total_paise, basis, period_start, period_end)
               VALUES (:event, :total, :basis, :start, :end) ON CONFLICT (event_id) DO NOTHING"""
        ),
        {"event": event_id, "total": total_paise, "basis": basis.strip(), "start": period_start, "end": period_end},
    )
    if not inserted.rowcount:
        recorded = (
            await session.execute(
                text("SELECT total_paise FROM business.shared_cost_events WHERE event_id = :event"), {"event": event_id}
            )
        ).scalar_one()
        if int(recorded) != total_paise:
            raise SharedCostError("SHARED_COST_EVENT_CONFLICT")
        return False
    for relationship, (tenant, share) in shares.items():
        await session.execute(
            text(
                """INSERT INTO business.shared_cost_allocations (event_id, tenant_id, relationship_id, share_paise)
                   VALUES (:event, :tenant, :relationship, :share)"""
            ),
            {"event": event_id, "tenant": str(tenant), "relationship": str(relationship), "share": share},
        )
    return True


async def attribute_by_usage(
    session: AsyncSession, *, event_id: str, total_paise: int, period_start: datetime, period_end: datetime
) -> bool:
    """Attribute a shared cost to the relationships that used the platform in the period, in proportion to the raw cost each one actually incurred there (the platform cost ledger,
    which is recorded once per settled reservation). The basis is stated and recorded with the shares. A period in which nothing was incurred has no users to bear it, so nothing is
    attributed and the cost stays with the platform: it is never spread over relationships that did not use anything and never charged to a customer."""
    rows = (
        await session.execute(
            text(
                """SELECT tenant_id, relationship_id, SUM(raw_cost_inr_paise) AS raw
                   FROM institutional.platform_cost_ledger
                   WHERE relationship_id IS NOT NULL AND recorded_at >= :start AND recorded_at < :end
                   GROUP BY tenant_id, relationship_id HAVING SUM(raw_cost_inr_paise) > 0"""
            ),
            {"start": period_start, "end": period_end},
        )
    ).all()
    if not rows:
        return False
    weights = {UUID(str(relationship)): int(raw) for _tenant, relationship, raw in rows}
    tenants = {UUID(str(relationship)): UUID(str(tenant)) for tenant, relationship, _raw in rows}
    shares = apportion(total_paise, weights)
    return await record_shared_cost(
        session,
        event_id=event_id,
        total_paise=total_paise,
        basis=f"usage:raw-cost:{period_start.date().isoformat()}:{period_end.date().isoformat()}",
        shares={relationship: (tenants[relationship], share) for relationship, share in shares.items()},
        period_start=period_start,
        period_end=period_end,
    )

# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R007 (the processing cost the platform bears on a refund is recorded)
# Constitutional basis: C-034, C-038, C-059, C-088
"""The record of what a refund costs the platform to process.

One row per refund adjustment, written once. Where the amount comes from (a provider statement or a configured rate) is the finance decision of the counsel-gated credit
mechanism, so the caller supplies the amount and its source; this module neither chooses nor estimates it. It never changes what the customer is refunded, issues no tax
document and takes nothing from any allowance."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class RefundProcessingCostError(ValueError):
    """A refund processing cost that cannot be recorded (a negative amount or no source)."""


async def record_refund_processing_cost(
    session: AsyncSession,
    *,
    adjustment_id: UUID,
    tenant_id: UUID,
    relationship_id: UUID,
    cost_paise: int,
    cost_source: str,
) -> bool:
    """Record the cost once for the refund adjustment; False when it was already recorded (a replay). The first recorded amount stands."""
    if cost_paise < 0:
        raise RefundProcessingCostError("REFUND_PROCESSING_COST_NEGATIVE")
    if not cost_source or not cost_source.strip():
        raise RefundProcessingCostError("REFUND_PROCESSING_COST_SOURCE_REQUIRED")
    inserted = await session.execute(
        text(
            """INSERT INTO business.refund_processing_costs (adjustment_id, tenant_id, relationship_id, cost_paise, cost_source)
               VALUES (:adjustment, :tenant, :relationship, :cost, :source)
               ON CONFLICT (adjustment_id) DO NOTHING"""
        ),
        {
            "adjustment": str(adjustment_id),
            "tenant": str(tenant_id),
            "relationship": str(relationship_id),
            "cost": cost_paise,
            "source": cost_source.strip(),
        },
    )
    return bool(inserted.rowcount)


async def refund_processing_cost_paise(session: AsyncSession, adjustment_id: UUID) -> int | None:
    """The recorded cost of one refund, or None when none was recorded (unknown is not zero)."""
    row = (
        await session.execute(
            text("SELECT cost_paise FROM business.refund_processing_costs WHERE adjustment_id = :adjustment"),
            {"adjustment": str(adjustment_id)},
        )
    ).first()
    return None if row is None else int(row[0])

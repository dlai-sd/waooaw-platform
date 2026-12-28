# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R028 (P6.1: the allowance-grant path)
# Constitutional basis: C-059, C-088, C-089
"""The grant of a period's allowance: one allocation row per thread-backed package component, written when the period opens.

Until now the reserve path read `business.offering_component_allocations` but nothing in the application wrote it outside the demo seeds, so a real period had nothing to
reserve against. This writes the grant from the package the customer bought, and only that: the granted units are the package quantity of the component (the same figure the
component period opens with), never more, never changed afterwards by cost handling. It grants nothing when the relationship has no active commercial authority (the allocation
needs one) or the component is not a priced thread of the catalogue, and a replay writes nothing. It is off unless OFFERING_ALLOCATION_GRANT_ENABLED is on."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.types import TIMESTAMP

from markup.package_models import PackageBody
from meter.component_units import initial_quantity
from wallet.entity_models import as_utc

_TS = TIMESTAMP(timezone=True)


async def grant_allocations(
    session: AsyncSession,
    tenant_id: UUID,
    relationship_id: UUID,
    package: PackageBody,
    period_start: datetime,
    period_end: datetime,
) -> int:
    """Write the period's allocations from the package; returns how many were new."""
    written = 0
    statement = text(
        """INSERT INTO business.offering_component_allocations
           (allocation_id, tenant_id, relationship_id, component_id, period_start, period_end, granted_units, authority_evidence_id)
           SELECT :allocation, :tenant, :relationship, catalogue.thread_id, :start, :end, :granted, authority.evidence_id
           FROM institutional.thread_catalog catalogue
           JOIN business.relationship_commercial_authorities authority
             ON authority.tenant_id = :tenant AND authority.relationship_id = :relationship AND authority.active
           WHERE catalogue.thread_id = :component
           ON CONFLICT (tenant_id, relationship_id, component_id, period_start) DO NOTHING"""
    ).bindparams(bindparam("start", type_=_TS), bindparam("end", type_=_TS))
    for component in package.components:
        granted = initial_quantity(component)
        if granted < 0:
            continue
        result = await session.execute(
            statement,
            {
                "allocation": str(uuid4()),
                "tenant": str(tenant_id),
                "relationship": str(relationship_id),
                "component": component.component_id,
                "start": as_utc(period_start),
                "end": as_utc(period_end),
                "granted": granted,
            },
        )
        written += int(result.rowcount or 0)
    return written

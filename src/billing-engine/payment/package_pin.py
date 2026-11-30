# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R001
# Constitutional basis: C-059, C-088, C-090
"""Pin the package a customer paid for to the relationship the payment created.

Everything that follows a Hire (the first period's wallet credit, the component allowance, every renewal and the
lifecycle commands) finds the package through ``relationship_commercial_authorities``. Nothing wrote that row for a
paid Hire, so a customer who had paid was activated with no period and no allowance. The pin is written at activation,
from the order the customer was charged on: the package is the version in force when that order was created, so a
later re-pricing never changes what the customer bought (C-090).
"""

from __future__ import annotations

import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from payment.lifecycle import PackageResolver

logger = logging.getLogger(__name__)


async def pin_hire_package(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    relationship_id: UUID,
    contract_id: UUID,
    contract_version: int,
    evidence_id: UUID,
    agent_type: str,
    bundle_tier: str,
    now: datetime,
) -> bool:
    """Record the pin once; False when the relationship was not bought through a pre-Hire order for a package."""
    order = (
        await session.execute(
            text(
                """
                SELECT professional_version, created_at FROM business.pre_hire_checkout_orders
                WHERE relationship_id = :relationship AND professional_type = :agent_type
                  AND status IN ('CAPTURED', 'FULLY_DISCOUNTED')
                ORDER BY created_at DESC LIMIT 1
                """
            ),
            {"relationship": str(relationship_id), "agent_type": agent_type},
        )
    ).first()
    if order is None:
        return False
    package = await PackageResolver(session).by_code(agent_type, str(order[0]), bundle_tier, order[1])
    if package is None:
        logger.warning("hire package not pinned: no package %s in force when the order was created", bundle_tier)
        return False
    profile = (
        await session.execute(
            text("SELECT id FROM institutional.bundle_profiles WHERE package_version_id = :version"),
            {"version": str(package.version_id)},
        )
    ).first()
    if profile is None:
        logger.warning("hire package not pinned: package version has no bundle profile")
        return False
    await session.execute(
        text(
            """
            INSERT INTO business.relationship_commercial_authorities
                (tenant_id, relationship_id, customer_id, authority_kind, accepted_contract_id, contract_version,
                 bundle_profile_id, professional_type, professional_version, active, valid_from, evidence_id)
            VALUES (:tenant, :relationship, :tenant, 'ACCEPTED_OFFERING', :contract, :version,
                    :profile, :agent_type, :agent_version, true, :now, :evidence)
            ON CONFLICT (tenant_id, relationship_id) DO NOTHING
            """
        ),
        {
            "tenant": str(tenant_id),
            "relationship": str(relationship_id),
            "contract": str(contract_id),
            "version": contract_version,
            "profile": str(profile[0]),
            "agent_type": agent_type,
            "agent_version": str(order[0]),
            "now": now,
            "evidence": str(evidence_id),
        },
    )
    return True

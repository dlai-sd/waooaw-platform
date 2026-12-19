# Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.8 (WC220-R068)
# Constitutional basis: C-001, C-059, C-101
"""The package price and the Founder-entered delivery cost of an agent, read from the pricing source for the trial payback.

The delivery cost sits beside the price in the same PACKAGE version body, so it is entered through the existing pricing admin draft,
authorize and effective path (Founder only, with its audit events) and read from the same version. Nothing here types a price or a cost:
an absent delivery cost is reported as null, and the board then says it is not entered instead of computing a payback.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from markup.package_engine import base_price_paise, parse_package_body
from pricing.models import PricingKind
from pricing.repository import SqlPricingRepository

DAYS_PER_MONTH = 30


async def package_economics(session: AsyncSession, agent_type: str, at: datetime | None = None) -> dict[str, object]:
    """Every package of the agent that is in force: its price excluding GST per month and its Founder-entered delivery cost or null."""
    moment = at or datetime.now(timezone.utc)
    packages: list[dict[str, object]] = []
    for version in await SqlPricingRepository(session).list_in_force(PricingKind.PACKAGE, moment):
        try:
            body = parse_package_body(version.body)
        except ValidationError:
            continue
        if body.agent_type != agent_type:
            continue
        base = base_price_paise(body.price_incl_gst_paise, body.gst_rate_percent)
        packages.append(
            {
                "packageVersionId": str(version.version_id),
                "packageCode": body.package_code,
                "agentVersion": body.agent_version,
                "billingPeriodDays": body.billing_period_days,
                "priceInclGstPaise": body.price_incl_gst_paise,
                "basePricePaise": base,
                "monthlyBasePricePaise": base * DAYS_PER_MONTH // body.billing_period_days,
                "deliveryCostPaisePerMonth": body.delivery_cost_paise_per_month,
                "componentDeliveryCosts": [
                    {
                        "componentId": component.component_id,
                        "quantity": component.quantity,
                        "deliveryCostPaisePerUnit": component.delivery_cost_paise_per_unit,
                    }
                    for component in body.components
                    if component.delivery_cost_paise_per_unit is not None
                ],
            }
        )
    return {"agentType": agent_type, "packages": packages}

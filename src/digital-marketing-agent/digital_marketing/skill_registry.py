# Implements: architecture/reference/components/dma-skill-pack-template.md (one module per skill, merged once)
# Implements: work-contracts/WC-214-first-release-skills.md (nine first-release skills)
# Constitutional basis: C-049, C-062, C-063
"""The operations, stepped operations and payload types of the nine first-release skills, merged in one place.

Each skill module exports its own `OPERATIONS`, `STEPPED_OPERATIONS` and `PAYLOAD_TYPES`; the adapter and the tool loop read
the merged tables here, so adding a skill means adding one module and one line below.
"""

from __future__ import annotations

from collections.abc import Callable
from types import ModuleType
from typing import Any

from . import (
    skill_account_health,
    skill_agency_operations,
    skill_availability,
    skill_booking_payment,
    skill_calendar,
    skill_campaign_theme,
    skill_competitive,
    skill_crisis,
    skill_google_profile,
    skill_listings,
    skill_market_research,
    skill_multi_location,
    skill_offer_pricing,
    skill_performance_report,
    skill_presence_builder,
    skill_presence_repair,
    skill_profiling,
    skill_quarterly_review,
    skill_revenue_attribution,
)

MODULES: tuple[ModuleType, ...] = (
    skill_profiling,
    skill_market_research,
    skill_account_health,
    skill_competitive,
    skill_presence_builder,
    skill_presence_repair,
    skill_campaign_theme,
    skill_offer_pricing,
    skill_agency_operations,
    skill_quarterly_review,
    skill_performance_report,
    skill_revenue_attribution,
    skill_crisis,
    skill_listings,
    skill_multi_location,
    skill_calendar,
    skill_google_profile,
    skill_booking_payment,
    skill_availability,
)
# The skills the waves add to the descriptor (profiling and market research, the calendar and the performance report already exist there).
NEW_SKILL_IDS = (
    "ACCOUNT_SETUP_AND_HEALTH",
    "COMPETITIVE_INTELLIGENCE",
    "PRESENCE_BUILDER",
    "PRESENCE_REPAIR",
    "CAMPAIGN_THEME_ENGINE",
    "OFFER_AND_PRICING_ADVISOR",
    "AGENCY_OPERATIONS",
    "QUARTERLY_STRATEGY_REVIEW",
    "REVENUE_ATTRIBUTION",
    "CRISIS_COMMUNICATIONS",
    "LISTINGS_AND_CITATIONS",
    "MULTI_LOCATION_OPERATIONS",
    "GOOGLE_BUSINESS_PROFILE",
    "BOOKING_PAYMENT_AND_CATALOGUE",
    "AVAILABILITY_AND_TRAVEL_PLANNER",
)


def _merged(name: str) -> dict[tuple[str, str], Any]:
    merged: dict[tuple[str, str], Any] = {}
    for module in MODULES:
        merged.update(getattr(module, name, {}))
    return merged


OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = _merged("OPERATIONS")
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = _merged("STEPPED_OPERATIONS")
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = _merged("PAYLOAD_TYPES")

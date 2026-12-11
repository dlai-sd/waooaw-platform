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
    skill_ai_answers,
    skill_audience_match,
    skill_availability,
    skill_b_feedback,
    skill_booking_payment,
    skill_brand_kit,
    skill_calendar,
    skill_campaign_manager,
    skill_campaign_theme,
    skill_competitive,
    skill_conversion,
    skill_creative_optimisation,
    skill_creator_referral,
    skill_crisis,
    skill_email_marketing,
    skill_facebook,
    skill_google_profile,
    skill_instagram,
    skill_lead_management,
    skill_lead_sources,
    skill_lifecycle,
    skill_listings,
    skill_local_seo,
    skill_market_research,
    skill_multi_location,
    skill_offer_pricing,
    skill_paid_media,
    skill_performance_report,
    skill_presence_builder,
    skill_presence_repair,
    skill_print_collateral,
    skill_profiling,
    skill_quarterly_review,
    skill_reputation,
    skill_revenue_attribution,
    skill_screenplay,
    skill_storyboard,
    skill_visual_content,
    skill_website,
    skill_whatsapp_engagement,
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
    skill_local_seo,
    skill_ai_answers,
    skill_conversion,
    skill_website,
    skill_screenplay,
    skill_storyboard,
    skill_brand_kit,
    skill_visual_content,
    skill_creator_referral,
    skill_print_collateral,
    skill_instagram,
    skill_facebook,
    skill_paid_media,
    skill_audience_match,
    skill_creative_optimisation,
    skill_campaign_manager,
    skill_whatsapp_engagement,
    skill_lead_management,
    skill_lifecycle,
    skill_reputation,
    skill_lead_sources,
    skill_email_marketing,
    skill_b_feedback,
)
# The skills the waves add to the descriptor (profiling and market research, the calendar, the performance report and the social skill already exist there).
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
    "SEARCH_DISCOVERABILITY",
    "GENERATIVE_ENGINE_OPTIMISATION",
    "CONVERSION_OPTIMISATION",
    "WEBSITE_DEVELOPMENT",
    "SCREENPLAY_AND_NARRATION",
    "STORYBOARD_AND_PREVIEW",
    "BRAND_IDENTITY_KIT",
    "VISUAL_AND_VIDEO_CONTENT",
    "CREATOR_UGC_AND_REFERRAL",
    "PRINT_AND_OFFLINE_COLLATERAL",
    "PAID_MEDIA_MANAGEMENT",
    "FIRST_PARTY_AUDIENCE_ACTIVATION",
    "ADVANCED_CREATIVE_OPTIMIZATION",
    "CAMPAIGN_MANAGER",
    "WHATSAPP_BUSINESS_ENGAGEMENT",
    "LEAD_MANAGEMENT",
    "CUSTOMER_LIFECYCLE",
    "REPUTATION_AND_RESPONSE",
    "LOCAL_LEAD_SOURCES",
    "EMAIL_MARKETING",
    "FEEDBACK_AND_REFERRAL",
)


def _merged(name: str) -> dict[tuple[str, str], Any]:
    merged: dict[tuple[str, str], Any] = {}
    for module in MODULES:
        merged.update(getattr(module, name, {}))
    return merged


OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = _merged("OPERATIONS")
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = _merged("STEPPED_OPERATIONS")
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = _merged("PAYLOAD_TYPES")

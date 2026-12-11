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
    skill_campaign_theme,
    skill_competitive,
    skill_market_research,
    skill_offer_pricing,
    skill_presence_builder,
    skill_presence_repair,
    skill_profiling,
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
)
# The skills this wave adds to the descriptor (the first two already exist there).
NEW_SKILL_IDS = (
    "ACCOUNT_SETUP_AND_HEALTH",
    "COMPETITIVE_INTELLIGENCE",
    "PRESENCE_BUILDER",
    "PRESENCE_REPAIR",
    "CAMPAIGN_THEME_ENGINE",
    "OFFER_AND_PRICING_ADVISOR",
    "AGENCY_OPERATIONS",
)


def _merged(name: str) -> dict[tuple[str, str], Any]:
    merged: dict[tuple[str, str], Any] = {}
    for module in MODULES:
        merged.update(getattr(module, name, {}))
    return merged


OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = _merged("OPERATIONS")
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = _merged("STEPPED_OPERATIONS")
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = _merged("PAYLOAD_TYPES")

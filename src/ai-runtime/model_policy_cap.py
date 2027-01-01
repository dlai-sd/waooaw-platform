# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md (WC236-R018, discrepancy D6: a provider-neutral model policy, enforced through the bound adapter's capability class)
# Constitutional basis: C-059 (Implementation Traceability)
"""Checks a resolved binding against the capability class an admitted model policy stands for, not against a provider name.

A model policy ref ends in its name (for example ``HOSTED_SARVAM_CAPPED``). The admission keeps that name for now because renaming it
needs a new versioned admission record and digests; the meaning is recorded below as a provider-neutral class: the tiers and regions the
binding must have (the token caps the policy content sets are enforced by the generation service). Which provider fills the class is
governed configuration of the binding, so the provider name is never compared. By default a difference is observed and logged, never
refused, so the delivered behaviour is unchanged; with ``AIR_MODEL_POLICY_ENFORCEMENT=enforce`` the call is refused. Turning enforcement
on is an activation decision for an environment once its binding is known to fit the class, and is never set in an environment file.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from typing import Final

logger = logging.getLogger(__name__)

ENFORCEMENT_ENVIRONMENT: Final = "AIR_MODEL_POLICY_ENFORCEMENT"
POLICY_CLASSES: Final = {
    "HOSTED_SARVAM_CAPPED": {"neutralClass": "MID_TIER_IN_REGION_CAPPED", "tiers": ("MID",), "regions": ("IN",)},
}
_observed: dict[str, int] = {}


def policy_name(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def gap(model_policy_ref: str, tier: str, region: str) -> str | None:
    """The policy name when the binding's tier or region is outside the policy's class; None when it fits or the policy is not governed here."""
    name = policy_name(model_policy_ref)
    governed = POLICY_CLASSES.get(name)
    if governed is None or (tier in governed["tiers"] and region in governed["regions"]):
        return None
    return name


def enforced(environ: Mapping[str, str] | None = None) -> bool:
    return (environ if environ is not None else os.environ).get(ENFORCEMENT_ENVIRONMENT) == "enforce"


def observed() -> dict[str, int]:
    return dict(_observed)


def check(model_policy_ref: str, tier: str, region: str, environ: Mapping[str, str] | None = None) -> None:
    """Raises ValueError only in enforce mode; otherwise records the difference so an operator can read it."""
    name = gap(model_policy_ref, tier, region)
    if name is None:
        return
    _observed[name] = _observed.get(name, 0) + 1
    if enforced(environ):
        raise ValueError("Resolved binding is outside the capability class of the model policy")
    if _observed[name] == 1:
        logger.warning("model policy %s is bound at tier %s in region %s, outside its class (observe only)", name, tier, region)

# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md (WC236-R018, discrepancy D6: the named model policy against the provider actually enforced)
# Constitutional basis: C-059 (Implementation Traceability)
"""Compares the provider named by an admitted model policy with the provider a resolved binding actually uses.

A model policy ref ends in its name (for example ``HOSTED_SARVAM_CAPPED``). The names below are the governed provider capping each one
declares. By default a difference is observed and logged, never refused, so the delivered behaviour is unchanged; with
``AIR_MODEL_POLICY_ENFORCEMENT=enforce`` the call is refused. Turning enforcement on changes what customers receive on an
environment whose provider differs from the policy, so it is a Founder decision and is never set in an environment file.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from typing import Final

logger = logging.getLogger(__name__)

ENFORCEMENT_ENVIRONMENT: Final = "AIR_MODEL_POLICY_ENFORCEMENT"
POLICY_ADAPTERS: Final[dict[str, frozenset[str]]] = {
    "HOSTED_SARVAM_CAPPED": frozenset({"SARVAM_HOSTED"}),
}
_observed: dict[str, int] = {}


def policy_name(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def gap(model_policy_ref: str, adapter: str) -> str | None:
    """The policy name when the binding's adapter is not one the policy names; None when it agrees or the policy name is not governed here."""
    name = policy_name(model_policy_ref)
    allowed = POLICY_ADAPTERS.get(name)
    if allowed is None or adapter in allowed:
        return None
    return name


def enforced(environ: Mapping[str, str] | None = None) -> bool:
    return (environ if environ is not None else os.environ).get(ENFORCEMENT_ENVIRONMENT) == "enforce"


def observed() -> dict[str, int]:
    return dict(_observed)


def check(model_policy_ref: str, adapter: str, environ: Mapping[str, str] | None = None) -> None:
    """Raises ValueError only in enforce mode; otherwise records the difference so an operator can read it."""
    name = gap(model_policy_ref, adapter)
    if name is None:
        return
    _observed[name] = _observed.get(name, 0) + 1
    if enforced(environ):
        raise ValueError("Resolved provider is not the provider the model policy names")
    if _observed[name] == 1:
        logger.warning("model policy %s is bound to provider adapter %s, which it does not name (observe only)", name, adapter)

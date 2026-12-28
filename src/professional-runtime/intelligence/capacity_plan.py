# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.7 (WC229-R040: Monthly Capacity Plan validation, transitions, delegated reallocation and veto; CT-P01 to CT-P04)
# Constitutional basis: C-049, C-059, C-063
"""A capacity plan: how a period's pool of work units is spent, validated before the owner sees it and changed only by rule.

Nothing here names a profession, a competency or a capability: activities are opaque ids and the limits come in as data. States follow the specification:
DRAFT, VALIDATED, PROPOSED, APPROVED, ACTIVE, SUPERSEDED, EXPIRED, VETOED. A plan that fails validation stays DRAFT with closed reasons and is never shown to the owner.
Approval binds the exact (plan id, version, digest), so corrected evidence is a new version and the old one is kept, never edited. A reallocation of at most the delegated
share, with no external effect, is applied and noticed at the next check-in; anything larger, or any external effect, goes back for approval. An owner veto removes an
activity for good: it is recorded and never proposed again. Units are whole numbers.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace

DRAFT, VALIDATED, PROPOSED, APPROVED, ACTIVE, SUPERSEDED, EXPIRED, VETOED = (
    "DRAFT",
    "VALIDATED",
    "PROPOSED",
    "APPROVED",
    "ACTIVE",
    "SUPERSEDED",
    "EXPIRED",
    "VETOED",
)
EXCEEDS_POOL = "PLAN_EXCEEDS_POOL"
RESERVE_BELOW_MINIMUM = "RESERVE_BELOW_MINIMUM"
EXPERIMENT_OVER_CAP = "EXPERIMENT_OVER_CAP"
CAPABILITY_UNAVAILABLE = "CAPABILITY_UNAVAILABLE"
VETOED_ACTIVITY_PRESENT = "VETOED_ACTIVITY_PRESENT"
INVALID_UNITS = "INVALID_UNITS"
DUPLICATE_ACTIVITY = "DUPLICATE_ACTIVITY"
ILLEGAL_TRANSITION = "ILLEGAL_TRANSITION"
NOT_THE_APPROVED_VERSION = "NOT_THE_APPROVED_VERSION"
APPLIED_AT_NEXT_CHECK_IN = "APPLIED_AT_NEXT_CHECK_IN"
NEEDS_APPROVAL = "NEEDS_APPROVAL"


@dataclass(frozen=True)
class Limits:
    """Percent of the pool, from data: the on-demand reserve at least, the experiment cap and the delegated reallocation at most."""

    reserve_percent: int
    experiment_percent: int
    reallocation_percent: int


@dataclass(frozen=True)
class Item:
    activity: str
    units: int
    capability: str | None = None
    external_effect: bool = False
    experiment: bool = False


@dataclass(frozen=True)
class Plan:
    plan_id: str
    version: int
    pool_units: int
    reserve_units: int
    items: tuple[Item, ...]
    vetoed: frozenset[str] = frozenset()
    state: str = DRAFT

    @property
    def digest(self) -> str:
        body = {
            "id": self.plan_id,
            "version": self.version,
            "pool": self.pool_units,
            "reserve": self.reserve_units,
            "items": [
                [i.activity, i.units, i.capability, i.external_effect, i.experiment]
                for i in sorted(self.items, key=lambda x: x.activity)
            ],
        }
        return "sha256:" + hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate(plan: Plan, available: Collection[str], limits: Limits) -> list[str]:
    """Closed reasons the plan may not be shown; empty means it may. A capability not in `available` cannot be planned."""
    reasons: list[str] = []
    activities = [item.activity for item in plan.items]
    if (
        any(item.units <= 0 or item.units != int(item.units) for item in plan.items)
        or plan.pool_units <= 0
        or plan.reserve_units < 0
    ):
        reasons.append(INVALID_UNITS)
    if len(activities) != len(set(activities)):
        reasons.append(DUPLICATE_ACTIVITY)
    if sum(item.units for item in plan.items) + plan.reserve_units > plan.pool_units:
        reasons.append(EXCEEDS_POOL)
    if plan.reserve_units * 100 < plan.pool_units * limits.reserve_percent:
        reasons.append(RESERVE_BELOW_MINIMUM)
    if sum(item.units for item in plan.items if item.experiment) * 100 > plan.pool_units * limits.experiment_percent:
        reasons.append(EXPERIMENT_OVER_CAP)
    if any(item.capability is not None and item.capability not in available for item in plan.items):
        reasons.append(CAPABILITY_UNAVAILABLE)
    if plan.vetoed & set(activities):
        reasons.append(VETOED_ACTIVITY_PRESENT)
    return reasons


_LEGAL = {
    DRAFT: {VALIDATED},
    VALIDATED: {PROPOSED},
    PROPOSED: {APPROVED, VETOED, SUPERSEDED},
    APPROVED: {ACTIVE, SUPERSEDED, EXPIRED},
    ACTIVE: {SUPERSEDED, EXPIRED, PROPOSED},
}


def advance(plan: Plan, to: str, available: Collection[str], limits: Limits) -> tuple[Plan, list[str]]:
    """One legal step. Validation runs on the way to VALIDATED: a failing plan stays DRAFT with its reasons. An illegal step changes nothing."""
    if to not in _LEGAL.get(plan.state, set()):
        return plan, [ILLEGAL_TRANSITION]
    if to == VALIDATED:
        reasons = validate(plan, available, limits)
        return (plan, reasons) if reasons else (replace(plan, state=VALIDATED), [])
    return replace(plan, state=to), []


def approval_binding(plan: Plan) -> tuple[str, int, str]:
    return plan.plan_id, plan.version, plan.digest


def approval_stands(approved: tuple[str, int, str], plan: Plan) -> bool:
    """An approval holds for exactly the version and digest it was given for; any other version needs its own."""
    return approved == approval_binding(plan)


def reallocate(plan: Plan, moves: Mapping[str, int], limits: Limits, available: Collection[str]) -> tuple[Plan, str, list[str]]:
    """Move units between activities (`moves`: activity -> signed change; the changes net to zero). Within the delegated share and with no external effect it is
    applied and noticed at the next check-in; otherwise the plan is returned unchanged with NEEDS_APPROVAL. A result that fails validation is refused."""
    by_name = {item.activity: item for item in plan.items}
    if sum(moves.values()) != 0 or any(name not in by_name for name in moves):
        return plan, NEEDS_APPROVAL, [INVALID_UNITS]
    moved = sum(delta for delta in moves.values() if delta > 0)
    external = any(by_name[name].external_effect for name in moves)
    changed = tuple(replace(item, units=item.units + moves.get(item.activity, 0)) for item in plan.items)
    candidate = replace(plan, items=changed)
    reasons = validate(candidate, available, limits)
    if reasons:
        return plan, NEEDS_APPROVAL, reasons
    if external or moved * 100 > plan.pool_units * limits.reallocation_percent:
        return plan, NEEDS_APPROVAL, []
    return replace(candidate, version=plan.version), APPLIED_AT_NEXT_CHECK_IN, []


def veto(plan: Plan, activity: str) -> Plan:
    """The owner's veto: the activity leaves the plan and is recorded as vetoed. The reserve and caps are unchanged; the units are not redistributed."""
    return replace(plan, items=tuple(item for item in plan.items if item.activity != activity), vetoed=plan.vetoed | {activity})


def next_version(plan: Plan, items: Sequence[Item]) -> tuple[Plan, Plan]:
    """Corrected evidence: the prior version is returned beside the successor, marked SUPERSEDED and otherwise untouched; the successor starts again as DRAFT."""
    prior = replace(plan, state=SUPERSEDED)
    return prior, Plan(plan.plan_id, plan.version + 1, plan.pool_units, plan.reserve_units, tuple(items), plan.vetoed, DRAFT)


__all__ = [
    "Item",
    "Limits",
    "Plan",
    "advance",
    "approval_binding",
    "approval_stands",
    "next_version",
    "reallocate",
    "validate",
    "veto",
]

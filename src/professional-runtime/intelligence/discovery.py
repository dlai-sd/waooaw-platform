"""Discovery: which declared capabilities the loop may be told about, and why each other one may not."""

# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13 (R036, R037)
# Constitutional basis: C-059 (Implementation Traceability)
#
# A capability is eligible when its skill is admitted at the PINNED version, the skill kill switch does not hold it, and every state it requires
# is satisfied. Every other outcome carries its closed reasons. A switch that cannot answer holds the skill: nothing is offered on a guess. The
# result is data (ids and reasons only) and is kept in the turn record.

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass

from planner_declaration import Capability, PlannerDeclaration

NOT_ADMITTED = "NOT_ADMITTED"
HELD = "HELD"
REQUIRES_UNMET = "REQUIRES_UNMET"
NOT_DECLARED = "NOT_DECLARED"
NOT_AUTHORIZED = "NOT_AUTHORIZED"
REASONS = (NOT_ADMITTED, HELD, REQUIRES_UNMET, NOT_DECLARED, NOT_AUTHORIZED)

SkillHeld = Callable[[str], bool]


@dataclass(frozen=True)
class Discovery:
    capability_id: str
    skill_id: str | None
    skill_version: str | None
    eligible: bool
    reasons: tuple[str, ...] = ()

    def to_document(self) -> dict[str, object]:
        return {
            "capabilityId": self.capability_id,
            "skillId": self.skill_id,
            "skillVersion": self.skill_version,
            "eligible": self.eligible,
            "reasons": list(self.reasons),
        }


def _held(skill_held: SkillHeld | None, skill_id: str) -> bool:
    if skill_held is None:
        return False
    try:
        return bool(skill_held(skill_id))
    except Exception:
        return True


def _authorized(authorized: Callable[[Capability], bool], capability: Capability) -> bool:
    try:
        return bool(authorized(capability))
    except Exception:
        return False


def discover(
    declaration: PlannerDeclaration,
    *,
    admitted: Mapping[str, str] | Collection[tuple[str, str]],
    skill_held: SkillHeld | None = None,
    satisfied: Collection[str] = (),
    requested: Sequence[str] | None = None,
    authorized: Callable[[Capability], bool] | None = None,
) -> list[Discovery]:
    """One result per capability id, in id order. `admitted` is the (skill id, version) pairs the admission pinned; `requested` asks about named
    ids, so an id the declaration does not hold answers NOT_DECLARED."""
    pairs = (
        set(admitted.items()) if isinstance(admitted, Mapping) else {(str(skill), str(version)) for skill, version in admitted}
    )
    ids = sorted(set(requested) if requested is not None else declaration.capabilities)
    ready = set(satisfied)
    results: list[Discovery] = []
    for capability_id in ids:
        capability = declaration.capabilities.get(capability_id)
        if capability is None:
            results.append(Discovery(capability_id, None, None, False, (NOT_DECLARED,)))
            continue
        reasons: list[str] = []
        if (capability.skill_id, capability.skill_version) not in pairs:
            reasons.append(NOT_ADMITTED)
        if _held(skill_held, capability.skill_id):
            reasons.append(HELD)
        if authorized is not None and not _authorized(authorized, capability):
            reasons.append(NOT_AUTHORIZED)
        if not set(capability.requires) <= ready:
            reasons.append(REQUIRES_UNMET)
        results.append(Discovery(capability_id, capability.skill_id, capability.skill_version, not reasons, tuple(reasons)))
    return results


def eligible_ids(results: Sequence[Discovery]) -> list[str]:
    return [result.capability_id for result in results if result.eligible]


def discovery_record(results: Sequence[Discovery]) -> list[dict[str, object]]:
    """The turn-record form: ids, versions and closed reasons only."""
    return [result.to_document() for result in results]


__all__ = [
    "HELD",
    "NOT_ADMITTED",
    "NOT_AUTHORIZED",
    "NOT_DECLARED",
    "REASONS",
    "REQUIRES_UNMET",
    "Discovery",
    "discover",
    "discovery_record",
    "eligible_ids",
]

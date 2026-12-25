"""What the reasoner is told about each admitted skill: its purpose, its prerequisites, its approvals and three separate readiness facts."""

# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); finding S1 to S5
# Constitutional basis: C-059 (Implementation Traceability)
#
# Nothing here is a new record of maturity. Each fact is read from the mechanism that already owns it:
#   - purpose, prerequisites and proposal kinds: the professional's skill manifest (`skill-blocks.v1.json`), the source the conversation JourneyPlanner reads;
#   - implementation: the operations the professional declares for the skill (`tool-declarations.v1.json`);
#   - planner access and execution readiness: the discovery of the planner declaration (admitted at the pinned version, not held, requirements met).
# These are three different questions and are kept apart. Naming a skill gives the model no authority to run it: only a capability eligible this turn
# may be proposed, and the owner approves every proposal.

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from intelligence.discovery import HELD, REQUIRES_UNMET, Discovery

IMPLEMENTATION_DECLARED = "OPERATIONS_DECLARED"
IMPLEMENTATION_NONE = "NO_OPERATIONS_DECLARED"
ACCESS_CAPABILITY = "PLANNER_CAPABILITY"
ACCESS_NONE = "NO_PLANNER_CAPABILITY"
RUNNABLE_NOW = "RUNNABLE_NOW"
NEEDS_PREREQUISITES = "NEEDS_PREREQUISITES"
HELD_STATE = "HELD"
RECOMMEND_ONLY = "RECOMMEND_ONLY"
NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
APPROVAL = "OWNER_APPROVES_BEFORE_ANYTHING_IS_APPLIED"


@dataclass(frozen=True)
class SkillInfo:
    line: str
    needs: tuple[str, ...] = ()
    any_of: tuple[tuple[str, ...], ...] = ()
    proposes: tuple[str, ...] = ()
    operations: int = 0


def skill_catalogue_from(directory: Path) -> dict[str, SkillInfo]:
    """The skill facts of one professional from its own contracts. Empty when the manifest is absent; operations are zero when the declarations are."""
    try:
        skills = json.loads((directory / "skill-blocks.v1.json").read_text(encoding="utf-8")).get("skills", [])
    except (OSError, ValueError):
        return {}
    try:
        declared = json.loads((directory / "tool-declarations.v1.json").read_text(encoding="utf-8")).get("declarations", [])
    except (OSError, ValueError):
        declared = []
    operations: dict[str, set[str]] = {}
    for entry in declared:
        if isinstance(entry, Mapping) and entry.get("skillId") and entry.get("operation"):
            operations.setdefault(str(entry["skillId"]), set()).add(str(entry["operation"]))
    catalogue: dict[str, SkillInfo] = {}
    for item in skills:
        if not isinstance(item, Mapping) or not item.get("skillId"):
            continue
        prerequisites = item.get("prerequisites") if isinstance(item.get("prerequisites"), Mapping) else {}
        kinds = sorted(
            {
                str(kind.get("kind", "")).lower()
                for kind in item.get("proposalTypes", ())
                if isinstance(kind, Mapping) and kind.get("kind")
            }
        )
        catalogue[str(item["skillId"])] = SkillInfo(
            line=f"{item.get('description', '')} Use when {item.get('whenToUse', '')}".strip(),
            needs=tuple(str(need) for need in prerequisites.get("needs", ())),
            any_of=tuple(tuple(str(member) for member in group) for group in prerequisites.get("anyOf", ())),
            proposes=tuple(kinds),
            operations=len(operations.get(str(item["skillId"]), ())),
        )
    return catalogue


def skill_views(
    catalogue: Mapping[str, SkillInfo],
    admitted: Collection[str],
    capabilities: Mapping[str, Any],
    found: Sequence[Discovery] | None,
    verified: Collection[str] = (),
) -> list[dict[str, Any]]:
    """One view per admitted skill that the catalogue knows, in id order.

    `capabilities` maps capability id to the declared capability (its `skill_id`); `found` is the discovery of this turn (None when the admission cannot
    be read, in which case no skill is reported runnable). `verified` is the set of skills the ledger shows a verified outcome for; a prerequisite
    outside it is reported NOT_VERIFIED, which is not the same as not done."""
    by_skill: dict[str, list[Discovery]] = {}
    for result in found or ():
        capability = capabilities.get(result.capability_id)
        if capability is not None:
            by_skill.setdefault(capability.skill_id, []).append(result)
    proven = set(verified)

    def state(skill: str) -> dict[str, str]:
        return {"skillId": skill, "state": "VERIFIED" if skill in proven else "NOT_VERIFIED"}

    views: list[dict[str, Any]] = []
    for skill in sorted(set(admitted) & set(catalogue)):
        info = catalogue[skill]
        results = by_skill.get(skill, [])
        if any(result.eligible for result in results):
            execution = RUNNABLE_NOW
        elif any(HELD in result.reasons for result in results):
            execution = HELD_STATE
        elif any(REQUIRES_UNMET in result.reasons for result in results):
            execution = NEEDS_PREREQUISITES
        elif results:
            execution = RECOMMEND_ONLY
        else:
            execution = RECOMMEND_ONLY if info.operations else NOT_IMPLEMENTED
        view: dict[str, Any] = {
            "skillId": skill,
            "line": info.line,
            "plannable": execution == RUNNABLE_NOW,
            "implementation": IMPLEMENTATION_DECLARED if info.operations else IMPLEMENTATION_NONE,
            "plannerAccess": ACCESS_CAPABILITY if results else ACCESS_NONE,
            "execution": execution,
            "approval": APPROVAL,
        }
        if info.needs:
            view["needs"] = [state(need) for need in info.needs]
        if info.any_of:
            view["anyOf"] = [[state(member) for member in group] for group in info.any_of]
        if info.proposes:
            view["proposes"] = list(info.proposes)
        views.append(view)
    return views


__all__ = [
    "ACCESS_CAPABILITY",
    "ACCESS_NONE",
    "APPROVAL",
    "HELD_STATE",
    "IMPLEMENTATION_DECLARED",
    "IMPLEMENTATION_NONE",
    "NEEDS_PREREQUISITES",
    "NOT_IMPLEMENTED",
    "RECOMMEND_ONLY",
    "RUNNABLE_NOW",
    "SkillInfo",
    "skill_catalogue_from",
    "skill_views",
]

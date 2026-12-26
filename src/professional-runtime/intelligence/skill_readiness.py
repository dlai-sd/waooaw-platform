"""What the reasoner is told about each admitted skill: its purpose, what it needs, and how ready it is, each fact from the mechanism that owns it."""

# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); findings S1 to S5
# Constitutional basis: C-059 (Implementation Traceability)
#
# Nothing here is a new record. Each fact is read from where it already lives:
#   - purpose and prerequisites: the professional's skill manifest (`skill-blocks.v1.json`), the source the conversation JourneyPlanner reads;
#   - maturity: the derived skill maturity inventory (`skill-maturity-inventory.v1.json`, written by scripts/skill_maturity_inventory.py from the
#     repository's own checks), copied next to the manifest at image build, never edited by hand;
#   - execution: the discovery of the planner declaration (admitted at the pinned version, not held, requirements met) and, for a capability whose
#     requirements are not met, which requirements those are.
# Implementation maturity, access through the planner and execution readiness are different questions and are kept apart: `maturity` says how far the
# skill has been built, `execution` says what can happen this turn. Naming a skill gives the model no authority to run it: only a capability eligible this
# turn may be proposed, and the owner approves every proposal (a single sentence of the reasoner layer, not a field on every skill).

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from intelligence.discovery import HELD, REQUIRES_UNMET, Discovery

MATURITY_FILE = "skill-maturity-inventory.v1.json"
RUNNABLE_NOW = "RUNNABLE_NOW"
NEEDS_PREREQUISITES = "NEEDS_PREREQUISITES"
HELD_STATE = "HELD"
RECOMMEND_ONLY = "RECOMMEND_ONLY"
NOT_IMPLEMENTED = "NOT_IMPLEMENTED"


@dataclass(frozen=True)
class SkillInfo:
    line: str
    needs: tuple[str, ...] = ()
    any_of: tuple[tuple[str, ...], ...] = ()
    operations: int = 0
    maturity: str | None = None


def skill_catalogue_from(directory: Path, maturity_file: Path | None = None) -> dict[str, SkillInfo]:
    """The skill facts of one professional from its own contracts. Empty when the manifest is absent; operations are zero when the declarations are, and
    maturity is unknown (None) when the derived inventory is not there, which is reported as unknown, never as built."""
    try:
        skills = json.loads((directory / "skill-blocks.v1.json").read_text(encoding="utf-8")).get("skills", [])
    except (OSError, ValueError):
        return {}
    try:
        declared = json.loads((directory / "tool-declarations.v1.json").read_text(encoding="utf-8")).get("declarations", [])
    except (OSError, ValueError):
        declared = []
    try:
        levels = json.loads((maturity_file or directory / MATURITY_FILE).read_text(encoding="utf-8")).get("skills", [])
    except (OSError, ValueError):
        levels = []
    maturity = {
        str(item["skillId"]): str(item["level"])
        for item in levels
        if isinstance(item, Mapping) and item.get("skillId") and item.get("level")
    }
    operations: dict[str, set[str]] = {}
    for entry in declared:
        if isinstance(entry, Mapping) and entry.get("skillId") and entry.get("operation"):
            operations.setdefault(str(entry["skillId"]), set()).add(str(entry["operation"]))
    catalogue: dict[str, SkillInfo] = {}
    for item in skills:
        if not isinstance(item, Mapping) or not item.get("skillId"):
            continue
        skill = str(item["skillId"])
        raw_prerequisites = item.get("prerequisites")
        prerequisites = raw_prerequisites if isinstance(raw_prerequisites, Mapping) else {}
        catalogue[skill] = SkillInfo(
            line=f"{item.get('description', '')} Use when {item.get('whenToUse', '')}".strip(),
            needs=tuple(str(need) for need in prerequisites.get("needs", ())),
            any_of=tuple(tuple(str(member) for member in group) for group in prerequisites.get("anyOf", ())),
            operations=len(operations.get(skill, ())),
            maturity=maturity.get(skill),
        )
    return catalogue


def skill_views(
    catalogue: Mapping[str, SkillInfo],
    admitted: Collection[str],
    capabilities: Mapping[str, Any],
    found: Sequence[Discovery] | None,
    verified: Collection[str] = (),
    satisfied: Collection[str] = (),
    approved: Collection[str] = (),
) -> list[dict[str, Any]]:
    """One view per admitted skill that the catalogue knows, in id order.

    `capabilities` maps capability id to the declared capability (its `skill_id` and `requires`); `found` is the discovery of this turn (None when the
    admission cannot be read, in which case no skill is reported runnable). `verified` is the set of skills the platform has a verified outcome for (the
    improvement ledger's reconciliations) and `approved` those the owner approved a goal for with no verified outcome yet; a prerequisite in neither is
    NOT_VERIFIED, which is not the same as not done. The intelligence core only reads these: it cannot mark a skill's outcome ready. `satisfied` is the
    planner's met states, so a capability that waits is reported with exactly what it waits for."""
    by_skill: dict[str, list[Discovery]] = {}
    for result in found or ():
        capability = capabilities.get(result.capability_id)
        if capability is not None:
            by_skill.setdefault(capability.skill_id, []).append(result)
    proven = set(verified)
    agreed = set(approved) - proven
    met = set(satisfied)

    def state(skill: str) -> dict[str, str]:
        return {"skillId": skill, "state": "VERIFIED" if skill in proven else "APPROVED" if skill in agreed else "NOT_VERIFIED"}

    views: list[dict[str, Any]] = []
    for skill in sorted(set(admitted) & set(catalogue)):
        info = catalogue[skill]
        results = by_skill.get(skill, [])
        # What any capability of the skill still waits for, whether or not another capability of it can run now: it tells the model what comes next.
        waiting: list[str] = []
        for result in results:
            if REQUIRES_UNMET in result.reasons:
                waiting += [
                    need for need in capabilities[result.capability_id].requires if need not in met and need not in waiting
                ]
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
        view: dict[str, Any] = {"skillId": skill, "line": info.line, "execution": execution, "state": state(skill)["state"]}
        if info.maturity:
            view["maturity"] = info.maturity
        if waiting:
            view["waitingFor"] = waiting
        if info.needs:
            view["needs"] = [state(need) for need in info.needs]
        if info.any_of:
            view["anyOf"] = [[state(member) for member in group] for group in info.any_of]
        views.append(view)
    return views


__all__ = [
    "HELD_STATE",
    "MATURITY_FILE",
    "NEEDS_PREREQUISITES",
    "NOT_IMPLEMENTED",
    "RECOMMEND_ONLY",
    "RUNNABLE_NOW",
    "SkillInfo",
    "skill_catalogue_from",
    "skill_views",
]

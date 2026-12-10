"""JourneyPlanner: the one next step, chosen from the admitted manifest and the facts Business Platform reports."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (JourneyPlanner, GO-R010, GO-R019, GO-R020)
# Implements: adr/ADR-071-closed-vocabularies-proposal-kinds-and-stable-skill-ids.md (prerequisites block)
# Constitutional basis: C-049, C-062, C-063
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Prerequisites:
    needs: tuple[str, ...]
    any_of: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class NextStep:
    skill_id: str | None
    reason_code: str
    missing: tuple[str, ...] = ()


def prerequisites_from_manifest(blocks: Mapping[str, Any]) -> dict[str, Prerequisites]:
    """Reads only the admitted manifest block `prerequisites`. No other source is consulted, so a data file that disagrees changes nothing."""
    result: dict[str, Prerequisites] = {}
    for skill in blocks["skills"]:
        declared = skill["prerequisites"]
        result[skill["skillId"]] = Prerequisites(
            tuple(declared["needs"]),
            tuple(tuple(group) for group in declared["anyOf"]),
        )
    return result


class JourneyPlanner:
    """Deterministic candidates; a prerequisite is met only when the platform reports skill_outcome_ready for it."""

    def __init__(self, prerequisites: Mapping[str, Prerequisites], outcome_ready: Callable[[str], bool]) -> None:
        self._prerequisites = dict(prerequisites)
        self._ready = outcome_ready

    def missing(self, skill_id: str) -> tuple[str, ...]:
        """The prerequisites not yet met. For an anyOf group that has no ready member, the first listed member stands for the group."""
        declared = self._prerequisites.get(skill_id)
        if declared is None:
            return (skill_id,)
        missing = [need for need in declared.needs if not self._ready(need)]
        for group in declared.any_of:
            if group and not any(self._ready(member) for member in group):
                missing.append(group[0])
        return tuple(missing)

    def can_start(self, skill_id: str) -> bool:
        """The skill is in the admitted manifest and every prerequisite of it is met."""
        return skill_id in self._prerequisites and not self.missing(skill_id)

    def next_step(self, plan_skills: Sequence[str], goal_skills: Iterable[str] = (), plan_depth: int | None = None) -> NextStep:
        """The same inputs give the same choice. A goal's skill comes first, then the plan order, limited to her plan depth."""
        scope = list(plan_skills if plan_depth is None else plan_skills[:plan_depth])
        goals = [skill for skill in goal_skills if skill in scope]
        ordered = goals + [skill for skill in scope if skill not in goals]
        for skill in ordered:
            if self._ready(skill):
                continue
            missing = self.missing(skill)
            if not missing:
                return NextStep(skill, "next_skill_ready")
            # The skill is not ready: the one step that makes it ready is the first prerequisite that is itself runnable.
            for step in missing:
                if step in scope and not self.missing(step):
                    return NextStep(step, "prerequisite_step", missing)
            return NextStep(None, "prerequisite_not_in_plan", missing)
        return NextStep(None, "plan_complete")

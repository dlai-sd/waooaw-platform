# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R022, R023, R024, R025, R026, R027 (C1 to C6: skill discovery, selection, sequencing, composition)
# Constitutional basis: C-059, C-101
"""Skill planning: which skills a goal needs, in what order, and what cannot be done.

The model chooses what to propose; this module is what the platform checks the choice against, and what shortlists a large library so the model is not
shown all of it each turn. It reads only the professional's own skill catalogue (`skill_readiness.SkillInfo`: what each skill needs, and any-of groups) and
the executable status each skill already has (`skill_readiness.skill_views`). It names no skill and no profession; a different catalogue gives a different
plan with no change here. It never marks a skill done or ready: those facts are read from the platform's records and passed in.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field

from intelligence.skill_readiness import (
    HELD_STATE,
    NEEDS_PREREQUISITES,
    NOT_IMPLEMENTED,
    RECOMMEND_ONLY,
    RUNNABLE_NOW,
    SkillInfo,
)

DONE = "DONE"
UNKNOWN = "UNKNOWN"
UNAVAILABLE_STATES = frozenset({HELD_STATE, NOT_IMPLEMENTED, UNKNOWN})

CYCLE = "CYCLE"
UNAVAILABLE_PREREQUISITE = "UNAVAILABLE_PREREQUISITE"
ANY_OF_UNSATISFIABLE = "ANY_OF_UNSATISFIABLE"
UNKNOWN_SKILL = "UNKNOWN_SKILL"
NO_FIT = "NO_FIT"


@dataclass(frozen=True)
class Step:
    skill: str
    status: str  # DONE, RUNNABLE_NOW, NEEDS_PREREQUISITES, RECOMMEND_ONLY (it can be advised, not started)
    reason: str  # why the step is in the plan: the target itself, or the skill it feeds


@dataclass
class Plan:
    steps: list[Step] = field(default_factory=list)
    conflicts: list[dict[str, object]] = field(default_factory=list)
    alternatives: dict[str, list[str]] = field(
        default_factory=dict
    )  # for a chosen any-of member, the other members that would also do
    missing: list[str] = field(default_factory=list)  # skills asked for that the catalogue does not know

    @property
    def ok(self) -> bool:
        return not self.conflicts and not self.missing

    @property
    def order(self) -> list[str]:
        return [step.skill for step in self.steps]

    def can_start_now(self) -> list[str]:
        return [step.skill for step in self.steps if step.status == RUNNABLE_NOW]


def _status(skill: str, availability: Mapping[str, str], done: Collection[str]) -> str:
    if skill in done:
        return DONE
    return availability.get(skill, UNKNOWN)


def plan_for(
    catalogue: Mapping[str, SkillInfo],
    targets: Sequence[str],
    *,
    availability: Mapping[str, str],
    done: Collection[str] = (),
    avoid: Collection[str] = (),
) -> Plan:
    """The ordered steps that reach every target, prerequisites first. `availability` is each skill's executable status as the platform reports it;
    `done` the skills with a verified outcome; `avoid` skills the plan must not use (the owner declined them, or they were just found unavailable)."""
    plan = Plan()
    placed: dict[str, Step] = {}
    visiting: list[str] = []
    blocked = set(avoid)

    def usable(skill: str) -> bool:
        return (
            skill in catalogue
            and skill not in blocked
            and (skill in done or _status(skill, availability, done) not in UNAVAILABLE_STATES)
        )

    def feasible(skill: str, path: tuple[str, ...] = ()) -> bool:
        """Whether the skill and everything it needs can be reached: every need feasible and every any-of group having a feasible member."""
        if skill in done:
            return True
        if skill in path or not usable(skill):
            return False
        info = catalogue[skill]
        return all(feasible(need, (*path, skill)) for need in info.needs) and all(
            any(feasible(member, (*path, skill)) for member in group) for group in info.any_of
        )

    def conflict(kind: str, skill: str, **extra: object) -> None:
        item = {"kind": kind, "skill": skill, **extra}
        if item not in plan.conflicts:
            plan.conflicts.append(item)

    def choose(group: Sequence[str]) -> str | None:
        """The any-of member that costs least: one already done, then one that can run now, then the one with the fewest prerequisites still to place."""
        candidates = [member for member in group if feasible(member)]
        if not candidates:
            return None

        def cost(member: str) -> tuple[int, int, int]:
            info = catalogue[member]
            rank = 0 if member in done or member in placed else 1 if availability.get(member) == RUNNABLE_NOW else 2
            return rank, sum(1 for need in info.needs if need not in done and need not in placed), group.index(member)

        return min(candidates, key=cost)

    def place(skill: str, because: str) -> None:
        if skill in placed:
            return
        if skill in visiting:
            conflict(CYCLE, skill, path=[*visiting[visiting.index(skill) :], skill])
            return
        if skill not in catalogue:
            if skill not in plan.missing:
                plan.missing.append(skill)
            return
        if skill in done:
            placed[skill] = Step(skill, DONE, because)
            plan.steps.append(placed[skill])
            return
        if not usable(skill):
            conflict(UNAVAILABLE_PREREQUISITE, skill, neededBy=because, status=_status(skill, availability, done))
            return
        info = catalogue[skill]
        visiting.append(skill)
        for need in info.needs:
            place(need, skill)
        for group in info.any_of:
            if any(member in placed for member in group):
                continue
            picked = choose(group)
            if picked is None:
                conflict(ANY_OF_UNSATISFIABLE, skill, group=list(group))
                continue
            plan.alternatives[picked] = [member for member in group if member != picked and feasible(member)]
            place(picked, skill)
        visiting.pop()
        if skill not in placed and not any(c.get("skill") == skill for c in plan.conflicts):
            placed[skill] = Step(skill, _status(skill, availability, done), because)
            plan.steps.append(placed[skill])

    for target in targets:
        place(target, "the goal itself")
    return plan


def validate_sequence(
    catalogue: Mapping[str, SkillInfo],
    sequence: Sequence[str],
    *,
    done: Collection[str] = (),
    availability: Mapping[str, str] | None = None,
) -> list[dict[str, str]]:
    """The violations of a proposed order (by the model or the owner): an unknown skill, an unavailable one, a skill placed before something it needs,
    or an any-of group with no member before it. An empty list is a valid composition."""
    violations: list[dict[str, str]] = []
    before: set[str] = set(done)
    for skill in sequence:
        if skill not in catalogue:
            violations.append({"kind": UNKNOWN_SKILL, "skill": skill})
            continue
        if availability is not None and skill not in done and _status(skill, availability, done) in UNAVAILABLE_STATES:
            violations.append({"kind": UNAVAILABLE_PREREQUISITE, "skill": skill, "status": _status(skill, availability, done)})
        info = catalogue[skill]
        violations += [{"kind": "NEEDS_FIRST", "skill": skill, "needs": need} for need in info.needs if need not in before]
        violations += [
            {"kind": ANY_OF_UNSATISFIABLE, "skill": skill, "group": "|".join(group)}
            for group in info.any_of
            if not before & set(group)
        ]
        before.add(skill)
    return violations


def replan(
    catalogue: Mapping[str, SkillInfo],
    previous: Sequence[str],
    targets: Sequence[str],
    *,
    availability: Mapping[str, str],
    done: Collection[str] = (),
    avoid: Collection[str] = (),
) -> tuple[Plan, list[str]]:
    """A new plan after the objective changed or a skill turned out to be unavailable, and the steps of the previous plan that are now stale (not in the
    new plan and not already done): they are dropped, never carried forward."""
    plan = plan_for(catalogue, targets, availability=availability, done=done, avoid=avoid)
    kept = set(plan.order)
    stale = [skill for skill in previous if skill not in kept and skill not in done]
    return plan, stale


_WORD = re.compile(r"[^\W\d_]{4,}")


def _words(text: str) -> set[str]:
    return {word.casefold() for word in _WORD.findall(text or "")}


def shortlist(
    catalogue: Mapping[str, SkillInfo], objective: str, *, limit: int = 5, include_prerequisites: bool = True
) -> dict[str, object]:
    """A bounded shortlist of skills whose own description shares words with the objective, with the shared words as the reason, plus the prerequisites
    those skills need so the model sees a runnable chain. `NO_FIT` when nothing shares a word: the professional should say so rather than force a skill. This
    narrows what the model is shown; the model still chooses, and `validate_sequence` still checks."""
    wanted = _words(objective)
    scored = []
    for skill, info in catalogue.items():
        shared = sorted(wanted & _words(f"{skill.replace('_', ' ')} {info.line}"))
        if shared:
            scored.append((len(shared), skill, shared))
    scored.sort(key=lambda item: (-item[0], item[1]))
    chosen = scored[:limit]
    if not chosen:
        return {"fit": NO_FIT, "skills": [], "reasons": {}}
    names = [skill for _, skill, _ in chosen]
    extra: list[str] = []
    if include_prerequisites:
        for skill in names:
            for need in catalogue[skill].needs:
                if need not in names and need not in extra:
                    extra.append(need)
    return {"fit": "FIT", "skills": names, "prerequisites": extra, "reasons": {skill: shared for _, skill, shared in chosen}}


__all__ = [
    "ANY_OF_UNSATISFIABLE",
    "CYCLE",
    "DONE",
    "NEEDS_PREREQUISITES",
    "NO_FIT",
    "RECOMMEND_ONLY",
    "UNAVAILABLE_PREREQUISITE",
    "UNKNOWN_SKILL",
    "Plan",
    "Step",
    "plan_for",
    "replan",
    "shortlist",
    "validate_sequence",
]

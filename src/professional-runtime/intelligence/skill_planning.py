# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R022, R023, R024, R025, R026, R027 (C1 to C6: skill discovery, selection, sequencing, composition)
# Constitutional basis: C-059, C-101
"""Skill planning: which skills a goal needs, in what order, and what cannot be done.

The model chooses what to propose; this module is what the platform checks the choice against, and what shortlists a large library so the model is not
shown all of it each turn. It reads only the professional's own skill catalogue (`skill_readiness.SkillInfo`: what each skill needs, and any-of groups) and
the executable status each skill already has (`skill_readiness.skill_views`). It names no skill and no profession; a different catalogue gives a different
plan with no change here. It never marks a skill done or ready: those facts are read from the platform's records and passed in.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Callable, Collection, Mapping, Sequence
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
KEYWORD_MATCH, NO_KEYWORD_MATCH = "KEYWORD_MATCH", "NO_KEYWORD_MATCH"


@dataclass(frozen=True)
class Step:
    skill: str
    status: str  # DONE, RUNNABLE_NOW, NEEDS_PREREQUISITES, RECOMMEND_ONLY (it can be advised, not started)
    reason: str  # why the step is in the plan: the target itself, or the skill it feeds
    waiting_on: tuple[
        str, ...
    ] = ()  # prerequisites that are not yet done: the step cannot start until each has a verified outcome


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

    @property
    def executable(self) -> bool:
        """A plan with an unresolved conflict or a missing skill is a diagnosis, never something to run. Even a clean plan only says what the library allows:
        the Business Platform stays authoritative for whether a step may actually start."""
        return self.ok and bool(self.steps)

    def can_start_now(self) -> list[str]:
        """Steps the library says could start now: runnable, every prerequisite already done, and the plan free of conflicts. An advisory list for the
        professional to propose from; the Business Platform's own readiness decides."""
        if not self.executable:
            return []
        return [step.skill for step in self.steps if step.status == RUNNABLE_NOW and not step.waiting_on]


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
        dependencies: list[str] = []
        for need in info.needs:
            place(need, skill)
            dependencies.append(need)
        for group in info.any_of:
            already = next((member for member in group if member in placed), None)
            if already is not None:
                dependencies.append(already)
                continue
            picked = choose(group)
            if picked is None:
                conflict(ANY_OF_UNSATISFIABLE, skill, group=list(group))
                continue
            plan.alternatives[picked] = [member for member in group if member != picked and feasible(member)]
            place(picked, skill)
            dependencies.append(picked)
        visiting.pop()
        if skill not in placed and not any(c.get("skill") == skill for c in plan.conflicts):
            waiting = tuple(dict.fromkeys(dep for dep in dependencies if dep not in done))
            placed[skill] = Step(skill, _status(skill, availability, done), because, waiting)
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
    require_runnable: bool = False,
) -> list[dict[str, str]]:
    """The violations of a proposed order (by the model or the owner): an unknown, repeated or unavailable skill, a skill placed before something it
    needs, an any-of group with no valid member before it and, with `require_runnable`, a step that depends on a skill that can only be recommended. A
    skill that is itself invalid does not satisfy anything after it. An empty list is a valid composition; it says nothing about whether the Business
    Platform will let a step start."""
    violations: list[dict[str, str]] = []
    before: set[str] = set(done)
    seen: set[str] = set()
    for skill in sequence:
        if skill not in catalogue:
            violations.append({"kind": UNKNOWN_SKILL, "skill": skill})
            continue
        if skill in seen:
            violations.append({"kind": "DUPLICATE_STEP", "skill": skill})
            continue
        seen.add(skill)
        status = _status(skill, availability, done) if availability is not None else None
        if status in UNAVAILABLE_STATES and skill not in done:
            violations.append({"kind": UNAVAILABLE_PREREQUISITE, "skill": skill, "status": str(status)})
        info = catalogue[skill]
        violations += [{"kind": "NEEDS_FIRST", "skill": skill, "needs": need} for need in info.needs if need not in before]
        violations += [
            {"kind": ANY_OF_UNSATISFIABLE, "skill": skill, "group": "|".join(group)}
            for group in info.any_of
            if not before & set(group)
        ]
        if require_runnable and availability is not None:
            for dependency in (*info.needs, *(member for group in info.any_of for member in group)):
                if dependency in before and dependency not in done and availability.get(dependency) == RECOMMEND_ONLY:
                    violations.append({"kind": "DEPENDS_ON_RECOMMEND_ONLY", "skill": skill, "needs": dependency})
        if status not in UNAVAILABLE_STATES or skill in done:
            before.add(skill)
    return violations


def invalid_skills(
    catalogue: Mapping[str, SkillInfo],
    sequence: Sequence[str],
    *,
    done: Collection[str] = (),
    availability: Mapping[str, str] | None = None,
) -> set[str]:
    """The skills a rejected composition cannot stand behind: the ones `validate_sequence` found a violation for. A valid composition has none."""
    return {item["skill"] for item in validate_sequence(catalogue, sequence, done=done, availability=availability)}


_SENTENCE_END = re.compile(r"(?<=[.!?\u0964\u0965])\s+|\n+")
# a sentence that opens by leaning on what came before it: kept alone after the thing it leaned on is removed, it reads as a fragment
_DEPENDENT_OPENING = re.compile(
    r"^\s*(?:[-*\d.)]+\s*)?(?:then|next|after that|afterwards|finally|also|and|but|so|therefore|this|that|these|those|it|they|which|"
    r"second(?:ly)?|third(?:ly)?|once (?:that|this|it)|with that|in that case|for that|to do that|that way|meanwhile)\b",
    re.IGNORECASE,
)
MINIMUM_KEPT_SHARE = (
    0.25  # what is left must still be a real part of the advice, or it is a stray fragment and nothing is given back
)


def _fold(text: str) -> str:
    """Lower-case words separated by single spaces; a combining mark stays with its word (Indic scripts)."""
    kept = "".join(ch if unicodedata.category(ch)[0] in "LNM" else " " for ch in (text or "").lower())
    return " ".join(kept.split())


def without_sentences_naming(text: str, skills: Collection[str], phrases: Collection[str] = ()) -> str:
    """The advice that stands without the rejected recommendation, or "" when nothing coherent is left. A sentence that names one of `skills` (by its words,
    `LISTINGS_AND_CITATIONS` as "listings and citations") is removed; so is a sentence that only leans on a removed one ("Then ...", "This ...", "It ..."),
    and a lead-in that introduced what was removed (a sentence ending in a colon). What remains is kept in its own order, and it is given back only when it
    is a whole thought (at least one full sentence) and still most of what was said, never a few stray lines."""
    names = [skill.replace("_", " ").lower() for skill in skills]
    parts = [part.strip() for part in _SENTENCE_END.split(text.strip()) if part.strip()]
    folded_phrases = [f" {_fold(phrase)} " for phrase in phrases if _fold(phrase)]
    removed = [
        any(name in part.lower() for name in names) or any(phrase in f" {_fold(part)} " for phrase in folded_phrases)
        for part in parts
    ]
    for position, part in enumerate(parts):
        if removed[position]:
            continue
        leans = position > 0 and removed[position - 1] and _DEPENDENT_OPENING.match(part) is not None
        orphan_lead_in = part.endswith(":") and all(removed[position + 1 :] or [True])
        if leans or orphan_lead_in:
            removed[position] = True
    kept = [part for part, gone in zip(parts, removed, strict=True) if not gone]
    result = " ".join(kept)
    if not kept or not re.search(r"[.!?\u0964\u0965]$", kept[-1]) or len(result) < MINIMUM_KEPT_SHARE * len(" ".join(parts)):
        return ""
    return result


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
    """An OPTIONAL retrieval aid: skills whose own description shares words with the objective, with the shared words as the reason. It is a keyword
    match in the words of one language and **never an authoritative decision**: `NO_KEYWORD_MATCH` does not mean no skill fits (a paraphrase, another
    language or an ambiguous objective shares no word), so the professional's model, reading the compact catalogue, decides whether anything fits."""
    wanted = _words(objective)
    scored = []
    for skill, info in catalogue.items():
        shared = sorted(wanted & _words(f"{skill.replace('_', ' ')} {info.line}"))
        if shared:
            scored.append((len(shared), skill, shared))
    scored.sort(key=lambda item: (-item[0], item[1]))
    chosen = scored[:limit]
    if not chosen:
        return {"match": NO_KEYWORD_MATCH, "authoritative": False, "skills": [], "reasons": {}}
    names = [skill for _, skill, _ in chosen]
    extra: list[str] = []
    if include_prerequisites:
        for skill in names:
            for need in catalogue[skill].needs:
                if need not in names and need not in extra:
                    extra.append(need)
    return {
        "match": KEYWORD_MATCH,
        "authoritative": False,
        "skills": names,
        "prerequisites": extra,
        "reasons": {skill: shared for _, skill, shared in chosen},
    }


def compact_catalogue(
    catalogue: Mapping[str, SkillInfo], availability: Mapping[str, str], *, line_characters: int = 110
) -> list[dict[str, str]]:
    """The whole professional manifest in a form small enough to show the model every turn: skill id, a one-line purpose and its executable status. The
    model reads it to find what is relevant, in any phrasing or language; prerequisites are not repeated here (the planner supplies them for the skills the
    model names). Its size is measured by `catalogue_size`."""
    return [
        {"skillId": skill, "does": " ".join(info.line.split())[:line_characters], "status": availability.get(skill, UNKNOWN)}
        for skill, info in sorted(catalogue.items())
    ]


def catalogue_size(entries: Sequence[Mapping[str, str]]) -> dict[str, int]:
    """Characters of the catalogue as compact JSON and a token estimate (four characters a token, the same rule the request-size measurements used)."""
    text = json.dumps(list(entries), ensure_ascii=False, separators=(",", ":"))
    return {"skills": len(entries), "characters": len(text), "estimatedTokens": -(-len(text) // 4)}


def skill_plan_check(
    catalogue: Mapping[str, SkillInfo],
    availability: Callable[[], Mapping[str, str]],
    done: Callable[[], Collection[str]],
) -> Callable[[object], list[str]]:
    """A step check for the employed policy: what the model proposes about skills is governed by the planner, not by the model's own say-so. A PLAN that names
    candidate skills must be a valid composition (known and available skills, every prerequisite earlier or done, a member of each any-of group) and its
    goals must have no unresolved conflict; otherwise the proposal is refused with a reason the model is told and may repair. Whether a step may actually start
    remains the Business Platform's decision."""

    def check(step: object) -> list[str]:
        candidates = [str(skill) for skill in (getattr(step, "candidate_skills", ()) or ())]
        if getattr(step, "action", None) != "PLAN" or not candidates:
            return []
        status, finished = availability(), done()
        if validate_sequence(catalogue, candidates, done=finished, availability=status):
            return ["SKILL_PLAN_INVALID"]
        if not plan_for(catalogue, candidates, availability=status, done=finished).ok:
            return ["SKILL_PLAN_CONFLICT"]
        return []

    def detail(step: object) -> list[str]:
        candidates = [str(skill) for skill in (getattr(step, "candidate_skills", ()) or ())]
        if getattr(step, "action", None) != "PLAN" or not candidates:
            return []
        status, finished = availability(), done()
        found = [
            (item["kind"], item["skill"], item.get("needs", ""))
            for item in validate_sequence(catalogue, candidates, done=finished, availability=status)
        ]
        found += [
            (str(item.get("kind", "CONFLICT")), str(item.get("skill", "")), "")
            for item in plan_for(catalogue, candidates, availability=status, done=finished).conflicts
        ]
        words = (":".join(part for part in item if part) for item in found)
        return [re.sub(r"[^A-Z0-9_:]", "_", word.upper())[:64] for word in words]

    check.detail = detail  # type: ignore[attr-defined]
    return check


__all__ = [
    "ANY_OF_UNSATISFIABLE",
    "CYCLE",
    "DONE",
    "KEYWORD_MATCH",
    "NEEDS_PREREQUISITES",
    "NO_KEYWORD_MATCH",
    "RECOMMEND_ONLY",
    "UNAVAILABLE_PREREQUISITE",
    "UNKNOWN_SKILL",
    "Plan",
    "Step",
    "catalogue_size",
    "compact_catalogue",
    "invalid_skills",
    "plan_for",
    "replan",
    "shortlist",
    "skill_plan_check",
    "validate_sequence",
    "without_sentences_naming",
]

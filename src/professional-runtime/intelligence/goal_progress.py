# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R029 (D1: objective to plan binding, goal-driven) and the Founder's 2026-12-26 direction (goal-driven intelligence)
# Constitutional basis: C-059, C-101
"""Where each confirmed goal stands, derived from the records the platform already holds, and the next meaningful thing to do about it.

This is NOT a goal store and not a second state machine. Goals, their decisions, approvals and verified outcomes live in the Business Platform, which stays
authoritative; this module only reads what the platform served (the goal entries with their baseline, target, measure and skill; the skill readiness it
reports; the skills with a verified outcome; the ledger's observed outcomes) and organises it for the professional's reasoner so that conversation, skill
choice and questions are driven by the goal. It names no profession and no skill: the skill catalogue and the readiness come in as data. A state here is a
reading, never an approval, never a completion the platform has not recorded, and never an authority to act.

States: NEEDS_DEFINITION (the goal lacks something to be measured against: ask for exactly that), NOT_STARTED, IN_PROGRESS (some prerequisite has a verified
outcome), BLOCKED (the planner finds an unresolved conflict: say what blocks it), RECOMMEND_ONLY (the next step can be advised but not started),
TARGET_MET (a platform-observed outcome for the goal's own measure meets its target: to be reviewed with the owner, not announced as done), NEEDS_REVISION
(no route to the goal exists with what is available: revise the goal or choose another way, with the owner).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from intelligence.skill_planning import plan_for
from intelligence.skill_readiness import RECOMMEND_ONLY as SKILL_RECOMMEND_ONLY
from intelligence.skill_readiness import RUNNABLE_NOW, SkillInfo

NEEDS_DEFINITION, NOT_STARTED, IN_PROGRESS, BLOCKED = "NEEDS_DEFINITION", "NOT_STARTED", "IN_PROGRESS", "BLOCKED"
RECOMMEND_ONLY, TARGET_MET, NEEDS_REVISION = "RECOMMEND_ONLY", "TARGET_MET", "NEEDS_REVISION"
MAXIMUM_GOALS = 5
DEFINITION = ("baseline", "target", "measure")
_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def _number(value: object) -> float | None:
    match = _NUMBER.search(str(value)) if value is not None else None
    return float(match.group(0).replace(",", "")) if match else None


def _missing(goal: Mapping[str, Any]) -> list[str]:
    return [name for name in DEFINITION if goal.get(name) in (None, "")]


def _met(goal: Mapping[str, Any], outcomes: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    """A platform-observed outcome for the goal's own measure that reaches its target (the direction is the target's side of the baseline)."""
    target, baseline, measure = (
        _number(goal.get("target")),
        _number(goal.get("baseline")),
        str(goal.get("measure") or "").casefold(),
    )
    if target is None or not measure:
        return None
    for outcome in outcomes:
        value = _number(outcome.get("value", outcome.get("actual")))
        if value is None or str(outcome.get("metric") or "").casefold() != measure:
            continue
        rising = baseline is None or target >= baseline
        if (value >= target) if rising else (value <= target):
            return outcome
    return None


def _refine_next(reading: dict[str, Any], skill: str | None, gaps: Mapping[str, Sequence[str]], pending: Collection[str]) -> None:
    """What stands in the way, in the order the professional should deal with it, and the one next move that follows. A missing definition outranks all of
    it (ask), then an approval the owner has not given (wait, never propose again), then a knowledge gap that obstructs the skill (acquire it before
    advising on it), then the planned step."""
    blockers: list[dict[str, str]] = []
    state = reading.get("state")
    if state == NEEDS_DEFINITION:
        blockers += [{"kind": "MISSING_INFORMATION", "about": str(item)} for item in reading.get("missing", [])]
    for item in reading.get("blockedBy", []):
        blockers.append(
            {
                "kind": "SKILL_DEPENDENCY" if item.get("kind") != "UNAVAILABLE_PREREQUISITE" else "UNAVAILABLE",
                "skill": str(item.get("skill", "")),
            }
        )
    step = str((reading.get("next") or {}).get("skill") or "") or None
    relevant = [item for item in dict.fromkeys((step, skill)) if item]  # the step about to be advised, then the goal's own skill
    waiting = next((item for item in relevant if item in pending), None)
    gapped = next((item for item in relevant if gaps.get(item)), None)
    if waiting and state != TARGET_MET:
        blockers.append({"kind": "APPROVAL_PENDING", "skill": waiting})
        reading["next"] = {"kind": "WAIT_FOR_APPROVAL", "skill": waiting}
    elif gapped and state in (NOT_STARTED, IN_PROGRESS, RECOMMEND_ONLY):
        blockers += [{"kind": "KNOWLEDGE_GAP", "about": str(item)} for item in gaps[gapped][:3]]
        reading["next"] = {"kind": "ACQUIRE_KNOWLEDGE", "about": str(gaps[gapped][0])}
    if blockers:
        reading["blockers"] = blockers[:5]


def goal_focus(
    goals: Sequence[Mapping[str, Any]],
    catalogue: Mapping[str, SkillInfo],
    availability: Mapping[str, str],
    verified: Collection[str] = (),
    outcomes: Sequence[Mapping[str, Any]] = (),
    gaps_by_skill: Mapping[str, Sequence[str]] | None = None,
    pending_skills: Collection[str] = (),
) -> list[dict[str, Any]]:
    """One compact reading per confirmed goal, most urgent first (a goal that needs defining, then blocked, then the rest), at most `MAXIMUM_GOALS`. It is
    the four questions answered from records: what the professional is trying to achieve (the goal and its measure), where it stands (the state and its
    evidence), what stands in the way (blockers), and what to do next (one move). `gaps_by_skill` are the knowledge dimensions still uncovered for a skill and
    `pending_skills` the skills with a proposal awaiting the owner."""
    readings: list[dict[str, Any]] = []
    for goal in goals:
        goal_id = str(goal.get("id") or "")
        if not goal_id:
            continue
        skill = str(goal["skill"]) if goal.get("skill") else None
        reading: dict[str, Any] = {"goalId": goal_id, "line": goal.get("line"), "skill": skill}
        missing = _missing(goal)
        met = _met(goal, outcomes)
        if met is not None:
            reading |= {
                "state": TARGET_MET,
                "next": {"kind": "REVIEW_WITH_OWNER"},
                "evidence": {"metric": met.get("metric"), "value": met.get("value")},
            }
        elif missing:
            reading |= {"state": NEEDS_DEFINITION, "next": {"kind": "ASK", "about": missing[0]}, "missing": missing}
        elif skill is None or skill not in catalogue:
            reading |= {
                "state": NEEDS_REVISION,
                "reason": "no skill of the professional serves this goal",
                "next": {"kind": "REVISE_WITH_OWNER"},
            }
        else:
            plan = plan_for(catalogue, [skill], availability=availability, done=set(verified))
            if not plan.ok:
                kinds = sorted({str(item["kind"]) for item in plan.conflicts})
                reading |= {
                    "state": BLOCKED,
                    "blockedBy": plan.conflicts[:3],
                    "reason": ", ".join(kinds),
                    "next": {"kind": "EXPLAIN_BLOCK_AND_OFFER_ALTERNATIVE"},
                }
                if "UNAVAILABLE_PREREQUISITE" in kinds or "ANY_OF_UNSATISFIABLE" in kinds:
                    reading["state"] = NEEDS_REVISION
                    reading["next"] = {"kind": "REVISE_WITH_OWNER"}
            else:
                order = plan.order
                startable = plan.can_start_now()
                done_steps = [step.skill for step in plan.steps if step.status == "DONE"]
                reading["plan"] = order
                if startable:
                    reading |= {
                        "state": IN_PROGRESS if done_steps else NOT_STARTED,
                        "next": {"kind": "PROPOSE_SKILL", "skill": startable[0]},
                    }
                else:
                    first = next((step for step in plan.steps if step.status != "DONE"), None)
                    waiting = availability.get(first.skill) if first else None
                    reading |= {
                        "state": RECOMMEND_ONLY if waiting == SKILL_RECOMMEND_ONLY else IN_PROGRESS,
                        "next": {"kind": "ADVISE_NEXT_STEP", "skill": first.skill if first else skill},
                    }
                if done_steps:
                    reading["verifiedSteps"] = done_steps
        _refine_next(reading, skill, gaps_by_skill or {}, pending_skills)
        readings.append(reading)
    rank = {NEEDS_DEFINITION: 0, BLOCKED: 1, NEEDS_REVISION: 1}
    readings.sort(key=lambda item: (rank.get(str(item["state"]), 2), item["goalId"]))
    return readings[:MAXIMUM_GOALS]


def availability_of(skill_views: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """Each admitted skill's executable status as the platform-derived skill views report it."""
    return {str(view["skillId"]): str(view.get("execution", "")) for view in skill_views if view.get("skillId")}


__all__ = [
    "BLOCKED",
    "IN_PROGRESS",
    "MAXIMUM_GOALS",
    "NEEDS_DEFINITION",
    "NEEDS_REVISION",
    "NOT_STARTED",
    "RECOMMEND_ONLY",
    "RUNNABLE_NOW",
    "TARGET_MET",
    "availability_of",
    "goal_focus",
]

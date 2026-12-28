# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R029, R041 to R048 (goal-driven professional intelligence; Founder direction 2026-12-26)
# Constitutional basis: C-059, C-101
"""Where each confirmed goal stands, from the records the platform already holds, and the moves open to the professional.

This is NOT a goal store and not a second state machine. Goals, their revisions, decisions, approvals, verified outcomes and readiness live in the Business
Platform, which stays authoritative; this module reads what the platform served and organises it. It is authoritative *context* for the professional's reasoner,
not a substitute for its judgement: it offers the moves that are open (`options`, with a default order) and the signals the reasoner weighs (deadline,
the owner's priority, how long the goal has waited); the reasoner chooses among them, or another permissible action, and gives its reason; deterministic checks
then validate the proposal, its readiness, its authority and its evidence. It names no profession and no skill.

What it will and will not conclude.
* Skill completion is not business outcome achievement. Verified skills show work done; only an accepted, observed outcome for the goal's own measure can show a target met.
* An outcome counts for a goal only when it is bound to it: the same goal (and revision), or else the same skill, metric and unit; measured after the goal was
  confirmed; and not stale for the goal's cadence. Anything else is listed as rejected, with the reason, and establishes nothing.
* When planned work is complete and the target is not met, the move is to reassess with the owner, never to repeat the same work automatically.
* An objective that is qualitative, incomplete or ambiguous is read as it is: no measurement is invented, and the move is to agree what success looks like.
* Knowledge gaps and pending approvals count against a goal only when they are scoped to it (its id or workstream); unscoped ones establish nothing about it.
* No goal starves: goals are ordered by urgency, deadline, the owner's priority and how long they have waited, and every goal is at least listed.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from intelligence.contribution import contribution, observed_change
from intelligence.skill_planning import plan_for
from intelligence.skill_readiness import RECOMMEND_ONLY as SKILL_RECOMMEND_ONLY
from intelligence.skill_readiness import RUNNABLE_NOW, SkillInfo

NEEDS_DEFINITION, NOT_STARTED, IN_PROGRESS, BLOCKED = "NEEDS_DEFINITION", "NOT_STARTED", "IN_PROGRESS", "BLOCKED"
RECOMMEND_ONLY, TARGET_MET, NEEDS_REVISION = "RECOMMEND_ONLY", "TARGET_MET", "NEEDS_REVISION"
WORK_DONE_AWAITING_EVIDENCE, TARGET_NOT_MET_REASSESS, QUALITATIVE_REVIEW = (
    "WORK_DONE_AWAITING_EVIDENCE",
    "TARGET_NOT_MET_REASSESS",
    "QUALITATIVE_REVIEW",
)
MAXIMUM_GOALS = 5
MAXIMUM_OTHERS = 10
MAXIMUM_OPTIONS = 4
STALENESS = {"DAILY": 3, "WEEKLY": 14, "MONTHLY": 62, "QUARTERLY": 120}
DEFAULT_STALENESS_DAYS = 90
PRIORITY_RANK = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _numbers(value: object) -> list[str]:
    return _NUMBER.findall(str(value)) if value is not None else []


_AMBIGUOUS_WORDS = re.compile(
    r"\b(or|to|between|about|around|roughly|approximately|approx|maybe|ish)\b|[~–—]|\d\s*-\s*\d", re.IGNORECASE
)


def _number(value: object) -> float | None:
    """A single unambiguous number, else None: a range, an alternative, an approximation or two figures is not read as one of its numbers."""
    found = _numbers(value)
    if len(found) != 1 or _AMBIGUOUS_WORDS.search(str(value)):
        return None
    return float(found[0].replace(",", ""))


def _ambiguous_number(value: object) -> bool:
    """Text that carries digits yet does not give one clear number."""
    return bool(_numbers(value)) and _number(value) is None


def _moment(value: object) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _unit(value: object) -> str:
    return " ".join(str(value or "").casefold().split())


def accept_outcome(
    goal: Mapping[str, Any], outcome: Mapping[str, Any], now: datetime, claimed_by: str | None = None
) -> tuple[bool, str]:
    """Whether an observed outcome may count as evidence for this goal, and why not. Binding first (this goal and revision, or its skill, metric and unit,
    and for an outcome naming no goal only the one goal that claims it), then the measure and unit, then the time: after the goal was confirmed and not
    stale for its cadence."""
    ref = outcome.get("goalRef")
    if ref and str(ref) != str(goal.get("id")):
        return False, "OTHER_GOAL"
    if outcome.get("goalRevision") and goal.get("revision") and str(outcome["goalRevision"]) != str(goal["revision"]):
        return False, "REVISION_MISMATCH"
    if not ref and not (outcome.get("skill") and goal.get("skill") and str(outcome["skill"]) == str(goal["skill"])):
        return False, "UNBOUND"
    if str(outcome.get("metric") or "").casefold() != str(goal.get("measure") or "").casefold() or not goal.get("measure"):
        return False, "OTHER_METRIC"
    if goal.get("unit") and _unit(outcome.get("unit")) != _unit(goal.get("unit")):
        return False, "UNIT_MISMATCH"
    # Population and the kind of count are part of what a measure is: when the goal and the outcome both say them and they differ, the numbers are not
    # comparable (WC229-R018). A side that does not say leaves the check where it was.
    if goal.get("population") and outcome.get("population") and _unit(goal["population"]) != _unit(outcome["population"]):
        return False, "POPULATION_MISMATCH"
    if goal.get("countKind") and outcome.get("countKind") and _unit(goal["countKind"]) != _unit(outcome["countKind"]):
        return False, "COUNT_KIND_MISMATCH"
    if not ref and claimed_by != str(goal.get("id")):
        return False, "OTHER_GOAL" if claimed_by else "AMBIGUOUS_GOAL"
    if _number(outcome.get("value", outcome.get("actual"))) is None:
        return False, "NOT_NUMERIC"
    measured = _moment(outcome.get("computedAt"))
    if measured is None:
        return False, "UNDATED"
    confirmed = _moment(goal.get("confirmedAt"))
    if confirmed is not None and measured < confirmed:
        return False, "BEFORE_GOAL"
    if measured > now + timedelta(minutes=5):
        return False, "FUTURE"
    if now - measured > timedelta(days=STALENESS.get(str(goal.get("cadence") or "").upper(), DEFAULT_STALENESS_DAYS)):
        return False, "STALE"
    return True, ""


def _reaches(goal: Mapping[str, Any], outcome: Mapping[str, Any]) -> bool:
    target, baseline = _number(goal.get("target")), _number(goal.get("baseline"))
    value = _number(outcome.get("value", outcome.get("actual")))
    if target is None or value is None:
        return False
    return value >= target if baseline is None or target >= baseline else value <= target


def _definition(goal: Mapping[str, Any]) -> tuple[str, list[str]]:
    """NUMERIC (baseline, a numeric target and a measure), QUALITATIVE (a stated target that is not a number: success is judged with the owner) or
    INCOMPLETE, with what is missing. No number is demanded of an objective that is not numeric and none is invented."""
    if goal.get("target") in (None, ""):
        return "INCOMPLETE", ["target", "baseline", "measure"]
    if _number(goal.get("target")) is None:
        # a one- or two-word target ("more", "better") or a range or approximation ("3 or 4", "10-15") is ambiguous, not a stated outcome
        if _ambiguous_number(goal["target"]):
            return "INCOMPLETE", ["target"]
        return ("QUALITATIVE", []) if len(str(goal["target"]).split()) >= 3 else ("INCOMPLETE", ["target"])
    missing = [
        name
        for name in ("baseline", "measure")
        if goal.get(name) in (None, "") or (name == "baseline" and _ambiguous_number(goal[name]))
    ]
    return ("INCOMPLETE", missing) if missing else ("NUMERIC", [])


def _scoped(goal: Mapping[str, Any], entry: Mapping[str, Any]) -> bool:
    if entry.get("goalRef") is not None and str(entry["goalRef"]) == str(goal.get("id")):
        return True
    return bool(goal.get("workstreamRef")) and str(entry.get("workstreamRef") or "") == str(goal["workstreamRef"])


def _options(reading: dict[str, Any], waiting: str | None, gapped: str | None, gaps: Sequence[str]) -> list[dict[str, str]]:
    """The moves open now, in a default order the reasoner may override, each with why. Not a sequence it must follow."""
    state, options = str(reading["state"]), []
    if state == NEEDS_DEFINITION:
        options.append(
            {
                "kind": "ASK",
                "about": str(reading["missing"][0]),
                "why": "the goal cannot be pursued or judged until this is agreed",
            }
        )
    if waiting and state != TARGET_MET:
        options.append({"kind": "WAIT_FOR_APPROVAL", "skill": waiting, "why": "a proposal for it is already with the owner"})
    if gapped and state in (NOT_STARTED, IN_PROGRESS, RECOMMEND_ONLY):
        options.append({"kind": "ACQUIRE_KNOWLEDGE", "about": str(gaps[0]), "why": "knowledge the objective needs is missing"})
    nxt = reading.get("next") or {}
    if nxt and options and options[0].get("kind") == nxt.get("kind") and options[0].get("about") == nxt.get("about"):
        nxt = {}  # the same move is already listed once: say it once
    if nxt and not (waiting and state != TARGET_MET):
        options.append({**{k: str(v) for k, v in nxt.items()}, "why": "the plan's next step toward the goal"})
    elif nxt and state == TARGET_MET:
        options.append({**{k: str(v) for k, v in nxt.items()}, "why": "an observed result meets the target"})
    return options[:MAXIMUM_OPTIONS]


def _claims(goals: Sequence[Mapping[str, Any]], outcomes: Sequence[Mapping[str, Any]]) -> dict[int, str | None]:
    """Which one goal an outcome that names no goal belongs to: among goals with its skill, metric and unit, the single most recently confirmed one.
    Two candidates confirmed at the same moment (or neither dated) make it ambiguous, and an ambiguous outcome belongs to no goal."""
    claimed: dict[int, str | None] = {}
    for index, outcome in enumerate(outcomes):
        if outcome.get("goalRef"):
            continue
        candidates = [
            goal
            for goal in goals
            if goal.get("id")
            and outcome.get("skill")
            and str(goal.get("skill") or "") == str(outcome["skill"])
            and str(goal.get("measure") or "").casefold() == str(outcome.get("metric") or "").casefold()
            and (not goal.get("unit") or _unit(goal["unit"]) == _unit(outcome.get("unit")))
        ]
        stamped = sorted(((_moment(goal.get("confirmedAt")) or _EPOCH, str(goal["id"])) for goal in candidates), reverse=True)
        unique = len(stamped) == 1 or (len(stamped) > 1 and stamped[0][0] != stamped[1][0] and stamped[0][0] != _EPOCH)
        claimed[index] = stamped[0][1] if stamped and unique else None
    return claimed


def _value_of(outcome: Mapping[str, Any]) -> object:
    return outcome.get("value", outcome.get("actual"))


def _own(entry: object, goal: Mapping[str, Any]) -> bool:
    return isinstance(entry, Mapping) and _scoped(goal, entry)


def _read_one(
    goal: Mapping[str, Any],
    catalogue: Mapping[str, SkillInfo],
    availability: Mapping[str, str],
    verified: Collection[Any],
    outcomes: Sequence[Mapping[str, Any]],
    claimed: Mapping[int, str | None],
    gaps: Sequence[str],
    pending: Sequence[Mapping[str, Any]],
    now: datetime,
) -> dict[str, Any]:
    goal_id = str(goal["id"])
    skill = str(goal["skill"]) if goal.get("skill") else None
    reading: dict[str, Any] = {"goalId": goal_id, "line": goal.get("line"), "skill": skill}
    for key in ("priority", "deadline"):
        if goal.get(key):
            reading[key] = goal[key]
    kind, missing = _definition(goal)
    reading["measurement"] = kind
    # verified skills are the platform's records of work: a skill verified for the business counts as a prerequisite, but the goal's own skill counts as
    # done for it only when the record is scoped to this goal or its workstream
    prerequisites = {str(entry["skill"] if isinstance(entry, Mapping) else entry) for entry in verified if entry}
    prerequisites.discard(str(skill))
    own_done = any(_own(entry, goal) and str(entry.get("skill")) == skill for entry in verified)
    accepted, rejected = [], []
    if kind == "NUMERIC":
        for index, outcome in enumerate(outcomes):
            ok, why = accept_outcome(goal, outcome, now, claimed.get(index))
            if ok:
                accepted.append(outcome)
            else:
                rejected.append({"metric": outcome.get("metric"), "why": why})
    accepted.sort(key=lambda row: _moment(row.get("computedAt")) or _EPOCH)
    latest = accepted[-1] if accepted else None
    if kind == "NUMERIC" and goal.get("measure"):
        # An observed change and the professional's part in it are different claims (WC229-R018): the change needs comparable windows, and an executed
        # action that ended before the later window is only an association, never a cause.
        change = observed_change(accepted, str(goal["measure"]))
        reading["observedChange"] = str(change["state"])
        actions = [
            {"id": entry.get("id") or entry.get("skill"), "completedAt": entry.get("completedAt") or entry.get("verifiedAt")}
            for entry in verified
            if isinstance(entry, Mapping) and _own(entry, goal) and str(entry.get("skill")) == skill
        ]
        reading["contribution"] = str(contribution(change, actions)["claim"])
    # whether the platform has observed an outcome for this goal: an owner's own figure in conversation is never one
    reading["observedOutcome"] = "OBSERVED" if latest is not None else "NONE"
    if rejected:
        reading["evidenceRejected"] = [{"metric": str(item.get("metric")), "why": str(item["why"])} for item in rejected[:3]]
    waiting_skill = next((str(item.get("skill")) for item in pending if _scoped(goal, item) and item.get("skill")), None)
    if latest is not None and _reaches(goal, latest):
        met = latest
        reading |= {
            "state": TARGET_MET,
            "next": {"kind": "REVIEW_WITH_OWNER"},
            "evidence": {"metric": met.get("metric"), "value": _value_of(met)},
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
        plan = plan_for(catalogue, [skill], availability=availability, done=prerequisites | ({skill} if own_done else set()))
        done_steps = [step.skill for step in plan.steps if step.status == "DONE"]
        if done_steps:
            reading["verifiedSteps"] = done_steps
        if not plan.ok:
            kinds = sorted({str(item["kind"]) for item in plan.conflicts})
            reading |= {
                "state": BLOCKED,
                "blockedBy": plan.conflicts[:3],
                "reason": ", ".join(kinds),
                "next": {"kind": "EXPLAIN_BLOCK_AND_OFFER_ALTERNATIVE"},
            }
            if "UNAVAILABLE_PREREQUISITE" in kinds or "ANY_OF_UNSATISFIABLE" in kinds:
                reading |= {"state": NEEDS_REVISION, "next": {"kind": "REVISE_WITH_OWNER"}}
        elif own_done:
            # the planned work is complete: whether the business result followed is a separate question, answered only by accepted evidence
            if kind == "QUALITATIVE":
                reading |= {"state": QUALITATIVE_REVIEW, "next": {"kind": "REVIEW_WITH_OWNER"}}
            elif latest is not None:
                reading |= {
                    "state": TARGET_NOT_MET_REASSESS,
                    "next": {"kind": "REASSESS_WITH_OWNER"},
                    "evidence": {"metric": latest.get("metric"), "value": _value_of(latest)},
                }
            else:
                reading |= {"state": WORK_DONE_AWAITING_EVIDENCE, "next": {"kind": "WAIT_FOR_EVIDENCE"}}
        else:
            startable = plan.can_start_now()
            reading["plan"] = plan.order
            if startable:
                reading |= {
                    "state": IN_PROGRESS if done_steps else NOT_STARTED,
                    "next": {"kind": "PROPOSE_SKILL", "skill": startable[0]},
                }
            else:
                first = next((step for step in plan.steps if step.status != "DONE"), None)
                state = RECOMMEND_ONLY if first and availability.get(first.skill) == SKILL_RECOMMEND_ONLY else IN_PROGRESS
                reading |= {"state": state, "next": {"kind": "ADVISE_NEXT_STEP", "skill": first.skill if first else skill}}
    step = str((reading.get("next") or {}).get("skill") or "") or None
    waiting = waiting_skill
    gapped = gaps[0] if gaps else None
    blockers: list[dict[str, str]] = [{"kind": "MISSING_INFORMATION", "about": str(item)} for item in reading.get("missing", [])]
    for item in reading.get("blockedBy", []):
        blockers.append(
            {
                "kind": "UNAVAILABLE" if item.get("kind") == "UNAVAILABLE_PREREQUISITE" else "SKILL_DEPENDENCY",
                "skill": str(item.get("skill", "")),
            }
        )
    if waiting and reading["state"] != TARGET_MET:
        blockers.append({"kind": "APPROVAL_PENDING", "skill": waiting})
    if gapped and reading["state"] in (NOT_STARTED, IN_PROGRESS, RECOMMEND_ONLY):
        blockers += [{"kind": "KNOWLEDGE_GAP", "about": str(item)} for item in gaps[:3]]
    if blockers:
        reading["blockers"] = blockers[:5]
    options = _options(reading, waiting, gapped if reading["state"] in (NOT_STARTED, IN_PROGRESS, RECOMMEND_ONLY) else None, gaps)
    # the default move follows the order of the options; the reasoner may weigh the signals and choose another permissible one
    if options:
        reading["next"] = {key: value for key, value in options[0].items() if key != "why"}
        reading["options"] = options
    del step
    return reading


def goal_focus(
    goals: Sequence[Mapping[str, Any]],
    catalogue: Mapping[str, SkillInfo],
    availability: Mapping[str, str],
    verified: Collection[Any] = (),
    outcomes: Sequence[Mapping[str, Any]] = (),
    gaps_by_goal: Mapping[str, Sequence[str]] | None = None,
    pending: Sequence[Mapping[str, Any]] = (),
    now: datetime | None = None,
    attended: Mapping[str, datetime] | None = None,
) -> list[dict[str, Any]]:
    """One reading per confirmed goal as authoritative context for the reasoner: the four questions answered from records (what is being achieved, where it
    stands, what is in the way, what moves are open). `gaps_by_goal` and `pending` (entries carrying `goalRef` or `workstreamRef`) are scoped to a goal or they
    count for nothing. Goals are ordered by urgency, an approaching deadline, the owner's priority and how long each has waited, so none starves; the first
    `MAXIMUM_GOALS` are read in full and the rest are still listed by state."""
    moment = now or datetime.now(UTC)
    claimed = _claims(goals, outcomes)
    readings: list[dict[str, Any]] = []
    for goal in goals:
        if not goal.get("id"):
            continue
        reading = _read_one(
            goal,
            catalogue,
            availability,
            verified,
            outcomes,
            claimed,
            list((gaps_by_goal or {}).get(str(goal["id"]), ())),
            pending,
            moment,
        )
        deadline = _moment(goal.get("deadline"))
        if deadline is not None:
            reading["deadlineInDays"] = (deadline - moment).days
        readings.append(reading)

    def key(item: Mapping[str, Any]) -> tuple[int, int, int, datetime, str]:
        soon = 0 if isinstance(item.get("deadlineInDays"), int) and item["deadlineInDays"] <= 14 else 1
        urgent = 0 if item["state"] in (NEEDS_DEFINITION, BLOCKED, NEEDS_REVISION, TARGET_NOT_MET_REASSESS) else 1
        waited = (attended or {}).get(str(item["goalId"])) or _EPOCH
        return soon, urgent, PRIORITY_RANK.get(str(item.get("priority") or "").upper(), 3), waited, str(item["goalId"])

    readings.sort(key=key)
    full = readings[:MAXIMUM_GOALS]
    rest = [
        {"goalId": item["goalId"], "state": item["state"], "summary": True}
        for item in readings[MAXIMUM_GOALS : MAXIMUM_GOALS + MAXIMUM_OTHERS]
    ]
    return [*full, *rest]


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
    "QUALITATIVE_REVIEW",
    "RECOMMEND_ONLY",
    "RUNNABLE_NOW",
    "TARGET_MET",
    "TARGET_NOT_MET_REASSESS",
    "WORK_DONE_AWAITING_EVIDENCE",
    "accept_outcome",
    "availability_of",
    "goal_focus",
]

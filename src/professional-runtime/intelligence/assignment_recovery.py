# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.8 (WC229-R041: each assignment composes from capabilities and every intermediate failure yields the stated recovery, holds dependants and never a false receipt)
# Constitutional basis: C-049, C-059, C-063
"""What an assignment looks like after one of its steps fails, from the assignment's own data.

An assignment is a recorded composition the professional MAY follow, not a workflow it must: capabilities can be skipped, revisited, combined or invoked on their own, and the planner never
reads this module to decide what to do. It is a lens for the recovery rule (hold dependants, never a false receipt) once the professional has chosen those steps.

The recovery rule: a failed step is recorded with its reason; its dependants are held, never skipped; independent steps continue; the owner is told which part is blocked
and why, as a closed reason, not prose; a step whose outcome is uncertain is not retried until it is reconciled; and a step is DONE only when it carries a receipt, so a
step reported done with none is refused rather than believed. The plan is changed only by a successor version, never in place. Nothing here names a capability or a
profession: steps are ids, and the recoveries are the assignment's data.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

DONE, FAILED, HELD, READY, SUBSTITUTED, UNCERTAIN, HANDED_OVER, INCONCLUSIVE, WAITING = (
    "DONE",
    "FAILED",
    "HELD",
    "READY",
    "SUBSTITUTED",
    "UNCERTAIN",
    "HANDED_OVER",
    "INCONCLUSIVE",
    "WAITING",
)
NO_RECEIPT = "DONE_WITHOUT_RECEIPT"
UNKNOWN_FAILURE = "UNKNOWN_FAILURE"
UNKNOWN_STEP = "UNKNOWN_STEP"
RETRY_BEFORE_RECONCILE = "RETRY_BEFORE_RECONCILE"
ASKED = "ASKED_ONCE"


@dataclass(frozen=True)
class Outcome:
    step: str
    state: str  # DONE | FAILED | UNCERTAIN
    receipt: str | None = None
    reason: str | None = None


@dataclass
class State:
    steps: dict[str, str] = field(default_factory=dict)
    blocked: list[dict[str, str]] = field(default_factory=list)
    substitutes: dict[str, str] = field(default_factory=dict)
    questions: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)
    stopped: bool = False
    plan_changed: bool = False
    held_by: dict[str, str] = field(default_factory=dict)


def _dependants(edges: Mapping[str, Sequence[str]], start: str) -> list[str]:
    found: list[str] = []
    frontier = [start]
    while frontier:
        current = frontier.pop()
        for step, after in edges.items():
            if current in after and step not in found:
                found.append(step)
                frontier.append(step)
    return found


def run(assignment: Mapping[str, Any], outcomes: Sequence[Outcome], reconciled: Sequence[str] = ()) -> State:
    """The state of every step. `reconciled` names uncertain steps whose outcome has since been settled as not done (only then may one be retried)."""
    edges = {step["id"]: list(step["after"]) for step in assignment["steps"]}
    recoveries: Mapping[str, Mapping[str, Any]] = assignment["recoveries"]
    by_step = {recovery["step"]: (code, recovery) for code, recovery in recoveries.items()}
    state = State(steps={step: WAITING for step in edges})
    for outcome in outcomes:
        if outcome.step not in edges:
            state.refused.append(UNKNOWN_STEP)
            continue
        if outcome.state == DONE:
            if not outcome.receipt:
                state.refused.append(f"{NO_RECEIPT}:{outcome.step}")
                continue
            if state.steps[outcome.step] in (UNCERTAIN,) and outcome.step not in reconciled:
                state.refused.append(f"{RETRY_BEFORE_RECONCILE}:{outcome.step}")
                continue
            state.steps[outcome.step] = DONE
            for released in [name for name, cause in state.held_by.items() if cause == outcome.step]:
                state.steps[released] = WAITING
                del state.held_by[released]
                state.blocked = [item for item in state.blocked if item != {"step": released, "reason": f"AFTER:{outcome.step}"}]
            state.blocked = [item for item in state.blocked if item["step"] != outcome.step]
            continue
        code, recovery = by_step.get(outcome.step, (None, None))
        reason = outcome.reason or ""
        if recovery is None or reason != code:
            state.steps[outcome.step] = FAILED if outcome.state == "FAILED" else UNCERTAIN
            state.blocked.append({"step": outcome.step, "reason": reason or UNKNOWN_FAILURE})
            _hold(state, edges, outcome.step, reason or UNKNOWN_FAILURE)
            continue
        action = recovery["action"]
        if action == "SUBSTITUTE":
            state.steps[outcome.step] = SUBSTITUTED
            state.substitutes[outcome.step] = recovery["substitute"]
        elif action == "ASK_ONCE":
            state.steps[outcome.step] = FAILED
            if outcome.step not in state.questions:
                state.questions.append(outcome.step)
            for held in recovery.get("holds", _dependants(edges, outcome.step)):
                state.steps[held] = HELD
            state.blocked.append({"step": outcome.step, "reason": code})
        elif action == "HAND_OVER":
            state.steps[outcome.step] = HANDED_OVER
            state.stopped = True
            state.blocked.append({"step": outcome.step, "reason": code})
            _hold(state, edges, outcome.step, code)
        elif action == "INCONCLUSIVE":
            state.steps[outcome.step] = INCONCLUSIVE
            state.plan_changed = False
            state.blocked.append({"step": outcome.step, "reason": code})
            _hold(state, edges, outcome.step, code)
        else:  # HOLD and RECONCILE
            state.steps[outcome.step] = UNCERTAIN if action == "RECONCILE" else HELD
            state.blocked.append({"step": outcome.step, "reason": code})
            _hold(state, edges, outcome.step, code)
    for step, after in edges.items():
        if state.steps[step] == WAITING and all(state.steps[a] in (DONE, SUBSTITUTED) for a in after) and not state.stopped:
            state.steps[step] = READY
    return state


def _hold(state: State, edges: Mapping[str, Sequence[str]], step: str, reason: str) -> None:
    for dependant in _dependants(edges, step):
        if state.steps[dependant] in (WAITING, READY):
            state.steps[dependant] = HELD
            state.held_by[dependant] = step
            state.blocked.append({"step": dependant, "reason": f"AFTER:{step}"})


__all__ = ["DONE", "FAILED", "HELD", "READY", "Outcome", "State", "run"]

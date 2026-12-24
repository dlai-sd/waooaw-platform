# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 (Story 6, R055; Founder finding 4)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-22
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 stop and revocation during an ACTIVE employed turn: an Emergency Stop or a revoked mandate lands between steps or while the model is
thinking, after dispatch, and nothing more is dispatched, executed or verified, whatever the dispatch-time held-skill snapshot said."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from test_wc225_dispatch_loop import Generation, mandate
from wc225_f_support import RAN, Verifier, body, build, run
from wc225_support import NOW, TOOLS, FakeDeclarations, synthetic_document, v2

from intelligence.semantic_classifier import GUARD_SCHEMA
from intelligence.verification_gate import VERDICT_SCHEMA
from intelligence.wiring import RuntimeKillSwitch
from planner_declaration import PlannerDeclaration
from trial_planner import StepResult
from trial_planner_runtime import TenantScope

VERDICT = {
    "schema": VERDICT_SCHEMA,
    "verdict": "VERIFIED",
    "observedAt": "2026-12-22T09:00:00Z",
    "evidenceRefs": ["ev-1"],
    "note": "",
}
FRESH = {"held_skills": [], "held_skills_at": NOW.isoformat(), "held_skills_max_age_seconds": 300}


def declaration() -> PlannerDeclaration:
    """Two observing/proposing steps on a non-costed capability, and a verifier of it."""
    document = synthetic_document("ALPHA")
    for entry in document["capabilities"]:
        if entry["capabilityId"] == "ALPHA_LOOKUP":
            entry["actions"] = ["OBSERVE", "PROPOSE"]
    document["capabilities"].append(
        {
            "capabilityId": "ALPHA_CHECK",
            "skillId": "ALPHA_SKILL",
            "skillVersion": "1.0.0",
            "operation": "LOOKUP",
            "actions": ["OBSERVE"],
            "trialSafe": False,
            "requires": [],
            "verifies": "ALPHA_LOOKUP",
        }
    )
    return PlannerDeclaration.from_document(document, FakeDeclarations(TOOLS))


class Barrier:
    def __init__(self) -> None:
        self.stopped = False

    def is_relationship_stopped(self, tenant: str, relationship: str) -> bool:
        return self.stopped


class Executor:
    """Runs a step and then calls `after` (the stop or the revocation lands here, between steps)."""

    def __init__(self, after: Any = None) -> None:
        self.after, self.calls = after, 0

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> StepResult:
        self.calls += 1
        if self.after is not None:
            self.after()
        return StepResult(tools_called=list(RAN))


class ThinkingGeneration(Generation):
    """A model that is thinking when the stop lands: `during` runs inside its Nth reasoning call."""

    def __init__(self, proposals: list[Any], during: Any = None, on_call: int = 1) -> None:
        super().__init__(proposals)
        self.during, self.on_call, self.reasoning = during, on_call, 0

    def generate(self, context: Any, request: dict[str, Any]) -> dict[str, Any]:
        if self.during is not None and json.loads(request["input"]["text"]).get("schema") != GUARD_SCHEMA:
            self.reasoning += 1
            if self.reasoning == self.on_call:
                self.during()
        return super().generate(context, request)


OBSERVE = v2("OBSERVE", capabilityId="ALPHA_LOOKUP", purpose="look again")
PROPOSE = v2("PROPOSE", capabilityId="ALPHA_LOOKUP", purpose="prepare it", text="We offer check-ups.")


class Turn:
    def __init__(self, answers: list[Any], *, after: Any = None, during: Any = None, on_call: int = 1, clock: Any = None) -> None:
        self.scope, self.barrier, self.verifier = TenantScope(), Barrier(), Verifier(VERDICT)
        self.executor = Executor(after(self) if after else None)
        self.generation = ThinkingGeneration(answers, during(self) if during else None, on_call)
        self.runtime = build(
            declaration(),
            [],
            scope=self.scope,
            gateway=self.barrier,
            kill_switch=RuntimeKillSwitch(self.scope.turn, self.barrier),
            executor=self.executor,
            verify=self.verifier,
            generation=self.generation,
            employed_hold=True,
            clock=clock,
        )

    def run(self, **envelope: Any) -> Any:
        return run(self.runtime, body(**{**FRESH, **envelope}))

    @staticmethod
    def reasons(outcome: Any) -> list[str | None]:
        return [(record.get("stop") or {}).get("reason") for record in outcome.result.records]


def press_stop(turn: Turn) -> Any:
    return lambda: setattr(turn.barrier, "stopped", True)


def test_an_emergency_stop_between_steps_dispatches_executes_and_verifies_nothing_more() -> None:
    turn = Turn([OBSERVE, PROPOSE], after=press_stop)

    outcome = turn.run()

    assert turn.executor.calls == 1 and turn.reasons(outcome)[-1] == "EMERGENCY_STOP" and turn.verifier.requests == []
    assert all(item.completed is False for item in outcome.verifications.values())


def test_an_emergency_stop_while_the_model_is_thinking_lets_nothing_run_after_it_returns() -> None:
    turn = Turn([PROPOSE], during=press_stop)

    outcome = turn.run()

    assert turn.executor.calls == 0 and turn.verifier.requests == []
    assert turn.reasons(outcome)[-1] == "EMERGENCY_STOP" and all(not record["toolsCalled"] for record in outcome.result.records)


def test_a_mandate_revoked_after_dispatch_stops_the_next_step_though_the_snapshot_said_nothing_was_held() -> None:
    def revoke(turn: Turn) -> Any:
        return lambda: turn.scope.bind(mandate(stopped=True), "revoked")

    turn = Turn([OBSERVE, PROPOSE], after=revoke)

    outcome = turn.run(held_skills=[])

    assert turn.executor.calls == 1 and turn.reasons(outcome)[-1] == "EMERGENCY_STOP" and turn.verifier.requests == []


def test_a_hold_placed_after_dispatch_is_not_in_the_snapshot_but_the_stop_still_lands_at_once() -> None:
    # BP's list at dispatch was empty, so a hold placed afterwards is invisible to this turn by design; the barrier is what lands at once.
    turn = Turn([OBSERVE, PROPOSE], after=press_stop)

    outcome = turn.run(held_skills=[])

    assert turn.executor.calls == 1 and turn.reasons(outcome)[-1] == "EMERGENCY_STOP"


def test_a_held_list_older_than_its_age_is_refused_and_holds_everything() -> None:
    later = NOW + timedelta(seconds=400)
    turn = Turn([PROPOSE], clock=lambda: later)

    outcome = turn.run()

    assert turn.executor.calls == 0 and turn.reasons(outcome)[-1] in {"STOP_UNKNOWN", "KILL_SWITCH"}


def test_a_held_list_that_goes_stale_during_the_turn_stops_the_next_step() -> None:
    now: list[datetime] = [NOW]
    turn = Turn(
        [OBSERVE, PROPOSE], after=lambda t: lambda: now.__setitem__(0, NOW + timedelta(seconds=301)), clock=lambda: now[0]
    )

    outcome = turn.run()

    assert turn.executor.calls == 1 and turn.reasons(outcome)[-1] == "STOP_UNKNOWN" and turn.verifier.requests == []


def test_a_fresh_list_lets_the_same_turn_run_and_be_verified() -> None:
    turn = Turn([PROPOSE])

    outcome = turn.run()

    assert turn.executor.calls == 1 and turn.verifier.requests and outcome.verifications[0].completed is True


def test_a_snapshot_past_its_age_is_not_available_and_its_lessons_are_not_read() -> None:
    old = (NOW - timedelta(seconds=900)).isoformat()
    snapshot = {
        "generatedAt": old,
        "maxAgeSeconds": 300,
        "truncated": False,
        "kinds": {"facts": [], "profile": [], "goals": [], "approved_offers": [], "workstreams": []},
        "ledger": {
            "generatedAt": old,
            "lessons": [
                {
                    "lessonId": "l1",
                    "line": "Short posts work",
                    "skill": "ALPHA_SKILL",
                    "evidenceRef": "ledger:r1",
                    "derivation": "INDEPENDENT",
                }
            ],
        },
    }
    turn = Turn([PROPOSE])
    turn.run(context_snapshot=snapshot)
    asked = turn.generation.bodies[0]
    assert "UNAVAILABLE:FACTS" in asked and "l1" not in asked


def test_a_fresh_ledger_section_gives_independent_lessons_only() -> None:
    now = NOW.isoformat()
    snapshot = {
        "generatedAt": now,
        "maxAgeSeconds": 300,
        "truncated": False,
        "kinds": {"facts": [], "profile": [], "goals": [], "approved_offers": [], "workstreams": []},
        "ledger": {
            "generatedAt": now,
            "lessons": [
                {
                    "lessonId": "good-lesson",
                    "line": "Short posts work",
                    "skill": "ALPHA_SKILL",
                    "evidenceRef": "ledger:r1",
                    "derivation": "INDEPENDENT",
                },
                {
                    "lessonId": "agent-lesson",
                    "line": "I think so",
                    "skill": "ALPHA_SKILL",
                    "evidenceRef": "ledger:r2",
                    "derivation": "AGENT_STATED",
                },
            ],
        },
    }
    turn = Turn([PROPOSE])
    turn.run(context_snapshot=snapshot)
    asked = turn.generation.bodies[0]
    assert "good-lesson" in asked and "agent-lesson" not in asked and "UNAVAILABLE:LEDGER" not in asked

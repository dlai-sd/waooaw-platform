# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 (Story 6, R055)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-22
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 stop during a workflow: the employed stop port reads the Professional Runtime's own state, no Trial route is consulted, an unreadable
state stops the turn, and a stop that arrives while a step runs asks nothing further (no second step, no verification)."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_f_support import RAN, Executor, Verifier, body, build, declaration, propose_then_wait, run

from intelligence.verification_gate import VERDICT_SCHEMA
from intelligence.wiring import RuntimeKillSwitch
from tool_loop import KillSwitchUnknownError
from trial_planner import StepResult
from trial_planner_runtime import TenantScope

VERDICT = {
    "schema": VERDICT_SCHEMA,
    "verdict": "VERIFIED",
    "observedAt": "2026-12-22T09:00:00Z",
    "evidenceRefs": ["ev-1"],
    "note": "",
}


class Barrier:
    """The adapter gateway's emergency-stop barrier as the runtime reads it."""

    def __init__(self, stopped: bool = False) -> None:
        self.stopped, self.asked = stopped, 0

    def is_relationship_stopped(self, tenant: str, relationship: str) -> bool:
        self.asked += 1
        return self.stopped


class NoTrialClient:
    def state(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        raise AssertionError("the Trial SKILL_HELD route must not be read by an employed turn")


class StoppingExecutor:
    """An executor during whose work the owner presses Emergency Stop."""

    def __init__(self, barrier: Barrier) -> None:
        self.barrier, self.calls = barrier, 0

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> StepResult:
        self.calls += 1
        self.barrier.stopped = True
        return StepResult(tools_called=list(RAN))


class Rig:
    def __init__(self, barrier: Barrier, **extra: Any) -> None:
        self.scope, self.barrier = TenantScope(), barrier
        self.verifier = Verifier(VERDICT)
        self.runtime = build(
            declaration(),
            propose_then_wait(),
            scope=self.scope,
            client=NoTrialClient(),
            gateway=barrier,
            kill_switch=RuntimeKillSwitch(self.scope.turn, barrier),
            verify=self.verifier,
            **extra,
        )


def stop_reason(outcome: Any) -> str | None:
    return (outcome.result.records[0].get("stop") or {}).get("reason")


def test_a_turn_with_the_barrier_clear_runs_and_never_touches_the_trial_route() -> None:
    executor = Executor()
    rig = Rig(Barrier(), executor=executor)

    outcome = run(rig.runtime)

    assert executor.calls == 1 and stop_reason(outcome) in (None, "GATE_MET") and rig.barrier.asked > 0
    assert outcome.verifications[0].completed is True and rig.verifier.requests


def test_a_barrier_set_before_the_turn_stops_the_first_step_before_anything_is_asked_or_run() -> None:
    executor = Executor()
    rig = Rig(Barrier(stopped=True), executor=executor)

    outcome = run(rig.runtime)

    assert stop_reason(outcome) == "EMERGENCY_STOP" and executor.calls == 0 and rig.verifier.requests == []
    assert all(not record["toolsCalled"] for record in outcome.result.records)


def test_a_stop_during_the_work_asks_nothing_further_and_completes_nothing() -> None:
    barrier = Barrier()
    executor = StoppingExecutor(barrier)
    rig = Rig(barrier, executor=executor)

    outcome = run(rig.runtime)

    assert executor.calls == 1
    assert rig.verifier.requests == []
    assert outcome.verifications[0].completed is False and outcome.verifications[0].verdict == "INDETERMINATE"
    assert outcome.turn_records[0]["verdict"]["verdict"] == "INDETERMINATE"


def test_the_mandates_own_stop_flag_stops_the_turn() -> None:
    executor = Executor()
    rig = Rig(Barrier(), executor=executor)
    outcome = run(rig.runtime, body(mandate_changes={"stopped": True}))
    assert stop_reason(outcome) == "EMERGENCY_STOP" and executor.calls == 0


def test_a_kill_switch_that_cannot_be_read_stops_the_turn_closed() -> None:
    class Unreadable:
        def held(self, skill: str, relationship: str) -> bool:
            raise KillSwitchUnknownError

    executor = Executor()
    runtime = build(
        declaration(), propose_then_wait(), client=NoTrialClient(), gateway=Barrier(), kill_switch=Unreadable(), executor=executor
    )

    outcome = run(runtime)

    assert stop_reason(outcome) == "STOP_UNKNOWN" and executor.calls == 0


def test_the_kill_switch_reads_only_runtime_state() -> None:
    scope, barrier = TenantScope(), Barrier()
    switch = RuntimeKillSwitch(scope.turn, barrier)
    scope.bind(SimpleNamespace(**_mandate()), "exec-1")
    assert switch.held("ANY_SKILL", "rel-1") is False
    barrier.stopped = True
    assert switch.held("ANY_SKILL", "rel-1") is True
    with pytest.raises(KillSwitchUnknownError):
        switch.held("ANY_SKILL", "never-bound")


def _mandate() -> dict[str, Any]:
    return {
        "tenant_id": "tenant-1",
        "relationship_id": "rel-1",
        "agent_instance_id": "agent-1",
        "skill_id": "ALPHA_SKILL",
        "skill_version": "1.0.0",
        "stopped": False,
        "relationship_lifecycle": "ACTIVE",
        "engagement_mode": "LIVE",
        "constitutional_decision_ref": "ce",
        "constitutional_evidence_ref": "ev",
    }

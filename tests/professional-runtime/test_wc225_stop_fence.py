# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §7 (Emergency Stop row; R053)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R053: StopChecks first in every step; the model step sits inside the stop fence, so no stopped turn reaches the model or runs a tool."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import RELATIONSHIP, FakeExecutor, Rig, v2

from trial_ports import ObservationResult, ObservedFact, ObserveTarget, PlannerContext

READING = ObservationResult((ObservedFact("site_title", 1, "src.site", "2026-12-22T08:00:00Z", "obs_site"),))
OBSERVING = PlannerContext(observe_targets=(ObserveTarget("public:site", "customer_profiling", "ALPHA_READ"),))
OBSERVE = v2("OBSERVE", capabilityId="ALPHA_READ", target="public:site", purpose="customer_profiling")
PROPOSE = v2("PROPOSE", capabilityId="ALPHA_DRAFT")


class LoggingModel:
    """A scripted model that writes to a shared event log and may do something while it is 'thinking'."""

    def __init__(self, events: list[str], script: dict[int, dict[str, Any]], during: Any = None) -> None:
        self.events, self.script, self.during = events, script, during

    def propose(self, context: dict[str, Any]) -> dict[str, Any] | None:
        self.events.append("model")
        if self.during is not None:
            self.during()
        return self.script.get(int(context["stepIndex"]))

    def repair(self, context: dict[str, Any], reasons: list[str]) -> None:
        self.events.append("repair")


def log_stop_reads(rig: Rig, events: list[str]) -> None:
    original = rig.stop.emergency_stop

    def logged(relationship_id: str) -> bool:
        events.append("stop")
        return original(relationship_id)

    rig.stop.emergency_stop = logged  # type: ignore[method-assign]


@pytest.mark.parametrize(
    ("condition", "reason"),
    [("emergency", "EMERGENCY_STOP"), ("kill", "KILL_SWITCH"), ("switch", "PLANNER_SWITCH_OFF"), ("unreadable", "STOP_UNKNOWN")],
)
def test_a_stopped_relationship_never_reaches_the_model_and_the_owner_gets_one_plain_line(condition: str, reason: str) -> None:
    executor = FakeExecutor()
    rig = Rig(answers=[PROPOSE], executor=executor)
    rig.chase.queued[RELATIONSHIP] = ["TRIAL_ASK_1"]
    {
        "emergency": lambda: rig.stop.emergency.add(RELATIONSHIP),
        "kill": lambda: rig.stop.held.add(("*", RELATIONSHIP)),
        "switch": lambda: setattr(rig.stop, "enabled", False),
        "unreadable": lambda: setattr(rig.stop, "unreadable", True),
    }[condition]()
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": reason} and result.stop_reason == reason
    assert rig.port.calls == 0 and rig.mint.bodies == [] and rig.generation.texts == [] and executor.calls == 0
    assert [line["kind"] for line in result.owner_lines] == ["WAIT"] and result.cancelled_chases == 1
    assert rig.settler.calls == [] and rig.spend.reserve_calls == 0


def test_stop_checks_run_first_in_every_step_before_the_model() -> None:
    events: list[str] = []
    rig = Rig(context=OBSERVING, model=LoggingModel(events, {0: OBSERVE, 1: PROPOSE}))
    rig.observation.results["public:site"] = READING
    log_stop_reads(rig, events)
    result = rig.run()
    assert result.actions == ["OBSERVE", "PROPOSE"]
    assert events == ["stop", "model", "stop", "stop", "model", "stop"]
    assert events[0] == "stop" and events[3] == "stop"


def test_a_stop_that_lands_between_steps_ends_the_turn_before_the_next_model_call() -> None:
    rig = Rig(context=OBSERVING, answers=[OBSERVE, PROPOSE])
    rig.observation.results["public:site"] = READING
    original = rig.observation.observe

    def observe_then_stop(*args: Any, **kwargs: Any) -> Any:
        rig.stop.emergency.add(RELATIONSHIP)
        return original(*args, **kwargs)

    rig.observation.observe = observe_then_stop  # type: ignore[method-assign]
    result = rig.run()
    assert result.actions == ["OBSERVE", "WAIT"] and result.records[1]["stop"] == {"reason": "EMERGENCY_STOP"}
    assert rig.port.calls == 1 and len(rig.mint.bodies) == 1 and result.stop_reason == "EMERGENCY_STOP"


def test_a_stop_that_lands_while_the_model_is_thinking_runs_nothing() -> None:
    events: list[str] = []
    executor = FakeExecutor()
    model = LoggingModel(events, {0: PROPOSE}, during=lambda: rig.stop.emergency.add(RELATIONSHIP))
    rig = Rig(model=model, executor=executor)
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": "EMERGENCY_STOP"}
    assert executor.calls == 0 and events == ["model"] and [line["kind"] for line in result.owner_lines] == ["WAIT"]
    assert "REASON" not in [line["kind"] for line in result.owner_lines]

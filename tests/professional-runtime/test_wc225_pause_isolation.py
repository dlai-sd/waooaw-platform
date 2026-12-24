# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §5 (R063)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R063: one professional can be paused on its own, and a pause changes nothing for another professional's turns, switches or results."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import RELATIONSHIP, FakeExecutor, Rig, v2

from intelligence.loop import DigestingModel, build_employed_planner
from intelligence.pause import PausableStop, PauseState, is_paused, loop_on, pause, resume
from trial_ports import PlannerContext
from trial_replay import StaticContexts

ALPHA, BRAVO = "SYNTHETIC_ALPHA", "SYNTHETIC_BRAVO"
PROPOSE = v2("PROPOSE", capabilityId="ALPHA_DRAFT")


def paused_by(rig: Rig, type_id: str, read: Callable[[], PauseState]) -> PausableStop:
    """The rig's planner rebuilt so its stop port carries the pause of its own professional type."""
    stop = PausableStop(rig.stop, type_id, read)
    rig.planner = build_employed_planner(
        rig.declaration,
        text_gate=rig.gate,
        observation=rig.observation,
        spend=rig.spend,
        timeline=rig.timeline,
        facts=rig.facts,
        stop=stop,
        chase=rig.chase,
        contexts=StaticContexts(PlannerContext()),
        model=DigestingModel(rig.port),
        store=rig.store,
        executor=rig.executor,
        strip=rig.strip,
    )
    return stop


def test_pausing_and_resuming_one_type_leaves_every_other_type_as_it_was() -> None:
    state = pause(pause(PauseState(), ALPHA), "SYNTHETIC_CHARLIE")
    assert is_paused(state, ALPHA) and is_paused(state, "SYNTHETIC_CHARLIE") and not is_paused(state, BRAVO)
    after = resume(state, ALPHA)
    assert not is_paused(after, ALPHA) and is_paused(after, "SYNTHETIC_CHARLIE") and state.paused == {ALPHA, "SYNTHETIC_CHARLIE"}
    assert pause(state, ALPHA) == state and resume(PauseState(), BRAVO) == PauseState()


@pytest.mark.parametrize("bad", ["", "   ", None, 7])
def test_an_unidentified_type_is_paused_and_can_never_be_paused_as_a_wildcard(bad: object) -> None:
    assert is_paused(PauseState(), bad) and not loop_on(PauseState(), bad, switch_on=True)
    with pytest.raises(ValueError, match="PAUSE_TYPE_REQUIRED"):
        pause(PauseState(), bad)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="PAUSE_TYPE_REQUIRED"):
        resume(PauseState(), bad)  # type: ignore[arg-type]


def test_a_state_that_is_not_a_pause_state_fails_closed_and_the_loop_needs_its_own_switch_on() -> None:
    assert is_paused(None, ALPHA) and is_paused({"paused": []}, ALPHA)
    assert loop_on(PauseState(), BRAVO, switch_on=True) and not loop_on(PauseState(), BRAVO, switch_on=False)
    assert not loop_on(PauseState(), BRAVO, switch_on=1)  # type: ignore[arg-type]
    assert not loop_on(pause(PauseState(), BRAVO), BRAVO, switch_on=True)


def test_a_paused_professional_stops_at_its_own_switch_and_another_professional_is_untouched() -> None:
    state = pause(PauseState(), ALPHA)
    alpha_executor, bravo_executor = FakeExecutor(), FakeExecutor()
    alpha = Rig("ALPHA", answers=[PROPOSE], executor=alpha_executor)
    bravo = Rig("BRAVO", answers=[v2("PROPOSE", capabilityId="BRAVO_DRAFT")], executor=bravo_executor)
    baseline = Rig("BRAVO", answers=[v2("PROPOSE", capabilityId="BRAVO_DRAFT")], executor=FakeExecutor())
    paused_by(alpha, ALPHA, lambda: state)
    paused_by(bravo, BRAVO, lambda: state)
    stopped, running, untouched = alpha.run(), bravo.run(), baseline.run()
    assert stopped.actions == ["WAIT"] and stopped.stop_reason == "PLANNER_SWITCH_OFF"
    assert alpha.port.calls == 0 and alpha_executor.calls == 0 and alpha.mint.bodies == []
    assert running.actions == ["PROPOSE"] and bravo_executor.calls == 1 and running.records == untouched.records
    assert bravo.stop.enabled and not bravo.stop.emergency and not bravo.stop.held and not bravo.stop.unreadable


def test_a_pause_does_not_write_the_stop_state_of_its_own_turns_either() -> None:
    state = pause(PauseState(), ALPHA)
    alpha = Rig("ALPHA", answers=[PROPOSE])
    stop = paused_by(alpha, ALPHA, lambda: state)
    alpha.run()
    assert alpha.stop.enabled and not alpha.stop.emergency and not alpha.stop.held
    assert (
        not stop.planner_enabled() and not stop.emergency_stop(RELATIONSHIP) and not stop.skill_held("ALPHA_SKILL", RELATIONSHIP)
    )


def test_resuming_the_type_restores_its_turns_and_an_emergency_stop_still_passes_through() -> None:
    holder = {"state": pause(PauseState(), ALPHA)}
    alpha = Rig("ALPHA", answers=[PROPOSE], executor=FakeExecutor())
    paused_by(alpha, ALPHA, lambda: holder["state"])
    assert alpha.run().stop_reason == "PLANNER_SWITCH_OFF"
    holder["state"] = resume(holder["state"], ALPHA)
    assert alpha.run(alpha.wake("turn-2")).actions == ["PROPOSE"]
    alpha.stop.emergency.add(RELATIONSHIP)
    assert alpha.run(alpha.wake("turn-3")).stop_reason == "EMERGENCY_STOP"


def test_a_pause_state_that_cannot_be_read_stops_the_professional_and_only_that_professional() -> None:
    def unreadable() -> PauseState:
        raise RuntimeError("state store down")

    alpha, bravo = Rig("ALPHA", answers=[PROPOSE]), Rig("BRAVO", answers=[v2("PROPOSE", capabilityId="BRAVO_DRAFT")])
    paused_by(alpha, ALPHA, unreadable)
    assert alpha.run().stop_reason == "PLANNER_SWITCH_OFF" and alpha.port.calls == 0
    assert bravo.run().actions == ["PROPOSE"]


def test_the_inner_planner_switch_still_closes_a_professional_that_is_not_paused() -> None:
    alpha = Rig("ALPHA", answers=[PROPOSE])
    paused_by(alpha, ALPHA, PauseState)
    alpha.stop.enabled = False
    assert alpha.run().stop_reason == "PLANNER_SWITCH_OFF"

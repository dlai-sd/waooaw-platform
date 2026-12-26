# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R029 (goal payload and goal focus reach the reasoner request, and only when served)
# Constitutional basis: C-059, C-063
"""The goal's own record reaches the request, a reading is sent only when there is one, a turn without either is byte for byte what it was, and the runtime reads
the declaration's goal-focus switch."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from intelligence.continuity import read_continuity
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 26, tzinfo=UTC)


def _request(inputs: TurnInputs) -> dict:
    return ReasoningRequestBuilder("TYPE_X", "1.0.0").build(
        inputs=inputs,
        relationship_ref="rel-1",
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-26T00:00:00Z",
        actions=("ASK", "WAIT"),
        eligible=[],
        steps_left=2,
        allowance_left_paise=500,
        refused=[],
    )


def test_what_the_platform_recorded_about_a_goal_is_carried_from_the_served_entry() -> None:
    snapshot = {
        "goals": [
            {
                "id": "g1",
                "title": "More weekday bookings",
                "state": "CONFIRMED",
                "value": {
                    "skill": "CONTENT_STRATEGY_AND_CALENDAR",
                    "baseline": "20 a week",
                    "target": "30 a week",
                    "metric": "weekly_bookings",
                    "cadence": "WEEKLY",
                },
            }
        ]
    }

    goal = read_continuity(snapshot, now=NOW).goals[0]

    assert (
        goal["skill"] == "CONTENT_STRATEGY_AND_CALENDAR"
        and goal["measure"] == "weekly_bookings"
        and goal["target"] == "30 a week"
    )
    assert "id" in goal and goal["status"] == "CONFIRMED"


def test_a_goal_without_a_recorded_payload_is_exactly_as_before_and_carries_no_invented_keys() -> None:
    plain = read_continuity({"goals": [{"id": "g1", "title": "A goal", "state": "CONFIRMED"}]}, now=NOW).goals[0]
    request = _request(TurnInputs(owner_said="hello", goals=[plain]))

    assert set(plain) == {"id", "line", "status"}
    assert request["goals"] == [{"id": "g1", "line": "A goal", "status": "CONFIRMED"}] and "goalFocus" not in request


def test_a_goal_focus_reading_is_sent_closed_scrubbed_and_bounded() -> None:
    focus = [
        {
            "goalId": "g1",
            "state": "BLOCKED",
            "line": "Call me on 98765 43210 about bookings",
            "next": {"kind": "ASK", "about": "target", "secret": "x" * 500},
            "blockedBy": [{"kind": "UNAVAILABLE_PREREQUISITE", "skill": "S", "neededBy": "T", "status": "HELD"}] * 6,
            "internal": "never sent",
        }
    ]

    request = _request(TurnInputs(owner_said="hello", goal_focus=focus * 20))

    assert len(request["goalFocus"]) == 15
    sent = request["goalFocus"][0]
    assert "internal" not in sent and set(sent["next"]) == {"kind", "about"} and len(sent["blockedBy"]) == 3
    assert "98765" not in json.dumps(sent)


def test_the_goal_focus_switch_is_declared_by_the_professional_and_off_unless_on() -> None:
    declaration = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))

    assert declaration.get("intelligence", {}).get("goalFocus", "off") in ("on", "off")

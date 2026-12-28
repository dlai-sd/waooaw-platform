# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R047 (conditional layer selection, evidence E1, E2, E4 and the runtime side of E3)
# Constitutional basis: C-059, C-101
"""The goal-driven reasoner and guard are selected as one pair, from the goal state the platform served, through the existing pin mechanism. Zero spend:
the real employed runtime runs over a scripted transport, so what is checked is which layers each turn names and what the request carries, not model quality.

The selection rule names no profession: an active, owner-confirmed goal is served for THIS relationship, in a fresh snapshot, and both pins are configured."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from intelligence.employed_runtime import LayerPins
from intelligence.wiring import active_goal_served
from professional_evaluation import prompt_level
from professional_evaluation.budget import EvaluationBudget, SpendLedger
from professional_evaluation.runtime_visible import VisibleRuntimeSubject
from test_wc227_visible_subject import _decision, _transport

NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)
GENERATED = "2026-12-26T09:59:00Z"
BASE_PAIR = ("professional_reasoner@6", "professional_guard@5")
GOAL_PAIR = ("professional_reasoner@10", "professional_guard@6")
PINS = LayerPins(
    reasoner="professional_reasoner@6",
    guard="professional_guard@5",
    reasoner_goal_driven="professional_reasoner@10",
    guard_goal_driven="professional_guard@6",
)
UNSET = LayerPins(reasoner="professional_reasoner@6", guard="professional_guard@5")


def served(*states: str, relationship_id: str | None = None, generated: str = GENERATED) -> dict[str, Any]:
    goals = [
        {
            "id": f"g{index}",
            "title": "A goal",
            "state": state,
            # the platform serves confirmedAt only for a confirmed goal or an approved version
            "value": {"confirmedAt": GENERATED} if state.upper() in ("CONFIRMED", "APPROVED") else {},
            **({"relationshipId": relationship_id} if relationship_id else {}),
        }
        for index, state in enumerate(states)
    ]
    return {"generatedAt": generated, "maxAgeSeconds": 300, "kinds": {"goals": goals, "facts": []}}


def test_an_approved_goal_without_an_approved_version_is_not_active() -> None:
    snapshot = served("APPROVED")
    snapshot["kinds"]["goals"][0]["value"] = {}  # the platform omits confirmedAt when the approved version is not the current one

    assert PINS.pair_for(snapshot, "rel-1", NOW)[:2] == BASE_PAIR


# ---- E2: the selection table -------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("states", "expected"),
    [
        ((), BASE_PAIR),
        (("PROPOSED",), BASE_PAIR),
        (("PENDING_CONFIRMATION",), BASE_PAIR),
        (("SUGGESTED",), BASE_PAIR),
        (("REJECTED",), BASE_PAIR),
        (("HIDDEN",), BASE_PAIR),
        (("CONFIRMED",), GOAL_PAIR),
        (("APPROVED",), GOAL_PAIR),
        (("confirmed",), GOAL_PAIR),
        (
            ("CONFIRMED", "PENDING_CONFIRMATION"),
            GOAL_PAIR,
        ),  # another goal is confirmed: the pair stays while a separate item is pending
        (("HIDDEN", "CONFIRMED"), GOAL_PAIR),
        (("HIDDEN", "REJECTED", "PROPOSED"), BASE_PAIR),  # the last confirmed goal is gone
    ],
)
def test_the_pair_follows_the_served_goal_state(states: tuple[str, ...], expected: tuple[str, str]) -> None:
    reasoner, guard, goal_driven = PINS.pair_for(served(*states), "rel-1", NOW)

    assert (reasoner, guard) == expected and goal_driven == (expected == GOAL_PAIR)


def test_a_goal_of_another_relationship_a_stale_or_absent_snapshot_never_selects_the_pair() -> None:
    assert PINS.pair_for(served("CONFIRMED", relationship_id="rel-2"), "rel-1", NOW)[:2] == BASE_PAIR
    assert PINS.pair_for(served("CONFIRMED", relationship_id="rel-1"), "rel-1", NOW)[:2] == GOAL_PAIR
    assert PINS.pair_for(served("CONFIRMED", generated="2026-12-26T08:00:00Z"), "rel-1", NOW)[:2] == BASE_PAIR
    assert PINS.pair_for(None, "rel-1", NOW)[:2] == BASE_PAIR
    assert PINS.pair_for({"kinds": {}}, "rel-1", NOW)[:2] == BASE_PAIR
    assert not active_goal_served({"kinds": {"goals": "not a list"}}, NOW)


def test_the_pair_is_selected_together_or_not_at_all_and_unset_settings_keep_the_existing_configuration() -> None:
    only_reasoner = LayerPins(
        reasoner="professional_reasoner@6", guard="professional_guard@5", reasoner_goal_driven="professional_reasoner@10"
    )
    only_guard = LayerPins(
        reasoner="professional_reasoner@6", guard="professional_guard@5", guard_goal_driven="professional_guard@6"
    )
    active = served("CONFIRMED")

    assert only_reasoner.pair_for(active, "rel-1", NOW)[:2] == BASE_PAIR
    assert only_guard.pair_for(active, "rel-1", NOW)[:2] == BASE_PAIR
    assert UNSET.pair_for(active, "rel-1", NOW)[:2] == BASE_PAIR
    assert (
        LayerPins.from_environment({}).reasoner_goal_driven is None and LayerPins.from_environment({}).guard_goal_driven is None
    )


def test_the_pins_come_from_platform_settings_and_a_value_that_is_not_a_pin_is_ignored() -> None:
    pins = LayerPins.from_environment(
        {"EMPLOYED_REASONER_GOALS_PIN": "professional_reasoner@10", "EMPLOYED_GUARD_GOALS_PIN": "not a pin"}
    )

    assert pins.reasoner_goal_driven == "professional_reasoner@10" and pins.guard_goal_driven is None
    assert pins.pair_for(served("CONFIRMED"), "rel-1", NOW)[2] is False


def test_the_goal_pair_takes_precedence_over_the_owner_points_text_only_while_a_goal_is_active() -> None:
    pins = LayerPins(
        reasoner="professional_reasoner@6",
        reasoner_owner_points="professional_reasoner@7",
        guard="professional_guard@5",
        reasoner_goal_driven="professional_reasoner@10",
        guard_goal_driven="professional_guard@6",
    )
    with_memory = {**served("CONFIRMED"), "ownerMemory": True}
    without_goal = {**served(), "ownerMemory": True}

    assert pins.pair_for(with_memory, "rel-1", NOW)[:2] == GOAL_PAIR
    assert pins.pair_for(without_goal, "rel-1", NOW)[:2] == ("professional_reasoner@7", "professional_guard@5")


# ---- E1 and E4: the real runtime, turn by turn ---------------------------------------------------------------------------------------------
def drive(tmp_path: Path, pins: LayerPins, states_by_turn: list[tuple[str, ...]]) -> tuple[list[list[str]], list[dict[str, Any]]]:
    """One conversation on the real employed runtime over a scripted transport. Before each turn the served goal state is set, as the platform would."""
    from professional_evaluation import gemini_client

    tmp_path.mkdir(parents=True, exist_ok=True)
    ledger = SpendLedger(tmp_path / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-26", statement="test opening")
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)
    transport = _transport(_decision())
    client = gemini_client.GeminiModelClient(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"})
    subject = VisibleRuntimeSubject(
        client,
        held_skills=list(prompt_level.focus_skills()),
        reasoner_system="# reasoner",
        guard_file=prompt_level.GUARD_V5_FILE,
        guard_client=client,
        memory=deepcopy(prompt_level.GOAL_MEMORY),
        intelligence={"goalFocus": "on"},
        layer_pins=pins,
    )
    scenario = prompt_level.focus_scenario(prompt_level.GOAL_SCENARIO)
    session = SimpleNamespace(scenario=scenario, history=[])
    budget.start_conversation()
    requests: list[dict[str, Any]] = []
    for index, states in enumerate(states_by_turn):
        memory = deepcopy(prompt_level.GOAL_MEMORY)
        template = memory["goals"][0]
        memory["goals"] = [{**template, "id": f"goal-{index}-{n}", "state": state} for n, state in enumerate(states)]
        subject._memory = memory
        before = len(transport.seen)
        subject.turn(session, prompt_level.GOAL_TURNS[index % len(prompt_level.GOAL_TURNS)])
        requests.append(
            next(
                json.loads(item["user"])
                for item in transport.seen[before:]
                if not item["system"].startswith("# professional_guard")
            )
        )
    return subject.pins_by_turn, requests


def pins_of(layers: list[str]) -> tuple[set[str], set[str]]:
    return {layer for layer in layers if "reasoner" in layer}, {layer for layer in layers if "guard" in layer}


def test_e1_with_no_active_goal_the_turn_is_exactly_the_existing_configuration(tmp_path: Path) -> None:
    configured, c_requests = drive(tmp_path / "a", PINS, [("PROPOSED",), ("PENDING_CONFIRMATION",), ()])
    unset, u_requests = drive(tmp_path / "b", UNSET, [("PROPOSED",), ("PENDING_CONFIRMATION",), ()])

    for layers in (*configured, *unset):
        assert pins_of(layers) == ({"professional_reasoner@6"}, {"professional_guard@5"})
    for request in (*c_requests, *u_requests):
        assert "goalFocus" not in request
    for left, right in zip(c_requests, u_requests, strict=True):

        def strip(facts: list[dict[str, object]]) -> list[dict[str, object]]:
            return [{key: value for key, value in fact.items() if key not in ("evidenceRef", "observedAt")} for fact in facts]

        assert set(left) == set(right) and left["goals"] == right["goals"] and strip(left["facts"]) == strip(right["facts"])


def test_rollback_unset_settings_never_select_the_pair_or_send_the_reading_even_with_active_goals(tmp_path: Path) -> None:
    layers, requests = drive(tmp_path, UNSET, [("CONFIRMED",), ("CONFIRMED",)])

    assert all(pins_of(turn) == ({"professional_reasoner@6"}, {"professional_guard@5"}) for turn in layers)
    assert all("goalFocus" not in request for request in requests)


def test_e4_a_goal_confirmed_mid_conversation_changes_the_pair_at_the_next_turn_and_withdrawal_returns_it(tmp_path: Path) -> None:
    states = [(), ("PROPOSED",), ("CONFIRMED",), ("CONFIRMED", "PENDING_CONFIRMATION"), ("CONFIRMED",), ("HIDDEN",), ()]
    layers, requests = drive(tmp_path, PINS, states)

    chosen = [pins_of(turn) for turn in layers]
    base = ({"professional_reasoner@6"}, {"professional_guard@5"})
    goal = ({"professional_reasoner@10"}, {"professional_guard@6"})
    assert chosen == [base, base, goal, goal, goal, base, base]
    # the reading travels only with the goal-driven pair, never with the existing layers
    assert ["goalFocus" in request for request in requests] == [False, False, True, True, True, False, False]
    # reasoner and guard are never split across the two pairs in any turn
    assert all(len(reasoner) == 1 and len(guard) == 1 for reasoner, guard in chosen)


def test_a_lone_pending_revision_is_not_an_active_goal_so_the_existing_layers_stay(tmp_path: Path) -> None:
    layers, requests = drive(tmp_path, PINS, [("PENDING_CONFIRMATION",)])

    assert pins_of(layers[0]) == ({"professional_reasoner@6"}, {"professional_guard@5"}) and "goalFocus" not in requests[0]

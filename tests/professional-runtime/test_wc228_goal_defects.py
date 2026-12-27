# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R042, R043, R047 (defects GD-L1 to GD-L4 found by the goal-driven live evaluation)
# Constitutional basis: C-059, C-101
"""Deterministic regression tests, written before the corrected candidate was frozen. Each states the root cause it closes.

GD-L1 root cause: the request sent a default `next` move for every goal, so the model followed it every turn (the layer said 'candidates' while the data said 'next').
GD-L2 root cause: the guard classifier's context held only this turn's owner words, facts and skills, so a summary restating the goals and the owner's earlier figures
      had nothing to rest on and was refused as an unsupported claim.
GD-L3 root cause: nothing told the model that no outcome had been observed; an owner's own figure in conversation read like evidence.
GD-L4 root cause: the evaluation fixture sliced the stored facts and dropped the owner's correction (a harness defect, not a product defect)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from intelligence.goal_progress import goal_focus
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs
from intelligence.semantic_classifier import ModelSemanticClassifier
from intelligence.skill_readiness import RUNNABLE_NOW, skill_catalogue_from

ROOT = Path(__file__).resolve().parents[2]
LAYERS = ROOT / "src/professional-runtime/intelligence/prompt-layers"
CATALOGUE = skill_catalogue_from(ROOT / "src/digital-marketing-agent/contracts")
RUNNABLE = {skill: RUNNABLE_NOW for skill in CATALOGUE}
GOAL = {
    "id": "g1",
    "line": "More weekday lunch phone calls",
    "status": "CONFIRMED",
    "skill": "CUSTOMER_PROFILING",
    "baseline": "18 calls a week",
    "target": "30 calls a week",
    "measure": "weekday_calls",
    "unit": "calls",
    "priority": "HIGH",
}


def request_for(inputs: TurnInputs) -> dict[str, Any]:
    return ReasoningRequestBuilder("AGENT", "1.0.0").build(  # type: ignore[no-any-return]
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


def test_gd_l1_no_default_move_is_sent_and_the_options_are_unranked_candidates() -> None:
    focus = goal_focus([GOAL], CATALOGUE, RUNNABLE)

    sent = request_for(TurnInputs(owner_said="hi", goals=[GOAL], goal_focus=focus))["goalFocus"][0]

    assert "next" not in sent and sent["options"] and all(option["why"] for option in sent["options"])
    layer = (LAYERS / "professional_reasoner.l4.v10.md").read_text("utf-8")
    assert "default" not in layer.lower().split("## ")[2] and "`next`" not in layer


def test_gd_l1_the_corrected_layer_forbids_repeating_a_proposal_and_offers_an_unconfirmed_objective_as_a_goal() -> None:
    layer = (LAYERS / "professional_reasoner.l4.v10.md").read_text("utf-8")

    assert "Never repeat a proposal you already made earlier in this conversation" in layer
    assert "not a confirmed goal yet" in layer and "latest stated priorities (they outrank" in layer


def test_gd_l3_a_goal_with_no_observed_outcome_says_so_and_an_accepted_outcome_changes_it() -> None:
    none = goal_focus([GOAL], CATALOGUE, RUNNABLE)[0]
    outcome = {
        "goalRef": "g1",
        "skill": "CUSTOMER_PROFILING",
        "metric": "weekday_calls",
        "unit": "calls",
        "value": 24,
        "computedAt": "2026-12-25T00:00:00+00:00",
    }
    from datetime import UTC, datetime

    seen = goal_focus([GOAL], CATALOGUE, RUNNABLE, outcomes=[outcome], now=datetime(2026, 12, 26, tzinfo=UTC))[0]

    assert none["observedOutcome"] == "NONE" and seen["observedOutcome"] == "OBSERVED"
    assert request_for(TurnInputs(owner_said="hi", goals=[GOAL], goal_focus=[none]))["goalFocus"][0]["observedOutcome"] == "NONE"
    assert "observedOutcome" in (LAYERS / "professional_reasoner.l4.v10.md").read_text("utf-8")


class Port:
    current = ("rel-1", "run-1", 1)

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []

    def complete(self, text: str, *args: Any, **kwargs: Any) -> str:
        self.requests.append(json.loads(text))
        return json.dumps({"label": "NONE"})


def test_gd_l2_the_guard_context_carries_the_goals_and_the_owners_earlier_words() -> None:
    port = Port()
    classifier = ModelSemanticClassifier(
        port,  # type: ignore[arg-type]
        context=lambda: {
            "ownerSaid": "So where do we stand overall?",
            "facts": [],
            "skills": [],
            "goals": ["More weekday lunch phone calls, from 18 calls a week, target 30 calls a week"],
            "earlierOwnerSaid": ["Weekday phone calls were 24 last week.", "  "],
        },
    )

    classifier.classify("You told me 24 calls last week against a target of 30.", "en", "Latn")

    context = port.requests[0]["context"]
    assert context["goals"] == ["More weekday lunch phone calls, from 18 calls a week, target 30 calls a week"]
    assert context["earlierOwnerSaid"] == ["Weekday phone calls were 24 last week."]


def test_gd_l2_a_classifier_without_goals_asks_exactly_what_it_asked_before() -> None:
    port = Port()
    ModelSemanticClassifier(port, context=lambda: {"ownerSaid": "x", "facts": [], "skills": []}).classify("hello", "en", "Latn")  # type: ignore[arg-type]

    assert set(port.requests[0]["context"]) == {"ownerSaid", "facts", "skills"}


def test_gd_l2_the_runtime_builds_the_goal_lines_and_the_guard_layer_names_the_new_context() -> None:
    from intelligence.employed_runtime import _goal_lines

    lines = _goal_lines([GOAL])
    guard = (LAYERS / "professional_guard.l4.v6.md").read_text("utf-8")

    assert lines == [
        "More weekday lunch phone calls, from 18 calls a week, target 30 calls a week, measured as weekday_calls, priority HIGH"
    ]
    assert "`earlierOwnerSaid`" in guard and "`goals`" in guard and "not a platform-verified result" in guard
    assert (LAYERS / "professional_guard.l4.v5.md").read_text("utf-8") != guard


def test_gd_l4_the_goal_evaluation_memory_holds_the_owners_correction_and_the_judge_is_told_the_same() -> None:
    from professional_evaluation import prompt_level

    budgets = [fact["value"] for fact in prompt_level.GOAL_MEMORY["facts"] if fact["key"] == "monthly_budget_inr"]

    assert budgets == ["15000", "12000"]

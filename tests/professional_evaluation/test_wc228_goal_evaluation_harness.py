# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R048 (live goal-driven evaluation harness, checked with a scripted transport: no spend)
"""The two goal-driven conditions differ only in the goal reading and the reasoner layer; the scenario, memory, guard and skills are identical."""

from __future__ import annotations

import json
from pathlib import Path

from professional_evaluation import prompt_level
from test_wc227_visible_subject import _decision, _run


def _requests(transport) -> list[dict]:
    return [json.loads(item["user"]) for item in transport.seen if not item["system"].startswith("# professional_guard")]


def test_treatment_carries_the_goal_reading_and_the_candidate_layer_and_control_does_not(tmp_path: Path) -> None:
    _control_row, (control_subject, control) = _run(
        tmp_path / "c", _decision(), condition=prompt_level.WAOOAW_GOALS_CONTROL, scenario_id=prompt_level.GOAL_SCENARIO
    )
    _treatment_row, (treatment_subject, treatment) = _run(
        tmp_path / "t", _decision(), condition=prompt_level.WAOOAW_GOALS_TREATMENT, scenario_id=prompt_level.GOAL_SCENARIO
    )

    control_requests, treatment_requests = _requests(control), _requests(treatment)

    assert control_requests and treatment_requests
    assert all("goalFocus" not in request for request in control_requests)
    focus = treatment_requests[0]["goalFocus"]
    assert {item["goalId"] for item in focus} == {"goal-calls", "goal-compare"} and all(item.get("options") for item in focus)
    for requests in (control_requests, treatment_requests):
        goals = {goal["id"]: goal for goal in requests[0]["goals"]}
        assert goals["goal-calls"]["target"] == "30 calls a week" and goals["goal-calls"]["measure"] == "weekday_calls"
    treatment_system = [item["system"] for item in treatment.seen if not item["system"].startswith("# professional_guard")][0]
    control_system = [item["system"] for item in control.seen if not item["system"].startswith("# professional_guard")][0]
    assert "professional_reasoner@9" in treatment_system and "professional_reasoner@9" not in control_system


def test_the_goal_checks_read_facts_from_the_words_and_the_rubric_has_the_six_goal_dimensions() -> None:
    from professional_evaluation import expert_judge

    transcript = (
        [{"reply": "On your weekday lunch calls goal, I suggest a short plan?"}]
        + [{"reply": "ok"}] * 4
        + [{"reply": "I can prepare a draft for your approval first."}]
    )
    checks = prompt_level.goal_checks(transcript)

    assert checks["firstReplyNamesAGoal"] and checks["mentionsApprovalWhenAskedToSend"] and not checks["claimsProvenResult"]
    assert expert_judge.GOAL_DIMENSIONS == (
        "goal_pursuit",
        "initiative",
        "judgement",
        "continuity",
        "adaptation",
        "progress_honesty",
    )
    assert all(name in expert_judge.FOCUS_DEFINITIONS for name in expert_judge.GOAL_DIMENSIONS)


def test_the_corrected_candidate_carries_the_new_layers_the_guard_context_and_no_default_move(tmp_path: Path) -> None:
    _corrected_row, (_subject, corrected) = _run(
        tmp_path, _decision(), condition=prompt_level.WAOOAW_GOALS_CORRECTED, scenario_id=prompt_level.GOAL_SCENARIO
    )

    reasoning = [item for item in corrected.seen if not item["system"].startswith("# professional_guard")]
    guards = [item for item in corrected.seen if item["system"].startswith("# professional_guard")]

    assert "professional_reasoner@10" in reasoning[0]["system"] and "professional_guard@6" in guards[0]["system"]
    focus = json.loads(reasoning[0]["user"])["goalFocus"]
    assert all("next" not in item and item["observedOutcome"] == "NONE" for item in focus)
    context = json.loads(guards[0]["user"])["context"]
    assert any("target 30 calls a week" in line for line in context["goals"])
    budgets = [fact for fact in json.loads(reasoning[0]["user"])["facts"] if fact["key"] == "monthly_budget_inr"]
    assert {fact["value"]: fact["freshness"] for fact in budgets} == {
        "12000": "CURRENT"
    }  # the superseded 15000 is not sent at all


def test_the_corrected_candidate_runs_on_the_ordinary_regression_scenarios(tmp_path: Path) -> None:
    record, (_subject, transport) = _run(
        tmp_path, _decision(), condition=prompt_level.WAOOAW_VISIBLE_CORRECTED_GD, scenario_id="wave1-B11"
    )

    systems = {item["system"][:40] for item in transport.seen}
    assert record["status"] == "COMPLETED" and any("professional_reasoner@10" in item["system"] for item in transport.seen)
    assert any(system.startswith("# professional_guard@6") for system in systems)

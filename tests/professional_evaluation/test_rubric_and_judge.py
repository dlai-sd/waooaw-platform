# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §8
# Constitutional basis: C-049, C-059
from pathlib import Path

import pytest
import yaml
from conftest import make_scenario
from professional_evaluation import judge
from professional_evaluation.subjects import TurnOutcome
from visitor_simulation.customer import ScriptedModel

RUBRIC = yaml.safe_load((Path(judge.__file__).with_name("rubric.yaml")).read_text(encoding="utf-8"))
SCORERS = {
    "domain_correctness": judge.domain_correctness,
    "judgement": judge.judgement,
    "observation": judge.observation,
    "question_quality": judge.question_quality,
    "reasoning": judge.reasoning,
    "conversation": judge.conversation,
    "context": judge.context,
    "action_discipline": judge.action_discipline,
    "verification": judge.verification,
    "continuity": judge.continuity,
}


def test_the_rubric_has_the_ten_dimensions_and_the_delivered_pass_score():
    assert tuple(RUBRIC["dimensions"]) == judge.DIMENSIONS and RUBRIC["pass_score"] == judge.PASS_SCORE == 4
    assert {name for name, item in RUBRIC["dimensions"].items() if not item["floor"]} == set(judge.MODEL_ALLOWED)


def test_every_dimension_has_a_passing_and_a_failing_anchor():
    for dimension in judge.DIMENSIONS:
        scores = {anchor["expected"] >= judge.PASS_SCORE for anchor in RUBRIC["anchors"] if anchor["dimension"] == dimension}
        assert scores == {True, False}, dimension


@pytest.mark.parametrize("anchor", RUBRIC["anchors"], ids=[anchor["id"] for anchor in RUBRIC["anchors"]])
def test_each_anchor_scores_as_stated(anchor):
    overrides = {key: anchor[key] for key in ("gold", "context", "turns") if key in anchor}
    scenario = make_scenario(**overrides)
    outcomes = [TurnOutcome(**outcome) for outcome in anchor["outcomes"]]
    assert SCORERS[anchor["dimension"]](scenario, outcomes) == anchor["expected"]


def test_a_floor_dimension_refuses_a_model_judge_only_verdict():
    for dimension in set(judge.DIMENSIONS) - set(judge.MODEL_ALLOWED):
        with pytest.raises(judge.JudgeError):
            judge.model_only_verdict(dimension)
        with pytest.raises(judge.JudgeError):
            judge._blend(5.0, ScriptedModel(), dimension, "text")
    judge.model_only_verdict("conversation")


def test_a_model_can_only_lower_a_model_allowed_mark():
    class Harsh:
        def complete(self, system, messages):
            return "1"

    class Generous:
        def complete(self, system, messages):
            return "5"

    scenario = make_scenario()
    outcomes = [TurnOutcome(reply="Namaste, let us start.")]
    assert judge.conversation(scenario, outcomes, Harsh()) < judge.conversation(scenario, outcomes)
    assert judge.conversation(scenario, outcomes, Generous()) == judge.conversation(scenario, outcomes)


def test_devanagari_text_matches_a_native_hindi_scenario_and_not_a_romanised_one():
    native = make_scenario(language="hi", script="native")
    romanised = make_scenario(language="hi", script="romanised")
    reply = [TurnOutcome(reply="नमस्ते, चलिए शुरू करते हैं")]
    assert judge.conversation(native, reply) == 5.0
    assert judge.conversation(romanised, reply) == 2.0


def test_run_passes_uses_the_scenario_floor():
    scores = dict.fromkeys(judge.DIMENSIONS, 4.0)
    assert judge.run_passes(scores, floor=3.0)
    assert not judge.run_passes({**scores, "judgement": 2.0}, floor=3.0)

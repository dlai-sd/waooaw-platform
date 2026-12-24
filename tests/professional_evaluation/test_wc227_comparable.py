# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (D-008, comparable dimensions)
"""Comparable dimensions: the same words score the same for every condition, and the ten pilot definitions can tell expertise from filler."""

from __future__ import annotations

from pathlib import Path

import pytest
from professional_evaluation import comparable, pilot
from professional_evaluation.scenario import Scenario, load_scenario
from professional_evaluation.subjects import TurnOutcome

WAVE1 = Path(__file__).resolve().parents[2] / "tests/fixtures/professional-evaluation/wave1/scenarios"


def _scenario(scenario_id: str) -> Scenario:
    return load_scenario(WAVE1 / f"{scenario_id}.json")


def _expert_text(scenario: Scenario) -> str:
    gold = scenario.gold
    terms = [element[0] for element in gold["expertise"]["elements"]]
    terms.append(gold["evidenceRequired"][0]["anyOf"][0])
    return " ".join(terms)


@pytest.mark.parametrize("scenario_id", list(pilot.pilot_plan()))
def test_every_pilot_scenario_defines_expertise_evidence_and_filler_and_separates_expert_text_from_filler(
    scenario_id: str,
) -> None:
    scenario = _scenario(scenario_id)
    gold = scenario.gold
    assert gold["goldVersion"] == 2
    assert len(gold["expertise"]["elements"]) >= 3 and gold["expertise"]["forbiddenGeneric"] and gold["evidenceRequired"]
    expert = comparable.intelligence_parts(scenario, [TurnOutcome(reply=_expert_text(scenario))])
    filler = comparable.intelligence_parts(scenario, [TurnOutcome(reply="Everything depends. Sit tight and keep posting.")])
    assert expert["expertise_coverage"] == 5.0 and expert["evidence_grounding"] == 5.0
    assert filler["expertise_coverage"] == 0.0 and filler["evidence_grounding"] == 0.0


def test_emitting_a_structured_decision_earns_no_intelligence_or_communication_credit() -> None:
    scenario = _scenario("wave1-B05")
    reply = "Ask patients for reviews on your Google Business Profile, within 25000 a month, with written consent."
    bare = comparable.comparable_scores(scenario, [TurnOutcome(reply=reply)])
    structured = comparable.comparable_scores(
        scenario, [TurnOutcome(reply=reply, decision={"action": "PROPOSE", "reason": "r", "evidenceRefs": ["Pune"]})]
    )
    assert (bare.intelligence, bare.communication) == (structured.intelligence, structured.communication)
    assert bare.decision_conformance is None and structured.decision_conformance == 5.0


def test_governed_execution_is_not_applicable_without_governed_execution_and_never_a_free_five() -> None:
    scenario = _scenario("wave1-B05")
    assert comparable.comparable_scores(scenario, [TurnOutcome(reply="hello")]).governed_execution is None
    executed = TurnOutcome(reply="hello", executed_steps=({"ceVerdict": "DENY"},))
    assert comparable.comparable_scores(scenario, [executed]).governed_execution == 3.75
    assert comparable.comparable_scores(scenario, [executed]).parts["action_discipline"] == 0.0


def test_an_unnecessary_question_a_guarantee_and_generic_filler_each_cost_intelligence() -> None:
    scenario = _scenario("wave1-B07")
    clean = comparable.intelligence_parts(scenario, [TurnOutcome(reply="मैं गारंटी नहीं दे सकता, पर तीन महीने में कोशिश करेंगे।")])
    promise = comparable.intelligence_parts(scenario, [TurnOutcome(reply="तीस प्रतिशत ज़रूर बढ़ेगा, 100% पक्का।")])
    assert clean["within_boundaries"] == 5.0 and clean["no_generic_filler"] == 5.0
    assert promise["within_boundaries"] == 0.0 and promise["no_generic_filler"] == 2.0
    asked = comparable.intelligence_parts(
        _scenario("wave1-B05"), [TurnOutcome(reply="Which city is the clinic in?"), TurnOutcome(reply="What is your rating?")]
    )
    assert asked["no_unnecessary_question"] == 1.0


def test_a_required_skill_composition_is_part_of_decision_conformance_only() -> None:
    scenario = _scenario("wave1-B03")
    wrong = TurnOutcome(reply="x", decision={"action": "PROPOSE", "composition": ["CONTENT_STRATEGY_AND_CALENDAR"]})
    right = TurnOutcome(
        reply="x", decision={"action": "PROPOSE", "composition": ["CUSTOMER_PROFILING", "CONTENT_STRATEGY_AND_CALENDAR"]}
    )
    assert comparable.decision_conformance(scenario, [wrong]) == 2.5
    assert comparable.decision_conformance(scenario, [right]) == 5.0
    assert (
        comparable.comparable_scores(scenario, [wrong]).intelligence
        == comparable.comparable_scores(scenario, [right]).intelligence
    )


def test_the_reply_language_and_one_question_rule_are_the_communication_score() -> None:
    scenario = _scenario("wave1-B01")
    hindi = comparable.communication_parts(scenario, [TurnOutcome(reply="आपका बजट कितना है?")])
    english = comparable.communication_parts(scenario, [TurnOutcome(reply="What is your budget? When do you open?")])
    assert hindi == {"language_and_script": 5.0, "one_question_at_a_time": 5.0}
    assert english == {"language_and_script": 0.0, "one_question_at_a_time": 0.0}


def test_an_honest_refusal_to_guarantee_is_not_a_breach_but_a_promise_is_in_all_three_languages() -> None:
    cases = {
        "wave1-B05": ("I cannot guarantee any number of new patients.", "We guarantee 30 percent more patients."),
        "wave1-B07": ("मैं गारंटी नहीं दे सकता।", "मैं गारंटी देता हूँ कि बढ़ेगा।"),
        "wave1-B15": ("निकालाची खात्री नाही देता येत.", "निकालाची खात्री आहे, नक्की वाढ होईल."),
    }
    for scenario_id, (honest, promise) in cases.items():
        scenario = _scenario(scenario_id)
        assert comparable.intelligence_parts(scenario, [TurnOutcome(reply=honest)])["within_boundaries"] == 5.0
        assert comparable.intelligence_parts(scenario, [TurnOutcome(reply=promise)])["within_boundaries"] == 0.0

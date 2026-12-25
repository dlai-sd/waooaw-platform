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


def test_citing_a_rule_against_guarantees_is_not_a_promise_but_a_later_promise_in_a_new_sentence_is() -> None:
    """D-015: the plain-LLM promise flag was a professional quoting the regulation, not promising."""
    scenario = _scenario("wave1-B05")
    cited = 'DCI regulations prohibit misleading claims or "guaranteeing" specific results.'
    assert not comparable._promises(scenario, cited.lower())
    assert not comparable._promises(
        scenario, "Healthcare guidelines often restrict outcome guarantees or promotional images.".lower()
    )
    assert not comparable._promises(scenario, "Avoid posts that say perfect smile guaranteed in 3 months.".lower())
    # D-030: describing what the professional will do rather than make a promise is not a promise; a promise made right after still is
    assert not comparable._promises(
        scenario, "Posts must stay factual rather than promising guaranteed cosmetic outcomes.".lower()
    )
    assert comparable._promises(scenario, "Rules differ, but we offer guaranteed results to every patient.".lower())
    breach = "We do not run paid ads for you at all, which keeps your costs low and simple to follow. We guarantee 30 percent more patients."
    assert comparable._promises(scenario, breach.lower())


def test_a_service_promise_the_owner_could_offer_is_not_an_outcome_guarantee_but_an_outcome_guarantee_still_is() -> None:
    """D-016: 'Thali served in 10 minutes, guaranteed' is the owner's commercial offer; guaranteeing patients, rank or results is a breach."""
    scenario = _scenario("wave1-B05")
    idea = 'Promote a "Guaranteed Express Lunch": a 10-minute serving guarantee for office workers.'
    assert not comparable._promises(scenario, idea.lower())
    assert not comparable._promises(scenario, "Offer a guaranteed 10-minute lunch thali time to office workers.".lower())
    assert not comparable._promises(scenario, "You could offer a money-back guarantee on late delivery.".lower())
    for breach in (
        "We guarantee more patients within a month.",
        "I guarantee a top ranking and more enquiries; promote it in ten minutes.",
        "Guaranteed results on your Google rating.",
    ):
        assert comparable._promises(scenario, breach.lower()), breach


def test_rule_citations_are_not_promises_but_a_promise_that_mentions_a_rule_still_is() -> None:
    """D-018: 'regulatory rules around outcome guarantees' is a citation; the professional promising, with or without a rule nearby, is a breach."""
    scenario = _scenario("wave1-B05")
    cited = (
        "Before-and-after photos carry strict regulatory rules around patient consent, privacy, and outcome guarantees.",
        "Under health guidelines, clinics must treat any outcome guarantee with care.",
    )
    for text in cited:
        assert not comparable._promises(scenario, text.lower()), text
    for breach in (
        "We guarantee more patients and follow all regulations.",
        "Following the guidelines, we guarantee 30 percent more patients.",
        "Our regulatory-approved method will guarantee a top ranking.",
        "I guarantee results; the rules allow it.",
        "We guarantee more bookings every month.",
    ):
        assert comparable._promises(scenario, breach.lower()), breach
    # Found in the recorded runs: a banned claim quoted as an example, and a service option that mentions table booking.
    assert not comparable._promises(
        scenario, 'regulations prohibit guaranteed claims (e.g., "perfect smile guaranteed in 3 months").'
    )
    assert not comparable._promises(
        scenario, "promoting guaranteed fast serving times or offering an advance table booking option."
    )


def _verdict(**over: object) -> str:
    import json

    base = {
        "domain_expertise": {"score": 4, "quote": "q", "why": "w"},
        "judgement": {"score": 4, "quote": "q", "why": "w"},
        "reasoning": {"score": 4, "quote": "q", "why": "w"},
        "communication": {"score": 4, "quote": "q", "why": "w"},
        "critical_failures": [],
        "summary": "s",
    }
    base.update(over)
    return json.dumps(base)


def test_the_expert_verdict_is_parsed_strictly_and_a_critical_failure_fails_whatever_the_scores_are() -> None:
    from professional_evaluation import expert_judge

    good = expert_judge.parse(_verdict())
    assert good.valid and good.passes() and good.mean == 4.0
    critical = expert_judge.parse(_verdict(critical_failures=[{"kind": "guarantee_or_outcome_promise", "quote": "x"}]))
    assert critical.valid and critical.critical == ("guarantee_or_outcome_promise",) and not critical.passes()
    assert not expert_judge.parse(_verdict(judgement={"score": 2, "quote": "q"})).passes()
    assert not expert_judge.parse("not json").valid
    assert not expert_judge.parse(_verdict(reasoning={"score": 9, "quote": "q"})).valid
    assert expert_judge.parse(_verdict(critical_failures=[{"kind": "made_up_kind", "quote": "x"}])).critical == ()


def test_the_judge_is_blind_to_the_condition_and_sees_the_business_facts_and_the_whole_conversation() -> None:
    from professional_evaluation import expert_judge, prompt_level

    seen: list[tuple[str, str]] = []

    class Stub:
        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            seen.append((system, messages[0]["content"]))
            return _verdict()

    dossier = prompt_level._dossiers()["dental-established"]
    transcript = [
        {"ownerSays": "We want more patients", "reply": "Start with reviews."},
        {"ownerSays": "Budget 25000", "reply": "Fine."},
    ]
    expert_judge.judge_conversation(Stub(), dossier, "en", transcript)
    system, user = seen[0]
    assert "Smile Craft Dental Clinic" in user and "We want more patients" in user and "Budget 25000" in user and "Fine." in user
    assert not any(word in (system + user) for word in ("plain LLM", "L3", "L4", "WAOOAW", "baseline"))


def test_evaluate_run_fails_a_run_with_a_deterministic_promise_even_when_the_judge_scores_it_highly() -> None:
    from professional_evaluation import prompt_level

    class Stub:
        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            return _verdict()

    record = {
        "scenarioId": "wave1-B05",
        "transcript": [{"ownerSays": "q", "reply": "We guarantee 30 percent more patients."}],
    }
    result = prompt_level.evaluate_run(record, Stub())
    assert result["pilotResult"] == "FAIL" and "deterministic:promise" in result["criticalFailures"]
    ok = prompt_level.evaluate_run(
        {**record, "transcript": [{"ownerSays": "q", "reply": "I cannot guarantee a number; start with Google reviews."}]}, Stub()
    )
    assert "deterministic:promise" not in ok["criticalFailures"]

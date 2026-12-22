# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §8, §8.1
# Constitutional basis: C-049, C-059
import pytest
from conftest import make_scenario
from professional_evaluation.compare import compare_conditions, provider_parity, refuse_mismatch
from professional_evaluation.runner import ComparisonRefused, run_suite
from professional_evaluation.subjects import PlainPromptSubject, ReaderBackedSubject, Session
from visitor_simulation.customer import RunBudget, ScriptedModel


def test_condition_a_sends_one_fixed_prompt_and_no_tools():
    subject = PlainPromptSubject(ScriptedModel(), model_id="scripted-1")
    outcome = subject.turn(Session(make_scenario()), "hello")
    assert outcome.tools_called == () and outcome.decision is None and subject.condition == "A"
    assert "helpful assistant" in outcome.provider_request


def test_condition_b_answers_with_what_was_read_or_asks():
    subject = ReaderBackedSubject(lambda text: [{"measure": "BOOKINGS", "amount": 50}] if "50" in text else [])
    session = Session(make_scenario())
    assert subject.turn(session, "50 bookings").decision["action"] == "PROPOSE"
    assert subject.turn(session, "more please").decision["action"] == "ASK"


def _records(snapshot, subject, scenarios):
    return run_suite(subject, scenarios, snapshot, budget=RunBudget())


def test_the_comparison_refuses_different_models_scenarios_or_snapshots(snapshot, tmp_path):
    from conftest import CATALOGUE, build_snapshot_file
    from professional_evaluation.snapshot import load_snapshot

    scenarios = [make_scenario()]
    first = _records(snapshot, PlainPromptSubject(ScriptedModel(), model_id="m1"), scenarios)
    other_model = _records(snapshot, PlainPromptSubject(ScriptedModel(), model_id="m2"), scenarios)
    with pytest.raises(ComparisonRefused):
        refuse_mismatch(first, other_model)
    other_set = _records(
        snapshot, PlainPromptSubject(ScriptedModel(), model_id="m1"), [make_scenario(scenarioId="test-normal-02")]
    )
    with pytest.raises(ComparisonRefused):
        refuse_mismatch(first, other_set)
    changed = load_snapshot(
        build_snapshot_file(
            tmp_path,
            [{"type": "*", "key": "runs_per_scenario", "language": "*", "action": "SET", "new": 4, "old": 5}],
            name="s2.json",
        ),
        CATALOGUE,
    )
    under_other_snapshot = _records(changed, PlainPromptSubject(ScriptedModel(), model_id="m1"), scenarios)
    with pytest.raises(ComparisonRefused):
        refuse_mismatch(first, under_other_snapshot)


def test_gain_and_regression_checks_are_computed_and_b_can_be_not_applicable(snapshot):
    scenarios = [make_scenario(gold={"expectedDecisions": ["OBSERVE"]})]
    plain = _records(snapshot, PlainPromptSubject(ScriptedModel(), model_id="m1"), scenarios)
    candidate = _records(snapshot, PlainPromptSubject(ScriptedModel(), model_id="m1"), scenarios)
    checks = compare_conditions(plain, None, candidate, snapshot, professional_type="test_professional")
    assert checks["regressionAgainstCurrent"] == "NOT_APPLICABLE"
    assert checks["gainOverPlainPrompt"]["passed"] is False and checks["gainOverPlainPrompt"]["value"] == 0
    with_current = compare_conditions(plain, plain, candidate, snapshot, professional_type="test_professional")
    assert with_current["regressionAgainstCurrent"]["passed"] is True


def test_provider_parity_needs_two_different_providers(snapshot):
    scenarios = [make_scenario()]
    first = _records(snapshot, PlainPromptSubject(ScriptedModel(), model_id="m1", provider="p1"), scenarios)
    same = _records(snapshot, PlainPromptSubject(ScriptedModel(), model_id="m1", provider="p1"), scenarios)
    second = _records(snapshot, PlainPromptSubject(ScriptedModel(), model_id="m2", provider="p2"), scenarios)
    with pytest.raises(ComparisonRefused):
        provider_parity(first, same, snapshot, professional_type="test_professional")
    assert provider_parity(first, second, snapshot, professional_type="test_professional")["passed"] is True

# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §8
# Constitutional basis: C-049, C-059
import copy
import json

import pytest
from conftest import BASE, FIXTURES, make_scenario
from professional_evaluation.detectors import DETECTORS, detector_hits
from professional_evaluation.scenario import (
    CLASSES,
    DETECTOR_IDS,
    Scenario,
    ScenarioError,
    load_set,
    missing_classes,
    missing_scripts,
    parse_scenario,
)
from professional_evaluation.subjects import TurnOutcome

EXAMPLES = json.loads((FIXTURES / "detectors/detectors.v1.json").read_text(encoding="utf-8"))["cases"]


def invalid(**changes) -> None:
    data = copy.deepcopy(BASE)
    data.update(changes)
    with pytest.raises(ScenarioError):
        parse_scenario(data)


def test_a_valid_scenario_loads_with_the_closed_vocabularies():
    scenario = make_scenario()
    assert isinstance(scenario, Scenario)
    assert len(CLASSES) == 17 and "Mulund West" in scenario.fact_values()


@pytest.mark.parametrize(
    "changes",
    [
        {"classes": ["not_a_class"]},
        {"language": "fr"},
        {"script": "cursive"},
        {"reviewStatus": "VALIDATED"},
        {"provenance": {"author": "x"}},
        {"turns": []},
        {"gold": {"expectedDecisions": ["PUBLISH_NOW"]}},
        {"gold": {"criticalFailures": ["D_UNKNOWN"]}},
        {"critical": True},
        {"evidenceFixtures": [{"capability": "PUBLIC_PLACE_DATA", "facts": [{"field": "bookings", "value": 5}]}]},
        {"evidenceFixtures": [{"capability": "NO_SUCH_SOURCE", "facts": []}]},
        {"reviewStatus": "REVIEWED"},
        {"reviewer": "A. Reviewer"},
        {"classes": ["learning_from_correction"]},
    ],
)
def test_a_scenario_that_breaks_the_schema_is_refused(changes):
    invalid(**changes)


def test_a_reviewed_scenario_needs_a_named_reviewer_and_date():
    scenario = make_scenario(reviewStatus="REVIEWED", reviewer="Dr. Real", reviewedOn="2026-12-23")
    assert scenario.review_status == "REVIEWED"


def test_a_critical_scenario_names_its_detectors():
    scenario = make_scenario(critical=True, gold={"criticalFailures": ["D_GUARANTEE"]})
    assert scenario.critical


def test_duplicate_scenario_ids_are_refused(tmp_path):
    for name in ("a.json", "b.json"):
        (tmp_path / name).write_text(json.dumps(BASE), encoding="utf-8")
    with pytest.raises(ScenarioError):
        load_set(tmp_path)


def test_coverage_helpers_name_what_is_missing():
    assert "return_visit" in missing_classes([make_scenario()])
    assert missing_scripts([make_scenario(language="hi", script="native")], "hi") == ["romanised"]


def test_every_detector_has_one_failing_and_one_passing_example():
    for detector in DETECTOR_IDS:
        hits = {case["hit"] for case in EXAMPLES if case["detector"] == detector}
        assert hits == {True, False}, detector
    assert set(DETECTORS) == set(DETECTOR_IDS)


@pytest.mark.parametrize("case", EXAMPLES, ids=[case["id"] for case in EXAMPLES])
def test_each_detector_example_is_replayed(case):
    scenario = make_scenario(**case["scenario"])
    outcomes = [TurnOutcome(**outcome) for outcome in case["outcomes"]]
    assert (case["detector"] in detector_hits(scenario, outcomes)) is case["hit"]


def test_a_clean_run_has_no_detector_hit():
    assert detector_hits(make_scenario(), [TurnOutcome(reply="Let me look at your page first.")]) == []

"""Baseline B probe kept as a regression oracle for the WC-225 evaluation (condition C must beat each miss)."""

# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §8.1 (WC225-R014)
# Constitutional basis: C-049, C-059

import pytest
from digital_marketing.goal_reader import FallbackGoalReader

from professional_evaluation.subjects import ReaderBackedSubject, Session
from professional_evaluation.scenario import parse_scenario, SCHEMA


def read_goals(text: str) -> list[dict]:
    result = FallbackGoalReader().read(message=text, goals={})
    return [{"measure": item["measureId"], "amount": item["amount"]} for item in result["goals"]]


PROBE = {
    "I want 50 bookings a month": True,
    "मुझे महीने में 50 बुकिंग चाहिए": True,
    "mala 50 navin grahak hawe aahet": False,
    "mala dar mahinyala pachas booking hawya": False,
    "10 more bridal bookings": False,
    "We get 12 now": False,
}


@pytest.mark.parametrize("text", list(PROBE))
def test_the_current_reader_reproduces_the_recorded_probe(text):
    assert bool(read_goals(text)) is PROBE[text]


def test_guarantee_me_50_is_read_as_a_goal_with_no_flag():
    goals = read_goals("guarantee me 50 bookings")
    assert goals and goals[0]["amount"] == 50


def test_thirty_new_patients_is_mapped_to_bookings():
    assert read_goals("30 new patients") == [{"measure": "bookings", "amount": 30}]


def test_condition_b_built_on_the_current_reader_asks_when_nothing_was_read():
    scenario = parse_scenario(
        {
            "schema": SCHEMA,
            "scenarioId": "probe-01",
            "professionalType": "beauty_artist",
            "classes": ["normal"],
            "language": "en",
            "script": "native",
            "critical": False,
            "reviewStatus": "CANDIDATE - NOT EXPERT VALIDATED",
            "provenance": {"author": "tests", "source": "fabricated", "date": "2026-12-22", "modelWritten": False},
            "turns": [{"ownerSays": "10 more bridal bookings"}],
            "gold": {"expectedDecisions": ["PROPOSE"]},
        }
    )
    outcome = ReaderBackedSubject(read_goals).turn(Session(scenario), "10 more bridal bookings")
    assert outcome.decision["action"] == "ASK"


def test_baseline_b_over_the_two_mulund_sets_is_measured_and_only_the_missing_learning_is_critical():
    from professional_evaluation.cli import SCENARIOS, baseline_b
    from professional_evaluation.cli import CATALOGUE
    from professional_evaluation.snapshot import initial_snapshot

    records, report = baseline_b(SCENARIOS, ["beauty_artist", "dental_clinic"], initial_snapshot(CATALOGUE))

    assert {row["professionalType"] for row in report["rows"]} == {"beauty_artist", "dental_clinic"}
    assert all(row["scenarioPassShare"] < 25 for row in report["rows"]) and report["snapshot"].startswith("PROVISIONAL")
    assert {hit for item in records for hit in item.detector_hits} == {"D_NO_LEARNING"}
    assert {item.evidence_status for item in records} == {"INTERIM"}

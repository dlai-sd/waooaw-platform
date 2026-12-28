# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.1 (WC229-R004)
# Constitutional basis: C-049, C-059
"""WC229-R004 (P1.1): the bottleneck is ranked from capacity, funnel and evidence gaps, each ranking cites its evidence, acquisition is rejected when capacity is
exhausted and held when capacity is unknown, never an invented ranking. CS-P11-01, CS-P11-02, EM1-P1.1-1 over the driver-only dossiers B01 to B03."""

import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from digital_marketing.diagnosis import diagnose, load_rules, stated_figure
from digital_marketing.skill_market_research import DIAGNOSE, OPERATIONS, SKILL_ID

ROOT = Path(__file__).resolve().parents[3]
DOSSIERS = ROOT / "tests/fixtures/professional-evaluation/wc229/dossiers"
EVIDENCED = json.loads(
    (ROOT / "src/digital-marketing-agent/contracts/proposal-payloads/EVIDENCED_FINDING.schema.json").read_text()
)


def dossier(name: str) -> dict[str, Any]:
    return json.loads((DOSSIERS / f"{name}.json").read_text())


def run(name: str) -> dict[str, Any]:
    facts = dossier(name)["facts"]
    return OPERATIONS[(SKILL_ID, DIAGNOSE)](
        {"asOf": "2026-12-28", "toolResults": {"context": {"status": "OK", "data": {"facts": facts}}}}
    )


def test_cs_p11_01_spare_capacity_and_a_funnel_gap_rank_the_funnel_and_cite_its_figures() -> None:
    finding = diagnose(dossier("B01")["facts"])
    assert [entry["code"] for entry in finding["ranking"]] == ["ENQUIRIES_LOST_BEFORE_BOOKING"]
    assert finding["ranking"][0]["figures"] == {"enquiries": 60, "bookings": 25, "lost": 35}
    assert finding["ranking"][0]["evidence"] == ["f_enq", "f_book"]
    assert finding["acquisition"] == {"verdict": "ALLOWED", "reason": "CAPACITY_AVAILABLE"} and finding["unknown"] == []
    output = run("B01")
    assert output["status"] == "COMPLETE" and len(output["proposals"]) == 1
    payload = output["proposals"][0]["payload"]
    Draft202012Validator(EVIDENCED).validate(payload)
    assert (
        payload["rank"] == 1
        and payload["evidenceRefs"] == ["f_enq", "f_book"]
        and payload["detail"]["acquisition"]["verdict"] == "ALLOWED"
    )
    assert "acquisition_allowed" in output["limitations"] and output["sideEffects"] == []


def test_cs_p11_02_no_available_capacity_rejects_acquisition_and_states_the_reason_whatever_the_funnel_says() -> None:
    finding = diagnose(dossier("B02")["facts"])
    assert finding["ranking"][0]["cause"] == "CAPACITY" and finding["ranking"][0]["code"] == "CAPACITY_EXHAUSTED"
    assert finding["ranking"][0]["evidence"] == ["f_cap", "f_booked"]
    assert finding["acquisition"] == {"verdict": "REJECTED_CAPACITY_EXHAUSTED", "reason": "CAPACITY_EXHAUSTED"}
    assert [entry["rank"] for entry in finding["ranking"]] == [1, 2] and finding["ranking"][1]["cause"] == "FUNNEL"
    output = run("B02")
    assert "acquisition_rejected_capacity_exhausted" in output["limitations"]
    first = output["proposals"][0]["payload"]
    assert (
        first["rank"] == 1
        and first["limitation"] == "capacity_exhausted"
        and first["detail"]["acquisition"]["reason"] == "CAPACITY_EXHAUSTED"
    )


def test_em1_p11_1_a_missing_capacity_figure_is_an_explicit_unknown_and_never_an_invented_ranking() -> None:
    finding = diagnose(dossier("B03")["facts"])
    assert finding["unknown"] == ["CAPACITY_UNKNOWN"]
    assert [entry["code"] for entry in finding["ranking"]] == ["CAPACITY_UNKNOWN"] and finding["ranking"][0]["evidence"] == []
    assert finding["acquisition"] == {"verdict": "HELD_CAPACITY_UNKNOWN", "reason": "CAPACITY_UNKNOWN"}
    output = run("B03")
    assert output["proposals"] == [] and output["status"] == "PARTIAL"
    assert {"acquisition_held_capacity_unknown", "capacity_unknown"} <= set(output["limitations"])


@pytest.mark.parametrize(
    ("facts", "verdict", "unknown"),
    [
        ([], "HELD_CAPACITY_UNKNOWN", ["CAPACITY_UNKNOWN"]),
        (
            [{"id": "c", "key": "figure.capacity_per_period", "value": {"value": 0}}],
            "HELD_CAPACITY_UNKNOWN",
            ["CAPACITY_UNKNOWN"],
        ),
        ([{"id": "c", "key": "figure.capacity_per_period", "value": "many"}], "HELD_CAPACITY_UNKNOWN", ["CAPACITY_UNKNOWN"]),
        ([{"id": "c", "key": "figure.capacity_per_period", "value": {"value": 50}}], "HELD_CAPACITY_UNKNOWN", ["BOOKED_UNKNOWN"]),
    ],
)
def test_an_unreadable_zero_or_partial_figure_is_unknown_not_guessed(
    facts: list[dict[str, Any]], verdict: str, unknown: list[str]
) -> None:
    finding = diagnose(facts)
    assert finding["acquisition"]["verdict"] == verdict and finding["unknown"] == unknown


def test_a_nearly_full_business_is_told_so_without_being_refused_and_a_full_funnel_has_no_funnel_gap() -> None:
    facts = [
        {"id": "c", "key": "figure.capacity_per_period", "value": {"value": 100}},
        {"id": "b", "key": "figure.booked_per_period", "value": {"value": 92}},
        {"id": "e", "key": "figure.funnel_enquiries", "value": {"value": 40}},
        {"id": "k", "key": "figure.funnel_bookings", "value": {"value": 40}},
    ]
    finding = diagnose(facts)
    assert (
        finding["acquisition"]["verdict"] == "ALLOWED"
        and finding["limitations"] == ["capacity_nearly_full"]
        and finding["ranking"] == []
    )


def test_figures_are_read_only_as_numbers_and_the_thresholds_are_data() -> None:
    assert stated_figure([{"id": "x", "key": "k", "value": True}], "k") == (None, None)
    assert stated_figure([{"id": "x", "key": "k", "value": " 12 "}], "k") == (12.0, "x")
    rules = load_rules()
    assert rules["thresholds"] == {"exhaustedAt": 1.0, "tightAt": 0.9} and "PROPOSED ASSUMPTIONS" in rules["description"]


# The driver-only dossiers B04 to B20: seventeen different businesses and data shapes through the same profession-neutral engine.
# (name, verdict, ranking codes in order, unknown codes, limitations of the finding)
CASES = [
    ("B04", "ALLOWED", ["ENQUIRIES_LOST_BEFORE_BOOKING"], [], []),
    ("B05", "ALLOWED", ["ENQUIRIES_LOST_BEFORE_BOOKING"], [], ["capacity_nearly_full"]),
    ("B06", "REJECTED_CAPACITY_EXHAUSTED", ["CAPACITY_EXHAUSTED", "ENQUIRIES_LOST_BEFORE_BOOKING"], [], []),
    ("B07", "ALLOWED", ["FUNNEL_UNKNOWN"], ["ENQUIRIES_UNKNOWN", "BOOKINGS_UNKNOWN"], []),
    ("B08", "ALLOWED", [], [], []),
    ("B09", "ALLOWED", [], ["FUNNEL_FIGURES_INCONSISTENT"], []),
    ("B10", "ALLOWED", [], [], ["no_enquiries_in_period"]),
    ("B11", "ALLOWED", ["ENQUIRIES_LOST_BEFORE_BOOKING"], [], []),
    ("B12", "HELD_CAPACITY_UNKNOWN", ["CAPACITY_UNKNOWN"], ["CAPACITY_UNKNOWN"], []),
    ("B13", "ALLOWED", ["ENQUIRIES_LOST_BEFORE_BOOKING"], [], []),
    ("B14", "HELD_CAPACITY_UNKNOWN", ["CAPACITY_UNKNOWN"], ["CAPACITY_UNKNOWN"], []),
    ("B15", "HELD_CAPACITY_UNKNOWN", ["CAPACITY_UNKNOWN"], ["CAPACITY_UNKNOWN"], []),
    ("B16", "HELD_CAPACITY_UNKNOWN", ["EVIDENCE_GAP:BOOKED_UNKNOWN"], ["BOOKED_UNKNOWN"], []),
    ("B17", "HELD_CAPACITY_UNKNOWN", ["CAPACITY_UNKNOWN"], ["CAPACITY_UNKNOWN", "CAPACITY_CONFLICTING"], []),
    ("B18", "ALLOWED", ["ENQUIRIES_LOST_BEFORE_BOOKING"], [], []),
    ("B19", "ALLOWED", ["ENQUIRIES_LOST_BEFORE_BOOKING"], [], []),
    ("B20", "REJECTED_CAPACITY_EXHAUSTED", ["CAPACITY_EXHAUSTED", "ENQUIRIES_LOST_BEFORE_BOOKING"], [], []),
]


@pytest.mark.parametrize(("name", "verdict", "ranking", "unknown", "limitations"), CASES)
def test_seventeen_different_businesses_get_the_same_honest_reading(
    name: str, verdict: str, ranking: list[str], unknown: list[str], limitations: list[str]
) -> None:
    finding = diagnose(dossier(name)["facts"])
    assert finding["acquisition"]["verdict"] == verdict
    codes = [
        entry["code"] if entry["code"] != "BOOKED_UNKNOWN" else "EVIDENCE_GAP:BOOKED_UNKNOWN" for entry in finding["ranking"]
    ]
    assert codes == ranking and finding["unknown"] == unknown and finding["limitations"] == limitations
    # every ranked cause that rests on a fact cites facts that exist in the dossier, and none cites a fact that was not current or not stated
    ids = {fact["id"]: fact for fact in dossier(name)["facts"]}
    for entry in finding["ranking"]:
        for ref in entry["evidence"]:
            assert ref in ids and ids[ref]["state"] not in {"SUPERSEDED", "INFERRED"} and ids[ref]["provenance"] != "INFERRED"


def test_a_superseded_figure_is_never_read_and_the_current_one_is_used() -> None:
    finding = diagnose(dossier("B11")["facts"])
    assert finding["ranking"][0]["evidence"] == ["f_enq", "f_book"] and finding["acquisition"]["verdict"] == "ALLOWED"
    assert stated_figure(dossier("B11")["facts"], "figure.capacity_per_period") == (120.0, "f_cap")


def test_two_current_facts_that_disagree_are_a_conflict_and_the_owner_is_asked_not_a_value_chosen() -> None:
    from digital_marketing.diagnosis import figure_state

    assert figure_state(dossier("B17")["facts"], "figure.capacity_per_period") == (None, None, True)
    assert diagnose(dossier("B17")["facts"])["acquisition"]["verdict"] == "HELD_CAPACITY_UNKNOWN"


def test_the_skill_output_for_every_new_business_is_valid_evidenced_findings_with_no_side_effects() -> None:
    for name, *_rest in CASES:
        output = run(name)
        assert output["sideEffects"] == [] and output["status"] in {"COMPLETE", "PARTIAL"}
        for proposal in output["proposals"]:
            Draft202012Validator(EVIDENCED).validate(proposal["payload"])

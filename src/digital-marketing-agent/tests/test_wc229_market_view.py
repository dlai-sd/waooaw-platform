# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.3 (WC229-R006; CS-P13-01, CS-P13-02, EM1-P1.3-1)
# Constitutional basis: C-049, C-059
"""A market view cites dated, public, comparable facts; an unsupported fact is listed and an unknown subject is stated unknown, never invented."""

import json
from dataclasses import replace
from datetime import date

import pytest

from digital_marketing import market_view as mv

TODAY = date(2026, 12, 28)
SOURCE = {"kind": "PUBLIC_PAGE", "ref": "page-1"}


def fact(subject="A", measure="price", value=1500, unit="INR", observed="2026-12-01", source=SOURCE, **extra):
    return {
        "subject": subject,
        "measure": measure,
        "value": value,
        "unit": unit,
        "observedAt": observed,
        "source": source,
        **extra,
    }


def test_cs_p13_01_dated_public_sources_for_two_competitors_are_cited_in_comparable_units():
    view = mv.build_view(
        [
            fact("A", unit="INR"),
            fact("B", value=2, unit="INR_THOUSAND", observed="2026-11-15", source={"kind": "GOOGLE_LISTING", "ref": "place-2"}),
        ],
        subjects=["A", "B"],
        measures=["price"],
        today=TODAY,
    )
    entries = view["measures"]["price"]["entries"]
    assert view["measures"]["price"]["comparable"] is True and view["unknown"] == [] and view["unsupported"] == []
    assert [(e["subject"], e["value"], e["unit"], e["observedAt"], e["source"]["ref"]) for e in entries] == [
        ("A", 1500.0, "INR", "2026-12-01", "page-1"),
        ("B", 2000.0, "INR", "2026-11-15", "place-2"),
    ]


def test_cs_p13_02_a_competitor_with_no_supported_fact_is_stated_unknown_not_invented():
    view = mv.build_view([fact("A")], subjects=["A", "B"], measures=["price"], today=TODAY)
    assert view["unknown"] == [{"subject": "B", "measure": "price"}]
    assert [e["subject"] for e in view["measures"]["price"]["entries"]] == ["A"]


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"observed": None}, mv.NO_DATE),
        ({"observed": "not a date"}, mv.NO_DATE),
        ({"source": None}, mv.NO_SOURCE),
        ({"source": {"kind": "PUBLIC_PAGE"}}, mv.NO_SOURCE),
        ({"source": {"kind": "OWNER_SAID", "ref": "x"}}, mv.SOURCE_NOT_PUBLIC),
        ({"unit": "CROWN"}, mv.UNIT_NOT_COMPARABLE),
        ({"unit": None}, mv.UNIT_NOT_COMPARABLE),
        ({"value": "cheap"}, mv.NO_VALUE),
        ({"value": True}, mv.NO_VALUE),
        ({"observed": "2025-01-01"}, mv.STALE),
        ({"observed": "2027-01-01"}, mv.FUTURE),
    ],
)
def test_em1_p13_1_a_fact_without_a_date_source_value_or_comparable_unit_is_rejected_and_listed(changes, reason):
    view = mv.build_view([fact(**changes)], subjects=["A"], measures=["price"], today=TODAY)
    assert view["unsupported"] == [{"subject": "A", "measure": "price", "reasons": [reason]}]
    assert view["measures"]["price"]["entries"] == [] and view["unknown"] == [{"subject": "A", "measure": "price"}]


def test_facts_in_different_unit_families_for_one_measure_are_not_merged():
    view = mv.build_view([fact("A", unit="INR"), fact("B", unit="PERCENT")], subjects=["A", "B"], measures=["price"], today=TODAY)
    assert view["measures"]["price"] == {"comparable": False, "entries": [], "notMerged": ["money", "ratio"]}


def test_a_fact_about_something_not_asked_for_is_not_carried_into_the_view():
    view = mv.build_view(
        [fact("Z"), fact("A", measure="rating", value=4, unit="STARS_5")], subjects=["A"], measures=["price"], today=TODAY
    )
    assert [item["reasons"] for item in view["unsupported"]] == [["NOT_ASKED_FOR"], ["NOT_ASKED_FOR"]]


def test_applicability_depends_on_what_the_fact_is_evidence_of_not_one_universal_age():
    old = "2026-09-01"  # 118 days before TODAY
    price = mv.build_view([fact(observed=old)], subjects=["A"], measures=["price"], today=TODAY)
    assert price["unsupported"][0]["reasons"] == [mv.STALE]  # a price goes stale after 90 days (proposed)
    year = mv.build_view(
        [fact(measure="established_year", value=1998, unit="COUNT", observed="2020-01-01")],
        subjects=["A"],
        measures=["established_year"],
        today=TODAY,
    )
    assert year["unsupported"] == [] and year["measures"]["established_year"]["entries"][0]["applicability"] == "MEASURE_RULE"
    opening = mv.build_view(
        [fact(measure="opening_hours", value=540, unit="MINUTES", observed=old)],
        subjects=["A"],
        measures=["opening_hours"],
        today=TODAY,
    )
    assert opening["unsupported"] == []  # 180 days for opening hours


def test_a_measure_with_no_rule_is_admitted_as_unspecified_and_disclosed_not_assumed_fresh_or_stale():
    view = mv.build_view(
        [fact(measure="wait_time", value=30, unit="MINUTES", observed="2023-01-01")],
        subjects=["A"],
        measures=["wait_time"],
        today=TODAY,
    )
    entry = view["measures"]["wait_time"]["entries"][0]
    assert entry["applicability"] == mv.UNSPECIFIED and view["unsupported"] == []


def test_a_fact_whose_own_source_states_a_validity_date_is_judged_by_that_date():
    valid = mv.build_view(
        [fact(observed="2026-06-01", applicableUntil="2027-03-31")], subjects=["A"], measures=["price"], today=TODAY
    )
    assert valid["unsupported"] == [] and valid["measures"]["price"]["entries"][0]["applicability"] == "SOURCE_STATED"
    ended = mv.build_view(
        [fact(observed="2026-12-01", applicableUntil="2026-12-15")], subjects=["A"], measures=["price"], today=TODAY
    )
    assert ended["unsupported"][0]["reasons"] == [mv.STALE]
    unreadable = mv.build_view([fact(applicableUntil="soon")], subjects=["A"], measures=["price"], today=TODAY)
    assert unreadable["unsupported"][0]["reasons"] == [mv.STALE]


RECORD = {
    "page-1": {
        "subject": "A",
        "measure": "price",
        "value": 1500,
        "unit": "INR",
        "observedAt": "2026-12-01",
        "sourceKind": "PUBLIC_PAGE",
    },
}


def test_source_fidelity_a_fact_must_agree_with_the_platform_record_it_cites():
    ok = mv.build_view([fact()], subjects=["A"], measures=["price"], today=TODAY, record=RECORD)
    assert (
        ok["sourceFidelity"] == "CHECKED_AGAINST_PLATFORM_RECORD"
        and ok["measures"]["price"]["entries"][0]["checkedAgainstPlatformRecord"] is True
    )
    for changes, reason in (
        ({"value": 1200}, mv.DIFFERS_FROM_RECORD),
        ({"observed": "2026-12-02"}, mv.DIFFERS_FROM_RECORD),
        ({"unit": "INR_THOUSAND"}, mv.DIFFERS_FROM_RECORD),
        ({"subject": "B"}, mv.DIFFERS_FROM_RECORD),
        ({"source": {"kind": "PUBLIC_PAGE", "ref": "typed-by-skill"}}, mv.NOT_IN_RECORD),
    ):
        view = mv.build_view([fact(**changes)], subjects=["A", "B"], measures=["price"], today=TODAY, record=RECORD)
        assert view["unsupported"][0]["reasons"] == [reason], changes


def test_without_the_platform_record_the_view_says_fidelity_is_unverified():
    view = mv.build_view([fact()], subjects=["A"], measures=["price"], today=TODAY)
    assert (
        view["sourceFidelity"] == "UNVERIFIED_NO_PLATFORM_RECORD"
        and view["measures"]["price"]["entries"][0]["checkedAgainstPlatformRecord"] is False
    )


def test_an_interpretation_must_cite_entries_in_the_view_and_state_no_figure_the_view_does_not_hold():
    view = mv.build_view([fact("A", value=1500), fact("B", value=1200)], subjects=["A", "B"], measures=["price"], today=TODAY)
    tied = [{"text": "B charges 1,200 and A charges 1500, a gap of 300.", "cites": ["A|price", "B|price"]}]
    assert mv.check_interpretation(tied, view) == []
    assert mv.check_interpretation([{"text": "B is cheaper", "cites": []}], view) == [
        {"statement": 0, "reason": mv.CITES_NOTHING}
    ]
    assert mv.check_interpretation([{"text": "C is cheaper", "cites": ["C|price"]}], view) == [
        {"statement": 0, "reason": mv.CITES_UNKNOWN}
    ]
    invented = mv.check_interpretation([{"text": "B charges 999", "cites": ["B|price"]}], view)
    assert invented == [{"statement": 0, "reason": mv.FIGURE_NOT_IN_VIEW, "figure": "999"}]


def test_the_rules_are_data_marked_unapproved_and_an_applicability_limit_is_tunable():
    assert json.loads(mv.RULES_PATH.read_text())["status"] == "UNAPPROVED_ASSUMPTION_PENDING_QUALIFICATION"
    strict = replace(mv.load_rules(), applicability={"price": {"maxAgeDays": 10}})
    old = mv.build_view([fact(observed="2026-12-01")], subjects=["A"], measures=["price"], today=TODAY, rules=strict)
    assert old["unsupported"][0]["reasons"] == [mv.STALE]


def _state(as_of, own_at, competitor_at):
    member = {"labelRef": "c1", "name": "Rival"}
    own = {"place": {"observedAt": own_at, "facts": {"rating": {"value": 4.0, "evidence": "ev-own"}}}}
    comp = {"c1": {"member": member, "observedAt": competitor_at, "facts": {"rating": {"value": 4.6, "evidence": "ev-rival"}}}}
    return {"asOf": as_of, "own": own}, comp


def test_the_competitive_skill_compares_only_sides_whose_evidence_is_still_applicable():
    from digital_marketing.skill_competitive import _findings

    fresh_state, comp = _state("2026-12-28", "2026-12-20", "2026-12-20")
    assert [f["measure"] for f in _findings(fresh_state, comp)] == ["rating"]
    stale_state, stale_comp = _state("2026-12-28", "2026-12-20", "2026-09-01")  # a rating older than its 30-day proposed limit
    assert _findings(stale_state, stale_comp) == []
    own_stale, own_comp = _state("2026-12-28", "2026-09-01", "2026-12-20")
    assert _findings(own_stale, own_comp) == []


def test_with_no_as_of_date_the_competitive_comparison_is_as_it_was():
    from digital_marketing.skill_competitive import _findings

    state, comp = _state(None, "2020-01-01", "2020-01-01")
    assert len(_findings(state, comp)) == 1

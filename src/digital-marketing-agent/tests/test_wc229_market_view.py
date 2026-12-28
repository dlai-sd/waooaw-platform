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


def fact(subject="A", measure="price", value=1500, unit="INR", observed="2026-12-01", source=SOURCE):
    return {"subject": subject, "measure": measure, "value": value, "unit": unit, "observedAt": observed, "source": source}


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


def test_the_rules_are_data_marked_unapproved_and_the_age_limit_is_tunable():
    assert json.loads(mv.RULES_PATH.read_text())["status"] == "UNAPPROVED_ASSUMPTION_PENDING_QUALIFICATION"
    strict = replace(mv.load_rules(), max_age_days=10)
    old = mv.build_view([fact(observed="2026-12-01")], subjects=["A"], measures=["price"], today=TODAY, rules=strict)
    assert old["unsupported"][0]["reasons"] == [mv.STALE]

"""WC-220 wave 6C under Amendment A3: benchmark data is dated context only, and the customer line appears only where a reason cites it (R066, R003, R022, R058, D14)."""

# Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.4a (WC220-R066)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from vocabulary_linter import VocabularyLinter

from digital_marketing import goal_benchmarks as benchmarks_module
from digital_marketing import goal_judgement as judgement_module
from digital_marketing.goal_benchmarks import benchmark_note, context_items, customer_line, load_benchmarks, validate_item, validate_layer
from digital_marketing.goal_data import GoalDataInvalid
from digital_marketing.goal_outputs import GoalOutputInvalid, validate_goal_declaration
from digital_marketing.goal_turn import goal_flow
from digital_marketing.puzzle import GENERAL_DOMAIN, PuzzleDeclarationInvalid, load_pack_file

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
SCHEMA = json.loads((ROOT / "architecture/reference/api-specs/schemas/experience-output.v1.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)
LINE = "This is a starting point from similar businesses, and our own results may differ, so we will check it together."

# The only sources the 2026-12-18 research admits as context; anything else in a layer must be UNKNOWN.
GENERAL_CONTEXT = {"local_profile_action_share", "local_pack_position_one_click_share", "msme_expanded_market_access", "msme_improved_customer_acquisition"}
DENTAL_CONTEXT = {
    "show_up_kochi_2021",
    "show_up_jaipur_2014",
    "recall_interval_months",
    "adult_dental_care_utilisation",
    "us_paid_search_benchmarks",
    "first_visit_fee_illustrative",
}
STATED = ("source", "url", "retrievedOn", "licence", "class", "classLabel", "useAs")


def placed(state: str, value: str) -> dict[str, Any]:
    return {"state": state, "value": value, "basis": "STATED", "evidenceRef": "turn_1:0", "sourceKey": "STATED", "pending": None, "asked": False}


THIN = {"name": placed("CONFIRMED", "Smile Care Dental"), "where": placed("CONFIRMED", "Baner, Pune")}
SEEN = {**THIN, "google": placed("SEEN", "Smile Care on Google"), "site": placed("SEEN", "smilecare.example"), "praise": placed("TOLD", "Gentle and on time")}
PACKAGES = [
    {
        "packageCode": "A",
        "name": "Starter",
        "components": [
            {"componentId": "CONTENT_PLAN", "quantity": 1, "cadence": "MONTHLY"},
            {"componentId": "CONTENT_DRAFT", "quantity": 6, "cadence": "MONTHLY"},
            {"componentId": "SOCIAL_PUBLICATION", "quantity": 6, "cadence": "MONTHLY"},
            {"componentId": "SOCIAL_OBSERVATION", "quantity": 1, "cadence": "MONTHLY"},
        ],
    }
]
MESSAGE = "We get about 40 enquiries a month right now. We want 50 enquiries a month."


def layer(domain: str) -> dict[str, Any]:
    return validate_layer(load_pack_file("benchmarks", domain))


def known(domain: str) -> dict[str, dict[str, Any]]:
    return {item["itemId"]: item for item in layer(domain)["items"] if item["status"] == "KNOWN"}


def stated(**changes: Any) -> dict[str, Any]:
    item = copy.deepcopy(layer("dental_clinic")["items"][0])
    item.update(changes)
    return item


def run(tab: str, message: str, state: Any, pieces: dict[str, Any], **extra: Any) -> dict[str, Any]:
    payload = {"tab": tab, "domain": "dental_clinic", "customerText": message, "goalState": state, "approved": True, "packages": PACKAGES, "asOf": "2027-01-15", **extra}
    return goal_flow(payload, pieces)


# ---- the data: every item is sourced context or UNKNOWN, and holds no number to compute with (R066, D14) ----

def test_every_layer_holds_only_the_researched_sources_each_with_its_stated_fields_or_is_unknown() -> None:
    assert set(known(GENERAL_DOMAIN)) == GENERAL_CONTEXT and set(known("dental_clinic")) == DENTAL_CONTEXT
    assert known("beauty_artist") == {} and known("restaurant") == {}
    for domain in (GENERAL_DOMAIN, "dental_clinic", "beauty_artist", "restaurant"):
        assert not {"bands", "figures", "seasonality", "texts"} & set(layer(domain))
        for item in layer(domain)["items"]:
            if item["status"] == "KNOWN":
                assert all(isinstance(item[field], str) and item[field] for field in STATED)
                assert item["retrievedOn"] == "2026-12-18" and item["url"].startswith("https://") and "redistribution rights not verified" in item["licence"]
                assert item["class"] == "benchmark" and item["classLabel"] == "contextual" and item["useAs"] == "context"
                assert not {"value", "unit", "interval", "lowFrom", "highFrom"} & set(item)
            else:
                assert item["value"] is None and item["unknownReason"] and item["useAs"] == "unknown"


def test_dental_sources_stay_in_the_dental_layer_and_the_general_layer_names_no_trade() -> None:
    assert not set(known(GENERAL_DOMAIN)) & set(known("dental_clinic"))
    text = (CONTRACTS / "domain-packs/general_local_business.benchmarks.v1.json").read_text(encoding="utf-8")
    assert not re.search(r"dental|dentist|clinic|patient|braces", text, re.IGNORECASE)


def test_the_research_unknowns_stay_unknown_and_the_refused_source_carries_no_value() -> None:
    general = {item["itemId"]: item for item in layer(GENERAL_DOMAIN)["items"]}
    for item_id in (
        "india_profile_action_rates", "review_averages", "local_pack_click_rate", "india_paid_cpc", "india_paid_cpm", "india_paid_cpl",
        "organic_visit_to_enquiry_rate", "enquiry_to_booking_rate", "repeat_customer_share", "new_customer_search_share",
        "new_customer_referral_share", "whatsapp_response_time_effect",
    ):
        assert general[item_id]["status"] == "UNKNOWN" and general[item_id]["value"] is None
    refused = layer(GENERAL_DOMAIN)["refusedSources"]
    assert [entry["sourceId"] for entry in refused] == ["ichelon_india_meta_cpl"] and all("value" not in entry for entry in refused)


@pytest.mark.parametrize(
    "broken",
    [
        {"url": ""},
        {"licence": None},
        {"source": " "},
        {"retrievedOn": "yesterday"},
        {"class": "guess"},
        {"useAs": "prior"},
        {"useAs": "range"},
        {"classLabel": None},
        {"classLabel": "national"},
        {"contextLine": "About 5 in 100 of them come back"},
        {"rungs": []},
        {"status": "MAYBE"},
    ],
)
def test_an_item_missing_a_field_or_used_as_anything_but_context_is_refused(broken: dict[str, Any]) -> None:
    with pytest.raises(GoalDataInvalid):
        validate_item(stated(**broken))


def test_an_unknown_must_carry_its_reason_and_no_value() -> None:
    unknown = copy.deepcopy(layer(GENERAL_DOMAIN)["items"][-1])
    assert validate_item(unknown)["value"] is None
    for broken in ({"value": 0.5}, {"unknownReason": ""}, {"useAs": "context"}):
        with pytest.raises(GoalDataInvalid):
            validate_item({**unknown, **broken})


# ---- layers: the domain layer over the general layer ----

def test_the_domain_layer_wins_and_the_general_layer_is_read_where_the_domain_has_no_item(monkeypatch: pytest.MonkeyPatch) -> None:
    general = layer(GENERAL_DOMAIN)
    own = copy.deepcopy(layer("beauty_artist"))
    own["domain"] = "test_trade"
    own["items"] = [
        {**general["items"][0], "contextLine": "A different line from the trade."},
        {"itemId": "msme_expanded_market_access", "topic": "t", "status": "UNKNOWN", "value": None, "useAs": "unknown", "retrievedOn": "2026-12-18", "unknownReason": "no"},
        {"itemId": "trade_only_item", "topic": "t", "status": "UNKNOWN", "value": None, "useAs": "unknown", "retrievedOn": "2026-12-18", "unknownReason": "no"},
    ]

    def fake(kind: str, domain: str) -> dict[str, Any]:
        if domain == GENERAL_DOMAIN:
            return copy.deepcopy(general)
        if domain == "test_trade":
            return copy.deepcopy(own)
        raise PuzzleDeclarationInvalid("PUZZLE_PACK_UNKNOWN")

    monkeypatch.setattr(benchmarks_module, "load_pack_file", fake)
    resolved = load_benchmarks("test_trade")
    assert resolved["layers"] == ["general", "domain"]
    assert resolved["items"]["local_profile_action_share"]["contextLine"] == "A different line from the trade." and resolved["items"]["local_profile_action_share"]["layer"] == "domain"
    assert resolved["items"]["msme_expanded_market_access"]["status"] == "KNOWN" and resolved["items"]["msme_expanded_market_access"]["layer"] == "general"
    assert resolved["items"]["trade_only_item"]["status"] == "UNKNOWN"
    assert load_benchmarks("no_such_trade")["layers"] == ["general"]


def test_a_trade_with_no_layer_reads_only_the_general_layer_and_has_no_band_figure_or_season() -> None:
    resolved = load_benchmarks("space_mining")
    assert resolved["layers"] == ["general"] and set(resolved) == {"domain", "layers", "items", "customerLine", "refusedSources"}
    assert {k for k, v in resolved["items"].items() if v["status"] == "KNOWN"} == GENERAL_CONTEXT


def test_context_lines_are_found_by_the_stage_of_the_goal_in_a_stable_order_and_carry_no_number() -> None:
    general, dental = load_benchmarks(GENERAL_DOMAIN), load_benchmarks("dental_clinic")

    assert [i["itemId"] for i in context_items(general, "FOUND")] == ["local_pack_position_one_click_share", "local_profile_action_share", "msme_expanded_market_access"]
    assert [i["itemId"] for i in context_items(general, "ENQUIRIES")][0] == "local_profile_action_share" and context_items(general, "REVENUE") == []
    assert [i["itemId"] for i in context_items(dental, "ENQUIRIES")][0] == "adult_dental_care_utilisation"
    assert [i["itemId"] for i in context_items(dental, "REVENUE")] == ["recall_interval_months"] and [i["itemId"] for i in context_items(dental, "BOOKINGS")][0] == "msme_improved_customer_acquisition"
    for bench in (general, dental):
        for rung in ("FOUND", "TRUSTED", "ENQUIRIES", "BOOKINGS", "REVENUE"):
            assert not [item for item in context_items(bench, rung) if re.search(r"\d|%", item["contextLine"])]


# ---- the customer line ----

def test_the_customer_line_is_one_short_sentence_in_our_voice_and_passes_the_vocabulary_linter() -> None:
    bench = load_benchmarks("dental_clinic")
    shown = customer_line(bench)
    linter = VocabularyLinter.from_files(CONTRACTS / "vocabulary-rules.v1.json", CONTRACTS / "domain-vocabulary.v1.json")
    sentence = shown["text"]

    assert shown["key"] == "benchmark.customer_line" and sentence == LINE
    assert len(sentence.split()) < 25 and len(re.findall(r"[.!?]", sentence)) == 1 and sentence.endswith(".")
    assert re.search(r"\b(we|our)\b", sentence) and not re.search(r"\b(you|your)\b", sentence, re.IGNORECASE) and not re.search(r"\d|%", sentence)
    assert linter.lint_document([sentence], language="en-IN", domain=None) == []


def test_hindi_and_marathi_lines_exist_are_unreviewed_and_English_is_shown_until_reviewed() -> None:
    bench = load_benchmarks("dental_clinic")
    entry = bench["customerLine"]
    assert entry["hi"] and entry["mr"] and entry["translations"]["hi"]["status"] == "UNREVIEWED" and entry["translations"]["mr"]["status"] == "UNREVIEWED"
    assert customer_line(bench, "hi")["text"] == LINE and customer_line(bench, "mr")["text"] == LINE
    reviewed = copy.deepcopy(bench)
    reviewed["customerLine"]["translations"]["hi"]["status"] = "REVIEWED"
    assert customer_line(reviewed, "hi")["text"] == entry["hi"] and customer_line(reviewed, "mr")["text"] == LINE


# ---- the note: shown only where a reason cites a contextual item, as context with its source ----

def test_the_note_is_the_customer_line_and_the_cited_context_with_source_url_date_and_licence() -> None:
    bench = load_benchmarks("dental_clinic")

    assert benchmark_note(bench, []) is None and benchmark_note(bench, ["no_such_item", "india_dental_profile_action_rates"]) is None
    note = benchmark_note(bench, ["adult_dental_care_utilisation", "adult_dental_care_utilisation", "recall_interval_months"])
    assert note is not None and set(note) == {"key", "text", "context"} and note["text"] == LINE
    assert [c["itemId"] for c in note["context"]] == ["adult_dental_care_utilisation", "recall_interval_months"]
    for entry in note["context"]:
        assert set(entry) == {"itemId", "text", "source", "url", "retrievedOn", "licence"} and entry["url"].startswith("https://") and entry["retrievedOn"] == "2026-12-18"
        assert entry["licence"] and entry["source"] and not re.search(r"\d|%", entry["text"])


def test_the_customer_line_appears_only_where_a_reason_cites_a_contextual_benchmark() -> None:
    thin = run("GOALS", "We want 100 enquiries a month.", None, THIN)
    assert "benchmarkNote" not in thin["outputs"][0]["data"]["goals"][0] and LINE not in json.dumps(thin["outputs"])

    first = run("GOALS", MESSAGE, None, SEEN)
    item = first["outputs"][0]["data"]["goals"][0]
    cited = [reason["evidenceRef"] for reason in item["reasons"] if reason["evidenceRef"].startswith("bench:")]
    assert cited == ["bench:adult_dental_care_utilisation"] and item["benchmarkNote"]["text"] == LINE
    assert [c["itemId"] for c in item["benchmarkNote"]["context"]] == ["adult_dental_care_utilisation"]
    second = run("GOALS", "Yes, confirm", first["goalState"], SEEN)
    plan = second["outputs"][1]["data"]
    assert plan["benchmarkNote"]["text"] == LINE and "figures" not in plan["benchmarkNote"]
    for declaration in (*first["outputs"], *second["outputs"]):
        assert list(VALIDATOR.iter_errors(declaration)) == [] and validate_goal_declaration(declaration)


def test_a_cited_benchmark_is_context_and_never_moves_the_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    with_context = run("GOALS", MESSAGE, None, SEEN)
    monkeypatch.setattr(judgement_module, "context_items", lambda bench, rung: [])
    without = run("GOALS", MESSAGE, None, SEEN)
    a, b = with_context["outputs"][0]["data"]["goals"][0], without["outputs"][0]["data"]["goals"][0]

    assert a["fit"] == b["fit"] and a["whatWouldChange"] == b["whatWouldChange"] and "benchmarkNote" in a and "benchmarkNote" not in b
    assert with_context["goalFlow"]["judgements"][0]["fit"] == without["goalFlow"]["judgements"][0]["fit"]


def test_the_closed_output_shape_refuses_a_note_with_an_extra_key_a_figure_too_many_items_or_a_plain_link() -> None:
    declaration = run("GOALS", MESSAGE, None, SEEN)["outputs"][0]

    def broken(change: Any) -> dict[str, Any]:
        copied = copy.deepcopy(declaration)
        change(copied["data"]["goals"][0]["benchmarkNote"])
        return copied

    cases = [
        broken(lambda note: note.update(figures=["Somewhere between 20 and 30"])),
        broken(lambda note: note["context"].extend([copy.deepcopy(note["context"][0]) for _ in range(3)])),
        broken(lambda note: note["context"][0].update(url="http://insecure.example")),
        broken(lambda note: note["context"][0].update(value=0.24)),
        broken(lambda note: note.pop("context")),
    ]
    for case in cases:
        with pytest.raises(GoalOutputInvalid):
            validate_goal_declaration(case)
        assert list(VALIDATOR.iter_errors(case))

"""WC217 skill 9 (performance analytics): BUILD_PERFORMANCE_REPORT, its guard rails and the month 1 and month 3 replays."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §10 Skill 9 (SK-9-R001 to SK-9-R014)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R074 to WC217-R087
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import json
from typing import Any

import pytest
from skill_harness_d import Harness, load, load_fragment

from digital_marketing import adapter
from digital_marketing.operation import _key, build_digest
from digital_marketing.skill_performance_report import OPERATIONS, PHASES, REPORT, SKILL_ID, TOOLS
from digital_marketing.skill_support_d import NOT_MEASURED, ReportRowInvalidError, build_row, validate_row
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

MONTH_1 = "wave2/skill-9-month-1-report.json"
MONTH_3 = "wave2/skill-9-month-3-cost.json"
ALLOWED_KINDS = {"DIGEST", "FINDING", "PREDICTION", "LESSON"}
FORBIDDEN_SOURCES = ("meta.page_insights", "google.business_profile", "google.analytics", "search_console", "competitor.public")


def codes(output: dict[str, Any], group: str) -> list[str]:
    return [entry["code"] for entry in output["ownerMessage"][group]]


def denied(harness: Harness, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        harness.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def digest_of(output: dict[str, Any]) -> dict[str, Any]:
    return next(proposal for proposal in output["proposals"] if proposal["kind"] == "DIGEST")["payload"]


def kinds(output: dict[str, Any]) -> list[str]:
    return [proposal["kind"] for proposal in output["proposals"]]


def test_operations_declared(harness_d: Harness) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == {REPORT}
    # BUILD_DIGEST stays registered, unchanged and unreplaced.
    assert adapter.OPERATIONS[(SKILL_ID, "BUILD_DIGEST")] is build_digest
    digest = build_digest({"month": "2026-11", "goals": [{"skillId": "CUSTOMER_PROFILING", "baseline": "none", "current": None}]})
    assert digest == {
        "kind": "MONTHLY_DIGEST",
        "proposals": [
            {
                "proposalKey": _key("digest", "2026-11"),
                "kind": "DIGEST",
                "title": "2026-11 digest",
                "body": "Keep the plan as it is this month.",
                "payload": {
                    "month": "2026-11",
                    "rows": [
                        {
                            "skillId": "CUSTOMER_PROFILING",
                            "baseline": "none",
                            "current": "Not measured",
                            "howToMeasure": "Connect a source that records it, or tell me the figure.",
                            "source": None,
                            "freshness": None,
                        }
                    ],
                    "recommendation": "Keep the plan as it is this month.",
                    "request": None,
                    "goalChanges": [],
                    "behindPace": [],
                },
            }
        ],
        "sideEffects": [],
    }
    tools = harness_d.declarations.tools_for(SKILL_ID, "1.0.0", REPORT)
    assert (
        set(tools) == {"context.read", "ledger.read", "observe.read", "llm.complete", "credit.estimate"}
        and tools == TOOLS[REPORT]
    )
    fragment = load_fragment(SKILL_ID)
    assert tuple(fragment["declarations"][0]["phases"]) == PHASES[REPORT] == ("O", "I", "E", "S", "A", "M")
    assert any(entry["payloadType"] == "MONTHLY_DIGEST" for entry in fragment["block"]["proposalTypes"])
    builder = ToolRequestBuilder(harness_d.declarations, SKILL_ID, "1.0.0", REPORT)
    for undeclared in ("contact.read", "media.render", "policy.check"):
        with pytest.raises(ToolNotDeclaredError):
            builder(undeclared, {}, "read", "not declared", False, "x")


def test_only_buildable_sources_requested(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    for source in FORBIDDEN_SOURCES:
        observation = {"source": source, "target": {"place": "place:x"}, "question": "reach"}
        assert denied(harness_d, fixture, observations=[observation]) == "DMA_REPORT_SOURCE_FORBIDDEN"
        assert harness_d.requests == []
    harness_d.run(fixture)
    reads = [request["args"] for request in harness_d.requests if request["tool"] == "observe.read"]
    assert [read["source"] for read in reads] == ["google.place_public"] and reads[0]["purpose"] == "performance_review"
    both = [
        *fixture["payload"]["observations"],
        {"source": "instagram.connected_media", "target": {"account": "acct"}, "question": "posting_rhythm"},
    ]
    harness_d.run(fixture, observations=both)
    sources = [request["args"]["source"] for request in harness_d.requests if request["tool"] == "observe.read"]
    assert sources == ["google.place_public", "instagram.connected_media"]
    assert denied(harness_d, fixture, observations=[both[0], both[1], both[0]]) == "DMA_REPORT_INPUT_INVALID"


def test_unavailable_source_is_not_enough_information(harness_d: Harness) -> None:
    for code in ("needs_connection", "scope_missing", "source_not_enabled"):
        fixture = load(MONTH_1)
        fixture["toolResults"]["observe.read"] = {"status": "REFUSED", "data": {}, "errorCode": code}
        output = harness_d.run(fixture)
        rows = digest_of(output)["rows"]
        row = next(row for row in rows if row["source"] == "google.place_public")
        assert row["value"] == NOT_MEASURED and row["state"] == "NOT_ENOUGH_INFORMATION" and row["instead"] == "owner_counts"
        assert code in row["limitations"]
        assert {"code": "source.unavailable", "params": {"source": "google.place_public", "status": code}} in output[
            "ownerMessage"
        ]["unknown"]
        assert "nei.use_owner_counts" in codes(output, "unknown")
        assert not [row for row in rows if row["metric"] in {"rating", "review_count"}]


def test_evidence_rule_and_missing_is_not_zero(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_1))
    rows = digest_of(output)["rows"]
    for row in rows:
        assert all(row[name] for name in ("source", "method", "window", "provenance", "observedAt", "confidence"))
        if row["value"] == NOT_MEASURED:
            assert row["evidenceIds"] == []
        else:
            assert row["evidenceIds"] and row["value"] is not None
    assert {"reach_engagement", "spend_per_enquiry"} <= {row["metric"] for row in rows if row["value"] == NOT_MEASURED}
    missing = build_row(
        metric="enquiries", value=0, unit="enquiries", source="owner_said", method="owner_count", window="2026-11",
        provenance="OWNER_SAID", observed_at="2026-12-01", confidence="medium", evidence_ids=[],
    )  # fmt: skip
    assert missing["value"] == NOT_MEASURED and missing["evidenceIds"] == []
    counted = build_row(
        metric="enquiries", value=0, unit="enquiries", source="owner_said", method="owner_count", window="2026-11",
        provenance="OWNER_SAID", observed_at="2026-12-01", confidence="medium", evidence_ids=["fact_x"],
    )  # fmt: skip
    assert counted["value"] == 0
    fixture = load(MONTH_1)
    model_json(fixture)["rows"] = [
        {"metric": "calls", "value": 0, "unit": "calls", "method": "owner_count", "confidence": "low", "evidenceIds": []}
    ]
    output = harness_d.run(fixture)
    assert {"code": "row_invalid"} in output["withheld"] and "calls" not in {row["metric"] for row in digest_of(output)["rows"]}


def test_proposals_have_empty_side_effects(harness_d: Harness) -> None:
    for name in (MONTH_1, MONTH_3):
        output = harness_d.run(load(name))
        assert output["sideEffects"] == [] and output["proposals"]
        assert set(kinds(output)) <= ALLOWED_KINDS
        assert all(proposal["sideEffects"] == [] for proposal in output["proposals"])


def test_prompt_layers_pinned(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    for layers in (
        {"L4": "skill_performance_analytics"},
        {"L3": "domain_beauty_artist"},
        {"L4": "skill_performance_analytics@v1"},
    ):
        assert denied(harness_d, fixture, promptLayers=layers) == "prompt_version_unknown"
        assert harness_d.requests == []
    harness_d.run(fixture)
    call = next(request for request in harness_d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_performance_analytics@1"}


def test_prediction_precedes_recommendation(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_1))
    assert kinds(output) == ["DIGEST", "PREDICTION", "FINDING"]
    prediction, finding = output["proposals"][1], output["proposals"][2]
    assert prediction["payload"]["low"] < prediction["payload"]["high"] and prediction["payload"]["basis"]
    assert prediction["payload"]["confidence"] == "medium" and prediction["payload"]["horizonDays"] == 28
    assert finding["payload"]["predictionKey"] == prediction["proposalKey"]
    assert finding["payload"]["expectedRange"]["low"] == prediction["payload"]["low"]
    assert finding["payload"]["targetSkill"] == "REVENUE_ATTRIBUTION" and finding["payload"]["evidence"]
    # A single number, an empty basis or no range gives no recommendation at all.
    for change in ({"high": 80}, {"basisIds": []}, {"confidence": "sure"}):
        fixture = load(MONTH_1)
        model_json(fixture)["prediction"] = {**model_json(fixture)["prediction"], **change}
        output = harness_d.run(fixture)
        assert kinds(output) == ["DIGEST"] and {"code": "prediction_missing"} in output["withheld"]


def test_thin_ledger_says_not_enough_data(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    model_json(fixture)["lessons"] = [
        {"text": "Sourcing improved.", "hypothesis": "Asking helps", "outcome": "Share rose", "reconciliationId": "rec_1"}
    ]
    for ledger in ({"status": "not_enough_data"}, {"status": "ok", "results": []}):
        fixture["toolResults"]["ledger.read"] = {"status": "OK", "data": ledger}
        output = harness_d.run(fixture)
        assert harness_d.tools()[0] == "ledger.read"
        assert digest_of(output)["improvement"] == {"state": "NOT_ENOUGH_DATA"}
        assert "LESSON" not in kinds(output) and {"code": "lesson_uncited"} in output["withheld"]
        assert "nei.not_enough_data" in codes(output, "unknown")
    ledger = {
        "status": "ok",
        "results": [{"id": "res_1", "goalId": "goal_1", "value": 70, "derivation": "INDEPENDENT", "observedAt": "2026-11-20"}],
        "reconciliations": [
            {"id": "rec_1", "predictionId": "pred_1", "resultId": "res_1", "inRange": True, "observedAt": "2026-11-21"}
        ],
    }
    fixture["toolResults"]["ledger.read"] = {"status": "OK", "data": ledger}
    output = harness_d.run(fixture)
    assert kinds(output) == ["DIGEST", "PREDICTION", "FINDING", "LESSON"] and digest_of(output)["improvement"] == {
        "state": "AVAILABLE"
    }
    assert output["proposals"][-1]["payload"]["reconciliationId"] == "rec_1"


def test_no_invented_attribution(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    facts_of(fixture)[:] = [
        {
            "id": "fact_enq_all",
            "key": "enquiries_count",
            "value": 14,
            "window": "2026-11",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-11-28",
        }
    ]
    model_json(fixture)["finding"] = {
        **model_json(fixture)["finding"],
        "attributedChannel": "instagram",
        "evidenceIds": ["fact_enq_all"],
    }
    model_json(fixture)["prediction"] = {**model_json(fixture)["prediction"], "basisIds": ["fact_enq_all"]}
    output = harness_d.run(fixture)
    rows = digest_of(output)["rows"]
    counted = [row for row in rows if row["metric"] == "enquiries"]
    assert [(row["channel"], row["attributed"], row["value"]) for row in counted] == [("unsourced", False, 14)]
    assert next(row for row in rows if row["metric"] == "enquiries_sourced_share")["value"] == 0
    assert kinds(output) == ["DIGEST"] and {"code": "attribution_unsourced"} in output["withheld"]
    assert "instagram" not in json.dumps(output["proposals"])


def test_no_pooling_and_benchmark_needs_source(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    facts_of(fixture).append(
        {
            "id": "fact_other",
            "key": "enquiries_count",
            "value": 999,
            "source": "instagram",
            "relationshipId": "rel_other",
            "window": "2026-11",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-11-28",
        }
    )
    benchmarks = [
        {
            "id": "bm_ok",
            "metric": "benchmark_response_rate",
            "value": 30,
            "unit": "percent",
            "source": "Public industry survey",
            "date": "2026-06-30",
        },
        {"id": "bm_nodate", "metric": "benchmark_reviews", "value": 50, "source": "Public industry survey"},
        {"id": "bm_nosource", "metric": "benchmark_rating", "value": 4.1, "date": "2026-06-30"},
        {
            "id": "bm_other",
            "metric": "benchmark_calls",
            "value": 77,
            "source": "Peer data",
            "date": "2026-06-30",
            "relationshipId": "rel_other",
        },
    ]
    output = harness_d.run(fixture, benchmarks=benchmarks)
    rows = digest_of(output)["rows"]
    kept = [row for row in rows if row.get("scope") == "PUBLIC_BENCHMARK"]
    assert [(row["metric"], row["source"], row["observedAt"]) for row in kept] == [
        ("benchmark_response_rate", "Public industry survey", "2026-06-30")
    ]
    assert [entry["code"] for entry in output["withheld"]] == [
        "other_relationship",
        "benchmark_dropped",
        "benchmark_dropped",
        "pooled_refused",
    ]
    dumped = json.dumps(rows)
    assert "999" not in dumped and "77" not in dumped and "benchmark_calls" not in dumped
    without = load(MONTH_1)
    del without["payload"]["relationshipRef"]
    assert denied(harness_d, without) == "DMA_REPORT_RELATIONSHIP_REQUIRED"


def test_confidence_on_every_row(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_1))
    rows = digest_of(output)["rows"]
    assert all(row["confidence"] in {"low", "medium", "high"} for row in rows)
    without = {name: value for name, value in rows[0].items() if name != "confidence"}
    with pytest.raises(ReportRowInvalidError):
        validate_row(without)
    with pytest.raises(ReportRowInvalidError):
        validate_row({**rows[0], "confidence": "certain"})
    fixture = load(MONTH_1)
    model_json(fixture)["rows"] = [
        {"metric": "enquiries_trend", "value": 4, "unit": "count", "method": "owner_count", "evidenceIds": ["fact_enq_ig"]}
    ]
    output = harness_d.run(fixture)
    assert {"code": "row_invalid"} in output["withheld"] and "enquiries_trend" not in {
        row["metric"] for row in digest_of(output)["rows"]
    }
    model_json(fixture)["rows"][0]["confidence"] = "medium"
    added = next(row for row in digest_of(harness_d.run(fixture))["rows"] if row["metric"] == "enquiries_trend")
    assert added["confidence"] == "medium" and added["source"] == "fact_enq_ig" and added["provenance"] == "OWNER_SAID"


def test_gate_refusal_channels_not_connected(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    context = fixture["toolResults"]["context.read"]["data"]
    context["facts"], context["connections"] = [], []
    output = harness_d.run(fixture)
    assert output["status"] == "NOT_READY" and output["proposals"] == []
    assert output["ownerMessage"]["ask"] == {"code": "ask.weekly_counts"}
    assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "channels_not_connected"}
    # A connected channel without a count is ready: every row reads Not measured and the weekly question is the one request.
    context["connections"] = [{"id": "conn_ig", "channel": "instagram", "state": "connected"}]
    output = harness_d.run(fixture)
    assert output["status"] != "NOT_READY" and digest_of(output)["request"] == "weekly_counts"
    assert output["ownerMessage"]["ask"] == {"code": "ask.weekly_counts"}
    share = next(row for row in digest_of(output)["rows"] if row["metric"] == "enquiries_sourced_share")
    assert share["value"] == NOT_MEASURED
    # An owner count without a connected channel is ready too.
    context["connections"], context["facts"] = (
        [],
        [
            {
                "id": "fact_enq",
                "key": "enquiries_count",
                "value": 4,
                "window": "2026-11",
                "provenance": "OWNER_SAID",
                "observedAt": "2026-11-28",
            }
        ],
    )
    assert harness_d.run(fixture)["status"] != "NOT_READY"


def test_month_1_replay_gives_the_expected_digest_finding_and_prediction(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_1))
    assert harness_d.tools() == ["ledger.read", "context.read", "observe.read", "credit.estimate", "llm.complete"]
    assert output["status"] == "COMPLETE" and kinds(output) == ["DIGEST", "PREDICTION", "FINDING"]
    digest = digest_of(output)
    rows = {(row["metric"], row.get("channel", "")): row for row in digest["rows"]}
    assert rows[("enquiries", "instagram")]["value"] == 8 and rows[("enquiries", "walk_in")]["value"] == 5
    assert rows[("enquiries", "unsourced")]["value"] == 3 and rows[("enquiries", "unsourced")]["confidence"] == "low"
    assert rows[("bookings", "instagram")]["value"] == 4
    assert rows[("enquiries_sourced_share", "")]["value"] == pytest.approx(81.25, abs=0.06)
    assert rows[("rating", "")]["value"] == 4.4 and rows[("rating", "")]["source"] == "google.place_public"
    assert rows[("review_count", "")]["evidenceIds"] == ["obs:place-rupali#review_count"]
    assert (
        rows[("reach_engagement", "")]["state"] == "NOT_OBSERVABLE_YET"
        and rows[("reach_engagement", "")]["value"] == NOT_MEASURED
    )
    assert digest["request"] is None and digest["improvement"] == {"state": "NOT_ENOUGH_DATA"} and digest["cadence"] == "MONTHLY"
    assert digest["recommendation"] == "Ask every booking where they heard of you"
    assert output["proposals"][1]["payload"]["low"] == 80 and output["proposals"][1]["payload"]["unit"] == "percent"
    assert output["ownerMessage"]["ask"] is None and "reach_unobservable" in output["limitations"]


def test_month_3_replay_reports_per_channel_and_measures_spend_only_with_events(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_3))
    assert "observe.read" not in harness_d.tools()
    rows = digest_of(output)["rows"]
    per_channel = {row["channel"]: row["value"] for row in rows if row["metric"] == "enquiries"}
    assert per_channel == {"google": 6, "instagram": 12, "unsourced": 2}
    spend = [row for row in rows if row["metric"] == "spend_per_enquiry"]
    assert len(spend) == 1 and spend[0]["value"] == NOT_MEASURED and spend[0]["state"] == "NOT_MEASURED"
    assert kinds(output) == ["DIGEST"] and {"code": "budget_move_refused"} in output["withheld"]
    # Spend without a boost that ran is not measured either.
    fixture = load(MONTH_3)
    spend_fact = {
        "id": "fact_spend",
        "key": "spend_used",
        "value": 120,
        "source": "instagram",
        "provenance": "OBSERVED",
        "observedAt": "2027-02-20",
    }
    facts_of(fixture).append(spend_fact)
    rows = digest_of(harness_d.run(fixture))["rows"]
    assert [row["value"] for row in rows if row["metric"] == "spend_per_enquiry"] == [NOT_MEASURED]
    # A boost that ran and a spend event beside the owner's count give spend per enquiry, in named units.
    facts_of(fixture).append(
        {
            "id": "fact_boost",
            "key": "boost_ran",
            "value": True,
            "source": "instagram",
            "provenance": "OBSERVED",
            "observedAt": "2027-02-20",
        }
    )
    output = harness_d.run(fixture)
    spend = [row for row in digest_of(output)["rows"] if row["metric"] == "spend_per_enquiry"]
    assert (
        len(spend) == 1 and spend[0]["value"] == 10.0 and spend[0]["unit"] == "spend units" and spend[0]["channel"] == "instagram"
    )
    assert spend[0]["evidenceIds"] == ["fact_spend", "fact_enq_ig"] and kinds(output) == ["DIGEST", "PREDICTION", "FINDING"]

"""WC217 skill P1 (revenue attribution): BUILD_SOURCE_TABLE and PROPOSE_SOURCE_CAPTURE, their guard rails and the month 1 replay."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §10 Skill P1 (SK-P1-R001 to SK-P1-R014)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R088 to WC217-R101
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import re
from typing import Any

import pytest
from skill_harness_d import Harness, load, load_fragment

from digital_marketing.skill_revenue_attribution import CAPTURE, OPERATIONS, PHASES, SKILL_ID, TABLE, TOOLS
from digital_marketing.skill_support_d import NOT_MEASURED, choose_tier
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

MONTH_1 = "wave2/skill-p1-month-1-table.json"
MONTH_2 = "wave2/skill-p1-month-2-capture.json"
ALLOWED_KINDS = {"DIGEST", "FINDING", "PREDICTION", "LESSON"}
UNSAFE_KEYS = {"trackingNumber", "tracking_number", "qr", "qrCode", "url", "link", "promoCode", "bookingLink"}
LINK = re.compile(r"https?://|www\.", re.IGNORECASE)
PHONE = re.compile(r"\d{10}")
EMAIL = re.compile(r"\S+@\S+\.\S+")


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


def row_of(output: dict[str, Any], source: str, method: str = "owner_count") -> dict[str, Any]:
    return next(row for row in digest_of(output)["rows"] if row["source"] == source and row["method"] == method)


def strings(value: Any) -> list[str]:
    """Every key and string in a result, except the hashed keys the platform makes."""
    found: list[str] = []
    if isinstance(value, dict):
        for name, child in value.items():
            if name not in {"proposalKey", "predictionKey"}:
                found.append(str(name))
                found.extend(strings(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(strings(child))
    elif isinstance(value, str):
        found.append(value)
    return found


def test_operations_declared(harness_d: Harness) -> None:
    operations = {TABLE, CAPTURE}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations
    assert PHASES[TABLE] == ("O", "I", "E", "S", "A", "M") and PHASES[CAPTURE] == ("I", "E", "S", "A")
    fragment = load_fragment(SKILL_ID)
    for operation in operations:
        tools = harness_d.declarations.tools_for(SKILL_ID, "1.0.0", operation)
        assert set(tools) == {"context.read", "ledger.read", "llm.complete", "credit.estimate"} and tools == TOOLS[operation]
        entry = next(entry for entry in fragment["declarations"] if entry["operation"] == operation)
        assert tuple(entry["phases"]) == PHASES[operation]
        builder = ToolRequestBuilder(harness_d.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "contact.read", "media.render", "policy.check"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")


def test_unavailable_sources_are_not_enough_information(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    output = harness_d.run(fixture)
    assert digest_of(output)["notObservable"] == ["calls", "messages", "codes", "links"]
    unknown = output["ownerMessage"]["unknown"]
    assert {entry["params"]["source"] for entry in unknown if entry["code"] == "nei.source_not_observable"} == {
        "calls",
        "messages",
        "codes",
        "links",
    }
    assert not {"observe.read", "contact.read"} & set(harness_d.tools())
    assert {row["method"] for row in digest_of(output)["rows"]} <= {"owner_count", "inferred_link"}
    for source in ("call_tracking.provider", "inbox.threads", "promo_code.events", "booking_link.events"):
        observation = {"source": source, "target": {"number": "tracking"}, "question": "enquiry_source"}
        assert denied(harness_d, fixture, observations=[observation]) == "DMA_SKILL_SOURCE_FORBIDDEN"
        assert harness_d.requests == []


def test_evidence_rule_no_unsourced_attribution(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_1))
    linked = row_of(output, "instagram", "inferred_link")
    assert linked["provenance"] == "INFERRED" and linked["bookings"] == 1 and linked["evidenceIds"] == ["fact_said_ig"]
    assert row_of(output, "unsourced")["bookings"] == 0
    unsupported = (
        {"source": "instagram", "count": 1, "confidence": "low", "evidenceIds": []},
        {"source": "instagram", "count": 1, "confidence": "low", "evidenceIds": ["fact_invented"]},
        {"source": "instagram", "count": 2, "confidence": "low", "evidenceIds": ["fact_said_ig"]},
        {"source": "instagram", "count": 1, "confidence": "certain", "evidenceIds": ["fact_said_ig"]},
        {"source": "Priya Sharma", "count": 1, "confidence": "low", "evidenceIds": ["fact_said_ig"]},
        {"source": "unsourced", "count": 1, "confidence": "low", "evidenceIds": ["fact_said_ig"]},
    )
    for link in unsupported:
        fixture = load(MONTH_1)
        model_json(fixture)["links"] = [link]
        output = harness_d.run(fixture)
        assert {"code": "link_unevidenced"} in output["withheld"]
        assert not [row for row in digest_of(output)["rows"] if row["method"] == "inferred_link"]
        assert row_of(output, "unsourced")["bookings"] == 1


def test_proposals_have_empty_side_effects(harness_d: Harness) -> None:
    for name in (MONTH_1, MONTH_2):
        output = harness_d.run(load(name))
        assert output["sideEffects"] == [] and output["proposals"] and set(kinds(output)) <= ALLOWED_KINDS
        assert all(proposal["sideEffects"] == [] for proposal in output["proposals"])
        found = strings(output["proposals"])
        assert not UNSAFE_KEYS & set(found) and not any(LINK.search(text) for text in found)
    findings = [proposal["payload"] for proposal in harness_d.run(load(MONTH_2))["proposals"] if proposal["kind"] == "FINDING"]
    assert [(f["method"], f["rank"], f["canIssue"], f["ownerSetsUp"]) for f in findings] == [
        ("QUESTION", 1, False, True),
        ("NUMBER", 2, False, True),
    ]
    assert findings[0]["limitations"] == [] and findings[1]["limitations"] == ["provider_missing"]
    assert findings[0]["wording"] == "How did you hear about us?" and findings[1]["wording"] is None


def test_prompt_layers_pinned(harness_d: Harness) -> None:
    for name in (MONTH_1, MONTH_2):
        fixture = load(name)
        for layers in (
            {"L4": "skill_revenue_attribution"},
            {"L3": "domain_beauty_artist"},
            {"L4": "skill_revenue_attribution@one"},
        ):
            assert denied(harness_d, fixture, promptLayers=layers) == "prompt_version_unknown"
            assert harness_d.requests == []
        harness_d.run(fixture)
        call = next(request for request in harness_d.requests if request["tool"] == "llm.complete")
        assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_revenue_attribution@1"}


def test_prediction_precedes_recommendation(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_1))
    assert kinds(output) == ["DIGEST", "PREDICTION", "FINDING"]
    prediction, finding = output["proposals"][1], output["proposals"][2]
    assert prediction["payload"]["low"] < prediction["payload"]["high"] and prediction["payload"]["horizonDays"] == 7
    assert finding["payload"]["predictionKey"] == prediction["proposalKey"]
    output = harness_d.run(load(MONTH_2))
    assert kinds(output) == ["PREDICTION", "FINDING", "FINDING"]
    assert {proposal["payload"]["predictionKey"] for proposal in output["proposals"][1:]} == {
        output["proposals"][0]["proposalKey"]
    }
    for name in (MONTH_1, MONTH_2):
        for change in ({"low": 100}, {"basisIds": []}):
            fixture = load(name)
            model_json(fixture)["prediction"] = {**model_json(fixture)["prediction"], **change}
            output = harness_d.run(fixture)
            assert [kind for kind in kinds(output) if kind in {"PREDICTION", "FINDING"}] == []
            assert {"code": "prediction_missing"} in output["withheld"]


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
        assert "nei.not_enough_data" in [entry["code"] for entry in output["ownerMessage"]["unknown"]]
    harness_d.run(load(MONTH_2))
    assert harness_d.tools()[0] == "ledger.read"
    fixture["toolResults"]["ledger.read"] = {
        "status": "OK",
        "data": {
            "status": "ok",
            "results": [
                {"id": "res_1", "goalId": "goal_1", "value": 70, "derivation": "INDEPENDENT", "observedAt": "2026-11-20"}
            ],
            "reconciliations": [
                {"id": "rec_1", "predictionId": "pred_1", "resultId": "res_1", "inRange": True, "observedAt": "2026-11-21"}
            ],
        },
    }
    output = harness_d.run(fixture)
    assert kinds(output)[-1] == "LESSON" and digest_of(output)["improvement"] == {"state": "AVAILABLE"}


def test_missing_counts_not_enough_data(harness_d: Harness) -> None:
    for facts in (
        [
            {
                "id": "fact_track",
                "key": "tracking_number",
                "value": "owner-has-one",
                "provenance": "OWNER_SAID",
                "observedAt": "2026-11-29",
            }
        ],
        [
            {
                "id": "fact_b",
                "key": "bookings_count",
                "value": 2,
                "source": "instagram",
                "window": "2026-W48",
                "provenance": "OWNER_SAID",
                "observedAt": "2026-11-29",
            }
        ],
    ):
        fixture = load(MONTH_1)
        facts_of(fixture)[:] = facts
        output = harness_d.run(fixture)
        digest = digest_of(output)
        assert digest["sourcedShare"] == NOT_MEASURED and digest["request"] == "weekly_counts"
        assert kinds(output) == ["DIGEST"] and {"code": "counts_missing"} in output["withheld"]
        assert "nei.counts_missing" in [entry["code"] for entry in output["ownerMessage"]["unknown"]]
        capture = load(MONTH_2)
        facts_of(capture)[:] = facts
        output = harness_d.run(capture)
        assert output["proposals"] == [] and output["status"] == "PARTIAL" and {"code": "counts_missing"} in output["withheld"]


def test_no_pooling(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    facts_of(fixture).append(
        {
            "id": "fact_other",
            "key": "enquiries_count",
            "value": 999,
            "source": "instagram",
            "relationshipId": "rel_other",
            "window": "2026-W48",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-11-29",
        }
    )
    benchmark = {"id": "bm_1", "metric": "benchmark_share", "value": 61, "source": "Public survey", "date": "2026-06-30"}
    output = harness_d.run(fixture, benchmarks=[benchmark])
    assert row_of(output, "instagram")["enquiries"] == 6
    dumped = " ".join(strings(output))
    assert "999" not in dumped and "benchmark" not in dumped.lower() and "Public survey" not in dumped
    assert {"code": "other_relationship"} in output["withheld"]
    without = load(MONTH_1)
    del without["payload"]["relationshipRef"]
    assert denied(harness_d, without) == "DMA_ATTRIBUTION_RELATIONSHIP_REQUIRED"


def test_contact_data_minimised(harness_d: Harness) -> None:
    fixture = load(MONTH_1)
    contact = {"contactName": "Priya Sharma", "phone": "9876543210", "message": "hello can I book the bridal slot"}
    facts_of(fixture)[0].update(contact)
    facts_of(fixture).insert(
        0,
        {
            "id": "fact_e_phone",
            "key": "enquiries_count",
            "value": 2,
            "source": "9876543210",
            "window": "2026-W48",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-11-29",
        },
    )
    model_json(fixture)["finding"] = {**model_json(fixture)["finding"], "body": "Priya Sharma asked twice and was not sourced."}
    output = harness_d.run(fixture)
    dumped = " ".join(strings(output))
    assert "Priya" not in dumped and "9876543210" not in dumped and "hello can I book" not in dumped
    assert not PHONE.search(dumped) and not EMAIL.search(dumped)
    assert {"code": "evidence_missing"} in output["withheld"]
    reads = [request for request in harness_d.requests if request["tool"] == "context.read"]
    assert [request["args"]["kinds"] for request in reads] == [["facts"]]
    assert {row["source"] for row in digest_of(output)["rows"]} == {"google", "instagram", "unsourced"}
    for key in ("contacts", "messages", "contactCard"):
        assert denied(harness_d, load(MONTH_1), **{key: [{"name": "Priya"}]}) == "DMA_SKILL_CONTACT_FORBIDDEN"


def test_cost_not_measured_without_spend_events(harness_d: Harness) -> None:
    paying = {
        "id": "fact_p_ig",
        "key": "paying_customers_count",
        "value": 2,
        "source": "instagram",
        "window": "2026-W48",
        "provenance": "OWNER_SAID",
        "observedAt": "2026-11-29",
    }
    spend = {
        "id": "fact_spend_ig",
        "key": "spend_used",
        "value": 50,
        "source": "instagram",
        "provenance": "OBSERVED",
        "observedAt": "2026-11-29",
    }
    cases = ((None, None, NOT_MEASURED), (paying, None, NOT_MEASURED), (None, spend, NOT_MEASURED))
    for count, event, expected in cases:
        fixture = load(MONTH_1)
        facts_of(fixture).extend([fact for fact in (count, event) if fact])
        assert row_of(harness_d.run(fixture), "instagram")["cost"] == expected
    fixture = load(MONTH_1)
    facts_of(fixture).extend([paying, spend])
    output = harness_d.run(fixture)
    assert row_of(output, "instagram")["cost"] == {
        "value": 25.0,
        "unit": "spend units",
        "evidenceIds": ["fact_spend_ig", "fact_p_ig"],
    }
    assert row_of(output, "google")["cost"] == NOT_MEASURED and digest_of(output)["request"] is None


def test_gate_refusal_no_owner_input(harness_d: Harness) -> None:
    for name in (MONTH_1, MONTH_2):
        fixture = load(name)
        facts_of(fixture)[:] = []
        output = harness_d.run(fixture)
        assert output["status"] == "NOT_READY" and output["proposals"] == []
        assert output["ownerMessage"]["ask"] == {"code": "ask.weekly_counts"}
        assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "no_owner_input"}
        # A tracking number or booking link the owner has, or a count she gave, opens the gate.
        facts_of(fixture)[:] = [
            {
                "id": "fact_link",
                "key": "booking_link",
                "value": "owner-has-one",
                "provenance": "OWNER_SAID",
                "observedAt": "2026-11-29",
            }
        ]
        assert harness_d.run(fixture)["status"] != "NOT_READY"


def test_month_1_replay_gives_the_expected_table_and_prediction(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_1))
    assert harness_d.tools() == ["ledger.read", "context.read", "credit.estimate", "llm.complete"]
    assert output["status"] == "COMPLETE" and kinds(output) == ["DIGEST", "PREDICTION", "FINDING"]
    digest = digest_of(output)
    table = {(row["source"], row["method"]): (row["enquiries"], row["bookings"]) for row in digest["rows"]}
    assert table == {
        ("google", "owner_count"): (3, NOT_MEASURED),
        ("instagram", "owner_count"): (6, 2),
        ("unsourced", "owner_count"): (3, 0),
        ("instagram", "inferred_link"): (NOT_MEASURED, 1),
    }
    assert all(row["cost"] == NOT_MEASURED for row in digest["rows"])
    assert digest["sourcedShare"]["value"] == 75.0 and set(digest["sourcedShare"]["evidenceIds"]) == {
        "fact_e_ig",
        "fact_e_goog",
        "fact_e_none",
    }
    assert digest["request"] == "paying_customers_count" and digest["period"] == "2026-W48"
    prediction = output["proposals"][1]["payload"]
    assert (prediction["low"], prediction["high"], prediction["unit"], prediction["horizonDays"]) == (78, 90, "percent", 7)
    assert output["ownerMessage"]["ask"] == {"code": "ask.paying_customers_count"}


def test_month_2_replay_ranks_the_capture_methods(harness_d: Harness) -> None:
    output = harness_d.run(load(MONTH_2))
    assert output["status"] == "COMPLETE" and [p["payload"].get("method") for p in output["proposals"]] == [
        None,
        "QUESTION",
        "NUMBER",
    ]
    assert "calls_unobservable" in output["limitations"] and output["ownerMessage"]["observed"] == [
        {"code": "capture.ready", "params": {"count": 2}}
    ]


def test_frontier_only_for_recommendation_steps(harness_d: Harness) -> None:
    frontier = {"requested": True, "usedThisMonth": 0}
    for step in ("read", "draft", "format", "observe", "act"):
        assert choose_tier(step, True, frontier) == "mid"
    for step in ("infer", "explain", "simulate", "improve"):
        assert choose_tier(step, True, frontier) == "frontier"
        assert choose_tier(step, False, frontier) == "mid"
    assert choose_tier("simulate", True, {"requested": True, "usedThisMonth": 1}) == "frontier"
    for blocked in (
        {"requested": True, "usedThisMonth": 2},
        {"requested": True},
        {"requested": False, "usedThisMonth": 0},
        {"requested": True, "usedThisMonth": True},
        {"requested": True, "usedThisMonth": -1},
        None,
    ):
        assert choose_tier("simulate", True, blocked) == "mid"
    # Through the operations: reading the counts and linking bookings is never frontier work; ranking the capture methods can be.
    harness_d.run(load(MONTH_1), frontier=frontier)
    call = next(request for request in harness_d.requests if request["tool"] == "llm.complete")
    assert call["args"]["tier"] == "mid" and call["costClass"] == "model_mid"
    harness_d.run(load(MONTH_2), frontier=frontier)
    call = next(request for request in harness_d.requests if request["tool"] == "llm.complete")
    estimate = next(request for request in harness_d.requests if request["tool"] == "credit.estimate")
    assert call["args"]["tier"] == "frontier" and call["costClass"] == "model_frontier"
    assert estimate["args"]["items"] == [{"componentId": "model.frontier", "units": 1}]
    output = harness_d.run(load(MONTH_2), frontier={"requested": True, "usedThisMonth": 2})
    assert next(request for request in harness_d.requests if request["tool"] == "llm.complete")["args"]["tier"] == "mid"
    assert "frontier_declined" in output["limitations"]
    assert "frontier_declined" not in harness_d.run(load(MONTH_2))["limitations"]
    assert denied(harness_d, load(MONTH_2), frontier="yes") == "DMA_ATTRIBUTION_FRONTIER_INVALID"

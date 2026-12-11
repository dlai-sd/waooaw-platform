"""WC214 skill 1 (MARKET_RESEARCH_AND_MATURITY): ASSESS_MATURITY and REFRESH_MATURITY, evidence rules, predictions and readiness gates."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §6 Skill 1 section 10 (SK-1-R001 to SK-1-R015)
# Constitutional basis: C-041, C-049, C-062, C-063, C-091

from __future__ import annotations

import copy
import json
from types import SimpleNamespace
from typing import Any

import pytest
from digital_marketing import skill_market_research as skill
from digital_marketing.adapter import OPERATIONS as ADAPTER_OPERATIONS
from digital_marketing.employment import MATURITY_DIMENSIONS
from digital_marketing.operation import enrich_public_footprint
from digital_marketing.skill_shared_a import LAYER
from digital_marketing.skills import SkillInputDenied
from digital_marketing.tool_loop import SkillOperationRouter, ToolNotDeclaredError, ToolRequestBuilder
from skill_replay_a import (
    check_output,
    declarations,
    limitation_sources,
    load_replay,
    registry,
    replay,
    run_fixture,
    unknown_codes,
)

SKILL = "MARKET_RESEARCH_AND_MATURITY"
COMPETITORS = "skill-1-competitors-not-observable.json"
REFRESH = "skill-1-quarter-refresh-not-enough-data.json"
DISPUTE = "skill-1-owner-disputes-a-dimension.json"
REF = "observation:obs_g1"


def _model(**body: Any) -> dict[str, Any]:
    return {"status": "OK", "data": {"text": json.dumps(body)}}


def _lift(metric: str, low: float, high: float, ref: str = REF) -> dict[str, Any]:
    return {
        "metric": metric,
        "low": low,
        "high": high,
        "unit": "points",
        "confidence": "medium",
        "horizonDays": 90,
        "basis": [ref],
    }


def _scored(dimension_id: str, score: int) -> dict[str, Any]:
    return {"score": score, "confidence": 0.7, "refs": [REF]}


def _dimensions(proposals: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        proposal["payload"]["dimensionId"]: proposal["payload"]
        for proposal in proposals
        if proposal["payload"]["type"] == "MATURITY_DIMENSION_FINDING"
    }


def _inputs(count: int, scores: tuple[int, ...] = (2, 4, 6, 8, 10, 5, 7, 3, 9, 1)) -> list[dict[str, Any]]:
    return [
        {
            "dimensionId": MATURITY_DIMENSIONS[index],
            "score": scores[index],
            "evidenceRefs": [f"ev_{index:02d}"],
            "confidence": 0.6,
        }
        for index in range(count)
    ]


def test_operations_declared() -> None:
    declared = declarations(SKILL)
    for operation in ("ASSESS_MATURITY", "REFRESH_MATURITY"):
        assert set(declared.tools_for(SKILL, "1.0.0", operation)) == {
            "ledger.read",
            "context.read",
            "credit.estimate",
            "observe.read",
            "llm.complete",
            "policy.check",
        }
    builder = ToolRequestBuilder(declared, SKILL, "1.0.0", "ASSESS_MATURITY")
    with pytest.raises(ToolNotDeclaredError):
        builder("contact.read", {"contactId": "c1"}, "none", "x", False, "x")
    router = SkillOperationRouter(registry(SKILL), declared, skill.OPERATIONS)
    envelope = SimpleNamespace(skill_id=SKILL, skill_version="1.0.0")
    assert router.declares(envelope, {"op": "REFRESH_MATURITY"}, "ledger.read")
    assert not router.declares(envelope, {"op": "REFRESH_MATURITY"}, "media.render")
    # PUBLIC_ENRICHMENT, INDUCTION_TURN and the default handler are not touched by this module
    assert (SKILL, "PUBLIC_ENRICHMENT") not in skill.OPERATIONS
    assert (SKILL, "INDUCTION_TURN") not in skill.OPERATIONS
    assert not [key for key in skill.STEPPED_OPERATIONS if key[1] in {"PUBLIC_ENRICHMENT", "INDUCTION_TURN"}]
    assert ADAPTER_OPERATIONS[(SKILL, "PUBLIC_ENRICHMENT")] is enrich_public_footprint
    assert (SKILL, "INDUCTION_TURN") in ADAPTER_OPERATIONS


def test_findings_shape_and_side_effects() -> None:
    def scored(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["llm.complete"] = _model(
            summary="Only the Google profile could be read.",
            dimensions={
                "ONLINE_PRESENCE": _scored("ONLINE_PRESENCE", 6),
                "SOCIAL_BUZZ": _scored("SOCIAL_BUZZ", 9),
                "MEASUREMENT": {"score": 4, "confidence": 0.5, "refs": ["made_up_ref"]},
                "LEAD_HANDLING": {"score": 11, "confidence": 0.5, "refs": [REF]},
            },
            fixes=[],
        )

    _, result = run_fixture(skill, COMPETITORS, scored)
    dimensions = _dimensions(result.output["proposals"])
    assert set(dimensions) == {"ONLINE_PRESENCE"}  # an unknown id, an unsupported ref and an out-of-range score are all dropped
    assert dimensions["ONLINE_PRESENCE"]["evidenceRefs"] == [REF]
    assert dimensions["ONLINE_PRESENCE"]["provenance"] == "INFERRED"
    assert result.output["maturity"]["state"] == "IN_PROGRESS"
    assert result.output["maturity"]["auditScore"] is None
    assert result.output["maturity"]["evidenceCoverage"] == "1/10"
    outputs = [run_fixture(skill, name)[1].output for name in (COMPETITORS, REFRESH, DISPUTE)]
    outputs.append(
        skill.assess_maturity_offline(
            {"operation": "ASSESS_MATURITY", "target": {"handle": "rupali.bridal"}, "asOf": "2026-12-09"}
        )
    )
    outputs.append(skill.assess_maturity_offline({"operation": "ASSESS_MATURITY"}))
    for output in outputs:
        assert output["sideEffects"] == []
        assert all(not proposal.get("sideEffects") for proposal in output["proposals"])
        for payload in _dimensions(output["proposals"]).values():
            assert payload["dimensionId"] in MATURITY_DIMENSIONS
            assert payload["evidenceRefs"]


def test_prompt_layers_pinned() -> None:
    fixture = load_replay(COMPETITORS)
    result = replay(skill, SKILL, "ASSESS_MATURITY", fixture["payload"], fixture["toolResults"])
    calls = [request for request in result.requests if request["tool"] == "llm.complete"]
    assert len(calls) == 1
    layers = calls[0]["args"]["promptLayers"]
    assert set(layers) == {"L3", "L4"}
    assert all(LAYER.fullmatch(value) for value in layers.values())
    assert layers["L4"] == "skill_market_research_maturity@1"
    for bad in (
        {"L4": "skill_market_research_maturity"},
        {"L3": "domain_beauty_artist@latest", "L4": "skill_market_research_maturity@1"},
    ):
        with pytest.raises(SkillInputDenied, match="prompt_version_unknown"):
            replay(skill, SKILL, "ASSESS_MATURITY", {**fixture["payload"], "promptLayers": bad}, fixture["toolResults"])
    with pytest.raises(SkillInputDenied, match="DMA_PROMPT_LAYER_NOT_ALLOWED"):
        replay(
            skill,
            SKILL,
            "ASSESS_MATURITY",
            {**fixture["payload"], "promptLayers": {"L2": "platform_rules@1"}},
            fixture["toolResults"],
        )
    for operation in ("ASSESS_MATURITY", "REFRESH_MATURITY"):
        refused = {**fixture["payload"], "operation": operation, "promptLayers": {"L4": "unpinned"}}
        with pytest.raises(SkillInputDenied, match="prompt_version_unknown"):
            replay(skill, SKILL, operation, refused, fixture["toolResults"])


def test_prediction_before_fix_list() -> None:
    def fixes(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["llm.complete"] = _model(
            summary="Content consistency and the online profile are the two places to start.",
            dimensions={
                "ONLINE_PRESENCE": _scored("ONLINE_PRESENCE", 6),
                "CONTENT_CONSISTENCY": _scored("CONTENT_CONSISTENCY", 3),
                "MEASUREMENT": _scored("MEASUREMENT", 4),
            },
            fixes=[
                {
                    "dimensionId": "CONTENT_CONSISTENCY",
                    "text": "Post on a steady rhythm.",
                    "whoActs": "OWNER",
                    "lift": _lift("content_score", 1, 2),
                },
                {
                    "dimensionId": "ONLINE_PRESENCE",
                    "text": "Add photos to the profile.",
                    "whoActs": "AGENT",
                    "lift": _lift("presence_score", 2, 4),
                },
                {
                    "dimensionId": "MEASUREMENT",
                    "text": "Track enquiries.",
                    "whoActs": "OWNER",
                    "lift": _lift("measure_score", 3, 3),
                },
            ],
        )

    _, result = run_fixture(skill, COMPETITORS, fixes)
    proposals = result.output["proposals"]
    fix_findings = [
        index for index, proposal in enumerate(proposals) if proposal["payload"].get("detail", {}).get("kind") == "ranked_fix"
    ]
    assert len(fix_findings) == 2  # the third fix has a single-number lift and is dropped
    for index in fix_findings:
        before = proposals[index - 1]
        assert before["kind"] == "PREDICTION"
        assert before["payload"]["dimensionId"] == proposals[index]["payload"]["detail"]["dimensionId"]
        assert before["payload"]["low"] < before["payload"]["high"]
        assert before["payload"]["confidence"] in {"low", "medium", "high"}
        assert before["payload"]["horizonDays"] == 90
    assert [proposals[index]["payload"]["rank"] for index in fix_findings] == [1, 2]
    assert proposals[fix_findings[0]]["payload"]["detail"]["dimensionId"] == "ONLINE_PRESENCE"  # the larger lift ranks first
    assert "prediction.unavailable" in unknown_codes(result.output)


def test_no_login_gated_source_requested() -> None:
    fixture = load_replay(COMPETITORS)
    gated = (
        "instagram.public_profile",
        "facebook.page_public",
        "google.business_profile",
        "meta.page_insights",
        "search.local_results",
        "competitor.public",
    )
    payload = copy.deepcopy(fixture["payload"])
    payload["observations"] = [payload["observations"][0]] + [
        {"source": source, "target": {"handle": "rupali.bridal"}, "question": "public_counts"} for source in gated
    ]
    result = replay(skill, SKILL, "ASSESS_MATURITY", payload, fixture["toolResults"])
    check_output(result.output, SKILL)
    assert result.sources() == ["google.place_public"]
    assert set(gated) <= limitation_sources(result.output)
    assert not [
        request for request in result.requests if request["tool"] == "observe.read" and request["args"]["source"] in gated
    ]


def test_terms_blocked_and_benchmark_citation() -> None:
    fixture = load_replay(COMPETITORS)
    fed = copy.deepcopy(fixture["toolResults"])
    fed["observe.read:google.place_public"] = {
        "status": "REFUSED",
        "errorCode": "terms_blocked",
        "data": {"status": "terms_blocked", "facts": []},
    }
    payload = {**copy.deepcopy(fixture["payload"]), "observations": [fixture["payload"]["observations"][0]]}
    payload["benchmarks"] = [
        {"measure": "typical_review_count", "value": 30, "source": "https://stats.example/beauty", "asOf": "2026-11-30"},
        {"measure": "no_source", "value": 1, "source": "", "asOf": "2026-11-30"},
        {"measure": "pooled_rows", "value": 2, "source": "https://stats.example/pooled", "asOf": "2026-11-30", "pooled": True},
        {"measure": "no_date", "value": 3, "source": "https://stats.example/undated"},
    ]
    result = replay(skill, SKILL, "ASSESS_MATURITY", payload, fed)
    check_output(result.output, SKILL)
    assert "question.dropped" in unknown_codes(result.output)
    dropped = [entry for entry in result.output["ownerMessage"]["unknown"] if entry["code"] == "question.dropped"]
    assert dropped[0]["params"] == {"question": "rating", "reason": "terms_blocked"}
    assert any(entry.get("status") == "terms_blocked" for entry in result.output["limitations"])
    assert result.sources() == ["google.place_public"]  # asked once, never retried
    assert len([request for request in result.requests if request["tool"] == "observe.read"]) == 1
    assert result.output["benchmarks"] == {"kept": 1, "dropped": 3}
    benchmarks = [
        proposal for proposal in result.output["proposals"] if proposal["payload"].get("detail", {}).get("kind") == "benchmark"
    ]
    assert len(benchmarks) == 1
    assert benchmarks[0]["payload"]["evidenceRefs"] == ["https://stats.example/beauty"]
    assert benchmarks[0]["payload"]["observedAt"] == "2026-11-30"
    assert benchmarks[0]["payload"]["detail"]["source"] == "https://stats.example/beauty"
    plain = replay(skill, SKILL, "ASSESS_MATURITY", {**payload, "benchmarks": []}, fed)
    assert "benchmark.none" in unknown_codes(plain.output)


def test_goal_refused_before_owner_confirms() -> None:
    fixture = load_replay(REFRESH)
    unconfirmed = {**copy.deepcopy(fixture["payload"]), "findingsConfirmed": False}
    result = replay(skill, SKILL, "REFRESH_MATURITY", unconfirmed, fixture["toolResults"])
    check_output(result.output, SKILL)
    assert result.output["status"] == "NOT_READY"
    assert "GOAL" not in result.kinds()
    assert "goal.not_ready" in unknown_codes(result.output)

    enough = copy.deepcopy(fixture["toolResults"])
    enough["ledger.read"] = {"status": "OK", "data": {"status": "ok", "movement": []}}
    ref = "observation:obs_g2"
    enough["llm.complete"] = _model(
        summary="Content consistency and measurement are the weakest.",
        dimensions={},
        fixes=[
            {
                "dimensionId": "CONTENT_CONSISTENCY",
                "text": "Post on a steady rhythm.",
                "whoActs": "OWNER",
                "lift": _lift("content_score", 1, 2, ref),
            },
            {
                "dimensionId": "ONLINE_PRESENCE",
                "text": "Add photos to the profile.",
                "whoActs": "AGENT",
                "lift": _lift("presence_score", 2, 4, ref),
            },
        ],
    )
    payload = copy.deepcopy(fixture["payload"])
    payload["dimensionInputs"].append(
        {"dimensionId": "MEASUREMENT", "score": 4, "evidenceRefs": ["ev_prior_03"], "confidence": 0.6}
    )
    confirmed = replay(skill, SKILL, "REFRESH_MATURITY", payload, enough)
    check_output(confirmed.output, SKILL)
    kinds = confirmed.kinds()
    goals = [proposal["payload"] for proposal in confirmed.output["proposals"] if proposal["kind"] == "GOAL"]
    # the two weakest scored dimensions (3 and 4) are considered; only the one with its own prediction gets a goal
    assert [goal["measure"] for goal in goals] == ["content_consistency_score"]
    assert goals[0]["baseline"]["value"] == 3
    assert goals[0]["target"] == 5
    assert goals[0]["cadence"] == "QUARTERLY"
    index = kinds.index("GOAL")
    predictions = [i for i, proposal in enumerate(confirmed.output["proposals"]) if proposal["kind"] == "PREDICTION"]
    assert predictions and max(predictions) < index
    assert "prediction.unavailable" in unknown_codes(confirmed.output)  # no prediction for the measurement dimension


def test_not_ready_without_public_target() -> None:
    for operation in ("ASSESS_MATURITY", "REFRESH_MATURITY"):
        result = replay(skill, SKILL, operation, {"operation": operation}, {})
        check_output(result.output, SKILL)
        assert result.output["status"] == "NOT_READY"
        assert result.output["maturity"] is None
        assert result.output["proposals"] == []
        assert result.output["ownerMessage"]["ask"] == {"code": "target.ask", "params": {"kind": "handle"}}
        assert "maturity.not_ready" in unknown_codes(result.output)
        assert result.steps == []  # nothing was asked of the platform
    for named in ({"target": {"handle": "rupali.bridal"}}, {"target": {"link": "https://rupali.example/"}}, {"connected": True}):
        ready = skill.assess_maturity_offline({"operation": "ASSESS_MATURITY", "asOf": "2026-12-09", **named})
        assert ready["status"] != "NOT_READY"
    assert skill.has_public_target({"target": {"place": "rupali-bridal"}})
    assert not skill.has_public_target({"target": {"handle": "  "}})


def test_equal_weights_evidenced_rule_no_bands() -> None:
    base = {"operation": "ASSESS_MATURITY", "target": {"handle": "rupali.bridal"}, "asOf": "2026-12-09"}
    seven = skill.assess_maturity_offline({**base, "dimensionInputs": _inputs(7)})
    assert seven["maturity"]["state"] == "PUBLISHED"
    assert seven["maturity"]["auditScore"] == "6.0"  # the equal-weight mean of 2, 4, 6, 8, 10, 5 and 7
    assert seven["maturity"]["evidenceCoverage"] == "7/10"
    # a dimension with a score but no evidence reference is not evidenced: it never lowers or raises the score
    no_evidence = [*_inputs(7), {"dimensionId": MATURITY_DIMENSIONS[7], "score": 1, "evidenceRefs": [], "confidence": 0.9}]
    eight = skill.assess_maturity_offline({**base, "dimensionInputs": no_evidence})
    assert eight["maturity"]["auditScore"] == "6.0"
    assert eight["maturity"]["evidenceCoverage"] == "7/10"
    assert MATURITY_DIMENSIONS[7] in eight["maturity"]["missingDimensions"]
    assert len(_dimensions(eight["proposals"])) == 7
    six = skill.assess_maturity_offline({**base, "dimensionInputs": _inputs(6)})
    assert six["maturity"]["state"] == "IN_PROGRESS"
    assert six["maturity"]["auditScore"] is None
    assert six["maturity"]["evidenceCoverage"] == "6/10"
    assert "maturity.in_progress" in unknown_codes(six)
    other_domain = skill.assess_maturity_offline({**base, "domain": "dental_clinic", "dimensionInputs": _inputs(7)})
    assert other_domain["maturity"] == seven["maturity"]  # no per-domain weighting
    for output in (seven, eight, six):
        text = json.dumps(output).lower()
        assert "band" not in text
        assert "goodenough" not in text and "good_enough" not in text
        check_output(output, SKILL)


def test_replay_competitors_not_observable() -> None:
    _, result = run_fixture(skill, COMPETITORS)
    assert result.sources() == ["google.place_public"]
    assert result.output["competitorComparison"] is None
    assert "competitor.public" in limitation_sources(result.output)


def test_replay_quarter_refresh_not_enough_data() -> None:
    _, result = run_fixture(skill, REFRESH)
    assert result.tools(0)[0] == "ledger.read"
    assert "GOAL" not in result.kinds()
    assert result.output["movementRows"] is None
    assert "not_enough_data" in unknown_codes(result.output)


def test_replay_owner_disputes_a_dimension() -> None:
    _, result = run_fixture(skill, DISPUTE)
    dimensions = _dimensions(result.output["proposals"])
    disputed = dimensions["CUSTOMER_RETENTION"]
    assert disputed["disputed"] is True
    assert disputed["ownerView"] == "Most clients come back every year."
    assert disputed["score"] == 9  # the evidence view is kept beside the owner's view
    assert "disputed" in disputed["limitations"]
    assert "CUSTOMER_RETENTION" in result.output["maturity"]["missingDimensions"]

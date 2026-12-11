"""WC218 skill 11C (dynamic creative optimisation): the three operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §10 of Skill 11c (SK-11C-R001 to SK-11C-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R262 to WC218-R275
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import inspect
import json
import re
from collections.abc import Callable
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave5h_replay import Wave4F, build_wave5h, codes, kinds, load, schema_path, walk

from digital_marketing import skill_creative_optimisation
from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_creative_optimisation import OPERATIONS, SKILL_ID, next_rung, render_args
from digital_marketing.skill_wave5h_common import has_figure_of_money, required_sample_per_variant
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WEEK_3 = "wave5/skill-11c-week-3-rotation.json"
WEEK_1 = "wave5/skill-11c-week-1-no-campaign.json"
BLOCK = "wave5/skill-11c-policy-block.json"
MONTH_2 = "wave5/skill-11c-month-2-no-results.json"
OPERATION_NAMES = {"ASSESS_CREATIVE_TEST_READINESS", "PROPOSE_CREATIVE_ROTATION", "REVIEW_CREATIVE_RESULTS"}
ALLOWED = {"FINDING", "CONTENT", "PREDICTION", "LESSON"}
SKETCH_ID = "11111111-2222-4333-8444-555555555555"
PREVIEW_ID = "66666666-7777-4888-9999-aaaaaaaaaaaa"
STANDING = {"nei.creative_results", "nei.fatigue", "nei.campaign_status", "nei.creative_library"}
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_ctr_1", "provenance": "OBSERVED", "observedAt": "2026-12-01", "metric": "click_rate", "value": 2.1}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_ctr_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}
PREDICTION = {
    "metric": "click_rate",
    "low": 2.0,
    "high": 3.5,
    "unit": "percent",
    "confidence": "low",
    "horizonDays": 28,
    "basisIds": ["ledger_ctr_1"],
}


@pytest.fixture
def wave5h(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    return build_wave5h(monkeypatch)


def assess() -> dict[str, Any]:
    return {**load(WEEK_3), "operation": "ASSESS_CREATIVE_TEST_READINESS"}


def everything() -> list[dict[str, Any]]:
    return [load(WEEK_3), load(WEEK_1), load(MONTH_2), assess()]


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def fact(fixture: dict[str, Any], key: str) -> dict[str, Any]:
    return next(entry for entry in facts_of(fixture) if entry["key"] == key)


def rotation_of(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]["rotation"]
    return result


def payloads(output: dict[str, Any], payload_type: str) -> list[dict[str, Any]]:
    return [p["payload"] for p in output["proposals"] if p["payload"]["type"] == payload_type]


def with_ledger(fixture: dict[str, Any]) -> dict[str, Any]:
    fixture["toolResults"]["ledger.read"] = copy.deepcopy(LEDGER_READY)
    return fixture


def refused(wave5h: Wave4F, fixture: dict[str, Any], code: str) -> None:
    output = wave5h.run(fixture)
    assert payloads(output, "CREATIVE_ROTATION") == [] and {"code": code} in output["withheld"], output["withheld"]
    assert output["status"] == "PARTIAL" and not {tool for tool in wave5h.tools() if tool.startswith("media.")}


def denied(wave5h: Wave4F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5h.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared(wave5h: Wave4F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        tools = set(wave5h.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert tools <= {
            "context.read",
            "ledger.read",
            "llm.complete",
            "media.estimate",
            "media.render",
            "policy.check",
            "credit.estimate",
        }
        assert ({"media.estimate", "media.render"} <= tools) == (operation == "PROPOSE_CREATIVE_ROTATION")
        builder = ToolRequestBuilder(wave5h.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    assert "observe.read" not in inspect.getsource(skill_creative_optimisation)
    for fixture in everything():
        output = wave5h.run(fixture)
        assert not {"observe.read", "contact.read"} & set(wave5h.tools())
        names = [fixture["operation"], *kinds(output), *(p["payload"]["type"] for p in output["proposals"])]
        assert not [name for name in names if re.search(r"ROTATE_NOW|PAUSE|RETIRE_LIVE|PUBLISH", name)]
        assert not [key for key, _ in walk(output) if re.search(r"(?i)pause|publish|rotatenow|retirelive", str(key))]


def test_unavailable_sources_say_nei(wave5h: Wave4F) -> None:
    named = [{"source": "meta.ad_results", "target": {"scope": "x"}, "question": "creative_results"}]
    for fixture in everything():
        output = wave5h.run(fixture, observations=named)
        assert "observe.read" not in wave5h.tools() and STANDING <= set(codes(output, "unknown"))
        assert not [key for key, _ in walk(output) if "winner" in str(key).lower()]
    # No winner is named without a result, however the model words it.
    thin = wave5h.run(load(MONTH_2))
    assert "winner" not in json.dumps(thin).lower() and thin["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"


def test_evidence_rule(wave5h: Wave4F) -> None:
    output = wave5h.run(load(WEEK_3))
    rotation = payloads(output, "CREATIVE_ROTATION")[0]
    held = {entry["id"] for entry in rotation["evidence"]}
    assert rotation["elementBasis"]["provenance"] == "INFERRED" and set(rotation["elementBasis"]["evidenceIds"]) <= held
    assert all(entry["provenance"] and entry["observedAt"] for entry in rotation["evidence"])
    assert all(entry.get("evidenceRefs") for entry in output["ownerMessage"]["observed"])
    for ids in ([], ["fact_unknown"], None):
        fixture = load(WEEK_3)
        rotation_of(fixture)["evidenceIds"] = ids
        thin = wave5h.run(fixture)
        assert thin["proposals"] == [] and {"code": "evidence_missing"} in thin["withheld"]
        assert "nei.not_enough_information" in codes(thin, "unknown")


def test_rotation_shape_never_executable(wave5h: Wave4F) -> None:
    output = wave5h.run(load(WEEK_3))
    rotation = payloads(output, "CREATIVE_ROTATION")[0]
    Draft202012Validator(json.loads(schema_path("CREATIVE_ROTATION").read_text(encoding="utf-8"))).validate(rotation)
    assert output["sideEffects"] == [] and all(not p.get("sideEffects") for p in output["proposals"])
    assert isinstance(rotation["elementVaried"], str) and rotation["elementVaried"] == "image"
    assert rotation["needsExecutor"] == "ads executor" and "needs: ads executor" in rotation["limitations"]
    assert rotation["counselStatus"] == "NOT_REVIEWED" and rotation["executorNeeded"]["operation"] == "none"
    assert not has_figure_of_money(rotation) and not has_figure_of_money(output["proposals"])
    keys = {str(key).lower() for key, _ in walk(output)}
    assert not keys & {"accountid", "adaccountid", "account", "budget", "spend", "amount", "approved", "receipt", "executed"}
    assert rotation["capShare"] == 0.25 and rotation["retire"] == ["asset_c"] and rotation["duration"] == {"days": 28}
    # The wait is the one wording of the executor-wait marker and no receipt is ever written.
    assert "receipt" not in json.dumps(output).lower()


def test_prompt_layers_pinned(wave5h: Wave4F) -> None:
    wave5h.run(load(WEEK_3))
    call = next(request for request in wave5h.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_creative_optimisation@1"}
    assert not {"L1", "L2"} & set(call["args"]["promptLayers"])
    for layers in (
        {"L4": "skill_creative_optimisation"},
        {"L3": "domain_beauty_artist@latest"},
        {"L1": "platform@1"},
        {"L2": "x@1"},
    ):
        assert denied(wave5h, load(WEEK_3), promptLayers=layers) in {"prompt_version_unknown", "prompt_layer_not_skill_owned"}
    # A fallback to another model is recorded as `modelUsed`, never hidden.
    fixture = load(WEEK_3)
    fixture["toolResults"]["llm.complete"]["data"].update({"modelUsed": "mid-2", "fallbackFrom": "mid-1"})
    rotation = payloads(wave5h.run(fixture), "CREATIVE_ROTATION")[0]
    assert rotation["modelUsed"] == "mid-2" and rotation["fallbackFrom"] == "mid-1"


def test_prediction_before_rotation(wave5h: Wave4F) -> None:
    ready = with_ledger(load(WEEK_3))
    ready["toolResults"]["llm.complete"]["data"]["json"]["prediction"] = dict(PREDICTION)
    output = wave5h.run(ready)
    assert kinds(output) == ["PREDICTION", "FINDING", "CONTENT"]
    assert output["proposals"][0]["payload"]["basis"] == ["ledger_ctr_1"]
    for raw in (
        {"metric": "click_rate", "value": 3, "unit": "percent", "confidence": "low", "basisIds": ["ledger_ctr_1"]},
        {**PREDICTION, "basisIds": []},
        {**PREDICTION, "low": 4, "high": 2},
        {**PREDICTION, "unit": "rupees"},
    ):
        fixture = with_ledger(load(WEEK_3))
        fixture["toolResults"]["llm.complete"]["data"]["json"]["prediction"] = raw
        output = wave5h.run(fixture)
        assert "PREDICTION" not in kinds(output) and {"code": "prediction_refused"} in output["withheld"]
    none = wave5h.run(load(WEEK_3))
    assert "PREDICTION" not in kinds(none) and "nei.prediction" in codes(none, "unknown")


def test_month_2_no_results_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(MONTH_2))
    assert wave5h.tools()[0] == "ledger.read" and output["status"] == "PARTIAL"
    assert "LESSON" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
    assert "improved" not in json.dumps(output).lower()
    ready = with_ledger(load(MONTH_2))
    ready["toolResults"]["llm.complete"]["data"]["json"] = {
        "finding": {"title": "Click rate", "body": "Click rate rose in the second week.", "evidenceIds": ["ledger_ctr_1"]},
        "lessons": [
            {
                "text": "The image line moved clicks",
                "hypothesis": "images",
                "outcome": "more clicks",
                "reconciliationId": "recon_ctr_1",
            },
            {
                "text": "The offer line moved clicks",
                "hypothesis": "offers",
                "outcome": "more clicks",
                "reconciliationId": "recon_x",
            },
        ],
    }
    read = wave5h.run(ready)
    assert kinds(read).count("LESSON") == 1 and {"code": "lesson_uncited"} in read["withheld"]
    assert all(p["payload"]["counselStatus"] == "NOT_REVIEWED" for p in read["proposals"] if p["kind"] == "FINDING")


def test_owner_message_closed_structure(wave5h: Wave4F) -> None:
    for fixture in [*everything(), load(BLOCK), with_ledger(load(MONTH_2))]:
        output = wave5h.run(fixture)
        message = validate_owner_message(output["ownerMessage"])
        assert message["nextStep"] is not None and not find_owner_prose(output) and set(kinds(output)) <= ALLOWED
        assert output["sideEffects"] == [] and (message["ask"] is None or message["ask"]["code"].startswith("ask."))
    assert wave5h.run(load(WEEK_3))["ownerMessage"]["ask"] == {"code": "ask.approve_new_creative"}
    assert wave5h.run(load(WEEK_1))["ownerMessage"]["ask"] == {"code": "ask.campaign_running"}
    assert wave5h.run(load(MONTH_2))["ownerMessage"]["ask"] is None
    with pytest.raises(AdapterContractError):
        wave5h.guard(Wave4F.envelope(SKILL_ID), {"sideEffects": ["rotate"], "proposals": []})


def test_rotation_stays_inside_envelope(wave5h: Wave4F) -> None:
    for extra, code in (
        ({"budget": "more"}, "envelope_exceeded"),
        ({"audience": "wider"}, "envelope_exceeded"),
        ({"geography": "city"}, "envelope_exceeded"),
        ({"claims": ["new"]}, "envelope_exceeded"),
        ({"spend": 1}, "envelope_exceeded"),
        ({"creatives": ["asset_a", "asset_z"]}, "asset_not_approved"),
        ({"retire": ["asset_z"]}, "asset_not_approved"),
        ({"capShare": 0.35}, "cap_share_exceeded"),
        ({"capShare": 1.2}, "cap_share_exceeded"),
        ({"capShare": 0}, "cap_share_exceeded"),
        ({"capShare": True}, "cap_share_exceeded"),
        ({"capShare": "0.2"}, "cap_share_exceeded"),
        ({"creatives": ["asset_a"]}, "creatives_count"),
        ({"creatives": ["asset_a", "asset_b", "asset_c", "asset_d"]}, "asset_not_approved"),
        ({"newCreative": {"text": "The best picture in town", "rung": "sketch"}}, "claim_banned"),
        ({"newCreative": {"text": "Cures dry skin for good", "rung": "sketch"}}, "claim_banned"),
    ):
        fixture = load(WEEK_3)
        rotation_of(fixture).update(extra)
        refused(wave5h, fixture, code)
    # Her approved share is the ceiling: a share equal to it is allowed, and no share fact at all is "unknown".
    exact = load(WEEK_3)
    rotation_of(exact)["capShare"] = 0.3
    assert payloads(wave5h.run(exact), "CREATIVE_ROTATION")[0]["capShare"] == 0.3
    unknown = load(WEEK_3)
    facts_of(unknown).remove(fact(unknown, "approved_cap_share"))
    refused(wave5h, unknown, "cap_share_unknown")
    undated = load(WEEK_3)
    fact(undated, "approved_cap_share").pop("observedAt")
    refused(wave5h, undated, "cap_share_unknown")


def test_estimate_before_render_and_ladder(wave5h: Wave4F) -> None:
    output = wave5h.run(load(WEEK_3))
    tools = wave5h.tools()
    assert tools.index("media.estimate") < tools.index("media.render") and tools.count("media.render") == 1
    assert [request["tool"] for request in wave5h.steps[1]] == ["media.estimate", "policy.check"]
    assert [request["tool"] for request in wave5h.steps[2]] == ["media.render"]
    sizing = next(r for r in wave5h.requests if r["tool"] == "media.estimate")["args"]
    assert sizing == {"kind": "image", "count": 1, "rung": "sketch", "briefArtifactId": "5f3c1d1e-2b4a-4c55-9d1e-0a1b2c3d4e5f"}
    render = next(r for r in wave5h.requests if r["tool"] == "media.render")
    assert render["args"]["rung"] == "sketch" and render["args"]["approvedSketchArtifactId"] is None
    assert render["args"]["rights"] == {"usesPersonLikeness": False} and render["costClass"] == "media_image"
    assert payloads(output, "CREATIVE_TEXT")[0]["pictureState"] == "RENDERED"
    assert payloads(output, "CREATIVE_TEXT")[0]["artifactId"] == "7a0b6c1d-3e4f-4a5b-8c9d-1e2f3a4b5c6d"
    # The next rung follows the ladder: a preview needs the approved sketch, a final needs both; one out of order is not asked for.
    ladder = fact(load(WEEK_3), "creative_ladder")
    assert [
        next_rung(ladder),
        next_rung({**ladder, "sketchArtifactId": SKETCH_ID}),
        next_rung({**ladder, "sketchArtifactId": SKETCH_ID, "previewArtifactId": PREVIEW_ID}),
        next_rung(None),
        next_rung({**ladder, "sketchArtifactId": "not-an-id"}),
    ] == ["sketch", "preview", "final", "sketch", "sketch"]
    sketch_approved = load(WEEK_3)
    fact(sketch_approved, "creative_ladder")["sketchArtifactId"] = SKETCH_ID
    rotation_of(sketch_approved)["newCreative"]["rung"] = "preview"
    wave5h.run(sketch_approved)
    preview = next(r for r in wave5h.requests if r["tool"] == "media.render")["args"]
    assert preview["rung"] == "preview" and preview["approvedSketchArtifactId"] == SKETCH_ID
    assert preview["approvedPreviewArtifactId"] is None
    for skipped in ("final", "sketch"):
        out_of_order = load(WEEK_3)
        fact(out_of_order, "creative_ladder")["sketchArtifactId"] = SKETCH_ID
        rotation_of(out_of_order)["newCreative"]["rung"] = skipped
        result = wave5h.run(out_of_order)
        assert {"code": "ladder_order"} in result["withheld"] and not {"media.estimate", "media.render"} & set(wave5h.tools())
        assert payloads(result, "CREATIVE_ROTATION") and not payloads(result, "CREATIVE_TEXT")
    # A final with both approved rungs carries both artifact ids.
    final = fact(load(WEEK_3), "creative_ladder") | {
        "sketchArtifactId": SKETCH_ID,
        "previewArtifactId": PREVIEW_ID,
        "usesPersonLikeness": True,
    }
    args = render_args(final | {"likenessConsentId": SKETCH_ID}, "final")
    assert args is not None and args["approvedSketchArtifactId"] == SKETCH_ID and args["approvedPreviewArtifactId"] == PREVIEW_ID
    assert args["rights"] == {"usesPersonLikeness": True, "likenessConsentId": SKETCH_ID}
    assert render_args(None, "sketch") is None and render_args({"briefArtifactId": "x"}, "sketch") is None
    # No brief artifact held: the estimate is asked for, the picture is not.
    no_brief = load(WEEK_3)
    facts_of(no_brief).remove(fact(no_brief, "creative_ladder"))
    result = wave5h.run(no_brief)
    assert "media.estimate" in wave5h.tools() and "media.render" not in wave5h.tools()
    assert payloads(result, "CREATIVE_TEXT")[0]["pictureState"] == "RENDER_NOT_READY"
    # NEEDS_OWNER_YES and DENY become an option for the owner and the render is never asked for, nor is the estimate repeated.
    for decision, options, ask in (
        ("NEEDS_OWNER_YES", ["option.approve_cost", "option.skip_creative"], {"code": "ask.approve_cost"}),
        ("DENY", ["option.skip_creative"], None),
        ("MISSING", ["option.skip_creative"], None),
    ):
        fixture = load(WEEK_3)
        fixture["toolResults"]["media.estimate"] = (
            {"status": "ERROR", "errorCode": "estimate_failed", "data": {}}
            if decision == "MISSING"
            else {"status": "OK", "data": {"decision": decision, "reason": "ALLOWANCE_REACHED"}}
        )
        result = wave5h.run(fixture)
        assert wave5h.tools().count("media.estimate") == 1 and "media.render" not in wave5h.tools()
        assert codes(result, "options") == options and result["ownerMessage"]["ask"] == ask
        assert {"code": "cost_not_cleared"} in result["withheld"] and payloads(result, "CREATIVE_TEXT")[0][
            "pictureState"
        ] == "COST_HELD"
        assert any(entry["code"] == "limit.cost_not_cleared" for entry in result["ownerMessage"]["unknown"])
    # A render that fails is never repeated.
    failing = load(WEEK_3)
    failing["toolResults"]["media.render"] = {"status": "ERROR", "errorCode": "vendor_not_enabled", "data": {}}
    result = wave5h.run(failing)
    assert wave5h.tools().count("media.render") == 1 and payloads(result, "CREATIVE_TEXT")[0]["pictureState"] == "RENDER_FAILED"


def test_policy_block_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(BLOCK))
    assert payloads(output, "CREATIVE_TEXT") == [] and "CONTENT" not in kinds(output)
    held = payloads(output, "CREATIVE_FINDING")[0]
    assert held["state"] == "POLICY_HELD" and held["reason"] == "policy_blocked" and held["limitations"] == ["no_text_proposed"]
    assert "media.render" not in wave5h.tools() and {"code": "policy_blocked"} in output["withheld"]
    assert "A fresh picture" not in json.dumps(output)
    assert payloads(output, "CREATIVE_ROTATION") and output["status"] == "PARTIAL"
    # An unavailable service, a held verdict or a verdict with changes is never a pass.
    for answer, reason in (
        ({"status": "ERROR", "errorCode": "policy_service_unavailable", "data": {}}, "policy_unavailable"),
        ({"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER", "ruleSetVersion": "rules-1"}}, "policy_held"),
        ({"status": "OK", "data": {"verdict": "ALLOW_WITH_CHANGES", "ruleSetVersion": "rules-1"}}, "policy_held"),
        ({"status": "OK", "data": {"verdict": "NOT_ENABLED"}}, "policy_unavailable"),
    ):
        fixture = load(WEEK_3)
        fixture["toolResults"]["policy.check"] = answer
        result = wave5h.run(fixture)
        assert not payloads(result, "CREATIVE_TEXT") and payloads(result, "CREATIVE_FINDING")[0]["reason"] == reason
        assert "media.render" not in wave5h.tools()
    # Every owner-facing proposal carries the counsel marker; a verdict of ALLOW is recorded with its rule set.
    allowed = wave5h.run(load(WEEK_3))
    for proposal in allowed["proposals"]:
        assert proposal["payload"]["counselStatus"] == "NOT_REVIEWED"
    text = payloads(allowed, "CREATIVE_TEXT")[0]
    Draft202012Validator(json.loads(schema_path("CREATIVE_TEXT").read_text(encoding="utf-8"))).validate(text)
    assert (
        text["ruleSetVersion"] == "rules-1" and text["policyVerdictId"] == "tr_s2p" and text["disclosure"] == "ai_label_required"
    )
    # No creative text goes to the owner when none was asked for.
    plain = load(WEEK_3)
    rotation_of(plain).pop("newCreative")
    wave5h.run(plain)
    assert "policy.check" not in wave5h.tools()


def test_week_1_no_campaign_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(WEEK_1))
    assert output["status"] == "NOT_READY" and payloads(output, "CREATIVE_ROTATION") == []
    readiness = payloads(output, "CREATIVE_FINDING")[0]
    assert readiness["state"] == "READINESS" and readiness["ready"] is False and readiness["reason"] == "campaign_missing"
    assert readiness["organicTestOffered"] is True and "campaign_missing" in output["limitations"]
    assert codes(output, "options") == ["option.wait", "option.use_organic"] and wave5h.tools() == [
        "context.read",
        "ledger.read",
        "credit.estimate",
        "llm.complete",
    ]
    # Each unmet fact is named: an absent or unusable fact is "not met", and a forecast under the sample is directional only.
    required = required_sample_per_variant(0.03, 0.5)
    assert required is not None
    for change, reason in (
        (lambda f: facts_of(f).remove(fact(f, "forecast_volume")), "volume_missing"),
        (lambda f: fact(f, "forecast_volume").update({"windowDays": 14}), "volume_missing"),
        (lambda f: fact(f, "forecast_volume").update({"value": "many"}), "volume_missing"),
        (lambda f: facts_of(f).remove(fact(f, "baseline_rate")), "baseline_missing"),
        (lambda f: fact(f, "baseline_rate").update({"value": 1.2}), "baseline_missing"),
        (lambda f: fact(f, "baseline_rate").update({"value": 0}), "baseline_missing"),
        (lambda f: facts_of(f).remove(fact(f, "smallest_lift")), "lift_missing"),
        (lambda f: fact(f, "smallest_lift").update({"value": -1}), "lift_missing"),
        (lambda f: fact(f, "smallest_lift").update({"value": 40}), "lift_missing"),
        (lambda f: fact(f, "forecast_volume").update({"value": required * 3 - 1}), "volume_too_small"),
        (lambda f: fact(f, "campaign_running").update({"value": False}), "campaign_missing"),
        (lambda f: fact(f, "forecast_volume").pop("provenance"), "volume_missing"),
    ):
        for operation in ("PROPOSE_CREATIVE_ROTATION", "ASSESS_CREATIVE_TEST_READINESS"):
            fixture = {**load(WEEK_3), "operation": operation}
            change(fixture)
            result = wave5h.run(fixture)
            finding = payloads(result, "CREATIVE_FINDING")[0]
            assert result["status"] == "NOT_READY" and finding["reason"] == reason and reason in result["limitations"]
            assert not payloads(result, "CREATIVE_ROTATION") and not {"media.estimate", "media.render"} & set(wave5h.tools())
            assert finding["reportedAs"] == ("directional_not_tested" if reason == "volume_too_small" else None)
    # The same volume at exactly the sample every variant needs is ready; the number is the function's, not a constant.
    exact = load(WEEK_3)
    fact(exact, "forecast_volume")["value"] = required * 3
    assert payloads(wave5h.run(exact), "CREATIVE_ROTATION")
    ready = wave5h.run(assess())
    finding = payloads(ready, "CREATIVE_FINDING")[0]
    assert ready["status"] == "COMPLETE" and finding["ready"] is True and finding["requiredSamplePerVariant"] == required
    assert finding["variants"] == 3 and finding["forecastVolume"] == 20000 and finding["organicTestOffered"] is False


def test_one_element_and_no_autopilot(wave5h: Wave4F) -> None:
    for extra, code in (
        ({"elementVaried": ["image", "line"]}, "one_element_only"),
        ({"elementVaried": "image,line"}, "one_element_only"),
        ({"elementVaried": "winner"}, "one_element_only"),
        ({"elementVaried": None}, "one_element_only"),
        ({"winner": "asset_a"}, "autopilot_refused"),
        ({"selectWinner": True}, "autopilot_refused"),
        ({"switchTo": "asset_b"}, "autopilot_refused"),
        ({"autoSwitch": True}, "autopilot_refused"),
    ):
        fixture = load(WEEK_3)
        rotation_of(fixture).update(extra)
        refused(wave5h, fixture, code)
    # Every rotation is its own approval: a successor with new owner acts, never eligible for a standing rule.
    rotation = payloads(wave5h.run(load(WEEK_3)), "CREATIVE_ROTATION")[0]
    assert rotation["standingRuleEligible"] is False and rotation["successorVersion"] is True
    assert rotation["ownerActs"] == ["APPROVAL", "SCOPE_CONFIRMATION"]
    assert not {key for key, _ in walk(rotation)} & {"winner", "selected", "autoSwitch", "standingRule"}


def test_week_3_rotation_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(WEEK_3))
    rotation = payloads(output, "CREATIVE_ROTATION")[0]
    assert output["status"] == "COMPLETE" and kinds(output) == ["FINDING", "CONTENT"] and output["sideEffects"] == []
    assert rotation["elementVaried"] == "image" and rotation["creatives"] == ["asset_a", "asset_b", "asset_c"]
    assert "needs: ads executor" in rotation["limitations"] and "nei.prediction" in codes(output, "unknown")
    assert wave5h.tools() == [
        "context.read",
        "ledger.read",
        "credit.estimate",
        "llm.complete",
        "media.estimate",
        "policy.check",
        "media.render",
    ]
    assert all(not p.get("sideEffects") for p in output["proposals"])
    # Without a new creative nothing more is asked for: one step of reads and the model, then the answer.
    plain = load(WEEK_3)
    rotation_of(plain).pop("newCreative")
    result = wave5h.run(plain)
    assert kinds(result) == ["FINDING"] and len(wave5h.steps) == 1 and result["status"] == "COMPLETE"
    # A cost that is not cleared, a model that is down or a model that answers nothing usable gives no rotation.
    breakers: tuple[Callable[[dict[str, Any]], object], ...] = (
        lambda f: f["toolResults"]["credit.estimate"]["data"].update({"decision": "DENY"}),
        lambda f: f["toolResults"].update({"llm.complete": {"status": "ERROR", "errorCode": "model_down", "data": {}}}),
        lambda f: f["toolResults"]["llm.complete"]["data"]["json"].pop("rotation"),
        lambda f: f["toolResults"]["llm.complete"]["data"]["json"].update({"rotation": "none"}),
    )
    for fixture_change in breakers:
        fixture = load(WEEK_3)
        fixture_change(fixture)
        result = wave5h.run(fixture)
        assert payloads(result, "CREATIVE_ROTATION") == [] and result["status"] == "PARTIAL"
    # The 1.0.0 direct form takes the answers from the payload and gives the same rotation.
    answers = copy.deepcopy(load(WEEK_3)["toolResults"])
    answers["llm.complete"]["data"]["text"] = json.dumps(answers["llm.complete"]["data"].pop("json"))
    names = {"context.read": "context", "ledger.read": "ledger", "credit.estimate": "credit", "llm.complete": "model"}
    held = {names[tool]: value for tool, value in answers.items() if tool in names}
    held["estimate"], held["policy"] = answers["media.estimate"], answers["policy.check"]
    direct = OPERATIONS[(SKILL_ID, "PROPOSE_CREATIVE_ROTATION")]({**load(WEEK_3)["payload"], "toolResults": held})
    assert payloads(direct, "CREATIVE_ROTATION")[0]["elementVaried"] == "image"
    assert payloads(direct, "CREATIVE_TEXT")[0]["pictureState"] == "RENDER_NOT_READY"
    with pytest.raises(Exception, match="DMA_SKILL_CHANNEL_INVALID"):
        OPERATIONS[(SKILL_ID, "PROPOSE_CREATIVE_ROTATION")]({**load(WEEK_3)["payload"], "channel": "telegram"})

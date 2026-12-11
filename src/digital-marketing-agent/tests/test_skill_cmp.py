"""WC218 skill CMP (campaign manager): the four operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §10 of Skill CMP (SK-CMP-R001 to SK-CMP-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R276 to WC218-R290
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

from digital_marketing import skill_campaign_manager, skill_wave5h_common
from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_campaign_manager import OPERATIONS, SKILL_ID
from digital_marketing.skill_wave4f_common import owner_numbers
from digital_marketing.skill_wave5h_common import has_figure_of_money, required_sample_per_variant, sample_gate
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

BRIEF = "skill-cmp-brief-and-readiness.json"
FAILS = "skill-cmp-readiness-fails-no-tracking.json"
STOP = "skill-cmp-stop-rule-recommendation.json"
OPERATION_NAMES = {"BUILD_CAMPAIGN_BRIEF", "CHECK_CAMPAIGN_READINESS", "REVIEW_CAMPAIGN_RESULTS", "CLOSE_CAMPAIGN"}
ALLOWED = {"CAMPAIGN_BRIEF", "FINDING", "DIGEST", "PREDICTION", "LESSON"}
STANDING = {"nei.per_ad_results", "nei.spend", "nei.competitor_offers", "nei.reply_times", "nei.other_campaigns"}
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_enq_1", "provenance": "OBSERVED", "observedAt": "2026-11-01", "metric": "enquiries", "value": 22}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_enq_1", "provenance": "OBSERVED", "observedAt": "2026-11-05"}],
    },
}
PREDICTION = {
    "metric": "enquiries",
    "low": 20,
    "high": 35,
    "unit": "enquiries",
    "confidence": "low",
    "horizonDays": 28,
    "basisIds": ["ledger_enq_1"],
}


@pytest.fixture
def wave5h(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    return build_wave5h(monkeypatch)


def operation(name: str, source: str = BRIEF) -> dict[str, Any]:
    return {**load(source), "operation": name}


def review() -> dict[str, Any]:
    return load(STOP)


def close() -> dict[str, Any]:
    fixture = {**load(STOP), "operation": "CLOSE_CAMPAIGN"}
    fixture["toolResults"]["ledger.read"]["data"]["predictions"] = [
        {
            "id": "pred_1",
            "metric": "enquiries_per_week",
            "low": 2,
            "high": 5,
            "provenance": "OBSERVED",
            "observedAt": "2026-12-08",
        }
    ]
    fixture["toolResults"]["context.read"]["data"]["goals"] = [
        {"id": "goal_1", "key": "goal", "value": "more enquiries", "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}
    ]
    return fixture


def thin(fixture: dict[str, Any]) -> dict[str, Any]:
    fixture["toolResults"]["ledger.read"] = copy.deepcopy(THIN)
    return fixture


def everything() -> list[dict[str, Any]]:
    return [load(BRIEF), operation("CHECK_CAMPAIGN_READINESS"), review(), close(), thin(review()), thin(close())]


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def fact(fixture: dict[str, Any], key: str) -> dict[str, Any]:
    return next(entry for entry in facts_of(fixture) if entry["key"] == key)


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def brief_of(output: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = next(p["payload"] for p in output["proposals"] if p["kind"] == "CAMPAIGN_BRIEF")
    return payload


def finding(output: dict[str, Any], payload_type: str) -> dict[str, Any]:
    payload: dict[str, Any] = next(p["payload"] for p in output["proposals"] if p["payload"]["type"] == payload_type)
    return payload


def with_ledger(fixture: dict[str, Any]) -> dict[str, Any]:
    fixture["toolResults"]["ledger.read"] = copy.deepcopy(LEDGER_READY)
    return fixture


def denied(wave5h: Wave4F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5h.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def numbers(value: Any) -> list[float]:
    """Every number in a nested payload, so a test can say where each one came from."""
    found: list[float] = []
    for _, child in walk(value):
        if isinstance(child, (int, float)) and not isinstance(child, bool):
            found.append(float(child))
    return found


def test_operations_declared(wave5h: Wave4F) -> None:
    assert {name for skill, name in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    for name in OPERATION_NAMES:
        tools = set(wave5h.declarations.tools_for(SKILL_ID, "1.0.0", name))
        assert "context.read" in tools and not {"observe.read", "contact.read"} & tools
        assert not {tool for tool in tools if tool.startswith("media.")}
        builder = ToolRequestBuilder(wave5h.declarations, SKILL_ID, "1.0.0", name)
        for undeclared in ("observe.read", "media.render", "media.estimate", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    phases = {e["operation"]: e["phases"] for e in __import__("wave5h_replay").load_fragment(SKILL_ID)["declarations"]}
    assert phases["BUILD_CAMPAIGN_BRIEF"] == ["O", "I", "E", "S", "A"] and phases["CLOSE_CAMPAIGN"] == ["E", "M"]
    assert "observe.read" not in inspect.getsource(skill_campaign_manager)
    for fixture in everything():
        wave5h.run(fixture)
        assert not {"observe.read", "contact.read"} & set(wave5h.tools())
        assert not {tool for tool in wave5h.tools() if tool.startswith("media.")}


def test_unobservable_sources_say_nei(wave5h: Wave4F) -> None:
    named = [{"source": "meta.ad_library", "target": {"scope": "x"}, "question": "competitor_offers"}]
    for fixture in everything():
        output = wave5h.run(fixture, observations=named)
        assert "observe.read" not in wave5h.tools() and STANDING <= set(codes(output, "unknown"))
        assert not [key for key, _ in walk(output) if re.search(r"(?i)score|rating", str(key))]
    # No spend, no cost per enquiry and no default score is ever written.
    output = wave5h.run(review())
    assert "costPerEnquiry" not in json.dumps(output) and not has_figure_of_money(output["proposals"])


def test_evidence_shape_and_traced_figures(wave5h: Wave4F) -> None:
    fixture = load(BRIEF)
    output = wave5h.run(fixture)
    brief = brief_of(output)
    Draft202012Validator(json.loads(schema_path("CAMPAIGN_BRIEF_PLAN").read_text(encoding="utf-8"))).validate(brief)
    assert (
        set(kinds(output)) <= ALLOWED
        and output["sideEffects"] == []
        and all(not p.get("sideEffects") for p in output["proposals"])
    )
    held = {entry["id"]: entry for entry in brief["evidence"]}
    assert all(entry["provenance"] and entry["observedAt"] for entry in held.values())
    cited = [
        brief["themeRef"]["evidenceId"],
        brief["goal"]["evidenceId"],
        brief["offerRef"]["evidenceId"],
        brief["budgetFromOwner"]["evidenceId"],
        brief["timeline"]["evidenceId"],
        *[z["evidenceId"] for z in brief["zones"]],
        *[c["evidenceId"] for c in brief["channels"]],
        *[r["evidenceId"] for r in brief["stopRules"]],
    ]
    assert (
        set(cited) <= set(held) and len(cited) == 5 + len(brief["zones"]) + len(brief["channels"]) + len(brief["stopRules"]) == 9
    )
    assert all(entry.get("evidenceRefs") for entry in output["ownerMessage"]["observed"])
    # Every figure is the owner's: her budget, timeline and stop threshold, and the sample worked out from her own rates.
    owned = owner_numbers(facts_of(fixture))
    assert brief["budgetFromOwner"]["value"] in owned and brief["timeline"]["days"] in owned
    assert [rule["threshold"] for rule in brief["stopRules"]] == [3] and 3 in owned
    own_figures = {"requiredSamplePerVariant", "variants"}
    figures = numbers({key: value for key, value in brief.items() if key not in {"test"}})
    assert set(figures) <= owned
    assert brief["test"]["forecastVolume"] in owned and set(brief["test"]) >= own_figures
    # With none of her figures, none is written: no default budget, no default timeline, no default stop rule.
    bare = load(BRIEF)
    for key in ("campaign_budget", "campaign_timeline", "stop_rule"):
        facts_of(bare).remove(fact(bare, key))
    empty = brief_of(wave5h.run(bare))
    assert empty["budgetFromOwner"] is None and empty["timeline"] is None and empty["stopRules"] == []
    assert wave5h.run(bare)["ownerMessage"]["ask"] == {"code": "ask.campaign_budget"}
    # A fact with no date or no provenance is not read, and a stop rule with no usable figure is not a rule.
    undated = load(BRIEF)
    fact(undated, "campaign_budget").pop("observedAt")
    fact(undated, "stop_rule")["threshold"] = "three"
    result = brief_of(wave5h.run(undated))
    assert result["budgetFromOwner"] is None and result["stopRules"] == []
    # A figure the owner never gave, in the model's wording, is not written.
    invented = load(BRIEF)
    model_json(invented)["wording"] = "Aim for 20% more enquiries this month."
    held_back = wave5h.run(invented)
    assert {"code": "figure_not_owner"} in held_back["withheld"] and "20%" not in json.dumps(held_back)
    assert [p["body"] for p in held_back["proposals"] if p["kind"] == "CAMPAIGN_BRIEF"] == ["Campaign brief."]


def test_prompt_layers_pinned(wave5h: Wave4F) -> None:
    wave5h.run(load(BRIEF))
    call = next(request for request in wave5h.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_campaign_manager@1"}
    assert not {"L1", "L2"} & set(call["args"]["promptLayers"])
    for layers in ({"L4": "skill_campaign_manager"}, {"L3": "domain_beauty_artist@latest"}, {"L1": "platform@1"}, {"L2": "x@1"}):
        assert denied(wave5h, load(BRIEF), promptLayers=layers) in {"prompt_version_unknown", "prompt_layer_not_skill_owned"}
    for other in ("REVIEW_CAMPAIGN_RESULTS", "CLOSE_CAMPAIGN"):
        wave5h.run(
            {**review(), "operation": other}, promptLayers={"L3": "domain_beauty_artist@3", "L4": "skill_campaign_manager@2"}
        )
        assert (
            next(r for r in wave5h.requests if r["tool"] == "llm.complete")["args"]["promptLayers"]["L4"]
            == "skill_campaign_manager@2"
        )
    assert denied(wave5h, load(BRIEF), domain="") == "DMA_CMP_DOMAIN_INVALID"
    assert denied(wave5h, load(BRIEF), theme="approved") == "DMA_CMP_THEME_INVALID"
    assert denied(wave5h, load(BRIEF), offerRef="a b") == "DMA_CMP_OFFER_INVALID"
    assert denied(wave5h, load(BRIEF), channel="telegram") == "DMA_SKILL_CHANNEL_INVALID"


def test_prediction_only_with_baseline(wave5h: Wave4F) -> None:
    ready = with_ledger(load(BRIEF))
    model_json(ready)["prediction"] = dict(PREDICTION)
    output = wave5h.run(ready)
    assert kinds(output) == ["PREDICTION", "CAMPAIGN_BRIEF"]
    prediction = output["proposals"][0]["payload"]
    assert prediction["low"] < prediction["high"] and prediction["basis"] == ["ledger_enq_1"] and prediction["horizonDays"] == 28
    assert prediction["confidence"] == "low" and prediction["unit"] == "enquiries"
    for raw in (
        {"metric": "enquiries", "value": 30, "unit": "enquiries", "confidence": "low", "basisIds": ["ledger_enq_1"]},
        {**PREDICTION, "basisIds": []},
        {**PREDICTION, "low": 40, "high": 20},
        {**PREDICTION, "unit": "rupees"},
        {**PREDICTION, "metric": "cost_per_enquiry"},
    ):
        fixture = with_ledger(load(BRIEF))
        model_json(fixture)["prediction"] = raw
        refused = wave5h.run(fixture)
        assert kinds(refused) == ["CAMPAIGN_BRIEF"] and {"code": "prediction_refused"} in refused["withheld"]
    # With no baseline (an empty ledger) none is recorded, even when the model offers a range, and the skill says NEI.
    offered = load(BRIEF)
    model_json(offered)["prediction"] = dict(PREDICTION)
    none = wave5h.run(offered)
    assert (
        kinds(none) == ["CAMPAIGN_BRIEF"]
        and {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in none["ownerMessage"]["unknown"]
    )
    # The horizon is the campaign length the owner gave.
    longer = with_ledger(load(BRIEF))
    fact(longer, "campaign_timeline")["days"] = 14
    model_json(longer)["prediction"] = {**PREDICTION, "horizonDays": 14}
    assert wave5h.run(longer)["proposals"][0]["payload"]["horizonDays"] == 14


def test_owner_message_closed_structure(wave5h: Wave4F) -> None:
    for fixture in [*everything(), operation("BUILD_CAMPAIGN_BRIEF"), with_ledger(load(BRIEF))]:
        output = wave5h.run(fixture)
        message = validate_owner_message(output["ownerMessage"])
        assert message["nextStep"] is not None and not find_owner_prose(output) and set(kinds(output)) <= ALLOWED
        assert message["ask"] is None or message["ask"]["code"].startswith("ask.")
        spoken = [entry["code"] for group in ("observed", "unknown", "options") for entry in message[group]]
        spoken += [message["nextStep"]["code"], *([message["ask"]["code"]] if message["ask"] else [])]
        assert not [code for code in spoken if re.search(r"spent|launched|\blive\b|paid_out|running", code)]
        assert output["sideEffects"] == []
    with pytest.raises(AdapterContractError):
        wave5h.guard(Wave4F.envelope(SKILL_ID), {"sideEffects": ["spend"], "proposals": []})


def test_close_and_review_not_enough_data(wave5h: Wave4F) -> None:
    for name, source in (("REVIEW_CAMPAIGN_RESULTS", thin(review())), ("CLOSE_CAMPAIGN", thin(close()))):
        output = wave5h.run({**source, "operation": name})
        assert wave5h.tools()[0] == "ledger.read" and output["status"] == "PARTIAL"
        assert (
            "LESSON" not in kinds(output) and "DIGEST" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
        )
        assert [p["payload"]["state"] for p in output["proposals"]] == ["NOT_ENOUGH_DATA"] and "improv" not in json.dumps(
            output
        ).lower()
    # No earlier campaign: the ledger answers with no rows at all.
    for name in ("REVIEW_CAMPAIGN_RESULTS", "CLOSE_CAMPAIGN"):
        empty = {**load(STOP), "operation": name}
        empty["toolResults"]["ledger.read"] = {"status": "OK", "data": {"status": "ok", "results": [], "lessons": []}}
        facts_of(empty).clear()
        output = wave5h.run(empty)
        assert [p["payload"]["state"] for p in output["proposals"]] == ["NOT_ENOUGH_DATA"] and "LESSON" not in kinds(output)
    # With data, the closing report carries each result and each earlier prediction beside what happened; nothing is called better.
    output = wave5h.run(close())
    digest = finding(output, "CAMPAIGN_CLOSING_DIGEST")
    Draft202012Validator(json.loads(schema_path("CAMPAIGN_CLOSING_DIGEST").read_text(encoding="utf-8"))).validate(digest)
    assert kinds(output)[0] == "DIGEST" and digest["nextCampaign"] == "BUILD_CAMPAIGN_BRIEF" and digest["goalRefs"] == ["goal_1"]
    assert [row["evidenceId"] for row in digest["rows"]] == ["ledger_enq_w1", "ledger_enq_w2"]
    assert digest["predictionChecks"] == [
        {"predictionId": "pred_1", "metric": "enquiries_per_week", "low": 2, "high": 5, "actual": 1, "inside": False}
    ]
    assert "improv" not in json.dumps(output).lower() and output["ownerMessage"]["ask"] is None
    # A lesson needs a reconciliation the ledger returned.
    fixture = close()
    model_json(fixture)["lessons"] = [
        {"text": "Offer wording moved enquiries", "hypothesis": "wording", "outcome": "more", "reconciliationId": "recon_w2"},
        {"text": "Start date moved enquiries", "hypothesis": "date", "outcome": "more", "reconciliationId": "recon_zz"},
    ]
    lessons = wave5h.run(fixture)
    assert kinds(lessons).count("LESSON") == 1 and {"code": "lesson_uncited"} in lessons["withheld"]
    costly = close()
    costly["toolResults"]["credit.estimate"]["data"]["decision"] = "NEEDS_OWNER_YES"
    assert "DIGEST" not in kinds(wave5h.run(costly))


def test_stop_rule_recommendation_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(review())
    assert wave5h.tools()[0] == "ledger.read"
    stop = finding(output, "STOP_RECOMMENDATION")
    Draft202012Validator(json.loads(schema_path("STOP_RECOMMENDATION").read_text(encoding="utf-8"))).validate(stop)
    assert stop["rule"] == {"ruleRef": "fact_stop", "metric": "enquiries_per_week", "comparator": "below", "threshold": 3}
    assert stop["observed"] == {"value": 1, "evidenceId": "ledger_enq_w2"} and stop["ownerDecision"] == "PENDING"
    assert {entry["id"] for entry in stop["evidence"]} == {"fact_stop", "ledger_enq_w2"}
    # Only a recommendation: no pause, no budget change, no figure of its own, no cost per enquiry.
    text = json.dumps(output).lower()
    assert "pause" not in text and "budget" not in text and "costperenquiry" not in text
    assert (
        set(numbers(stop)) <= {3.0, 1.0}
        and output["sideEffects"] == []
        and all(not p.get("sideEffects") for p in output["proposals"])
    )
    assert "needs: ads executor" in stop["limitations"] and stop["counselStatus"] == "NOT_REVIEWED"
    message = output["ownerMessage"]
    assert message["nextStep"] == {"code": "results.decide_recommendation"} and codes(output, "options") == [
        "option.stop",
        "option.continue",
        "option.change",
    ]
    assert {"nei.spend", "nei.per_ad_results"} <= set(codes(output, "unknown"))
    # The latest value is used, a rule not reached gives no recommendation, and a scale rule works the same way.
    fixture = review()
    fixture["toolResults"]["ledger.read"]["data"]["results"][1]["value"] = 5
    assert not [p for p in wave5h.run(fixture)["proposals"] if p["payload"]["type"].endswith("RECOMMENDATION")]
    scale = review()
    fact(scale, "stop_rule").update({"key": "scale_rule", "comparator": "below", "threshold": 2})
    assert finding(wave5h.run(scale), "SCALE_RECOMMENDATION")["rule"]["threshold"] == 2
    stop_wins = review()
    facts_of(stop_wins).append({**fact(stop_wins, "stop_rule"), "id": "fact_scale", "key": "scale_rule"})
    assert [
        p["payload"]["type"] for p in wave5h.run(stop_wins)["proposals"] if p["payload"]["type"].endswith("RECOMMENDATION")
    ] == ["STOP_RECOMMENDATION"]
    above = review()
    fact(above, "stop_rule").update({"comparator": "above", "threshold": 0})
    assert finding(wave5h.run(above), "STOP_RECOMMENDATION")["rule"]["comparator"] == "above"
    # The owner's own counts are results too, even when the ledger holds too little.
    counted = thin(review())
    facts_of(counted).append(
        {
            "id": "fact_count",
            "key": "owner_count",
            "metric": "enquiries_per_week",
            "value": 2,
            "provenance": "OWNER_SAID",
            "observedAt": "2026-12-22",
        }
    )
    recommended = wave5h.run(counted)
    assert finding(recommended, "STOP_RECOMMENDATION")["observed"]["evidenceId"] == "fact_count" and "LESSON" not in kinds(
        recommended
    )
    # No rule of hers, or a result with no metric she set a rule for: nothing is recommended.
    none = review()
    facts_of(none).clear()
    assert not [p for p in wave5h.run(none)["proposals"] if p["payload"]["type"].endswith("RECOMMENDATION")]
    # Cost not cleared: no recommendation either, because nothing was read.
    costly = review()
    costly["toolResults"]["credit.estimate"]["data"]["decision"] = "DENY"
    assert "cost_not_cleared" in wave5h.run(costly)["limitations"]


def test_readiness_fails_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(FAILS))
    assert output["status"] == "NOT_READY" and "tracking_missing" in output["limitations"]
    result = finding(output, "CAMPAIGN_FINDING")
    Draft202012Validator(json.loads(schema_path("CAMPAIGN_FINDING").read_text(encoding="utf-8"))).validate(result)
    assert result["result"] == "FIX" and result["fixList"] == ["tracking_missing"]
    assert output["ownerMessage"]["ask"] == {"code": "ask.confirm_tracking"} and codes(output, "options") == [
        "option.done",
        "option.help",
        "option.later",
    ]
    assert wave5h.tools() == ["context.read", "ledger.read"]
    # No brief is marked ready on the same facts.
    built = brief_of(wave5h.run({**load(FAILS), "operation": "BUILD_CAMPAIGN_BRIEF"}))
    assert (
        built["markedReady"] is False
        and built["readiness"]["state"] == "FIX"
        and built["readiness"]["fixList"] == ["tracking_missing"]
    )
    # Each check fails by itself, in the order she is asked; the reply path is her answering by hand until the inbox is built.
    for check, change, code, ask in (
        (
            "destination",
            lambda f: fact(f, "destination").update({"value": "email"}),
            "destination_missing",
            "ask.set_destination",
        ),
        ("tracking", lambda f: fact(f, "tracking").update({"value": False}), "tracking_missing", "ask.confirm_tracking"),
        ("page", lambda f: f["toolResults"]["context.read"]["data"]["connections"].pop(0), "page_missing", "ask.link_page"),
        ("cap", lambda f: facts_of(f).remove(fact(f, "owner_approved_cap")), "cap_missing", "ask.approve_cap"),
        (
            "reply_path",
            lambda f: fact(f, "reply_path").update({"value": "platform_inbox"}),
            "reply_path_missing",
            "ask.reply_by_hand",
        ),
    ):
        fixture = operation("CHECK_CAMPAIGN_READINESS")
        change(fixture)
        result = wave5h.run(fixture)
        assert result["status"] == "NOT_READY" and finding(result, "CAMPAIGN_FINDING")["fixList"] == [code], check
        assert result["ownerMessage"]["ask"] == {"code": ask}
    everything_wrong = {**load(FAILS), "operation": "CHECK_CAMPAIGN_READINESS"}
    everything_wrong["toolResults"]["context.read"]["data"] = {"connections": [], "facts": []}
    assert finding(wave5h.run(everything_wrong), "CAMPAIGN_FINDING")["fixList"] == [
        code for _, code, _ in skill_campaign_manager.CHECKS
    ]
    assert wave5h.run(everything_wrong)["ownerMessage"]["ask"] == {"code": "ask.set_destination"}


def test_no_approval_or_spend_authority(wave5h: Wave4F) -> None:
    paid = load(BRIEF)
    facts_of(paid).append(
        {"id": "fact_paid", "key": "paid_part_requested", "value": True, "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}
    )
    for fixture in (load(BRIEF), paid, review(), close(), operation("CHECK_CAMPAIGN_READINESS")):
        output = wave5h.run(fixture)
        keys = {str(key).lower() for key, _ in walk(output)}
        assert not keys & {
            "approved",
            "isapproved",
            "approvedby",
            "authorized",
            "authorised",
            "spendauthority",
            "authority",
            "executed",
            "receipt",
        }
        assert output["sideEffects"] == [] and "pause" not in json.dumps(output).lower()
    brief = brief_of(wave5h.run(paid))
    assert brief["paidPart"] == {
        "artifact": "SEPARATE",
        "marker": "owner_approved_spend_required",
        "standingRuleEligible": False,
        "executorNeeded": {"operation": "meta.ads.boost.create", "pack": "dma-executors-pack.md#5"},
    }
    assert brief_of(wave5h.run(load(BRIEF)))["paidPart"] is None
    assert brief["executorNeeded"] == {"operation": "none", "pack": "none"} and "needs: owner action" in brief["limitations"]
    assert brief["counselStatus"] == "NOT_REVIEWED" and brief["markedReady"] is True  # readiness only, never an approval
    # The brief names no spend authority even when the owner's facts ask for a paid part, and no number of her own is added.
    assert not has_figure_of_money({k: v for k, v in brief.items() if k not in {"budgetFromOwner"}})


def test_claims_and_policy_not_assumed(wave5h: Wave4F) -> None:
    output = wave5h.run(load(BRIEF))
    tools = wave5h.tools()
    assert tools.index("policy.check") > tools.index("llm.complete") and tools.count("policy.check") == 1
    assert brief_of(output)["policyVerdict"] == {"verdict": "ALLOW", "ruleSetVersion": "rules-1"}
    assert [p["body"] for p in output["proposals"]] == ["One page for the spring offer on two channels."]
    # Text with a banned claim is not emitted, and no check is asked for on it.
    for wording in (
        "The best campaign in town",
        "Guaranteed enquiries this month",
        "Cures dry skin fast",
        "Risk-free, 100% results",
    ):
        fixture = load(BRIEF)
        model_json(fixture)["wording"] = wording
        result = wave5h.run(fixture)
        assert [p["body"] for p in result["proposals"]] == ["Campaign brief."] and wording not in json.dumps(result)
        assert {"code": "claim_banned"} in result["withheld"] and "policy.check" not in wave5h.tools()
    # A brand rule of hers blocks the word as well.
    branded = load(BRIEF)
    branded["toolResults"]["context.read"]["data"]["brand"] = [
        {"id": "brand_1", "key": "banned_word", "value": "spring", "provenance": "OWNER_SAID", "observedAt": "2026-12-01"}
    ]
    assert {"code": "brand_voice"} in wave5h.run(branded)["withheld"]
    # BLOCK, a verdict with changes, "not enabled" and an unavailable service: the wording is held, never passed.
    for answer, code in (
        ({"status": "OK", "data": {"verdict": "BLOCK", "ruleSetVersion": "rules-1"}}, "policy_blocked"),
        ({"status": "OK", "data": {"verdict": "ALLOW_WITH_CHANGES", "ruleSetVersion": "rules-1"}}, "policy_changes"),
        ({"status": "OK", "data": {"verdict": "NOT_ENABLED"}}, "claims_unchecked"),
        ({"status": "ERROR", "errorCode": "not_enabled", "data": {}}, "claims_unchecked"),
        ({"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER", "ruleSetVersion": "rules-1"}}, "claims_unchecked"),
    ):
        fixture = load(BRIEF)
        fixture["toolResults"]["policy.check"] = answer
        result = wave5h.run(fixture)
        assert [p["body"] for p in result["proposals"]] == ["Campaign brief."] and {"code": code} in result["withheld"]
        assert "policyVerdict" not in brief_of(result) and result["status"] == "PARTIAL"
        assert ("limit.claims_unchecked" in codes(result, "unknown")) == (code == "claims_unchecked")
    # With no wording at all there is nothing to check and nothing is passed off as checked.
    silent = load(BRIEF)
    model_json(silent).pop("wording")
    quiet = wave5h.run(silent)
    assert "policy.check" not in wave5h.tools() and "policyVerdict" not in brief_of(quiet)


def test_not_ready_without_theme_or_channel(wave5h: Wave4F) -> None:
    for change, reason, ask in (
        ({"theme": None}, "theme_missing", "ask.approved_theme"),
        (
            {"theme": {"nodeRef": "theme_spring", "approved": False, "approvedAt": "2026-12-08"}},
            "theme_missing",
            "ask.approved_theme",
        ),
        ({"theme": {"nodeRef": "theme_spring", "approved": True}}, "theme_missing", "ask.approved_theme"),
        ({"theme": {"nodeRef": "bad ref", "approved": True, "approvedAt": "2026-12-08"}}, "theme_missing", "ask.approved_theme"),
    ):
        output = wave5h.run(load(BRIEF), **change)
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == [reason]
        assert output["ownerMessage"]["ask"] == {"code": ask} and output["ownerMessage"]["unknown"][0]["params"] == {
            "reason": reason
        }
        assert wave5h.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete"]
    for edit in (
        lambda f: f["toolResults"]["context.read"]["data"].update({"connections": []}),
        lambda f: [c.update({"status": "NEEDS_REPAIR"}) for c in f["toolResults"]["context.read"]["data"]["connections"]],
        lambda f: [c.pop("observedAt") for c in f["toolResults"]["context.read"]["data"]["connections"]],
    ):
        fixture = load(BRIEF)
        edit(fixture)
        output = wave5h.run(fixture)
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == ["channel_missing"]
        assert output["ownerMessage"]["ask"] == {"code": "ask.connect_channel"}
    # Cost not cleared and a model that is down give no brief.
    faults: tuple[Callable[[dict[str, Any]], object], ...] = (
        lambda f: f["toolResults"]["credit.estimate"]["data"].update({"decision": "NEEDS_OWNER_YES"}),
        lambda f: f["toolResults"].update({"llm.complete": {"status": "ERROR", "errorCode": "model_down", "data": {}}}),
    )
    for fault in faults:
        fixture = load(BRIEF)
        fault(fixture)
        assert "CAMPAIGN_BRIEF" not in kinds(wave5h.run(fixture))


def test_brief_and_readiness_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(BRIEF))
    brief = brief_of(output)
    assert output["status"] == "COMPLETE" and kinds(output) == ["CAMPAIGN_BRIEF"] and output["sideEffects"] == []
    assert brief["readiness"] == {
        "state": "PASS",
        "checks": [
            {"item": "destination", "met": True, "evidenceId": "fact_dest"},
            {"item": "tracking", "met": True, "evidenceId": "fact_track"},
            {"item": "page", "met": True, "evidenceId": "conn_fb"},
            {"item": "cap", "met": True, "evidenceId": "fact_cap"},
            {"item": "reply_path", "met": True, "evidenceId": "fact_reply"},
        ],
        "fixList": [],
    }
    assert brief["markedReady"] is True and brief["budgetFromOwner"] == {"value": 4000, "evidenceId": "fact_budget"}
    assert [c["channel"] for c in brief["channels"]] == ["facebook", "instagram"] and brief["themeRef"][
        "nodeRef"
    ] == "theme_spring"
    assert {"nei.competitor_offers", "nei.spend", "nei.prediction"} <= set(codes(output, "unknown"))
    assert output["ownerMessage"]["ask"] is None and codes(output, "options") == [
        "option.approve",
        "option.edit",
        "option.not_now",
    ]
    assert wave5h.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"]
    assert "counsel_not_reviewed" in output["limitations"] and not has_figure_of_money(
        {k: v for k, v in brief.items() if k != "budgetFromOwner"}
    )
    # The readiness operation on the same facts passes, and says so without saying a campaign is running.
    checked = wave5h.run(operation("CHECK_CAMPAIGN_READINESS"))
    assert checked["status"] == "COMPLETE" and finding(checked, "CAMPAIGN_FINDING")["result"] == "PASS"
    assert (
        checked["ownerMessage"]["nextStep"] == {"code": "readiness.brief_can_be_approved"}
        and checked["ownerMessage"]["ask"] is None
    )
    # The one question when a figure is missing is the first thing still needed.
    missing = load(BRIEF)
    facts_of(missing).remove(fact(missing, "destination"))
    assert wave5h.run(missing)["ownerMessage"]["ask"] == {"code": "ask.destination"}
    # An approved offer the owner has not approved is not cited, and the 1.0.0 direct forms give the same results.
    stray = wave5h.run(load(BRIEF), offerRef="offer_unknown")
    assert brief_of(stray)["offerRef"] is None
    names = {"context.read": "context", "ledger.read": "ledger", "credit.estimate": "credit", "llm.complete": "model"}
    answers = copy.deepcopy(load(BRIEF)["toolResults"])
    answers["llm.complete"]["data"]["text"] = json.dumps(answers["llm.complete"]["data"].pop("json"))
    held = {names[tool]: value for tool, value in answers.items() if tool in names}
    held["policy"] = answers["policy.check"]
    direct = OPERATIONS[(SKILL_ID, "BUILD_CAMPAIGN_BRIEF")]({**load(BRIEF)["payload"], "toolResults": held})
    assert brief_of(direct)["policyVerdict"]["verdict"] == "ALLOW"
    assert (
        finding(
            OPERATIONS[(SKILL_ID, "CHECK_CAMPAIGN_READINESS")]({**load(BRIEF)["payload"], "toolResults": held}),
            "CAMPAIGN_FINDING",
        )["result"]
        == "PASS"
    )


def test_test_runs_only_with_required_sample(wave5h: Wave4F) -> None:
    # One deterministic function: the classic 10 percent against 15 percent needs 686 per variant; a lower baseline or a
    # smaller lift needs more, a larger lift fewer, and an unusable rate or lift gives no number at all.
    assert required_sample_per_variant(0.10, 0.5) == 686
    assert required_sample_per_variant(0.05, 0.5) == 1471

    def size(baseline: float, lift: float) -> int:
        sample = required_sample_per_variant(baseline, lift)
        assert sample is not None
        return sample

    assert size(0.02, 0.5) > size(0.05, 0.5) > size(0.10, 0.5)
    assert size(0.05, 0.25) > size(0.05, 0.5) > size(0.05, 1.0)
    for baseline, lift in ((0, 0.5), (1, 0.5), (-0.1, 0.5), (1.5, 0.5), (0.05, 0), (0.05, -1), (0.8, 0.5)):
        assert required_sample_per_variant(baseline, lift) is None
    # No minimum visit count is written in any of the skills: the sample comes from her baseline and the lift she cares about.
    for module in (skill_campaign_manager, skill_wave5h_common):
        assert not re.search(r"(?i)min(imum)?_?(visits?|impressions?|volume)", inspect.getsource(module))
    # Below the sample no test is proposed, no winner is named and the change is "directional, not tested".
    fixture = load(BRIEF)
    assert brief_of(wave5h.run(fixture))["test"] == {
        "proposed": True,
        "variants": 2,
        "requiredSamplePerVariant": 1471,
        "forecastVolume": 9000,
        "reason": None,
        "reportedAs": None,
    }
    for volume, proposed in ((2941, False), (2942, True), (2943, True), (0, False)):
        sized = load(BRIEF)
        fact(sized, "forecast_volume")["value"] = volume
        result = wave5h.run(sized)
        test = brief_of(result)["test"]
        assert test["proposed"] is proposed and test["reportedAs"] == (None if proposed else "directional_not_tested")
        assert ("limit.directional_not_tested" in codes(result, "unknown")) == (not proposed)
        assert not [key for key, _ in walk(result) if "winner" in str(key).lower()]
    # An unusable fact is "not met": the test is not proposed and the reason names it.
    damages: tuple[tuple[Callable[[dict[str, Any]], object], str], ...] = (
        (lambda f: facts_of(f).remove(fact(f, "forecast_volume")), "volume_missing"),
        (lambda f: fact(f, "forecast_volume").update({"windowDays": 30}), "volume_missing"),
        (lambda f: facts_of(f).remove(fact(f, "baseline_rate")), "baseline_missing"),
        (lambda f: fact(f, "smallest_lift").update({"value": 0}), "lift_missing"),
    )
    for damage, reason in damages:
        unusable = load(BRIEF)
        damage(unusable)
        test = brief_of(wave5h.run(unusable))["test"]
        assert test["proposed"] is False and test["reason"] == reason and test["reportedAs"] == "directional_not_tested"
    gate = sample_gate({"status": "OK", "data": {"facts": []}}, 2)
    assert gate["met"] is False and gate["reason"] == "volume_missing" and sample_gate(None, 2)["met"] is False

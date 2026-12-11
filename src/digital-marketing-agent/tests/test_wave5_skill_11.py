"""WC218 skill 11 (paid advertising): the boost plan and the results read-back, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 of Skill 11 (SK-11-R001 to SK-11-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R233 to WC218-R247
# Constitutional basis: C-041, C-049, C-056, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
import re
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave5g_replay import Wave5G, block_with_digests, build_wave5g, codes, kinds, load, schema_path, walk

from digital_marketing import adapter
from digital_marketing.operation import create_platform_drafts
from digital_marketing.owner_message import find_owner_prose, item, validate_owner_message
from digital_marketing.skill_paid_media import NEVER_BUILT, OPERATION_NAMES, OPERATIONS, SKILL_ID
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

PLAN = "skill-11-month-1-plan.json"
PREDICTION = "skill-11-prediction.json"
NO_SPEND = "skill-11-month-2-no-spend.json"
REWRITE = "skill-11-claims-rewrite.json"
NOT_READY = "skill-11-not-ready.json"
OPS = {
    "PLAN_BOOST": {"context.read", "ledger.read", "observe.read", "llm.complete", "policy.check", "credit.estimate"},
    "REVIEW_BOOST_RESULTS": {"ledger.read", "context.read", "llm.complete", "credit.estimate"},
}
ALLOW = {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "2026-12-09.1", "verdictId": "pv_300"}}
SPEND_LEDGER = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_spend", "provenance": "OBSERVED", "observedAt": "2026-11-20", "metric": "spend_used", "value": 40},
            {"id": "ledger_enq", "provenance": "OBSERVED", "observedAt": "2026-11-30", "metric": "enquiries", "value": 6},
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-11-30"}],
    },
}


@pytest.fixture
def wave5g(monkeypatch: pytest.MonkeyPatch) -> Wave5G:
    return build_wave5g(monkeypatch)


def frontier(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete:frontier"]["data"]["json"]
    return result


def plan_of(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = frontier(fixture)["plan"]
    return result


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def by_type(output: dict[str, Any], payload_type: str) -> list[dict[str, Any]]:
    return [proposal for proposal in output["proposals"] if proposal["payload"].get("type") == payload_type]


def review(**model: Any) -> dict[str, Any]:
    fixture = load(NO_SPEND)
    answer = {
        "finding": {
            "title": "Enquiries held",
            "body": "Enquiries came in after the boost.",
            "evidenceIds": ["ledger_spend", "ledger_enq"],
        },
        "lessons": [
            {
                "text": "A boost brought enquiries.",
                "hypothesis": "A local boost brings enquiries.",
                "outcome": "Held.",
                "reconciliationId": "recon_1",
            }
        ],
        **model,
    }
    fixture["toolResults"].update(
        {
            "ledger.read": copy.deepcopy(SPEND_LEDGER),
            "llm.complete": {"status": "OK", "data": {"modelUsed": "mid-1", "json": answer}},
        }
    )
    return fixture


def denied(wave5g: Wave5G, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5g.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def everything() -> list[dict[str, Any]]:
    return [load(PLAN), load(PREDICTION), load(REWRITE), load(NOT_READY), load(NO_SPEND), review()]


def test_operations_declared(wave5g: Wave5G) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == set(OPERATION_NAMES) == set(OPS)
    for operation, tools in OPS.items():
        declared = wave5g.declarations.tools_for(SKILL_ID, "1.0.0", operation)
        assert set(declared) == tools
        builder = ToolRequestBuilder(wave5g.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("media.estimate", "media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    for fixture in everything():
        wave5g.run(fixture)
        assert set(wave5g.tools()) <= OPS[fixture["operation"]]
    # The wire names say planning and reviewing only; no operation, payload type or proposal kind names a spend action.
    block = block_with_digests(SKILL_ID)
    names = [
        *OPERATION_NAMES,
        *(entry["payloadType"] for entry in block["proposalTypes"]),
        *(entry["kind"] for entry in block["proposalTypes"]),
    ]
    assert not [name for name in names if re.search(r"CREATE|PAUSE|BUDGET|PAY|LAUNCH|SPEND", name)]
    assert not [name for name in OPERATION_NAMES if not name.startswith(("PLAN_", "REVIEW_"))]
    assert (
        block["catalogueCodes"] == ["11"]
        and adapter.OPERATIONS[("SOCIAL_CONTENT_CREATION_AND_PUBLISHING", "CREATE_DRAFTS")] is create_platform_drafts
    )


def test_unavailable_sources_say_nei(wave5g: Wave5G) -> None:
    named = [{"source": source, "target": {"page": "x"}, "question": "results"} for source in NEVER_BUILT]
    for fixture in (load(PLAN), review()):
        output = wave5g.run(fixture, observations=named)
        assert not [
            request
            for request in wave5g.requests
            if request["tool"] == "observe.read" and request["args"]["source"] in NEVER_BUILT
        ]
        listed = [entry["params"] for entry in output["ownerMessage"]["unknown"] if entry["code"] == "source.not_observable_yet"]
        assert {"source": "meta.ad_library", "gate": "not_buildable"} in listed
        assert {"nei.which_post_worked", "nei.cost_per_result"} <= set(codes(output, "unknown"))
        assert not [key for key, _ in walk(output) if key in {"score", "costPerResult", "cost_per_result"}]
    output = wave5g.run(load(PLAN), observations=named)
    assert {
        entry["params"]["source"] for entry in output["ownerMessage"]["unknown"] if entry["code"] == "source.not_observable_yet"
    } >= {"meta.ad_library"}
    assert "nei.competitor_ads" in codes(output, "unknown")
    # Observation waits for the read scope: without it the one source is not requested.
    scoped = load(PLAN)
    scoped["toolResults"]["context.read"]["data"]["connections"][0]["scopes"] = ["instagram_content_publish"]
    wave5g.run(scoped)
    assert "observe.read" not in wave5g.tools()
    wave5g.run(load(PLAN))
    observe = next(request for request in wave5g.requests if request["tool"] == "observe.read")
    assert observe["args"]["source"] == "instagram.connected_media"


def test_evidence_rule(wave5g: Wave5G) -> None:
    output = wave5g.run(load(PLAN))
    plan = by_type(output, "BOOST_PLAN")[0]["payload"]
    assert plan["candidatePost"] == {"ref": "instagram:media#post_17", "proven": True, "provenance": "OWNER_SAID"}
    assert (
        all(ref["id"] and ref["provenance"] and ref["observedAt"] for ref in plan["evidence"])
        and plan["audienceBasis"]["evidence"]
    )
    assert all(entry["evidenceRefs"] for entry in output["ownerMessage"]["observed"])
    Draft202012Validator(json.loads(schema_path("BOOST_PLAN").read_text(encoding="utf-8"))).validate(plan)
    for text in by_type(output, "AD_TEXT_DRAFT"):
        assert text["payload"]["evidence"]
        Draft202012Validator(json.loads(schema_path("AD_TEXT_DRAFT").read_text(encoding="utf-8"))).validate(text["payload"])
    # A post is "proven" only on the owner's word: a fact the platform observed does not prove it.
    observed = load(PLAN)
    facts_of(observed)[-1]["provenance"] = "OBSERVED"
    candidate = by_type(wave5g.run(observed), "BOOST_PLAN")[0]["payload"]["candidatePost"]
    assert candidate["proven"] is False and candidate["provenance"] == "INFERRED"
    # An element without evidence, or a zone the owner never said, leaves no plan: thin evidence reads "not enough information".
    for change, code in (
        ({"evidenceIds": ["nobody_said"]}, "evidence_missing"),
        ({"candidatePost": {"ref": "nobody_said", "provenIds": []}}, "evidence_missing"),
        ({"audienceBasis": {"zones": ["Kothrud"], "evidenceIds": ["nobody_said"]}}, "evidence_missing"),
        ({"audienceBasis": {"zones": ["Mars"], "evidenceIds": ["fact_zones"]}}, "zone_invented"),
        ({"audienceBasis": {"zones": [], "evidenceIds": ["fact_zones"]}}, "zone_invented"),
    ):
        thin = load(PLAN)
        plan_of(thin).update(change)
        result = wave5g.run(thin)
        assert not by_type(result, "BOOST_PLAN") and {"code": code} in result["withheld"], code
        if code == "evidence_missing":
            assert "nei.not_enough_information" in codes(result, "unknown")
            assert by_type(result, "BOOST_FINDING")[0]["payload"]["state"] == "THIN_EVIDENCE"
    for bad in (None, "a plan", {"candidatePost": "x"}):
        broken = load(PLAN)
        frontier(broken)["plan"] = bad
        assert {"code": "plan_invalid"} in wave5g.run(broken)["withheld"]
    for change in ({"callToAction": "PAY_NOW"}, {"stopRule": {"kind": "NEVER"}}):
        broken = load(PLAN)
        plan_of(broken).update(change)
        assert {"code": "plan_invalid"} in wave5g.run(broken)["withheld"]


def test_plan_shape_never_spends(wave5g: Wave5G) -> None:
    output = wave5g.run(load(PLAN))
    assert output["sideEffects"] == [] and not [proposal for proposal in output["proposals"] if proposal.get("sideEffects")]
    plan = by_type(output, "BOOST_PLAN")[0]
    payload = plan["payload"]
    assert plan["kind"] == "FINDING" and payload["needs"] == "ads executor" and payload["executable"] is False
    assert payload["counselStatus"] == "NOT_REVIEWED" and payload["standingRuleEligible"] is False
    assert payload["ownerActs"] == ["APPROVAL", "SCOPE_CONFIRMATION"] and payload["capRef"] == "customer_cap"
    assert payload["stopRule"] == {"kind": "COST_PER_ENQUIRY_CEILING", "ceilingRef": "setting"}
    dumped = json.dumps(output)
    assert not re.search(r"₹|\brupee|\brs\b|\binr\b|act_\d|EAA[A-Za-z0-9]{8}|token|secret|password", dumped, re.IGNORECASE)
    assert "http" not in dumped and not [
        key for key, _ in walk(output) if key.lower() in {"amount", "budget", "price", "currency", "adaccount"}
    ]
    assert "no_spend_data" in output["limitations"] and "counsel_not_reviewed" in output["limitations"]
    for text in by_type(output, "AD_TEXT_DRAFT"):
        assert text["kind"] == "CONTENT" and text["payload"]["executable"] is False and text["payload"]["needs"] == "ads executor"
    wave5g.guard(Wave5G.envelope(SKILL_ID), output)
    with pytest.raises(AdapterContractError) as error:
        wave5g.guard(
            Wave5G.envelope(SKILL_ID), {**output, "proposals": [{**output["proposals"][1], "sideEffects": [{"effect": "x"}]}]}
        )
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"
    # A money figure or an account identifier anywhere in the wording withholds the plan or the text.
    for words, code in (("Kothrud 5000 rupees", "money_in_proposal"), ("act_123456", "account_named")):
        money = load(PLAN)
        plan_of(money)["candidatePost"]["ref"] = words
        facts_of(money).append({"id": words, "key": "x", "value": "y", "provenance": "OWNER_SAID", "observedAt": "2026-12-09"})
        assert {"code": code} in wave5g.run(money)["withheld"]
    # The model's answer failing leaves no plan and no cost, and a refusal of cost stops the call.
    failed = load(PLAN)
    failed["toolResults"]["llm.complete:frontier"] = {"status": "FAILED", "errorCode": "model_unavailable", "data": {}}
    assert wave5g.run(failed)["limitations"] == ["model_unavailable"]
    costly = load(PLAN)
    costly["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "DENY"}}
    assert wave5g.run(costly)["limitations"] == ["cost_not_cleared"]


def test_prompt_layers_pinned(wave5g: Wave5G) -> None:
    fixture = load(PLAN)
    wave5g.run(fixture)
    models = [request for request in wave5g.requests if request["tool"] == "llm.complete"]
    assert [request["args"]["tier"] for request in models] == ["frontier", "mid"]
    assert all(
        request["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_paid_advertising@1"}
        for request in models
    )
    assert denied(wave5g, fixture, promptLayers={"L4": "skill_paid_advertising"}) == "prompt_version_unknown"
    assert denied(wave5g, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave5g, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    fixture["toolResults"]["llm.complete:mid"]["data"].update({"modelUsed": "small-1", "fallbackFrom": "mid-1"})
    fixture["toolResults"]["llm.complete:frontier"]["data"].update({"modelUsed": "mid-1", "fallbackFrom": "frontier-1"})
    output = wave5g.run(fixture)
    plan = by_type(output, "BOOST_PLAN")[0]["payload"]
    text = by_type(output, "AD_TEXT_DRAFT")[0]["payload"]
    assert (plan["modelUsed"], plan["fallbackFrom"]) == ("mid-1", "frontier-1")
    assert (text["modelUsed"], text["fallbackFrom"]) == ("small-1", "mid-1")


def test_prediction_before_plan(wave5g: Wave5G) -> None:
    output = wave5g.run(load(PREDICTION))
    assert kinds(output)[:2] == ["PREDICTION", "FINDING"]
    payload = output["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["confidence"], payload["horizonDays"]) == (2, 6, "low", 28)
    assert (
        payload["basis"] == ["ledger_organic", "ledger_campaign"]
        and payload["skillId"] == SKILL_ID
        and payload["operation"] == "PLAN_BOOST"
    )
    Draft202012Validator(json.loads(schema_path("PREDICTION_RANGE").read_text(encoding="utf-8"))).validate(payload)
    for refused in ({"low": 6, "high": 6}, {"basisIds": []}, {"basisIds": ["nobody_said"]}, {"unit": "rupees"}):
        fixture = load(PREDICTION)
        frontier(fixture)["prediction"].update(refused)
        result = wave5g.run(fixture)
        assert "PREDICTION" not in kinds(result) and {"code": "prediction_refused"} in result["withheld"]
    no_baseline = load(PLAN)
    facts_of(no_baseline).pop(5)
    result = wave5g.run(no_baseline)
    assert (
        "PREDICTION" not in kinds(result)
        and {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in result["ownerMessage"]["unknown"]
    )
    silent = load(PLAN)
    frontier(silent).pop("prediction")
    assert {"code": "nei.prediction", "params": {"reason": "prediction_nei"}} in wave5g.run(silent)["ownerMessage"]["unknown"]


def test_month_2_no_spend_replay(wave5g: Wave5G) -> None:
    output = wave5g.run(load(NO_SPEND))
    assert wave5g.steps[0][0]["tool"] == "ledger.read" and "llm.complete" not in wave5g.tools()
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and {"nei.nothing_to_measure", "nei.cost_per_result"} <= set(codes(output, "unknown"))
    assert "improved" not in json.dumps(output).lower()
    thin = load(NO_SPEND)
    thin["toolResults"]["ledger.read"] = {"status": "OK", "data": {"status": "not_enough_data"}}
    result = wave5g.run(thin)
    assert kinds(result) == ["FINDING"] and "LESSON" not in kinds(result)
    spend_only_in_ledger = review()
    spend_only_in_ledger["toolResults"]["ledger.read"]["data"]["results"].pop(0)
    assert set(kinds(wave5g.run(spend_only_in_ledger))) == {"FINDING"} and "llm.complete" not in wave5g.tools()
    output = wave5g.run(review())
    assert wave5g.steps[0][0]["tool"] == "ledger.read" and set(kinds(output)) == {"FINDING", "LESSON"}
    assert output["ownerMessage"]["ask"] == item("ask.weekly_enquiry_count") and "nei.which_post_worked" in codes(
        output, "unknown"
    )
    known = review()
    facts_of(known).append(
        {"id": "fact_weekly", "key": "weekly_enquiry_count", "value": 3, "provenance": "OWNER_SAID", "observedAt": "2026-12-09"}
    )
    assert wave5g.run(known)["ownerMessage"]["ask"] is None


def test_owner_message_closed_structure(wave5g: Wave5G) -> None:
    for fixture in everything():
        output = wave5g.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message and find_owner_prose(output) == []
        assert message["nextStep"] is not None and (message["ask"] is None or isinstance(message["ask"], dict))
        assert any(entry["code"].startswith(("nei.", "source.", "not_ready.", "limit.")) for entry in message["unknown"])
        assert not re.search(r"₹|\brupee|\brs\b|\binr\b|\d{2,} ?(?:rs|rupees)", json.dumps(message), re.IGNORECASE)
    with pytest.raises(AdapterContractError) as error:
        wave5g.guard(Wave5G.envelope(SKILL_ID), {**output, "note": "Here is a free sentence of owner prose."})
    assert error.value.code == "ADAPTER_OWNER_PROSE_REFUSED"
    plan = wave5g.run(load(PLAN))
    assert plan["ownerMessage"]["nextStep"] == item("plan.approve_exact_ad") and codes(plan, "options") == [
        "option.approve",
        "option.edit",
        "option.not_now",
    ]
    thin = load(PLAN)
    plan_of(thin)["evidenceIds"] = ["nobody_said"]
    assert wave5g.run(thin)["ownerMessage"]["nextStep"] == item("plan.add_evidence")


def test_cap_by_reference_never_above_whole(wave5g: Wave5G) -> None:
    payload = by_type(wave5g.run(load(PLAN)), "BOOST_PLAN")[0]["payload"]
    assert payload["capRef"] == "customer_cap" and 0 < payload["capShare"] <= 1
    for share in (1.5, 0, -0.2, "half", None, True):
        fixture = load(PLAN)
        plan_of(fixture)["capShare"] = share
        output = wave5g.run(fixture)
        assert not by_type(output, "BOOST_PLAN") and {"code": "cap_share_invalid"} in output["withheld"], share
    whole = load(PLAN)
    plan_of(whole)["capShare"] = 1
    assert by_type(wave5g.run(whole), "BOOST_PLAN")[0]["payload"]["capShare"] == 1
    # Any amount of money in a proposal is refused, in the plan or in the ad text.
    amount = load(PLAN)
    frontier(amount)["plan"]["audienceBasis"]["zones"] = ["Kothrud"]
    amount["toolResults"]["llm.complete:mid"]["data"]["json"]["variants"] = [
        {"text": "Boost for ₹500 only.", "evidenceIds": ["fact_zones"]}
    ]
    output = wave5g.run(amount)
    assert not by_type(output, "AD_TEXT_DRAFT") and {"code": "figure_not_owner"} in output["withheld"]
    assert "₹" not in json.dumps(output)
    worded = load(PLAN)
    worded["toolResults"]["llm.complete:mid"]["data"]["json"]["variants"] = [
        {"text": "Boost it for a few rupees.", "evidenceIds": ["fact_zones"]}
    ]
    output = wave5g.run(worded)
    assert not by_type(output, "AD_TEXT_DRAFT") and {"code": "money_in_proposal"} in output["withheld"]


def test_claims_checked_and_rewritten(wave5g: Wave5G) -> None:
    output = wave5g.run(load(REWRITE))
    assert wave5g.tools().count("policy.check") == 2
    texts = by_type(output, "AD_TEXT_DRAFT")
    assert [text["body"] for text in texts] == ["Get a look made for your day with our bridal trial."]
    assert texts[0]["payload"]["policyVerdictId"] == "pv_301" and texts[0]["payload"]["counselStatus"] == "NOT_REVIEWED"
    assert "the glow you deserve" not in json.dumps(output)
    unchanged = load(REWRITE)
    unchanged["toolResults"]["policy.check"] = unchanged["toolResults"]["policy.check"][0]
    result = wave5g.run(unchanged)
    assert by_type(result, "AD_TEXT_DRAFT") == [] and {"code": "policy_changes"} in result["withheld"]
    for unavailable in (
        {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER", "code": "policy_service_unavailable"}},
        {"status": "FAILED", "errorCode": "policy_service_unavailable", "data": {}},
    ):
        fixture = load(PLAN)
        fixture["toolResults"]["policy.check"] = unavailable
        result = wave5g.run(fixture)
        assert by_type(result, "AD_TEXT_DRAFT") == [] and "policy_unavailable" in result["limitations"]
        assert result["proposals"][-1]["payload"]["state"] == "POLICY_UNAVAILABLE" and "limit.policy_unavailable" in codes(
            result, "unknown"
        )
    for verdict in ("HOLD_FOR_OWNER", "BLOCK"):
        fixture = load(PLAN)
        fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict, "ruleSetVersion": "x"}}
        assert by_type(wave5g.run(fixture), "AD_TEXT_DRAFT") == []
    for text, code in (("We will like every comment you leave.", "like_promised"), ("A cheap bridal trial.", "brand_voice")):
        flagged = load(PLAN)
        flagged["toolResults"]["llm.complete:mid"]["data"]["json"]["variants"] = [{"text": text, "evidenceIds": ["fact_zones"]}]
        assert {"code": code} in wave5g.run(flagged)["withheld"]
    for variants, code in (
        ([{"text": "", "evidenceIds": ["fact_zones"]}], "item_invalid"),
        ([{"text": "Come and book.", "evidenceIds": ["nobody_said"]}], "evidence_missing"),
        ("none", "text_unavailable"),
    ):
        broken = load(PLAN)
        broken["toolResults"]["llm.complete:mid"]["data"]["json"]["variants"] = variants
        assert {"code": code} in wave5g.run(broken)["withheld"]
    failed = load(PLAN)
    failed["toolResults"]["llm.complete:mid"]["data"]["json"] = {}
    assert {"code": "text_unavailable"} in wave5g.run(failed)["withheld"]
    capped = load(PLAN)
    capped["toolResults"]["llm.complete:mid"]["data"]["json"]["variants"] *= 2
    assert len(by_type(wave5g.run(capped), "AD_TEXT_DRAFT")) == 2


def test_disclosure_on_every_ad(wave5g: Wave5G) -> None:
    for fixture in (load(PLAN), load(REWRITE)):
        texts = by_type(wave5g.run(fixture), "AD_TEXT_DRAFT")
        assert texts
        for text in texts:
            assert text["payload"]["disclosure"] == {"line": "disclosure.paid_by_business", "language": "en-IN"}
            assert text["payload"]["counselStatus"] == "NOT_REVIEWED"
    hindi = load(PLAN)
    hindi["payload"]["language"] = "hi-IN"
    hindi["toolResults"]["llm.complete:mid"]["data"]["json"]["variants"] = [
        {"text": "Bridal trial", "evidenceIds": ["fact_zones"]}
    ]
    result = wave5g.run(hindi)
    for text in by_type(result, "AD_TEXT_DRAFT"):
        assert text["payload"]["disclosure"]["language"] == "hi-IN"
    changed = by_type(wave5g.run(load(PLAN)), "AD_TEXT_DRAFT")[0]["payload"]["renderingDigest"]
    assert changed != by_type(wave5g.run(load(REWRITE)), "AD_TEXT_DRAFT")[0]["payload"]["renderingDigest"]


def test_no_account_or_cross_relationship_reference(wave5g: Wave5G) -> None:
    output = wave5g.run(load(PLAN))
    dumped = json.dumps(output)
    assert not re.search(r"act_\d|\b\d{9,}\b|ad account \d|EAA[A-Za-z0-9]{8}|page token", dumped, re.IGNORECASE)
    assert "rel_demo_1" not in dumped
    for words, code in (
        ("act_123456789 audience", "account_named"),
        ("rel_other_9 audience", "other_relationship"),
        ("the page token", "account_named"),
    ):
        fixture = load(PLAN)
        plan_of(fixture)["candidatePost"]["ref"] = words
        facts_of(fixture).append({"id": words, "key": "x", "value": "y", "provenance": "OWNER_SAID", "observedAt": "2026-12-09"})
        assert {"code": code} in wave5g.run(fixture)["withheld"], code
    leaked = load(PLAN)
    leaked["payload"]["note"] = "api_key=sk-abcdefabcdef123456"
    assert denied(wave5g, leaked) == "DMA_CREDENTIAL_REFUSED"
    assert denied(wave5g, load(PLAN), domain="") == "DMA_PAID_DOMAIN_INVALID"


def test_not_ready_replay(wave5g: Wave5G) -> None:
    output = wave5g.run(load(NOT_READY))
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["reason"] == "ad_account_missing"
    assert wave5g.tools() == ["context.read", "ledger.read"]
    missing = next(entry for entry in output["ownerMessage"]["unknown"] if entry["code"] == "not_ready.reason")
    assert missing["params"] == {"reason": "ad_account_missing", "missing": "ad_account,boost_enabled"}
    assert output["ownerMessage"]["nextStep"] == item("readiness.set_up_first")
    # An absent fact is "not met", an unknown or unsourced one too: each is named and never assumed.
    for name, reason in (
        ("ad_account", "ad_account_missing"),
        ("tracking", "tracking_missing"),
        ("destination", "destination_missing"),
        ("boost_enabled", "boost_disabled"),
    ):
        fixture = load(PLAN)
        facts_of(fixture)[:] = [entry for entry in facts_of(fixture) if entry["key"] != name]
        result = wave5g.run(fixture)
        assert (
            result["status"] == "NOT_READY"
            and result["reason"] == reason
            and result["proposals"] == []
            and wave5g.tools() == ["context.read", "ledger.read"]
        )
        assert (
            name
            in next(entry for entry in result["ownerMessage"]["unknown"] if entry["code"] == "not_ready.reason")["params"][
                "missing"
            ]
        )
    for value in ("unknown", "DISABLED", ""):
        fixture = load(PLAN)
        next(entry for entry in facts_of(fixture) if entry["key"] == "tracking")["value"] = value
        assert wave5g.run(fixture)["reason"] == "tracking_missing"
    unsourced = load(PLAN)
    next(entry for entry in facts_of(unsourced) if entry["key"] == "ad_account").pop("provenance")
    assert wave5g.run(unsourced)["reason"] == "ad_account_missing"


def test_month_1_plan_replay(wave5g: Wave5G) -> None:
    output = wave5g.run(load(PLAN))
    assert output["status"] == "COMPLETE" and output["sideEffects"] == []
    assert kinds(output) == ["PREDICTION", "FINDING", "CONTENT", "CONTENT"]
    plan = output["proposals"][1]["payload"]
    assert plan["capShare"] == 0.5 and "amount" not in plan and plan["needs"] == "ads executor"
    assert wave5g.tools() == [
        "context.read",
        "ledger.read",
        "observe.read",
        "credit.estimate",
        "llm.complete",
        "llm.complete",
        "policy.check",
        "policy.check",
    ]
    assert by_type(output, "AD_TEXT_DRAFT")[0]["payload"]["policyVerdict"] == {
        "verdict": "ALLOW",
        "ruleSetVersion": "2026-12-09.1",
    }
    nothing = load(PLAN)
    nothing["toolResults"]["observe.read"] = {"status": "FAILED", "errorCode": "unavailable", "data": {}}
    result = wave5g.run(nothing)
    assert by_type(result, "BOOST_PLAN") == [] and {"code": "evidence_missing"} in result["withheld"]


def test_discretionary_pause_is_own_approval_stop_rule_is_not(wave5g: Wave5G) -> None:
    pause = {"reason": "DISCRETIONARY", "action": "PAUSE", "evidenceIds": ["ledger_enq"]}
    adjust = {"reason": "DISCRETIONARY", "action": "ADJUST", "change": {"capShare": 0.3}, "evidenceIds": ["ledger_enq"]}
    outputs = []
    for recommendation in (pause, adjust):
        output = wave5g.run(review(recommendation=recommendation))
        found = [proposal for proposal in output["proposals"] if proposal["payload"].get("successorVersion")]
        assert len(found) == 1
        payload = found[0]["payload"]
        assert payload["standingRuleEligible"] is False and payload["ownerActs"] == ["APPROVAL", "SCOPE_CONFIRMATION"]
        assert payload["needs"] == "ads executor" and payload["needsExecutor"] == "ads"
        assert payload["counselStatus"] == "NOT_REVIEWED" and found[0]["kind"] == "FINDING"
        outputs.append(payload)
    assert outputs[0]["state"] == "PAUSE_RECOMMENDATION" and "change" not in outputs[0]
    assert outputs[1]["state"] == "ADJUST_RECOMMENDATION" and outputs[1]["change"] == {"capShare": 0.3}
    assert not re.search(r"₹|rupee|\d+ ?rs\b", json.dumps(outputs), re.IGNORECASE)
    # A stop at the rule the owner approved inside the artifact is carried out by the platform: nothing is proposed for it.
    for recommendation in (
        {"reason": "STOP_RULE", "action": "PAUSE", "evidenceIds": ["ledger_enq"]},
        {"reason": "DISCRETIONARY", "action": "STOP", "evidenceIds": ["ledger_enq"]},
        {"reason": "DISCRETIONARY", "action": "PAUSE", "evidenceIds": ["nobody_said"]},
        {"reason": "DISCRETIONARY", "action": "ADJUST", "change": {"capShare": 1.4}, "evidenceIds": ["ledger_enq"]},
        {"reason": "DISCRETIONARY", "action": "ADJUST", "evidenceIds": ["ledger_enq"]},
        "pause it",
    ):
        output = wave5g.run(review(recommendation=recommendation))
        assert not [proposal for proposal in output["proposals"] if proposal["payload"].get("successorVersion")], recommendation
    # A recommendation with money in it is dropped whole.
    priced = wave5g.run(review(finding={"title": "Pay ₹500 more", "body": "Spend more.", "evidenceIds": ["ledger_spend"]}))
    assert "₹" not in json.dumps(priced)


def test_item_gates(wave5g: Wave5G) -> None:
    fixture = load(PLAN)
    fixture["payload"].pop("domain")
    with pytest.raises(AdapterContractError):
        wave5g.run(fixture)
    direct = load(PLAN)
    names = {
        "context": direct["toolResults"]["context.read"],
        "ledger": direct["toolResults"]["ledger.read"],
        "observe": direct["toolResults"]["observe.read"],
        "credit": direct["toolResults"]["credit.estimate"],
        "model": {
            **direct["toolResults"]["llm.complete:frontier"],
            "data": {**direct["toolResults"]["llm.complete:frontier"]["data"], "text": json.dumps(frontier(direct))},
        },
    }
    result = OPERATIONS[(SKILL_ID, "PLAN_BOOST")]({**direct["payload"], "operation": "PLAN_BOOST", "toolResults": names})
    assert result["status"] in {"PARTIAL", "COMPLETE"} and result["sideEffects"] == []
    assert block_with_digests(SKILL_ID)["prerequisites"]["needs"] == ["CUSTOMER_PROFILING"]

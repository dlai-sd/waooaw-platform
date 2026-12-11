"""WC218 skill 5 (Facebook Page management): the four operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §10 of Skill 5 (SK-5-R001 to SK-5-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R203 to WC218-R217
# Constitutional basis: C-041, C-049, C-058, C-061, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave5g_replay import SKILL_IDS, Wave5G, block_with_digests, build_wave5g, codes, kinds, load, schema_path, walk

from digital_marketing import adapter
from digital_marketing.operation import create_platform_drafts
from digital_marketing.owner_message import find_owner_prose, item, validate_owner_message
from digital_marketing.skill_facebook import NEVER_BUILT, OPERATION_NAMES, OPERATIONS, SKILL_ID
from digital_marketing.skill_manifest import UnknownSkillError
from digital_marketing.skill_wave5g_common import digest_of
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

DAY1 = "skill-5-day-1-page-check.json"
DAY3 = "skill-5-day-3-first-post.json"
NO_DATE = "skill-5-week-3-event-no-date.json"
CROSS = "skill-5-cross-post.json"
OPS = {
    "CHECK_FACEBOOK_PAGE": {"context.read"},
    "PROPOSE_FACEBOOK_POSTS": {"context.read", "ledger.read", "llm.complete", "policy.check", "credit.estimate"},
    "PROPOSE_FACEBOOK_EVENT": {"context.read", "ledger.read", "llm.complete", "policy.check", "credit.estimate"},
    "REVIEW_PAGE_RESULTS": {"ledger.read", "context.read", "llm.complete", "credit.estimate"},
}
ALLOW = {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "2026-12-09.1"}}
PHOTO = {"assetId": "ast_9", "digest": "sha256:" + "cd" * 32, "origin": "OWNER_UPLOAD"}
LEDGER = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2026-11-09", "metric": "posts_made", "value": 2},
            {"id": "ledger_r2", "provenance": "OBSERVED", "observedAt": "2026-11-30", "metric": "posts_made", "value": 4},
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-11-30"}],
    },
}


@pytest.fixture
def wave5g(monkeypatch: pytest.MonkeyPatch) -> Wave5G:
    return build_wave5g(monkeypatch)


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def contents(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]


def fact(ident: str, key: str, value: Any, provenance: str = "OWNER_SAID") -> dict[str, Any]:
    return {"id": ident, "key": key, "value": value, "provenance": provenance, "observedAt": "2026-12-09"}


def event() -> dict[str, Any]:
    fixture = load(NO_DATE)
    data = fixture["toolResults"]["context.read"]["data"]
    data["facts"] = [
        fact("fact_date", "event_date", "Saturday 14 March"),
        fact("fact_place", "event_place", "Studio on MG Road"),
        fact("fact_weekly", "weekly_enquiry_count", 3),
    ]
    data["brand"] = [fact("brand_ban", "banned_word", "cheap")]
    fixture["payload"]["calendar"] = {
        "layerRef": "domain_beauty_artist@1",
        "asOf": "2026-12-01",
        "entries": [{"id": "season_wedding", "name": "Wedding season"}],
    }
    fixture["toolResults"].update(
        {
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "policy.check": ALLOW,
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "event": {
                            "title": "Bridal trial day",
                            "description": "Come and see the bridal looks on 14 March.",
                            "evidenceIds": ["fact_date", "fact_place", "season_wedding"],
                        },
                        "prediction": {
                            "metric": "enquiries_from_page_per_month",
                            "low": 1,
                            "high": 4,
                            "unit": "enquiries",
                            "confidence": "low",
                            "horizonDays": 28,
                            "basisIds": ["fact_weekly"],
                        },
                    },
                },
            },
        }
    )
    return fixture


def review() -> dict[str, Any]:
    fixture = load(DAY3)
    fixture["operation"] = "REVIEW_PAGE_RESULTS"
    fixture["payload"].pop("calendarItems")
    fixture["toolResults"].update(
        {
            "ledger.read": LEDGER,
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "finding": {
                            "title": "Weekly posts held",
                            "body": "A post went out each week.",
                            "evidenceIds": ["ledger_r1", "ledger_r2"],
                        },
                        "lessons": [
                            {
                                "text": "Weekly posts held.",
                                "hypothesis": "A weekly post keeps the Page current.",
                                "outcome": "Held.",
                                "reconciliationId": "recon_1",
                            }
                        ],
                    },
                },
            },
        }
    )
    return fixture


def denied(wave5g: Wave5G, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5g.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def everything() -> list[dict[str, Any]]:
    return [load(DAY1), load(DAY3), load(NO_DATE), event(), review(), load(CROSS)]


def test_operations_declared(wave5g: Wave5G) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == set(OPERATION_NAMES) == set(OPS)
    for operation, tools in OPS.items():
        declared = wave5g.declarations.tools_for(SKILL_ID, "1.0.0", operation)
        assert set(declared) == tools
        builder = ToolRequestBuilder(wave5g.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.estimate", "media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    for fixture in everything():
        wave5g.run(fixture)
        assert set(wave5g.tools()) <= OPS[fixture["operation"]]
    assert adapter.OPERATIONS[(SKILL_ID, "CREATE_DRAFTS")] is create_platform_drafts


def test_unavailable_sources_say_nei(wave5g: Wave5G) -> None:
    named = [{"source": source, "target": {"page": "x"}, "question": "reach"} for source in NEVER_BUILT]
    for fixture in (load(DAY1), load(DAY3), review()):
        output = wave5g.run(fixture, observations=named)
        assert "observe.read" not in wave5g.tools()
        listed = {
            entry["params"]["source"]
            for entry in output["ownerMessage"]["unknown"]
            if entry["code"] == "source.not_observable_yet"
        }
        assert listed == set(NEVER_BUILT)
        assert {
            entry["params"]["gate"] for entry in output["ownerMessage"]["unknown"] if entry["code"] == "source.not_observable_yet"
        } == {
            "unverified",
            "meta_step_pending",
        }
        assert not [key for key, _ in walk(output) if key in {"score", "completeness", "reach"}]
    output = wave5g.run(load(DAY1))
    assert {"nei.page_fields", "nei.page_reach", "nei.page_messages"} <= set(codes(output, "unknown"))
    assert "page_unreadable" in output["limitations"]


def test_evidence_rule(wave5g: Wave5G) -> None:
    fixture = load(DAY1)
    output = wave5g.run(fixture)
    finding = output["proposals"][0]["payload"]
    assert (
        finding["state"] == "PAGE_GAPS"
        and finding["missing"] == []
        and finding["notRead"] == list(("page_hours", "page_services", "page_call_button", "page_message_button"))
    )
    facts = fixture["toolResults"]["context.read"]["data"]["facts"]
    facts.extend(
        [
            fact("fact_hours", "page_hours", "yes"),
            fact("fact_services", "page_services", "No"),
            fact("fact_call", "page_call_button", False),
        ]
    )
    facts.append(fact("fact_msg", "page_message_button", "no", provenance="OBSERVED"))
    finding = wave5g.run(fixture)["proposals"][0]["payload"]
    assert [entry["field"] for entry in finding["missing"]] == ["page_services", "page_call_button"]
    assert finding["notRead"] == ["page_message_button"] and all(
        entry["evidence"][0]["provenance"] == "OWNER_SAID" for entry in finding["missing"]
    )
    Draft202012Validator(json.loads(schema_path("SOCIAL_FINDING").read_text(encoding="utf-8"))).validate(finding)
    post = wave5g.run(load(DAY3))
    assert all(ref["id"] and ref["provenance"] and ref["observedAt"] for ref in contents(post)[0]["payload"]["evidence"])
    assert all(entry["evidenceRefs"] for entry in post["ownerMessage"]["observed"])
    thin = load(DAY3)
    model_json(thin)["posts"][0]["evidenceIds"] = ["fact_nobody_said"]
    output = wave5g.run(thin)
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "THIN_EVIDENCE"
    assert "nei.not_enough_information" in codes(output, "unknown")


def test_rendering_shape_and_executor_wait(wave5g: Wave5G) -> None:
    output = wave5g.run(load(DAY3))
    payload = contents(output)[0]["payload"]
    Draft202012Validator(json.loads(schema_path("SOCIAL_POST_CONTENT").read_text(encoding="utf-8"))).validate(payload)
    assert (
        payload["rendering"]["mediaKind"] == "NONE" and payload["rendering"]["assetRefs"] == [] and payload["executable"] is True
    )
    assert payload["needs"] is None and payload["contentType"] == "POST" and output["sideEffects"] == []
    assert "capability_unknown" in output["limitations"] and payload["rendering"]["capabilityProfileVersion"] is None
    with_asset = load(DAY3)
    with_asset["payload"]["assets"] = [dict(PHOTO)]
    model_json(with_asset)["posts"][0]["altText"] = "A bride with a soft glam look"
    payload = contents(wave5g.run(with_asset))[0]["payload"]
    assert (
        payload["executable"] is False
        and payload["needs"] == "facebook media executor"
        and "executor_not_built" in payload["limitations"]
    )
    assert payload["rendering"]["mediaKind"] == "IMAGE" and payload["rendering"]["assetRefs"] == [
        {"assetId": "ast_9", "digest": PHOTO["digest"]}
    ]
    assert not {"media.estimate", "media.render"} & set(wave5g.tools())
    without_alt = copy.deepcopy(with_asset)
    model_json(without_alt)["posts"][0].pop("altText")
    assert {"code": "alt_text_missing"} in wave5g.run(without_alt)["withheld"]
    generated = copy.deepcopy(with_asset)
    generated["payload"]["assets"][0]["origin"] = "PLATFORM_GENERATED"
    assert {"code": "label_plan_missing"} in wave5g.run(generated)["withheld"]
    generated["toolResults"]["policy.check"] = {
        "status": "OK",
        "data": {**ALLOW["data"], "labelPlan": {"visible": True, "metadata": "EMBEDDED"}},
    }
    assert contents(wave5g.run(generated))[0]["payload"]["rendering"]["disclosure"] == {
        "aiGenerated": True,
        "labelPlan": {"visible": True, "metadata": "EMBEDDED"},
    }
    posted = wave5g.run(event())
    proposal = contents(posted)[0]
    Draft202012Validator(json.loads(schema_path("SOCIAL_POST_CONTENT").read_text(encoding="utf-8"))).validate(proposal["payload"])
    assert proposal["payload"]["contentType"] == "FACEBOOK_EVENT" and proposal["payload"]["needs"] == "event executor"
    assert proposal["payload"]["executable"] is False and proposal["payload"]["details"] == {
        "date": "Saturday 14 March",
        "place": "Studio on MG Road",
        "provenance": "OWNER_SAID",
    }
    assert "Saturday 14 March, Studio on MG Road" in proposal["body"] and kinds(posted) == ["PREDICTION", "CONTENT"]


def test_capability_profile_is_optional_and_applied(wave5g: Wave5G) -> None:
    profile = {
        "channel": "FACEBOOK",
        "version": "fb-rules-1",
        "fetchedAt": "2026-12-10",
        "expiresAt": "2027-03-10",
        "caption": 40,
        "hashtags": 2,
        "mentions": 5,
        "carousel": 4,
        "collaborators": 0 + 1,
        "altText": 100,
    }
    fixture = load(DAY3)
    output = wave5g.run(fixture, capabilityProfile=profile)
    assert {"code": "too_long"} in output["withheld"] and contents(output) == []
    profile["caption"] = 500
    kept = contents(wave5g.run(fixture, capabilityProfile=profile))[0]["payload"]
    assert kept["rendering"]["capabilityProfileVersion"] == "fb-rules-1"
    assert denied(wave5g, fixture, capabilityProfile={**profile, "expiresAt": "2026-01-01"}) == "CAPABILITY_STALE"
    for change, code in (
        ({"hashtags": ["#a1", "#b2", "#c3"]}, "tags_invalid"),
        ({"text": ""}, "item_invalid"),
        ({"itemKey": "other"}, "item_invalid"),
    ):
        changed = load(DAY3)
        model_json(changed)["posts"][0].update(change)
        assert {"code": code} in wave5g.run(changed, capabilityProfile=profile)["withheld"]


def test_prompt_layers_pinned(wave5g: Wave5G) -> None:
    fixture = load(DAY3)
    wave5g.run(fixture)
    model = next(request for request in wave5g.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_facebook_page@1"}
    assert model["args"]["tier"] == "mid"
    assert denied(wave5g, fixture, promptLayers={"L4": "skill_facebook_page"}) == "prompt_version_unknown"
    assert denied(wave5g, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave5g, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    fixture["toolResults"]["llm.complete"]["data"].update({"modelUsed": "small-1", "fallbackFrom": "mid-1"})
    payload = contents(wave5g.run(fixture))[0]["payload"]
    assert payload["modelUsed"] == "small-1" and payload["fallbackFrom"] == "mid-1"


def test_prediction_before_content(wave5g: Wave5G) -> None:
    output = wave5g.run(load(DAY3))
    assert kinds(output) == ["PREDICTION", "CONTENT"]
    payload = output["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["confidence"], payload["horizonDays"]) == (2, 5, "low", 28)
    for refused in ({"low": 5, "high": 5}, {"basisIds": []}, {"basisIds": ["fact_nobody_said"]}):
        fixture = load(DAY3)
        model_json(fixture)["prediction"].update(refused)
        output = wave5g.run(fixture)
        assert "PREDICTION" not in kinds(output) and {"code": "prediction_refused"} in output["withheld"]
    fixture = load(DAY3)
    fixture["toolResults"]["context.read"]["data"]["facts"].pop(1)
    output = wave5g.run(fixture)
    assert "PREDICTION" not in kinds(output)
    assert {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in output["ownerMessage"]["unknown"]


def test_thin_ledger_says_not_enough_data(wave5g: Wave5G) -> None:
    fixture = review()
    fixture["toolResults"]["ledger.read"] = {"status": "OK", "data": {"status": "not_enough_data"}}
    output = wave5g.run(fixture)
    assert wave5g.steps[0][0]["tool"] == "ledger.read" and "llm.complete" not in wave5g.tools()
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and "nei.no_improvement_claimed" in codes(output, "unknown")
    data = wave5g.run(review())
    assert wave5g.steps[0][0]["tool"] == "ledger.read" and set(kinds(data)) == {"FINDING", "LESSON"}
    assert {"nei.page_reach", "nei.event_responses"} <= set(codes(data, "unknown"))
    assert data["ownerMessage"]["ask"] is None
    asked = review()
    asked["toolResults"]["context.read"]["data"]["facts"] = []
    assert wave5g.run(asked)["ownerMessage"]["ask"] == item("ask.weekly_enquiry_count")


def test_owner_message_closed_structure(wave5g: Wave5G) -> None:
    for fixture in everything():
        output = wave5g.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message and find_owner_prose(output) == []
        assert message["nextStep"] is not None and (message["ask"] is None or isinstance(message["ask"], dict))
        assert (
            any(entry["code"].startswith(("nei.", "source.", "not_ready.", "limit.")) for entry in message["unknown"])
            or output["status"] == "NEEDS_INPUT"
        )
    with pytest.raises(AdapterContractError) as error:
        wave5g.guard(Wave5G.envelope(SKILL_ID), {**output, "note": "Here is a free sentence of owner prose."})
    assert error.value.code == "ADAPTER_OWNER_PROSE_REFUSED"
    check = wave5g.run(load(DAY1))
    assert codes(check, "ask") == ["ask.page_hours"]
    fixture = load(DAY1)
    fixture["toolResults"]["context.read"]["data"]["facts"] = [
        fact(f"f{n}", key, "yes") for n, key in enumerate(("page_hours", "page_services"))
    ]
    assert codes(wave5g.run(fixture), "ask") == ["ask.page_call_button"]
    fixture["toolResults"]["context.read"]["data"]["facts"] += [
        fact("f3", "page_call_button", "yes"),
        fact("f4", "page_message_button", "yes"),
    ]
    complete = wave5g.run(fixture)
    assert complete["ownerMessage"]["ask"] is None and complete["status"] == "COMPLETE"


def test_exact_version_and_no_publish_path(wave5g: Wave5G) -> None:
    first = contents(wave5g.run(load(DAY3)))[0]["payload"]
    assert first["renderingDigest"] == digest_of(first["rendering"])
    fixture = load(DAY3)
    model_json(fixture)["posts"][0]["text"] = "Bridal trial slots are open this month. Message us to book yours!"
    second = contents(wave5g.run(fixture))[0]["payload"]
    assert second["renderingDigest"] != first["renderingDigest"] and second["rendering"]["text"].endswith("yours!")
    output = wave5g.run(load(DAY3))
    keys = {key.lower() for key, _ in walk(output)}
    assert not [
        key for key in keys if any(word in key for word in ("token", "secret", "credential", "password", "url", "publish"))
    ]
    assert "http" not in json.dumps(output) and set(wave5g.tools()) <= OPS["PROPOSE_FACEBOOK_POSTS"]
    leaked = load(DAY3)
    leaked["payload"]["calendarItems"][0]["title"] = "api_key=sk-abcdefabcdef123456"
    assert denied(wave5g, leaked) == "DMA_CREDENTIAL_REFUSED"


def test_event_without_date_asks(wave5g: Wave5G) -> None:
    output = wave5g.run(load(NO_DATE))
    assert output["status"] == "NEEDS_INPUT" and output["proposals"] == [] and codes(output, "ask") == ["ask.event_date"]
    assert wave5g.tools() == ["context.read", "ledger.read"] and "event_detail_missing" in output["limitations"]
    assert output["ownerMessage"]["nextStep"] == item("event.send_detail") and "invented" not in json.dumps(output)
    fixture = load(NO_DATE)
    fixture["toolResults"]["context.read"]["data"]["facts"] = [fact("fact_date", "event_date", "Saturday 14 March")]
    assert codes(wave5g.run(fixture), "ask") == ["ask.event_place"]
    fixture["toolResults"]["context.read"]["data"]["facts"] = [
        fact("fact_date", "event_date", "next week", provenance="OBSERVED")
    ]
    result = wave5g.run(fixture)
    assert result["status"] == "NEEDS_INPUT" and result["ownerMessage"]["ask"] is None
    invented = event()
    model_json(invented)["event"]["description"] = "Doors open at 10 and the first look is at 11."
    result = wave5g.run(invented)
    assert contents(result) == [] and {"code": "detail_invented"} in result["withheld"]
    for change, code in (
        ({"title": ""}, "item_invalid"),
        ({"description": "Cheap looks on offer."}, "brand_voice"),
        ({"evidenceIds": ["nope"]}, "evidence_missing"),
    ):
        broken = event()
        model_json(broken)["event"].update(change)
        assert {"code": code} in wave5g.run(broken)["withheld"]
    not_object = event()
    model_json(not_object)["event"] = "a sentence"
    assert {"code": "item_invalid"} in wave5g.run(not_object)["withheld"]


def test_claims_checked_fail_closed(wave5g: Wave5G) -> None:
    wave5g.run(load(DAY3))
    assert wave5g.tools().count("policy.check") == 1
    changes = {
        "status": "OK",
        "data": {
            "verdict": "ALLOW_WITH_CHANGES",
            "ruleSetVersion": "2026-12-09.1",
            "requiredChanges": [{"from": "slots are open", "to": "slots can be booked"}],
        },
    }
    fixture = load(DAY3)
    fixture["toolResults"]["policy.check"] = [changes, ALLOW]
    output = wave5g.run(fixture)
    assert contents(output)[0]["payload"]["rendering"]["text"].startswith("Bridal trial slots can be booked")
    assert contents(output)[0]["payload"]["counselStatus"] == "NOT_REVIEWED" and "counsel_not_reviewed" in output["limitations"]
    fixture["toolResults"]["policy.check"] = changes
    assert {"code": "policy_changes"} in wave5g.run(fixture)["withheld"]
    for unavailable in (
        {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER", "code": "policy_service_unavailable"}},
        {"status": "FAILED", "errorCode": "policy_service_unavailable", "data": {}},
    ):
        fixture["toolResults"]["policy.check"] = unavailable
        output = wave5g.run(fixture)
        assert contents(output) == [] and output["proposals"][-1]["payload"]["state"] == "POLICY_UNAVAILABLE"
        assert "policy_unavailable" in output["limitations"]
    for verdict in ("HOLD_FOR_OWNER", "BLOCK"):
        fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict, "ruleSetVersion": "x"}}
        assert contents(wave5g.run(fixture)) == []
    for text, code in (
        ("The best bridal trial in town.", "claim_banned"),
        ("A cheap bridal trial.", "brand_voice"),
        ("We will like every comment you leave.", "like_promised"),
    ):
        flagged = load(DAY3)
        model_json(flagged)["posts"][0]["text"] = text
        assert {"code": code} in wave5g.run(flagged)["withheld"]


def test_cross_post_is_its_own_proposal(wave5g: Wave5G) -> None:
    fixture = load(CROSS)
    output = wave5g.run(fixture)
    proposal = contents(output)[0]
    assert proposal["platformId"] == "FACEBOOK" and proposal["payload"]["itemScope"] == "THIS_ITEM"
    assert proposal["payload"]["ownerActs"] == ["APPROVAL", "SCOPE_CONFIRMATION"] and proposal["payload"]["rendering"]["text"]
    dumped = json.dumps(output)
    assert "appr_ig_77" not in dumped and "5b1d5b1d" not in dumped and "approv" not in {key.lower() for key, _ in walk(output)}
    instagram_text = "Bridal trial slots are open this month in Pune."
    assert instagram_text not in dumped
    plain = load(DAY3)
    other = wave5g.run(plain)
    assert contents(other)[0]["proposalKey"] != proposal["proposalKey"]
    assert len({entry["proposalKey"] for entry in [*contents(output), *contents(other)]}) == 2


def test_gate_refusal(wave5g: Wave5G) -> None:
    for operation in ("PROPOSE_FACEBOOK_POSTS", "PROPOSE_FACEBOOK_EVENT"):
        fixture = event() if operation == "PROPOSE_FACEBOOK_EVENT" else load(DAY3)
        connections = fixture["toolResults"]["context.read"]["data"]["connections"]
        base = copy.deepcopy(connections[0])
        for change, reason in (
            ({"scopes": ["pages_read_engagement"]}, "facebook_scope_missing"),
            ({"health": "REVOKED"}, "connection_revoked"),
            ({"health": "NEEDS_REPAIR"}, "connection_needs_repair"),
            ({"status": "DISCONNECTED"}, "connection_needs_repair"),
            ({"scopes": "pages_manage_posts"}, "facebook_scope_missing"),
        ):
            fixture["toolResults"]["context.read"]["data"]["connections"] = [{**base, **change}]
            output = wave5g.run(fixture)
            assert output["status"] == "NOT_READY" and output["reason"] == reason and output["proposals"] == []
            assert wave5g.tools() == ["context.read", "ledger.read"]
        fixture["toolResults"]["context.read"]["data"]["connections"] = [{**base, "connector": "instagram"}]
        output = wave5g.run(fixture)
        assert output["reason"] == "facebook_not_connected" and output["ownerMessage"]["nextStep"] == item(
            "connect.on_provider_screen"
        )
        missing = next(entry for entry in output["ownerMessage"]["unknown"] if entry["code"] == "not_ready.reason")
        assert missing["params"] == {"reason": "facebook_not_connected", "missing": "facebook_connection"}
    check = load(DAY1)
    check["toolResults"]["context.read"]["data"]["connections"][0]["scopes"] = []
    output = wave5g.run(check)
    assert output["status"] == "NOT_READY" and output["proposals"][0]["payload"]["state"] == "READINESS"
    assert output["proposals"][0]["payload"]["missing"] == ["pages_manage_posts"]


def test_day_3_first_post_replay(wave5g: Wave5G) -> None:
    output = wave5g.run(load(DAY3))
    assert kinds(output) == ["PREDICTION", "CONTENT"] and output["status"] == "COMPLETE" and output["sideEffects"] == []
    assert contents(output)[0]["payload"]["rendering"]["mediaKind"] == "NONE" and not [
        p for p in output["proposals"] if p.get("sideEffects")
    ]
    assert [step[0]["tool"] for step in wave5g.steps] == ["context.read", "credit.estimate", "policy.check"]
    assert contents(output)[0]["payload"]["policyVerdict"] == {"verdict": "ALLOW", "ruleSetVersion": "2026-12-09.1"}
    assert contents(output)[0]["payload"]["policyVerdictId"] == "pv_200"


def test_item_gates_and_costs(wave5g: Wave5G) -> None:
    for bad in (None, [], [{"key": "item_1"}]):
        assert denied(wave5g, load(DAY3), calendarItems=bad) in {"DMA_ITEMS_INVALID", "DMA_ITEM_UNAPPROVED"}
    assert denied(wave5g, load(DAY3), assets="asset") == "DMA_ASSET_INVALID"
    cost = load(DAY3)
    cost["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "DENY"}}
    assert wave5g.run(cost)["limitations"] == ["cost_not_cleared"]
    broken = load(DAY3)
    broken["toolResults"]["llm.complete"] = {"status": "FAILED", "errorCode": "model_unavailable", "data": {}}
    assert wave5g.run(broken)["limitations"] == ["model_unavailable"]
    for operation in ("PROPOSE_FACEBOOK_EVENT",):
        broken = event()
        broken["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "DENY"}}
        assert wave5g.run(broken)["limitations"] == ["cost_not_cleared"] and operation
    direct = load(DAY3)
    names = {
        "context": direct["toolResults"]["context.read"],
        "ledger": direct["toolResults"]["ledger.read"],
        "credit": direct["toolResults"]["credit.estimate"],
        "model": {
            **direct["toolResults"]["llm.complete"],
            "data": {**direct["toolResults"]["llm.complete"]["data"], "text": json.dumps(model_json(direct))},
        },
        "policy:d1": direct["toolResults"]["policy.check"],
    }
    result = OPERATIONS[(SKILL_ID, "PROPOSE_FACEBOOK_POSTS")]({**direct["payload"], "toolResults": names})
    assert [proposal["kind"] for proposal in result["proposals"]] == ["PREDICTION", "CONTENT"]


def test_channel_required_and_closed(wave5g: Wave5G) -> None:
    for fixture in everything():
        for channel in ("INSTAGRAM", "facebook", "", None, "FACEBOOK "):
            payload = {**copy.deepcopy(fixture["payload"]), "channel": channel}
            with pytest.raises(AdapterContractError) as error:
                wave5g.run_payload(fixture["skillId"], {**payload, "operation": fixture["operation"]}, fixture["toolResults"])
            assert str(error.value.__cause__) == "DMA_CHANNEL_INVALID"
        payload = copy.deepcopy(fixture["payload"])
        payload.pop("channel")
        with pytest.raises(AdapterContractError):
            wave5g.run_payload(fixture["skillId"], {**payload, "operation": fixture["operation"]}, fixture["toolResults"])
    assert {skill for skill, _ in OPERATIONS} == {SKILL_ID} and SKILL_ID == SKILL_IDS[0]
    block = block_with_digests(SKILL_ID)
    assert block["catalogueCodes"] == ["4", "5"] and not {
        operation for skill, operation in wave5g.operations if skill in {"4", "5"}
    }
    registry = wave5g.router._registry
    for label in ("4", "5", "content-v1/Skill 5"):
        with pytest.raises(UnknownSkillError):
            registry.block(label)
        assert wave5g.router.start(Wave5G.envelope(label), {"operation": "PROPOSE_FACEBOOK_POSTS"}) is None

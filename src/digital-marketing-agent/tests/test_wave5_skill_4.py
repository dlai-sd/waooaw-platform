"""WC218 skill 4 (Instagram content and publishing): the four operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §10 of Skill 4 (SK-4-R001 to SK-4-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R188 to WC218-R202
# Constitutional basis: C-041, C-049, C-058, C-061, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave5g_replay import Wave5G, build_wave5g, codes, kinds, load, schema_path, walk

from digital_marketing import adapter
from digital_marketing.operation import create_platform_drafts
from digital_marketing.owner_message import OwnerMessageInvalidError, find_owner_prose, item, validate_owner_message
from digital_marketing.skill_instagram import (
    NEVER_BUILT,
    OPERATION_NAMES,
    OPERATIONS,
    SKILL_ID,
    SOURCE,
)
from digital_marketing.skill_manifest import UnknownSkillError
from digital_marketing.skill_wave4f_common import checked_message
from digital_marketing.skill_wave5g_common import digest_of
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

DAY3 = "skill-4-day-3-first-post.json"
DAY1 = "skill-4-day-1-scope-missing.json"
REVOKED = "skill-4-revoked.json"
MONTH = "skill-4-month-1-thin.json"
OPS = {
    "CHECK_INSTAGRAM_ACCOUNT": {"context.read"},
    "PROPOSE_INSTAGRAM_POSTS": {
        "context.read",
        "ledger.read",
        "llm.complete",
        "media.estimate",
        "media.render",
        "policy.check",
        "credit.estimate",
    },
    "PROPOSE_INSTAGRAM_REEL": {"context.read", "ledger.read", "llm.complete", "policy.check", "credit.estimate"},
    "REVIEW_INSTAGRAM_RESULTS": {"ledger.read", "context.read", "observe.read", "llm.complete", "credit.estimate"},
}
ALLOW = {
    "status": "OK",
    "data": {
        "verdict": "ALLOW",
        "ruleSetVersion": "2026-12-09.1",
        "verdictId": "pv_100",
        "labelPlan": {"visible": False, "metadata": "EMBEDDED"},
    },
}
VIDEO = {"assetId": "vid_7", "digest": "sha256:" + "ab" * 32, "origin": "OWNER_UPLOAD"}
PHOTO = {"assetId": "ast_9", "digest": "sha256:" + "cd" * 32, "origin": "OWNER_UPLOAD"}
LEDGER = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2026-11-09", "metric": "posts_made", "value": 4},
            {"id": "ledger_r2", "provenance": "OBSERVED", "observedAt": "2026-11-30", "metric": "posts_made", "value": 6},
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-11-30"}],
    },
}
OBSERVED = {
    "status": "OK",
    "data": {
        "status": "ok",
        "observationId": "obs_4c2f",
        "observedAt": "2026-12-09T09:10:00Z",
        "relationshipId": "rel_demo_1",
        "facts": [
            {"key": "posts_last_90d", "value": 11, "evidence": "instagram:media#posts_last_90d"},
            {"key": "days_since_last_post", "value": 4, "evidence": "instagram:media#days_since"},
        ],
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


def day3() -> dict[str, Any]:
    return load(DAY3)


def reel() -> dict[str, Any]:
    fixture = day3()
    fixture["operation"] = "PROPOSE_INSTAGRAM_REEL"
    fixture["payload"]["videoAsset"] = dict(VIDEO)
    fixture["payload"].pop("pictureBrief")
    model_json(fixture)["posts"][0].update(
        {"hook": "Your trial look in thirty seconds", "caption": "Bridal trial slots are open."}
    )
    return fixture


def review_with_data() -> dict[str, Any]:
    fixture = load(MONTH)
    fixture["toolResults"].update(
        {
            "ledger.read": LEDGER,
            "observe.read": OBSERVED,
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "finding": {
                            "title": "Posting rhythm held",
                            "body": "Posts went out each week.",
                            "evidenceIds": ["ledger_r1", "ledger_r2"],
                        },
                        "lessons": [
                            {
                                "text": "Weekly posts held.",
                                "hypothesis": "A weekly post keeps the rhythm.",
                                "outcome": "Rhythm held.",
                                "reconciliationId": "recon_1",
                            }
                        ],
                        "experiment": {
                            "title": "Test one hook line",
                            "body": "Try the same hook line twice.",
                            "evidenceIds": ["ledger_r2"],
                        },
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
    return [load(DAY1), day3(), reel(), load(MONTH), review_with_data(), load(REVOKED)]


def test_operations_declared(wave5g: Wave5G) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == set(OPERATION_NAMES) == set(OPS)
    for operation, tools in OPS.items():
        declared = wave5g.declarations.tools_for(SKILL_ID, "1.0.0", operation)
        assert set(declared) == tools
        builder = ToolRequestBuilder(wave5g.declarations, SKILL_ID, "1.0.0", operation)
        assert "contact.read" not in declared
        with pytest.raises(ToolNotDeclaredError):
            builder("contact.read", {}, "read", "not declared", False, "x")
        if "media.render" not in declared:
            with pytest.raises(ToolNotDeclaredError):
                builder("media.render", {}, "media_image", "a second render kind", False, "x")
    for fixture in everything():
        wave5g.run(fixture)
        assert set(wave5g.tools()) <= OPS[fixture["operation"]]
    assert not {operation for operation in OPS if operation in {"O", "I", "E", "S", "A", "M", "OBSERVE", "INFER", "SUGGEST"}}
    assert adapter.OPERATIONS[(SKILL_ID, "CREATE_DRAFTS")] is create_platform_drafts


@pytest.mark.parametrize("status", ["scope_missing", "needs_connection"])
def test_unavailable_sources_say_nei(wave5g: Wave5G, status: str) -> None:
    fixture = load(MONTH)
    fixture["toolResults"]["observe.read"] = {"status": "OK", "data": {"status": status}}
    named = [{"source": source, "target": {"platform": "instagram"}, "question": "reach"} for source in NEVER_BUILT]
    output = wave5g.run(fixture, observations=[*named, SOURCE])
    requested = [request["args"]["source"] for request in wave5g.requests if request["tool"] == "observe.read"]
    assert requested == [SOURCE]
    assert {"nei.reach_saves_plays", "nei.comments", "nei.rhythm_unread"} <= set(codes(output, "unknown"))
    listed = [
        entry["params"]["source"] for entry in output["ownerMessage"]["unknown"] if entry["code"] == "source.not_observable_yet"
    ]
    assert len(listed) >= 3 and listed == list(NEVER_BUILT)[: len(listed)]
    assert "source_unavailable" in output["limitations"] and "reach_unreadable" in output["limitations"]
    assert not [key for key, _ in walk(output) if key in {"score", "reach", "saves", "plays"}]


def test_observe_waits_for_the_basic_scope(wave5g: Wave5G) -> None:
    fixture = load(MONTH)
    fixture["toolResults"]["context.read"]["data"]["connections"][0]["scopes"] = ["instagram_content_publish"]
    wave5g.run(fixture)
    assert "observe.read" not in wave5g.tools()
    fixture["toolResults"]["context.read"]["data"]["connections"] = []
    wave5g.run(fixture)
    assert "observe.read" not in wave5g.tools()


def test_evidence_rule(wave5g: Wave5G) -> None:
    output = wave5g.run(day3())
    post = contents(output)[0]["payload"]
    assert post["evidence"] and all(ref["id"] and ref["provenance"] and ref["observedAt"] for ref in post["evidence"])
    assert post["hashtagProvenance"] == "INFERRED" and "hashtags_inferred" in post["limitations"]
    for entry in output["ownerMessage"]["observed"]:
        assert entry["evidenceRefs"]
    fixture = day3()
    model_json(fixture)["posts"][0]["evidenceIds"] = ["fact_nobody_said"]
    output = wave5g.run(fixture)
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "THIN_EVIDENCE"
    assert {"code": "evidence_missing"} in output["withheld"]
    assert "nei.not_enough_information" in codes(output, "unknown")
    fixture = day3()
    model_json(fixture)["posts"][0]["evidenceIds"] = []
    assert contents(wave5g.run(fixture)) == []


def test_rendering_shape_and_empty_side_effects(wave5g: Wave5G) -> None:
    output = wave5g.run(day3())
    proposal = contents(output)[0]
    payload = proposal["payload"]
    Draft202012Validator(json.loads(schema_path("SOCIAL_POST_CONTENT").read_text(encoding="utf-8"))).validate(payload)
    rendering = payload["rendering"]
    assert rendering["assetRefs"] == [{"assetId": "ast_31", "digest": "sha256:" + "9f2c" * 16}]
    assert "http" not in json.dumps(rendering["assetRefs"]) and rendering["altText"] and rendering["mediaKind"] == "IMAGE"
    assert rendering["tags"] == {
        "hashtags": ["#BridalMakeup", "#PuneBride"],
        "location": "Pune",
        "collaborators": ["@studio_partner"],
        "productTags": [],
    }
    assert rendering["capabilityProfileVersion"] == "ig-rules-2026-12-10" and payload["state"] == "READY_FOR_REVIEW"
    assert output["sideEffects"] == [] and not proposal.get("sideEffects") and payload["executable"] is True
    with pytest.raises(AdapterContractError) as error:
        wave5g.guard(Wave5G.envelope(SKILL_ID), {**output, "proposals": [{**proposal, "sideEffects": ["post"]}]})
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_rendering_is_checked_against_the_rule_set(wave5g: Wave5G) -> None:
    fixture = day3()
    fixture["payload"]["capabilityProfile"]["expiresAt"] = "2026-12-01"
    assert denied(wave5g, fixture) == "CAPABILITY_STALE"
    fixture["payload"].pop("capabilityProfile")
    assert denied(wave5g, fixture) == "CAPABILITY_STALE"
    fixture = day3()
    fixture["payload"]["capabilityProfile"].pop("fetchedAt")
    assert denied(wave5g, fixture) == "CAPABILITY_STALE"
    fixture["payload"]["capabilityProfile"] = {**day3()["payload"]["capabilityProfile"], "channel": "FACEBOOK"}
    assert denied(wave5g, fixture) == "CAPABILITY_MISMATCH"
    fixture["payload"]["capabilityProfile"] = {**day3()["payload"]["capabilityProfile"], "caption": 0}
    assert denied(wave5g, fixture) == "CAPABILITY_MISMATCH"
    for change, code in (
        ({"hashtags": ["#One"] * 31}, "tags_invalid"),
        ({"hashtags": ["#One", "#one"]}, "tags_invalid"),
        ({"hashtags": ["Plain"]}, "tags_invalid"),
        ({"caption": "x" * 2201}, "too_long"),
        ({"caption": "Meet @a @b @c @d"}, "tags_invalid"),
        ({"collaborators": ["@a1", "@a2", "@a3", "@a4"]}, "collaborator_unknown"),
        ({"collaborators": ["@somebody_else"]}, "collaborator_unknown"),
        ({"altText": None}, "alt_text_missing"),
        ({"altText": "x" * 1001}, "alt_text_missing"),
        ({"caption": ""}, "item_invalid"),
        ({"itemKey": "item_9"}, "item_invalid"),
    ):
        fixture = day3()
        fixture["payload"]["capabilityProfile"]["mentions"] = 3
        model_json(fixture)["posts"][0].update(change)
        output = wave5g.run(fixture)
        assert contents(output) == [] and {"code": code} in output["withheld"], change
    fixture = day3()
    model_json(fixture)["posts"][0]["language"] = "hi-IN"
    assert {"code": "language_mismatch"} in wave5g.run(fixture)["withheld"]
    for text, code in (
        ("A cheap bridal trial.", "brand_voice"),
        ("The best bridal trial in Pune.", "claim_banned"),
        ("A trial for 50% less.", "figure_not_owner"),
        ("See the before and after.", "before_after_withheld"),
        ("Booked through act_123456789 today.", "account_named"),
        ("Ask rel_someone_else about it.", "other_relationship"),
    ):
        fixture = day3()
        model_json(fixture)["posts"][0]["caption"] = text
        assert {"code": code} in wave5g.run(fixture)["withheld"], text


def test_prompt_layers_pinned(wave5g: Wave5G) -> None:
    fixture = day3()
    output = wave5g.run(fixture)
    model = next(request for request in wave5g.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_instagram_publishing@1"}
    assert model["args"]["tier"] == "mid" and model["args"]["contextRefs"] == ["obs_4c2f"]
    assert denied(wave5g, fixture, promptLayers={"L4": "skill_instagram_publishing"}) == "prompt_version_unknown"
    assert denied(wave5g, fixture, promptLayers={"L3": "domain_beauty_artist@x"}) == "prompt_version_unknown"
    assert denied(wave5g, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave5g, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave5g, fixture, promptLayers="skill_instagram_publishing@1") == "prompt_version_unknown"
    fixture["toolResults"]["llm.complete"]["data"]["modelUsed"] = "small-1"
    fixture["toolResults"]["llm.complete"]["data"]["fallbackFrom"] = "mid-1"
    payload = contents(wave5g.run(fixture))[0]["payload"]
    assert payload["modelUsed"] == "small-1" and payload["fallbackFrom"] == "mid-1" and output["sideEffects"] == []


def test_prediction_before_content(wave5g: Wave5G) -> None:
    output = wave5g.run(day3())
    assert kinds(output) == ["PREDICTION", "CONTENT"]
    payload = output["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["confidence"], payload["horizonDays"]) == (4, 8, "low", 28)
    assert payload["basis"] == ["fact_weekly"] and payload["skillId"] == SKILL_ID
    Draft202012Validator(json.loads(schema_path("PREDICTION_RANGE").read_text(encoding="utf-8"))).validate(payload)
    for refused in (
        {"low": 6, "high": 6},
        {"basisIds": []},
        {"basisIds": ["fact_nobody_said"]},
        {"confidence": "certain"},
        {"unit": "rupees"},
    ):
        fixture = day3()
        model_json(fixture)["prediction"].update(refused)
        output = wave5g.run(fixture)
        assert "PREDICTION" not in kinds(output) and {"code": "prediction_refused"} in output["withheld"], refused
    fixture = day3()
    fixture["toolResults"]["context.read"]["data"]["facts"].pop(2)
    output = wave5g.run(fixture)
    assert "PREDICTION" not in kinds(output)
    assert {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in output["ownerMessage"]["unknown"]
    fixture = day3()
    model_json(fixture).pop("prediction")
    assert {"code": "nei.prediction", "params": {"reason": "prediction_nei"}} in wave5g.run(fixture)["ownerMessage"]["unknown"]


def test_month_1_thin_replay(wave5g: Wave5G) -> None:
    output = wave5g.run(load(MONTH))
    assert wave5g.steps[0][0]["tool"] == "ledger.read" and "llm.complete" not in wave5g.tools()
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and not [key for key, _ in walk(output) if key == "improvement"]
    assert {"nei.not_enough_data", "nei.no_improvement_claimed"} <= set(codes(output, "unknown"))
    assert output["ownerMessage"]["ask"] == item("ask.weekly_enquiry_count")


def test_review_with_data_reads_back(wave5g: Wave5G) -> None:
    output = wave5g.run(review_with_data())
    assert wave5g.steps[0][0]["tool"] == "ledger.read" and {"observe.read", "llm.complete"} <= set(wave5g.tools())
    assert set(kinds(output)) == {"FINDING", "LESSON"}
    assert {"code": "posts.read", "params": {"source": SOURCE, "count": 2}} == {
        key: value for key, value in output["ownerMessage"]["observed"][-1].items() if key != "evidenceRefs"
    }
    assert "nei.reach_saves_plays" in codes(output, "unknown")
    fixture = review_with_data()
    fixture["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "DENY"}}
    assert wave5g.run(fixture)["limitations"][0] == "cost_not_cleared"


def test_owner_message_closed_structure(wave5g: Wave5G) -> None:
    for fixture in everything():
        output = wave5g.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message
        assert message["nextStep"] is not None and (message["ask"] is None or isinstance(message["ask"], dict))
        assert find_owner_prose(output) == []
        if output["status"] == "NOT_READY":
            assert output["reason"]
    with pytest.raises(AdapterContractError) as error:
        wave5g.guard(Wave5G.envelope(SKILL_ID), {**output, "note": "Here is a free sentence of owner prose."})
    assert error.value.code == "ADAPTER_OWNER_PROSE_REFUSED"
    with pytest.raises(OwnerMessageInvalidError):
        validate_owner_message({**message, "ask": [item("ask.one_thing"), item("ask.another_thing")]})
    with pytest.raises(OwnerMessageInvalidError):
        checked_message({"account_type"}, ask=item("ask.account_type"), next_step=item("account.ready_for_posts"))
    fixture = load(DAY1)
    assert codes(wave5g.run(fixture), "ask") == ["ask.account_type"]
    fixture["toolResults"]["context.read"]["data"]["facts"].append(
        {"id": "fact_type", "key": "account_type", "value": "business", "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}
    )
    assert wave5g.run(fixture)["ownerMessage"]["ask"] is None
    assert wave5g.run(reel())["ownerMessage"]["ask"] is None


def test_exact_version_and_no_publish_path(wave5g: Wave5G) -> None:
    first = contents(wave5g.run(day3()))[0]["payload"]
    assert first["renderingDigest"] == digest_of(first["rendering"])
    fixture = day3()
    model_json(fixture)["posts"][0]["caption"] = "Bridal trial slots are open this month in Pune!"
    second = contents(wave5g.run(fixture))[0]["payload"]
    assert second["renderingDigest"] != first["renderingDigest"] and second["rendering"]["text"].endswith("Pune!")
    output = wave5g.run(day3())
    keys = {key.lower() for key, _ in walk(output)}
    assert not [
        key for key in keys if any(word in key for word in ("token", "secret", "credential", "password", "url", "publish"))
    ]
    assert "http" not in json.dumps(output) and set(wave5g.tools()) <= OPS["PROPOSE_INSTAGRAM_POSTS"]
    assert not [request for request in wave5g.requests if request["tool"] not in OPS["PROPOSE_INSTAGRAM_POSTS"]]
    leaked = day3()
    leaked["payload"]["pageToken"] = "abcdefgh12345"
    assert denied(wave5g, leaked) == "DMA_CREDENTIAL_REFUSED"
    leaked = day3()
    leaked["payload"]["calendarItems"][0]["title"] = "api_key=sk-abcdefabcdef123456"
    assert denied(wave5g, leaked) == "DMA_CREDENTIAL_REFUSED"


def test_ai_label_passed_on(wave5g: Wave5G) -> None:
    output = wave5g.run(day3())
    disclosure = contents(output)[0]["payload"]["rendering"]["disclosure"]
    assert disclosure == {"aiGenerated": True, "labelPlan": {"visible": False, "metadata": "EMBEDDED"}}
    check = next(request for request in wave5g.requests if request["tool"] == "policy.check")
    assert check["args"]["context"] == {"checks": "claims.domain,ai.label", "aiGenerated": True}
    fixture = day3()
    fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "2026-12-09.1"}}
    output = wave5g.run(fixture)
    assert contents(output) == [] and {"code": "label_plan_missing"} in output["withheld"]
    assert output["proposals"][0]["payload"]["state"] == "WITHHELD"
    uploaded = day3()
    uploaded["payload"].pop("pictureBrief")
    uploaded["payload"]["assets"] = [dict(PHOTO)]
    uploaded["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "2026-12-09.1"}}
    output = wave5g.run(uploaded)
    assert contents(output)[0]["payload"]["rendering"]["disclosure"] == {"aiGenerated": False, "labelPlan": None}
    assert "media.render" not in wave5g.tools()
    generated = day3()
    generated["payload"].pop("pictureBrief")
    generated["payload"]["assets"] = [{**PHOTO, "origin": "PLATFORM_GENERATED"}]
    assert contents(wave5g.run(generated))[0]["payload"]["rendering"]["disclosure"]["aiGenerated"] is True


def test_hints_only_and_cap_respected(wave5g: Wave5G) -> None:
    fixture = day3()
    second = {**fixture["payload"]["calendarItems"][0], "key": "item_2", "title": "Bridal offer"}
    fixture["payload"]["calendarItems"].append(second)
    model_json(fixture)["posts"].append(
        {**model_json(fixture)["posts"][0], "itemKey": "item_2", "caption": "Offer slots are open."}
    )
    output = wave5g.run(fixture)
    assert len(contents(output)) == 1 and {"code": "cap_reached"} in output["withheld"]
    model = next(request for request in wave5g.requests if request["tool"] == "llm.complete")
    assert "item_1" in model["args"]["input"]["text"] and "item_2" not in model["args"]["input"]["text"]
    assert contents(output)[0]["payload"]["schedule"] == {
        "preferredAt": "2026-12-12T09:00:00+05:30",
        "latestAcceptableAt": "2026-12-12T20:00:00+05:30",
        "hint": True,
    }
    assert "SLOT" not in kinds(output) and not [key for key, _ in walk(output) if key.lower() == "slot"]
    assert len(contents(wave5g.run(fixture, dailyCap=2))) == 2
    assert denied(wave5g, fixture, dailyCap=0) == "DMA_DAILY_CAP_INVALID"
    assert denied(wave5g, fixture, dailyCap=True) == "DMA_DAILY_CAP_INVALID"
    other_day = copy.deepcopy(fixture)
    other_day["payload"]["calendarItems"][1]["preferredAt"] = "2026-12-13T09:00:00+05:30"
    other_day["payload"]["calendarItems"][1]["latestAcceptableAt"] = "2026-12-13T20:00:00+05:30"
    assert len(contents(wave5g.run(other_day))) == 2
    no_hint = day3()
    no_hint["payload"]["calendarItems"][0]["latestAcceptableAt"] = "2026-12-12T08:00:00+05:30"
    assert contents(wave5g.run(no_hint))[0]["payload"]["schedule"] is None


def test_no_like_promise(wave5g: Wave5G) -> None:
    for text in (
        "We will like every comment you leave.",
        "Our assistant likes your posts back.",
        "Enjoy auto-liking on every post.",
    ):
        fixture = day3()
        model_json(fixture)["posts"][0]["caption"] = text
        output = wave5g.run(fixture)
        assert contents(output) == [] and {"code": "like_promised"} in output["withheld"], text
    for fixture in everything():
        output = wave5g.run(fixture)
        message = json.dumps(output["ownerMessage"]).lower()
        assert "like" not in message and "liked" not in message
        assert not [proposal for proposal in output["proposals"] if proposal["kind"] == "LIKE"]


def test_day_1_scope_missing_replay(wave5g: Wave5G) -> None:
    output = wave5g.run(load(DAY1))
    assert output["status"] == "NOT_READY" and output["reason"] == "instagram_not_connected"
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "READINESS"
    assert output["proposals"][0]["payload"]["missing"] == ["instagram_connection"]
    message = output["ownerMessage"]
    assert message["nextStep"] == item("connect.on_provider_screen") and "nei.account_type" in codes(output, "unknown")
    assert "CONTENT" not in kinds(output) and wave5g.tools() == ["context.read"]
    scope = load(DAY1)
    scope["toolResults"]["context.read"]["data"]["connections"] = [
        {
            "id": "conn_ig",
            "connector": "instagram",
            "status": "CONNECTED",
            "health": "OK",
            "scopes": ["instagram_basic"],
            "provenance": "OBSERVED",
            "observedAt": "2026-12-09",
        }
    ]
    output = wave5g.run(scope)
    assert output["reason"] == "instagram_scope_missing" and output["proposals"][0]["payload"]["missing"] == [
        "instagram_content_publish"
    ]
    scope["toolResults"]["context.read"]["data"]["connections"][0].pop("health")
    assert wave5g.run(scope)["reason"] == "connection_needs_repair"
    scope["toolResults"]["context.read"]["data"]["connections"][0].update(
        {"health": "OK", "scopes": ["instagram_basic", "instagram_content_publish"]}
    )
    ready = wave5g.run(scope)
    assert ready["status"] == "COMPLETE" and ready["proposals"][0]["payload"]["missing"] == []
    assert ready["ownerMessage"]["nextStep"] == item("account.ready_for_posts")


@pytest.mark.parametrize("health", ["REVOKED", "NEEDS_REPAIR"])
def test_revoked_connection_proposes_nothing(wave5g: Wave5G, health: str) -> None:
    fixture = load(REVOKED)
    fixture["toolResults"]["context.read"]["data"]["connections"][0]["health"] = health
    output = wave5g.run(fixture)
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and "CONTENT" not in kinds(output)
    assert output["reason"] == ("connection_revoked" if health == "REVOKED" else "connection_needs_repair")
    assert wave5g.tools() == ["context.read", "ledger.read"]
    assert not {"llm.complete", "media.render", "media.estimate"} & set(wave5g.tools())
    absent = load(REVOKED)
    absent["toolResults"]["context.read"]["data"]["connections"] = []
    assert wave5g.run(absent)["reason"] == "instagram_not_connected"


def test_day_3_first_post_replay(wave5g: Wave5G) -> None:
    output = wave5g.run(day3())
    assert kinds(output) == ["PREDICTION", "CONTENT"] and output["status"] == "COMPLETE" and output["sideEffects"] == []
    assert "nei.reach_and_saves" in codes(output, "unknown") and "reach_unreadable" in output["limitations"]
    assert [step[0]["tool"] for step in wave5g.steps] == ["context.read", "credit.estimate", "policy.check", "media.render"]
    credit = next(request for request in wave5g.requests if request["tool"] == "credit.estimate")
    assert credit["args"]["items"] == [{"componentId": "model.mid", "units": 1}, {"componentId": "media.image", "units": 1}]
    render = next(request for request in wave5g.requests if request["tool"] == "media.render")
    assert render["args"]["kind"] == "image" and render["args"]["brief"]["artifactId"] == "6f1c2a9e-7d3b-4c58-9a41-2b8e5d0c7f13"
    assert output["proposals"][1]["payload"]["policyVerdict"] == {"verdict": "ALLOW", "ruleSetVersion": "2026-12-09.1"}
    assert output["proposals"][1]["payload"]["counselStatus"] == "NOT_REVIEWED"


def test_picture_ladder(wave5g: Wave5G) -> None:
    fixture = day3()
    fixture["toolResults"]["media.estimate"] = {"status": "OK", "data": {"decision": "DENY"}}
    output = wave5g.run(fixture)
    assert "media.render" not in wave5g.tools()
    assert contents(output)[0]["payload"]["state"] == "NEEDS_INPUT" and output["status"] == "NEEDS_INPUT"
    assert codes(output, "ask") == ["ask.photo"] and contents(output)[0]["payload"]["executable"] is False
    fixture = day3()
    fixture["toolResults"]["media.render"] = {"status": "OK", "data": {"state": "QUARANTINED", "assets": []}}
    output = wave5g.run(fixture)
    assert "media_not_ready" in output["limitations"] and contents(output)[0]["payload"]["state"] == "NEEDS_INPUT"
    fixture["toolResults"]["media.render"] = {"status": "FAILED", "errorCode": "vendor_not_enabled", "data": {}}
    assert "media_not_ready" in wave5g.run(fixture)["limitations"]
    for change in (
        {"artifactId": "nope"},
        {"digest": "abc"},
        {"rung": "huge"},
        {"aspect": "3:2"},
        {"rights": {"usesPersonLikeness": True}},
        {"theme": "<b>"},
        {"approvedSketchArtifactId": "bad"},
    ):
        assert denied(wave5g, day3(), pictureBrief={**day3()["payload"]["pictureBrief"], **change}) == "DMA_BRIEF_INVALID"
    assert denied(wave5g, day3(), pictureBrief="a brief") == "DMA_BRIEF_INVALID"
    likeness = {
        **day3()["payload"]["pictureBrief"],
        "rights": {"usesPersonLikeness": True, "likenessConsentId": "2f1c2a9e-7d3b-4c58-9a41-2b8e5d0c7f13"},
    }
    wave5g.run(day3(), pictureBrief=likeness)
    render = next(request for request in wave5g.requests if request["tool"] == "media.render")
    assert render["args"]["rights"]["likenessConsentId"] == "2f1c2a9e-7d3b-4c58-9a41-2b8e5d0c7f13"
    for bad in (
        [{"assetId": "x y", "digest": PHOTO["digest"], "origin": "OWNER_UPLOAD"}],
        [{**PHOTO, "origin": "OTHER"}],
        ["asset"],
        "asset",
    ):
        assert denied(wave5g, day3(), assets=bad) == "DMA_ASSET_INVALID"
    carousel = day3()
    carousel["payload"]["assets"] = [dict(PHOTO), {**PHOTO, "assetId": "ast_10", "url": "https://cdn.example/x.jpg"}]
    kept = contents(wave5g.run(carousel))[0]["payload"]["rendering"]
    assert kept["mediaKind"] == "CAROUSEL" and len(kept["assetRefs"]) == 3 and "cdn.example" not in json.dumps(kept)


def test_policy_rewrite_and_hold(wave5g: Wave5G) -> None:
    changes = {
        "status": "OK",
        "data": {
            "verdict": "ALLOW_WITH_CHANGES",
            "ruleSetVersion": "2026-12-09.1",
            "requiredChanges": [{"from": "slots are open", "to": "slots can be booked"}],
        },
    }
    fixture = day3()
    fixture["toolResults"]["policy.check"] = [changes, ALLOW]
    output = wave5g.run(fixture)
    assert contents(output)[0]["payload"]["rendering"]["text"] == "Bridal trial slots can be booked this month in Pune."
    assert wave5g.tools().count("policy.check") == 2
    fixture["toolResults"]["policy.check"] = [changes, changes]
    output = wave5g.run(fixture)
    assert contents(output) == [] and {"code": "policy_changes"} in output["withheld"]
    assert wave5g.tools().count("policy.check") == 2
    inapplicable = {**changes, "data": {**changes["data"], "requiredChanges": [{"from": "not in the text", "to": "anything"}]}}
    fixture["toolResults"]["policy.check"] = inapplicable
    assert {"code": "policy_changes"} in wave5g.run(fixture)["withheld"] and wave5g.tools().count("policy.check") == 1
    for verdict, code in (("HOLD_FOR_OWNER", "policy_held"), ("BLOCK", "policy_blocked")):
        fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict, "ruleSetVersion": "2026-12-09.1"}}
        assert {"code": code} in wave5g.run(fixture)["withheld"]
    for unavailable in (
        {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER", "code": "policy_service_unavailable"}},
        {"status": "FAILED", "errorCode": "policy_service_unavailable", "data": {}},
    ):
        fixture["toolResults"]["policy.check"] = unavailable
        output = wave5g.run(fixture)
        assert contents(output) == [] and output["proposals"][-1]["payload"]["state"] == "POLICY_UNAVAILABLE"
        assert "policy_unavailable" in output["limitations"] and "limit.policy_unavailable" in codes(output, "unknown")


def test_reel_needs_a_clip(wave5g: Wave5G) -> None:
    fixture = reel()
    fixture["payload"].pop("videoAsset")
    output = wave5g.run(fixture)
    proposal = contents(output)[0]
    assert (
        output["status"] == "NEEDS_INPUT"
        and proposal["payload"]["state"] == "NEEDS_INPUT"
        and proposal["payload"]["executable"] is False
    )
    assert proposal["payload"]["needs"] == "video asset" and codes(output, "ask") == ["ask.clip"]
    assert "media.render" not in wave5g.tools() and "media.estimate" not in wave5g.tools()
    ready = wave5g.run(reel())
    payload = contents(ready)[0]["payload"]
    assert (
        payload["state"] == "READY_FOR_REVIEW"
        and payload["rendering"]["mediaKind"] == "REEL"
        and payload["hook"] == "Your trial look in thirty seconds"
    )
    assert payload["rendering"]["assetRefs"] == [{"assetId": "vid_7", "digest": "sha256:" + "ab" * 32}]
    assert payload["rendering"]["disclosure"]["aiGenerated"] is False
    script = reel()
    script["payload"]["script"] = {"key": "script_1", "approvedAt": "2026-12-09"}
    model_json(script)["posts"][0]["evidenceIds"].append("script:script_1")
    assert contents(wave5g.run(script))[0]["payload"]["evidence"][-1]["id"] == "script:script_1"
    assert denied(wave5g, script, script={"key": "", "approvedAt": ""}) == "DMA_SCRIPT_INVALID"
    model_json(fixture)["posts"][0].pop("hook")
    assert {"code": "item_invalid"} in wave5g.run(fixture)["withheld"]
    two = reel()
    two["payload"]["calendarItems"].append({**two["payload"]["calendarItems"][0], "key": "item_2"})
    assert denied(wave5g, two) == "DMA_ITEMS_INVALID"
    generated = reel()
    generated["payload"]["videoAsset"]["origin"] = "PLATFORM_GENERATED"
    assert contents(wave5g.run(generated))[0]["payload"]["rendering"]["disclosure"]["labelPlan"] == {
        "visible": False,
        "metadata": "EMBEDDED",
    }


def test_item_gates(wave5g: Wave5G) -> None:
    for bad in (
        None,
        [],
        "item",
        [{"key": "item_1"}],
        [{"key": "a b", "title": "t", "approved": True, "approvedAt": "2026-12-09"}],
    ):
        assert denied(wave5g, day3(), calendarItems=bad) in {"DMA_ITEMS_INVALID", "DMA_ITEM_UNAPPROVED"}
    unapproved = day3()
    unapproved["payload"]["calendarItems"][0]["approved"] = False
    assert denied(wave5g, unapproved) == "DMA_ITEM_UNAPPROVED"
    twice = day3()
    twice["payload"]["calendarItems"].append(dict(twice["payload"]["calendarItems"][0]))
    assert denied(wave5g, twice) == "DMA_ITEMS_INVALID"
    missing_domain = day3()
    missing_domain["payload"]["domain"] = ""
    assert denied(wave5g, missing_domain) == "DMA_SOCIAL_DOMAIN_INVALID"
    cost = day3()
    cost["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "NEEDS_OWNER_YES"}}
    output = wave5g.run(cost)
    assert (
        output["limitations"] == ["cost_not_cleared"] and codes(output, "ask") == ["ask.approve_cost"] and contents(output) == []
    )
    broken = day3()
    broken["toolResults"]["llm.complete"] = {"status": "FAILED", "errorCode": "model_unavailable", "data": {}}
    assert wave5g.run(broken)["limitations"] == ["model_unavailable"]


def test_direct_form_runs_without_a_loop(wave5g: Wave5G) -> None:
    fixture = day3()
    names = {
        "context": fixture["toolResults"]["context.read"],
        "ledger": fixture["toolResults"]["ledger.read"],
        "credit": fixture["toolResults"]["credit.estimate"],
        "model": {
            **fixture["toolResults"]["llm.complete"],
            "data": {**fixture["toolResults"]["llm.complete"]["data"], "text": json.dumps(model_json(fixture))},
        },
        "media_estimate": fixture["toolResults"]["media.estimate"],
        "policy:d1": fixture["toolResults"]["policy.check"],
        "render": fixture["toolResults"]["media.render"],
    }
    payload = {**fixture["payload"], "toolResults": names}
    output = OPERATIONS[(SKILL_ID, "PROPOSE_INSTAGRAM_POSTS")](payload)
    assert [proposal["kind"] for proposal in output["proposals"]] == ["PREDICTION", "CONTENT"]
    check = OPERATIONS[(SKILL_ID, "CHECK_INSTAGRAM_ACCOUNT")](
        {**load(DAY1)["payload"], "toolResults": {"context": load(DAY1)["toolResults"]["context.read"]}}
    )
    assert check["status"] == "NOT_READY"


def test_channel_required_and_closed(wave5g: Wave5G) -> None:
    for fixture in everything():
        for channel in ("FACEBOOK", "instagram", "", None, 4, "INSTAGRAM "):
            payload = {**copy.deepcopy(fixture["payload"]), "channel": channel}
            with pytest.raises(AdapterContractError) as error:
                wave5g.run_payload(fixture["skillId"], {**payload, "operation": fixture["operation"]}, fixture["toolResults"])
            assert str(error.value.__cause__) == "DMA_CHANNEL_INVALID"
        payload = copy.deepcopy(fixture["payload"])
        payload.pop("channel")
        with pytest.raises(AdapterContractError):
            wave5g.run_payload(fixture["skillId"], {**payload, "operation": fixture["operation"]}, fixture["toolResults"])
    assert {skill for skill, _ in OPERATIONS} == {SKILL_ID}
    from wave5g_replay import SKILL_IDS, block_with_digests, load_fragment

    block = load_fragment(SKILL_IDS[0])["block"]
    assert block["catalogueCodes"] == ["4", "5"] and block["skillId"] == SKILL_ID
    assert not {operation for skill, operation in wave5g.operations if skill in {"4", "5"}}
    registry = wave5g.router._registry
    for label in ("4", "5", "content-v1/Skill 4", "content-v1/Skill 5"):
        with pytest.raises(UnknownSkillError):
            registry.block(label)
        assert wave5g.router.start(Wave5G.envelope(label), {"operation": "PROPOSE_INSTAGRAM_POSTS"}) is None
    declared = {proposal["payloadType"] for proposal in block_with_digests(SKILL_ID)["proposalTypes"]}
    assert {"PLATFORM_DRAFT", "SOCIAL_POST_CONTENT", "SOCIAL_FINDING", "PREDICTION_RANGE", "LEDGER_LESSON"} == declared

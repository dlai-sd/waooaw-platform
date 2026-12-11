"""WC218 skill 8 (video and visual content): the four operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §10 of Skill 8 (SK-8-R001 to SK-8-R016)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R142 to WC218-R157
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave6f_replay import FIXTURES, Wave6F, build_wave6f, codes, kinds, load, load_fragment, schema_path, strings, types, walk

from digital_marketing import skill_visual_content
from digital_marketing.owner_message import OwnerMessageInvalidError, find_owner_prose, item, validate_owner_message
from digital_marketing.skill_visual_content import OPERATIONS, SKILL_ID
from digital_marketing.skill_wave6f_common import checked
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

RENDER = "skill-8-v8-final-image-after-approved-preview.json"
BRIEF = "skill-8-v8-brief-after-approved-preview.json"
NO_PREVIEW = "skill-8-v8-final-no-preview.json"
CLIP = "skill-8-v8-clip-vendor-not-enabled.json"
LIKENESS = "skill-8-v8-likeness-consent-missing.json"
WEEK_2 = "skill-8-v8-week-2-no-view-duration.json"
OPERATION_NAMES = {"PROPOSE_MEDIA_BRIEF", "RENDER_APPROVED_ITEM", "PREPARE_ASSET_FOR_USE", "REVIEW_VISUAL_RESULTS"}
PHASES = {
    "PROPOSE_MEDIA_BRIEF": ["O", "I", "E", "S", "A"],
    "RENDER_APPROVED_ITEM": ["I", "E", "A"],
    "PREPARE_ASSET_FOR_USE": ["E", "A"],
    "REVIEW_VISUAL_RESULTS": ["O", "I", "E", "M"],
}
BLOCKERS = ("label_failed", "quarantined", "scan_blocked", "safety_unavailable")
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {
                "id": "ledger_pic_1",
                "provenance": "OBSERVED",
                "observedAt": "2026-12-05",
                "metric": "first_time_acceptance",
                "value": 55,
            }
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_pic_1", "provenance": "OBSERVED", "observedAt": "2026-12-08"}],
    },
}
ASSET = {
    "assetId": "asset_final_1",
    "digest": "d4" * 32,
    "kind": "image",
    "width": 1080,
    "height": 1350,
    "labelState": "applied",
}


@pytest.fixture
def wave6f(monkeypatch: pytest.MonkeyPatch) -> Wave6F:
    return build_wave6f(monkeypatch)


def use_fixture() -> dict[str, Any]:
    """The file-for-the-post operation: an approved handle, the kit and the model's words, all synthetic."""
    base = load(RENDER)
    return {
        "skillId": SKILL_ID,
        "operation": "PREPARE_ASSET_FOR_USE",
        "payload": {
            "language": "en-IN",
            "domain": "beauty artist",
            "asOf": "2026-12-10",
            "approved": base["payload"]["approved"],
            "asset": copy.deepcopy(ASSET),
            "targetSkill": "4",
            "aiLabelPlanned": True,
        },
        "toolResults": {
            "context.read": {
                "status": "OK",
                "data": {
                    "brand": base["toolResults"]["context.read"]["data"]["brand"],
                    "facts": [
                        {
                            "id": "fact_shop",
                            "key": "what_she_sells",
                            "value": "bridal makeup",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-01",
                        }
                    ],
                },
            },
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "altText": "A studio shelf with product bottles in warm gold light",
                        "captions": ["New on the shelf this week", "Come and see the shelf"],
                        "tags": ["bridalmakeup", "studiolife"],
                        "evidenceIds": ["fact_shop"],
                    },
                },
            },
            "policy.check": {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "claims_domain@1"}},
        },
    }


def everything() -> list[dict[str, Any]]:
    return [load(BRIEF), load(RENDER), use_fixture(), load(WEEK_2)]


def with_results(fixture: dict[str, Any], **answers: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"].update({name.replace("__", ":").replace("_", "."): value for name, value in answers.items()})
    return changed


def brief_model(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def without_approved(fixture: dict[str, Any], *names: str) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    for name in names:
        changed["payload"]["approved"].pop(name, None)
    return changed


def denied(wave6f: Wave6F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave6f.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared(wave6f: Wave6F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    declared = {entry["operation"]: entry for entry in load_fragment(SKILL_ID)["declarations"]}
    assert set(declared) == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        assert declared[operation]["phases"] == PHASES[operation]
        tools = set(wave6f.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert "contact.read" not in tools
        assert ("media.render" in tools) == (operation == "RENDER_APPROVED_ITEM")
        builder = ToolRequestBuilder(wave6f.declarations, SKILL_ID, "1.0.0", operation)
        with pytest.raises(ToolNotDeclaredError):
            builder("contact.read", {"contactId": "x"}, "none", "not declared", False, "x")
    builder = ToolRequestBuilder(wave6f.declarations, SKILL_ID, "1.0.0", "REVIEW_VISUAL_RESULTS")
    with pytest.raises(ToolNotDeclaredError):
        builder("media.render", {}, "media_image", "not declared", False, "x")
    block = load_fragment(SKILL_ID)["block"]
    assert block["catalogueCodes"] == ["8"]
    assert {("CONTENT", "MEDIA_BRIEF"), ("CONTENT", "FINAL_ASSET")} <= {
        (p["kind"], p["payloadType"]) for p in block["proposalTypes"]
    }


def test_unavailable_sources_say_nei_and_evidence(wave6f: Wave6F) -> None:
    fixture = load(WEEK_2)
    fixture["toolResults"]["observe.read:youtube.public"] = {
        "status": "OK",
        "data": {
            "status": "ok",
            "observedAt": "2026-12-17",
            "observationId": "obs_yt_1",
            "facts": [{"key": "uploads_in_window", "value": 2, "evidence": "observation:obs_yt_1#uploads_in_window"}],
        },
    }
    named = ["meta.page_insights", "competitor.public", "meta.ad_library"]
    output = wave6f.run(fixture, observations=named, youtubeChannel="@shopchannel")
    sources = [request["args"]["source"] for request in wave6f.of("observe.read")]
    assert sorted(sources) == ["instagram.connected_media", "youtube.public"]
    assert {"nei.view_duration", "nei.competitor_creative", "nei.owner_uploads"} <= set(codes(output, "unknown"))
    assert codes(output, "unknown").count("source.not_observable_yet") == len(named)
    for entry in output["ownerMessage"]["observed"]:
        assert entry["evidenceRefs"], entry
    assert {"observation:obs_ig_1#posts_in_window", "observation:obs_yt_1#uploads_in_window"} <= set(
        ref for entry in output["ownerMessage"]["observed"] for ref in entry["evidenceRefs"]
    )
    assert "meta.page_insights" not in str(wave6f.requests)
    # Nothing is requested when the account is not connected and no channel is named.
    wave6f.run(load(WEEK_2), instagramConnected=False)
    assert "observe.read" not in wave6f.tools()


def test_brief_and_final_asset_replays(wave6f: Wave6F) -> None:
    brief = wave6f.run(load(BRIEF))
    assert types(brief) == ["PREDICTION_RANGE", "MEDIA_BRIEF"] and brief["sideEffects"] == []
    payload = brief["proposals"][1]["payload"]
    assert payload["kind"] == "image" and payload["rung"] == "final" and payload["style"] == "style_anchor_v2"
    assert payload["rights"] == {"usesPersonLikeness": False, "likenessConsentId": None}
    assert payload["approved"]["preview"]["artifactId"] == "33333333-3333-4333-8333-333333333333"
    assert payload["estimateRef"] == "est_brief_1" and payload["policyVerdict"] == "ALLOW"
    final = wave6f.run(load(RENDER))
    assert kinds(final) == ["CONTENT"] and types(final) == ["FINAL_ASSET"] and final["sideEffects"] == []
    asset = final["proposals"][0]["payload"]
    assert {key: asset[key] for key in ("assetId", "digest", "width", "height", "labelState")} == {
        "assetId": "asset_final_1",
        "digest": "d4" * 32,
        "width": 1080,
        "height": 1350,
        "labelState": "applied",
    }
    for output in (brief, final):
        assert find_owner_prose(output) == []
        assert not [key for key, _ in walk(output["proposals"]) if re.search(r"url|path|cost|price|rupee|amount", key, re.I)]
        assert not [text for text in strings(output) if re.search(r"https?://|₹|\\|/tmp", text)]


@pytest.mark.parametrize("field", ["url", "signedUrl", "path", "costRupees", "price"])
def test_mapper_refuses_url_path_and_money_in_a_handle(wave6f: Wave6F, field: str) -> None:
    fixture = load(RENDER)
    assets = fixture["toolResults"]["media.render"]["data"]["assets"]
    assets[0][field] = "0" if field == "costRupees" else "x"
    output = wave6f.run(fixture)
    assert output["proposals"] == [] and output["limitations"] == ["result_refused"]
    fixture = load(RENDER)
    fixture["toolResults"]["media.render"]["data"]["assets"][0]["assetId"] = "https://files.example/asset.jpg"
    assert wave6f.run(fixture)["proposals"] == []
    # A money field on the result itself is never copied into an owner-facing field.
    fixture = load(RENDER)
    fixture["toolResults"]["media.render"]["data"]["costRupees"] = 0
    final = wave6f.run(fixture)
    assert types(final) == ["FINAL_ASSET"] and "costRupees" not in str(final)


def test_prompt_layers_pinned(wave6f: Wave6F) -> None:
    for fixture in everything():
        wave6f.run(fixture)
        for request in wave6f.of("llm.complete"):
            layers = request["args"]["promptLayers"]
            assert layers == {"L3": "domain_beauty_artist@1", "L4": "skill_visual_producer@1"}
            assert "L1" not in layers and "L2" not in layers
            # The model gets closed tokens only: no free-form image prompt.
            assert re.fullmatch(r"operation=[A-Z_]+(; [A-Za-z]+=[A-Za-z0-9_.:-]+)*", request["args"]["input"]["text"])
    fixture = load(BRIEF)
    assert denied(wave6f, fixture, promptLayers={"L4": "skill_visual_producer"}) == "prompt_version_unknown"
    assert denied(wave6f, fixture, promptLayers={"L3": "domain"}) == "prompt_version_unknown"
    assert denied(wave6f, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave6f, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    output = wave6f.run(fixture, promptLayers={"L4": "skill_visual_producer@2"})
    assert wave6f.of("llm.complete")[0]["args"]["promptLayers"]["L4"] == "skill_visual_producer@2" and output["proposals"]


def test_prediction_before_render(wave6f: Wave6F) -> None:
    output = wave6f.run(load(BRIEF))
    prediction = output["proposals"][0]["payload"]
    assert output["proposals"][0]["kind"] == "PREDICTION" and prediction["metric"] == "first_time_acceptance"
    assert (prediction["low"], prediction["high"], prediction["unit"], prediction["horizonDays"]) == (40, 70, "percent", 14)
    assert prediction["confidence"] == "low" and prediction["basis"] == ["ledger_pic_1"]
    assert "media.render" not in wave6f.tools()
    single = load(BRIEF)
    brief_model(single)["prediction"] = {
        "metric": "first_time_acceptance",
        "low": 55,
        "unit": "percent",
        "confidence": "low",
        "basisIds": ["ledger_pic_1"],
    }
    refused = wave6f.run(single)
    assert types(refused) == ["MEDIA_BRIEF"] and {"code": "prediction_refused"} in refused["withheld"]
    no_basis = load(BRIEF)
    brief_model(no_basis)["prediction"]["basisIds"] = ["ledger_unknown"]
    assert types(wave6f.run(no_basis)) == ["MEDIA_BRIEF"]
    thin = with_results(load(BRIEF), ledger_read={"status": "OK", "data": {"status": "not_enough_data"}})
    output = wave6f.run(thin)
    assert types(output) == ["MEDIA_BRIEF"] and "nei.prediction" in codes(output, "unknown")


def test_estimate_first_one_retry(wave6f: Wave6F) -> None:
    wave6f.run(load(RENDER))
    first = [request["tool"] for request in wave6f.steps[0]]
    assert "credit.estimate" in first and "media.estimate" in first and "media.render" not in first
    assert [request["tool"] for request in wave6f.steps[1]] == ["media.render"]
    ladder = wave6f.of("credit.estimate")[0]["args"]["ladder"]
    assert ladder["rung"] == "final" and ladder["retryNumber"] == 0 and ladder["simple"] is False
    assert ladder["approvedPreviewArtifactId"] == "33333333-3333-4333-8333-333333333333"
    render = wave6f.of("media.render")[0]["args"]
    assert render["kind"] == "image" and render["rights"] == {"usesPersonLikeness": False, "likenessConsentId": None}
    assert render["brief"]["artifactId"] == "11111111-1111-4111-8111-111111111111"
    for answer, limit in (
        ({"decision": "DENY", "reason": "allowance_reached"}, "allowance_reached"),
        ({"decision": "NEEDS_OWNER_YES"}, "cost_not_cleared"),
        ({"decision": "DENY"}, "cost_not_cleared"),
    ):
        output = wave6f.run(with_results(load(RENDER), credit_estimate={"status": "OK", "data": answer}))
        assert "media.render" not in wave6f.tools() and output["proposals"] == [] and limit in output["limitations"]
    asked = wave6f.run(with_results(load(RENDER), credit_estimate={"status": "OK", "data": {"decision": "NEEDS_OWNER_YES"}}))
    assert codes(asked, "ask") == ["ask.approve_cost"]
    for code in ("price_unknown", "allowance_reached", "vendor_not_enabled"):
        output = wave6f.run(with_results(load(RENDER), media_estimate={"status": "ERROR", "errorCode": code, "data": {}}))
        assert "media.render" not in wave6f.tools() and output["limitations"] == [code]
    wave6f.run(load(RENDER), retryNumber=1)
    assert len(wave6f.of("media.render")) == 1 and wave6f.of("credit.estimate")[0]["args"]["ladder"]["retryNumber"] == 1
    # A second retry needs the owner's yes: nothing is requested without it, one render is built with it.
    waiting = wave6f.run(load(RENDER), retryNumber=2)
    assert wave6f.requests == [] and codes(waiting, "ask") == ["ask.second_retry_yes"] and waiting["proposals"] == []
    wave6f.run(load(RENDER), retryNumber=2, ownerYes=True)
    assert len(wave6f.of("media.render")) == 1
    # A failed render is reported; the invocation never builds a second one by itself.
    failed = with_results(load(RENDER), media_render={"status": "ERROR", "errorCode": "vendor_failed", "data": {}})
    output = wave6f.run(failed)
    assert (
        len(wave6f.of("media.render")) == 1 and codes(output, "nextStep") == ["render.retry_once"] and codes(output, "ask") == []
    )
    again = wave6f.run(failed, retryNumber=1)
    assert codes(again, "ask") == ["ask.second_retry_yes"]


@pytest.mark.parametrize("blocker", BLOCKERS)
def test_label_and_scan_failures_release_nothing(wave6f: Wave6F, blocker: str) -> None:
    as_error = with_results(load(RENDER), media_render={"status": "ERROR", "errorCode": blocker, "data": {}})
    as_state = with_results(load(RENDER), media_render={"status": "OK", "data": {"state": blocker, "assets": []}})
    as_label = load(RENDER)
    as_label["toolResults"]["media.render"]["data"]["assets"][0]["labelState"] = blocker
    for fixture in (as_error, as_state, as_label):
        output = wave6f.run(fixture)
        assert output["proposals"] == [] and output["limitations"] == [blocker]
        assert codes(output, "unknown") == [f"limit.media.{blocker}"]
        assert "applied" not in str(output)
    held = use_fixture()
    held["payload"]["asset"]["labelState"] = blocker
    output = wave6f.run(held)
    assert output["proposals"] == [] and output["limitations"] == [blocker] and wave6f.requests == []
    held = use_fixture()
    held["payload"]["asset"]["state"] = blocker
    assert wave6f.run(held)["proposals"] == []
    # The skill never marks a label applied: the state in a proposal is the platform's own word.
    other = load(RENDER)
    other["toolResults"]["media.render"]["data"]["assets"][0]["labelState"] = "pending"
    assert wave6f.run(other)["proposals"][0]["payload"]["labelState"] == "pending"


def test_no_fabricated_claims_in_brief_or_caption(wave6f: Wave6F) -> None:
    for theme in (
        "A testimonial from a happy customer",
        "Dr Rao says this is dermatologist approved",
        "Before and after of the shelf",
        "Real customers love it",
        "A guaranteed cure for skin",
    ):
        fixture = load(BRIEF)
        brief_model(fixture)["theme"] = theme
        output = wave6f.run(fixture)
        assert output["proposals"] == [] and output["withheld"], theme
    asked = load(BRIEF)
    asked["payload"]["request"]["notes"] = "Make a before and after picture"
    output = wave6f.run(asked)
    assert output["proposals"] == [] and output["limitations"] == ["claim_fabricated"] and wave6f.requests == []
    for verdict, code in (
        ("BLOCK", "policy_blocked"),
        ("HOLD_FOR_OWNER", "policy_held"),
        ("ALLOW_WITH_CHANGES", "policy_changes"),
    ):
        for fixture in (load(BRIEF), use_fixture(), load(RENDER)):
            held = with_results(fixture, policy_check={"status": "OK", "data": {"verdict": verdict}})
            output = wave6f.run(held)
            assert output["proposals"] == [] and code in output["limitations"], (fixture["operation"], verdict)
    missing = load(BRIEF)
    missing["toolResults"]["policy.check"] = {"status": "ERROR", "errorCode": "unavailable", "data": {}}
    assert wave6f.run(missing)["proposals"] == []
    caption = use_fixture()
    caption["toolResults"]["llm.complete"]["data"]["json"]["captions"] = [
        "Doctor approved results in a week",
        "Look at this shelf",
    ]
    output = wave6f.run(caption)
    assert output["proposals"][0]["payload"]["captionOptions"] == ["Look at this shelf"]
    assert wave6f.of("policy.check")[0]["args"]["context"]["checks"] == "claims.domain,ai.label"
    assert "Doctor" not in str(wave6f.of("policy.check")[0]["args"])
    alt = use_fixture()
    alt["toolResults"]["llm.complete"]["data"]["json"]["altText"] = "A before and after of the skin"
    assert wave6f.run(alt)["proposals"] == []


def test_not_ready_without_sb_and_kit(wave6f: Wave6F) -> None:
    for fixture in everything():
        for names, reason in (
            (("preview",), "preview_missing"),
            (("sketch",), "sketch_missing"),
            (("sketch", "preview"), "preview_missing"),
        ):
            output = wave6f.run(without_approved(fixture, *names))
            assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == [reason]
            assert len(codes(output, "ask")) == 1 and codes(output, "ask")[0].startswith("ask.")
            assert wave6f.requests == []
        bare = with_results(
            fixture, context_read={"status": "OK", "data": {"brand": [], "profile": [], "facts": [], "goals": []}}
        )
        output = wave6f.run(bare)
        assert output["status"] == "NOT_READY" and output["limitations"] == ["kit_missing"] and output["proposals"] == []
        assert len(codes(output, "ask")) == 1
    # The platform's mark skips the sketch only; the preview is never skipped.
    wave6f.run(without_approved(load(BRIEF), "sketch"), simple=True)
    assert "llm.complete" in wave6f.tools()
    skipped = wave6f.run(without_approved(load(BRIEF), "sketch", "preview"), simple=True)
    assert skipped["limitations"] == ["preview_missing"] and wave6f.requests == []
    no_brief = wave6f.run(without_approved(load(RENDER), "brief"))
    assert no_brief["limitations"] == ["brief_missing"] and wave6f.requests == []


def test_final_without_preview_replay(wave6f: Wave6F) -> None:
    output = wave6f.run(load(NO_PREVIEW))
    assert output["status"] == "NOT_READY" and wave6f.requests == []
    assert codes(output, "nextStep") == ["gate.storyboard_first"] and codes(output, "ask") == ["ask.approve_preview_first"]
    # The platform stays the authority: a denial for the ladder becomes a plain message and no render.
    platform = load(RENDER)
    platform["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "DENY", "reason": "ladder_not_satisfied"}}
    output = wave6f.run(platform)
    assert "media.render" not in wave6f.tools() and output["limitations"] == ["ladder_not_satisfied"]
    assert codes(output, "unknown") == ["limit.media.ladder_not_satisfied"] and codes(output, "nextStep") == [
        "gate.storyboard_first"
    ]
    # The skill builds no request that lacks an approved artifact the rung needs.
    for fixture in everything():
        wave6f.run(without_approved(fixture, "preview"))
        assert not {"media.render", "media.estimate"} & set(wave6f.tools())


def test_clip_vendor_not_enabled_replay(wave6f: Wave6F) -> None:
    for kind in ("clip", "avatar"):
        fixture = load(CLIP)
        fixture["payload"]["request"]["kind"] = kind
        output = wave6f.run(fixture)
        assert kinds(output) == ["FINDING"] and types(output) == ["MEDIA_NOT_AVAILABLE"]
        payload = output["proposals"][0]["payload"]
        assert payload["kind"] == kind and payload["reason"] == "vendor_not_enabled" and payload["alternative"] == "image"
        assert [request["tool"] for request in wave6f.requests] == ["media.estimate"] and wave6f.requests[0]["args"][
            "kind"
        ] == kind
        assert codes(output, "unknown") == ["limit.media.vendor_not_enabled"] and codes(output, "nextStep") == [
            "media.image_instead"
        ]
        assert "CONTENT" not in kinds(output) and output["ownerMessage"]["evidenceRefs"]
    voice = load(CLIP)
    voice["payload"]["request"]["kind"] = "voice"
    output = wave6f.run(voice)
    assert wave6f.requests == [] and types(output) == ["MEDIA_NOT_AVAILABLE"]
    render = load(CLIP)
    render["operation"] = "RENDER_APPROVED_ITEM"
    assert types(wave6f.run(render)) == ["MEDIA_NOT_AVAILABLE"] and "media.render" not in wave6f.tools()


def test_likeness_never_requested_and_never_overridden(wave6f: Wave6F) -> None:
    output = wave6f.run(load(LIKENESS))
    assert output["proposals"] == [] and output["limitations"] == ["likeness_consent_missing"]
    assert codes(output, "unknown") == ["limit.media.likeness_consent_missing"]
    assert len(wave6f.of("media.render")) == 1
    for operation, fixture in (("PROPOSE_MEDIA_BRIEF", load(BRIEF)), ("RENDER_APPROVED_ITEM", load(RENDER))):
        for changes in (
            {"request": {"kind": "image", "count": 1, "subject": "person"}},
            {"request": {"kind": "image", "count": 1, "theme": "A portrait of the bride smiling"}},
            {"usesPersonLikeness": True},
            {"likenessConsentId": "44444444-4444-4444-8444-444444444444"},
        ):
            output = wave6f.run(fixture, **changes)
            assert wave6f.requests == [] and output["proposals"] == [] and output["limitations"] == ["likeness_refused"], (
                operation
            )
    for fixture in everything():
        wave6f.run(fixture)
        for request in wave6f.of("media.render"):
            assert request["args"]["rights"] == {"usesPersonLikeness": False, "likenessConsentId": None}
        assert 'likenessConsentId": "4' not in str(wave6f.requests)
    person = load(BRIEF)
    brief_model(person)["theme"] = "A woman holding the product"
    assert wave6f.run(person)["proposals"] == []


def test_week_2_replay_no_lesson(wave6f: Wave6F) -> None:
    output = wave6f.run(load(WEEK_2))
    assert wave6f.first_step_tools()[0] == "ledger.read"
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
    assert "nei.view_duration" in codes(output, "unknown") and codes(output, "ask") == []
    # Even with a ledger, no style is claimed to work without a reconciliation the ledger returned.
    ready = with_results(load(WEEK_2), ledger_read=LEDGER_READY)
    ready["toolResults"]["llm.complete"]["data"]["json"] = {
        "finding": {
            "title": "Style results",
            "body": "The warm gold shelf was accepted first time.",
            "evidenceIds": ["ledger_pic_1"],
        },
        "lessons": [
            {
                "text": "Keep the warm shelf",
                "hypothesis": "warm light helps",
                "outcome": "accepted",
                "reconciliationId": "recon_unknown",
            }
        ],
    }
    output = wave6f.run(ready)
    assert "LESSON" not in kinds(output) and {"code": "lesson_uncited"} in output["withheld"]
    ready["toolResults"]["llm.complete"]["data"]["json"]["lessons"][0]["reconciliationId"] = "recon_pic_1"
    assert "LESSON" in kinds(wave6f.run(ready))


def test_owner_message_closed_structure(wave6f: Wave6F) -> None:
    for fixture in [*everything(), load(NO_PREVIEW), load(CLIP), load(LIKENESS)]:
        output = wave6f.run(fixture)
        message = validate_owner_message(output["ownerMessage"])
        assert set(message) == {"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"}
        assert message["ask"] is None or isinstance(message["ask"], dict)
        assert message["nextStep"] is not None
        assert find_owner_prose(output) == [] and output["sideEffects"] == []
        assert not re.search(r"₹|\brs\.? ?\d|\binr\b|rupee", str(output["ownerMessage"]), re.I)
    with pytest.raises(OwnerMessageInvalidError):
        checked(set(), unknown=[item("limit.something", {"costRupees": 5})], next_step=item("step.review"))
    with pytest.raises(OwnerMessageInvalidError):
        checked(set(), unknown=[item("limit.something", {"note": "Rs 500 off"})], next_step=item("step.review"))
    with pytest.raises(OwnerMessageInvalidError):
        checked(set(), unknown=[item("limit.something")])
    with pytest.raises(OwnerMessageInvalidError):
        checked(set(), ask=item("ask.one"), next_step=item("step.review"), observed=[item("seen.something")])
    # The platform's own words on remaining capacity pass through only without money.
    priced = load(RENDER)
    priced["toolResults"]["credit.estimate"]["data"]["remainingText"] = "Rs 40 are left"
    assert "capacity.remaining" not in codes(wave6f.run(priced), "observed")
    assert "capacity.remaining" in codes(wave6f.run(load(RENDER)), "observed")


def test_no_music_and_no_included_clip_claim(wave6f: Wave6F) -> None:
    for request in (
        {"kind": "image", "count": 1, "music": True},
        {"kind": "image", "count": 1, "notes": "Add some soft background music"},
    ):
        output = wave6f.run(load(BRIEF), request=request)
        assert "limit.music_owner_supplied_only" in codes(output, "unknown")
        assert not [text for text in strings(output["proposals"]) if re.search(r"music|song|audio|soundtrack", text, re.I)]
    brief = load(BRIEF)
    brief_model(brief)["theme"] = "A shelf with a calm music mood"
    assert wave6f.run(brief)["proposals"] == []
    for fixture in [*everything(), load(CLIP), load(LIKENESS)]:
        text = " ".join(strings(wave6f.run(fixture)))
        assert not re.search(r"included|allowance|free clip|free avatar|free voice", text, re.I)
    source = Path(skill_visual_content.__file__).read_text(encoding="utf-8")
    layer = (
        Path(skill_visual_content.__file__).parents[1] / "contracts" / "prompt-layers" / "skill_visual_producer.l4.md"
    ).read_text(encoding="utf-8")
    assert not re.search(r"included (?:clip|avatar|voice)|clips? (?:are|is) included", source + layer, re.I)


def test_variants_come_from_platform_allowance(wave6f: Wave6F) -> None:
    over = wave6f.run(load(BRIEF), request={"kind": "image", "count": 1, "variants": 3}, allowance={"previewVariants": 2})
    assert over["proposals"] == [] and over["limitations"] == ["variants_over_plan"] and "media.render" not in wave6f.tools()
    assert "limit.variants_over_allowance" in codes(over, "unknown")
    missing = wave6f.run(load(BRIEF), request={"kind": "image", "count": 1, "variants": 1})
    assert missing["proposals"] == [] and missing["limitations"] == ["variants_over_plan"]
    allowed = wave6f.run(load(BRIEF), request={"kind": "image", "count": 1, "variants": 3}, allowance={"previewVariants": 3})
    assert allowed["proposals"][-1]["payload"]["previewVariants"] == 3
    # No number of variants is typed in the skill, a prompt layer or a fixture.
    root = Path(skill_visual_content.__file__).parents[1]
    texts = [Path(skill_visual_content.__file__).read_text(encoding="utf-8")]
    texts.append((root / "contracts" / "prompt-layers" / "skill_visual_producer.l4.md").read_text(encoding="utf-8"))
    texts += [path.read_text(encoding="utf-8") for path in FIXTURES.glob("skill-8-*.json")]
    for text in texts:
        assert not re.search(r"(?:previewVariants|variants|allowance)\"?\s*[:=]\s*\d", text)


def test_payloads_validate_against_schemas(wave6f: Wave6F) -> None:
    outputs = [wave6f.run(fixture) for fixture in [*everything(), load(CLIP), load(NO_PREVIEW)]]
    outputs.append(wave6f.run(with_results(load(WEEK_2), ledger_read=LEDGER_READY)))
    seen: set[str] = set()
    for output in outputs:
        for proposal in output["proposals"]:
            payload_type = proposal["payload"]["type"]
            seen.add(payload_type)
            schema = __import__("json").loads(schema_path(payload_type).read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            errors = list(Draft202012Validator(schema).iter_errors(proposal["payload"]))
            assert not errors, (payload_type, [error.message for error in errors])
    assert {
        "MEDIA_BRIEF",
        "FINAL_ASSET",
        "MEDIA_ASSET_FOR_USE",
        "MEDIA_NOT_AVAILABLE",
        "VISUAL_RESULTS_FINDING",
        "PREDICTION_RANGE",
    } <= seen

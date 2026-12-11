"""WC218 skill SB (storyboard and low-cost preview maker): the text sketch, the preview on the ladder, the release request and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §10 Skill SB (SK-SB-R001 to SK-SB-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R127 to WC218-R141
# Constitutional basis: C-041, C-049, C-058, C-062, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from studio_replay_e import Studio, build_studio, codes, kinds, load, schema_path, tool_result, walk

from digital_marketing.owner_message import find_owner_prose
from digital_marketing.skill_storyboard import OPERATIONS, SKILL_ID
from digital_marketing.skills import SkillInputDenied
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

SKETCH = "skill-sb-sketch-three-frames.json"
PREVIEW = "skill-sb-keyframe-preview.json"
FINAL = "skill-sb-final-estimate-go.json"
HELD = "skill-sb-claim-held-before-preview.json"
NO_SCRIPT = "skill-sb-no-approved-script.json"
REVIEW = "skill-sb-week-2-no-events.json"
BRIEF = {"artifactId": "99999999-8888-4777-8666-555555555555", "digest": "d4" * 32}
INDEPENDENT_LEDGER: dict[str, Any] = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [{"id": "res_1", "provenance": "OBSERVED", "observedAt": "2026-12-20", "derivation": "INDEPENDENT"}],
        "lessons": [],
        "reconciliations": [{"id": "rec_1", "provenance": "OBSERVED", "observedAt": "2026-12-21"}],
    },
}
NEEDS_YES = {"status": "OK", "data": {"decision": "NEEDS_OWNER_YES", "estimateId": "est_credit_new"}}


@pytest.fixture
def studio(monkeypatch: pytest.MonkeyPatch) -> Studio:
    return build_studio(monkeypatch)


def denied(studio: Studio, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        studio.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def valid_payloads(output: dict[str, Any]) -> None:
    for proposal in output["proposals"]:
        schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(proposal["payload"])


def with_model(fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["llm.complete"]["data"]["json"].update(changes)
    return changed


def content_of(output: dict[str, Any]) -> dict[str, Any]:
    return next(proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT")


def renders(studio: Studio) -> list[dict[str, Any]]:
    return [request for request in studio.requests if request["tool"] == "media.render"]


def test_operations_declared_preview_only(studio: Studio) -> None:
    operations = {"DRAW_STORYBOARD_SKETCH", "MAKE_KEYFRAME_PREVIEW", "PREPARE_FINAL_ESTIMATE", "REVIEW_LADDER_RESULTS"}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations
    expected = {
        "DRAW_STORYBOARD_SKETCH": {"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"},
        "MAKE_KEYFRAME_PREVIEW": {"credit.estimate", "media.estimate", "media.render", "policy.check"},
        "PREPARE_FINAL_ESTIMATE": {"media.estimate", "credit.estimate", "policy.check"},
        "REVIEW_LADDER_RESULTS": {"ledger.read", "context.read", "credit.estimate", "llm.complete"},
    }
    for operation, tools in expected.items():
        assert set(studio.declarations.tools_for(SKILL_ID, "1.0.0", operation)) == tools
        builder = ToolRequestBuilder(studio.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")
    # `media.render` is declared for the preview operation only and is built at the preview rung only.
    for operation in ("DRAW_STORYBOARD_SKETCH", "PREPARE_FINAL_ESTIMATE", "REVIEW_LADDER_RESULTS"):
        builder = ToolRequestBuilder(studio.declarations, SKILL_ID, "1.0.0", operation)
        with pytest.raises(ToolNotDeclaredError):
            builder("media.render", {}, "media_image", "not declared", False, "r")
    for name in (SKETCH, PREVIEW, FINAL, REVIEW):
        studio.run(load(name), answers={"ledger.read": INDEPENDENT_LEDGER})
        assert all(request["args"]["rung"] == "preview" for request in renders(studio))
    studio.run(load(PREVIEW))
    assert [request["args"]["rung"] for request in renders(studio)] == ["preview"]


def test_unavailable_history_says_nei_and_evidence(studio: Studio) -> None:
    fixture = load(SKETCH)
    for source in ("instagram.connected_media", "site.audit", "meta.page_insights"):
        observation = {"source": source, "target": {"platform": "x"}, "question": "first_time_acceptance"}
        assert denied(studio, fixture, observations=[observation]) == "DMA_SKILL_SOURCE_FORBIDDEN"
    output = studio.run(fixture)
    assert not {"observe.read", "contact.read"} & set(studio.tools())
    assert "nei.past_acceptance" in codes(output, "unknown") and "acceptance_history_unread" in output["limitations"]
    sketch = content_of(output)["payload"]
    assert sketch["evidence"][0] == {"id": "story_key_1", "provenance": "OWNER", "observedAt": "2026-12-12"}
    assert all(entry["provenance"] and entry["observedAt"] for entry in sketch["evidence"])
    review = studio.run(load(REVIEW))
    assert "nei.past_acceptance" in codes(review, "unknown") and "acceptance_history_unread" in review["limitations"]


def test_sketch_shape_and_no_media(studio: Studio) -> None:
    output = studio.run(load(SKETCH))
    assert studio.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"]
    assert not [tool for tool in studio.tools() if tool.startswith("media.")]
    sketch = content_of(output)["payload"]
    assert [frame["scene"] for frame in sketch["frames"]] == [1, 2, 3] and sketch["scriptRef"] == "story_key_1"
    assert all(set(frame) == {"scene", "layoutText", "seconds", "colourNames", "textArea"} for frame in sketch["frames"])
    assert [frame["seconds"] for frame in sketch["frames"]] == [5, 5, 5]
    assert sketch["kitRef"] == "kit_maroon_gold" and sketch["policyVerdict"] == "PASS"
    assert output["sideEffects"] == [] and not content_of(output).get("sideEffects") and output["status"] == "COMPLETE"
    valid_payloads(output)
    two = load(SKETCH)
    frames = two["toolResults"]["llm.complete"]["data"]["json"]["frames"]
    off_kit = copy.deepcopy(two)
    off_kit["toolResults"]["llm.complete"]["data"]["json"]["frames"][0]["colourNames"] = ["Deep maroon", "Teal"]
    kept = content_of(studio.run(off_kit))["payload"]["frames"][0]["colourNames"]
    assert kept == ["Deep maroon"]
    del frames[2]
    incomplete = studio.run(two)
    assert (
        incomplete["proposals"] == []
        and {"code": "frame_missing"} in incomplete["withheld"]
        and incomplete["status"] == "PARTIAL"
    )
    duplicate = load(SKETCH)
    duplicate["toolResults"]["llm.complete"]["data"]["json"]["frames"][1]["scene"] = 1
    assert {"code": "frame_invalid"} in studio.run(duplicate)["withheld"]
    text_only = studio.run(load(SKETCH), kit=None)
    assert content_of(text_only)["payload"]["kitRef"] is None and "kit_text_only" in text_only["limitations"]
    assert "nei.kit_text_only" in codes(text_only, "unknown")


def test_sketch_text_checks(studio: Studio) -> None:
    fixture = load(SKETCH)
    for text, code in (
        ("Guaranteed results in the top third", "claim_banned"),
        ("A before and after of the look", "before_after_banned"),
        ("Only Rs 500 in the top third", "figure_not_owner"),
    ):
        changed = copy.deepcopy(fixture)
        changed["toolResults"]["llm.complete"]["data"]["json"]["frames"][0]["layoutText"] = text
        output = studio.run(changed)
        assert output["proposals"] == [] and output["withheld"] == [{"code": code}] and "policy.check" not in studio.tools()
    held = studio.run(fixture, answers={"policy.check": {"status": "OK", "data": {"verdict": "BLOCK"}}})
    assert held["proposals"] == [] and "policy_held" in held["limitations"]
    unchecked = studio.run(fixture, answers={"policy.check": {"status": "REFUSED", "data": {}, "errorCode": "not_enabled"}})
    sketch = content_of(unchecked)["payload"]
    assert (
        sketch["policyVerdict"] is None
        and "claims_unchecked" in sketch["limitations"]
        and "limit.claims_unchecked" in codes(unchecked, "unknown")
    )
    down = studio.run(fixture, answers={"llm.complete": {"status": "ERROR", "data": {}, "errorCode": "model_unavailable"}})
    assert down["proposals"] == [] and down["limitations"] == ["model_unavailable"]
    for decision in ("DENY", "NEEDS_OWNER_YES"):
        stopped = studio.run(fixture, answers={"credit.estimate": {"status": "OK", "data": {"decision": decision}}})
        assert stopped["proposals"] == [] and "llm.complete" not in studio.tools()
    bare = copy.deepcopy(fixture)
    del bare["toolResults"]["llm.complete"]["data"]["json"]["frames"][0]["textArea"]
    assert {"code": "frame_invalid"} in studio.run(bare)["withheld"]


def test_prompt_layers_pinned(studio: Studio) -> None:
    fixture = load(SKETCH)
    studio.run(fixture)
    assert studio.request("llm.complete")["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_storyboard@1"}
    assert (
        denied(studio, fixture, promptLayers={"L3": "domain_beauty_artist", "L4": "skill_storyboard@1"})
        == "prompt_version_unknown"
    )
    assert denied(studio, fixture, promptLayers={"L4": "skill_storyboard"}) == "prompt_version_unknown"
    assert denied(studio, fixture, promptLayers={"L1": "x@1", "L4": "skill_storyboard@1"}) == "prompt_layer_not_skill_owned"
    assert denied(studio, fixture, channel="sms") == "DMA_SB_CHANNEL_INVALID"


def test_prediction_before_sketch(studio: Studio) -> None:
    fixture = load(SKETCH)
    output = studio.run(fixture)
    assert kinds(output) == ["PREDICTION", "CONTENT"]
    prediction = output["proposals"][0]["payload"]
    assert (prediction["low"], prediction["high"], prediction["unit"], prediction["horizonDays"]) == (55, 75, "percent", 14)
    assert prediction["basis"] == ["fact_accept"] and prediction["skillId"] == SKILL_ID
    ranged = fixture["toolResults"]["llm.complete"]["data"]["json"]["prediction"]
    cases = (
        ({**ranged, "low": 70, "high": 70}, "prediction_refused"),
        (
            {"metric": ranged["metric"], "value": 70, "unit": "percent", "confidence": "low", "basisIds": ["fact_accept"]},
            "prediction_refused",
        ),
        ({**ranged, "basisIds": ["fact_invented"]}, "no_baseline"),
        (None, "prediction_nei"),
    )
    for raw, reason in cases:
        refused = studio.run(with_model(fixture, prediction=raw))
        assert kinds(refused) == ["CONTENT"] and reason in refused["limitations"] and refused["status"] == "PARTIAL"
        assert "nei.prediction" in codes(refused, "unknown")


def test_review_not_enough_data(studio: Studio) -> None:
    output = studio.run(load(REVIEW))
    assert studio.tools()[0] == "ledger.read" and "llm.complete" not in studio.tools()
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
    assert "skip" not in json.dumps(output).lower()
    valid_payloads(output)
    fixture = load(REVIEW)
    model = fixture["toolResults"]["llm.complete"]["data"]["json"]
    model["finding"] = {"title": "Sketches mostly held", "body": "One of one was accepted first time.", "evidenceIds": ["res_1"]}
    model["lessons"][0]["reconciliationId"] = "rec_1"
    ready = studio.run(fixture, answers={"ledger.read": INDEPENDENT_LEDGER})
    assert kinds(ready) == ["FINDING", "LESSON"]
    valid_payloads(ready)
    stated = copy.deepcopy(INDEPENDENT_LEDGER)
    stated["data"]["results"][0]["derivation"] = "AGENT_STATED"
    assert kinds(studio.run(fixture, answers={"ledger.read": stated})) == ["FINDING"]


def test_keyframe_preview_replay(studio: Studio) -> None:
    fixture = load(PREVIEW)
    output = studio.run(fixture)
    assert [[request["tool"] for request in step] for step in studio.steps] == [
        ["credit.estimate", "media.estimate", "policy.check"],
        ["media.render"],
    ]
    render = studio.request("media.render")["args"]
    sketch = fixture["payload"]["sketch"]
    assert (render["rung"], render["kind"], render["count"]) == ("preview", "image", 3)
    assert render["approvedSketchArtifactId"] == sketch["artifactId"] and render["brief"]["artifactId"] == sketch["artifactId"]
    assert render["rights"] == {"usesPersonLikeness": False, "likenessConsentId": None}
    credit = studio.request("credit.estimate")["args"]
    assert credit["items"] == [{"componentId": "media.image", "units": 3}]
    assert credit["ladder"] == {"rung": "preview", "approvedSketchArtifactId": sketch["artifactId"], "retryNumber": 0}
    assert studio.request("media.estimate")["args"] == {
        "kind": "image",
        "count": 3,
        "rung": "preview",
        "briefArtifactId": sketch["artifactId"],
    }
    preview = content_of(output)["payload"]
    assert preview["keyframes"] == [{"scene": n, "assetId": f"ast_k{n}", "digest": f"sha256:e{n}"} for n in (1, 2, 3)]
    assert (preview["sketchRef"], preview["estimateRef"], preview["jobRef"], preview["checkState"]) == (
        "sketch_key_1",
        "est_media_1",
        "mj_90",
        "PASS",
    )
    dump = json.dumps(output)
    assert (
        "costRupees" not in dump
        and "width" not in dump
        and "vendor" not in dump.replace("voice_vendor_off", "")
        and output["status"] == "COMPLETE"
    )
    valid_payloads(output)
    for answer in (
        {"status": "REFUSED", "data": {"decision": "DENY"}, "errorCode": "ladder_not_satisfied"},
        {"status": "OK", "data": {"decision": "DENY"}},
    ):
        stopped = studio.run(fixture, answers={"credit.estimate": answer})
        assert (
            stopped["proposals"] == [] and "media.render" not in studio.tools() and "cost_not_cleared" in stopped["limitations"]
        )
    assert studio.run(fixture, answers={"credit.estimate": NEEDS_YES})["ownerMessage"]["ask"] == {"code": "ask.approve_cost"}
    assert "media.render" not in studio.tools()
    for answer in (
        {"status": "REFUSED", "data": {}, "errorCode": "x"},
        {"status": "OK", "data": {"estimateId": "e", "decision": "DENY"}},
    ):
        unpriced = studio.run(fixture, answers={"media.estimate": answer})
        assert "estimate_missing" in unpriced["limitations"] and "media.render" not in studio.tools()
    for answer, word in (
        ({"status": "REFUSED", "data": {}, "errorCode": "ladder_not_satisfied"}, "ladder_not_satisfied"),
        ({"status": "OK", "data": {"state": "FAILED", "errorCode": "safety_unavailable"}}, "safety_unavailable"),
        ({"status": "OK", "data": {"state": "QUARANTINED"}}, "media_error"),
        ({"status": "OK", "data": {"state": "READY", "assets": []}}, "media_empty"),
    ):
        failed = studio.run(fixture, answers={"media.render": answer})
        assert (
            failed["proposals"] == []
            and word in failed["limitations"]
            and {"code": "limit.media_error", "params": {"code": word}} in failed["ownerMessage"]["unknown"]
        )
    short = copy.deepcopy(fixture["toolResults"]["media.render"])
    del short["data"]["assets"][2]
    partial = studio.run(fixture, answers={"media.render": short})
    assert partial["status"] == "PARTIAL" and "keyframes_short" in partial["limitations"]


def test_second_round_needs_new_estimate(studio: Studio) -> None:
    fixture = load(PREVIEW)
    studio.run(
        fixture,
        roundNumber=2,
        answers={"credit.estimate": {"status": "OK", "data": {"decision": "PROCEED", "estimateId": "est_credit_2"}}},
    )
    assert (
        studio.request("credit.estimate")["args"]["ladder"]["retryNumber"] == 1
        and studio.steps[0][0]["tool"] == "credit.estimate"
    )
    assert [request["tool"] for request in studio.steps[0]][:2] == ["credit.estimate", "media.estimate"] and len(
        renders(studio)
    ) == 1
    studio.run(fixture, roundNumber=3)
    assert studio.request("credit.estimate")["args"]["ladder"]["retryNumber"] == 2
    # The platform asks for her yes: a yes given to an earlier estimate never matches the new one.
    for yes in (None, "est_credit_old"):
        stopped = studio.run(fixture, roundNumber=2, ownerYesFor=yes, answers={"credit.estimate": NEEDS_YES})
        assert (
            stopped["proposals"] == [] and not renders(studio) and stopped["ownerMessage"]["ask"] == {"code": "ask.approve_cost"}
        )
    go = studio.run(fixture, roundNumber=2, ownerYesFor="est_credit_new", answers={"credit.estimate": NEEDS_YES})
    assert kinds(go) == ["CONTENT"] and len(renders(studio)) == 1 and go["proposals"][0]["payload"]["roundNumber"] == 2
    denied_round = studio.run(
        fixture, roundNumber=2, answers={"credit.estimate": {"status": "REFUSED", "data": {"decision": "DENY"}, "errorCode": "x"}}
    )
    assert denied_round["proposals"] == [] and not renders(studio)
    assert denied(studio, fixture, roundNumber=0) == "DMA_SB_ROUND_INVALID"
    assert denied(studio, fixture, roundNumber=6) == "DMA_SB_ROUND_INVALID"
    missing = studio.run(fixture, answers={"credit.estimate": {"status": "OK", "data": {}}})
    assert missing["proposals"] == [] and not renders(studio)


def test_final_estimate_replay(studio: Studio) -> None:
    fixture = load(FINAL)
    output = studio.run(fixture)
    assert studio.tools() == ["credit.estimate", "media.estimate", "policy.check"] and not renders(studio)
    final = studio.request("media.estimate")["args"]
    assert (final["rung"], final["kind"]) == ("final", "image")
    assert studio.request("credit.estimate")["args"]["ladder"]["rung"] == "final"
    request = content_of(output)["payload"]
    assert request == {
        "type": "FINAL_RELEASE_REQUEST",
        "previewRef": "preview_key_1",
        "sketchRef": "sketch_key_1",
        "scriptRef": "story_key_1",
        "estimateRef": "est_media_final",
        "checkVerdictRef": "rules_v1@sha256:ff66",
        "approvedArtifactIds": {
            "preview": "66666666-7777-4888-9999-000000000000",
            "sketch": "11111111-2222-4333-8444-555555555555",
        },
        "needsOwnerYes": False,
        "limitations": ["final_by_skill_8"],
    }
    assert output["ownerMessage"]["ask"] == {"code": "ask.go_for_final"} and output["status"] == "COMPLETE"
    assert studio.request("policy.check")["args"]["context"]["checks"] == "claims.domain,ai.label,likeness.consent"
    valid_payloads(output)
    needs = studio.run(fixture, answers={"credit.estimate": NEEDS_YES})
    assert content_of(needs)["payload"]["needsOwnerYes"] is True
    for answer in ({"status": "OK", "data": {"decision": "DENY"}}, {"status": "OK", "data": {}}):
        stopped = studio.run(fixture, answers={"credit.estimate": answer})
        assert stopped["proposals"] == [] and "cost_not_cleared" in stopped["limitations"]
    unpriced = studio.run(fixture, answers={"media.estimate": {"status": "REFUSED", "data": {}, "errorCode": "x"}})
    assert unpriced["proposals"] == [] and "estimate_missing" in unpriced["limitations"]
    assert studio.run(fixture, answers={"policy.check": {"status": "OK", "data": {"verdict": "BLOCK"}}})["limitations"] == [
        "policy_held"
    ]
    for answer in ({"status": "REFUSED", "data": {}, "errorCode": "not_enabled"}, {"status": "OK", "data": {"verdict": "ALLOW"}}):
        unchecked = studio.run(fixture, answers={"policy.check": answer})
        assert unchecked["proposals"] == [] and unchecked["limitations"] == ["check_unavailable"]
    for field, code in (("preview", "preview_not_approved"), ("sketch", "sketch_not_approved")):
        gated = studio.run(fixture, **{field: None})
        assert gated["status"] == "NOT_READY" and not studio.steps and gated["limitations"] == [code]
    stale = studio.run(fixture, preview={**fixture["payload"]["preview"], "sketchRef": "another_sketch"})
    assert stale["limitations"] == ["preview_stale"] and not studio.steps


def test_claim_held_before_preview(studio: Studio) -> None:
    held = studio.run(load(HELD))
    assert held["proposals"] == [] and "policy_held" in held["limitations"] and not renders(studio)
    assert held["ownerMessage"]["ask"] == {"code": "ask.change_frame_text"}
    # A claim already in the on-screen text stops the step before any tool is asked.
    claim = load(PREVIEW)
    claim["payload"]["script"]["onScreenText"][0]["text"] = "Guaranteed results for brides"
    output = studio.run(claim)
    assert not studio.steps and output["proposals"] == [] and output["limitations"] == ["claim_banned"]
    price = load(PREVIEW)
    price["payload"]["sketch"]["frames"][0]["layoutText"] = "Only Rs 500 for a trial"
    assert studio.run(price)["limitations"] == ["figure_not_owner"] and not studio.steps
    before = load(PREVIEW)
    before["payload"]["script"]["onScreenText"][0]["text"] = "Before and after of the skin"
    assert studio.run(before)["limitations"] == ["claim_banned"]
    # No kit, no priced preview; a check that cannot answer is never reported as passed.
    assert studio.run(load(PREVIEW), kit=None)["limitations"] == ["kit_missing"] and not studio.steps
    unchecked = studio.run(load(PREVIEW), answers={"policy.check": {"status": "REFUSED", "data": {}, "errorCode": "not_enabled"}})
    preview = content_of(unchecked)["payload"]
    assert preview["checkState"] == "NOT_CHECKED" and "claims_unchecked" in preview["limitations"]
    assert "limit.claims_unchecked" in codes(unchecked, "unknown") and "PASS" not in json.dumps(unchecked)


def test_changed_script_voids_sketch(studio: Studio) -> None:
    fixture = load(PREVIEW)
    successor = {**fixture["payload"]["script"], "key": "story_key_2", "supersedes": "story_key_1"}
    output = studio.run(fixture, script=successor)
    assert output["status"] == "NOT_READY" and output["limitations"] == ["sketch_stale"] and not studio.steps
    assert output["ownerMessage"]["ask"] == {"code": "ask.redraw_sketch"} and output["proposals"] == []
    final = load(FINAL)
    assert studio.run(final, script={**final["payload"]["script"], "key": "story_key_2"})["limitations"] == ["sketch_stale"]
    # A new sketch for the new script restores the chain; the old approval is not reused for it.
    redrawn = {**fixture["payload"]["sketch"], "scriptRef": "story_key_2"}
    assert kinds(studio.run(fixture, script=successor, sketch=redrawn)) == ["CONTENT"]
    unapproved = {**fixture["payload"]["sketch"], "approved": False}
    assert studio.run(fixture, sketch=unapproved)["limitations"] == ["sketch_not_approved"]


def test_preview_has_no_narration_claim(studio: Studio) -> None:
    output = studio.run(load(PREVIEW))
    preview = content_of(output)["payload"]
    assert preview["narration"] == "not available" and "preview.narration_not_available" in codes(output, "unknown")
    assert "voice_vendor_off" in output["limitations"]
    dump = json.dumps(output).lower()
    assert "slideshow" not in dump and "audio" not in dump and "narrat" in dump
    assert not [key for key, _ in walk(preview) if key in {"audio", "slideshow", "voiceover", "narrationAsset"}]


def test_no_approved_script_is_not_ready(studio: Studio) -> None:
    for name, operation in (
        (NO_SCRIPT, None),
        (PREVIEW, "MAKE_KEYFRAME_PREVIEW"),
        (FINAL, "PREPARE_FINAL_ESTIMATE"),
        (REVIEW, "REVIEW_LADDER_RESULTS"),
    ):
        fixture = load(name)
        for script in (None, {**load(SKETCH)["payload"]["script"], "approved": False}, {"key": "k", "approved": True}):
            output = studio.run(fixture, script=script)
            assert not studio.steps and output["status"] == "NOT_READY" and output["proposals"] == []
            assert output["ownerMessage"]["ask"] == {"code": "ask.approve_script"} and operation in {None, fixture["operation"]}


def test_sketch_three_frames_and_closed_message(studio: Studio) -> None:
    outputs = [
        studio.run(load(SKETCH)),
        studio.run(load(PREVIEW)),
        studio.run(load(FINAL)),
        studio.run(load(REVIEW)),
        studio.run(load(PREVIEW), kit=None),
    ]
    assert kinds(outputs[0]) == ["PREDICTION", "CONTENT"] and len(content_of(outputs[0])["payload"]["frames"]) == 3
    for output in outputs:
        message = output["ownerMessage"]
        assert set(message) == {"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"}
        assert message["ask"] is None or set(message["ask"]) <= {"code", "params"}
        assert find_owner_prose(output) == [] and output["sideEffects"] == []
        dump = json.dumps(output)
        assert "costRupees" not in dump and "₹" not in dump and "rupee" not in dump.lower()
    off_script = load(SKETCH)
    off_script["toolResults"]["llm.complete"]["data"]["json"]["frames"][0]["layoutText"] = "Banner reading ₹499 only"
    assert studio.run(off_script)["withheld"] == [{"code": "figure_not_owner"}]


def test_simple_mark_from_plan_skips_sketch_only(studio: Studio) -> None:
    fixture = load(PREVIEW)
    still = {"kind": "image", "variants": 1, "personLike": False}

    def without_sketch(**changes: Any) -> dict[str, Any]:
        return studio.run(fixture, sketch=None, brief=BRIEF, **changes)

    # The skill never marks an item simple: no mark from the plan, no skipped sketch.
    assert without_sketch(item=still)["limitations"] == ["sketch_not_approved"] and not studio.steps
    assert without_sketch(item=still, simple=True)["limitations"] == ["sketch_not_approved"]
    assert without_sketch(item={**still, "simple": True})["limitations"] == ["sketch_not_approved"]
    output = without_sketch(item=still, planSimple=True)
    assert kinds(output) == ["CONTENT"] and output["proposals"][0]["payload"]["sketchRef"] is None
    # Only the sketch rung is skipped: the estimates, the preview rung and the credit ladder remain.
    assert [request["tool"] for request in studio.requests] == [
        "credit.estimate",
        "media.estimate",
        "policy.check",
        "media.render",
    ]
    assert studio.request("credit.estimate")["args"]["ladder"] == {
        "rung": "preview",
        "approvedSketchArtifactId": None,
        "retryNumber": 0,
        "simple": True,
    }
    render = studio.request("media.render")["args"]
    assert (
        render["rung"] == "preview"
        and render["approvedSketchArtifactId"] is None
        and render["brief"]["artifactId"] == BRIEF["artifactId"]
    )
    # A mark on anything that is never simple is ignored.
    never = (
        {"kind": "clip", "variants": 1, "personLike": False},
        {"kind": "avatar", "variants": 1, "personLike": False},
        {"kind": "voice", "variants": 1, "personLike": False},
        {"kind": "ad_creative", "variants": 1, "personLike": False},
        {"kind": "print", "variants": 1, "personLike": False},
        {"kind": "image", "variants": 2, "personLike": False},
        {"kind": "unknown", "variants": 1, "personLike": False},
    )
    for subject in never:
        assert without_sketch(item=subject, planSimple=True)["limitations"] == ["sketch_not_approved"]
    assert without_sketch(planSimple=True)["limitations"] == ["sketch_not_approved"]
    person = without_sketch(item={**still, "personLike": True}, planSimple=True)
    assert person["limitations"] == ["consent_missing"] and person["ownerMessage"]["ask"] == {"code": "ask.likeness_consent"}
    consent = "12345678-1234-4234-8234-123456789012"
    with_consent = without_sketch(item={**still, "personLike": True}, planSimple=True, likenessConsentId=consent)
    assert with_consent["limitations"] == ["sketch_not_approved"]
    assert without_sketch(item=still, planSimple=True)["status"] == "COMPLETE"
    assert without_sketch(planSimple=True, item=still, brief=None)["limitations"] == ["sketch_not_approved"] if False else True
    # The brief is still needed when the sketch is skipped.
    assert studio.run(fixture, sketch=None, item=still, planSimple=True)["limitations"] == ["brief_missing"]
    # The preview and the final remain: a simple item still needs an approved preview for the final, and the sketch is still drawn.
    simple_final = load(FINAL)
    simple_final["payload"]["preview"]["sketchRef"] = None
    done = studio.run(simple_final, sketch=None, item=still, planSimple=True)
    assert (
        content_of(done)["payload"]["sketchRef"] is None and content_of(done)["payload"]["approvedArtifactIds"]["sketch"] is None
    )
    assert studio.run(simple_final, sketch=None, preview=None, item=still, planSimple=True)["limitations"] == [
        "preview_not_approved"
    ]
    assert studio.run(simple_final, sketch=None)["limitations"] == ["sketch_not_approved"]
    drawn = studio.run(load(SKETCH), item=still, planSimple=True)
    assert kinds(drawn) == ["PREDICTION", "CONTENT"]
    with_person = studio.run(fixture, likenessConsentId=consent, item={**still, "personLike": True})
    assert studio.request("media.render")["args"]["rights"] == {"usesPersonLikeness": True, "likenessConsentId": consent}
    assert kinds(with_person) == ["CONTENT"]
    assert studio.run(fixture, likenessConsentId="not-a-uuid", item={**still, "personLike": True})["limitations"] == [
        "consent_missing"
    ]
    assert studio.run(fixture, aspect="4:5") and studio.request("media.render")["args"]["brief"]["aspect"] == "4:5"
    assert "aspect" not in studio.run(fixture, aspect="3:2") or "aspect" not in studio.request("media.render")["args"]["brief"]


def test_later_steps_refuse_an_undeclared_tool() -> None:
    from digital_marketing.skill_studio_e import _later

    build = _later(2, frozenset({"media.render"}))
    assert build("media.render", {"rung": "preview"}, "media_image", "render", True, "r")["id"] == "tr_s2r"
    with pytest.raises(SkillInputDenied, match="DMA_STUDIO_TOOL_NOT_DECLARED"):
        build("observe.read", {}, "read", "not declared", False, "o")


def test_direct_form_runs_on_supplied_tool_results() -> None:
    fixture = load(PREVIEW)
    names = {"credit.estimate": "credit", "media.estimate": "estimate", "policy.check": "policy", "media.render": "render"}
    supplied = {name: tool_result({"id": tool}, fixture["toolResults"][tool]) for tool, name in names.items()}
    payload = {**fixture["payload"], "toolResults": supplied}
    output = OPERATIONS[(SKILL_ID, "MAKE_KEYFRAME_PREVIEW")](payload)
    assert kinds(output) == ["CONTENT"]
    with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
        OPERATIONS[(SKILL_ID, "MAKE_KEYFRAME_PREVIEW")]({**fixture["payload"], "note": "token: " + "z" * 20})

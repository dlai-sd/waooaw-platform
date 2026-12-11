"""Skill SB, storyboard and low-cost preview maker: a text sketch, a keyframe preview on the cost ladder, the final release request for skill 8, and the ladder read-back."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §Skill SB (SK-SB-R001 to SK-SB-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R127 to WC218-R141
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_studio_e import (
    ARTIFACT_ID,
    Request,
    add_standing,
    approved_reference,
    artifact_of,
    common_payload,
    compact_ledger,
    cost_stop,
    credit_read,
    estimate_read,
    independent,
    not_ready_result,
    pending,
    policy_read,
    prediction_of,
    render_handles,
    say,
    screening_carry,
    staged,
    stopped,
    text_problem,
    trim_index,
)
from .skill_wave3_common import (
    CHANNELS,
    Results,
    clean_text,
    context_request,
    credit_request,
    entries,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    result_body,
)
from .skill_wave4f_common import BEFORE_AFTER, build_index, claim_hit, policy_args, review_result, text_figures
from .skills import SkillInputDenied

SKILL_ID = "STORYBOARD_AND_PREVIEW"
L4_LAYER = "skill_storyboard@1"
HORIZON_DAYS = 14
METRIC = "final_first_time_acceptance"
MAX_SCENES = 6
MAX_ROUND = 5
DRAW, PREVIEW, FINAL, REVIEW = (
    "DRAW_STORYBOARD_SKETCH",
    "MAKE_KEYFRAME_PREVIEW",
    "PREPARE_FINAL_ESTIMATE",
    "REVIEW_LADDER_RESULTS",
)
KINDS = {DRAW: "STORYBOARD_SKETCH", PREVIEW: "KEYFRAME_PREVIEW", FINAL: "FINAL_RELEASE", REVIEW: "LADDER_RESULTS_REVIEW"}
# What the plan may call simple only when it is a single still image (BA record 8.2); every other kind is never simple.
ITEM_KINDS = frozenset({"image", "clip", "avatar", "voice", "ad_creative", "print"})
ASPECTS = frozenset({"1:1", "4:5", "9:16", "16:9"})
STANDING_LIMITS = ["acceptance_history_unread"]
TOOLS = {
    DRAW: frozenset({"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"}),
    PREVIEW: frozenset({"credit.estimate", "media.estimate", "media.render", "policy.check"}),
    FINAL: frozenset({"media.estimate", "credit.estimate", "policy.check"}),
    REVIEW: frozenset({"ledger.read", "context.read", "credit.estimate", "llm.complete"}),
}


# ------------------------------------------------------------------------------------------------ input
def _mappings(value: Any, limit: int) -> list[Mapping[str, Any]]:
    return [entry for entry in value[:limit] if isinstance(entry, Mapping)] if isinstance(value, list) else []


def _whole(value: Any, low: int, high: int) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else None


def _script(raw: Any) -> dict[str, Any] | None:
    """The approved script as the platform passes it in: its scenes in order, the words on screen and the day she approved it."""
    ref = approved_reference(raw)
    approved_at = clean_text(raw.get("approvedAt"), 40) if isinstance(raw, Mapping) else None
    if ref is None or approved_at is None or not isinstance(raw, Mapping):
        return None
    scenes: list[dict[str, Any]] = []
    for entry in _mappings(raw.get("scenes"), MAX_SCENES):
        description, seconds = clean_text(entry.get("description"), 200), _whole(entry.get("seconds"), 1, 30)
        if entry.get("scene") != len(scenes) + 1 or description is None or seconds is None:
            return None
        scenes.append({"scene": len(scenes) + 1, "seconds": seconds, "description": description})
    numbers = {scene["scene"] for scene in scenes}
    on_screen = [
        {"scene": entry["scene"], "text": text}
        for entry in _mappings(raw.get("onScreenText"), 12)
        if entry.get("scene") in numbers and (text := clean_text(entry.get("text"), 80)) is not None
    ]
    if not scenes:
        return None
    return {**ref, "scenes": scenes, "onScreenText": on_screen, "approvedAt": approved_at}


def _sketch(raw: Any) -> dict[str, Any] | None:
    """The approved sketch: its key, the script it was drawn from, its artifact and the words of its frames."""
    ref, artifact = approved_reference(raw), artifact_of(raw)
    script_ref = clean_text(raw.get("scriptRef"), 120) if isinstance(raw, Mapping) else None
    if ref is None or artifact is None or script_ref is None or not isinstance(raw, Mapping):
        return None
    frames = [text for entry in _mappings(raw.get("frames"), MAX_SCENES) if (text := clean_text(entry.get("layoutText"), 300))]
    return {"key": ref["key"], "scriptRef": script_ref, "artifact": artifact, "frameTexts": frames}


def _preview(raw: Any) -> dict[str, Any] | None:
    ref, artifact = approved_reference(raw), artifact_of(raw)
    if ref is None or artifact is None or not isinstance(raw, Mapping):
        return None
    sketch_ref = clean_text(raw.get("sketchRef"), 120)
    return {"key": ref["key"], "sketchRef": sketch_ref, "artifact": artifact}


def _item(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping) or raw.get("kind") not in ITEM_KINDS:
        return None
    variants = _whole(raw.get("variants"), 1, 20)
    return {"kind": raw["kind"], "variants": variants or 1, "personLike": raw.get("personLike") is True}


def effective_simple(payload: Mapping[str, Any]) -> bool:
    """Simple only when the platform's plan marks it and the item is a single still image without a person-like figure.

    The skill never marks an item simple, and a mark on a clip, avatar, voice, ad creative, print piece, a person-like image
    or an item with more than one variant is ignored (BA record 8.2).
    """
    subject = payload.get("item")
    return (
        payload.get("planSimple") is True
        and isinstance(subject, Mapping)
        and subject["kind"] == "image"
        and subject["variants"] == 1
        and not subject["personLike"]
    )


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = common_payload(payload, operation, L4_LAYER)
        channel = payload.get("channel", "instagram")
        if channel not in CHANNELS:
            raise SkillInputDenied("DMA_SB_CHANNEL_INVALID")
        clean["channel"] = channel
        clean["script"] = _script(payload.get("script"))
        if operation == REVIEW:
            return clean
        kit = payload.get("kit")
        kit_ref = clean_text(kit.get("ref"), 120) if isinstance(kit, Mapping) and kit.get("approved") is True else None
        clean["kit"] = kit_ref
        clean["sketch"] = _sketch(payload.get("sketch"))
        if operation == DRAW:
            return clean
        clean["preview"] = _preview(payload.get("preview"))
        clean["item"] = _item(payload.get("item"))
        clean["planSimple"] = payload.get("planSimple") is True
        clean["brief"] = artifact_of(payload.get("brief"))
        clean["round"] = _whole(payload.get("roundNumber", 1), 1, MAX_ROUND)
        if clean["round"] is None:
            raise SkillInputDenied("DMA_SB_ROUND_INVALID")
        consent = payload.get("likenessConsentId")
        clean["consent"] = consent if isinstance(consent, str) and ARTIFACT_ID.fullmatch(consent) else None
        yes = payload.get("ownerYesFor")
        clean["ownerYesFor"] = yes if isinstance(yes, str) and yes.strip() and len(yes) <= 64 else None
        aspect = payload.get("aspect")
        clean["aspect"] = aspect if aspect in ASPECTS else None
        return clean

    return validate


# ------------------------------------------------------------------------------------------------ gates
def _on_screen_words(payload: Mapping[str, Any]) -> list[str]:
    script, sketch = payload["script"], payload.get("sketch")
    return [*(entry["text"] for entry in script["onScreenText"]), *(sketch["frameTexts"] if sketch else [])]


def _claim_in_text(payload: Mapping[str, Any]) -> str:
    """A claim, a before-and-after or a figure that is not in the approved script, in the words on screen: no costly step then."""
    words = _on_screen_words(payload)
    owned = set(text_figures(*(entry["text"] for entry in payload["script"]["onScreenText"])))
    if any(claim_hit(word) or BEFORE_AFTER.search(word) for word in words):
        return "claim_banned"
    return "figure_not_owner" if any(figure not in owned for figure in text_figures(*words)) else ""


def _gate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any] | None]:
    kind = KINDS[operation]

    def gate(payload: dict[str, Any]) -> dict[str, Any] | None:
        """Readiness without a tool: an approved script always; for a preview or a final also the chain of approvals."""
        script = payload["script"]
        if script is None:
            return not_ready_result(kind, "script_not_approved", "ask.approve_script")
        if operation in {DRAW, REVIEW}:
            return None
        if payload["kit"] is None:
            return not_ready_result(kind, "kit_missing", "ask.approve_kit")
        item_subject = payload["item"]
        if item_subject is not None and item_subject["personLike"] and payload["consent"] is None:
            return not_ready_result(kind, "consent_missing", "ask.likeness_consent")
        sketch = payload["sketch"]
        skipped = sketch is None and effective_simple(payload)
        if sketch is None and not skipped:
            return not_ready_result(kind, "sketch_not_approved", "ask.approve_sketch")
        if sketch is not None and sketch["scriptRef"] != script["key"]:
            # A changed script voids the sketch and every yes given to it; an old yes is never reused.
            return not_ready_result(kind, "sketch_stale", "ask.redraw_sketch")
        if operation == PREVIEW and skipped and payload["brief"] is None:
            return not_ready_result(kind, "brief_missing", "ask.approve_brief")
        if operation == FINAL:
            held = _final_chain(kind, payload, sketch)
            if held is not None:
                return held
        problem = _claim_in_text(payload)
        if problem:
            return stopped(kind, "limit.claim_in_text", {"code": problem}, problem, item("ask.change_frame_text"))
        return None

    return gate


def _final_chain(kind: str, payload: Mapping[str, Any], sketch: Mapping[str, Any] | None) -> dict[str, Any] | None:
    preview = payload["preview"]
    if preview is None:
        return not_ready_result(kind, "preview_not_approved", "ask.approve_preview")
    if preview["sketchRef"] != (sketch["key"] if sketch else None):
        return not_ready_result(kind, "preview_stale", "ask.make_new_preview")
    return None


# ------------------------------------------------------------------------------------------------ plans
def _count(payload: Mapping[str, Any]) -> int:
    return len(payload["script"]["scenes"])


def _plan_draw(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    return [
        context_request(request, ["brand", "facts"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
    ]


def _checked_text(payload: Mapping[str, Any]) -> str:
    return " ".join(_on_screen_words(payload))[:10000] or "none"


def _plan_preview(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    sketch, count = payload["sketch"], _count(payload)
    ladder: dict[str, Any] = {
        "rung": "preview",
        "approvedSketchArtifactId": sketch["artifact"]["artifactId"] if sketch else None,
        "retryNumber": payload["round"] - 1,
    }
    if sketch is None:
        ladder["simple"] = True
    brief = (sketch["artifact"] if sketch else payload["brief"])["artifactId"]
    requests = [
        request(
            "credit.estimate",
            {"items": [{"componentId": "media.image", "units": count}], "ladder": ladder},
            "none", "estimate of this preview round before any render", True, "e",
        ),
        request(
            "media.estimate",
            {"kind": "image", "count": count, "rung": "preview", "briefArtifactId": brief},
            "none", "estimate of the preview images", True, "x",
        ),
        request(
            "policy.check",
            policy_args(payload["language"], payload["channel"], _checked_text(payload), "claims.domain,ai.label"),
            "none", "brand and claims check on the words on screen before the costly step", False, "p",
        ),
    ]  # fmt: skip
    return requests


def _plan_final(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    count = _count(payload)
    ladder = {"rung": "final", "approvedPreviewArtifactId": payload["preview"]["artifact"]["artifactId"], "retryNumber": 0}
    return [
        request(
            "credit.estimate",
            {"items": [{"componentId": "media.image", "units": count}], "ladder": ladder},
            "none", "estimate of the final render, priced for skill 8", True, "e",
        ),
        request(
            "media.estimate",
            {"kind": "image", "count": count, "rung": "final", "briefArtifactId": payload["preview"]["artifact"]["artifactId"]},
            "none", "estimate of the final images", True, "x",
        ),
        request(
            "policy.check",
            policy_args(payload["language"], payload["channel"], _checked_text(payload), "claims.domain,ai.label,likeness.consent"),
            "none", "brand, claims, label and consent check before the final is priced as ready", False, "p",
        ),
    ]  # fmt: skip


def _plan_review(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    return [ledger_request(request, SKILL_ID, True), context_request(request, ["goals", "facts"]), credit_request(request, "mid")]


# ------------------------------------------------------------------------------------------------ DRAW_STORYBOARD_SKETCH
def _kit_colours(context: Mapping[str, Any] | None) -> dict[str, str]:
    """The colour names of the owner's kit, as `brand` facts with key `kit_colour`: name (lower case) to the fact's id."""
    return {
        str(entry["value"]).lower(): str(entry["id"])
        for entry in entries(context, "brand")
        if entry.get("key") == "kit_colour" and isinstance(entry.get("value"), str)
    }


def _advance_draw(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    kind = KINDS[DRAW]
    script = payload["script"]
    if stage == 1:
        decision, _ = credit_read(res.get("credit"))
        if decision != "PROCEED":
            return cost_stop(kind, decision)
        context = res.get("context")
        ledger = independent(res.get("ledger"))
        proof = {"id": script["key"], "provenance": "OWNER", "observedAt": script["approvedAt"]}
        index = trim_index(build_index({"context": context or {}, "ledger": ledger or {}}, ("brand", "facts"), [proof]))
        index[script["key"]] = proof
        colours = _kit_colours(context)
        state = {"index": index, "colours": colours, **screening_carry(context)}
        text = f"operation={DRAW}; script={script['key']}; scenes={_count(payload)}; kit_colours={','.join(sorted(colours))}"
        return pending([model_request(request, payload, "mid", text)], state)
    if stage == 2:
        return _draw_step(payload, res, carry, request)
    return _draw_final(payload, res, carry)


def _draw_step(payload: dict[str, Any], res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    kind, script = KINDS[DRAW], payload["script"]
    parsed = model_json(res.get("model"))
    if parsed is None:
        code = str((res.get("model") or {}).get("errorCode") or "no_result")[:64]
        return stopped(kind, "limit.model_unavailable", {"code": code}, "model_unavailable")
    withheld: list[str] = []
    drawn: dict[int, dict[str, Any]] = {}
    for entry in _mappings(parsed.get("frames"), MAX_SCENES * 2):
        number = entry.get("scene")
        layout, area = clean_text(entry.get("layoutText"), 300), clean_text(entry.get("textArea"), 60)
        if not isinstance(number, int) or number in drawn or not 1 <= number <= _count(payload) or layout is None or area is None:
            withheld.append("frame_invalid")
            continue
        raw_names = entry.get("colourNames")
        names = [name for name in (clean_text(raw, 40) for raw in (raw_names[:6] if isinstance(raw_names, list) else [])) if name]
        kept = [name for name in names if name.lower() in carry["colours"]]
        if len(kept) < len(names):
            withheld.append("colour_not_kit")
        drawn[number] = {
            "scene": number,
            "layoutText": layout,
            "seconds": script["scenes"][number - 1]["seconds"],
            "colourNames": kept,
            "textArea": area,
        }
    notes = clean_text(parsed.get("notes"), 300) or ""
    if len(drawn) != _count(payload):
        withheld.append("frame_missing")
        message = say(unknown=[item("limit.sketch_withheld", {"code": "frame_missing"})], next_step="sketch.try_again")
        return result_body(
            KINDS[DRAW], "PARTIAL", [], ["frame_missing"], message, [{"code": code} for code in dict.fromkeys(withheld)]
        )
    frames = [drawn[number] for number in sorted(drawn)]
    problem = text_problem(
        [*(frame["layoutText"] for frame in frames), notes], carry, payload["language"], parsed.get("language")
    )
    if problem:
        message = say(unknown=[item("limit.sketch_withheld", {"code": problem})], next_step="sketch.try_again")
        return result_body(kind, "PARTIAL", [], [problem], message, [{"code": problem}])
    used = {name.lower() for frame in frames for name in frame["colourNames"]}
    evidence = [
        carry["index"][script["key"]],
        *(carry["index"][carry["colours"][name]] for name in sorted(used) if carry["colours"][name] in carry["index"]),
    ]
    prediction, reason = prediction_of(
        parsed.get("prediction"), carry["index"], METRIC, HORIZON_DAYS, SKILL_ID, DRAW, script["key"]
    )
    sketch = {
        "type": "SKETCH",
        "scriptRef": script["key"],
        "frames": frames,
        "kitRef": payload["kit"],
        "notes": notes,
        "evidence": evidence,
        "limitations": [*STANDING_LIMITS, *([] if payload["kit"] else ["kit_text_only"])],
        "policyVerdict": None,
        **model_info(res.get("model")),
    }
    text = " ".join([frame["layoutText"] for frame in frames] + [notes])[:10000]
    check = request(
        "policy.check",
        policy_args(payload["language"], payload["channel"], text, "claims.domain"),
        "none",
        "check the exact sketch words",
        False,
        "p",
    )
    return pending([check], {**carry, "sketch": sketch, "prediction": prediction, "reason": reason, "withheld": withheld})


def _draw_final(payload: dict[str, Any], res: Results, carry: dict[str, Any]) -> dict[str, Any]:
    kind, script = KINDS[DRAW], payload["script"]
    state, verdict, _ = policy_read(res.get("policy"))
    withheld = [{"code": code} for code in dict.fromkeys(carry["withheld"])]
    if state == "HELD":
        message = say(unknown=[item("limit.policy_held", {"verdict": verdict.lower()})], next_step="sketch.try_again")
        return result_body(kind, "PARTIAL", [], ["policy_held"], message, [*withheld, {"code": "policy_held"}])
    sketch: dict[str, Any] = dict(carry["sketch"])
    limitations = list(sketch["limitations"])
    if state == "PASS":
        sketch["policyVerdict"] = "PASS"
    else:
        limitations.append("claims_unchecked")
    sketch["limitations"] = limitations
    layout_key = _key("sketch", script["key"], *(frame["layoutText"] for frame in sketch["frames"]))
    node = {
        "proposalKey": layout_key,
        "kind": "CONTENT",
        "title": "Storyboard sketch",
        "body": sketch["frames"][0]["layoutText"],
        "payload": sketch,
    }
    prediction = carry["prediction"]
    if prediction is None:
        limitations.append(carry["reason"] or "prediction_nei")
    refs = [script["key"], *(entry["id"] for entry in sketch["evidence"][1:])]
    unknown = [item("nei.past_acceptance")]
    if not payload["kit"]:
        unknown.append(item("nei.kit_text_only"))
    if state != "PASS":
        unknown.append(item("limit.claims_unchecked"))
    if prediction is None:
        unknown.append(item("nei.prediction"))
    message = say(
        observed=[item("sketch.drawn", {"frames": len(sketch["frames"])}, refs[:3])],
        unknown=unknown,
        ask=item("ask.change_frame"),
        next_step="sketch.approve_or_change",
        options=["option.approve", "option.change", "option.stop"],
        refs=refs,
    )
    proposals = [*([prediction] if prediction else []), node]
    return result_body(kind, "COMPLETE" if prediction else "PARTIAL", proposals, [*dict.fromkeys(limitations)], message, withheld)


# ------------------------------------------------------------------------------------------------ MAKE_KEYFRAME_PREVIEW
def _advance_preview(
    payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request
) -> dict[str, Any]:
    kind = KINDS[PREVIEW]
    if stage == 1:
        decision, credit_ref = credit_read(res.get("credit"))
        if decision == "NEEDS_OWNER_YES" and credit_ref is not None and payload["ownerYesFor"] == credit_ref:
            decision = "PROCEED"  # her yes was given to this very estimate; a yes to an earlier one never matches
        if decision != "PROCEED":
            return cost_stop(kind, decision)
        cleared, estimate_ref = estimate_read(res.get("estimate"))
        if not cleared:
            return stopped(kind, "limit.estimate_missing", {}, "estimate_missing")
        state, verdict, _ = policy_read(res.get("policy"))
        if state == "HELD":
            return stopped(kind, "limit.policy_held", {"verdict": verdict.lower()}, "policy_held", item("ask.change_frame_text"))
        sketch = payload["sketch"]
        artifact = sketch["artifact"] if sketch else payload["brief"]
        brief: dict[str, Any] = {
            "artifactId": artifact["artifactId"],
            "digest": artifact["digest"],
            "theme": (payload["script"].get("title") or "keyframes")[:200],
        }
        if payload["aspect"]:
            brief["aspect"] = payload["aspect"]
        args = {
            "rung": "preview",
            "kind": "image",
            "count": _count(payload),
            "brief": brief,
            "approvedSketchArtifactId": sketch["artifact"]["artifactId"] if sketch else None,
            "rights": {"usesPersonLikeness": bool(payload["consent"]), "likenessConsentId": payload["consent"]},
        }
        render = request("media.render", args, "media_image", "keyframe images at the preview rung only", True, "r")
        return pending([render], {"estimateRef": estimate_ref, "state": state})
    handles, limit, job = render_handles(res.get("render"))
    if not handles:
        return stopped(kind, "limit.media_error", {"code": limit}, limit)
    sketch = payload["sketch"]
    scenes = [scene["scene"] for scene in payload["script"]["scenes"]]
    keyframes = [{"scene": scene, **handle} for scene, handle in zip(scenes, handles, strict=False)]
    limitations = ["voice_vendor_off", *(["keyframes_short"] if len(keyframes) < len(scenes) else [])]
    if carry["state"] != "PASS":
        limitations.append("claims_unchecked")
    preview = {
        "type": "PREVIEW",
        "sketchRef": sketch["key"] if sketch else None,
        "scriptRef": payload["script"]["key"],
        "keyframes": keyframes,
        "roundNumber": payload["round"],
        "estimateRef": carry["estimateRef"],
        "narration": "not available",
        "checkState": "PASS" if carry["state"] == "PASS" else "NOT_CHECKED",
        "limitations": limitations,
    }
    if job:
        preview["jobRef"] = job
    refs = [payload["script"]["key"], *([sketch["key"]] if sketch else []), *([job] if job else [])]
    unknown = [item("preview.narration_not_available"), item("nei.final_match")]
    if carry["state"] != "PASS":
        unknown.append(item("limit.claims_unchecked"))
    message = say(
        observed=[item("preview.ready", {"keyframes": len(keyframes), "round": payload["round"]}, refs[:3])],
        unknown=unknown,
        next_step="preview.look",
        options=["option.approve", "option.one_more_round", "option.stop"],
        refs=refs,
    )
    node = {
        "proposalKey": _key(
            "preview", payload["script"]["key"], str(payload["round"]), *(frame["assetId"] for frame in keyframes)
        ),
        "kind": "CONTENT",
        "title": "Keyframe preview",
        "body": f"Round {payload['round']}",
        "payload": preview,
    }
    return result_body(kind, "COMPLETE" if len(keyframes) == len(scenes) else "PARTIAL", [node], limitations, message)


# ------------------------------------------------------------------------------------------------ PREPARE_FINAL_ESTIMATE
def _advance_final(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    kind = KINDS[FINAL]
    decision, _ = credit_read(res.get("credit"))
    if decision not in {"PROCEED", "NEEDS_OWNER_YES"}:
        return cost_stop(kind, decision)
    cleared, estimate_ref = estimate_read(res.get("estimate"))
    if not cleared:
        return stopped(kind, "limit.estimate_missing", {}, "estimate_missing")
    state, verdict, verdict_ref = policy_read(res.get("policy"))
    if state == "HELD":
        return stopped(kind, "limit.policy_held", {"verdict": verdict.lower()}, "policy_held", item("ask.change_frame_text"))
    if state != "PASS" or verdict_ref is None:
        # The final is the costly step: a check that did not answer is never reported as passed.
        return stopped(kind, "limit.check_not_passed", {}, "check_unavailable")
    sketch, preview = payload["sketch"], payload["preview"]
    request_payload = {
        "type": "FINAL_RELEASE_REQUEST",
        "previewRef": preview["key"],
        "sketchRef": sketch["key"] if sketch else None,
        "scriptRef": payload["script"]["key"],
        "estimateRef": estimate_ref,
        "checkVerdictRef": verdict_ref,
        "approvedArtifactIds": {
            "preview": preview["artifact"]["artifactId"],
            "sketch": sketch["artifact"]["artifactId"] if sketch else None,
        },
        "needsOwnerYes": decision == "NEEDS_OWNER_YES",
        "limitations": ["final_by_skill_8"],
    }
    node = {
        "proposalKey": _key("final-release", preview["key"], str(estimate_ref)),
        "kind": "CONTENT",
        "title": "Release request for the final",
        "body": "The approved preview, sketch and script, named for the final render.",
        "payload": request_payload,
    }
    refs = [str(estimate_ref), verdict_ref, preview["key"]]
    message = say(
        observed=[item("final.checks_passed", {"count": 1}, refs[:3])],
        unknown=[item("nei.final_match")],
        ask=item("ask.go_for_final"),
        next_step="final.say_go",
        options=["option.go", "option.change", "option.stop"],
        refs=refs,
    )
    return result_body(kind, "COMPLETE", [node], ["final_by_skill_8"], message)


# ------------------------------------------------------------------------------------------------ REVIEW_LADDER_RESULTS
def _advance_review(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    if stage == 1:
        ledger = independent(res.get("ledger"))
        if not ledger_ready(ledger):
            return _read_back(payload, {"ledger": ledger or {}, "credit": res.get("credit") or {}})
        decision, _ = credit_read(res.get("credit"))
        if decision != "PROCEED":
            return cost_stop(KINDS[REVIEW], decision)
        state = {"ledger": compact_ledger(ledger), "credit": {"status": "OK", "data": {"decision": "PROCEED"}}}
        return pending([model_request(request, payload, "mid", f"operation={REVIEW}")], state)
    return _read_back(payload, {"ledger": carry["ledger"], "credit": carry["credit"], "model": res.get("model") or {}})


def _read_back(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    """Ledger first; thin data says "not enough data", records no lesson and proposes no skipped rung."""
    body = review_result(
        payload, res, skill_id=SKILL_ID, kind=KINDS[REVIEW], finding_type="LADDER_FINDING", known={"review"}, ask_key="review",
        nei=("nei.past_acceptance",), thin_nei=(),
    )  # fmt: skip
    return add_standing(body, [], STANDING_LIMITS)


_DRAW, _DRAW_STEPS = staged(DRAW, _validate(DRAW), _gate(DRAW), _plan_draw, _advance_draw, TOOLS[DRAW])
_PREVIEW, _PREVIEW_STEPS = staged(PREVIEW, _validate(PREVIEW), _gate(PREVIEW), _plan_preview, _advance_preview, TOOLS[PREVIEW])
_FINAL, _FINAL_STEPS = staged(FINAL, _validate(FINAL), _gate(FINAL), _plan_final, _advance_final, TOOLS[FINAL])
_REVIEW, _REVIEW_STEPS = staged(REVIEW, _validate(REVIEW), _gate(REVIEW), _plan_review, _advance_review, TOOLS[REVIEW])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, DRAW): _DRAW,
    (SKILL_ID, PREVIEW): _PREVIEW,
    (SKILL_ID, FINAL): _FINAL,
    (SKILL_ID, REVIEW): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, DRAW): _DRAW_STEPS,
    (SKILL_ID, PREVIEW): _PREVIEW_STEPS,
    (SKILL_ID, FINAL): _FINAL_STEPS,
    (SKILL_ID, REVIEW): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, DRAW): {"PREDICTION": "PREDICTION_RANGE", "CONTENT": "SKETCH"},
    (SKILL_ID, PREVIEW): {"CONTENT": "PREVIEW"},
    (SKILL_ID, FINAL): {"CONTENT": "FINAL_RELEASE_REQUEST"},
    (SKILL_ID, REVIEW): {"FINDING": "LADDER_FINDING", "LESSON": "LEDGER_LESSON"},
}

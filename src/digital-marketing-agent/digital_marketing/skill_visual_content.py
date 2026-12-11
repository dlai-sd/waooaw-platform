"""Skill 8, video and visual content: a media brief, the final picture through the platform's ladder, the file for the post and the read-back of results."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §6 Skill 8 (SK-8-R001 to SK-8-R016)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R142 to WC218-R157
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .owner_message import item
from .skill_wave3_common import (
    Results,
    clean_text,
    cite,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    finding_proposal,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    payload_language,
    pinned_layers,
    result_body,
)
from .skill_wave4f_common import (
    COUNSEL_NOT_REVIEWED,
    brand_rules,
    build_index,
    fact_keys,
    guard_payload,
    owner_numbers,
    prediction_for,
    read_observation,
    requested_sources,
    review_result,
    standing_gaps,
)
from .skill_wave6f_common import (
    ASPECTS,
    BLOCKED_KINDS,
    HANDLE,
    IMAGE,
    MEDIA_ERRORS,
    MUSIC,
    RELEASE_BLOCKERS,
    Next,
    artifacts_of,
    as_list,
    checked,
    content_proposal,
    decision_of,
    estimate_code,
    estimate_ref,
    handle_of,
    item_is_simple,
    kit_view,
    ladder_args,
    ladder_gap,
    media_credit_request,
    media_estimate_request,
    media_limit,
    not_ready,
    observe_call,
    only_allow,
    payload_channel,
    person_requested,
    plain_token,
    policy_call,
    read_render,
    refusal,
    render_request,
    rule_set_of,
    screened,
    staged,
    text_refusal,
    whole,
)
from .skills import SkillInputDenied

SKILL_ID = "VISUAL_AND_VIDEO_CONTENT"
L4_LAYER = "skill_visual_producer@1"
HORIZON_DAYS = 14
METRICS = ("first_time_acceptance",)
KINDS = frozenset({IMAGE, "clip", "avatar", "voice"})
TARGET_SKILLS = frozenset({"4", "5"})
OBSERVED_SOURCES = ("instagram.connected_media", "youtube.public")
POLICY_CHECKS = "claims.domain,ai.label,likeness.consent"
_YOUTUBE = re.compile(r"[A-Za-z0-9_.@-]{1,60}")
_TAG = re.compile(r"[A-Za-z0-9_]{2,30}")
_NATIVE_CHECK = ("mr", "hi")
_NO_QUESTION = "none_needed"
_KEEP = ("toolResults",)


# ------------------------------------------------------------------------------------------------ input
def _request(payload: Mapping[str, Any]) -> dict[str, Any]:
    raw = payload.get("request", {})
    if not isinstance(raw, Mapping):
        raise SkillInputDenied("DMA_V8_REQUEST_INVALID")
    kind, count = raw.get("kind", IMAGE), whole(raw.get("count", 1), 1, 10)
    aspect, theme = raw.get("aspect"), raw.get("theme")
    variants = whole(raw["variants"], 1, 10) if raw.get("variants") is not None else None
    if kind not in KINDS or count is None or (aspect is not None and aspect not in ASPECTS):
        raise SkillInputDenied("DMA_V8_REQUEST_INVALID")
    if (theme is not None and clean_text(theme, 200) is None) or (raw.get("variants") is not None and variants is None):
        raise SkillInputDenied("DMA_V8_REQUEST_INVALID")
    notes = raw.get("notes")
    if notes is not None and clean_text(notes, 300) is None:
        raise SkillInputDenied("DMA_V8_REQUEST_INVALID")
    return {
        "kind": kind,
        "count": count,
        "aspect": aspect,
        "theme": clean_text(theme, 200) if theme is not None else None,
        "notes": notes,
        "variants": variants,
        "subject": plain_token(raw.get("subject")),
        "music": raw.get("music") is True,
    }


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_V8_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["channel"] = payload_channel(payload, "instagram")
        clean["artifacts"] = artifacts_of(payload)
        clean["simple"] = item_is_simple(payload)
        clean["request"] = _request(payload)
        clean["asOf"] = clean_text(payload.get("asOf"), 40)
        clean["itemRef"] = (
            payload["itemRef"] if isinstance(payload.get("itemRef"), str) and HANDLE.fullmatch(payload["itemRef"]) else None
        )
        clean["retryNumber"] = whole(payload.get("retryNumber", 0), 0, 10) or 0
        clean["ownerYes"] = payload.get("ownerYes") is True
        clean["usesLikeness"] = payload.get("usesPersonLikeness") is True or payload.get("likenessConsentId") is not None
        clean["observations"] = requested_sources(payload)
        clean["instagramConnected"] = payload.get("instagramConnected") is True
        channel = payload.get("youtubeChannel")
        clean["youtubeChannel"] = channel if isinstance(channel, str) and _YOUTUBE.fullmatch(channel) else None
        clean["allowance"] = (
            whole((payload.get("allowance") or {}).get("previewVariants"), 1, 10)
            if isinstance(payload.get("allowance"), Mapping)
            else None
        )
        asset = payload.get("asset")
        clean["asset"] = asset if isinstance(asset, Mapping) else None
        target = payload.get("targetSkill", "4")
        if target not in TARGET_SKILLS:
            raise SkillInputDenied("DMA_V8_TARGET_INVALID")
        clean["targetSkill"] = target
        clean["aiLabelPlanned"] = payload.get("aiLabelPlanned") is True
        return clean

    return validate


def _model_text(operation: str, payload: Mapping[str, Any]) -> str:
    """Closed tokens only: the model is never sent a free-form image prompt."""
    request = payload["request"]
    parts = [f"operation={operation}", f"kind={request['kind']}", f"count={request['count']}", "rung=final"]
    if request["aspect"]:
        parts.append(f"aspect={request['aspect']}")
    if payload["itemRef"]:
        parts.append(f"itemRef={payload['itemRef']}")
    return "; ".join(parts)


def _asks_for_person(payload: Mapping[str, Any]) -> bool:
    request = payload["request"]
    return payload["usesLikeness"] or request["subject"] == "person" or person_requested(request["theme"], request["notes"])


def _request_refusal(payload: Mapping[str, Any]) -> str:
    """Why the owner's own wording of the idea is not used: an invented testimonial, a doctor, a before-and-after, a money figure."""
    request = payload["request"]
    return text_refusal(f"{request['theme'] or ''} {request['notes'] or ''}", visual=False)


def _gap(payload: Mapping[str, Any]) -> tuple[str, str] | None:
    """The approved artifacts a picture needs: the preview first, then the sketch unless the platform marked the item simple."""
    artifacts, simple = payload["artifacts"], payload["simple"]
    if ladder_gap("final", artifacts, simple):
        return "preview_missing", "ask.approve_preview_first"
    if ladder_gap("preview", artifacts, simple):
        return "sketch_missing", "ask.approve_sketch_first"
    return None


def _result_id(result: Any) -> str | None:
    value = result.get("id") if isinstance(result, Mapping) else None
    return value if isinstance(value, str) and value else None


def _not_available(kind: str, request_kind: str, estimate: Any, payload: Mapping[str, Any], known: set[str]) -> dict[str, Any]:
    """A clip, avatar or voice request: the platform's `vendor_not_enabled`, said plainly, with the image as the alternative."""
    code = estimate_code(estimate)
    reason = code if code in MEDIA_ERRORS else "vendor_not_enabled"
    ident, as_of = _result_id(estimate), payload["asOf"]
    refs = [ident] if ident else []
    evidence = [{"id": ident, "provenance": "OBSERVED", "observedAt": as_of}] if ident and as_of else []
    proposal = finding_proposal(
        "MEDIA_NOT_AVAILABLE", "Not available yet", f"A {request_kind} cannot be made yet; an image can be.", "NOT_AVAILABLE",
        request_kind, kind=request_kind, reason=reason, alternative=IMAGE, evidence=evidence, limitations=[reason],
    )  # fmt: skip
    message = checked(
        known,
        observed=[item("media.platform_answer", {"kind": request_kind, "reason": reason}, refs)] if refs else [],
        unknown=[item(f"limit.media.{reason}", {"kind": request_kind})],
        next_step=item("media.image_instead"),
        options=[item("option.use_image"), item("option.stop")],
        evidence_refs=refs,
    )
    return result_body(kind, "PARTIAL", [proposal], [reason], message)


def _early(kind: str, payload: Mapping[str, Any], res: Results, known: set[str]) -> dict[str, Any] | None:
    """What stops every operation before its own work: a person asked for, a kind not enabled, an unapproved rung, no kit."""
    if _asks_for_person(payload):
        return refusal(
            kind, "PARTIAL", "likeness_refused", [item("limit.likeness_consent_needed")], "likeness.use_a_scene", known
        )
    wording = _request_refusal(payload)
    if wording:
        return refusal(kind, "PARTIAL", wording, [item(f"limit.{wording}")], "brief.change_the_idea", known)
    if payload["request"]["kind"] in BLOCKED_KINDS:
        return _not_available(kind, payload["request"]["kind"], res.get("estimate"), payload, known)
    gap = _gap(payload)
    if gap is not None:
        return not_ready(kind, gap[0], gap[1], known, "gate.storyboard_first")
    if payload["operation"] == "RENDER_APPROVED_ITEM" and payload["artifacts"]["brief"] is None:
        return not_ready(kind, "brief_missing", "ask.approve_brief_first", known, "gate.brief_first")
    if payload["operation"] == "RENDER_APPROVED_ITEM" and _blocked_retry(payload):
        message = checked(
            known,
            unknown=[item("limit.retry_needs_yes")],
            ask=item("ask.second_retry_yes"),
            next_step=item("render.wait_for_yes"),
        )
        return result_body(kind, "PARTIAL", [], ["retry_needs_yes"], message)
    if not kit_view(res.get("context"))["present"]:
        return not_ready(kind, "kit_missing", "ask.brand_kit_first", known, "gate.brand_kit_first")
    return None


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _estimate_only(
    payload: Mapping[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """A clip or an avatar: the platform is asked once and answers; voice has no estimate kind and is stated without a call."""
    kind = payload["request"]["kind"]
    if kind == "voice":
        return [], {}
    requests = [media_estimate_request(request, kind, payload["request"]["count"], "final")]
    return requests, _ids(requests, "estimate")


# ------------------------------------------------------------------------------------------------ PROPOSE_MEDIA_BRIEF
KIND_BRIEF = "MEDIA_BRIEF_PROPOSALS"


def _plan_brief(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _asks_for_person(payload) or _request_refusal(payload):
        return [], {}
    if payload["request"]["kind"] in BLOCKED_KINDS:
        return _estimate_only(payload, request)
    if _gap(payload) is not None:
        return [], {}
    count = payload["request"]["count"]
    requests = [
        context_request(request, ["brand", "profile", "facts"]),
        ledger_request(request, SKILL_ID, False),
        media_credit_request(request, count, None, with_model=True),
        media_estimate_request(request, IMAGE, count, "final"),
        model_request(request, payload, "mid", _model_text("PROPOSE_MEDIA_BRIEF", payload)),
    ]
    return requests, _ids(requests, "context", "ledger", "credit", "estimate", "model")


def _brief_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    stop = _early(KIND_BRIEF, payload, res, known)
    if stop is not None:
        return stop
    req = payload["request"]
    if req["variants"] is not None and (payload["allowance"] is None or req["variants"] > payload["allowance"]):
        return refusal(
            KIND_BRIEF, "PARTIAL", "variants_over_plan", [item("limit.variants_over_allowance")], "brief.fewer_variants", known
        )
    decision, _ = decision_of(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_BRIEF, credit_decision(res.get("credit")), [])
    code = estimate_code(res.get("estimate"))
    if code:
        limit, line = media_limit(code)
        return refusal(KIND_BRIEF, "PARTIAL", limit, [line], "media.review_limits", known)
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_BRIEF, res.get("model"), [])
    index = build_index(res, ("facts", "profile", "brand"))
    owned = owner_numbers(entries(context, "facts"))
    theme, why = screened(parsed.get("theme"), 200, language=payload["language"], rules=brand_rules(context), owned=owned)
    withheld: list[dict[str, str]] = []
    if theme is None and req["theme"] is not None:
        theme = req["theme"]
    elif theme is None:
        withheld.append({"code": why})
    evidence = cite(index, parsed.get("evidenceIds"))
    if theme is None or evidence is None:
        if theme is not None:
            withheld.append({"code": "evidence_missing"})
        message = checked(known, unknown=[item("nei.brief_withheld")], next_step=item("brief.add_evidence"))
        return result_body(KIND_BRIEF, "PARTIAL", [], ["brief_withheld"], message, withheld)
    kit = kit_view(context)
    aspect = req["aspect"] or (parsed.get("aspect") if parsed.get("aspect") in ASPECTS else None)
    framings = [plain_token(value) for value in as_list(parsed.get("framings"))[:2]]
    framings = [value for value in framings if value]
    artifacts = payload["artifacts"]
    brief = content_proposal(
        "MEDIA_BRIEF", "Picture brief", f"One {IMAGE} brief for the owner to approve.", payload["itemRef"] or "item", theme,
        kind=IMAGE, count=req["count"], rung="final", theme=theme, style=kit["style"], aspect=aspect,
        approved={"itemRef": payload["itemRef"], "sketch": artifacts["sketch"], "preview": artifacts["preview"]},
        rights={"usesPersonLikeness": False, "likenessConsentId": None}, estimateRef=estimate_ref(res.get("estimate")),
        previewVariants=req["variants"], evidence=evidence, limitations=["clips_not_enabled"], modelUsed=model_info(res.get("model")),
        **COUNSEL_NOT_REVIEWED,
    )  # fmt: skip
    prediction, why_none = prediction_for(
        parsed.get("prediction"),
        index,
        METRICS,
        HORIZON_DAYS,
        SKILL_ID,
        "PROPOSE_MEDIA_BRIEF",
        ledger_ready(res.get("ledger")),
        "brief",
    )
    if why_none == "prediction_refused":
        withheld.append({"code": why_none})
    pending = {
        "brief": brief,
        "prediction": prediction,
        "why": why_none,
        "withheld": withheld,
        "known": sorted(known),
        "framings": framings,
        "music": req["music"] or bool(MUSIC.search(f"{req['theme'] or ''} {req['notes'] or ''}")),
        "refs": [entry["id"] for entry in evidence] + kit["refs"][:2],
        "estimate": _result_id(res.get("estimate")),
    }
    policy = policy_call(request, payload["channel"], payload["language"], theme, POLICY_CHECKS, "p1")
    return Next([policy], {"policy": policy["id"]}, pending)


def _brief_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = set(data["known"])
    held = only_allow(res.get("policy"))
    withheld = list(data["withheld"])
    limits = ["clips_not_enabled"]
    if held is not None:
        withheld.append({"code": held})
        message = checked(
            known,
            unknown=[item("limit.brief_held", {"code": held}), item("limit.clip_voice_not_enabled")],
            next_step=item("brief.change_the_idea"),
        )
        return result_body(KIND_BRIEF, "PARTIAL", [], [held], message, withheld)
    brief = data["brief"]
    brief["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get("policy"))})
    unknown = [item("limit.clip_voice_not_enabled"), item("nei.view_duration")]
    if data["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": data["why"]}))
        limits.append("prediction_nei")
    if data["music"]:
        unknown.append(item("limit.music_owner_supplied_only"))
    refs = list(dict.fromkeys([*data["refs"], *([data["estimate"]] if data["estimate"] else [])]))
    ask = (
        item("ask.framing_choice", {"first": data["framings"][0], "second": data["framings"][1]})
        if len(data["framings"]) == 2
        else None
    )
    message = checked(
        known,
        observed=[item("brief.idea_and_kit", {"count": len(data["refs"])}, data["refs"][:6])],
        unknown=unknown,
        ask=ask,
        next_step=item("brief.approve"),
        options=[item("option.approve"), item("option.change_one_thing"), item("option.stop")],
        evidence_refs=refs,
    )
    proposals = [*([data["prediction"]] if data["prediction"] else []), brief]
    return result_body(KIND_BRIEF, "PARTIAL" if withheld else "COMPLETE", proposals, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ RENDER_APPROVED_ITEM
KIND_RENDER = "MEDIA_RENDER"


def _blocked_retry(payload: Mapping[str, Any]) -> bool:
    """The one controlled retry is inside the allowance; a second needs the owner's yes before any call is built."""
    return payload["retryNumber"] >= 2 and not payload["ownerYes"]


def _plan_render(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _asks_for_person(payload) or _request_refusal(payload):
        return [], {}
    if payload["request"]["kind"] in BLOCKED_KINDS:
        return _estimate_only(payload, request)
    brief = payload["artifacts"]["brief"]
    if brief is None or _gap(payload) is not None or _blocked_retry(payload):
        return [], {}
    req = payload["request"]
    ladder = ladder_args("final", payload["artifacts"], payload["simple"], payload["retryNumber"])
    requests = [
        context_request(request, ["brand"]),
        media_credit_request(request, req["count"], ladder),
        media_estimate_request(request, IMAGE, req["count"], "final", brief["artifactId"]),
    ]
    names = ["context", "credit", "estimate"]
    if req["theme"]:
        requests.append(policy_call(request, payload["channel"], payload["language"], req["theme"], POLICY_CHECKS, "p"))
        names.append("policy")
    return requests, _ids(requests, *names)


def _render_decide(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = fact_keys(res.get("context"))
    stop = _early(KIND_RENDER, payload, res, known)
    if stop is not None:
        return stop
    brief = payload["artifacts"]["brief"]
    assert brief is not None
    decision, reason = decision_of(res.get("credit"))
    if decision == "DENY":
        limit, line = media_limit(reason if reason in MEDIA_ERRORS else "cost_not_cleared")
        step = "gate.storyboard_first" if limit == "ladder_not_satisfied" else "media.review_limits"
        return refusal(KIND_RENDER, "PARTIAL", limit, [line], step, known)
    if decision != "PROCEED":
        return cost_not_cleared(KIND_RENDER, credit_decision(res.get("credit")), [])
    code = estimate_code(res.get("estimate"))
    if code:
        limit, line = media_limit(code)
        return refusal(KIND_RENDER, "PARTIAL", limit, [line], "media.review_limits", known)
    if payload["request"]["theme"]:
        held = only_allow(res.get("policy"))
        if held is not None:
            message = checked(known, unknown=[item("limit.brief_held", {"code": held})], next_step=item("brief.change_the_idea"))
            return result_body(KIND_RENDER, "PARTIAL", [], [held], message, [{"code": held}])
    kit = kit_view(res.get("context"))
    req = payload["request"]
    render = render_request(
        request, "final", req["count"], brief, payload["artifacts"], theme=req["theme"], style=kit["style"], aspect=req["aspect"]
    )
    pending = {
        "known": sorted(known),
        "estimate": _result_id(res.get("estimate")),
        "briefRef": brief["artifactId"],
        "capacity": _capacity(res.get("credit")),
    }
    return Next([render], {"render": render["id"]}, pending)


def _capacity(credit: Any) -> str | None:
    """The platform's own plain words on what is left, passed on only when they hold no figure of money."""
    data = credit.get("data") if isinstance(credit, Mapping) else None
    text = (
        clean_text(data.get("remainingText"), 120)
        if isinstance(data, Mapping) and data.get("remainingText") is not None
        else None
    )
    return text if text is not None and not text_refusal(text) else None


def _render_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = set(data["known"])
    outcome = read_render(res.get("render"))
    code = outcome["code"]
    blocked = next((asset["labelState"] for asset in outcome["assets"] if asset["labelState"] in RELEASE_BLOCKERS), "")
    code = code or blocked
    if code:
        limit, line = media_limit(code)
        retry_left = code == "vendor_failed" and payload["retryNumber"] < 1
        ask = None if retry_left or code != "vendor_failed" else item("ask.second_retry_yes")
        step = "render.retry_once" if retry_left else "media.review_limits"
        message = checked(known, unknown=[line], ask=ask, next_step=item(step))
        return result_body(KIND_RENDER, "PARTIAL", [], [limit], message)
    as_of, result_id = payload["asOf"], _result_id(res.get("render"))
    evidence = [{"id": result_id, "provenance": "OBSERVED", "observedAt": as_of}] if result_id and as_of else []
    proposals = [
        content_proposal(
            "FINAL_ASSET", "Final picture", "The exact file to look at and approve.", asset["digest"], data["briefRef"],
            **({"jobId": outcome["jobId"]} if outcome["jobId"] else {}), assetId=asset["assetId"], digest=asset["digest"], kind=IMAGE,
            width=asset["width"], height=asset["height"], labelState=asset["labelState"], retriesUsed=outcome["retriesUsed"],
            briefRef=data["briefRef"], evidence=evidence, limitations=["file_not_compared"],
        )
        for asset in outcome["assets"]
    ]  # fmt: skip
    refs = [asset["digest"] for asset in outcome["assets"]] + ([outcome["jobId"]] if outcome["jobId"] else [])
    capacity = [item("capacity.remaining", {"text": data["capacity"]}, refs[:1])] if data["capacity"] else []
    message = checked(
        known,
        observed=[item("render.ready", {"count": len(proposals)}, refs[:6]), *capacity],
        unknown=[item("limit.cannot_compare_sketch")],
        next_step=item("render.approve_exact_file"),
        options=[item("option.approve"), item("option.one_change"), item("option.stop")],
        evidence_refs=refs,
    )
    return result_body(KIND_RENDER, "COMPLETE", proposals, ["file_not_compared"], message)


# ------------------------------------------------------------------------------------------------ PREPARE_ASSET_FOR_USE
KIND_USE = "ASSET_FOR_USE"


def _released(payload: Mapping[str, Any]) -> dict[str, Any] | None:
    """The approved file's handle as the platform returned it; None when the payload holds anything else."""
    return handle_of(payload["asset"]) if payload["asset"] is not None else None


def _asset_blocker(payload: Mapping[str, Any]) -> str:
    asset = payload["asset"]
    if not isinstance(asset, Mapping):
        return ""
    for value in (asset.get("state"), asset.get("labelState")):
        if isinstance(value, str) and value.lower() in RELEASE_BLOCKERS:
            return value.lower()
    return ""


def _plan_use(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _asset_blocker(payload) or _released(payload) is None or _gap(payload) is not None:
        return [], {}
    requests = [
        context_request(request, ["brand", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", f"operation=PREPARE_ASSET_FOR_USE; target={payload['targetSkill']}"),
    ]
    return requests, _ids(requests, "context", "credit", "model")


def _use_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    blocker = _asset_blocker(payload)
    if blocker:
        limit, line = media_limit(blocker)
        return refusal(KIND_USE, "PARTIAL", limit, [line], "media.review_limits", known)
    asset = _released(payload)
    if asset is None:
        return not_ready(KIND_USE, "asset_missing", "ask.approved_asset_first", known, "gate.asset_first")
    stop = _early(KIND_USE, payload, res, known)
    if stop is not None:
        return stop
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_USE, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_USE, res.get("model"), [])
    index = build_index(res, ("facts", "brand"))
    rules, owned = brand_rules(context), owner_numbers(entries(context, "facts"))
    alt, why = screened(parsed.get("altText"), 200, language=payload["language"], rules=rules, owned=owned)
    evidence = cite(index, parsed.get("evidenceIds"))
    withheld: list[dict[str, str]] = []
    if alt is None or evidence is None:
        withheld.append({"code": why if alt is None else "evidence_missing"})
        message = checked(known, unknown=[item("nei.alt_text_withheld")], next_step=item("asset.add_evidence"))
        return result_body(KIND_USE, "PARTIAL", [], ["alt_text_withheld"], message, withheld)
    captions: list[str] = []
    for raw in as_list(parsed.get("captions"))[:2]:
        caption, reason = screened(raw, 400, language=payload["language"], rules=rules, owned=owned)
        if caption is None:
            withheld.append({"code": reason})
        else:
            captions.append(caption)
    tags = [
        value
        for value in as_list(parsed.get("tags"))[:8]
        if isinstance(value, str) and _TAG.fullmatch(value) and not text_refusal(value)
    ]
    proposal = content_proposal(
        "MEDIA_ASSET_FOR_USE", "File for the post", "The approved file with its alt text, for the post.", asset["digest"],
        assetId=asset["assetId"], assetDigest=asset["digest"], altText=alt, tagSuggestions=list(dict.fromkeys(tags)),
        captionOptions=captions, aiLabelPlanned=payload["aiLabelPlanned"], labelState=asset["labelState"],
        targetSkill=payload["targetSkill"], provenance="INFERRED", evidence=evidence, limitations=["captions_unchecked"],
        modelUsed=model_info(res.get("model")), **COUNSEL_NOT_REVIEWED,
    )  # fmt: skip
    pending = {"proposal": proposal, "withheld": withheld, "known": sorted(known), "refs": [asset["digest"]], "asset": asset}
    text = " ".join([alt, *captions])
    check = policy_call(request, payload["channel"], payload["language"], text, "claims.domain,ai.label", "p1")
    return Next([check], {"policy": check["id"]}, pending)


def _use_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, withheld = set(data["known"]), list(data["withheld"])
    held = only_allow(res.get("policy"))
    if held is not None:
        withheld.append({"code": held})
        message = checked(known, unknown=[item("limit.caption_held", {"code": held})], next_step=item("asset.change_caption"))
        return result_body(KIND_USE, "PARTIAL", [], [held], message, withheld)
    proposal = data["proposal"]
    check_id = res.get("policy", {}).get("id") if isinstance(res.get("policy"), Mapping) else None
    proposal["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get("policy"))})
    refs = list(data["refs"]) + ([check_id] if isinstance(check_id, str) and check_id else [])
    unknown = [item("limit.ai_label_not_applied_by_skill")]
    if payload["language"].lower().startswith(_NATIVE_CHECK):
        unknown.append(item("nei.native_speaker_check"))
    captions = proposal["payload"]["captionOptions"]
    message = checked(
        known,
        observed=[
            item("asset.label_state", {"state": data["asset"]["labelState"]}, data["refs"]),
            item("alt.drafted", {}, data["refs"]),
        ],
        unknown=unknown,
        ask=item("ask.which_caption", {"count": len(captions)}) if len(captions) > 1 else None,
        next_step=item("asset.approve_for_post"),
        options=[item("option.approve"), item("option.edit_caption")],
        evidence_refs=refs,
    )
    return result_body(KIND_USE, "PARTIAL" if withheld else "COMPLETE", [proposal], ["captions_unchecked"], message, withheld)


# ------------------------------------------------------------------------------------------------ REVIEW_VISUAL_RESULTS
KIND_REVIEW = "VISUAL_RESULTS_REVIEW"


def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _gap(payload) is not None:
        return [], {}
    requests = [ledger_request(request, SKILL_ID, True), context_request(request, ["brand", "goals", "facts"])]
    names = ["ledger", "context"]
    if payload["instagramConnected"]:
        requests.append(observe_call(request, "instagram.connected_media", {"platform": "instagram"}, "oi"))
        names.append("observe_instagram")
    if payload["youtubeChannel"]:
        requests.append(observe_call(request, "youtube.public", {"channel": payload["youtubeChannel"]}, "oy"))
        names.append("observe_youtube")
    requests += [credit_request(request, "mid"), model_request(request, payload, "mid", "operation=REVIEW_VISUAL_RESULTS")]
    return requests, _ids(requests, *names, "credit", "model")


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = fact_keys(res.get("context"))
    stop = _early(KIND_REVIEW, payload, res, known)
    if stop is not None:
        return stop
    observed: list[dict[str, Any]] = []
    nei = ["nei.view_duration", "nei.competitor_creative", "nei.owner_uploads"]
    for source, name in (("instagram.connected_media", "observe_instagram"), ("youtube.public", "observe_youtube")):
        seen = read_observation(res.get(name), payload) if name in res else None
        if seen is not None and seen["ok"]:
            refs = [fact["ref"] for fact in seen["facts"]]
            observed.append(item("posting.rhythm", {"source": source, "count": len(seen["facts"])}, refs[:3]))
        elif seen is not None or (name == "observe_instagram" and payload["instagramConnected"]):
            nei.append("nei.posting_rhythm")
    _, gaps = standing_gaps([source for source in payload["observations"] if source not in OBSERVED_SOURCES])
    output = review_result(
        payload, res, skill_id=SKILL_ID, kind=KIND_REVIEW, finding_type="VISUAL_RESULTS_FINDING", known={*known, _NO_QUESTION},
        ask_key=_NO_QUESTION, nei=list(dict.fromkeys(nei)), thin_nei=["nei.style_effect"], observed=observed,
    )  # fmt: skip
    if gaps:
        output["ownerMessage"] = checked(
            known, observed=output["ownerMessage"]["observed"], unknown=[*output["ownerMessage"]["unknown"], *gaps][:8],
            ask=output["ownerMessage"]["ask"], next_step=output["ownerMessage"]["nextStep"],
            options=output["ownerMessage"]["options"], evidence_refs=output["ownerMessage"]["evidenceRefs"],
        )  # fmt: skip
        output["limitations"] = list(dict.fromkeys([*output["limitations"], "source_not_observable"]))
    return output


# ------------------------------------------------------------------------------------------------ the operations
_BRIEF, _BRIEF_STEPS = staged(
    "PROPOSE_MEDIA_BRIEF", _validate("PROPOSE_MEDIA_BRIEF"), _plan_brief, [_brief_assemble, _brief_finish]
)
_RENDER, _RENDER_STEPS = staged(
    "RENDER_APPROVED_ITEM", _validate("RENDER_APPROVED_ITEM"), _plan_render, [_render_decide, _render_finish]
)
_USE, _USE_STEPS = staged("PREPARE_ASSET_FOR_USE", _validate("PREPARE_ASSET_FOR_USE"), _plan_use, [_use_assemble, _use_finish])
_REVIEW, _REVIEW_STEPS = staged("REVIEW_VISUAL_RESULTS", _validate("REVIEW_VISUAL_RESULTS"), _plan_review, [_review])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PROPOSE_MEDIA_BRIEF"): _BRIEF,
    (SKILL_ID, "RENDER_APPROVED_ITEM"): _RENDER,
    (SKILL_ID, "PREPARE_ASSET_FOR_USE"): _USE,
    (SKILL_ID, "REVIEW_VISUAL_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PROPOSE_MEDIA_BRIEF"): _BRIEF_STEPS,
    (SKILL_ID, "RENDER_APPROVED_ITEM"): _RENDER_STEPS,
    (SKILL_ID, "PREPARE_ASSET_FOR_USE"): _USE_STEPS,
    (SKILL_ID, "REVIEW_VISUAL_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PROPOSE_MEDIA_BRIEF"): {"CONTENT": "MEDIA_BRIEF", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "RENDER_APPROVED_ITEM"): {"CONTENT": "FINAL_ASSET", "FINDING": "MEDIA_NOT_AVAILABLE"},
    (SKILL_ID, "PREPARE_ASSET_FOR_USE"): {"CONTENT": "MEDIA_ASSET_FOR_USE"},
    (SKILL_ID, "REVIEW_VISUAL_RESULTS"): {"FINDING": "VISUAL_RESULTS_FINDING", "LESSON": "LEDGER_LESSON"},
}

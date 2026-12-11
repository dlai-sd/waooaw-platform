"""Skill 4, Instagram content and publishing: the account check, the exact posts and reels, and the results read-back. The skill proposes; the platform publishes."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 Skill 4 (SK-4-R001 to SK-4-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R188 to WC218-R202
# Constitutional basis: C-041, C-049, C-058, C-061, C-062, C-063, C-059

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_wave3_common import (
    Results,
    clean_text,
    cost_not_cleared,
    credit_decision,
    entries,
    finding_proposal,
    ledger_ready,
    model_info,
    model_json,
    model_unavailable,
    result_body,
)
from .skill_wave4f_common import (
    ask_unless_known,
    brand_rules,
    build_index,
    checked_message,
    evidence_for,
    fact_keys,
    owner_numbers,
    prediction_for,
    read_observation,
    review_result,
    screen_text,
)
from .skill_wave5g_common import (
    HANDLE,
    HASHTAG,
    MENTION,
    Next,
    after_policy,
    as_of,
    assets,
    base_validate,
    batch,
    calendar_items,
    capability_profile,
    check_rendering,
    counsel,
    digest_of,
    item_entries,
    model_fields,
    not_ready_result,
    owned_text,
    owner_fact,
    picture_brief,
    policy_batch,
    read_connection,
    render_args,
    review_checks,
    screen_claims,
    skipped_sources,
    held_results,
    slim,
    spec_context,
    spec_credit,
    spec_ledger,
    spec_model,
    spec_observe,
    staged,
    standing_unknown,
)
from .skills import SkillInputDenied

SKILL_ID = "SOCIAL_CONTENT_CREATION_AND_PUBLISHING"
L4_LAYER = "skill_instagram_publishing@1"
CHANNEL = "INSTAGRAM"
SOURCE = "instagram.connected_media"
READ_SCOPE = "instagram_basic"
SCOPES = (READ_SCOPE, "instagram_content_publish")
HORIZON_DAYS = 28
METRICS = ("enquiries_from_instagram_per_month",)
# Sources the skill never builds; each is said as "not observable yet" with its gate named.
NEVER_BUILT = ("meta.page_insights", "competitor.public", "instagram.public_profile", "facebook.page_public")
KINDS = ("profile", "facts", "brand", "approved_offers", "connections")
MAX_DAILY_CAP = 10
FINDING_TYPE = "SOCIAL_FINDING"
CONTENT_TYPE = "SOCIAL_POST_CONTENT"
POST, REEL = "PROPOSE_INSTAGRAM_POSTS", "PROPOSE_INSTAGRAM_REEL"
CHECK, REVIEW = "CHECK_INSTAGRAM_ACCOUNT", "REVIEW_INSTAGRAM_RESULTS"
OPERATION_NAMES = (CHECK, POST, REEL, REVIEW)
Build = Callable[..., dict[str, Any]]


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = base_validate(payload, operation, L4_LAYER, frozenset({CHANNEL}), "DMA_SOCIAL_DOMAIN_INVALID")
        clean["skippedSources"] = skipped_sources(payload, (SOURCE,))
        if operation not in {POST, REEL}:
            return clean
        clean["items"] = calendar_items(payload.get("calendarItems"), 1 if operation == REEL else 8)
        clean["capability"] = capability_profile(payload.get("capabilityProfile"), CHANNEL, as_of(payload), True)
        cap = payload.get("dailyCap", 1)
        if isinstance(cap, bool) or not isinstance(cap, int) or not 1 <= cap <= MAX_DAILY_CAP:
            raise SkillInputDenied("DMA_DAILY_CAP_INVALID")
        clean["dailyCap"] = cap
        clean["assets"] = assets(payload.get("assets"), clean["capability"]["carousel"])
        clean["brief"] = picture_brief(payload.get("pictureBrief")) if operation == POST else None
        video = assets([payload["videoAsset"]], 1) if isinstance(payload.get("videoAsset"), Mapping) else []
        clean["video"] = video[0] if video and operation == REEL else None
        clean["script"] = None
        script = payload.get("script")
        if isinstance(script, Mapping):
            approved, key = script.get("approvedAt"), clean_text(script.get("key"), 64)
            if key is None or not isinstance(approved, str) or not approved.strip():
                raise SkillInputDenied("DMA_SCRIPT_INVALID")
            clean["script"] = {"id": f"script:{key}", "provenance": "OWNER", "observedAt": approved.strip()[:40]}
        return clean

    return validate


# ------------------------------------------------------------------------------------------------ CHECK_INSTAGRAM_ACCOUNT
def _first_check(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_context(["connections", "facts", "profile"]))


def _advance_check(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> dict[str, Any]:
    context = res.get("context")
    known = fact_keys(context)
    connection = read_connection(context, "instagram", SCOPES)
    missing = connection["missing"]
    held = {"connector": "instagram", "scopes": ",".join(connection["held"]) or "none"}
    unknown = [item("nei.account_type"), item("nei.page_publishing_auth"), item("nei.review_status")]
    limits = [connection["reason"]] if missing else []
    finding = finding_proposal(
        FINDING_TYPE, "Instagram readiness", "What is linked and what is missing for Instagram.", "READINESS", CHANNEL,
        channel=CHANNEL, missing=missing, evidence=connection["evidence"], limitations=limits,
    )  # fmt: skip
    message = checked_message(
        known,
        observed=[item("connection.held", held, connection["refs"])] if connection["entry"] else [],
        unknown=unknown,
        ask=ask_unless_known(known, "account_type"),
        next_step=item("connect.on_provider_screen") if missing else item("account.ready_for_posts"),
        options=[item("option.connect_now"), item("option.later")] if missing else [],
        evidence_refs=connection["refs"],
    )
    body = result_body("INSTAGRAM_ACCOUNT_CHECK", "NOT_READY" if missing else "COMPLETE", [finding], limits, message)
    if missing:
        body["reason"] = connection["reason"]
    return body


# ------------------------------------------------------------------------------------------------ PROPOSE_INSTAGRAM_POSTS and REEL
def _kind(reel: bool) -> str:
    return "INSTAGRAM_REEL_PROPOSALS" if reel else "INSTAGRAM_POST_PROPOSALS"


def _first_propose(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_context(KINDS), spec_ledger(SKILL_ID, False))


def _within_cap(items: list[dict[str, Any]], cap: int) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """No more items for one day than the plan's cap; an item with no preferred day is its own day."""
    allowed: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    used: dict[str, int] = {}
    for entry in sorted(items, key=lambda value: (value["day"] or "", value["key"])):
        day = entry["day"] or entry["key"]
        used[day] = used.get(day, 0) + 1
        if used[day] > cap:
            withheld.append({"code": "cap_reached"})
        else:
            allowed.append(entry)
    return allowed, withheld


def _draft(
    raw: Any,
    by_key: dict[str, dict[str, Any]],
    payload: dict[str, Any],
    rules: dict[str, list[str]],
    index: dict[str, dict[str, str]],
    owned: set[float],
    mine: str,
    reel: bool,
) -> tuple[dict[str, Any] | None, str]:
    """One post from the model's structure, only when every check passes; otherwise it is withheld with the reason."""
    key = raw.get("itemKey") if isinstance(raw, Mapping) else None
    entry = by_key.get(key) if isinstance(key, str) else None
    if entry is None or not isinstance(raw, Mapping):
        return None, "item_invalid"
    profile = payload["capability"]
    caption = raw.get("caption")
    if not isinstance(caption, str) or not caption.strip():
        return None, "item_invalid"
    if len(caption) > profile["caption"]:
        return None, "too_long"
    hook = clean_text(raw.get("hook"), 120) if reel else ""
    cta = clean_text(raw.get("callToAction"), 120) if raw.get("callToAction") is not None else ""
    text = clean_text(caption, profile["caption"])
    if text is None or hook is None or cta is None or (reel and not hook):
        return None, "item_invalid"
    evidence = evidence_for(index, raw.get("evidenceIds"))
    if evidence is None:
        return None, "evidence_missing"
    code = screen_text(
        [hook, text, cta], language=payload["language"], raw_language=raw.get("language"), rules=rules, owned=owned
    )
    code = code or screen_claims([hook, text, cta], rules, relationship=payload.get("relationshipId"))
    if code:
        return None, code
    hashtags, collaborators = raw.get("hashtags", []), raw.get("collaborators", [])
    if (
        not isinstance(hashtags, list)
        or len(hashtags) > profile["hashtags"]
        or not all(isinstance(tag, str) and HASHTAG.fullmatch(tag) for tag in hashtags)
        or len({str(tag).lower() for tag in hashtags}) != len(hashtags)
        or len(MENTION.findall(text)) > profile["mentions"]
    ):
        return None, "tags_invalid"
    if (
        not isinstance(collaborators, list)
        or len(collaborators) > profile["collaborators"]
        or not all(isinstance(handle, str) and HANDLE.fullmatch(handle) and handle.lower() in mine for handle in collaborators)
    ):
        return None, "collaborator_unknown"
    alt = raw.get("altText")
    return {
        "itemKey": entry["key"],
        "title": entry["title"],
        "text": f"{hook}\n{text}" if hook else text,
        "callToAction": cta or None,
        "hashtags": list(hashtags),
        "collaborators": list(collaborators),
        "altText": clean_text(alt, profile["altText"]) if isinstance(alt, str) else None,
        "evidence": evidence,
        "schedule": entry["schedule"],
        "limit": profile["caption"],
    }, ""


def _assets_of(payload: dict[str, Any], key: str, first_key: str, rendered: list[dict[str, str]]) -> list[dict[str, str]]:
    """The assets of one item: those named for it, and those named for no item belong to the first."""
    found = [
        {"assetId": a["assetId"], "digest": a["digest"], "origin": a["origin"]}
        for a in [*payload["assets"], *rendered]
        if a["itemKey"] == key or (a["itemKey"] == "" and key == first_key)
    ]
    return found[: payload["capability"]["carousel"]]


def _advance_propose(reel: bool) -> Callable[..., Any]:
    def advance(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
        phase = carry.get("phase", "reads")
        if phase == "reads":
            return _reads(payload, res, build, reel)
        held = {**carry["res"], **res} if phase == "model" else carry["res"]
        if phase == "model":
            return _model(payload, carry, held, build, reel)
        if phase in {"policy", "recheck"}:
            more, rest = after_policy(payload, CHANNEL, carry, res, build)
            if more is not None:
                return more
            brief = payload["brief"]
            if brief and rest["estimate"] == "PROCEED" and any(draft["itemKey"] == rest["briefKey"] for draft in rest["kept"]):
                requests, ids = batch(
                    build,
                    ("render", "media.render", render_args(brief), "media_image", "render the approved picture", False, "r"),
                )
                return Next({**rest, "phase": "render"}, requests, ids)
            return _finalize(payload, rest, None, reel)
        return _finalize(payload, carry, res.get("render"), reel)

    return advance


def _reads(payload: dict[str, Any], res: Results, build: Build, reel: bool) -> Any:
    context = res.get("context")
    known = fact_keys(context)
    connection = read_connection(context, "instagram", SCOPES)
    if connection["missing"]:
        held = {"connector": "instagram", "scopes": ",".join(connection["held"]) or "none"}
        return not_ready_result(
            _kind(reel), connection["reason"], connection["missing"], known,
            next_step=item("connect.on_provider_screen"), unknown=[item("nei.account_type")],
            observed=[item("connection.held", held, connection["refs"])] if connection["entry"] else [], refs=connection["refs"],
        )  # fmt: skip
    allowed, withheld = _within_cap(payload["items"], payload["dailyCap"])
    brief = payload["brief"]
    named = ", ".join(f"{entry['key']}:{entry['title']}" for entry in allowed)[:2000]
    specs = [
        spec_credit([("model.mid", 1), *([("media.image", 1)] if brief else [])]),
        spec_model(payload, "mid", f"operation={payload['operation']}; items={named}"),
    ]
    if brief:
        args = {"kind": "image", "count": 1, "rung": brief["rung"], "briefArtifactId": brief["artifactId"]}
        specs.append(("media_estimate", "media.estimate", args, "none", "estimate the picture before any render", False, "g"))
    requests, ids = batch(build, *specs)
    carry = {
        "phase": "model",
        "res": {"context": slim(context), "ledger": slim(res.get("ledger"))},
        "items": allowed,
        "withheld": withheld,
    }
    return Next(carry, requests, ids)


def _model(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build, reel: bool) -> Any:
    kind = _kind(reel)
    context = res.get("context")
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    index = build_index(
        res,
        ("profile", "facts", "brand", "approved_offers"),
        item_entries(carry["items"]),
        [payload["script"]] if payload["script"] else [],
    )
    rules = brand_rules(context)
    owned = owner_numbers(entries(context, "facts") + entries(context, "approved_offers"))
    mine = owned_text(context)
    by_key = {entry["key"]: entry for entry in carry["items"]}
    drafts: list[dict[str, Any]] = []
    withheld = list(carry["withheld"])
    raw_posts = parsed.get("posts")
    for raw in raw_posts[:8] if isinstance(raw_posts, list) else []:
        draft, code = _draft(raw, by_key, payload, rules, index, owned, mine, reel)
        if draft is None:
            withheld.append({"code": code})
        elif all(draft["itemKey"] != other["itemKey"] for other in drafts):
            drafts.append({**draft, "label": f"d{len(drafts) + 1}"})
    first_key = carry["items"][0]["key"] if carry["items"] else ""
    brief_key = (payload["brief"] or {}).get("itemKey") or first_key
    video = payload["video"]
    for draft in drafts:
        generated = any(a["origin"] == "PLATFORM_GENERATED" for a in _assets_of(payload, draft["itemKey"], first_key, []))
        draft["ai"] = (
            generated
            or bool(payload["brief"] and draft["itemKey"] == brief_key)
            or bool(video and video["origin"] == "PLATFORM_GENERATED")
        )
    baseline = ledger_ready(res.get("ledger")) or "weekly_enquiry_count" in fact_keys(context)
    prediction, why = prediction_for(
        parsed.get("prediction"),
        index,
        METRICS,
        HORIZON_DAYS,
        SKILL_ID,
        payload["operation"],
        baseline,
        payload["operation"],
        first_key,
    )
    if why == "prediction_refused":
        withheld.append({"code": why})
    rest = {
        "res": {"context": carry["res"]["context"], "ledger": carry["res"]["ledger"]}, "items": carry["items"], "drafts": drafts,
        "withheld": withheld, "prediction": prediction, "why": why, "info": model_info(res.get("model")), "briefKey": brief_key,
        "estimate": credit_decision(res.get("media_estimate")) if payload["brief"] else "NONE", "kept": [],
    }  # fmt: skip
    if not drafts:
        return _finalize(payload, rest, None, reel)
    requests, ids = policy_batch(build, payload, CHANNEL, drafts)
    return Next({**rest, "phase": "policy"}, requests, ids)


def _rendered(result: Any, key: str) -> tuple[list[dict[str, str]], str]:
    """The pictures the media job made: READY assets by id and digest, bound to the item that asked; otherwise why not."""
    data = result.get("data") if isinstance(result, Mapping) and isinstance(result.get("data"), Mapping) else None
    if data is None or data.get("state") != "READY" or not isinstance(data.get("assets"), list):
        return [], "media_not_ready"
    found = [
        {"assetId": a["assetId"], "digest": a["digest"], "origin": "PLATFORM_GENERATED", "itemKey": key}
        for a in data["assets"][:4]
        if isinstance(a, Mapping)
        and isinstance(a.get("assetId"), str)
        and isinstance(a.get("digest"), str)
        and a.get("kind") == "image"
    ]
    return found, "" if found else "media_not_ready"


def _finalize(payload: dict[str, Any], carry: dict[str, Any], render: Any, reel: bool) -> dict[str, Any]:
    kind = _kind(reel)
    context = carry["res"]["context"]
    known = fact_keys(context)
    withheld = list(carry["withheld"])
    limits = ["reach_unreadable"]
    first_key = carry["items"][0]["key"] if carry["items"] else ""
    rendered: list[dict[str, str]] = []
    if render is not None:
        rendered, problem = _rendered(render, carry["briefKey"])
        if problem:
            limits.append(problem)
    info, profile = carry["info"], payload["capability"]
    contents: list[dict[str, Any]] = []
    for draft in carry["kept"]:
        found = (
            [payload["video"]]
            if reel and payload["video"]
            else ([] if reel else _assets_of(payload, draft["itemKey"], first_key, rendered))
        )
        generated = any(a["origin"] == "PLATFORM_GENERATED" for a in found)
        if generated and draft["labelPlan"] is None:
            withheld.append({"code": "label_plan_missing"})
            continue
        problem = check_rendering(
            CHANNEL,
            draft["text"],
            [] if reel else [a["assetId"] for a in found],
            draft["altText"],
            draft["hashtags"],
            draft["callToAction"],
            profile,
        )
        if problem:
            withheld.append({"code": problem})
            continue
        contents.append(_content(payload, draft, found, generated, context, info, reel))
    proposals: list[dict[str, Any]] = [carry["prediction"]] if carry["prediction"] and contents else []
    proposals.extend(contents)
    unavailable = bool(carry.get("unavailable"))
    if unavailable:
        limits.append("policy_unavailable")
    if contents:
        limits.append("hashtags_inferred")
    codes = [entry["code"] for entry in withheld]
    if codes:
        state = (
            "POLICY_UNAVAILABLE"
            if unavailable
            else ("THIN_EVIDENCE" if not contents and "evidence_missing" in codes else "WITHHELD")
        )
        proposals.append(
            finding_proposal(
                FINDING_TYPE, "Withheld", "What was withheld and why.", state, CHANNEL, payload["operation"], *codes,
                channel=CHANNEL, withheld=list(dict.fromkeys(codes)), evidence=[], limitations=list(dict.fromkeys(limits)),
                **model_fields(info),
            )
        )  # fmt: skip
    waiting = [entry for entry in contents if entry["payload"]["state"] == "NEEDS_INPUT"]
    unknown = [item("nei.reach_and_saves"), item("nei.what_earned_enquiries"), *standing_unknown(payload["skippedSources"])[:2]]
    if carry["prediction"] is None or not contents:
        unknown.append(item("nei.prediction", {"reason": carry["why"]}))
    if unavailable:
        unknown.append(item("limit.policy_unavailable"))
    if codes and not contents and "evidence_missing" in codes:
        unknown.append(item("nei.not_enough_information"))
    refs = [f"calendar_item:{entry['payload']['itemKey']}" for entry in contents]
    observed = [item("calendar.item_approved", {"count": len(contents)}, refs[:3])] if contents else []
    message = checked_message(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=ask_unless_known(known, "clip" if reel else "photo") if waiting else None,
        next_step=(item("reel.send_clip") if reel else item("post.send_photo"))
        if waiting
        else (item("post.approve_exact") if contents else item("post.add_evidence")),
        options=(
            [item("option.send_clip"), item("option.skip_reel")] if reel else [item("option.send_photo"), item("option.skip")]
        )
        if waiting
        else ([item("option.approve"), item("option.edit"), item("option.skip")] if contents else []),
        evidence_refs=[ref["id"] for entry in contents for ref in entry["payload"]["evidence"]],
    )
    status = "NEEDS_INPUT" if waiting else ("COMPLETE" if contents and not codes else "PARTIAL")
    return result_body(kind, status, proposals, limits, message, withheld)


def _content(
    payload: dict[str, Any],
    draft: dict[str, Any],
    found: list[dict[str, str]],
    generated: bool,
    context: Any,
    info: dict[str, str],
    reel: bool,
) -> dict[str, Any]:
    profile = payload["capability"]
    location = owner_fact(context, "city")
    text = draft["text"]
    refs = [{"assetId": a["assetId"], "digest": a["digest"]} for a in found]
    ready = bool(found)
    rendering = {
        "text": text,
        "mediaKind": "REEL" if reel else ("CAROUSEL" if len(found) > 1 else "IMAGE"),
        "assetRefs": refs,
        "altText": None if reel else draft["altText"],
        "tags": {
            "hashtags": draft["hashtags"],
            "location": clean_text(location.get("value"), 80) if location else None,
            "collaborators": draft["collaborators"],
            "productTags": [],
        },
        "disclosure": {"aiGenerated": generated, "labelPlan": draft["labelPlan"] if generated else None},
        "callToAction": draft["callToAction"],
        "capabilityProfileVersion": profile["version"],
    }
    digest = digest_of(rendering)
    need = "video asset" if reel else "photo"
    verdict = draft["policy"]
    return {
        "proposalKey": _key("instagram", "reel" if reel else "post", draft["itemKey"], digest),
        "kind": "CONTENT",
        "title": draft["title"][:160],
        "body": text.split("\n", 1)[-1] if reel else text,
        "platformId": CHANNEL,
        "payload": {
            "type": CONTENT_TYPE,
            "contentType": "REEL" if reel else "POST",
            "itemKey": draft["itemKey"],
            "state": "READY_FOR_REVIEW" if ready else "NEEDS_INPUT",
            "executable": ready,
            "needs": None if ready else need,
            "hook": text.split("\n", 1)[0] if reel else None,
            "rendering": rendering,
            "renderingDigest": digest,
            "schedule": draft["schedule"],
            "reviewChecks": review_checks(generated),
            "policyVerdictId": verdict.get("verdictId"),
            "policyVerdict": {"verdict": verdict["verdict"], "ruleSetVersion": verdict["ruleSetVersion"]},
            "evidence": draft["evidence"],
            "limitations": ["hashtags_inferred"] + ([] if ready else ["needs_input"]),
            "hashtagProvenance": "INFERRED",
            "itemScope": "THIS_ITEM",
            "ownerActs": ["APPROVAL", "SCOPE_CONFIRMATION"],
            **counsel(),
            **model_fields(info),
        },
    }


# ------------------------------------------------------------------------------------------------ REVIEW_INSTAGRAM_RESULTS
def _first_review(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_ledger(SKILL_ID, True), spec_context(["goals", "facts", "connections"]))


def _advance_review(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
    if carry.get("phase") == "review":
        return _review_final(payload, {**carry["res"], **res})
    connection = read_connection(res.get("context"), "instagram", (READ_SCOPE,))
    specs = []
    if connection["state"] == "READY":
        specs.append(spec_observe(SOURCE, {"platform": "instagram"}, "posting_rhythm", "performance_review"))
    if ledger_ready(res.get("ledger")):
        specs.extend([spec_credit([("model.mid", 1)]), spec_model(payload, "mid", "operation=REVIEW_INSTAGRAM_RESULTS")])
    held = held_results(res, "context", "ledger")
    if not specs:
        return _review_final(payload, held)
    requests, ids = batch(build, *specs)
    return Next({"phase": "review", "res": held}, requests, ids)


def _review_final(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    known = fact_keys(res.get("context"))
    seen = read_observation(res.get("observe"), payload)
    refs = [fact["ref"] for fact in seen["facts"]][:6]
    observed = [item("posts.read", {"source": SOURCE, "count": len(seen["facts"])}, refs)] if seen["ok"] else []
    body = review_result(
        payload, res, skill_id=SKILL_ID, kind="INSTAGRAM_RESULTS_REVIEW", finding_type=FINDING_TYPE, known=known,
        ask_key="weekly_enquiry_count", nei=["nei.reach_saves_plays", "nei.comments", *([] if seen["ok"] else ["nei.rhythm_unread"])],
        thin_nei=["nei.no_improvement_claimed"], observed=observed,
    )  # fmt: skip
    message = body["ownerMessage"]
    message["unknown"] = [*message["unknown"], *standing_unknown(payload["skippedSources"])][:8]
    body["limitations"] = list(
        dict.fromkeys([*body["limitations"], "reach_unreadable", *([] if seen["ok"] else ["source_unavailable"])])
    )
    return body


_CHECK, _CHECK_STEPS = staged(CHECK, _validate(CHECK), _first_check, _advance_check)
_POST, _POST_STEPS = staged(POST, _validate(POST), _first_propose, _advance_propose(False))
_REEL, _REEL_STEPS = staged(REEL, _validate(REEL), _first_propose, _advance_propose(True))
_REVIEW, _REVIEW_STEPS = staged(REVIEW, _validate(REVIEW), _first_review, _advance_review)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, CHECK): _CHECK,
    (SKILL_ID, POST): _POST,
    (SKILL_ID, REEL): _REEL,
    (SKILL_ID, REVIEW): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, CHECK): _CHECK_STEPS,
    (SKILL_ID, POST): _POST_STEPS,
    (SKILL_ID, REEL): _REEL_STEPS,
    (SKILL_ID, REVIEW): _REVIEW_STEPS,
}
_CONTENT_TYPES = {"CONTENT": CONTENT_TYPE, "FINDING": FINDING_TYPE, "PREDICTION": "PREDICTION_RANGE"}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, CHECK): {"FINDING": FINDING_TYPE},
    (SKILL_ID, POST): dict(_CONTENT_TYPES),
    (SKILL_ID, REEL): dict(_CONTENT_TYPES),
    (SKILL_ID, REVIEW): {"FINDING": FINDING_TYPE, "LESSON": "LEDGER_LESSON"},
}

"""Skill 2, content calendar and production plan: the dated calendar from an approved theme, and the results read-back. Never a slot, never an approval."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill 2 (SK-2-R001 to SK-2-R015)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R145 to WC217-R159
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from typing import Any

from .operation import DEFAULT_STYLE, PLATFORM_STYLE, SENSITIVE_LAYERS, _key
from .owner_message import item
from .skill_calendar_plan import plan_items
from .skill_wave3_common import (
    MONTH,
    Results,
    calendar_entries,
    clean_text,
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
    month_bounds,
    payload_language,
    pinned_layers,
    policy_state,
    result_body,
)
from .skill_wave4f_common import (
    PENDING,
    ask_unless_known,
    build_index,
    checked_message,
    evidence_for,
    executor_needed,
    E1_PACK,
    E2_PACK,
    BEFORE_AFTER,
    claim_hit,
    confirmed_profile,
    fact_keys,
    gate_result,
    guard_payload,
    observe_request,
    owner_numbers,
    prediction_for,
    read_observation,
    requested_sources,
    review_result,
    standing_gaps,
    stepped_checked,
    text_figures,
    tool_ids,
)
from .skills import SkillInputDenied

SKILL_ID = "CONTENT_STRATEGY_AND_CALENDAR"
L4_LAYER = "skill_content_calendar@1"
SOURCE = "instagram.connected_media"
HORIZON_DAYS = 30
METRICS = ("engagement_per_post", "enquiries_from_social_per_month")
MAX_ITEMS = 31
PLAN_APPROVAL_CLASS = "WINDOW_72H"
POST_APPROVAL_CLASS = "WINDOW_24H"
CHANNEL_PLATFORM = {
    "facebook": "FACEBOOK",
    "instagram": "INSTAGRAM",
    "google": "GOOGLE_BUSINESS",
    "email": "EMAIL",
    "whatsapp": "WHATSAPP_BUSINESS",
}
# The executors that are designed and not built; a channel with no operation of its own is plan only with operation `none`.
EXECUTOR_OF = {"google": ("gbp.post.create", E1_PACK), "email": ("email.send", E2_PACK)}
FORMATS = frozenset({"static", "reel", "carousel", "story", "text"})
# Sources the skill never builds; each is said as "not observable yet" with its gate named.
NEVER_BUILT = (
    "meta.page_insights",
    "competitor.public",
    "instagram.public_profile",
    "facebook.page_public",
    "search.local_results",
)
ALWAYS_UNKNOWN = ("nei.per_post_results", "nei.competitor_posts")
_KEEP = ("calendar", "toolResults", "asOf", "relationshipId")
_LAYER = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_HASHTAG = re.compile(r"^#[A-Za-z0-9_]{2,30}$")
_ASSET = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
_BRAND_KEYS = {"banned_word": "banned", "approved_claim": "approved"}


def _parent(raw: Any) -> dict[str, Any] | None:
    """The approved theme node that reaches the skill in the payload until the platform can read it by tool (WG3-8)."""
    if not isinstance(raw, Mapping):
        return None
    key, title = clean_text(raw.get("key"), 120), clean_text(raw.get("title"), 160)
    if key is None or title is None or not isinstance(raw.get("level"), str):
        return None
    return {"level": raw["level"], "approved": raw.get("approved") is True, "key": key, "title": title}


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_CALENDAR_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        month = payload.get("month")
        if operation == "PROPOSE_CONTENT_CALENDAR" and not (isinstance(month, str) and MONTH.fullmatch(month)):
            raise SkillInputDenied("DMA_PLAN_MONTH_INVALID")
        if isinstance(month, str) and MONTH.fullmatch(month):
            clean["month"] = month
        channels = payload.get("channels", ["facebook"])
        if (
            not isinstance(channels, list)
            or not channels
            or not all(isinstance(value, str) and value in CHANNEL_PLATFORM for value in channels)
        ):
            raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
        clean["channels"] = list(dict.fromkeys(channels))
        layers = payload.get("enabledLayers", [])
        if not isinstance(layers, list) or not all(isinstance(value, str) and _LAYER.fullmatch(value) for value in layers):
            raise SkillInputDenied("DMA_CALENDAR_LAYERS_INVALID")
        clean["enabledLayers"] = layers
        clean["parent"] = _parent(payload.get("parent"))
        clean["skippedSources"] = [source for source in requested_sources(payload) if source != SOURCE]
        return clean

    return validate


# ------------------------------------------------------------------------------------------------ PROPOSE_CONTENT_CALENDAR
def _parent_gate(parent: dict[str, Any] | None) -> str | None:
    if parent is None or parent["level"] not in ("MASTER_THEME", "WEEKLY_THEME"):
        return "parent_theme_missing"
    return None if parent["approved"] else "parent_unapproved"


def _plan_calendar(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _parent_gate(payload["parent"]) is not None:
        return [], {}
    kinds = ["profile", "facts", "goals", "connections", "approved_offers", "brand"]
    requests = [
        context_request(request, kinds),
        ledger_request(request, SKILL_ID, False),
        observe_request(request, SOURCE, {"platform": "instagram"}, "posting_rhythm", "performance_review"),
        credit_request(request, "mid"),
        model_request(
            request,
            payload,
            "mid",
            f"operation=PROPOSE_CONTENT_CALENDAR; month={payload['month']}; channels={','.join(payload['channels'])}",
        ),
    ]
    return requests, tool_ids(requests)


def _brand(context: Mapping[str, Any] | None) -> dict[str, list[str]]:
    rules: dict[str, list[str]] = {"banned": [], "approved": []}
    for entry in entries(context, "brand"):
        group = _BRAND_KEYS.get(str(entry.get("key")))
        if group and isinstance(entry.get("value"), str):
            rules[group].append(entry["value"].lower())
    return rules


def _instant(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _schedule(raw: Any, channel: str) -> dict[str, Any] | None:
    """A hint only: the slot and the time stay the platform's and the owner's, so nothing here is written as a slot."""
    if not isinstance(raw, Mapping):
        return None
    first, last = _instant(raw.get("preferredAt")), _instant(raw.get("latestAcceptableAt"))
    if first is None or last is None or first.tzinfo is None or last.tzinfo is None or first > last:
        return None
    return {"channel": channel, "preferredAt": raw["preferredAt"], "latestAcceptableAt": raw["latestAcceptableAt"], "hint": True}


def _media(raw: Any) -> list[dict[str, Any]] | None:
    """Each asset names whether it is AI-made; a draft that names one without saying so is withheld (the label check needs it)."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > 4:
        return None
    media: list[dict[str, Any]] = []
    for entry in raw:
        if (
            not isinstance(entry, Mapping)
            or not isinstance(entry.get("assetRef"), str)
            or not _ASSET.fullmatch(entry["assetRef"])
        ):
            return None
        if not isinstance(entry.get("aiGenerated"), bool) or entry.get("kind") == "before_after":
            return None
        media.append({"assetRef": entry["assetRef"], "aiGenerated": entry["aiGenerated"]})
    return media


def _item(
    raw: Any,
    payload: dict[str, Any],
    rules: dict[str, list[str]],
    index: dict[str, dict[str, str]],
    owned: set[float],
    window: tuple[date, date],
) -> tuple[dict[str, Any] | None, str]:
    """One dated post: from the model's structure only when every check passes; otherwise it is withheld with the reason."""
    if not isinstance(raw, Mapping):
        return None, "item_invalid"
    title, body = clean_text(raw.get("title"), 160), clean_text(raw.get("body"), 900)
    brief = clean_text(raw.get("imageBrief"), 300) if raw.get("imageBrief") is not None else ""
    channel, format_ = raw.get("channel"), raw.get("format", "static")
    if (
        title is None
        or body is None
        or brief is None
        or not isinstance(channel, str)
        or channel not in payload["channels"]
        or not isinstance(format_, str)
        or format_ not in FORMATS
    ):
        return None, "item_invalid"
    try:
        day = date.fromisoformat(str(raw.get("date")))
    except ValueError:
        return None, "date_invalid"
    if not window[0] <= day <= window[1]:
        return None, "date_invalid"
    if raw.get("language", payload["language"]) != payload["language"]:
        return None, "language_mismatch"
    evidence = evidence_for(index, raw.get("evidenceIds"))
    if evidence is None:
        return None, "evidence_missing"
    layer = raw.get("layer")
    if layer is not None and (not isinstance(layer, str) or not _LAYER.fullmatch(layer)):
        return None, "item_invalid"
    if layer in SENSITIVE_LAYERS and layer not in payload["enabledLayers"]:
        return None, "layer_off"
    text = f"{title} {body} {brief}".lower()
    if any(re.search(f"(?<!\\w){re.escape(word)}(?!\\w)", text) for word in rules["banned"]):
        return None, "brand_voice"
    if claim_hit(f"{title} {body}", rules["approved"]):
        return None, "claim_banned"
    if BEFORE_AFTER.search(f"{title} {body} {brief}"):
        return None, "before_after_withheld"
    raw_media = raw.get("media")
    if isinstance(raw_media, list) and any(
        isinstance(entry, Mapping) and entry.get("kind") == "before_after" for entry in raw_media
    ):
        return None, "before_after_withheld"
    media = _media(raw_media)
    if media is None:
        return None, "media_unlabelled"
    if any(figure not in owned for figure in text_figures(title, body)):
        return None, "figure_not_owner"
    hashtags = raw.get("hashtags", [])
    style = PLATFORM_STYLE.get(CHANNEL_PLATFORM[channel], DEFAULT_STYLE)
    if (
        not isinstance(hashtags, list)
        or len(hashtags) > style["hashtags"]
        or not all(isinstance(tag, str) and _HASHTAG.fullmatch(tag) for tag in hashtags)
    ):
        return None, "item_invalid"
    if len(body) > style["limit"] + 40:
        return None, "too_long"
    return {
        "date": day.isoformat(),
        "week": (day - timedelta(days=day.weekday())).isoformat(),
        "channel": channel,
        "title": title,
        "body": body,
        "imageBrief": brief or None,
        "format": format_,
        "layer": layer,
        "hashtags": hashtags,
        "media": media,
        "evidence": evidence,
        "schedule": _schedule(raw.get("schedule"), channel),
    }, ""


def _assemble_calendar(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "CONTENT_CALENDAR_PROPOSALS"
    context = res.get("context")
    known = fact_keys(context)
    reason = _parent_gate(payload["parent"])
    if reason is not None:
        return gate_result(kind, reason, item("ask.approved_theme"), known)
    if not confirmed_profile(context):
        return gate_result(kind, "profile_unconfirmed", item("ask.confirm_profile"), known)
    if "maturity_score" not in known:
        return gate_result(kind, "maturity_score_missing", item("ask.maturity_score"), known)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    seen = read_observation(res.get("observe"), payload)
    index = build_index(
        res, ("profile", "facts", "goals", "approved_offers", "brand"), calendar_entries(payload), observed=seen["evidence"]
    )
    facts = entries(context, "facts") + entries(context, "approved_offers")
    rules, window, owned = _brand(context), month_bounds(payload["month"]), owner_numbers(facts)
    built: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw_items = parsed.get("items")
    for raw in raw_items[:MAX_ITEMS] if isinstance(raw_items, list) else []:
        entry, code = _item(raw, payload, rules, index, owned, window)
        if entry is None:
            withheld.append({"code": code})
        else:
            built.append(entry)
    built.sort(key=lambda entry: (entry["date"], entry["channel"], entry["title"]))
    built, planning_withheld, planning_limits = plan_items(built, payload["parent"], payload.get("asOf"))
    withheld.extend(planning_withheld)
    pillars: list[dict[str, Any]] = []
    for raw in parsed.get("pillars", [])[:4] if isinstance(parsed.get("pillars"), list) else []:
        title = clean_text(raw.get("title"), 120) if isinstance(raw, Mapping) else None
        evidence = evidence_for(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        if title and evidence and not claim_hit(title):
            pillars.append({"title": title, "evidence": evidence})
    baseline = ledger_ready(res.get("ledger")) or "weekly_enquiry_count" in known
    prediction, why = prediction_for(
        parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, "PROPOSE_CONTENT_CALENDAR", baseline, payload["month"]
    )
    if why == "prediction_refused":
        withheld.append({"code": why})
    limits = ["competitors_unread", "post_results_unread", "trends_unread", *planning_limits]
    unknown = [item(code) for code in ALWAYS_UNKNOWN]
    if "local_events" not in known:
        unknown.append(item("nei.city_events"))
    if prediction is None:
        unknown.append(item("nei.prediction", {"reason": why}))
        limits.append("prediction_nei")
    _, skipped_items = standing_gaps(payload["skippedSources"])
    limits.append("source_not_observable")
    unknown.extend(skipped_items[:2])
    if not seen["ok"]:
        limits.append("source_unavailable")
        unknown.append(item("source.unavailable", {"source": SOURCE, "status": seen["status"]}))
    info = model_info(res.get("model"))
    pending = {
        "items": built,
        "pillars": pillars,
        "prediction": prediction,
        "withheld": withheld,
        "limitations": limits,
        "unknown": unknown,
        "known": sorted(known),
        "info": info,
        "rhythm": [fact for fact in seen["facts"] if fact["key"] in {"posts_last_90d", "days_since_last_post"}],
        "rhythmRefs": [fact["ref"] for fact in seen["facts"]][:6],
        "season": [entry["id"] for entry in calendar_entries(payload)][:3],
    }
    return {PENDING: pending}


def _texts_calendar(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    texts: dict[str, list[str]] = {}
    for entry in pending["items"]:
        texts.setdefault(entry["channel"], []).append(f"{entry['title']}\n{entry['body']}")
    return {channel: "\n\n".join(parts) for channel, parts in texts.items()}


def _node(
    level: str, title: str, body: str, start: str, end: str, parent_key: str, platform: str | None, payload: dict[str, Any]
) -> dict[str, Any]:
    return {
        "proposalKey": _key("node", level, title, start, parent_key),
        "kind": "PLAN_NODE",
        "levelId": level,
        "parentProposalKey": parent_key,
        "title": title[:160],
        "body": body,
        "startDate": start,
        "endDate": end,
        "platformId": platform,
        "payload": {"type": "CALENDAR_PLAN_NODE", "approvalClass": PLAN_APPROVAL_CLASS, **payload},
    }


def _model_fields(info: dict[str, str]) -> dict[str, str]:
    return {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}


def _content(entry: dict[str, Any], parent_key: str, held: bool, verdict: str | None, info: dict[str, str]) -> dict[str, Any]:
    channel, platform = entry["channel"], CHANNEL_PLATFORM[entry["channel"]]
    style = PLATFORM_STYLE.get(platform, DEFAULT_STYLE)
    text_only = channel == "facebook" and not entry["media"]
    operation, pack = EXECUTOR_OF.get(channel, ("none", "none"))
    generated = any(asset["aiGenerated"] for asset in entry["media"])
    checks = [
        {"checkId": "BRAND_VOICE", "passed": True, "detail": "No banned words."},
        {"checkId": "CLAIMS", "passed": True, "detail": "Only approved claims."},
        {"checkId": "AI_LABEL", "passed": True, "detail": "Every asset says if it is AI-made."},
    ]
    payload: dict[str, Any] = {
        "type": "CALENDAR_POST_DRAFT",
        "reviewChecks": checks,
        "tone": style["tone"],
        "hashtags": entry["hashtags"],
        "channel": channel,
        "format": entry["format"],
        "imageBrief": entry["imageBrief"],
        "media": entry["media"],
        "aiGenerated": generated,
        "evidence": entry["evidence"],
        "limitations": [] if text_only else ["executor_not_built"],
        "planOnly": not text_only,
        "publishable": "EXISTING_PATH" if text_only else None,
        "approvalClass": POST_APPROVAL_CLASS,
        "itemScope": "THIS_ITEM",
        "ownerActs": ["APPROVAL", "SCOPE_CONFIRMATION"],
        "policyVerdict": verdict,
        "heldForOwner": held,
        "plan": entry["plan"],
    }
    if not text_only:
        payload["executorNeeded"] = executor_needed(operation, pack)
    return {
        "proposalKey": _key("draft", platform, entry["title"], entry["body"], entry["date"]),
        "kind": "CONTENT",
        "layer": entry["layer"],
        "title": f"{entry['title']} ({channel.title()})"[:160],
        "body": entry["body"],
        "platformId": platform,
        "startDate": entry["date"],
        "parentProposalKey": parent_key,
        "payload": {**payload, **_model_fields(info)},
    }


def _finalize_calendar(
    payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]
) -> dict[str, Any]:
    kind = "CONTENT_CALENDAR_PROPOSALS"
    info, parent = pending["info"], payload["parent"]
    withheld, limits = list(pending["withheld"]), list(pending["limitations"])
    unknown = [dict(entry) for entry in pending["unknown"]]
    kept: list[tuple[dict[str, Any], bool, str | None]] = []
    for entry in pending["items"]:
        verdict = policy_state(checked.get(entry["channel"]))
        if verdict == "FAIL":
            withheld.append({"code": "policy_failed"})
        else:
            kept.append((entry, verdict == "HOLD_FOR_OWNER", None if verdict == "NOT_ENABLED" else verdict))
    if any(verdict is None for _, _, verdict in kept):
        limits.append("claims_unchecked")
        unknown.insert(0, item("limit.claims_unchecked"))
    if any(entry["channel"] != "facebook" or entry["media"] for entry, _, _ in kept):
        limits.append("executor_not_built")
        unknown.insert(0, item("limit.nothing_posted_yet"))
    proposals: list[dict[str, Any]] = [pending["prediction"]] if pending["prediction"] else []
    if pending["pillars"]:
        refs = [ref for pillar in pending["pillars"] for ref in pillar["evidence"]]
        proposals.append(
            finding_proposal(
                "CALENDAR_FINDING", "Content pillars", "Pillars drawn from the approved theme.", "PILLARS", payload["month"],
                pillars=pending["pillars"], evidence=list({ref["id"]: ref for ref in refs}.values()), limitations=[], **_model_fields(info),
            )
        )  # fmt: skip
    elif not kept:
        proposals.append(
            finding_proposal(
                "CALENDAR_FINDING", "Thin evidence", "Too little evidence to place dated posts.", "THIN_EVIDENCE", payload["month"],
                limitations=["thin_evidence"], **_model_fields(info),
            )
        )  # fmt: skip
    weeks: dict[str, list[tuple[dict[str, Any], bool, str | None]]] = {}
    for kept_item in kept:
        weeks.setdefault(kept_item[0]["week"], []).append(kept_item)
    for week in sorted(weeks):
        group = weeks[week]
        parent_key: str = str(parent["key"])
        if parent["level"] == "MASTER_THEME":
            month_first, month_last = month_bounds(payload["month"])
            first = max(date.fromisoformat(week), month_first)
            last = min(date.fromisoformat(week) + timedelta(days=6), month_last)
            union = list({ref["id"]: ref for entry, _, _ in group for ref in entry["evidence"]}.values())
            weekly = _node(
                "WEEKLY_THEME", f"Week of {week}: {parent['title']}", f"Supports {parent['title']}.", first.isoformat(), last.isoformat(),
                parent_key, None, {"evidence": union, "limitations": [], **_model_fields(info)},
            )  # fmt: skip
            proposals.append(weekly)
            parent_key = str(weekly["proposalKey"])
        for entry, held, outcome in group:
            platform = CHANNEL_PLATFORM[entry["channel"]]
            extra = {"schedule": entry["schedule"]} if entry["schedule"] else {}
            node = _node(
                "INDIVIDUAL_THEME", entry["title"], f"One idea for {entry['channel'].title()}.", entry["date"], entry["date"],
                parent_key, platform, {"evidence": entry["evidence"], "limitations": [], **_model_fields(info), **extra},
            )  # fmt: skip
            proposals.extend([node, _content(entry, node["proposalKey"], held, outcome, info)])
    refs = [ref["id"] for entry, _, _ in kept for ref in entry["evidence"]]
    observed = [item("theme.approved", {"level": parent["level"]}, [parent["key"]])]
    if pending["rhythm"]:
        observed.append(item("rhythm.read", {"source": SOURCE}, pending["rhythmRefs"]))
    if pending["season"]:
        observed.append(item("season.domain_layer", {"entries": len(pending["season"])}, pending["season"]))
    if kept:
        observed.append(item("calendar.items_ready", {"count": len(kept)}, refs[:3]))
    known = set(pending["known"])
    message = checked_message(
        known,
        observed=observed,
        unknown=unknown,
        ask=ask_unless_known(known, "photo_library"),
        next_step=item("calendar.approve_first_week") if kept else item("calendar.add_evidence"),
        options=[item("option.approve"), item("option.change_item"), item("option.skip_item")] if kept else [],
        evidence_refs=[*refs, *pending["rhythmRefs"]],
    )
    status = "COMPLETE" if kept and not withheld else "PARTIAL"
    return result_body(kind, status, proposals, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ REVIEW_CALENDAR_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        observe_request(request, SOURCE, {"platform": "instagram"}, "posting_rhythm", "performance_review"),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_CALENDAR_RESULTS"),
    ]
    return requests, tool_ids(requests)


def _assemble_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    known = fact_keys(res.get("context"))
    seen = read_observation(res.get("observe"), payload)
    observed = [item("rhythm.read", {"source": SOURCE}, [fact["ref"] for fact in seen["facts"]][:6])] if seen["ok"] else []
    unknown_extra = [] if seen["ok"] else ["nei.rhythm_unread"]
    return review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind="CALENDAR_RESULTS_REVIEW",
        finding_type="CALENDAR_FINDING",
        known=known,
        ask_key="weekly_enquiry_count",
        nei=["nei.per_post_results", "nei.competitor_posts", *unknown_extra],
        observed=observed,
    )


def _no_texts(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    return {}


def _no_finalize(payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    raise AssertionError("a review has no second step")


_CALENDAR, _CALENDAR_STEPS = stepped_checked(
    "PROPOSE_CONTENT_CALENDAR",
    _validate("PROPOSE_CONTENT_CALENDAR"),
    _plan_calendar,
    _assemble_calendar,
    _texts_calendar,
    _finalize_calendar,
)
_REVIEW, _REVIEW_STEPS = stepped_checked(
    "REVIEW_CALENDAR_RESULTS", _validate("REVIEW_CALENDAR_RESULTS"), _plan_review, _assemble_review, _no_texts, _no_finalize
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PROPOSE_CONTENT_CALENDAR"): _CALENDAR,
    (SKILL_ID, "REVIEW_CALENDAR_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PROPOSE_CONTENT_CALENDAR"): _CALENDAR_STEPS,
    (SKILL_ID, "REVIEW_CALENDAR_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PROPOSE_CONTENT_CALENDAR"): {
        "PLAN_NODE": "CALENDAR_PLAN_NODE",
        "CONTENT": "CALENDAR_POST_DRAFT",
        "FINDING": "CALENDAR_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
    },
    (SKILL_ID, "REVIEW_CALENDAR_RESULTS"): {"FINDING": "CALENDAR_FINDING", "LESSON": "LEDGER_LESSON"},
}

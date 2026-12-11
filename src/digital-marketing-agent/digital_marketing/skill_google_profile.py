"""Skill 6, Google Business Profile: the public listing's gaps, drafts and replies for the owner, and the results read-back. The owner applies every text by hand."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill 6 (SK-6-R001 to SK-6-R014)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R160 to WC217-R173
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_wave3_common import (
    Results,
    clean_text,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    evidence_index,
    finding_proposal,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    payload_language,
    pinned_layers,
    policy_state,
    result_body,
)
from .skill_wave4f_common import (
    COUNSEL_NOT_REVIEWED,
    CONSENT_NOT_CHECKED,
    E1_PACK,
    PENDING,
    ask_unless_known,
    brand_rules,
    build_index,
    checked_message,
    claim_hit,
    confirmed_profile,
    evidence_for,
    executor_needed,
    fact_keys,
    first_fact,
    gate_result,
    guard_payload,
    observe_request,
    owner_numbers,
    prediction_for,
    read_observation,
    requested_sources,
    review_result,
    screen_text,
    standing_gaps,
    stepped_checked,
    text_figures,
    tool_ids,
)
from .skills import SkillInputDenied

SKILL_ID = "GOOGLE_BUSINESS_PROFILE"
L4_LAYER = "skill_google_profile@1"
SOURCE = "google.place_public"
PURPOSE = "google_profile_skill"
GATE = "google_access_pending"
HORIZON_DAYS = 30
RETENTION_DAYS = 30
LATEST_REVIEWS = 5
METRICS = ("review_count", "rating_stars", "calls_reported")
TARGET_LIMIT = {"description": 750, "services": 300, "hours_text": 300, "post": 1500}
NEEDS_ACCESS = frozenset({"calls", "directions", "searches", "posting"})
NEVER_BUILT = ("google.business_profile", "meta.page_insights", "competitor.public")
NEGATIVE_STARS = 3
FLAGGED = frozenset({"complaint", "safety", "legal"})
_KEEP = ("toolResults", "relationshipId")
_PLACE = re.compile(r"^[A-Za-z0-9_-]{5,128}$")
_GAP = re.compile(r"^[a-z][a-z_]{2,40}$")
_ADMITS_FAULT = re.compile(
    r"\b(?:we|i)\s+(?:should have|were wrong|was wrong|made a mistake)\b|\b(?:our|my) (?:fault|mistake)\b"
    r"|\bwe apolog(?:i[sz]e)? for (?:our|the) (?:mistake|error|failure)\b",
    re.IGNORECASE,
)
_SALES_PUSH = re.compile(r"\b(?:book now|call now|discounts?|special offers?|buy now|visit us again)\b|% off", re.IGNORECASE)
_FLAGGED_TEXT = re.compile(
    r"\b(?:unsafe|injur\w*|allerg\w*|rash|burns?|burnt|lawyer|legal|sue|consumer court|police|fraud|cheat\w*|refund)\b",
    re.IGNORECASE,
)
_REWARD = re.compile(
    r"\b(?:reward|gift|discounts?|free|coupon|cashback|voucher|prize|bonus|offer)\b|₹|\brs\.?\s*\d|% off", re.IGNORECASE
)
_FILTER = re.compile(
    r"\bif you (?:were|are|had|have|enjoyed|liked|loved|felt)\b|\bhappy customers?\b|\bonly if\b|\bif (?:there was|there is) (?:a |any )?problem\b",
    re.IGNORECASE,
)
_RATING = re.compile(r"\b(?:5|five)[- ]?stars?\b|\brate us\b|\brating of\b|\bgive us (?:a |an )?(?:\d|five)", re.IGNORECASE)
_CONTENT = re.compile(r"\b(?:mention|say that|write that|include the word|talk about)\b", re.IGNORECASE)
_PRESSURE = re.compile(
    r"\b(?:before you leave|before leaving|while you(?:'re| are) here|right now|on the spot|at the counter|today only)\b",
    re.IGNORECASE,
)
_STAFF = re.compile(
    r"\b(?:ask|tell|get|have) (?:your |the )?(?:staff|team|employees)\b[^.]{0,60}\b(?:reviews?|ratings?|stars?)\b"
    r"|\b(?:\d+|ten|twenty|five) (?:new |five[- ]star )?reviews\b",
    re.IGNORECASE,
)
_PERSONAL = re.compile(r"\[(?:name|customer)[^\]]*\]", re.IGNORECASE)
_URL = re.compile(r"https?://\S+", re.IGNORECASE)


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_GBP_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        place = payload.get("placeId")
        if place is not None and not (isinstance(place, str) and _PLACE.fullmatch(place)):
            raise SkillInputDenied("DMA_GBP_PLACE_INVALID")
        clean["placeId"] = place
        wants = payload.get("wants", [])
        if not isinstance(wants, list) or not all(isinstance(value, str) and value in NEEDS_ACCESS for value in wants):
            raise SkillInputDenied("DMA_GBP_WANTS_INVALID")
        clean["wants"] = sorted(set(wants))
        clean["skippedSources"] = [source for source in requested_sources(payload) if source != SOURCE]
        return clean

    return validate


def _gate(kind: str, payload: dict[str, Any], res: Results, known: set[str], needs_place: bool) -> dict[str, Any] | None:
    """One gate for the whole skill: a place reference from the owner and a confirmed profile; nothing is proposed without them."""
    if needs_place and payload["placeId"] is None:
        return gate_result(kind, "place_reference_missing", item("ask.place_reference"), known)
    if not confirmed_profile(res.get("context")):
        return gate_result(kind, "profile_unconfirmed", item("ask.confirm_profile"), known)
    return None


def _prepare(
    kind: str, payload: dict[str, Any], res: Results, needs_place: bool
) -> tuple[dict[str, Any] | None, set[str], dict[str, Any] | None]:
    known = fact_keys(res.get("context"))
    gate = _gate(kind, payload, res, known, needs_place)
    if gate is not None:
        return gate, known, None
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, []), known, None
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), []), known, None
    return None, known, parsed


def _tagged(evidence: list[dict[str, str]], seen: Mapping[str, Any]) -> list[dict[str, Any]]:
    """A fact read from Google carries the `google_derived` tag and its retention (at most 30 days) wherever it is cited."""
    days = {fact["ref"]: fact["retentionDays"] for fact in seen["facts"]}
    tagged: list[dict[str, Any]] = []
    for entry in evidence:
        if entry["id"] in seen["evidence"]:
            kept = days.get(entry["id"])
            tagged.append(
                {
                    **entry,
                    "tags": ["google_derived"],
                    "retention": {"days": min(int(kept), RETENTION_DAYS) if kept else RETENTION_DAYS},
                }
            )
        else:
            tagged.append(dict(entry))
    return tagged


def _standing_unknown(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """What the skill cannot see: calls, directions and searches wait for Google access, and the gate is named."""
    items = [item("nei.calls_directions_searches"), item("nei.competitor_comparison"), item("nei.verified_status")]
    params = {"source": "google.business_profile", "gate": GATE}
    if payload["wants"]:
        params["wants"] = ",".join(payload["wants"])
    items.append(item("source.not_observable_yet", params))
    return items


def _model_fields(info: dict[str, str]) -> dict[str, str]:
    return {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}


def _no_texts(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    return {}


def _no_finalize(payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    raise AssertionError("this operation has no second step")


def _model_step(payload: dict[str, Any], request: Callable[..., dict[str, Any]], text: str) -> list[dict[str, Any]]:
    return [credit_request(request, "mid"), model_request(request, payload, "mid", text)]


# ------------------------------------------------------------------------------------------------ READ_PROFILE_GAPS
def _plan_gaps(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if payload["placeId"] is None:
        return [], {}
    requests = [
        context_request(request, ["profile", "facts"]),
        ledger_request(request, SKILL_ID, False),
        observe_request(request, SOURCE, {"placeId": payload["placeId"]}, "profile_gaps", PURPOSE),
        *_model_step(payload, request, "operation=READ_PROFILE_GAPS"),
    ]
    return requests, tool_ids(requests)


def _assemble_gaps(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "PROFILE_GAP_PROPOSALS"
    early, known, parsed = _prepare(kind, payload, res, True)
    if early is not None:
        return early
    assert parsed is not None
    seen = read_observation(res.get("observe"), payload)
    index = build_index(res, ("profile", "facts"), observed=seen["evidence"])
    owned = owner_numbers(entries(res.get("context"), "facts"))
    info = model_info(res.get("model"))
    ranked: list[tuple[str, int, str, list[dict[str, str]]]] = []
    withheld: list[dict[str, str]] = []
    for raw in parsed.get("gaps", [])[:8] if isinstance(parsed.get("gaps"), list) else []:
        code = raw.get("gap") if isinstance(raw, Mapping) else None
        action = clean_text(raw.get("ownerAction"), 300) if isinstance(raw, Mapping) else None
        cost = raw.get("cost") if isinstance(raw, Mapping) else None
        evidence = evidence_for(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        cost_ok = isinstance(cost, int) and not isinstance(cost, bool) and 1 <= cost <= 5
        valid = isinstance(code, str) and bool(_GAP.fullmatch(code)) and bool(action) and cost_ok
        if not valid:
            withheld.append({"code": "gap_invalid"})
        elif evidence is None:
            withheld.append({"code": "evidence_missing"})
        elif claim_hit(str(action)):
            withheld.append({"code": "claim_banned"})
        elif any(figure not in owned for figure in text_figures(str(action))):
            withheld.append({"code": "figure_not_owner"})
        elif any(entry[0] == code for entry in ranked):
            withheld.append({"code": "gap_repeated"})
        else:
            ranked.append((str(code), cost if isinstance(cost, int) else 0, str(action), evidence))
    ranked.sort(key=lambda entry: (-entry[1], entry[0]))
    proposals: list[dict[str, Any]] = []
    rating, count = _fact_value(seen, "rating"), _fact_value(seen, "review_count")
    baseline = ledger_ready(res.get("ledger")) or (seen["ok"] and count is not None and rating is not None)
    prediction, why = prediction_for(
        parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, "READ_PROFILE_GAPS", baseline, "gaps"
    )
    if why == "prediction_refused":
        withheld.append({"code": why})
    if prediction is not None:
        proposals.append(prediction)
    limits = ["calls_unobserved", "competitors_unread", "older_reviews_unread", "source_not_observable"]
    for rank, (code, cost, action, evidence) in enumerate(ranked, 1):
        proposals.append(
            finding_proposal(
                "GBP_PROFILE_FINDING", code.replace("_", " ").capitalize(), action, "GAP", code,
                gap=code, rank=rank, cost=cost, ownerAction=action, evidence=_tagged(evidence, seen),
                limitations=["calls_unobserved"], executorNeeded=executor_needed("gbp.profile.update", E1_PACK), **_model_fields(info),
            )
        )  # fmt: skip
    if not ranked:
        proposals.append(
            finding_proposal(
                "GBP_PROFILE_FINDING", "Thin evidence", "Too little evidence to name a profile gap.", "THIN_EVIDENCE", "gaps",
                limitations=["thin_evidence"], **_model_fields(info),
            )
        )  # fmt: skip
    unknown = [*_standing_unknown(payload), item("limit.older_reviews_not_read")]
    if prediction is None:
        unknown.append(item("nei.prediction", {"reason": why}))
    if not seen["ok"]:
        limits.append("source_unavailable")
        unknown.append(item("source.unavailable", {"source": SOURCE, "status": seen["status"]}))
    _, skipped = standing_gaps(payload["skippedSources"])
    unknown.extend(skipped[:1])
    refs = [entry["id"] for _, _, _, evidence in ranked for entry in evidence]
    observed = []
    if seen["ok"]:
        read_refs = [fact["ref"] for fact in seen["facts"]][:6]
        observed.append(item("profile.public_read", {"rating": rating, "reviews": count}, read_refs))
    if ranked:
        observed.append(item("gaps.found", {"count": len(ranked)}, refs[:3]))
    message = checked_message(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=ask_unless_known(known, "business_type"),
        next_step=item("gaps.choose_first") if ranked else item("gaps.add_evidence"),
        options=[item("option.fix"), item("option.change"), item("option.skip")] if ranked else [],
        evidence_refs=refs + [fact["ref"] for fact in seen["facts"]][:6],
    )
    return result_body(kind, "COMPLETE" if ranked and not withheld else "PARTIAL", proposals, limits, message, withheld)


def _fact_value(seen: Mapping[str, Any], key: str) -> Any:
    return next((fact["value"] for fact in seen["facts"] if fact["key"] == key), None)


# ------------------------------------------------------------------------------------------------ drafts and their policy step
def _plan_updates(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["profile", "facts", "brand", "approved_offers"]),
        *_model_step(payload, request, "operation=DRAFT_PROFILE_UPDATES"),
    ]
    return requests, tool_ids(requests)


def _plan_replies(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if payload["placeId"] is None:
        return [], {}
    requests = [
        observe_request(request, SOURCE, {"placeId": payload["placeId"]}, "latest_reviews", PURPOSE),
        context_request(request, ["profile", "facts", "brand"]),
        *_model_step(payload, request, "operation=DRAFT_REVIEW_REPLIES"),
    ]
    return requests, tool_ids(requests)


def _plan_request(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["profile", "facts", "brand"]),
        *_model_step(payload, request, "operation=DRAFT_REVIEW_REQUEST"),
    ]
    return requests, tool_ids(requests)


def _draft(
    target: str,
    title: str,
    text: str,
    evidence: list[dict[str, Any]],
    info: dict[str, str],
    extra: dict[str, Any],
    operation: str,
    platform_key: str,
) -> dict[str, Any]:
    """One CONTENT proposal for the Google profile: plan only, because the Google executor is not built (SH4-2)."""
    return {
        "proposalKey": _key("gbp", platform_key, target, text),
        "kind": "CONTENT",
        "title": title[:160],
        "body": text,
        "platformId": "GOOGLE_BUSINESS",
        "payload": {
            "type": "GBP_DRAFT",
            "target": target,
            "reviewChecks": [
                {"checkId": "BRAND_VOICE", "passed": True, "detail": "No banned words."},
                {"checkId": "CLAIMS", "passed": True, "detail": "Only approved claims."},
            ],
            "evidence": evidence,
            "limitations": ["executor_not_built"],
            "planOnly": True,
            "executorNeeded": executor_needed(operation, E1_PACK),
            "policyVerdict": None,
            "heldForOwner": False,
            **extra,
            **_model_fields(info),
        },
    }


def _texts_drafts(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    texts = [proposal["body"] for proposal in pending["drafts"]]
    return {"google": "\n\n".join(texts)} if texts else {}


def _finalize_drafts(
    payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]
) -> dict[str, Any]:
    """The checked texts become proposals; a failed check withholds them, an unanswered check is never read as a pass."""
    kind, withheld, limits = pending["kind"], list(pending["withheld"]), list(pending["limitations"])
    unknown = [dict(entry) for entry in pending["unknown"]]
    verdict = policy_state(checked.get("google"))
    drafts = list(pending["drafts"])
    if drafts and verdict == "FAIL":
        withheld.extend({"code": "policy_failed"} for _ in drafts)
        drafts = []
    for proposal in drafts:
        proposal["payload"]["policyVerdict"] = None if verdict == "NOT_ENABLED" else verdict
        proposal["payload"]["heldForOwner"] = proposal["payload"]["heldForOwner"] or verdict == "HOLD_FOR_OWNER"
    if drafts and verdict == "NOT_ENABLED":
        limits.append("claims_unchecked")
        unknown.insert(0, item("limit.claims_unchecked"))
    if drafts:
        limits.append("executor_not_built")
        unknown.insert(0, item("limit.nothing_posted_yet"))
    known = set(pending["known"])
    refs = pending["refs"]
    message = checked_message(
        known,
        observed=[item(code, params, refs[:3]) for code, params in pending["observed"] if drafts and refs],
        unknown=unknown[:8],
        ask=ask_unless_known(known, pending["ask"]) if pending["ask"] else None,
        next_step=item(pending["nextStep"]) if drafts else item("drafts.add_evidence"),
        options=[item(code) for code in pending["options"]] if drafts else [],
        evidence_refs=refs,
    )
    proposals = [*pending["labels"], *drafts]
    return result_body(kind, "COMPLETE" if drafts and not withheld else "PARTIAL", proposals, limits, message, withheld)


def _pending(kind: str, drafts: list[dict[str, Any]], **fields: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "kind": kind, "drafts": drafts, "labels": [], "withheld": [], "limitations": [], "unknown": [], "known": [],
        "refs": [], "observed": [], "ask": None, "nextStep": "drafts.review", "options": [],
    }  # fmt: skip
    return {PENDING: {**base, **fields}}


# ------------------------------------------------------------------------------------------------ DRAFT_PROFILE_UPDATES
def _assemble_updates(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "PROFILE_UPDATE_PROPOSALS"
    early, known, parsed = _prepare(kind, payload, res, False)
    if early is not None:
        return early
    assert parsed is not None
    context = res.get("context")
    index = build_index(res, ("profile", "facts", "brand", "approved_offers"))
    rules, info = brand_rules(context), model_info(res.get("model"))
    owned = owner_numbers(entries(context, "facts") + entries(context, "approved_offers"))
    drafts: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for raw in parsed.get("drafts", [])[:6] if isinstance(parsed.get("drafts"), list) else []:
        target = raw.get("target") if isinstance(raw, Mapping) else None
        text = clean_text(raw.get("text"), TARGET_LIMIT.get(str(target), 0)) if isinstance(raw, Mapping) else None
        evidence = evidence_for(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        if not isinstance(target, str) or target not in TARGET_LIMIT or text is None:
            withheld.append({"code": "draft_invalid"})
            continue
        if evidence is None:
            withheld.append({"code": "evidence_missing"})
            continue
        code = screen_text([text], language=payload["language"], raw_language=raw.get("language"), rules=rules, owned=owned)
        if code:
            withheld.append({"code": code})
            continue
        operation = "gbp.post.create" if target == "post" else "gbp.profile.update"
        extra = {"approvalClass": "WINDOW_24H"} if target == "post" else {}
        drafts.append(
            _draft(target, f"Google profile {target.replace('_', ' ')}", text, evidence, info, extra, operation, target)
        )
    labels = _labels(parsed, index)
    missing = next((key for key in ("hours", "services") if key not in known), None)
    priced = any(entry.get("price") is not None or entry.get("key") == "price" for entry in entries(context, "facts"))
    unknown = [] if priced else [item("nei.prices_not_given")]
    refs = [entry["id"] for proposal in drafts for entry in proposal["payload"]["evidence"]]
    return _pending(
        kind, drafts, labels=labels, withheld=withheld, unknown=unknown, known=sorted(known), refs=refs,
        observed=[("facts.used", {"count": len(refs)})], ask=missing, nextStep="drafts.apply_by_hand",
        options=["option.approve", "option.edit", "option.skip"],
    )  # fmt: skip


def _labels(parsed: dict[str, Any], index: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    """A fact the owner said, put forward for her to confirm; the skill never marks a label confirmed."""
    labels: list[dict[str, Any]] = []
    for raw in parsed.get("labels", [])[:6] if isinstance(parsed.get("labels"), list) else []:
        evidence = evidence_for(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        title = clean_text(raw.get("title"), 160) if isinstance(raw, Mapping) else None
        reference = clean_text(raw.get("requirementRef"), 64) if isinstance(raw, Mapping) else None
        if not (title and reference and evidence) or any(entry["provenance"] != "OWNER_SAID" for entry in evidence):
            continue
        labels.append(
            {
                "proposalKey": _key("label", reference, title),
                "kind": "PROFILE_LABEL",
                "title": title,
                "body": title,
                "payload": {
                    "type": "EVIDENCED_PROFILE_LABEL",
                    "requirementRef": reference,
                    "group": "google_profile",
                    "provenance": "OWNER_SAID",
                    "observedAt": evidence[0]["observedAt"],
                    "evidenceRefs": [entry["id"] for entry in evidence],
                },
            }
        )
    return labels


# ------------------------------------------------------------------------------------------------ DRAFT_REVIEW_REPLIES
def _review_facts(seen: Mapping[str, Any]) -> list[dict[str, Any]]:
    found = [fact for fact in seen["facts"] if fact["key"].startswith("review_") and fact["stars"] is not None]
    return found[:LATEST_REVIEWS]


def _assemble_replies(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "REVIEW_REPLY_PROPOSALS"
    early, known, parsed = _prepare(kind, payload, res, True)
    if early is not None:
        return early
    assert parsed is not None
    seen, context = read_observation(res.get("observe"), payload), res.get("context")
    rules, owned, info = brand_rules(context), owner_numbers(entries(context, "facts")), model_info(res.get("model"))
    replies_raw = parsed.get("replies")
    classes = {
        raw.get("reviewRef"): raw for raw in (replies_raw if isinstance(replies_raw, list) else []) if isinstance(raw, Mapping)
    }
    drafts: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    negative = 0
    for review in _review_facts(seen):
        raw = classes.get(review["ref"])
        flagged = (raw.get("classification") if raw else None) in FLAGGED or _FLAGGED_TEXT.search(
            str(review["value"] or "")
        ) is not None
        owner_first = review["stars"] <= NEGATIVE_STARS or flagged
        negative += 1 if owner_first else 0
        text = clean_text(raw.get("text"), 600) if raw else None
        if text is None or raw is None:
            withheld.append({"code": "reply_missing"})
            continue
        code = screen_text([text], language=payload["language"], raw_language=raw.get("language"), rules=rules, owned=owned)
        if not code and (_ADMITS_FAULT.search(text) or _SALES_PUSH.search(text)):
            code = "fault_or_sales"
        if code:
            withheld.append({"code": code})
            continue
        evidence = _tagged([seen["evidence"][review["ref"]]], seen)
        quote = {
            "reviewRef": review["ref"],
            "stars": review["stars"],
            "text": review["value"] or "",
            "untrusted": True,
            "tags": evidence[0]["tags"],
            "retention": evidence[0]["retention"],
        }
        extra = {
            "replyTo": {"reviewRef": review["ref"]},
            "ownerFirst": owner_first,
            "neverBatched": owner_first,
            "quotedReview": quote,
            "approvalMode": "EACH_REPLY",
            "autoReply": False,
            **COUNSEL_NOT_REVIEWED,
        }
        title = f"Reply to a {review['stars']} star review"
        draft = _draft("review_reply", title, text, evidence, info, extra, "gbp.review.reply", review["ref"])
        draft["payload"]["limitations"] = ["executor_not_built", "older_reviews_unread"]
        drafts.append(draft)
    drafts.sort(key=lambda p: (not p["payload"]["ownerFirst"], p["payload"]["quotedReview"]["stars"], p["proposalKey"]))
    refs = [fact["ref"] for fact in _review_facts(seen)]
    unknown = [item("limit.older_reviews_not_read"), item("limit.counsel_not_reviewed")]
    if not seen["ok"]:
        unknown.append(item("source.unavailable", {"source": SOURCE, "status": seen["status"]}))
    return _pending(
        kind, drafts, withheld=withheld, unknown=unknown, known=sorted(known), refs=refs,
        limitations=["older_reviews_unread", "counsel_not_reviewed"],
        observed=[("reviews.read", {"count": len(refs), "negative": negative})], nextStep="replies.read_negative_first",
        options=["option.approve", "option.edit", "option.hold"],
    )  # fmt: skip


# ------------------------------------------------------------------------------------------------ DRAFT_REVIEW_REQUEST
def _request_code(text: str, private: str | None, link: str | None) -> str:
    """The fair-ask rules: one wording for everyone, no reward, no filter, no rating or content asked, no pressure."""
    both = f"{text} {private or ''}"
    if _PERSONAL.search(both):
        return "not_uniform_request"
    if _REWARD.search(both):
        return "reward_in_request"
    if _FILTER.search(both):
        return "satisfaction_filter"
    if _RATING.search(both) or _CONTENT.search(both):
        return "rating_content_asked"
    if _PRESSURE.search(both):
        return "pressure_on_premises"
    if any(url != link for url in _URL.findall(both)):
        return "link_not_owner"
    if private and link is None:
        return "private_route_alone"
    return ""


def _assemble_request(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "REVIEW_REQUEST_PROPOSALS"
    early, known, parsed = _prepare(kind, payload, res, False)
    if early is not None:
        return early
    assert parsed is not None
    context = res.get("context")
    index = build_index(res, ("profile", "facts", "brand"))
    rules, owned, info = brand_rules(context), owner_numbers(entries(context, "facts")), model_info(res.get("model"))
    link_fact = first_fact(context, "review_link")
    link = link_fact["value"] if link_fact and isinstance(link_fact.get("value"), str) else None
    request_raw = parsed.get("request")
    raw: Mapping[str, Any] = request_raw if isinstance(request_raw, Mapping) else {}
    text = clean_text(raw.get("text"), 600)
    private = clean_text(raw.get("privateFeedbackText"), 300) if raw.get("privateFeedbackText") is not None else None
    evidence = evidence_for(index, raw.get("evidenceIds"))
    withheld: list[dict[str, str]] = []
    # An owner note that tells her to have staff ask for reviews is never passed on.
    note = parsed.get("ownerNote")
    if isinstance(note, str) and _STAFF.search(note):
        withheld.append({"code": "staff_solicitation_refused"})
    drafts: list[dict[str, Any]] = []
    code = "request_invalid" if text is None or (raw.get("privateFeedbackText") is not None and private is None) else ""
    if not code and evidence is None:
        code = "evidence_missing"
    if not code and text is not None:
        code = _request_code(text, private, link) or screen_text(
            [text, private or ""], language=payload["language"], raw_language=raw.get("language"), rules=rules, owned=owned
        )
    if code or text is None or evidence is None:
        withheld.append({"code": code or "request_invalid"})
    else:
        extra = {
            "purpose": "REVIEW_REQUEST",
            "sameForEveryone": True,
            "link": link,
            "complaintRoute": {"text": private, "alongsidePublicLink": True} if private else None,
            "consent": dict(CONSENT_NOT_CHECKED),
            "needsInput": [] if link else ["review_link"],
            **COUNSEL_NOT_REVIEWED,
        }
        draft = _draft("review_request", "Review request", text, evidence, info, extra, "none", "request")
        draft["payload"]["executorNeeded"] = executor_needed("none", "none")
        drafts.append(draft)
    refs = [entry["id"] for proposal in drafts for entry in proposal["payload"]["evidence"]]
    unknown = [item("nei.consent_to_contact"), item("limit.counsel_not_reviewed")]
    if link is None:
        unknown.append(item("nei.review_link"))
    return _pending(
        kind, drafts, withheld=withheld, unknown=unknown, known=sorted(known), refs=refs, limitations=["counsel_not_reviewed"],
        observed=[("request.same_for_everyone", {})], ask="review_request_channel", nextStep="request.approve_wording",
        options=["option.approve", "option.edit"],
    )  # fmt: skip


# ------------------------------------------------------------------------------------------------ REVIEW_PROFILE_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if payload["placeId"] is None:
        return [], {}
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts", "profile"]),
        observe_request(request, SOURCE, {"placeId": payload["placeId"]}, "rating_and_reviews", PURPOSE),
        *_model_step(payload, request, "operation=REVIEW_PROFILE_RESULTS"),
    ]
    return requests, tool_ids(requests)


def _baseline_of(res: Results, metric: str) -> tuple[float, str] | None:
    for entry in entries(res.get("ledger"), "results"):
        value = entry.get("value")
        if entry.get("metric") == metric and isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value), str(entry["id"])
    return None


def _movement(res: Results, seen: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Reviews and stars now against the baseline in the ledger; worked out here, never by the model."""
    if not ledger_ready(res.get("ledger")) or not seen["ok"]:
        return []
    ledger_evidence = evidence_index(entries(res.get("ledger"), "results"))
    rows: list[dict[str, Any]] = []
    refs: list[dict[str, Any]] = []
    for metric, key in (("review_count", "review_count"), ("rating_stars", "rating")):
        now, base = _fact_value(seen, key), _baseline_of(res, metric)
        if isinstance(now, (int, float)) and not isinstance(now, bool) and base is not None:
            rows.append({"metric": metric, "baseline": base[0], "now": float(now), "delta": round(float(now) - base[0], 2)})
            if base[1] in ledger_evidence:
                refs.append(ledger_evidence[base[1]])
    if not rows:
        return []
    evidence = [*_tagged(list(seen["evidence"].values()), seen), *refs]
    return [
        finding_proposal(
            "GBP_PROFILE_FINDING", "Reviews and stars against baseline", "Movement since the earlier read.", "MOVEMENT", "movement",
            movement=rows, evidence=evidence, limitations=["calls_unobserved"],
        )
    ]  # fmt: skip


def _assemble_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "PROFILE_RESULTS_REVIEW"
    known = fact_keys(res.get("context"))
    gate = _gate(kind, payload, res, known, True)
    if gate is not None:
        return gate
    seen = read_observation(res.get("observe"), payload)
    observed = []
    if seen["ok"]:
        params = {"rating": _fact_value(seen, "rating"), "reviews": _fact_value(seen, "review_count")}
        observed.append(item("profile.read_now", params, [fact["ref"] for fact in seen["facts"]][:6]))
    return review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind=kind,
        finding_type="GBP_PROFILE_FINDING",
        known=known,
        ask_key="weekly_calls",
        nei=["nei.calls_directions_searches"],
        thin_nei=["nei.no_earlier_picture", "nei.no_movement_claimed"],
        observed=observed,
        extra=_movement(res, seen),
    )


_GAPS, _GAPS_STEPS = stepped_checked(
    "READ_PROFILE_GAPS", _validate("READ_PROFILE_GAPS"), _plan_gaps, _assemble_gaps, _no_texts, _no_finalize
)
_UPDATES, _UPDATES_STEPS = stepped_checked(
    "DRAFT_PROFILE_UPDATES", _validate("DRAFT_PROFILE_UPDATES"), _plan_updates, _assemble_updates, _texts_drafts, _finalize_drafts
)
_REPLIES, _REPLIES_STEPS = stepped_checked(
    "DRAFT_REVIEW_REPLIES", _validate("DRAFT_REVIEW_REPLIES"), _plan_replies, _assemble_replies, _texts_drafts, _finalize_drafts
)
_REQUEST, _REQUEST_STEPS = stepped_checked(
    "DRAFT_REVIEW_REQUEST", _validate("DRAFT_REVIEW_REQUEST"), _plan_request, _assemble_request, _texts_drafts, _finalize_drafts
)
_REVIEW, _REVIEW_STEPS = stepped_checked(
    "REVIEW_PROFILE_RESULTS", _validate("REVIEW_PROFILE_RESULTS"), _plan_review, _assemble_review, _no_texts, _no_finalize
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "READ_PROFILE_GAPS"): _GAPS,
    (SKILL_ID, "DRAFT_PROFILE_UPDATES"): _UPDATES,
    (SKILL_ID, "DRAFT_REVIEW_REPLIES"): _REPLIES,
    (SKILL_ID, "DRAFT_REVIEW_REQUEST"): _REQUEST,
    (SKILL_ID, "REVIEW_PROFILE_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "READ_PROFILE_GAPS"): _GAPS_STEPS,
    (SKILL_ID, "DRAFT_PROFILE_UPDATES"): _UPDATES_STEPS,
    (SKILL_ID, "DRAFT_REVIEW_REPLIES"): _REPLIES_STEPS,
    (SKILL_ID, "DRAFT_REVIEW_REQUEST"): _REQUEST_STEPS,
    (SKILL_ID, "REVIEW_PROFILE_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "READ_PROFILE_GAPS"): {"FINDING": "GBP_PROFILE_FINDING", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "DRAFT_PROFILE_UPDATES"): {"CONTENT": "GBP_DRAFT", "PROFILE_LABEL": "EVIDENCED_PROFILE_LABEL"},
    (SKILL_ID, "DRAFT_REVIEW_REPLIES"): {"CONTENT": "GBP_DRAFT"},
    (SKILL_ID, "DRAFT_REVIEW_REQUEST"): {"CONTENT": "GBP_DRAFT"},
    (SKILL_ID, "REVIEW_PROFILE_RESULTS"): {"FINDING": "GBP_PROFILE_FINDING", "LESSON": "LEDGER_LESSON"},
}

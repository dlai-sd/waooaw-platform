"""Skill P5, reputation management: the latest public reviews read, replies drafted for the owner to approve one by one, one review ask for every eligible customer, and the results read-back."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §7 Skill P5 (SK-P5-R001 to SK-P5-R016), §5 SH7-8 (the review-request builder)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R098 to WC219-R113
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from typing import Any

from .operation import _key
from .operating_scale import CRISIS_CLASSES
from .owner_message import item
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    evidence_of,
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
    PREDICTION_UNITS,
    ask_unless_known,
    brand_rules,
    build_index,
    fact_keys,
    first_fact,
    guard_payload,
    observe_request,
    owner_numbers,
    prediction_for,
    read_observation,
    requested_sources,
    review_result,
    standing_gaps,
)
from .skill_wave6f_common import Next, checked, only_allow, owner_entries, policy_call, rule_set_of, staged
from .skill_wave7s2_common import (
    HANDOVER_CLASSES,
    credit_items_request,
    consent_for,
    contact_requests,
    customer_draft,
    customer_text_refusal,
    handover_proposal,
    iso_date,
    mask_details,
    message_unit,
    offer_refusal,
    outbound_proposal,
    read_batch,
    requested_executor,
    stop_result,
    visit_records,
)
from .skills import SkillInputDenied

SKILL_ID = "REPUTATION_AND_RESPONSE"
L4_LAYER = "skill_reputation@1"
SOURCE = "google.place_public"
PURPOSE = "reputation_skill"
# One of these two skills must be ready, or a review account connected (data ANY, WG7-12).
READY_SKILLS = frozenset({"GOOGLE_BUSINESS_PROFILE", "WHATSAPP_BUSINESS_ENGAGEMENT"})
HORIZON_DAYS = 30
RETENTION_DAYS = 30
LATEST_REVIEWS = 5
MAX_CONTACTS = 5
NEGATIVE_STARS = 3
# Reply time has no source today; its prediction is the share answered within a day, in percent, and only from a baseline.
METRICS = ("rating_stars", "review_velocity", "reply_within_day_share")
NEVER_BUILT = ("google.business_profile", "facebook.page_public", "instagram.public_profile", "competitor.public")
REVIEW_CHANNELS = frozenset({"whatsapp", "email"})
KIND_READ = "REVIEW_READ_PROPOSALS"
KIND_REPLIES = "REVIEW_REPLY_PROPOSALS"
KIND_REQUEST = "REVIEW_REQUEST_PROPOSALS"
KIND_RESULTS = "REPUTATION_RESULTS_REVIEW"
_KEEP = ("toolResults", "relationshipId")
_PLACE = re.compile(r"^[A-Za-z0-9_-]{5,128}$")
_STABLE = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_CONTACT = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
_CONNECTED = frozenset({"CONNECTED", "FAKE"})
_ADMITS_FAULT = re.compile(
    r"\b(?:we|i)\s+(?:should have|were wrong|was wrong|made a mistake)\b|\b(?:our|my) (?:fault|mistake)\b"
    r"|\bwe apolog(?:i[sz]e)? for (?:our|the) (?:mistake|error|failure)\b",
    re.IGNORECASE,
)
_PROMISE = re.compile(r"\b(?:will (?:fix|refund|replace|compensate)|make it right|next time (?:will|we will))\b", re.IGNORECASE)
_SALES_PUSH = re.compile(r"\b(?:book now|call now|buy now|visit us again|special offers?)\b|% off", re.IGNORECASE)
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
# Deterministic classes first (SH7-3); a model may raise a review to a higher class and never lower one.
_CLASS_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("SAFETY", re.compile(r"\b(?:unsafe|injur\w*|burns?|burnt|hurt|accident)\b", re.IGNORECASE)),
    ("CLINICAL", re.compile(r"\b(?:allerg\w*|rash|infect\w*|reaction|medical|doctor)\b", re.IGNORECASE)),
    ("LEGAL", re.compile(r"\b(?:lawyer|legal|sue|consumer court|police|notice)\b", re.IGNORECASE)),
    ("FINANCIAL", re.compile(r"\b(?:fraud|cheat\w*|scam|overcharg\w*|refund)\b", re.IGNORECASE)),
    ("DISCRIMINATION", re.compile(r"\b(?:racist|sexist|discriminat\w*)\b", re.IGNORECASE)),
    ("MEDIA", re.compile(r"\b(?:viral|newspaper|journalist|going public)\b", re.IGNORECASE)),
)
_SEVERITY = ("COMPLAINT", "FINANCIAL", "MEDIA", "DISCRIMINATION", "LEGAL", "CLINICAL", "SAFETY")
_ENDED = frozenset({"suppressed", "minor", "not_found", "not_enabled", "unavailable", "unevidenced", "window_closed"})


# ------------------------------------------------------------------------------------------------ input
def _validate(operation: str, *, contacts: bool = False) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_P5_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        place = payload.get("placeId")
        if place is not None and not (isinstance(place, str) and _PLACE.fullmatch(place)):
            raise SkillInputDenied("DMA_P5_PLACE_INVALID")
        clean["placeId"] = place
        ready = payload.get("readySkills")
        if ready is not None and (
            not isinstance(ready, list) or len(ready) > 20 or not all(isinstance(v, str) and _STABLE.fullmatch(v) for v in ready)
        ):
            raise SkillInputDenied("DMA_P5_READY_INVALID")
        clean["readySkills"] = ready
        channel = payload.get("channel", "whatsapp")
        if channel not in REVIEW_CHANNELS:
            raise SkillInputDenied("DMA_P5_CHANNEL_INVALID")
        clean["channel"] = channel
        clean["asOf"] = iso_date(payload.get("asOf"))
        clean["observations"] = [source for source in requested_sources(payload) if source != SOURCE]
        ids = payload.get("contactIds", [])
        if (
            not isinstance(ids, list)
            or len(ids) > (MAX_CONTACTS if contacts else 0)
            or not all(isinstance(value, str) and _CONTACT.fullmatch(value) for value in ids)
        ):
            raise SkillInputDenied("DMA_P5_CONTACTS_INVALID")
        clean["contactIds"] = list(dict.fromkeys(ids))
        return clean

    return validate


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _stop(kind: str, reason: str, question: str, known: set[str], next_step: str, nei: Sequence[str] = ()) -> dict[str, Any]:
    return stop_result(kind, reason, question, known, next_step, nei)


def _gate(
    kind: str, payload: dict[str, Any], context: Mapping[str, Any] | None, known: set[str], needs_place: bool
) -> dict[str, Any] | None:
    """A review account connected or skill 6 or 7 ready; the public read needs only a place reference, asked for once."""
    ready = payload["readySkills"]
    connected = any(
        entry.get("channel") == "google" and str(entry.get("state", "")).upper() in _CONNECTED
        for entry in entries(context, "connections")
    )
    if ready is not None and not (READY_SKILLS & set(ready)) and not connected:
        return _stop(kind, "no_reviews_access", "place_reference", known, "reviews.share_place")
    if needs_place and payload["placeId"] is None:
        return _stop(kind, "place_reference_missing", "place_reference", known, "reviews.share_place")
    return None


def _standing(payload: Mapping[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    """What the skill cannot see, always said: the rest of the reviews, reply time, and every source it never builds."""
    limits, unknown = standing_gaps(payload["observations"])
    return ["latest_five_only", *limits], [item("limit.latest_five_only"), item("nei.reply_time"), *unknown]


# ------------------------------------------------------------------------------------------------ Google data (SK-P5-R012)
def _seen(result: Any, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The place read with its freshness: a read older than the 30-day retention is not used."""
    seen = read_observation(result, payload)
    as_of, observed = payload["asOf"], iso_date(seen["observedAt"])
    if not seen["ok"] or as_of is None:
        return seen
    days = [int(fact["retentionDays"]) for fact in seen["facts"] if fact["retentionDays"]]
    keep = min([RETENTION_DAYS, *days])
    if observed is None or (date.fromisoformat(as_of) - date.fromisoformat(observed)).days > keep:
        return {**seen, "ok": False, "status": "expired", "facts": [], "evidence": {}}
    return seen


def _tagged(evidence: Sequence[Mapping[str, Any]], seen: Mapping[str, Any]) -> list[dict[str, Any]]:
    """A fact read from Google carries the `google_derived` tag and its retention (at most 30 days) wherever it is cited."""
    days = {fact["ref"]: fact["retentionDays"] for fact in seen["facts"]}
    tagged: list[dict[str, Any]] = []
    for entry in evidence:
        if entry["id"] in seen["evidence"]:
            kept = days.get(entry["id"])
            retention = min(int(kept), RETENTION_DAYS) if kept else RETENTION_DAYS
            tagged.append({**entry, "tags": ["google_derived"], "retention": {"days": retention}})
        else:
            tagged.append(dict(entry))
    return tagged


def _reviews(seen: Mapping[str, Any]) -> list[dict[str, Any]]:
    found = [fact for fact in seen["facts"] if str(fact["key"]).startswith("review_") and fact["stars"] is not None]
    return found[:LATEST_REVIEWS]


def _fact_value(seen: Mapping[str, Any], key: str) -> Any:
    return next((fact["value"] for fact in seen["facts"] if fact["key"] == key), None)


def review_class(stars: float, text: str, raised: Any) -> str | None:
    """The class of a review: the highest of what the patterns find, the stars say and a model raised. Never lowered."""
    found = [name for name, pattern in _CLASS_PATTERNS if pattern.search(text)]
    if stars <= NEGATIVE_STARS:
        found.append("COMPLAINT")
    if isinstance(raised, str) and raised.upper() in CRISIS_CLASSES:
        found.append(raised.upper())
    return max(found, key=lambda name: _SEVERITY.index(name) if name in _SEVERITY else 1) if found else None


def _handover(review: Mapping[str, Any], klass: str, seen: Mapping[str, Any]) -> dict[str, Any]:
    """A negative or crisis-class review goes to the owner before any draft; a crisis also belongs to skill 20."""
    evidence = _tagged([seen["evidence"][review["ref"]]], seen)
    return handover_proposal(
        "REPUTATION_HANDOVER",
        subject=("reviewRef", review["ref"]),
        klass=klass,
        reason="negative_review" if klass == "COMPLAINT" else "crisis_class_review",
        evidence=evidence,
        quoted=str(review["value"] or ""),
        stars=review["stars"],
        crisisRoute=None if klass == "COMPLAINT" else "CRISIS_COMMUNICATIONS",
        draftAfterwards=True,
    )


def _echoes(reply: str, review: str) -> bool:
    """A reply that repeats a run of the reviewer's own words carries their detail back out; four words in a row is too many."""
    words = re.findall(r"\w+", review.lower())
    runs = {" ".join(words[start : start + 4]) for start in range(max(len(words) - 3, 0))}
    lowered = " ".join(re.findall(r"\w+", reply.lower()))
    return any(run in lowered for run in runs)


# ------------------------------------------------------------------------------------------------ predictions
def _baselines(res: Results, seen: Mapping[str, Any] | None) -> dict[str, bool]:
    """Which metrics have a baseline: a dated ledger result, the place read for the rating, the owner's own word for reply time."""
    results = entries(res.get("ledger"), "results") if ledger_ready(res.get("ledger")) else []
    counts = [entry for entry in results if entry.get("metric") == "review_count"]
    said = any(entry.get("key") == "reply_time" for entry in owner_entries(res.get("context"), "facts"))
    return {
        "rating_stars": any(entry.get("metric") == "rating_stars" for entry in results)
        or bool(seen and seen["ok"] and _fact_value(seen, "rating") is not None),
        "review_velocity": len(counts) >= 2 or any(entry.get("metric") == "review_velocity" for entry in results),
        "reply_within_day_share": said or any(entry.get("metric") == "reply_within_day_share" for entry in results),
    }


def _predictions(
    raws: Any, index: Mapping[str, dict[str, str]], baselines: Mapping[str, bool], operation: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, str]]]:
    """Predictions as ranges with a basis, only where a baseline exists; every other metric is NEI, never a number."""
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    done: set[str] = set()
    for raw in raws[:3] if isinstance(raws, list) else []:
        metric = raw.get("metric") if isinstance(raw, Mapping) else None
        if metric not in METRICS or metric in done or raw.get("unit") not in PREDICTION_UNITS:
            withheld.append({"code": "prediction_refused"})
            continue
        done.add(str(metric))
        if not baselines[str(metric)]:
            continue
        proposal, why = prediction_for(raw, index, (str(metric),), HORIZON_DAYS, SKILL_ID, operation, True, str(metric))
        if proposal is None:
            withheld.append({"code": why})
        else:
            proposals.append(proposal)
    nei = [item(f"nei.baseline.{metric}") for metric in METRICS if not baselines[metric]]
    return proposals, nei, withheld


# ------------------------------------------------------------------------------------------------ READ_REVIEWS
def _plan_read(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if payload["placeId"] is None:
        return [], {}
    requests = [
        context_request(request, ["profile", "facts", "brand", "connections"]),
        ledger_request(request, SKILL_ID, False),
        observe_request(request, SOURCE, {"placeId": payload["placeId"]}, "latest_reviews", PURPOSE),
    ]
    return requests, _ids(requests, "context", "ledger", "observe")


def _read_stage(
    kind: str, payload: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]], operation: str
) -> dict[str, Any] | Next:
    """Step 1 of an operation that reads reviews: the gate and the read. The model is asked only when there is something to ask about."""
    context = res.get("context")
    known = fact_keys(context)
    gate = _gate(kind, payload, context, known, True)
    if gate is not None:
        return gate
    seen = _seen(res.get("observe"), payload)
    limits, unknown = _standing(payload)
    if not seen["ok"]:
        finding = finding_proposal(
            "REPUTATION_FINDING", "Reviews not read", "The public reviews could not be read.", "NOT_READ", "not_read",
            limitations=["source_unavailable", *limits],
        )  # fmt: skip
        message = checked(
            known,
            unknown=[item("source.unavailable", {"source": SOURCE, "status": seen["status"]}), *unknown][:8],
            next_step=item("reviews.check_place"),
        )
        return result_body(kind, "PARTIAL", [finding], ["source_unavailable", *limits], message)
    asks = [credit_request(request, "mid"), model_request(request, payload, "mid", f"operation={operation}")]
    held = {name: res[name] for name in ("context", "ledger") if name in res}
    return Next(asks, {"credit": asks[0]["id"], "model": asks[1]["id"]}, {"known": sorted(known), "seen": seen, "held": held})


def _answered(kind: str, res: Results) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The cost and the model answer of step 2: an early result when the cost is not cleared or the model did not answer."""
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, []), None
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), []), None
    return None, parsed


def _raised(parsed: Mapping[str, Any]) -> dict[str, Any]:
    """The classes a model raised, by review reference."""
    found = parsed.get("crisis")
    return {
        str(entry["reviewRef"]): entry.get("class")
        for entry in (found if isinstance(found, list) else [])
        if isinstance(entry, Mapping) and isinstance(entry.get("reviewRef"), str)
    }


def _read_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    return _read_stage(KIND_READ, payload, res, request, "READ_REVIEWS")


def _read_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    early, parsed = _answered(KIND_READ, res)
    if early is not None or parsed is None:
        assert early is not None
        return early
    known, seen = set(data["known"]), data["seen"]
    limits, unknown = _standing(payload)
    reviews = _reviews(seen)
    raised = _raised(parsed)
    handovers: list[dict[str, Any]] = []
    flagged: list[str] = []
    for review in reviews:
        klass = review_class(float(review["stars"]), str(review["value"] or ""), raised.get(review["ref"]))
        if klass is not None:
            handovers.append(_handover(review, klass, seen))
            flagged.append(review["ref"])
    withheld: list[dict[str, str]] = []
    themes: list[dict[str, Any]] = []
    for raw in parsed.get("themes", [])[:8] if isinstance(parsed.get("themes"), list) else []:
        text = clean_text(raw.get("theme"), 80) if isinstance(raw, Mapping) else None
        sentiment = raw.get("sentiment") if isinstance(raw, Mapping) else None
        cited = cite(seen["evidence"], raw.get("reviewRefs")) if isinstance(raw, Mapping) else None
        if text is None or sentiment not in {"positive", "mixed", "negative"} or cited is None:
            withheld.append({"code": "theme_uncited"})
            continue
        themes.append(
            {"theme": text, "sentiment": sentiment, "pattern": raw.get("pattern") is True, "reviewRefs": [e["id"] for e in cited]}
        )
    refs = [review["ref"] for review in reviews]
    proposals = list(handovers)
    if themes:
        proposals.append(
            finding_proposal(
                "REPUTATION_FINDING", "What the latest reviews say", "Themes from the latest reviews that were read.", "THEMES",
                "themes", themes=themes, readId=seen["observationId"], reviewsRead=len(reviews),
                evidence=_tagged([seen["evidence"][ref] for ref in refs], seen), limitations=["latest_five_only", "reply_time_unread"],
                modelUsed=model_info(res.get("model")),
            )
        )  # fmt: skip
    observed = [item("reviews.read", {"count": len(reviews), "rating": _fact_value(seen, "rating")}, refs[:6])] if refs else []
    if flagged:
        observed.append(item("reviews.flagged", {"count": len(flagged)}, flagged[:6]))
    message = checked(
        known,
        observed=observed,
        unknown=[*unknown, item("limit.counsel_not_reviewed")][:8],
        next_step=item("replies.approve_tone"),
        options=[item("option.approve"), item("option.edit"), item("option.later")],
        evidence_refs=refs,
    )
    status = "COMPLETE" if themes and not withheld else "PARTIAL"
    return result_body(KIND_READ, status, proposals, [*limits, "counsel_not_reviewed"], message, withheld)


# ------------------------------------------------------------------------------------------------ DRAFT_REVIEW_REPLIES
def _plan_replies(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if payload["placeId"] is None:
        return [], {}
    requests = [
        observe_request(request, SOURCE, {"placeId": payload["placeId"]}, "latest_reviews", PURPOSE),
        context_request(request, ["profile", "facts", "brand", "connections"]),
    ]
    return requests, _ids(requests, "observe", "context")


def _reply_refusal(text: str, review: str, payload: Mapping[str, Any], context: Mapping[str, Any] | None) -> str:
    """Why a public reply is refused: it admits fault, promises, sells, repeats the reviewer's words or states what the owner never said."""
    if _ADMITS_FAULT.search(text):
        return "fault_admitted"
    if _PROMISE.search(text):
        return "promise_refused"
    if _SALES_PUSH.search(text):
        return "sales_push"
    if _echoes(text, review):
        return "echoes_review"
    return customer_text_refusal(
        text, language=payload["language"], rules=brand_rules(context), owned=owner_numbers(entries(context, "facts"))
    ) or offer_refusal(text, None, {}, None)


def _replies_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    return _read_stage(KIND_REPLIES, payload, res, request, "DRAFT_REVIEW_REPLIES")


def _replies_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    early, parsed = _answered(KIND_REPLIES, res)
    if early is not None or parsed is None:
        assert early is not None
        return early
    known, seen = set(data["known"]), data["seen"]
    context = data["held"].get("context")
    facts = {str(entry["id"]): entry for entry in owner_entries(context, "facts")}
    given = parsed.get("replies")
    by_ref = {
        raw["reviewRef"]: raw
        for raw in (given if isinstance(given, list) else [])
        if isinstance(raw, Mapping) and "reviewRef" in raw
    }
    raised = _raised(parsed)
    info = model_info(res.get("model"))
    handovers: list[dict[str, Any]] = []
    drafts: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for review in _reviews(seen):
        klass = review_class(float(review["stars"]), str(review["value"] or ""), raised.get(review["ref"]))
        if klass is not None:
            handovers.append(_handover(review, klass, seen))
        raw = by_ref.get(review["ref"])
        text = clean_text(raw.get("text"), 600) if raw else None
        if raw is None or text is None:
            withheld.append({"code": "reply_missing"})
            continue
        cited = raw.get("factIds", [])
        if not isinstance(cited, list) or not all(isinstance(value, str) and value in facts for value in cited):
            withheld.append({"code": "fact_not_owners"})
            continue
        why = _reply_refusal(text, str(review["value"] or ""), payload, context)
        if why:
            withheld.append({"code": why})
            continue
        evidence = _tagged([seen["evidence"][review["ref"]]], seen)
        owner_first = klass is not None
        drafts.append(
            outbound_reply(
                review, text, evidence, [evidence_of(facts[value]) for value in dict.fromkeys(cited)], owner_first, info, payload
            )
        )
    drafts.sort(key=lambda p: (not p["payload"]["ownerFirst"], p["payload"]["quotedReview"]["stars"], p["proposalKey"]))
    pending = {
        "handovers": handovers, "drafts": drafts, "withheld": withheld, "known": sorted(known),
        "refs": [review["ref"] for review in _reviews(seen)], "limits": _standing(payload),
    }  # fmt: skip
    if not drafts:
        return _replies_done(pending, {})
    checks = [
        policy_call(request, "google", payload["language"], draft["body"], "claims.domain,voice.conduct", f"p{number}")
        for number, draft in enumerate(drafts)
    ]
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, pending)


def outbound_reply(
    review: Mapping[str, Any],
    text: str,
    evidence: list[dict[str, Any]],
    facts: Sequence[Mapping[str, Any] | None],
    owner_first: bool,
    info: Mapping[str, Any],
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    """One public reply as a `MESSAGE_REPLY` draft: every reply is approved on its own and none is automatic."""
    payload_body = customer_draft(
        "REVIEW_REPLY_DRAFT",
        audience="PUBLIC",
        channel="google",
        language=payload["language"],
        purpose="REVIEW_REPLY",
        text=text,
        contact_ref=None,
        thread_ref=None,
        facts_used=[entry for entry in facts if entry is not None],
        model=info,
        timing_intent="no_preference",
        executor=requested_executor("google", "REVIEW_REPLY", "gbp.review.reply"),
        reviewRef=review["ref"],
        ownerFirst=owner_first,
        neverBatched=owner_first,
        approvalMode="EACH_REPLY",
        preApproved=False,
        quotedReview={
            "reviewRef": review["ref"],
            "stars": review["stars"],
            "text": mask_details(str(review["value"] or ""), 600),
            "untrusted": True,
            "tags": evidence[0]["tags"],
            "retention": evidence[0]["retention"],
        },
        evidence=evidence,
        limitations=["executor_not_built", "older_reviews_unread", "counsel_not_reviewed"],
        policyVerdict=None,
    )
    return {
        "proposalKey": _key("reply", review["ref"], text),
        "kind": "MESSAGE_REPLY",
        "title": f"Reply to a {review['stars']} star review"[:160],
        "body": text,
        "payload": payload_body,
    }


def _replies_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    return _replies_done(data, res)


def _replies_done(pending: dict[str, Any], res: Mapping[str, Any]) -> dict[str, Any]:
    """A reply that passed its check keeps its verdict; any other is withheld, an unanswered check is never a pass."""
    kept: list[dict[str, Any]] = []
    withheld = list(pending["withheld"])
    for number, draft in enumerate(pending["drafts"]):
        held = only_allow(res.get(f"policy_{number}"))
        if held is None:
            draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get(f"policy_{number}"))})
            kept.append(draft)
        else:
            withheld.append({"code": held})
    known = set(pending["known"])
    limits, unknown = pending["limits"]
    flagged = [proposal["payload"]["reviewRef"] for proposal in pending["handovers"]]
    message = checked(
        known,
        observed=[item("replies.drafted", {"count": len(kept)}, pending["refs"][:6])] if kept and pending["refs"] else [],
        unknown=[item("limit.nothing_posted_yet"), item("limit.counsel_not_reviewed"), *unknown][:8],
        ask=ask_unless_known(known, "facts_about_matter") if flagged else None,
        next_step=item("replies.read_negative_first") if kept or flagged else item("replies.add_evidence"),
        options=[item("option.approve"), item("option.edit"), item("option.decline"), item("option.call")] if kept else [],
        evidence_refs=pending["refs"],
    )
    proposals = [*pending["handovers"], *kept]
    status = "COMPLETE" if kept and not withheld else "PARTIAL"
    return result_body(
        KIND_REPLIES, status, proposals, [*limits, "executor_not_built", "counsel_not_reviewed"], message, withheld
    )


# ------------------------------------------------------------------------------------------------ the review ask (SH7-8, owned here)
def review_ask_code(text: str, private: str | None, link: str | None) -> str:
    """The fair-ask rules, one place for every skill: one wording for everyone, no reward, no filter, no rating or content
    asked, no pressure, no link but the owner's. The empty string means the wording may be asked."""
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


def ask_state(card: Mapping[str, Any], visits: Sequence[Mapping[str, Any]]) -> str:
    """Review-ask eligibility (BA record section 3): only objective reasons exclude a customer, and a thread in a hand-over holds
    the ask until it closes: it is held, never dropped."""
    if card["state"] in _ENDED:
        return str(card["state"])
    if not any(visit["completed"] for visit in visits):
        return "no_service"
    if consent_for(card, "review_request") is None:
        return "no_consent"
    if card["askedWithinRule"]:
        return "already_asked"
    return "held" if card["state"] == "muted" else "ready"


def build_review_requests(
    wording: Mapping[str, Any],
    recipients: Sequence[Mapping[str, Any]],
    *,
    channel: str,
    language: str,
    model: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """The one builder of a review ask (SH7-8): the same wording, link and private route for every recipient, built or refused whole.

    A recipient is `{contactRef, threadRef, factsUsed, consent, state}`; a held recipient gets the same text with state HELD.
    """
    text, private, link = wording["text"], wording.get("privateFeedbackText"), wording.get("link")
    code = review_ask_code(text, private, link)
    if code:
        return [], [{"code": code}]
    drafts: list[dict[str, Any]] = []
    for recipient in recipients:
        payload = customer_draft(
            "REVIEW_REQUEST_DRAFT",
            audience="CUSTOMER",
            channel=channel,
            language=language,
            purpose="REVIEW_REQUEST",
            text=text,
            contact_ref=recipient["contactRef"],
            thread_ref=recipient["threadRef"],
            facts_used=recipient["factsUsed"],
            model=model,
            timing_intent="after_service",
            executor=requested_executor(channel, "REVIEW_REQUEST"),
            state=recipient["state"],
            heldReason="owner_handover" if recipient["state"] == "HELD" else None,
            sameForEveryone=True,
            link=link,
            privateFeedbackText=private,
            needsInput=[] if link else ["review_link"],
            askShape={"incentive": False, "ratingRequested": False, "contentRequested": False, "sentimentFilter": False},
            messageClass="MARKETING",
            consent=dict(recipient["consent"]),
            policyVerdict=None,
        )
        drafts.append(outbound_proposal("Review request", payload, recipient["contactRef"], text))
    return drafts, []


# ------------------------------------------------------------------------------------------------ PROPOSE_REVIEW_REQUEST
def _plan_request(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    ids = payload["contactIds"]
    requests = [
        *contact_requests(request, ids),
        context_request(request, ["facts", "brand", "goals", "connections"]),
        ledger_request(request, SKILL_ID, False),
    ]
    return requests, _ids(requests, *[f"contact_{number}" for number in range(len(ids))], "context", "ledger")


def _request_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    gate = _gate(KIND_REQUEST, payload, context, known, False)
    if gate is not None:
        return gate
    if not payload["contactIds"]:
        return _stop(KIND_REQUEST, "no_batch", "contact_batch", known, "gate.answer_one_question")
    cards = read_batch(res, payload["contactIds"], payload["channel"])
    visits = visit_records(context)
    states = {contact: ask_state(card, visits.get(contact, [])) for contact, card in cards.items()}
    recipients = [contact for contact, state in states.items() if state in {"ready", "held"}]
    handovers = [
        handover_proposal(
            "REPUTATION_HANDOVER", subject=("contactRef", contact), klass=str(card["klass"]), reason="contact_needs_owner",
            evidence=[card["evidence"]], thread_ref=card["threadRef"], quoted=card["summary"], draftAfterwards=False,
        )
        for contact, card in cards.items()
        if card["klass"] in HANDOVER_CLASSES and "evidence" in card and states[contact] != "suppressed"
    ]  # fmt: skip
    link_fact = first_fact(context, "review_link")
    given = (
        link_fact is not None
        and link_fact.get("provenance") in {"OWNER_SAID", "SAID"}
        and isinstance(link_fact.get("value"), str)
    )
    base: dict[str, Any] = {
        "known": sorted(known),
        "states": states,
        "handovers": handovers,
        "recipients": recipients,
        "cards": {contact: cards[contact] for contact in recipients},
        "visits": {contact: visits.get(contact, []) for contact in recipients},
        "link": link_fact["value"] if given and link_fact else None,
        "rules": brand_rules(context),
        "owned": sorted(owner_numbers(entries(context, "facts"))),
        "index": build_index(res, ("facts", "goals")),
        "baselines": _baselines(res, None),
        "drafts": [],
        "predictions": [],
        "withheld": [],
        "nei": [],
    }
    if not recipients:
        return _request_done(base)
    units = {message_unit(payload["channel"], "REVIEW_REQUEST"): sum(1 for c in recipients if states[c] == "ready")}
    asks = [
        credit_items_request(request, "mid", units),
        model_request(request, payload, "mid", "operation=PROPOSE_REVIEW_REQUEST"),
    ]
    return Next(asks, {"credit": asks[0]["id"], "model": asks[1]["id"]}, base)


def _wording_of(parsed: Mapping[str, Any], link: str | None) -> tuple[dict[str, Any] | None, str]:
    raw = parsed.get("request")
    ask = raw if isinstance(raw, Mapping) else {}
    text = clean_text(ask.get("text"), 600)
    private = clean_text(ask.get("privateFeedbackText"), 300) if ask.get("privateFeedbackText") is not None else None
    if text is None or (ask.get("privateFeedbackText") is not None and private is None):
        return None, "request_invalid"
    note = parsed.get("ownerNote")
    if isinstance(note, str) and _STAFF.search(note):
        return None, "staff_solicitation_refused"
    return {"text": text, "privateFeedbackText": private, "link": link}, ""


def _wording_refusal(wording: Mapping[str, Any], payload: Mapping[str, Any], data: Mapping[str, Any]) -> str:
    """The shared text screens on the ask and on its private route: contact detail, a placeholder, a health word, a figure."""
    links = [wording["link"]] if wording["link"] else []
    for text in (wording["text"], wording["privateFeedbackText"]):
        code = (
            customer_text_refusal(text, language=payload["language"], rules=data["rules"], owned=set(data["owned"]), links=links)
            if text
            else ""
        )
        if code:
            return code
    return ""


def _recipient(contact: str, state: str, data: Mapping[str, Any]) -> dict[str, Any]:
    """A customer of the ask list with the visit and the consent entry that put her there."""
    card, visits = data["cards"][contact], data["visits"][contact]
    visit = max((v for v in visits if v["completed"]), key=lambda v: v["visitedOn"])
    consent = consent_for(card, "review_request")
    assert consent is not None
    return {
        "contactRef": contact,
        "threadRef": card["threadRef"],
        "factsUsed": [visit["evidence"], card["evidence"]],
        "consent": consent,
        "state": "HELD" if state == "held" else "READY",
    }


def _request_draft(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_REQUEST, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_REQUEST, res.get("model"), [])
    predictions, nei, withheld = _predictions(
        parsed.get("predictions"), data["index"], data["baselines"], "PROPOSE_REVIEW_REQUEST"
    )
    wording, why = _wording_of(parsed, data["link"])
    if wording is not None:
        why = review_ask_code(wording["text"], wording["privateFeedbackText"], wording["link"]) or _wording_refusal(
            wording, payload, data
        )
    drafts: list[dict[str, Any]] = []
    if wording is not None and not why:
        recipients = [_recipient(contact, data["states"][contact], data) for contact in data["recipients"]]
        drafts, refused = build_review_requests(
            wording, recipients, channel=payload["channel"], language=payload["language"], model=model_info(res.get("model"))
        )
        withheld.extend(refused)
    elif why:
        withheld.append({"code": why})
    done = {**data, "drafts": drafts, "predictions": predictions, "nei": nei, "withheld": withheld}
    ready = [draft for draft in drafts if draft["payload"]["state"] == "READY"]
    if not ready:
        return _request_done(done)
    checks = [
        policy_call(
            request,
            payload["channel"],
            payload["language"],
            draft["body"],
            "consent.optin,channel.window,quiet_hours,claims.domain,ai.disclosure,voice.conduct",
            f"p{number}",
            contact_id=draft["payload"]["contactRef"],
        )
        for number, draft in enumerate(ready)
    ]
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, done)


def _request_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    kept: list[dict[str, Any]] = []
    withheld = list(data["withheld"])
    number = 0
    for draft in data["drafts"]:
        if draft["payload"]["state"] == "HELD":
            kept.append(draft)
            continue
        held = only_allow(res.get(f"policy_{number}"))
        if held is None:
            draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get(f"policy_{number}"))})
            kept.append(draft)
        else:
            withheld.append({"code": held})
        number += 1
    return _request_done({**data, "drafts": kept, "withheld": withheld})


def _request_done(data: Mapping[str, Any]) -> dict[str, Any]:
    """The ask list and what follows from it: the same wording for each customer, the ones held, and each reason a customer is left out."""
    known, states = set(data["known"]), data["states"]
    drafts = list(data["drafts"])
    excluded = [contact for contact, state in states.items() if state not in {"ready", "held"}]
    held = [contact for contact, state in states.items() if state == "held"]
    listing = finding_proposal(
        "REPUTATION_FINDING", "Who the review ask goes to", "Every customer who completed a service and said yes.", "ASK_LIST", "ask_list",
        entries=[{"contactRef": contact, "state": state} for contact, state in states.items()],
        evidence=[card["evidence"] for card in data["cards"].values()], limitations=["no_sentiment_filter", "counsel_not_reviewed"],
    )  # fmt: skip
    refs = [fact["id"] for draft in drafts for fact in draft["payload"]["factsUsed"]]
    message = checked(
        known,
        observed=[item("request.eligible", {"count": len(states) - len(excluded)}, refs[:6])] if refs else [],
        unknown=[
            *([item("limit.cannot_contact", {"count": len(excluded)})] if excluded else []),
            *([item("limit.held_in_handover", {"count": len(held)})] if held else []),
            item("limit.counsel_not_reviewed"),
            item("limit.nothing_sent_yet"),
            *data["nei"],
        ][:8],
        next_step=item("request.approve_wording") if drafts else item("request.wait_for_visits"),
        options=[item("option.approve"), item("option.edit"), item("option.decline")] if drafts else [],
        evidence_refs=refs,
    )
    proposals = [*data["predictions"], *data["handovers"], listing, *drafts]
    status = "COMPLETE" if drafts and not data["withheld"] else "PARTIAL"
    return result_body(
        KIND_REQUEST, status, proposals, ["no_message_executor", "counsel_not_reviewed"], message, data["withheld"]
    )


# ------------------------------------------------------------------------------------------------ REVIEW_REPUTATION_RESULTS
def _plan_results(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if payload["placeId"] is None:
        return [], {}
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts", "connections"]),
        observe_request(request, SOURCE, {"placeId": payload["placeId"]}, "rating_and_reviews", PURPOSE),
    ]
    return requests, _ids(requests, "ledger", "context", "observe")


def _results_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    """Ledger first. The gate and the read come before a model is asked, and thin data never asks one."""
    context = res.get("context")
    known = fact_keys(context)
    gate = _gate(KIND_RESULTS, payload, context, known, True)
    if gate is not None:
        return gate
    held = {name: res[name] for name in ("ledger", "context") if name in res}
    seen = _seen(res.get("observe"), payload)
    if not ledger_ready(res.get("ledger")):
        return _results_done(payload, {"held": held, "seen": seen}, {})
    asks = [credit_request(request, "mid"), model_request(request, payload, "mid", "operation=REVIEW_REPUTATION_RESULTS")]
    return Next(asks, {"credit": asks[0]["id"], "model": asks[1]["id"]}, {"held": held, "seen": seen})


def _results(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    return _results_done(payload, data, res)


def _results_done(payload: dict[str, Any], data: Mapping[str, Any], res: Mapping[str, Any]) -> dict[str, Any]:
    full: Results = {**data["held"], **res}
    seen = data["seen"]
    known = fact_keys(full.get("context"))
    ready = ledger_ready(full.get("ledger"))
    limits = _standing(payload)[0]
    observed: list[dict[str, Any]] = []
    extra: list[dict[str, Any]] = []
    nei = ["nei.reply_time", "nei.review_velocity_two_reads"]
    if ready and seen["ok"]:
        refs = [fact["ref"] for fact in seen["facts"]][:6]
        observed.append(
            item("reviews.read_now", {"rating": _fact_value(seen, "rating"), "reviews": _fact_value(seen, "review_count")}, refs)
        )
        parsed = model_json(full.get("model"))
        index = build_index(full, ("goals", "facts"), observed=seen["evidence"])
        predictions, missing, _ = _predictions(
            parsed.get("predictions") if parsed else None, index, _baselines(full, seen), "REVIEW_REPUTATION_RESULTS"
        )
        extra = predictions
        nei.extend(entry["code"] for entry in missing)
    output = review_result(
        payload, full, skill_id=SKILL_ID, kind=KIND_RESULTS, finding_type="REPUTATION_FINDING", known=known, ask_key="reply_time",
        nei=nei, thin_nei=["nei.rating_trend"], observed=observed, extra=extra,
    )  # fmt: skip
    output["limitations"] = list(dict.fromkeys([*output["limitations"], *limits]))
    return output


# ------------------------------------------------------------------------------------------------ the operations
_READ, _READ_STEPS = staged("READ_REVIEWS", _validate("READ_REVIEWS"), _plan_read, [_read_gate, _read_assemble])
_REPLIES, _REPLIES_STEPS = staged(
    "DRAFT_REVIEW_REPLIES", _validate("DRAFT_REVIEW_REPLIES"), _plan_replies, [_replies_gate, _replies_assemble, _replies_finish]
)
_REQUEST, _REQUEST_STEPS = staged(
    "PROPOSE_REVIEW_REQUEST",
    _validate("PROPOSE_REVIEW_REQUEST", contacts=True),
    _plan_request,
    [_request_assemble, _request_draft, _request_finish],
)
_RESULTS, _RESULTS_STEPS = staged(
    "REVIEW_REPUTATION_RESULTS", _validate("REVIEW_REPUTATION_RESULTS"), _plan_results, [_results_gate, _results]
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "READ_REVIEWS"): _READ,
    (SKILL_ID, "DRAFT_REVIEW_REPLIES"): _REPLIES,
    (SKILL_ID, "PROPOSE_REVIEW_REQUEST"): _REQUEST,
    (SKILL_ID, "REVIEW_REPUTATION_RESULTS"): _RESULTS,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "READ_REVIEWS"): _READ_STEPS,
    (SKILL_ID, "DRAFT_REVIEW_REPLIES"): _REPLIES_STEPS,
    (SKILL_ID, "PROPOSE_REVIEW_REQUEST"): _REQUEST_STEPS,
    (SKILL_ID, "REVIEW_REPUTATION_RESULTS"): _RESULTS_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "READ_REVIEWS"): {"FINDING": "REPUTATION_FINDING", "HANDOVER": "REPUTATION_HANDOVER"},
    (SKILL_ID, "DRAFT_REVIEW_REPLIES"): {"MESSAGE_REPLY": "REVIEW_REPLY_DRAFT", "HANDOVER": "REPUTATION_HANDOVER"},
    (SKILL_ID, "PROPOSE_REVIEW_REQUEST"): {
        "MESSAGE_OUTBOUND": "REVIEW_REQUEST_DRAFT",
        "HANDOVER": "REPUTATION_HANDOVER",
        "FINDING": "REPUTATION_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
    },
    (SKILL_ID, "REVIEW_REPUTATION_RESULTS"): {
        "FINDING": "REPUTATION_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "LEDGER_LESSON",
    },
}

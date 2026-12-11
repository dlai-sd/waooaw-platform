"""Skill 5, Facebook Page management: the Page check, the exact posts and event text, and the results read-back. The skill proposes; the platform publishes."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 Skill 5 (SK-5-R001 to SK-5-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R203 to WC218-R217
# Constitutional basis: C-041, C-049, C-058, C-061, C-062, C-063, C-059

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_wave3_common import (
    Results,
    calendar_entries,
    clean_text,
    cost_not_cleared,
    credit_decision,
    entries,
    evidence_of,
    finding_proposal,
    ledger_ready,
    model_info,
    model_json,
    model_unavailable,
    result_body,
)
from .skill_wave4f_common import (
    NUMBER,
    ask_unless_known,
    brand_rules,
    build_index,
    checked_message,
    evidence_for,
    fact_keys,
    owner_numbers,
    prediction_for,
    review_result,
    screen_text,
)
from .skill_wave5g_common import (
    HASHTAG,
    Next,
    after_policy,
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
    owner_fact,
    policy_batch,
    read_connection,
    review_checks,
    screen_claims,
    skipped_sources,
    held_results,
    slim,
    spec_context,
    spec_credit,
    spec_ledger,
    spec_model,
    staged,
    standing_unknown,
    as_of,
)
from .skills import SkillInputDenied

SKILL_ID = "SOCIAL_CONTENT_CREATION_AND_PUBLISHING"
L4_LAYER = "skill_facebook_page@1"
CHANNEL = "FACEBOOK"
SCOPES = ("pages_manage_posts",)
HORIZON_DAYS = 28
METRICS = ("enquiries_from_page_per_month",)
# No Facebook source is built; each is said as "not observable yet" with its gate named.
NEVER_BUILT = ("facebook.page_public", "meta.page_insights")
PAGE_FIELDS = ("page_hours", "page_services", "page_call_button", "page_message_button")
NEGATIVE = frozenset({"no", "none", "missing", "not set", "false"})
KINDS = ("profile", "facts", "brand", "approved_offers", "connections")
TEXT_BOUND = 8000
FINDING_TYPE = "SOCIAL_FINDING"
CONTENT_TYPE = "SOCIAL_POST_CONTENT"
CHECK, POST, EVENT, REVIEW = "CHECK_FACEBOOK_PAGE", "PROPOSE_FACEBOOK_POSTS", "PROPOSE_FACEBOOK_EVENT", "REVIEW_PAGE_RESULTS"
OPERATION_NAMES = (CHECK, POST, EVENT, REVIEW)
Build = Callable[..., dict[str, Any]]


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = base_validate(payload, operation, L4_LAYER, frozenset({CHANNEL}), "DMA_SOCIAL_DOMAIN_INVALID")
        clean["skippedSources"] = skipped_sources(payload, ())
        if operation not in {POST, EVENT}:
            return clean
        clean["capability"] = capability_profile(payload.get("capabilityProfile"), CHANNEL, as_of(payload), False)
        clean["calendar"] = payload.get("calendar")
        if operation == EVENT:
            clean["items"] = []
            clean["assets"] = []
            return clean
        clean["items"] = calendar_items(payload.get("calendarItems"))
        clean["assets"] = assets(payload.get("assets"), 4)
        if not isinstance(clean["assets"], list):
            raise SkillInputDenied("DMA_ASSET_INVALID")
        return clean

    return validate


def _gap_unknown(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """What the skill cannot read about the Page: every source is "not observable yet", so each one is said."""
    return [item("nei.page_fields"), item("nei.page_reach"), item("nei.page_messages"), *standing_unknown(NEVER_BUILT)]


# ------------------------------------------------------------------------------------------------ CHECK_FACEBOOK_PAGE
def _first_check(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_context(["connections", "facts", "profile"]))


def _advance_check(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> dict[str, Any]:
    context = res.get("context")
    known = fact_keys(context)
    connection = read_connection(context, "facebook", SCOPES)
    kind = "FACEBOOK_PAGE_CHECK"
    held = {"connector": "facebook", "scopes": ",".join(connection["held"]) or "none"}
    observed = [item("connection.held", held, connection["refs"])] if connection["entry"] else []
    if connection["missing"]:
        finding = finding_proposal(
            FINDING_TYPE, "Facebook readiness", "What is linked and what is missing for the Page.", "READINESS", CHANNEL,
            channel=CHANNEL, missing=connection["missing"], evidence=connection["evidence"], limitations=[connection["reason"]],
        )  # fmt: skip
        return not_ready_result(
            kind, connection["reason"], connection["missing"], known, next_step=item("connect.on_provider_screen"),
            unknown=_gap_unknown(payload)[:3], observed=observed, options=[item("option.connect_now"), item("option.later")],
            proposals=[finding], refs=connection["refs"],
        )  # fmt: skip
    missing: list[dict[str, Any]] = []
    not_read: list[str] = []
    for field in PAGE_FIELDS:
        found = owner_fact(context, field)
        if found is None:
            not_read.append(field)
        elif str(found.get("value", "")).strip().lower() in NEGATIVE or found.get("value") is False:
            missing.append({"field": field, "evidence": [evidence_of(found)]})
    refs = [ref["id"] for entry in missing for ref in entry["evidence"]]
    finding = finding_proposal(
        FINDING_TYPE, "Page gaps", "What the owner says is missing on the Page.", "PAGE_GAPS", CHANNEL,
        channel=CHANNEL, missing=missing, notRead=not_read, evidence=[ref for entry in missing for ref in entry["evidence"]],
        limitations=["page_unreadable"],
    )  # fmt: skip
    asking = next((field for field in PAGE_FIELDS if field not in known), None)
    message = checked_message(
        known,
        observed=[*observed, *([item("gaps.said", {"count": len(missing)}, refs[:3])] if missing else [])],
        unknown=_gap_unknown(payload)[:8],
        ask=item(f"ask.{asking}") if asking else None,
        next_step=item("page.fix_first_gap") if missing else item("page.answer_one_question"),
        options=[item("option.done"), item("option.later")],
        evidence_refs=[*connection["refs"], *refs],
    )
    return result_body(kind, "PARTIAL" if not_read else "COMPLETE", [finding], ["page_unreadable"], message)


# ------------------------------------------------------------------------------------------------ PROPOSE_FACEBOOK_POSTS and EVENT
def _kind(event: bool) -> str:
    return "FACEBOOK_EVENT_PROPOSALS" if event else "FACEBOOK_POST_PROPOSALS"


def _first_propose(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_context(KINDS), spec_ledger(SKILL_ID, False))


def _draft(
    raw: Any,
    by_key: dict[str, dict[str, Any]],
    payload: dict[str, Any],
    rules: dict[str, list[str]],
    index: dict[str, dict[str, str]],
    owned: set[float],
) -> tuple[dict[str, Any] | None, str]:
    key = raw.get("itemKey") if isinstance(raw, Mapping) else None
    entry = by_key.get(key) if isinstance(key, str) else None
    if entry is None or not isinstance(raw, Mapping):
        return None, "item_invalid"
    profile = payload["capability"]
    caption = raw.get("text")
    if not isinstance(caption, str) or not caption.strip():
        return None, "item_invalid"
    if profile and len(caption) > profile["caption"]:
        return None, "too_long"
    text = clean_text(caption, profile["caption"] if profile else TEXT_BOUND)
    cta = clean_text(raw.get("callToAction"), 120) if raw.get("callToAction") is not None else ""
    if text is None or cta is None:
        return None, "item_invalid"
    evidence = evidence_for(index, raw.get("evidenceIds"))
    if evidence is None:
        return None, "evidence_missing"
    code = screen_text([text, cta], language=payload["language"], raw_language=raw.get("language"), rules=rules, owned=owned)
    code = code or screen_claims([text, cta], rules, relationship=payload.get("relationshipId"))
    if code:
        return None, code
    hashtags = raw.get("hashtags", [])
    if (
        not isinstance(hashtags, list)
        or len(hashtags) > (profile["hashtags"] if profile else 10)
        or not all(isinstance(tag, str) and HASHTAG.fullmatch(tag) for tag in hashtags)
    ):
        return None, "tags_invalid"
    alt = raw.get("altText")
    return {
        "itemKey": entry["key"],
        "title": entry["title"],
        "text": text,
        "callToAction": cta or None,
        "hashtags": list(hashtags),
        "altText": clean_text(alt, profile["altText"] if profile else 1000) if isinstance(alt, str) else None,
        "evidence": evidence,
        "schedule": entry["schedule"],
        "contentType": "POST",
        "limit": profile["caption"] if profile else TEXT_BOUND,
    }, ""


def _event_facts(context: Any) -> tuple[dict[str, str], str | None]:
    """The date and the place only the owner can give; the first one missing is the one question."""
    found: dict[str, str] = {}
    for name in ("event_date", "event_place"):
        fact = owner_fact(context, name)
        value = clean_text(fact.get("value"), 80) if fact else None
        if value is not None:
            found[name] = value
    missing = next((name for name in ("event_date", "event_place") if name not in found), None)
    return found, missing


def _advance_propose(event: bool) -> Callable[..., Any]:
    def advance(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
        phase = carry.get("phase", "reads")
        if phase == "reads":
            return _reads(payload, res, build, event)
        if phase == "model":
            return _model(payload, carry, {**carry["res"], **res}, build, event)
        more, rest = after_policy(payload, CHANNEL, carry, res, build)
        return more if more is not None else _finalize(payload, rest, event)

    return advance


def _reads(payload: dict[str, Any], res: Results, build: Build, event: bool) -> Any:
    kind = _kind(event)
    context = res.get("context")
    known = fact_keys(context)
    connection = read_connection(context, "facebook", SCOPES)
    if connection["missing"]:
        held = {"connector": "facebook", "scopes": ",".join(connection["held"]) or "none"}
        return not_ready_result(
            kind, connection["reason"], connection["missing"], known, next_step=item("connect.on_provider_screen"),
            unknown=_gap_unknown(payload)[:2], observed=[item("connection.held", held, connection["refs"])] if connection["entry"] else [],
            refs=connection["refs"],
        )  # fmt: skip
    details: dict[str, str] = {}
    if event:
        details, missing = _event_facts(context)
        if missing is not None:
            message = checked_message(
                known, unknown=[item("nei.event_detail", {"field": missing}), *standing_unknown(["facebook.page_public"])],
                ask=ask_unless_known(known, missing), next_step=item("event.send_detail"), options=[item("option.give_it"), item("option.skip")],
            )  # fmt: skip
            return result_body(kind, "NEEDS_INPUT", [], ["event_detail_missing"], message)
    named = ", ".join(f"{entry['key']}:{entry['title']}" for entry in payload["items"])[:2000]
    text = f"operation={payload['operation']}; " + (
        f"date={details['event_date']}; place={details['event_place']}" if event else f"items={named}"
    )
    requests, ids = batch(build, spec_credit([("model.mid", 1)]), spec_model(payload, "mid", text))
    held_res = {"context": slim(context), "ledger": slim(res.get("ledger"))}
    return Next({"phase": "model", "res": held_res, "details": details}, requests, ids)


def _model(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build, event: bool) -> Any:
    kind = _kind(event)
    context = res.get("context")
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    index = build_index(
        res, ("profile", "facts", "brand", "approved_offers"), item_entries(payload["items"]), calendar_entries(payload)
    )
    rules = brand_rules(context)
    owned = owner_numbers(entries(context, "facts") + entries(context, "approved_offers"))
    drafts: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    if event:
        draft, code = _event_draft(parsed.get("event"), payload, rules, index, owned, carry["details"])
        drafts = [draft] if draft else []
        withheld = [] if draft else [{"code": code}]
    else:
        by_key = {entry["key"]: entry for entry in payload["items"]}
        raw_posts = parsed.get("posts")
        for raw in raw_posts[:8] if isinstance(raw_posts, list) else []:
            draft, code = _draft(raw, by_key, payload, rules, index, owned)
            if draft is None:
                withheld.append({"code": code})
            elif all(draft["itemKey"] != other["itemKey"] for other in drafts):
                drafts.append(draft)
    first_key = payload["items"][0]["key"] if payload["items"] else "event"
    for number, draft in enumerate(drafts, 1):
        draft["label"] = f"d{number}"
        draft["ai"] = False
        draft["generated"] = any(a["origin"] == "PLATFORM_GENERATED" for a in payload["assets"]) and not event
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
        "res": {"context": carry["res"]["context"], "ledger": carry["res"]["ledger"]}, "drafts": drafts, "withheld": withheld,
        "prediction": prediction, "why": why, "info": model_info(res.get("model")), "details": carry["details"], "kept": [],
    }  # fmt: skip
    if not drafts:
        return _finalize(payload, rest, event)
    for draft in drafts:
        draft["ai"] = draft["generated"]
    requests, ids = policy_batch(build, payload, CHANNEL, drafts)
    return Next({**rest, "phase": "policy"}, requests, ids)


def _event_draft(
    raw: Any,
    payload: dict[str, Any],
    rules: dict[str, list[str]],
    index: dict[str, dict[str, str]],
    owned: set[float],
    details: dict[str, str],
) -> tuple[dict[str, Any] | None, str]:
    """Event words from the model's structure; the date and the place are the owner's and no invented detail passes."""
    if not isinstance(raw, Mapping):
        return None, "item_invalid"
    title, description = clean_text(raw.get("title"), 120), clean_text(raw.get("description"), 800)
    if title is None or description is None:
        return None, "item_invalid"
    evidence = evidence_for(index, raw.get("evidenceIds"))
    if evidence is None:
        return None, "evidence_missing"
    code = screen_text(
        [title, description], language=payload["language"], raw_language=raw.get("language"), rules=rules, owned=owned
    )
    code = code or screen_claims([title, description], rules, relationship=payload.get("relationshipId"))
    if code:
        return None, code
    # A number of the model's own is not the owner's: the text may only repeat the dates and figures she gave.
    if any(float(number) not in owned for number in NUMBER.findall(f"{title} {description}")):
        return None, "detail_invented"
    return {
        "itemKey": "event", "title": title, "text": f"{title}\n{details['event_date']}, {details['event_place']}\n{description}",
        "callToAction": None, "hashtags": [], "altText": None, "evidence": evidence, "schedule": None,
        "contentType": "FACEBOOK_EVENT", "limit": TEXT_BOUND,
    }, ""  # fmt: skip


def _finalize(payload: dict[str, Any], carry: dict[str, Any], event: bool) -> dict[str, Any]:
    kind = _kind(event)
    context = carry["res"]["context"]
    known = fact_keys(context)
    withheld = list(carry["withheld"])
    limits = ["page_unreadable", *([] if payload["capability"] else ["capability_unknown"])]
    info = carry["info"]
    contents: list[dict[str, Any]] = []
    for draft in carry["kept"]:
        found = [{"assetId": a["assetId"], "digest": a["digest"], "origin": a["origin"]} for a in payload["assets"]]
        generated = any(a["origin"] == "PLATFORM_GENERATED" for a in found)
        if generated and draft["labelPlan"] is None:
            withheld.append({"code": "label_plan_missing"})
            continue
        problem = check_rendering(
            CHANNEL,
            draft["text"],
            [a["assetId"] for a in found],
            draft["altText"],
            draft["hashtags"],
            draft["callToAction"],
            payload["capability"],
        )
        if problem:
            withheld.append({"code": problem})
            continue
        contents.append(_content(payload, draft, found, generated, context, info, carry["details"]))
    proposals: list[dict[str, Any]] = [carry["prediction"]] if carry["prediction"] and contents else []
    proposals.extend(contents)
    unavailable = bool(carry.get("unavailable"))
    if unavailable:
        limits.append("policy_unavailable")
    if contents:
        limits.append("counsel_not_reviewed")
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
    unknown = [
        item("nei.page_reach"),
        item("nei.page_messages"),
        *standing_unknown(NEVER_BUILT),
        *standing_unknown(payload["skippedSources"])[:1],
    ]
    if carry["prediction"] is None or not contents:
        unknown.append(item("nei.prediction", {"reason": carry["why"]}))
    if unavailable:
        unknown.append(item("limit.policy_unavailable"))
    if codes and not contents and "evidence_missing" in codes:
        unknown.append(item("nei.not_enough_information"))
    refs = [f"calendar_item:{entry['payload']['itemKey']}" for entry in contents if not event]
    refs.extend(ref["id"] for entry in contents for ref in entry["payload"]["evidence"])
    observed = [item("calendar.item_approved", {"count": len(contents)}, refs[:3])] if contents and refs else []
    message = checked_message(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=None,
        next_step=item("post.approve_exact") if contents else item("post.add_evidence"),
        options=[item("option.approve"), item("option.edit"), item("option.skip")] if contents else [],
        evidence_refs=refs,
    )
    return result_body(kind, "COMPLETE" if contents and not codes else "PARTIAL", proposals, limits, message, withheld)


def _content(
    payload: dict[str, Any],
    draft: dict[str, Any],
    found: list[dict[str, str]],
    generated: bool,
    context: Any,
    info: dict[str, str],
    details: dict[str, str],
) -> dict[str, Any]:
    profile = payload["capability"]
    event = draft["contentType"] == "FACEBOOK_EVENT"
    rendering = {
        "text": draft["text"],
        "mediaKind": "IMAGE" if found and not event else "NONE",
        "assetRefs": [{"assetId": a["assetId"], "digest": a["digest"]} for a in found] if not event else [],
        "altText": draft["altText"],
        "tags": {"hashtags": draft["hashtags"], "location": None, "collaborators": [], "productTags": []},
        "disclosure": {"aiGenerated": generated, "labelPlan": draft["labelPlan"] if generated else None},
        "callToAction": draft["callToAction"],
        "capabilityProfileVersion": profile["version"] if profile else None,
    }
    digest = digest_of(rendering)
    needs = "event executor" if event else ("facebook media executor" if found else None)
    verdict = draft["policy"]
    body: dict[str, Any] = {
        "type": CONTENT_TYPE,
        "contentType": draft["contentType"],
        "itemKey": draft["itemKey"],
        "state": "READY_FOR_REVIEW",
        "executable": needs is None,
        "needs": needs,
        "hook": None,
        "rendering": rendering,
        "renderingDigest": digest,
        "schedule": draft["schedule"],
        "reviewChecks": review_checks(generated),
        "policyVerdictId": verdict.get("verdictId"),
        "policyVerdict": {"verdict": verdict["verdict"], "ruleSetVersion": verdict["ruleSetVersion"]},
        "evidence": draft["evidence"],
        "limitations": ["counsel_not_reviewed"] + ([] if needs is None else ["executor_not_built"]),
        "itemScope": "THIS_ITEM",
        "ownerActs": ["APPROVAL", "SCOPE_CONFIRMATION"],
        **counsel(),
        **model_fields(info),
    }
    if event:
        body["details"] = {"date": details["event_date"], "place": details["event_place"], "provenance": "OWNER_SAID"}
    return {
        "proposalKey": _key("facebook", draft["contentType"].lower(), draft["itemKey"], digest),
        "kind": "CONTENT",
        "title": draft["title"][:160],
        "body": draft["text"],
        "platformId": CHANNEL,
        "payload": body,
    }


# ------------------------------------------------------------------------------------------------ REVIEW_PAGE_RESULTS
def _first_review(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_ledger(SKILL_ID, True), spec_context(["goals", "facts"]))


def _advance_review(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
    if carry.get("phase") == "review":
        return _review_final(payload, {**carry["res"], **res})
    held = held_results(res, "context", "ledger")
    if not ledger_ready(res.get("ledger")):
        return _review_final(payload, held)
    requests, ids = batch(build, spec_credit([("model.mid", 1)]), spec_model(payload, "mid", "operation=REVIEW_PAGE_RESULTS"))
    return Next({"phase": "review", "res": held}, requests, ids)


def _review_final(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    body = review_result(
        payload, res, skill_id=SKILL_ID, kind="FACEBOOK_RESULTS_REVIEW", finding_type=FINDING_TYPE, known=fact_keys(res.get("context")),
        ask_key="weekly_enquiry_count", nei=["nei.page_reach", "nei.event_responses"], thin_nei=["nei.no_improvement_claimed"],
    )  # fmt: skip
    message = body["ownerMessage"]
    message["unknown"] = [*message["unknown"], *standing_unknown(NEVER_BUILT)][:8]
    body["limitations"] = list(dict.fromkeys([*body["limitations"], "page_unreadable"]))
    return body


_CHECK, _CHECK_STEPS = staged(CHECK, _validate(CHECK), _first_check, _advance_check)
_POST, _POST_STEPS = staged(POST, _validate(POST), _first_propose, _advance_propose(False))
_EVENT, _EVENT_STEPS = staged(EVENT, _validate(EVENT), _first_propose, _advance_propose(True))
_REVIEW, _REVIEW_STEPS = staged(REVIEW, _validate(REVIEW), _first_review, _advance_review)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, CHECK): _CHECK,
    (SKILL_ID, POST): _POST,
    (SKILL_ID, EVENT): _EVENT,
    (SKILL_ID, REVIEW): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, CHECK): _CHECK_STEPS,
    (SKILL_ID, POST): _POST_STEPS,
    (SKILL_ID, EVENT): _EVENT_STEPS,
    (SKILL_ID, REVIEW): _REVIEW_STEPS,
}
_CONTENT_TYPES = {"CONTENT": CONTENT_TYPE, "FINDING": FINDING_TYPE, "PREDICTION": "PREDICTION_RANGE"}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, CHECK): {"FINDING": FINDING_TYPE},
    (SKILL_ID, POST): dict(_CONTENT_TYPES),
    (SKILL_ID, EVENT): dict(_CONTENT_TYPES),
    (SKILL_ID, REVIEW): {"FINDING": FINDING_TYPE, "LESSON": "LEDGER_LESSON"},
}

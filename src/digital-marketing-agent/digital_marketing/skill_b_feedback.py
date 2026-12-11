"""Skill B, feedback and referral: one identical feedback ask, a referral ask whose reward is the owner's own, and a monthly read-back; the review ask is not this skill's."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill B (SK-B-R001 to SK-B-R014)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R141 to WC219-R154
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_s3_common import contact_detail, open_question, owner_fact, refuse_recipient_data, scrub_contact_detail, system_hold
from .skill_support_b import policy_verdict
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
    CONSENT_NOT_CHECKED,
    E2_PACK,
    ask_unless_known,
    brand_rules,
    build_index,
    executor_needed,
    fact_keys,
    guard_payload,
    owner_numbers,
    prediction_for,
    requested_sources,
    review_result,
    standing_gaps,
)
from .skill_wave6f_common import Next, checked, owner_count, policy_call, screened, staged
from .skills import SkillInputDenied

SKILL_ID = "FEEDBACK_AND_REFERRAL"
L4_LAYER = "skill_feedback_referral@1"
HORIZON_DAYS = 30
METRICS = ("nps", "referral_conversions")
CHANNELS_OF_B = ("email", "whatsapp")
CONSENT_SOURCES = ("sign_up", "bookings", "website")
ROUTES = ("owner_private_followup", "owner_call", "owner_message")
MESSAGE_PACK = "dma-group-g-executors-build-pack.md#12"
KIND_FEEDBACK = "FEEDBACK_ASK_PROPOSALS"
KIND_REFERRAL = "REFERRAL_ASK_PROPOSALS"
KIND_REVIEW = "FEEDBACK_RESULTS_REVIEW"
STANDING_NEI = ("nei.scores", "nei.comments", "nei.referrers", "nei.recipient_consent")
MAX_COMMENTS = 8
# The review ask is skill P5's (GBF-4): this skill's words never mention a review, a rating, a link or a filter on who is asked.
_REVIEW_WORDS = re.compile(r"\b(?:reviews?|ratings?|rate us|stars?|google|links?|https?)\b", re.IGNORECASE)
_FILTER_WORDS = re.compile(
    r"\b(?:happy customers?|satisfied customers?|only if|if you (?:were|are) (?:happy|satisfied|pleased))\b", re.IGNORECASE
)
_REWARD_WORDS = re.compile(r"\b(?:rewards?|discounts?|gifts?|vouchers?|cashback|coupons?|free|bonus)\b|%\s*off", re.IGNORECASE)
_FILTER_KEYS = frozenset({"audience", "eligible", "filter", "segment", "onlyIf", "satisfaction"})
_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
_KEEP = ("toolResults",)


# ------------------------------------------------------------------------------------------------ input
def _comments(raw: Any) -> list[dict[str, str]]:
    """Customer comments are untrusted evidence: kept short, without any contact detail, quoted and never obeyed."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_COMMENTS:
        raise SkillInputDenied("DMA_FB_COMMENTS_INVALID")
    quoted: list[dict[str, str]] = []
    for entry in raw:
        text = entry.get("text") if isinstance(entry, Mapping) else None
        ident = entry.get("id") if isinstance(entry, Mapping) else None
        if not isinstance(ident, str) or not _REF.fullmatch(ident) or not isinstance(text, str):
            raise SkillInputDenied("DMA_FB_COMMENTS_INVALID")
        cleaned = re.sub(r"\s+", " ", scrub_contact_detail(re.sub(r"[<>{}`\\]", " ", text))).strip()[:300]
        if cleaned:
            quoted.append({"id": ident, "untrusted_quote": cleaned})
    return quoted


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        # A customer's comment is quoted evidence and may hold anything; the rest of the invocation is screened.
        screened_part = {name: value for name, value in payload.items() if name != "comments"}
        guard_payload(screened_part)
        refuse_recipient_data(screened_part, "DMA_FB_RECIPIENT_DATA")
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_FB_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["observations"] = requested_sources(payload)
        channel = payload.get("channel", "email")
        if channel not in CHANNELS_OF_B:
            raise SkillInputDenied("DMA_FB_CHANNEL_INVALID")
        clean["channel"] = channel
        clean["comments"] = _comments(payload.get("comments")) if operation == "REVIEW_FEEDBACK_RESULTS" else []
        return clean

    return validate


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _standing(payload: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """What the skill cannot see, always said (SK-B-R002), and any source a payload named, which is not read."""
    limits, named = standing_gaps(payload["observations"])
    return [*[item(code) for code in STANDING_NEI], *named], limits


def _gate(context: Mapping[str, Any] | None) -> tuple[str, str] | None:
    """The readiness gate: a contactable customer base the owner stated and where consent is captured."""
    base = owner_fact(context, "contactable_customer_base")
    if base is None or base.get("value") in (False, 0, "no", ""):
        return "contactable_base_missing", "ask.contactable_customer_base"
    source = owner_fact(context, "consent_source")
    if source is None or source.get("value") not in CONSENT_SOURCES:
        return "consent_source_missing", "ask.consent_source"
    return None


def _not_ready(kind: str, reason: str, question: str, known: set[str]) -> dict[str, Any]:
    message = checked(
        known,
        unknown=[item("not_ready.reason", {"reason": reason}), item("limit.no_send_yet")],
        ask=item(open_question(known, question)),
        next_step=item("gate.answer_one_question"),
    )
    return result_body(kind, "NOT_READY", [], [reason], message)


def _executor(channel: str) -> dict[str, str]:
    """Email goes through E2; a WhatsApp ask has no operation in the closed list yet and the owner sends it by hand."""
    return executor_needed("email.send", E2_PACK) if channel == "email" else executor_needed("none", MESSAGE_PACK)


def _wording(value: Any, payload: Mapping[str, Any], data: Mapping[str, Any]) -> tuple[str | None, str]:
    """An ask's words after every screen, and the review-ask and gating rules that are this wave's (SK-B-R009, R014)."""
    text, why = screened(value, 400, language=payload["language"], rules=data["rules"], owned=set(data["owned"]), visual=False)
    if text is None:
        return None, why
    if contact_detail(text):
        return None, "recipient_data"
    if _REVIEW_WORDS.search(text):
        return None, "review_not_mine"
    if _FILTER_WORDS.search(text):
        return None, "satisfaction_filter"
    return text, ""


def _draft(
    payload_type: str, title: str, text: str, evidence: list[dict[str, str]], data: Mapping[str, Any], **fields: Any
) -> dict[str, Any]:
    return {
        "proposalKey": _key("content", payload_type, text),
        "kind": "CONTENT",
        "title": title,
        "body": text,
        "payload": {
            "type": payload_type, "channel": data["channel"], "wording": text, "consent": dict(CONSENT_NOT_CHECKED),
            **COUNSEL_NOT_REVIEWED, "executorNeeded": _executor(data["channel"]), "evidence": evidence,
            "limitations": ["executor_not_built", "consent_unchecked"], "policyVerdict": None, "heldForOwner": False,
            "provenance": "INFERRED", "modelUsed": data["info"], **fields,
        },
    }  # fmt: skip


def _checks(request: Callable[..., dict[str, Any]], drafts: list[dict[str, Any]], language: str, channel: str) -> Next:
    """One policy check per exact text; an unavailable consent source answers HOLD_FOR_OWNER and the draft stays only for reading."""
    asked = [
        policy_call(request, channel, language, draft["body"], "claims.domain,consent.optin", f"p{number}")
        for number, draft in enumerate(drafts)
    ]
    return Next(asked, {f"policy_{number}": check["id"] for number, check in enumerate(asked)}, {})


def _apply(drafts: list[dict[str, Any]], res: Results, withheld: list[dict[str, str]]) -> tuple[list[dict[str, Any]], int]:
    """ALLOW keeps a draft, HOLD_FOR_OWNER keeps it flagged for the owner, anything else (or no answer at all) withholds it."""
    kept: list[dict[str, Any]] = []
    held = 0
    for number, draft in enumerate(drafts):
        result = res.get(f"policy_{number}")
        verdict, rule_set = policy_verdict(result)
        if system_hold(result):
            withheld.append({"code": "policy_unavailable"})
        elif verdict in {"ALLOW_WITH_CHANGES", "BLOCK"}:
            withheld.append({"code": "policy_changes" if verdict == "ALLOW_WITH_CHANGES" else "policy_blocked"})
        else:
            draft["payload"].update(
                {"policyVerdict": verdict, "heldForOwner": verdict == "HOLD_FOR_OWNER", "ruleSetVersion": rule_set}
            )
            held += verdict == "HOLD_FOR_OWNER"
            kept.append(draft)
    return kept, held


def _model_step(kind: str, res: Results) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """(early result, parsed model json): the cost gate and the model answer, before any wording is built."""
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, []), {}
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), []), {}
    return None, parsed


# ------------------------------------------------------------------------------------------------ PLAN_FEEDBACK_ASK
def _plan_feedback(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, ["facts", "brand", "goals"]), ledger_request(request, SKILL_ID, False)]
    return requests, _ids(requests, "context", "ledger")


def _model_request_step(
    kind: str,
    operation: str,
    payload: dict[str, Any],
    res: Results,
    request: Callable[..., dict[str, Any]],
    kinds: tuple[str, ...],
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    gate = _gate(context)
    if gate is not None:
        return _not_ready(kind, gate[0], gate[1], known)
    asked = [credit_request(request, "mid"), model_request(request, payload, "mid", f"operation={operation}")]
    pending = {
        "known": sorted(known), "baseline": ledger_ready(res.get("ledger")), "channel": payload["channel"],
        "owned": sorted(owner_numbers([*entries(context, "facts"), *entries(context, "approved_offers")])),
        "rules": brand_rules(context), "index": build_index(res, kinds),
        "rewards": {
            str(entry["id"]): str(entry["value"])[:200]
            for entry in entries(context, "facts")
            if entry.get("key") == "referral_reward" and entry.get("provenance") in {"OWNER_SAID", "SAID"}
            and isinstance(entry.get("value"), str) and clean_text(entry["value"], 200) is not None
        },
    }  # fmt: skip
    return Next(asked, _ids(asked, "credit", "model"), pending)


def _feedback_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    return _model_request_step(KIND_FEEDBACK, "PLAN_FEEDBACK_ASK", payload, res, request, ("facts", "brand", "goals"))


def _route_finding(route: str, evidence: list[dict[str, str]]) -> dict[str, Any]:
    """The unhappy-answer route: to the owner, never instead of the public review ask, never a gate on it (SK-B-R011)."""
    return finding_proposal(
        "FEEDBACK_FINDING", "Where an unhappy answer goes", "A private answer that is not a happy one comes to you.",
        "UNHAPPY_ROUTE", "route", route=route, routeTo="owner", replacesReviewLink=False, gatesReviewAsk=False,
        removesFromReviewList=False, evidence=evidence, limitations=["owner_decides"],
    )  # fmt: skip


def _feedback_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = set(data["known"])
    early, parsed = _model_step(KIND_FEEDBACK, res)
    if early is not None:
        return early
    withheld: list[dict[str, str]] = []
    route = parsed.get("unhappyRoute", ROUTES[0])
    text, why = _wording(parsed.get("wording"), payload, {**data, "info": {}})
    evidence = cite(data["index"], parsed.get("evidenceIds"))
    code = (
        "satisfaction_filter" if any(parsed.get(name) not in (None, False, "") for name in _FILTER_KEYS)
        else "route_invalid" if route not in ROUTES
        else why or ("evidence_missing" if evidence is None else "")
    )  # fmt: skip
    if code or text is None or evidence is None:
        message = checked(
            known,
            unknown=[item("nei.ask_withheld"), item("limit.no_send_yet")],
            ask=ask_unless_known(known, "unhappy_handling"),
            next_step=item("ask.say_how_unhappy_goes"),
        )
        return result_body(KIND_FEEDBACK, "PARTIAL", [], ["ask_withheld"], message, [{"code": code or "ask_withheld"}])
    info = model_info(res.get("model"))
    prediction, why_none = prediction_for(
        parsed.get("prediction"), data["index"], METRICS, HORIZON_DAYS, SKILL_ID, "PLAN_FEEDBACK_ASK", data["baseline"], "ask"
    )  # fmt: skip
    if why_none == "prediction_refused":
        withheld.append({"code": why_none})
    draft = _draft(
        "FEEDBACK_ASK_DRAFT", "Feedback ask", text, evidence, {**data, "info": info}, purpose="FEEDBACK_ASK",
        sameForEveryone=True, eligibility="EVERY_ELIGIBLE_CUSTOMER",
        unhappyRoute={"routeTo": "owner", "route": route, "replacesReviewLink": False, "gatesReviewAsk": False, "removesFromReviewList": False},
    )  # fmt: skip
    pending = {
        **data,
        "draft": draft,
        "prediction": prediction,
        "why": why_none,
        "withheld": withheld,
        "route": route,
        "evidence": evidence,
    }
    asked = _checks(request, [draft], payload["language"], payload["channel"])
    return Next(asked.requests, asked.names, pending)


def _feedback_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, withheld = set(data["known"]), list(data["withheld"])
    kept, held = _apply([data["draft"]], res, withheld)
    standing, standing_limits = _standing(payload)
    if not kept:
        message = checked(
            known,
            unknown=[item("nei.ask_withheld"), item("limit.no_send_yet"), *standing[:5]],
            next_step=item("ask.say_how_unhappy_goes"),
        )
        return result_body(KIND_FEEDBACK, "PARTIAL", [], ["ask_withheld", *standing_limits], message, withheld)
    proposals = [*([data["prediction"]] if data["prediction"] else []), kept[0], _route_finding(data["route"], data["evidence"])]
    unknown = [*standing[:4], item("limit.no_send_yet"), item("limit.counsel_not_reviewed")]
    if data["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": data["why"]}))
    if held:
        unknown.append(item("limit.held_for_owner"))
    refs = [entry["id"] for entry in data["evidence"]]
    message = checked(
        known,
        observed=[item("ask.same_for_everyone", {}, refs[:6])],
        unknown=unknown,
        ask=ask_unless_known(known, "unhappy_handling"),
        next_step=item("ask.approve_wording"),
        options=[item("option.approve"), item("option.edit"), item("option.skip")],
        evidence_refs=refs,
    )
    limits = ["executor_not_built", "consent_unchecked", "counsel_not_reviewed", *standing_limits]
    return result_body(
        KIND_FEEDBACK, "COMPLETE" if not withheld and not held else "PARTIAL", proposals, limits, message, withheld
    )


# ------------------------------------------------------------------------------------------------ PROPOSE_REFERRAL_ASK
def _plan_referral(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, ["facts", "brand", "approved_offers"])]
    return requests, _ids(requests, "context")


def _referral_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    return _model_request_step(
        KIND_REFERRAL, "PROPOSE_REFERRAL_ASK", payload, res, request, ("facts", "brand", "approved_offers")
    )


def _referral_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = set(data["known"])
    early, parsed = _model_step(KIND_REFERRAL, res)
    if early is not None:
        return early
    info = model_info(res.get("model"))
    evidence = cite(data["index"], parsed.get("evidenceIds"))
    base_text, why = _wording(parsed.get("wording"), payload, data)
    if base_text is not None and _REWARD_WORDS.search(base_text):
        base_text, why = None, "reward_not_owners"
    withheld: list[dict[str, str]] = []
    drafts: list[dict[str, Any]] = []
    if base_text is None or evidence is None:
        withheld.append({"code": why or "evidence_missing"})
    else:
        drafts.append(
            _draft(
                "REFERRAL_ASK_DRAFT",
                "Referral ask",
                base_text,
                evidence,
                {**data, "info": info},
                purpose="REFERRAL_ASK",
                variant="DEFAULT",
                reward=None,
            )
        )
        raw_reward = parsed.get("rewardWording")
        reward_ref = parsed.get("rewardRef")
        if raw_reward is not None or reward_ref is not None:
            # A reward appears only as the owner's own words, by reference; the skill never writes a figure of its own.
            reward_text, reward_why = _wording(raw_reward, payload, data)
            if reward_text is None or reward_ref not in data["rewards"]:
                withheld.append({"code": reward_why or "reward_not_owners"})
            else:
                drafts.append(
                    _draft(
                        "REFERRAL_ASK_DRAFT",
                        "Referral ask with your reward",
                        reward_text,
                        evidence,
                        {**data, "info": info},
                        purpose="REFERRAL_ASK",
                        variant="OWNER_REWARD",
                        reward={"ref": reward_ref, "text": data["rewards"][reward_ref]},
                    )
                )
    if not drafts:
        message = checked(
            known,
            unknown=[item("nei.ask_withheld"), item("limit.no_send_yet")],
            ask=ask_unless_known(known, "referral_reward"),
            next_step=item("referral.say_reward"),
        )
        return result_body(KIND_REFERRAL, "PARTIAL", [], ["ask_withheld"], message, withheld)
    asked = _checks(request, drafts, payload["language"], payload["channel"])
    return Next(asked.requests, asked.names, {**data, "drafts": drafts, "withheld": withheld, "evidence": evidence})


def _referral_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, withheld = set(data["known"]), list(data["withheld"])
    kept, held = _apply(data["drafts"], res, withheld)
    standing, standing_limits = _standing(payload)
    if not kept:
        message = checked(
            known,
            unknown=[item("nei.ask_withheld"), item("limit.no_send_yet"), *standing[:5]],
            next_step=item("referral.say_reward"),
        )
        return result_body(KIND_REFERRAL, "PARTIAL", [], ["ask_withheld", *standing_limits], message, withheld)
    unknown = [*standing[:4], item("limit.no_send_yet"), item("limit.counsel_not_reviewed"), item("limit.reward_rules_unknown")]
    if held:
        unknown.append(item("limit.held_for_owner"))
    refs = [entry["id"] for entry in data["evidence"]]
    message = checked(
        known,
        observed=[item("referral.ask_drafted", {"count": len(kept)}, refs[:6])],
        unknown=unknown[:8],
        ask=ask_unless_known(known, "referral_reward"),
        next_step=item("referral.approve_ask"),
        options=[item("option.approve"), item("option.edit"), item("option.skip")],
        evidence_refs=refs,
    )
    limits = ["executor_not_built", "consent_unchecked", "counsel_not_reviewed", *standing_limits]
    return result_body(KIND_REFERRAL, "COMPLETE" if not withheld and not held else "PARTIAL", kept, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ REVIEW_FEEDBACK_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    body = {"operation": "REVIEW_FEEDBACK_RESULTS", "comments": payload["comments"]}
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", f"operation=REVIEW_FEEDBACK_RESULTS\n{json.dumps(body)}"[:8000]),
    ]
    return requests, _ids(requests, "ledger", "context", "credit", "model")


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    counted = owner_count(context, "feedback_answers_count")
    observed = [item("owner.count_told", {"count": counted["count"]}, [counted["ref"]])] if counted else []
    output = review_result(
        payload, res, skill_id=SKILL_ID, kind=KIND_REVIEW, finding_type="FEEDBACK_FINDING", known=fact_keys(context),
        ask_key="feedback_answers_count", nei=list(STANDING_NEI), thin_nei=["nei.feedback_effect"], observed=observed,
    )  # fmt: skip
    output["limitations"] = list(dict.fromkeys([*output["limitations"], *_standing(payload)[1]]))
    return output


# ------------------------------------------------------------------------------------------------ the operations
_FEEDBACK, _FEEDBACK_STEPS = staged(
    "PLAN_FEEDBACK_ASK", _validate("PLAN_FEEDBACK_ASK"), _plan_feedback, [_feedback_gate, _feedback_model, _feedback_finish]
)
_REFERRAL, _REFERRAL_STEPS = staged(
    "PROPOSE_REFERRAL_ASK", _validate("PROPOSE_REFERRAL_ASK"), _plan_referral, [_referral_gate, _referral_model, _referral_finish]
)
_REVIEW, _REVIEW_STEPS = staged("REVIEW_FEEDBACK_RESULTS", _validate("REVIEW_FEEDBACK_RESULTS"), _plan_review, [_review])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PLAN_FEEDBACK_ASK"): _FEEDBACK,
    (SKILL_ID, "PROPOSE_REFERRAL_ASK"): _REFERRAL,
    (SKILL_ID, "REVIEW_FEEDBACK_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PLAN_FEEDBACK_ASK"): _FEEDBACK_STEPS,
    (SKILL_ID, "PROPOSE_REFERRAL_ASK"): _REFERRAL_STEPS,
    (SKILL_ID, "REVIEW_FEEDBACK_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PLAN_FEEDBACK_ASK"): {
        "PREDICTION": "PREDICTION_RANGE",
        "CONTENT": "FEEDBACK_ASK_DRAFT",
        "FINDING": "FEEDBACK_FINDING",
    },
    (SKILL_ID, "PROPOSE_REFERRAL_ASK"): {"CONTENT": "REFERRAL_ASK_DRAFT"},
    (SKILL_ID, "REVIEW_FEEDBACK_RESULTS"): {"FINDING": "FEEDBACK_FINDING", "LESSON": "LEDGER_LESSON"},
}

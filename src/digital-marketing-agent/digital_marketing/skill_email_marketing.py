"""Skill 15, email marketing: what is missing before any email, drafts with an unsubscribe line for the owner to approve one by one, and a monthly read-back."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill 15 (SK-15-R001 to SK-15-R015)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R126 to WC219-R140
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_s3_common import (
    TIME_OF_DAY,
    contact_detail,
    domain_of,
    eligible_audience,
    open_question,
    owner_fact,
    refuse_recipient_data,
    system_hold,
)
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
    evidence_of,
    finding_proposal,
    is_number,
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

SKILL_ID = "EMAIL_MARKETING"
L4_LAYER = "skill_email_marketing@1"
HORIZON_DAYS = 30
METRICS = ("email_attributed_bookings",)
PURPOSES = ("WELCOME", "NEWSLETTER", "REACTIVATION")
CONSENT_SOURCES = ("sign_up", "bookings", "website")
MAX_DRAFTS = 4
SEND_WINDOW_HOURS = 24
PLAN_WINDOW_HOURS = 72
KIND_READINESS = "EMAIL_READINESS"
KIND_PLAN = "EMAIL_PLAN_PROPOSALS"
KIND_REVIEW = "EMAIL_RESULTS_REVIEW"
STANDING_NEI = ("nei.list_size", "nei.opens", "nei.clicks", "nei.dns_records", "nei.recipient_consent")
# A draft never carries a send time: quiet hours and caps are the platform's rule set (SK-15-R010).
SEND_TIME_KEYS = frozenset({"sendAt", "sendTime", "sendOn", "scheduledFor", "scheduledAt", "time", "when"})
_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
_KEEP = ("toolResults",)
_OWNER_STEP = {"sending_domain": "tell_sending_domain", "consent_source": "tell_consent_source", "sender_records": "add_records"}
_QUESTION = {
    "sending_domain": "ask.sending_domain",
    "consent_source": "ask.consent_source",
    "sender_records": "ask.sender_records",
}


# ------------------------------------------------------------------------------------------------ input
def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        refuse_recipient_data(payload, "DMA_EM_RECIPIENT_DATA")
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_EM_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["observations"] = requested_sources(payload)
        theme = payload.get("themeRef")
        if theme is not None and not (isinstance(theme, str) and _REF.fullmatch(theme)):
            raise SkillInputDenied("DMA_EM_THEME_INVALID")
        clean["themeRef"] = theme
        return clean

    return validate


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _standing(payload: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """What the skill cannot see, always said (SK-15-R002), and any source a payload named, which is not read."""
    limits, named = standing_gaps(payload["observations"])
    return [*[item(code) for code in STANDING_NEI], *named], limits


def _sender(context: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The sending domain the owner said, never the local part of an address."""
    for key in ("sending_domain", "sending_address"):
        fact = owner_fact(context, key)
        domain = domain_of(fact.get("value")) if fact else None
        if fact is not None and domain is not None:
            return {"domain": domain, "evidence": fact["evidence"]}
    return None


def _consent_source(context: Mapping[str, Any] | None) -> dict[str, Any] | None:
    fact = owner_fact(context, "consent_source")
    if fact is None or fact.get("value") not in CONSENT_SOURCES:
        return None
    return {"value": fact["value"], "evidence": fact["evidence"]}


def _records_confirmed(context: Mapping[str, Any] | None) -> dict[str, str] | None:
    fact = owner_fact(context, "sender_records_confirmed")
    return fact["evidence"] if fact is not None and fact.get("value") is True else None


def _authentication(context: Mapping[str, Any] | None) -> str:
    """Never "ready to send": the records are the owner's word at best, and the skill cannot see DNS (SK-15-R011)."""
    return "OWNER_SAID" if _records_confirmed(context) is not None else "NOT_VERIFIED"


def _not_ready(reason: str, question: str, known: set[str]) -> dict[str, Any]:
    message = checked(
        known,
        unknown=[item("not_ready.reason", {"reason": reason}), item("limit.no_send_yet")],
        ask=item(open_question(known, question)),
        next_step=item("gate.answer_one_question"),
    )
    return result_body(KIND_PLAN, "NOT_READY", [], [reason], message)


# ------------------------------------------------------------------------------------------------ CHECK_EMAIL_READINESS
def _plan_readiness(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, ["facts", "profile", "connections"])]
    return requests, _ids(requests, "context")


def _label(field: str, value: Any, evidence: Mapping[str, str]) -> dict[str, Any]:
    return {
        "proposalKey": _key("email_label", field, str(value)),
        "kind": "PROFILE_LABEL",
        "title": field,
        "body": "A fact you told me about email.",
        "payload": {
            "type": "EMAIL_FACT_LABEL", "field": field, "value": value, "provenance": "OWNER_SAID",
            "observedAt": evidence["observedAt"], "evidenceRefs": [evidence["id"]],
        },
    }  # fmt: skip


def _readiness(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    known = fact_keys(context)
    sender, consent, records = _sender(context), _consent_source(context), _records_confirmed(context)
    audience = eligible_audience(context, "email")
    missing = [
        name
        for name, present in (("sending_domain", sender), ("consent_source", consent), ("sender_records", records))
        if present is None
    ]
    used = [entry["evidence"] for entry in (sender, consent) if entry is not None] + ([records] if records is not None else [])
    labels = []
    if sender is not None:
        labels.append(_label("sendingDomain", sender["domain"], sender["evidence"]))
    if consent is not None:
        labels.append(_label("consentSource", consent["value"], consent["evidence"]))
    finding = finding_proposal(
        "EMAIL_FINDING", "What is missing before any email", "What still has to be in place, and the one step that is yours.",
        "READINESS_GAPS", "readiness", missing=missing, ownerStep=_OWNER_STEP[missing[0]] if missing else "none", evidence=used,
        limitations=["sender_unverified", "counsel_not_reviewed"],
    )  # fmt: skip
    standing, standing_limits = _standing(payload)
    verified = item("limit.sender_not_verified") if records is None else item("limit.sender_owner_said")
    refs = [entry["id"] for entry in used]
    if audience is not None:
        refs = [*refs, audience["evidence"]["id"]]
    message = checked(
        known,
        observed=[
            *([item("email.facts_read", {"count": len(used)}, refs[:6])] if used else []),
            *([item("audience.eligible", {"count": audience["count"]}, [audience["evidence"]["id"]])] if audience is not None else []),
        ],
        unknown=[*standing[:5], verified, item("limit.no_send_yet"), item("limit.counsel_not_reviewed"), *standing[5:]],
        ask=item(open_question(known, _QUESTION[missing[0]])) if missing else None,
        next_step=item("email.do_one_step") if missing else item("email.plan_when_ready"),
        options=[item("option.done"), item("option.need_help"), item("option.later")] if missing else [],
        evidence_refs=refs,
    )
    limits = ["sender_unverified", "counsel_not_reviewed", *standing_limits]
    return result_body(KIND_READINESS, "PARTIAL" if missing else "COMPLETE", [finding, *labels], limits, message)


# ------------------------------------------------------------------------------------------------ PROPOSE_EMAIL_PLAN
def _plan_email(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["facts", "brand", "approved_offers", "goals"]),
        ledger_request(request, SKILL_ID, False),
    ]
    return requests, _ids(requests, "context", "ledger")


def _frequency(context: Mapping[str, Any] | None) -> int | float | None:
    fact = owner_fact(context, "email_frequency_per_month")
    value = fact.get("value") if fact else None
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 else None


def _email_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    if _sender(context) is None:
        return _not_ready("sending_domain_missing", "ask.sending_domain", known)
    if _consent_source(context) is None:
        return _not_ready("consent_source_missing", "ask.consent_source", known)
    offers = [entry["id"] for entry in entries(context, "approved_offers") if evidence_of(entry) is not None]
    body = {
        "operation": "PROPOSE_EMAIL_PLAN",
        "offerIds": offers[:8],
        "themeRef": payload["themeRef"],
        "purposes": list(PURPOSES),
    }
    asked = [
        credit_request(request, "mid"),
        model_request(request, payload, "mid", f"operation=PROPOSE_EMAIL_PLAN\n{json.dumps(body)}"),
    ]
    pending = {
        "known": sorted(known), "offers": offers, "frequency": _frequency(context), "baseline": ledger_ready(res.get("ledger")),
        "owned": sorted(owner_numbers([*entries(context, "facts"), *entries(context, "approved_offers")])),
        "rules": brand_rules(context), "auth": _authentication(context),
        "index": build_index(res, ("facts", "brand", "approved_offers", "goals")),
    }  # fmt: skip
    return Next(asked, _ids(asked, "credit", "model"), pending)


def _email(
    raw: Any, payload: Mapping[str, Any], data: Mapping[str, Any], info: Mapping[str, str]
) -> tuple[dict[str, Any] | None, str]:
    """One email draft or the reason it is not emitted: unsubscribe line, no send time, no recipient data, the offer by id."""
    if not isinstance(raw, Mapping):
        return None, "email_invalid"
    if SEND_TIME_KEYS & set(raw):
        return None, "send_time_refused"
    purpose = raw.get("purpose")
    if purpose not in PURPOSES:
        return None, "purpose_invalid"
    owned, rules, language = set(data["owned"]), data["rules"], payload["language"]
    variants = raw.get("subjectVariants")
    subjects: list[str] = []
    for value in variants[:3] if isinstance(variants, list) else []:
        text, _ = screened(value, 120, language=language, rules=rules, owned=owned, visual=False)
        if text is not None:
            subjects.append(text)
    body, why = screened(raw.get("body"), 1500, language=language, rules=rules, owned=owned, visual=False)
    unsubscribe, _ = screened(raw.get("unsubscribeLine"), 200, language=language, rules=rules, owned=owned, visual=False)
    if not subjects or body is None:
        return None, why or "email_invalid"
    texts = [*subjects, body, unsubscribe or ""]
    if any(TIME_OF_DAY.search(text) for text in texts):
        return None, "send_time_refused"
    if any(contact_detail(text) for text in texts):
        return None, "recipient_data"
    if unsubscribe is None or "unsubscribe" not in unsubscribe.lower():
        return None, "unsubscribe_missing"
    offer = raw.get("offerId")
    if (data["offers"] and offer not in data["offers"]) or (not data["offers"] and offer is not None):
        return None, "offer_not_cited"
    if purpose == "REACTIVATION" and payload["themeRef"] is None:
        return None, "theme_missing"
    ids = raw.get("evidenceIds")
    wanted = [*(ids if isinstance(ids, list) else []), *([offer] if offer else [])]
    evidence = cite(data["index"], wanted)
    if evidence is None:
        return None, "evidence_missing"
    return {
        "proposalKey": _key("email", str(purpose), subjects[0], body),
        "kind": "CONTENT",
        "title": f"Email: {str(purpose).title()}",
        "body": body,
        "payload": {
            "type": "EMAIL_DRAFT", "purpose": purpose, "channel": "EMAIL", "subjectVariants": subjects, "body": body,
            "unsubscribeLine": unsubscribe, "offerRef": offer, "themeRef": payload["themeRef"], "consent": dict(CONSENT_NOT_CHECKED),
            **COUNSEL_NOT_REVIEWED, "senderAuthentication": data["auth"], "approvalWindowHours": SEND_WINDOW_HOURS,
            "itemScope": "THIS_ITEM", "ownerActs": ["APPROVAL"], "executorNeeded": executor_needed("email.send", E2_PACK),
            "evidence": evidence, "limitations": ["executor_not_built", "consent_unchecked"], "policyVerdict": None,
            "heldForOwner": False, "provenance": "INFERRED", "modelUsed": dict(info),
        },
    }, ""  # fmt: skip


def _plan_refused(code: str, known: set[str], ask_key: str | None) -> dict[str, Any]:
    ask = ask_unless_known(known, ask_key) if ask_key else None
    message = checked(
        known, unknown=[item("nei.plan_withheld"), item("limit.no_send_yet")], ask=ask, next_step=item("plan.say_your_frequency")
    )
    return result_body(KIND_PLAN, "PARTIAL", [], [code], message, [{"code": code}])


def _email_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = set(data["known"])
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_PLAN, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_PLAN, res.get("model"), [])
    sequence = parsed.get("sequence")
    claimed = sequence.get("frequencyPerMonth") if isinstance(sequence, Mapping) else None
    if claimed is not None:
        if not is_number(claimed) or data["frequency"] is None:
            return _plan_refused("frequency_not_owners", known, "email_frequency_per_month")
        if claimed > data["frequency"]:
            return _plan_refused("frequency_above_owner", known, None)
    info = model_info(res.get("model"))
    raw_emails = parsed.get("emails")
    drafts: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for raw in raw_emails[:MAX_DRAFTS] if isinstance(raw_emails, list) else []:
        draft, code = _email(raw, payload, data, info)
        if draft is None:
            withheld.append({"code": code})
        else:
            drafts.append(draft)
    if not drafts:
        message = checked(
            known, unknown=[item("nei.drafts_withheld"), item("limit.no_send_yet")], next_step=item("plan.say_your_frequency")
        )
        return result_body(KIND_PLAN, "PARTIAL", [], ["drafts_withheld"], message, withheld)
    prediction, why = prediction_for(
        parsed.get("prediction"), data["index"], METRICS, HORIZON_DAYS, SKILL_ID, "PROPOSE_EMAIL_PLAN", data["baseline"], "plan"
    )  # fmt: skip
    if why == "prediction_refused":
        withheld.append({"code": why})
    steps = sequence.get("steps") if isinstance(sequence, Mapping) else None
    kept_steps = [step for step in (steps if isinstance(steps, list) else []) if step in PURPOSES][:3]
    checks = [
        policy_call(
            request, "email", payload["language"], f"{draft['payload']['subjectVariants'][0]}\n{draft['body']}\n{draft['payload']['unsubscribeLine']}",
            "claims.domain,consent.optin", f"p{number}",
        )
        for number, draft in enumerate(drafts)
    ]  # fmt: skip
    pending = {
        **data,
        "drafts": drafts,
        "withheld": withheld,
        "prediction": prediction,
        "why": why,
        "steps": kept_steps,
        "info": info,
    }
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, pending)


def _email_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, withheld = set(data["known"]), list(data["withheld"])
    kept: list[dict[str, Any]] = []
    held = 0
    for number, draft in enumerate(data["drafts"]):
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
    standing, standing_limits = _standing(payload)
    if not kept:
        message = checked(
            known,
            unknown=[item("nei.drafts_withheld"), item("limit.no_send_yet"), *standing[:5]],
            next_step=item("plan.say_your_frequency"),
        )
        return result_body(KIND_PLAN, "PARTIAL", [], ["drafts_withheld", *standing_limits], message, withheld)
    proposals: list[dict[str, Any]] = [*([data["prediction"]] if data["prediction"] else []), *kept]
    evidence = list({entry["id"]: entry for draft in kept for entry in draft["payload"]["evidence"]}.values())
    if data["steps"]:
        node: dict[str, Any] = {
            "proposalKey": _key("email_sequence", *data["steps"], str(payload["themeRef"])),
            "kind": "PLAN_NODE",
            "levelId": "EMAIL_SEQUENCE",
            "title": "Email sequence",
            "body": "The order of the emails; each one is approved on its own.",
            "payload": {
                "type": "EMAIL_SEQUENCE_NODE", "steps": data["steps"], "frequencyPerMonth": data["frequency"],
                "approvalClass": "PLAN_72H", "approvalWindowHours": PLAN_WINDOW_HOURS, "sendsInheritApproval": False,
                "themeRef": payload["themeRef"], "executorNeeded": executor_needed("email.send", E2_PACK),
                "evidence": evidence, "limitations": ["no_email_scheduler"],
            },
        }  # fmt: skip
        if payload["themeRef"] is not None:
            node["parentProposalKey"] = payload["themeRef"]
        proposals.append(node)
    unknown = [*standing[:5]]
    if data["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": data["why"]}))
    unknown.append(item("limit.sender_not_verified") if data["auth"] == "NOT_VERIFIED" else item("limit.sender_owner_said"))
    if held:
        unknown.append(item("limit.held_for_owner"))
    unknown += [item("limit.no_send_yet"), item("limit.counsel_not_reviewed")]
    refs = [entry["id"] for entry in evidence]
    limits = ["executor_not_built", "consent_unchecked", "counsel_not_reviewed", *standing_limits]
    message = checked(
        known,
        observed=[item("email.drafts_ready", {"count": len(kept)}, refs[:6])],
        unknown=unknown[:8],
        ask=ask_unless_known(known, "email_frequency_per_month") if data["steps"] else None,
        next_step=item("email.approve_first_draft"),
        options=[item("option.approve"), item("option.edit"), item("option.skip")],
        evidence_refs=refs,
    )
    status = "COMPLETE" if len(kept) == len(data["drafts"]) and not withheld and not held else "PARTIAL"
    return result_body(KIND_PLAN, status, proposals, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ REVIEW_EMAIL_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_EMAIL_RESULTS"),
    ]
    return requests, _ids(requests, "ledger", "context", "credit", "model")


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    counted = owner_count(context, "email_bookings_count")
    observed = [item("owner.count_told", {"count": counted["count"]}, [counted["ref"]])] if counted else []
    output = review_result(
        payload, res, skill_id=SKILL_ID, kind=KIND_REVIEW, finding_type="EMAIL_FINDING", known=fact_keys(context),
        ask_key="email_bookings_count", nei=list(STANDING_NEI), thin_nei=["nei.email_effect"], observed=observed,
    )  # fmt: skip
    output["limitations"] = list(dict.fromkeys([*output["limitations"], *_standing(payload)[1]]))
    return output


# ------------------------------------------------------------------------------------------------ the operations
_READINESS, _READINESS_STEPS = staged("CHECK_EMAIL_READINESS", _validate("CHECK_EMAIL_READINESS"), _plan_readiness, [_readiness])
_PLAN, _PLAN_STEPS = staged(
    "PROPOSE_EMAIL_PLAN", _validate("PROPOSE_EMAIL_PLAN"), _plan_email, [_email_gate, _email_model, _email_finish]
)
_REVIEW, _REVIEW_STEPS = staged("REVIEW_EMAIL_RESULTS", _validate("REVIEW_EMAIL_RESULTS"), _plan_review, [_review])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "CHECK_EMAIL_READINESS"): _READINESS,
    (SKILL_ID, "PROPOSE_EMAIL_PLAN"): _PLAN,
    (SKILL_ID, "REVIEW_EMAIL_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "CHECK_EMAIL_READINESS"): _READINESS_STEPS,
    (SKILL_ID, "PROPOSE_EMAIL_PLAN"): _PLAN_STEPS,
    (SKILL_ID, "REVIEW_EMAIL_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "CHECK_EMAIL_READINESS"): {"FINDING": "EMAIL_FINDING", "PROFILE_LABEL": "EMAIL_FACT_LABEL"},
    (SKILL_ID, "PROPOSE_EMAIL_PLAN"): {
        "PREDICTION": "PREDICTION_RANGE",
        "CONTENT": "EMAIL_DRAFT",
        "PLAN_NODE": "EMAIL_SEQUENCE_NODE",
    },
    (SKILL_ID, "REVIEW_EMAIL_RESULTS"): {"FINDING": "EMAIL_FINDING", "LESSON": "LEDGER_LESSON"},
}

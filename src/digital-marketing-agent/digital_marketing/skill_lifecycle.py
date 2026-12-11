"""Skill 16, customer lifecycle: a reminder and recall plan, the weekly list of who is due, reactivation batches and the results read-back, all as proposals for the owner to approve."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §7 Skill 16 (SK-16-R001 to SK-16-R014)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R084 to WC219-R097
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_reputation import ask_state, build_review_requests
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
    CONSENT_NOT_CHECKED,
    ask_unless_known,
    brand_rules,
    build_index,
    fact_keys,
    first_fact,
    guard_payload,
    owner_numbers,
    prediction_for,
    requested_sources,
    review_result,
    standing_gaps,
)
from .skill_wave6f_common import Next, checked, only_allow, policy_call, refusal, rule_set_of, staged
from .skill_wave7s2_common import (
    COUNSEL,
    HANDOVER_CLASSES,
    approved_offers,
    consent_for,
    contact_requests,
    credit_items_request,
    customer_draft,
    customer_text_refusal,
    handover_proposal,
    iso_date,
    message_unit,
    offer_refusal,
    outbound_proposal,
    read_batch,
    requested_executor,
    stop_result,
    visit_records,
)
from .skills import SkillInputDenied

SKILL_ID = "CUSTOMER_LIFECYCLE"
L4_LAYER = "skill_customer_lifecycle@1"
READY_SKILL = "WHATSAPP_BUSINESS_ENGAGEMENT"
HORIZON_DAYS = 90
METRICS = ("repeat_booking_rate",)
MAX_CONTACTS = 6
LIFECYCLE_CHANNELS = frozenset({"whatsapp", "email"})
KIND_PLAN = "LIFECYCLE_PLAN_PROPOSALS"
KIND_DUE = "DUE_MESSAGE_PROPOSALS"
KIND_REACTIVATION = "REACTIVATION_PROPOSALS"
KIND_RESULTS = "LIFECYCLE_RESULTS_REVIEW"
# The kind of message a model may name -> (payload purpose of ADR-071, purpose of the consent entry it needs).
MESSAGE_KINDS = {"reminder": ("REMINDER", "reminder"), "thank_you": ("FOLLOW_UP", "follow_up")}
REVIEW_ASK = "review_request"
REACTIVATION = ("REACTIVATION", "reactivation")
TIMINGS = ("soon", "evening_before", "after_service", "next_week", "no_preference")
AUDIENCE_RULES = ("visit_gap_over_cycle", "after_visit", "lapsed_customers")
PLAN_PURPOSES = ("reminder", "thank_you", "reactivation")
# The contact sources of contract 8.2: only what the owner said or the platform observed can be sequenced.
GOOD_SOURCES = frozenset({"OWNER_SAID", "OBSERVED"})
BAD_SOURCES = frozenset({"PURCHASED", "SCRAPED", "UNSUBSTANTIATED", "CROSS_PURPOSE"})
STOP_CONDITIONS = ("stop_received", "consent_revoked", "booked", "owner_declines", "suppressed")
_KEEP = ("toolResults",)
_CONTACT = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
_STABLE = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_SOURCE = re.compile(r"^[A-Z_]{3,40}$")
_CONNECTED = frozenset({"CONNECTED", "FAKE"})
_BEST_WEEK = re.compile(r"\bbest (?:reminder )?week\b|\b(?:8|eight|10|ten)[- ]weeks? (?:is|are|works|beats)\b", re.IGNORECASE)
_BATCH_CHECKS = "consent.optin,channel.window,quiet_hours,claims.domain,offer.terms,ai.disclosure,voice.conduct"
_NOT_CONTACTABLE = {
    "suppressed": "stopped",
    "no_consent": "no_consent",
    "muted": "in_handover",
    "not_found": "not_found",
    "not_enabled": "not_enabled",
    "unavailable": "unreadable",
    "unevidenced": "unreadable",
    "window_closed": "window_closed",
}


# ------------------------------------------------------------------------------------------------ input
def _validate(operation: str, *, contacts: bool = False) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_16_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        channel = payload.get("channel", "whatsapp")
        if channel not in LIFECYCLE_CHANNELS:
            raise SkillInputDenied("DMA_16_CHANNEL_INVALID")
        clean["channel"] = channel
        ready = payload.get("readySkills")
        if ready is not None and (
            not isinstance(ready, list) or len(ready) > 20 or not all(isinstance(v, str) and _STABLE.fullmatch(v) for v in ready)
        ):
            raise SkillInputDenied("DMA_16_READY_INVALID")
        clean["readySkills"] = ready
        source = payload.get("contactSource")
        if source is not None and not (isinstance(source, str) and _SOURCE.fullmatch(source)):
            raise SkillInputDenied("DMA_16_SOURCE_INVALID")
        clean["contactSource"] = source
        clean["reviewAsk"] = _review_ask(payload.get("reviewAsk"))
        clean["asOf"] = iso_date(payload.get("asOf"))
        clean["observations"] = requested_sources(payload)
        ids = payload.get("contactIds", [])
        if (
            not isinstance(ids, list)
            or len(ids) > (MAX_CONTACTS if contacts else 0)
            or not all(isinstance(value, str) and _CONTACT.fullmatch(value) for value in ids)
        ):
            raise SkillInputDenied("DMA_16_CONTACTS_INVALID")
        clean["contactIds"] = list(dict.fromkeys(ids))
        return clean

    return validate


def _review_ask(raw: Any) -> dict[str, Any] | None:
    """The review ask the owner approved through skill P5: its text, private route and link, carried and never written here."""
    if raw is None:
        return None
    text = clean_text(raw.get("text"), 600) if isinstance(raw, Mapping) else None
    private = raw.get("privateFeedbackText") if isinstance(raw, Mapping) else None
    link = raw.get("link") if isinstance(raw, Mapping) else None
    if (
        text is None
        or (private is not None and clean_text(private, 300) is None)
        or (link is not None and not isinstance(link, str))
    ):
        raise SkillInputDenied("DMA_16_REVIEW_ASK_INVALID")
    return {"text": text, "privateFeedbackText": private, "link": link}


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _standing(payload: Mapping[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    """A source the skill never builds (it reads inbox events, contact cards and `context.read` only) is said, never read."""
    return standing_gaps(payload["observations"])


def _gate(kind: str, payload: dict[str, Any], context: Mapping[str, Any] | None, known: set[str]) -> dict[str, Any] | None:
    """Skill 7 ready, a messaging channel and a visit record; without any of them there is a plain reason, one question and no proposal."""
    ready = payload["readySkills"]
    if ready is not None and READY_SKILL not in ready:
        return stop_result(kind, "skill_7_not_ready", "messaging_channel", known, "gate.answer_one_question", ["nei.skill_7"])
    connected = any(
        entry.get("channel") == payload["channel"] and str(entry.get("state", "")).upper() in _CONNECTED
        for entry in entries(context, "connections")
    )
    if not connected:
        return stop_result(kind, "channel_missing", "messaging_channel", known, "gate.answer_one_question", ["nei.channel"])
    if not visit_records(context):
        return stop_result(
            kind, "visit_record_missing", "visit_record_method", known, "gate.share_visit_list", ["nei.visit_record"]
        )
    return None


# ------------------------------------------------------------------------------------------------ PLAN_LIFECYCLE
def _plan_sequence(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["profile", "facts", "goals", "approved_offers", "connections", "brand"]),
        ledger_request(request, SKILL_ID, False),
    ]
    return requests, _ids(requests, "context", "ledger")


def _contact_source(payload: Mapping[str, Any], context: Mapping[str, Any] | None) -> str | None:
    """Where the contacts come from: the payload, or a fact the owner said; the model never decides it."""
    if payload["contactSource"] is not None:
        return str(payload["contactSource"])
    fact = first_fact(context, "contact_source")
    value = fact.get("value") if fact and fact.get("provenance") in {"OWNER_SAID", "SAID"} else None
    return value.upper() if isinstance(value, str) and _SOURCE.fullmatch(value.upper()) else None


def _plan_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    """The readiness gate and the contact source come before any model is asked."""
    context = res.get("context")
    known = fact_keys(context)
    gate = _gate(KIND_PLAN, payload, context, known)
    if gate is not None:
        return gate
    source = _contact_source(payload, context)
    if source is None:
        return stop_result(KIND_PLAN, "contact_source_missing", "contact_source", known, "gate.answer_one_question")
    if source in BAD_SOURCES or source not in GOOD_SOURCES:
        return refusal(
            KIND_PLAN, "PARTIAL", "contact_source_refused", [item("limit.contact_source_refused", {"source": source})],
            "lifecycle.use_consented_contacts", known,
        )  # fmt: skip
    asks = [credit_request(request, "mid"), model_request(request, payload, "mid", "operation=PLAN_LIFECYCLE")]
    held = {name: res[name] for name in ("context", "ledger") if name in res}
    return Next(asks, {"credit": asks[0]["id"], "model": asks[1]["id"]}, {"held": held, "source": source})


def _plan_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    full: Results = {**data["held"], **res}
    context, source = full.get("context"), data["source"]
    known = fact_keys(context)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_PLAN, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_PLAN, res.get("model"), [])
    index = build_index(full, ("profile", "facts", "goals", "approved_offers"))
    offers = approved_offers(context)
    text = clean_text(parsed.get("templateText"), 600)
    evidence = cite(index, parsed.get("evidenceIds"))
    purpose, rule = parsed.get("purpose"), parsed.get("audienceRule")
    code = ""
    if purpose not in PLAN_PURPOSES or rule not in AUDIENCE_RULES or text is None:
        code = "plan_invalid"
    elif evidence is None:
        code = "evidence_missing"
    else:
        code = customer_text_refusal(
            text,
            language=payload["language"],
            rules=brand_rules(context),
            owned=owner_numbers(entries(context, "facts") + list(offers.values())),
        ) or offer_refusal(text, parsed.get("offerRef"), offers, payload["asOf"])
    if code or text is None or evidence is None:
        message = checked(
            known, unknown=[item("nei.plan_withheld"), item("limit.counsel_not_reviewed")], next_step=item("plan.add_evidence")
        )
        return result_body(KIND_PLAN, "PARTIAL", [], ["plan_withheld"], message, [{"code": code or "plan_invalid"}])
    sequence = {
        "type": "LIFECYCLE_SEQUENCE",
        "state": "DRAFT",
        "purpose": str(purpose).upper(),
        "lawfulBasis": "CONSENT_PER_CONTACT",
        "consentRef": None,
        "contactSource": source,
        "audienceRule": rule,
        "templateVersion": "draft_1",
        "templateText": text,
        "offerRef": parsed.get("offerRef"),
        "channel": payload["channel"],
        "cadence": {"source": "RULE_SET"},
        "quietHours": {"source": "RULE_SET"},
        "frequencyCap": {"source": "RULE_SET", "countedAcross": "every_channel_and_skill"},
        "startCondition": "OWNER_APPROVES",
        "stopConditions": list(STOP_CONDITIONS),
        "expiry": {"source": "RULE_SET"},
        "sender": "BUSINESS_OWN_CHANNEL",
        "replyRoute": "INBOX",
        "suppressionPolicy": "STOP_AND_SUPPRESSION_WIN",
        "approvedClaims": brand_rules(context)["approved"],
        "approval": "OWNER_APPROVES_FIRST_SEQUENCE",
        "exceptionOnly": False,
        "requiresExecutor": requested_executor(payload["channel"], str(purpose).upper()),
        "evidence": evidence,
        "limitations": ["no_message_executor", "counsel_not_reviewed"],
        "consentCheck": dict(CONSENT_NOT_CHECKED),
        **COUNSEL,
        "modelUsed": model_info(res.get("model")),
        "policyVerdict": None,
    }
    sequence_proposal = {
        "proposalKey": _key("sequence", str(purpose), str(rule), text),
        "kind": "CONTENT",
        "title": "Lifecycle sequence draft",
        "body": "A reminder sequence in draft, for the owner to approve before anything is sent.",
        "payload": sequence,
    }
    owner_said = first_fact(context, "repeat_booking_rate") is not None
    goal = {
        "proposalKey": _key("goal", SKILL_ID),
        "kind": "GOAL",
        "title": "Repeat bookings",
        "body": "More customers come back.",
        "payload": {
            "type": "SKILL_GOAL",
            "skillId": SKILL_ID,
            "baseline": "OWNER_SAID" if owner_said else "NEI",
            "target": "repeat_bookings_up",
            "evidenceSource": "booking_record",
            "cadence": "MONTHLY",
            "authorityState": "PROPOSED",
        },
    }
    finding = finding_proposal(
        "LIFECYCLE_FINDING", "Consent coverage not known", "Who can be contacted is read per customer at each weekly batch.",
        "CONSENT_COVERAGE_UNKNOWN", "plan", evidence=evidence, limitations=["no_contact_read"],
    )  # fmt: skip
    pending = {
        "sequence": sequence_proposal,
        "goal": goal,
        "finding": finding,
        "known": sorted(known),
        "refs": [e["id"] for e in evidence],
    }
    check = policy_call(
        request, payload["channel"], payload["language"], text, "claims.domain,offer.terms,voice.conduct,ai.disclosure", "p1"
    )
    return Next([check], {"policy": check["id"]}, pending)


def _plan_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = set(data["known"])
    held = only_allow(res.get("policy"))
    limits, standing = _standing(payload)
    if held is not None:
        message = checked(
            known,
            unknown=[item("limit.plan_held", {"code": held}), item("limit.counsel_not_reviewed")],
            next_step=item("plan.add_evidence"),
        )
        return result_body(KIND_PLAN, "PARTIAL", [], [held], message, [{"code": held}])
    sequence = data["sequence"]
    sequence["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get("policy"))})
    message = checked(
        known,
        observed=[item("plan.drafted", {"purpose": sequence["payload"]["purpose"].lower()}, data["refs"][:6])],
        unknown=[item("nei.consent_coverage"), item("limit.counsel_not_reviewed"), item("limit.nothing_sent_yet"), *standing][:8],
        ask=ask_unless_known(known, "visit_record_method"),
        next_step=item("plan.approve_sequence"),
        options=[item("option.approve"), item("option.edit"), item("option.decline")],
        evidence_refs=data["refs"],
    )
    return result_body(
        KIND_PLAN,
        "COMPLETE",
        [data["goal"], data["finding"], sequence],
        ["no_message_executor", "counsel_not_reviewed", *limits],
        message,
    )


# ------------------------------------------------------------------------------------------------ the weekly batch and reactivation
def _plan_batch(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    ids = payload["contactIds"]
    requests = [
        *contact_requests(request, ids),
        context_request(request, ["facts", "brand", "approved_offers", "goals", "connections"]),
        ledger_request(request, SKILL_ID, False),
    ]
    return requests, _ids(requests, *[f"contact_{number}" for number in range(len(ids))], "context", "ledger")


def _first_batch(res: Results) -> bool:
    """A prediction is recorded before the first batch: the ledger holds no earlier repeat-booking result."""
    results = entries(res.get("ledger"), "results") if ledger_ready(res.get("ledger")) else []
    return not any(entry.get("metric") == METRICS[0] for entry in results)


def _handover_for(contact: str, card: Mapping[str, Any]) -> dict[str, Any]:
    return handover_proposal(
        "LIFECYCLE_HANDOVER", subject=("contactRef", contact), klass=str(card["klass"]),
        reason="health_mention" if card["klass"] == "SENSITIVE" else "contact_needs_owner",
        evidence=[card["evidence"]], thread_ref=card["threadRef"], quoted=card["summary"],
    )  # fmt: skip


def _batch_assemble(
    kind: str, mode: str
) -> Callable[[dict[str, Any], dict[str, Any], Results, Callable[..., dict[str, Any]]], dict[str, Any] | Next]:
    def assemble(
        payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
    ) -> dict[str, Any] | Next:
        context = res.get("context")
        known = fact_keys(context)
        gate = _gate(kind, payload, context, known)
        if gate is not None:
            return gate
        ids = payload["contactIds"]
        if not ids:
            return stop_result(kind, "no_batch", "contact_batch", known, "gate.answer_one_question")
        cards = read_batch(res, ids, payload["channel"])
        visits = visit_records(context)
        handed = {
            c: card
            for c, card in cards.items()
            if card["klass"] in HANDOVER_CLASSES and "evidence" in card and card["state"] != "suppressed"
        }
        cannot: list[dict[str, str]] = []
        candidates: list[str] = []
        for contact, card in cards.items():
            if contact in handed:
                continue
            if card["state"] != "eligible":
                cannot.append({"contactRef": contact, "reason": _NOT_CONTACTABLE.get(card["state"], "unreadable")})
            elif contact not in visits:
                cannot.append({"contactRef": contact, "reason": "no_visit"})
            else:
                candidates.append(contact)
        base: dict[str, Any] = {
            "kind": kind, "mode": mode, "known": sorted(known), "cards": cards, "visits": {c: visits.get(c, []) for c in ids},
            "handovers": [_handover_for(contact, card) for contact, card in handed.items()], "cannot": cannot,
            "candidates": candidates, "owned": sorted(owner_numbers(entries(context, "facts") + list(approved_offers(context).values()))),
            "rules": brand_rules(context), "offers": approved_offers(context), "index": build_index(res, ("facts", "goals", "approved_offers")),
            "first": _first_batch(res), "drafts": [], "prediction": None, "withheld": [],
        }  # fmt: skip
        if not candidates:
            if not base["handovers"] and any(entry["reason"] in {"no_consent", "not_enabled"} for entry in cannot):
                return stop_result(
                    kind, "consent_missing", "consent_capture_method", known, "gate.answer_one_question", ["nei.consent"]
                )
            return _batch_done(payload, base)
        units = {message_unit(payload["channel"], "REACTIVATION" if mode == "reactivation" else "REMINDER"): len(candidates)}
        asks = [
            credit_items_request(request, "mid", units),
            model_request(request, payload, "mid", f"operation={_OPERATION_OF[mode]}"),
        ]
        return Next(asks, {"credit": asks[0]["id"], "model": asks[1]["id"]}, base)

    return assemble


_OPERATION_OF = {"due": "PROPOSE_DUE_MESSAGES", "reactivation": "PROPOSE_REACTIVATION"}


def _batch_draft(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    kind, mode = data["kind"], data["mode"]
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    operation = _OPERATION_OF[mode]
    prediction, why = prediction_for(
        parsed.get("prediction"), data["index"], METRICS, HORIZON_DAYS, SKILL_ID, operation, True, mode
    )
    withheld: list[dict[str, str]] = []
    if prediction is None:
        withheld.append({"code": why})
    if prediction is None and data["first"]:
        return _batch_done(payload, {**data, "withheld": [*withheld, {"code": "prediction_first"}]})
    info = model_info(res.get("model"))
    cards, visits, offers = data["cards"], data["visits"], data["offers"]
    cannot = list(data["cannot"])
    drafts: list[dict[str, Any]] = []
    asks: list[dict[str, Any]] = []
    used: set[str] = set()
    named = parsed.get("handoverContacts")
    raised = {value for value in (named if isinstance(named, list) else []) if isinstance(value, str)}
    handovers = list(data["handovers"])
    handed = {proposal["payload"]["contactRef"] for proposal in handovers}
    for escalated in sorted(raised & set(data["candidates"]) - handed):
        card = {**cards[escalated], "klass": "OUTSIDE_AUTHORITY"}
        handovers.append(_handover_for(escalated, card))
        handed.add(escalated)
    entries_raw = parsed.get("due", [])
    for raw in entries_raw[:MAX_CONTACTS] if isinstance(entries_raw, list) else []:
        contact = raw.get("contactId") if isinstance(raw, Mapping) else None
        if not isinstance(contact, str) or contact not in data["candidates"] or contact in handed:
            withheld.append({"code": "contact_not_listed"})
            continue
        if contact in used:
            withheld.append({"code": "one_per_contact"})
            continue
        is_ask = mode == "due" and raw.get("kind") == REVIEW_ASK
        if mode == "reactivation":
            purpose, consent_purpose = REACTIVATION
        elif is_ask:
            purpose, consent_purpose = "REVIEW_REQUEST", REVIEW_ASK
        else:
            purpose, consent_purpose = MESSAGE_KINDS.get(str(raw.get("kind")), ("", ""))
        if not purpose:
            withheld.append({"code": "purpose_invalid"})
            continue
        card = cards[contact]
        consent = consent_for(card, consent_purpose)
        if consent is None:
            cannot.append({"contactRef": contact, "reason": "no_consent_for_purpose"})
            used.add(contact)
            continue
        latest = max((v for v in visits[contact] if v["completed"]), key=lambda v: v["visitedOn"], default=None)
        cited = cite(data["index"], raw.get("evidenceIds"))
        if latest is None or cited is None or latest["evidence"]["id"] not in {entry["id"] for entry in cited}:
            withheld.append({"code": "evidence_missing"})
            continue
        used.add(contact)
        if is_ask:
            state = ask_state(card, visits[contact])
            if state not in {"ready", "held"}:
                cannot.append({"contactRef": contact, "reason": state})
                continue
            recipient = {"contactRef": contact, "threadRef": card["threadRef"], "consent": consent}
            asks.append({**recipient, "factsUsed": [latest["evidence"], card["evidence"]], "state": state.upper()})
            continue
        text = clean_text(raw.get("text"), 600)
        if text is None:
            withheld.append({"code": "text_missing"})
            continue
        refusal_code = customer_text_refusal(
            text, language=payload["language"], rules=data["rules"], owned=set(data["owned"])
        ) or offer_refusal(text, raw.get("offerRef"), offers, payload["asOf"])
        if refusal_code:
            withheld.append({"code": refusal_code})
            continue
        timing = raw.get("timingIntent") if raw.get("timingIntent") in TIMINGS else "no_preference"
        message = customer_draft(
            "LIFECYCLE_MESSAGE_DRAFT",
            audience="CUSTOMER",
            channel=payload["channel"],
            language=payload["language"],
            purpose=purpose,
            text=text,
            contact_ref=contact,
            thread_ref=card["threadRef"],
            facts_used=[latest["evidence"], card["evidence"]],
            model=info,
            timing_intent=str(timing),
            executor=requested_executor(payload["channel"], purpose),
            consent=dict(consent),
            offerRef=raw.get("offerRef"),
            approvalMode="OWNER_APPROVES_BATCH",
            exceptionOnly=False,
            batchSize=0,
            messageClass="MARKETING" if purpose in {"REACTIVATION", "REVIEW_REQUEST"} else "UTILITY",
            limitations=["no_message_executor", "counsel_not_reviewed"],
            policyVerdict=None,
        )
        drafts.append(outbound_proposal("Message to one customer", message, contact, text))
    pending = {**data, "handovers": handovers, "cannot": cannot, "prediction": prediction, "withheld": withheld}
    ask_wording = payload["reviewAsk"]
    if asks and ask_wording is None:
        withheld.append({"code": "ask_needs_p5"})
    elif asks and ask_wording is not None:
        built, refused = build_review_requests(
            ask_wording, asks, channel=payload["channel"], language=payload["language"], model=info
        )
        drafts.extend(built)
        withheld.extend(refused)
    for draft in drafts:
        draft["payload"]["batchSize"] = len(drafts)
    pending["drafts"] = drafts
    ready = [draft for draft in drafts if draft["payload"].get("state") != "HELD"]
    if not ready:
        return _batch_done(payload, pending)
    checks = [
        policy_call(
            request,
            payload["channel"],
            payload["language"],
            draft["body"],
            _BATCH_CHECKS,
            f"p{number}",
            contact_id=draft["payload"]["contactRef"],
        )
        for number, draft in enumerate(ready)
    ]
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, pending)


def _batch_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    kept: list[dict[str, Any]] = []
    withheld = list(data["withheld"])
    number = 0
    for draft in data["drafts"]:
        if draft["payload"].get("state") == "HELD":
            kept.append(draft)
            continue
        held = only_allow(res.get(f"policy_{number}"))
        if held is None:
            draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get(f"policy_{number}"))})
            kept.append(draft)
        else:
            withheld.append({"code": held})
        number += 1
    return _batch_done(payload, {**data, "drafts": kept, "withheld": withheld})


def _batch_done(payload: Mapping[str, Any], data: Mapping[str, Any]) -> dict[str, Any]:
    """The batch for the owner to approve: who is due, who cannot be contacted and why, and who needs her instead."""
    kind, known = data["kind"], set(data["known"])
    drafts, cannot = list(data["drafts"]), list(data["cannot"])
    limits, standing = _standing(payload)
    refs = [fact["id"] for draft in drafts for fact in draft["payload"]["factsUsed"]]
    proposals: list[dict[str, Any]] = [*([data["prediction"]] if data["prediction"] else []), *data["handovers"]]
    if cannot:
        proposals.append(
            finding_proposal(
                "LIFECYCLE_FINDING", "Customers who cannot be contacted", "These customers get nothing this time.", "CANNOT_CONTACT",
                "cannot", entries=cannot, evidence=[card["evidence"] for card in data["cards"].values() if "evidence" in card],
                limitations=["no_live_consent"],
            )
        )  # fmt: skip
    proposals.extend(drafts)
    unknown = [
        *([item("limit.cannot_contact", {"count": len(cannot)})] if cannot else []),
        *([item("limit.sent_to_owner", {"count": len(data["handovers"])})] if data["handovers"] else []),
        item("limit.counsel_not_reviewed"),
        item("limit.nothing_sent_yet"),
        *standing,
    ]
    label = "reactivation.list" if data["mode"] == "reactivation" else "due.list"
    message = checked(
        known,
        observed=[item(label, {"count": len(drafts)}, refs[:6])] if drafts and refs else [],
        unknown=unknown[:8],
        next_step=item("batch.approve") if drafts else item("batch.nothing_to_approve"),
        options=(
            [item("option.approve"), item("option.edit"), item("option.decline")]
            if data["mode"] == "reactivation"
            else [item("option.approve"), item("option.edit"), item("option.drop_a_name")]
        )
        if drafts
        else [],
        evidence_refs=refs,
    )
    status = "COMPLETE" if drafts and not data["withheld"] else "PARTIAL"
    return result_body(
        kind, status, proposals, ["no_message_executor", "counsel_not_reviewed", *limits], message, list(data["withheld"])
    )


# ------------------------------------------------------------------------------------------------ REVIEW_LIFECYCLE_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [ledger_request(request, SKILL_ID, True), context_request(request, ["goals", "facts"])]
    return requests, _ids(requests, "ledger", "context")


def _review_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    """Ledger first; thin data says so without asking a model, so nothing is spent on a claim that cannot be made."""
    if not ledger_ready(res.get("ledger")):
        return _review_done(payload, {"held": res}, {})
    asks = [credit_request(request, "mid"), model_request(request, payload, "mid", "operation=REVIEW_LIFECYCLE_RESULTS")]
    return Next(asks, {"credit": asks[0]["id"], "model": asks[1]["id"]}, {"held": res})


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    return _review_done(payload, data, res)


def _review_done(payload: dict[str, Any], data: Mapping[str, Any], res: Mapping[str, Any]) -> dict[str, Any]:
    full: Results = {**data["held"], **res}
    known = fact_keys(full.get("context"))
    extra: list[dict[str, Any]] = []
    parsed = model_json(full.get("model")) if ledger_ready(full.get("ledger")) else None
    if parsed is not None:
        index = build_index(full, ("goals", "facts"))
        prediction, _ = prediction_for(
            parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, "REVIEW_LIFECYCLE_RESULTS", True, "review"
        )
        extra = [prediction] if prediction else []
    output = review_result(
        payload, full, skill_id=SKILL_ID, kind=KIND_RESULTS, finding_type="LIFECYCLE_FINDING", known=known,
        ask_key="repeat_booking_rate", nei=["nei.own_repeat_cycle"], thin_nei=["nei.repeat_effect", "nei.best_reminder_week"], extra=extra,
    )  # fmt: skip
    # No claim of a best reminder week is made from results that are not there.
    output["proposals"] = [p for p in output["proposals"] if not _BEST_WEEK.search(str(p.get("body", "")))]
    output["limitations"] = list(dict.fromkeys([*output["limitations"], *_standing(payload)[0]]))
    return output


# ------------------------------------------------------------------------------------------------ the operations
_PLAN, _PLAN_STEPS = staged(
    "PLAN_LIFECYCLE", _validate("PLAN_LIFECYCLE"), _plan_sequence, [_plan_gate, _plan_assemble, _plan_finish]
)
_DUE, _DUE_STEPS = staged(
    "PROPOSE_DUE_MESSAGES",
    _validate("PROPOSE_DUE_MESSAGES", contacts=True),
    _plan_batch,
    [_batch_assemble(KIND_DUE, "due"), _batch_draft, _batch_finish],
)
_REACT, _REACT_STEPS = staged(
    "PROPOSE_REACTIVATION",
    _validate("PROPOSE_REACTIVATION", contacts=True),
    _plan_batch,
    [_batch_assemble(KIND_REACTIVATION, "reactivation"), _batch_draft, _batch_finish],
)
_REVIEW, _REVIEW_STEPS = staged(
    "REVIEW_LIFECYCLE_RESULTS", _validate("REVIEW_LIFECYCLE_RESULTS"), _plan_review, [_review_gate, _review]
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PLAN_LIFECYCLE"): _PLAN,
    (SKILL_ID, "PROPOSE_DUE_MESSAGES"): _DUE,
    (SKILL_ID, "PROPOSE_REACTIVATION"): _REACT,
    (SKILL_ID, "REVIEW_LIFECYCLE_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PLAN_LIFECYCLE"): _PLAN_STEPS,
    (SKILL_ID, "PROPOSE_DUE_MESSAGES"): _DUE_STEPS,
    (SKILL_ID, "PROPOSE_REACTIVATION"): _REACT_STEPS,
    (SKILL_ID, "REVIEW_LIFECYCLE_RESULTS"): _REVIEW_STEPS,
}
_BATCH_TYPES = {
    "MESSAGE_OUTBOUND": "LIFECYCLE_MESSAGE_DRAFT",
    "HANDOVER": "LIFECYCLE_HANDOVER",
    "FINDING": "LIFECYCLE_FINDING",
    "PREDICTION": "PREDICTION_RANGE",
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PLAN_LIFECYCLE"): {"CONTENT": "LIFECYCLE_SEQUENCE", "FINDING": "LIFECYCLE_FINDING", "GOAL": "SKILL_GOAL"},
    (SKILL_ID, "PROPOSE_DUE_MESSAGES"): dict(_BATCH_TYPES),
    (SKILL_ID, "PROPOSE_REACTIVATION"): dict(_BATCH_TYPES),
    (SKILL_ID, "REVIEW_LIFECYCLE_RESULTS"): {
        "FINDING": "LIFECYCLE_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "LEDGER_LESSON",
    },
}

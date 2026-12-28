"""Skill 7B, lead conversation management: the first reply from the approved list, the hand-over, the follow-up, the outcome and the weekly results."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §7 Skill 7b (SK-7B-R001 to SK-7B-R016)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R068 to WC219-R083
# Constitutional basis: C-041, C-049, C-058, C-060, C-062, C-063, C-059

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from . import lead_qualification
from .lead_management import TAKEOVER_CLASSES, LeadState
from .operation import _key, _plain
from .owner_message import item
from .skill_wave3_common import (
    Results,
    context_request,
    entries,
    evidence_of,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    result_body,
    credit_request,
)
from .skill_wave4f_common import build_index, review_result, standing_gaps
from .skill_wave6f_common import Next, as_mapping, checked, only_allow, rule_set_of, staged
from .skill_wave7s1_common import (
    CONTACT,
    DEFAULT_FOLLOW_UP_DAYS,
    DEFAULT_FOLLOW_UP_LIMIT,
    FACT_KEYS,
    FIRST_BUILD_TRANSPORTS,
    BOOKING_WORDS,
    MESSAGE_UNITS,
    SLOT_PRICE,
    TOKEN,
    Verdict,
    approved_offers,
    batch_stop,
    card_entry,
    card_facts,
    carry_context,
    clean_common,
    contact_requests,
    credit_items,
    customer_draft,
    draft_proposal,
    event_entries,
    event_entry,
    gate,
    handover_message,
    handover_proposals,
    held_finding,
    ids_of,
    last_message,
    lead_move,
    mask_details,
    model_input,
    not_ready_gaps,
    policy_checks,
    policy_held_finding,
    read_card,
    require_prediction,
    setup_gaps,
    stopped_batch,
)
from .skills import SkillInputDenied

SKILL_ID = "LEAD_MANAGEMENT"
L4_LAYER = "skill_lead_conversation@1"
HORIZON_DAYS = 30
METRICS = ("enquiry_to_booking_rate",)
FINDING = "LEAD_FINDING"
KINDS = ("approved_offers", "facts", "profile", "brand", "connections")
KIND_REPLY = "ENQUIRY_REPLY"
KIND_HANDOVER = "ENQUIRY_HANDOVER"
KIND_FOLLOW_UP = "ENQUIRY_FOLLOW_UP"
KIND_OUTCOME = "ENQUIRY_OUTCOME"
KIND_REVIEW = "LEAD_RESULTS_REVIEW"
KIND_QUALIFY = "ENQUIRY_QUALIFICATION"
DIGEST_METRICS = ("enquiries", "reply_time", "enquiry_to_booking_rate", "lost_reasons_known")
# Why the owner is asked to take over when no pattern said so, and the class each maps to (SH7-3).
HANDOVER_REASONS = {
    "discount": "OUTSIDE_AUTHORITY", "complaint": "COMPLAINT", "health": "SENSITIVE", "high_value": "HIGH_VALUE",
    "unsure": "OUTSIDE_AUTHORITY", "human_requested": "OUTSIDE_AUTHORITY",
}  # fmt: skip
# Draft refusals that mean "the owner must answer", never a quiet drop: an unapproved price, a prohibited commitment, a health claim.
HANDOVER_ON_REFUSAL = frozenset({"offer_not_approved", "money_figure_refused", "commitment_refused", "health_claim_refused"})
CONTACT_VALUE_LIMIT = 80
# The handover reasons the owner or the reasoner may name, as the escalation signals the qualification governance knows.
REASON_SIGNALS = {
    "discount": "outsideAuthority", "complaint": "complaint", "health": "sensitive", "high_value": "highValue",
    "unsure": "outsideAuthority", "human_requested": "outsideAuthority",
}  # fmt: skip


# ------------------------------------------------------------------------------------------------ input
def _validate(operation: str, *, contact: bool = True) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = clean_common(payload, operation, L4_LAYER, "whatsapp")
        if contact:
            cid = payload.get("contactId")
            if not isinstance(cid, str) or not CONTACT.fullmatch(cid):
                raise SkillInputDenied("DMA_7B_CONTACT_INVALID")
            clean["contactId"] = cid
        availability = as_mapping(payload.get("availability")).get("source")
        clean["availability"] = isinstance(availability, str) and TOKEN.fullmatch(availability) is not None
        reason = payload.get("reason")
        if reason is not None and reason not in HANDOVER_REASONS:
            raise SkillInputDenied("DMA_7B_REASON_INVALID")
        clean["reason"] = reason
        clean["unproven"] = payload.get("unproven") if payload.get("unproven") in {"routing", "booking"} else None
        clean["ended"] = payload.get("ended") is True
        clean["noResponse"] = payload.get("noResponse") is True
        return clean

    return validate


def _standing(payload: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """Sources the skill never builds, always said: call tracking, Google chat or any other source a payload named."""
    limits, unknown = standing_gaps(payload["observations"])
    return unknown, limits


def _plan_one(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        *contact_requests(request, [payload["contactId"]]),
        context_request(request, list(KINDS)),
        ledger_request(request, SKILL_ID, False),
    ]
    return requests, ids_of(requests, "contact", "context", "ledger")


def _channel(payload: Mapping[str, Any], message: Mapping[str, Any] | None) -> str:
    return str(message["channel"]) if message is not None and message.get("channel") else str(payload["channel"])


def _not_ready(kind: str, reason: str, unknown: list[dict[str, Any]], known: set[str], limits: list[str]) -> dict[str, Any]:
    message = checked(known, unknown=unknown[:8], next_step=item("gate.nothing_proposed"))
    return result_body(kind, "NOT_READY", [], [reason, *limits], message)


def _enquiry_gate(
    kind: str, payload: Mapping[str, Any], res: Results, purpose: str, *, need_window: bool, need_consent: bool = True
) -> tuple[dict[str, Any] | None, dict[str, Any], Verdict, Mapping[str, Any] | None]:
    """What every operation reads first: the enquiry's last message, the card and the send gate. Returns a finished result when the
    gate ends the operation (no enquiry seen, a channel not received, an unreadable card, a muted thread, a STOP, a hand-over)."""
    message = last_message(payload["events"], payload["contactId"])
    channel = _channel(payload, message)
    standing, limits = _standing(payload)
    known = {str(entry["key"]) for entry in entries(res.get("context"), "facts") if isinstance(entry.get("key"), str)}
    empty: dict[str, Any] = {}
    if message is None:
        return (
            _not_ready(kind, "no_enquiry_seen", [item("nei.no_enquiry_seen"), *standing], known, limits),
            empty,
            Verdict("none"),
            None,
        )
    if message.get("transport") not in FIRST_BUILD_TRANSPORTS:
        lines = [item("nei.channel_not_received", {"channel": channel}), *standing]
        return _not_ready(kind, "channel_not_available", lines, known, limits), empty, Verdict("none"), message
    card = read_card(res.get("contact"), payload["contactId"], purpose, channel, payload["asOf"])
    verdict = gate(card, payload["events"], need_window=need_window, need_consent=need_consent)
    return None, card, verdict, message


def _gate_result(
    kind: str,
    payload: Mapping[str, Any],
    res: Results,
    card: Mapping[str, Any],
    verdict: Verdict,
    message: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    """The finished result for a verdict that ends the operation, or None when the gate passed."""
    known = {str(entry["key"]) for entry in entries(res.get("context"), "facts") if isinstance(entry.get("key"), str)}
    standing, limits = _standing(payload)
    channel = _channel(payload, message)
    if verdict.kind == "unreadable":
        return _not_ready(kind, verdict.reason, [item(f"nei.{verdict.reason}"), *standing], known, limits)
    if verdict.kind == "muted":
        finding = held_finding(
            FINDING, verdict.reason, card, state="THREAD_IS_OWNERS", threadRef=card.get("threadId"), heldDrafts=True
        )
        text = checked(
            known,
            unknown=[item("limit.thread_is_owners"), item("limit.drafts_held"), *standing][:8],
            next_step=item("thread.owner_hands_back"),
        )
        return result_body(kind, "PARTIAL", [finding], ["drafts_held", *limits], text)
    if verdict.kind == "finding":
        finding = held_finding(FINDING, verdict.reason, card)
        text = checked(
            known,
            unknown=[item("limit.contact_held", {"reason": verdict.reason}), *standing][:8],
            next_step=item("batch.nothing_proposed"),
        )
        return result_body(kind, "PARTIAL", [finding], ["no_draft", *limits], text)
    if verdict.kind == "handover":
        proposals = handover_proposals(card, payload["events"], verdict, channel, payload["lead"], with_move=True)
        return result_body(kind, "PARTIAL", proposals, ["no_reply_sent", *limits], handover_message(known, proposals, verdict))
    return None


def _readiness(
    kind: str, payload: Mapping[str, Any], context: Mapping[str, Any] | None, known: set[str], *, offers: bool
) -> dict[str, Any] | None:
    """Skill 7 ready (channel and consent capture), and an approved offer when the reply needs one: else the plain reason and one question."""
    gaps = setup_gaps(context, templates=False)
    if offers and not approved_offers(context):
        gaps.append(("no_approved_offer", "approved_offers_list"))
    if not gaps:
        return None
    standing, limits = _standing(payload)
    return not_ready_gaps(kind, gaps, known, standing, limits)


# ------------------------------------------------------------------------------------------------ REPLY_TO_ENQUIRY
def _reply_read(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    ended, card, verdict, message = _enquiry_gate(KIND_REPLY, payload, res, "reply_to_enquiry", need_window=True)
    if ended is not None:
        return ended
    assert message is not None
    stopped = _gate_result(KIND_REPLY, payload, res, card, verdict, message)
    if stopped is not None:
        return stopped
    carried = carry_context(res, KINDS, card_facts([card]), event_entries(payload["events"]))
    known = set(carried["known"])
    not_ready = _readiness(KIND_REPLY, payload, res.get("context"), known, offers=True)
    if not_ready is not None:
        return not_ready
    channel = _channel(payload, message)
    units = {"model.mid": 1, MESSAGE_UNITS.get((channel, "reply"), f"{channel}.dm_reply"): 1}
    estimate = request(
        "credit.estimate", {"items": credit_items(units)}, "none", "estimate the reply before any wording", True, "e"
    )
    held = {**carried, "card": card, "message": dict(message), "channel": channel}
    return Next([estimate], {"credit": estimate["id"]}, held)


def _reply_credit(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    stop = batch_stop(res.get("credit"))
    if stop:
        return stopped_batch(KIND_REPLY, stop, set(data["known"]))
    body = {
        "untrusted_quote": mask_details(str(data["message"].get("text", ""))),
        "channel": data["channel"],
        "source": data["message"].get("source"),
        "leadState": payload["lead"]["state"] if payload["lead"] else data["card"].get("leadState"),
        "approved": [{"id": name, "service": entry["service"]} for name, entry in sorted(data["offers"].items())],
        "reach": sorted(data["reach"]),
    }
    model = model_request(request, payload, "mid", model_input("REPLY_TO_ENQUIRY", body))
    return Next([model], {"model": model["id"]}, data)


def _verdict_of(parsed: Mapping[str, Any]) -> Verdict | None:
    """A model result may raise to hand-over and never lower: only its own flag or a class of the closed list counts."""
    klass = parsed.get("takeoverClass")
    if klass in TAKEOVER_CLASSES or parsed.get("handover") is True:
        name = str(klass) if klass in TAKEOVER_CLASSES else "OUTSIDE_AUTHORITY"
        return Verdict("handover", "model_raised", name)
    return None


def _reply_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known, card, message, channel = set(data["known"]), data["card"], data["message"], data["channel"]
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_REPLY, res.get("model"), [])
    info = model_info(res.get("model"))
    raised = _verdict_of(parsed)
    if raised is not None:
        return _handover_result(KIND_REPLY, payload, data, raised)
    drafted = parsed.get("text")
    text = drafted if isinstance(drafted, str) else ""
    slots = SLOT_PRICE.findall(text)
    if parsed.get("needsPrice") is True and (not slots or any(slot not in data["offers"] for slot in slots)):
        return _handover_result(KIND_REPLY, payload, data, Verdict("handover", "no_approved_price", "OUTSIDE_AUTHORITY"))
    prediction, why = require_prediction(
        parsed.get("prediction"), data["index"], METRICS, HORIZON_DAYS, SKILL_ID, "REPLY_TO_ENQUIRY", payload["contactId"]
    )
    if prediction is None:
        stopped = checked(known, unknown=[item("nei.prediction", {"reason": why})], next_step=item("batch.nothing_proposed"))
        return result_body(KIND_REPLY, "PARTIAL", [], ["prediction_first"], stopped, [{"code": why}])
    built, reason = customer_draft(
        purpose="REPLY_TO_ENQUIRY", channel=channel, card=card, thread=card.get("threadId") or message.get("threadId"),
        language=payload["language"], parsed=parsed, index=data["index"], offers=data["offers"], reach=data["reach"], templates=set(),
        rules=data["rules"], owned=set(data["owned"]), model=info, needs_template=False, allow_question=True,
        allow_slots=payload["availability"], platform_now=payload["platformNow"],
    )  # fmt: skip
    if built is None and reason in HANDOVER_ON_REFUSAL:
        return _handover_result(KIND_REPLY, payload, data, Verdict("handover", reason, "OUTSIDE_AUTHORITY"))
    if built is None:
        stopped = checked(
            known, unknown=[item("nei.draft_withheld", {"reason": reason})], next_step=item("batch.nothing_proposed")
        )
        return result_body(KIND_REPLY, "PARTIAL", [prediction], ["draft_withheld"], stopped, [{"code": reason}])
    draft = draft_proposal("MESSAGE_REPLY", "A reply to the enquiry", built, str(message["eventId"]))
    evidence = event_entry(message)
    said = str(message.get("text", ""))
    facts = [
        fact
        for fact in (_fact(card, raw, text_of=said, event=evidence) for raw in _list(parsed.get("facts")))
        if fact is not None
    ]
    lead = payload["lead"] or _card_lead(card)
    move, move_why = (
        lead_move(lead, parsed.get("targetState"), "reply_drafted", [evidence]) if parsed.get("targetState") else (None, "")
    )
    extra = [*facts, *([move] if move is not None else [])]
    withheld = [{"code": move_why}] if move_why else []
    booking = BOOKING_WORDS.search(said) is not None and not payload["availability"]
    check = policy_checks(
        request,
        channel,
        payload["language"],
        [draft],
        "consent.optin,channel.window,offer.terms,claims.domain,ai.disclosure,voice.conduct",
    )
    pending = {**data, "prediction": prediction, "draft": draft, "extra": extra, "withheld": withheld, "booking": booking}
    return Next(check, {"policy": check[0]["id"]}, pending)


def _list(value: Any) -> list[Any]:
    return value[:6] if isinstance(value, list) else []


def _card_lead(card: Mapping[str, Any]) -> dict[str, str] | None:
    """The lead of the card, when the platform's answer names both its id and its state."""
    if card.get("leadId") and card.get("leadState"):
        return {"leadId": str(card["leadId"]), "state": str(card["leadState"])}
    return None


def _fact(card: Mapping[str, Any], raw: Any, *, text_of: str, event: Mapping[str, str]) -> dict[str, Any] | None:
    """A CONTACT_FACT only for what she wrote: the value must be in her message and the evidence is that message."""
    held = as_mapping(raw)
    key, value = held.get("key"), held.get("value")
    if (
        key not in FACT_KEYS
        or not isinstance(value, str)
        or not 1 <= len(value) <= CONTACT_VALUE_LIMIT
        or held.get("evidenceId") != event["id"]
    ):
        return None
    if value.lower() not in text_of.lower():
        return None
    return {
        "proposalKey": _key("fact", str(card["contactId"]), str(key), value), "kind": "CONTACT_FACT", "title": "What she said",
        "body": "A fact the customer wrote.",
        "payload": {"type": "LEAD_CONTACT_FACT", "contactRef": card["contactId"], "key": key, "value": value, "provenance": "SAID", "evidence": [dict(event)]},
    }  # fmt: skip


def _handover_result(kind: str, payload: Mapping[str, Any], data: Mapping[str, Any], verdict: Verdict) -> dict[str, Any]:
    proposals = handover_proposals(data["card"], payload["events"], verdict, data["channel"], payload["lead"], with_move=True)
    limits = _standing(payload)[1]
    return result_body(
        kind, "PARTIAL", proposals, ["no_reply_sent", *limits], handover_message(set(data["known"]), proposals, verdict)
    )


def _reply_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, card, message = set(data["known"]), data["card"], data["message"]
    held = only_allow(res.get("policy"))
    standing, limits = _standing(payload)
    if held is not None:
        finding = policy_held_finding(FINDING, held, card)
        text = checked(
            known, unknown=[item("limit.reply_held", {"code": held}), *standing][:8], next_step=item("batch.nothing_proposed")
        )
        return result_body(KIND_REPLY, "PARTIAL", [finding], ["policy_held", *limits], text, [{"code": held}])
    draft = data["draft"]
    draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get("policy"))})
    proposals = [data["prediction"], draft, *data["extra"]]
    unknown = [item("limit.counsel_not_reviewed")]
    if not payload["availability"]:
        unknown.append(item("nei.availability_source"))
    if data["booking"]:
        proposals.append(held_finding(FINDING, "booking_to_owner", card, state="BOOKING_TO_OWNER"))
        unknown.append(item("limit.booking_to_owner"))
    refs = [str(message["eventId"])]
    text = checked(
        known,
        observed=[
            item("lead.enquiry_received", {"channel": data["channel"], "source": str(message.get("source", "unknown"))}, refs)
        ],
        unknown=[*unknown, *standing][:8],
        next_step=item("reply.approve_exact_draft"),
        options=[item("option.approve"), item("option.edit"), item("option.decline")],
        evidence_refs=[*refs, *[entry["id"] for entry in draft["payload"]["factsUsed"]]],
    )
    status = "PARTIAL" if data["withheld"] or data["booking"] else "COMPLETE"
    return result_body(KIND_REPLY, status, proposals, ["no_executor_run", *limits], text, data["withheld"])


# ------------------------------------------------------------------------------------------------ PREPARE_HANDOVER
def _handover(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    message = last_message(payload["events"], payload["contactId"])
    channel = _channel(payload, message)
    card = read_card(res.get("contact"), payload["contactId"], "reply_to_enquiry", channel, payload["asOf"])
    verdict = gate(card, payload["events"], need_window=False, need_consent=False)
    known = {str(entry["key"]) for entry in entries(res.get("context"), "facts") if isinstance(entry.get("key"), str)}
    if verdict.kind in {"unreadable", "muted"} or (verdict.kind == "finding" and verdict.reason in {"stop", "suppressed"}):
        return _gate_result(KIND_HANDOVER, payload, res, card, verdict, message) or _not_ready(
            KIND_HANDOVER, "no_reason", [], known, []
        )
    if verdict.kind != "handover":
        reason = payload["reason"]
        if reason is None:
            limits = _standing(payload)[1]
            text = checked(
                known,
                unknown=[item("limit.missing", {"reason": "no_reason"})],
                ask=item("ask.what_to_hand_over"),
                next_step=item("gate.answer_one_question"),
            )
            return result_body(KIND_HANDOVER, "NOT_READY", [], ["no_reason", *limits], text)
        verdict = Verdict("handover", str(reason), HANDOVER_REASONS[str(reason)])
    proposals = handover_proposals(card, payload["events"], verdict, channel, payload["lead"], with_move=True)
    limits = _standing(payload)[1]
    return result_body(
        KIND_HANDOVER, "COMPLETE", proposals, ["no_reply_sent", *limits], handover_message(known, proposals, verdict)
    )


# ------------------------------------------------------------------------------------------------ PLAN_FOLLOW_UP
def _days_between(start: Any, end: Any) -> int | None:
    try:
        return (date.fromisoformat(str(end)[:10]) - date.fromisoformat(str(start)[:10])).days
    except ValueError:
        return None


def _follow_read(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    ended, card, verdict, message = _enquiry_gate(KIND_FOLLOW_UP, payload, res, "follow_up", need_window=False)
    if ended is not None:
        return ended
    stopped = _gate_result(KIND_FOLLOW_UP, payload, res, card, verdict, message)
    if stopped is not None:
        return stopped
    assert message is not None
    carried = carry_context(res, KINDS, card_facts([card]), event_entries(payload["events"]))
    known = set(carried["known"])
    channel = _channel(payload, message)
    limit = payload["rules"].get("followUpContactLimit", DEFAULT_FOLLOW_UP_LIMIT)
    days = payload["rules"].get("followUpStopDays", DEFAULT_FOLLOW_UP_DAYS)
    quiet_days = _days_between(card.get("lastInboundAt") or message["at"], payload["asOf"])
    if card.get("unanswered", 0) >= limit or (quiet_days is not None and quiet_days >= days):
        return _follow_stop(payload, card, message, known)
    window_open = message.get("windowState") == "open"
    not_ready = _readiness(KIND_FOLLOW_UP, payload, res.get("context"), known, offers=False)
    if not_ready is not None:
        return not_ready
    unit = MESSAGE_UNITS.get((channel, "reply" if window_open else "template"), f"{channel}.dm_reply")
    estimate = request(
        "credit.estimate", {"items": credit_items({"model.local": 1, unit: 1})}, "none", "estimate the nudge", True, "e"
    )
    return Next(
        [estimate],
        {"credit": estimate["id"]},
        {**carried, "card": card, "message": dict(message), "channel": channel, "windowOpen": window_open},
    )


def _follow_stop(
    payload: Mapping[str, Any], card: Mapping[str, Any], message: Mapping[str, Any], known: set[str]
) -> dict[str, Any]:
    """The contact limit or the seven days are reached: no more nudges, and the move to NO_RESPONSE only where contract 7.5 lists it."""
    evidence = [entry for entry in (event_entry(message), card_entry(card)) if entry is not None]
    lead = payload["lead"] or (
        {"leadId": card.get("leadId"), "state": card.get("leadState")} if card.get("leadId") and card.get("leadState") else None
    )
    move, _ = lead_move(lead, "NO_RESPONSE", "follow_up_limit", evidence)
    finding = held_finding(FINDING, "follow_up_limit", card, state="FOLLOW_UP_STOPPED", evidence=evidence)
    proposals = [finding, *([move] if move is not None else [])]
    standing, limits = _standing(payload)
    text = checked(
        known,
        unknown=[item("limit.follow_up_stopped"), *standing][:8],
        next_step=item("followup.close_or_wait"),
        options=[item("option.approve"), item("option.decline")] if move else [],
    )
    return result_body(KIND_FOLLOW_UP, "PARTIAL", proposals, ["follow_up_stopped", *limits], text)


def _follow_credit(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    stop = batch_stop(res.get("credit"))
    if stop:
        return stopped_batch(KIND_FOLLOW_UP, stop, set(data["known"]))
    body = {
        "followUpNumber": int(data["card"].get("unanswered", 0)) + 1,
        "windowOpen": data["windowOpen"],
        "templates": data["templates"],
    }
    model = model_request(request, payload, "local", model_input("PLAN_FOLLOW_UP", body))
    return Next([model], {"model": model["id"]}, data)


def _follow_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known, card, message = set(data["known"]), data["card"], data["message"]
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_FOLLOW_UP, res.get("model"), [])
    raised = _verdict_of(parsed)
    if raised is not None:
        return _handover_result(KIND_FOLLOW_UP, payload, data, raised)
    built, reason = customer_draft(
        purpose="FOLLOW_UP", channel=data["channel"], card=card, thread=card.get("threadId") or message.get("threadId"),
        language=payload["language"], parsed=parsed, index=data["index"], offers=data["offers"], reach=data["reach"],
        templates=set(data["templates"]), rules=data["rules"], owned=set(data["owned"]), model=model_info(res.get("model")),
        needs_template=not data["windowOpen"], allow_question=False, allow_slots=False, platform_now=payload["platformNow"],
    )  # fmt: skip
    if built is None:
        text = checked(known, unknown=[item("nei.draft_withheld", {"reason": reason})], next_step=item("batch.nothing_proposed"))
        return result_body(KIND_FOLLOW_UP, "PARTIAL", [], ["draft_withheld"], text, [{"code": reason}])
    draft = draft_proposal("MESSAGE_OUTBOUND", "One nudge for the enquiry", built, str(message["eventId"]))
    check = policy_checks(
        request,
        data["channel"],
        payload["language"],
        [draft],
        "consent.optin,channel.window,quiet_hours,claims.domain,ai.disclosure,voice.conduct",
    )
    return Next(check, {"policy": check[0]["id"]}, {**data, "draft": draft})


def _follow_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, card = set(data["known"]), data["card"]
    held = only_allow(res.get("policy"))
    standing, limits = _standing(payload)
    if held is not None:
        text = checked(
            known, unknown=[item("limit.reply_held", {"code": held}), *standing][:8], next_step=item("batch.nothing_proposed")
        )
        return result_body(
            KIND_FOLLOW_UP,
            "PARTIAL",
            [policy_held_finding(FINDING, held, card)],
            ["policy_held", *limits],
            text,
            [{"code": held}],
        )
    draft = data["draft"]
    draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get("policy"))})
    refs = [entry["id"] for entry in draft["payload"]["factsUsed"]]
    text = checked(
        known,
        observed=[item("followup.contact_count", {"count": int(card.get("unanswered", 0))}, refs[:1])],
        unknown=[item("limit.counsel_not_reviewed"), *standing][:8],
        next_step=item("followup.approve_one_nudge"),
        options=[item("option.approve"), item("option.decline")],
        evidence_refs=refs,
    )
    return result_body(KIND_FOLLOW_UP, "COMPLETE", [draft], ["no_executor_run", *limits], text)


# ------------------------------------------------------------------------------------------------ PROPOSE_LEAD_OUTCOME
def _outcome_target(payload: Mapping[str, Any], lead_state: str | None) -> tuple[str, str, Mapping[str, Any] | None] | None:
    """The state the platform's own evidence supports: a measured result, a proven booking, an unproven routing or booking
    (operational) or an ended enquiry nobody can call won or lost (commercial)."""
    events = [event for event in payload["events"] if event["contactId"] == payload["contactId"]]
    measured = next((event for event in events if event["type"] == "measured" and event.get("outcome")), None)
    booked = next((event for event in events if event["type"] == "booked"), None)
    if measured is not None:
        return ("WON" if measured["outcome"] == "won" else "LOST"), "measured_outcome", measured
    if booked is not None and lead_state == LeadState.BOOKING_PENDING.value:
        return "BOOKED", "booking_proven", booked
    if payload["unproven"] in {"routing", "booking"}:
        return "OUTCOME_UNKNOWN", f"{payload['unproven']}_unproven", None
    if payload["ended"]:
        return "UNKNOWN_OUTCOME", "ended_unknown_won", None
    if payload["noResponse"]:
        return "NO_RESPONSE", "no_reply_after_follow_up", None
    return None


def _outcome_read(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    message = last_message(payload["events"], payload["contactId"])
    channel = _channel(payload, message)
    card = read_card(res.get("contact"), payload["contactId"], "follow_up", channel, payload["asOf"])
    verdict = gate(card, payload["events"], need_window=False, need_consent=False)
    if verdict.kind != "ok":
        stopped = _gate_result(KIND_OUTCOME, payload, res, card, verdict, message)
        if stopped is not None:
            return stopped
    carried = carry_context(res, KINDS, card_facts([card]), event_entries(payload["events"]))
    known = set(carried["known"])
    standing, limits = _standing(payload)
    lead = payload["lead"] or _card_lead(card)
    proposals, withheld, unknown = _outcome_moves(payload, card, message, lead)
    lost = lead is not None and lead["state"] == LeadState.LOST.value and card.get("lostReason") is None
    if not (lost and not card.get("lostReasonAsked") and card.get("consent") is not None):
        if lost:
            proposals.append(held_finding(FINDING, "lost_reason_unknown", card, state="LOST_REASON_UNKNOWN"))
        text = checked(
            known,
            unknown=[*unknown, *standing][:8],
            next_step=item("outcome.review_move") if proposals else item("outcome.wait_for_result"),
            options=[item("option.approve"), item("option.decline")] if proposals else [],
        )
        return result_body(KIND_OUTCOME, "PARTIAL" if withheld else "COMPLETE", proposals, limits, text, withheld)
    unit = MESSAGE_UNITS.get((channel, "template"), f"{channel}.dm_reply")
    estimate = request(
        "credit.estimate", {"items": credit_items({"model.local": 1, unit: 1})}, "none", "estimate the one question", True, "e"
    )
    held = {**carried, "card": card, "message": dict(message) if message else {}, "channel": channel}
    return Next(
        [estimate], {"credit": estimate["id"]}, {**held, "proposals": proposals, "withheld": withheld, "unknown": unknown}
    )


def _outcome_moves(
    payload: Mapping[str, Any], card: Mapping[str, Any], message: Mapping[str, Any] | None, lead: Mapping[str, str] | None
) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[dict[str, Any]]]:
    """The move the platform's own evidence supports and the source fact; what is not seen is said, never guessed."""
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    unknown: list[dict[str, Any]] = []
    target = _outcome_target(payload, lead["state"] if lead else None)
    if target is None:
        unknown.append(item("nei.outcome_not_seen"))
    else:
        proof = target[2]
        evidence = [entry for entry in (event_entry(proof) if proof else None, card_entry(card)) if entry is not None]
        move, why = lead_move(lead, target[0], target[1], evidence)
        if move is not None:
            proposals.append(move)
        else:
            withheld.append({"code": why})
    if message is not None and message.get("source"):
        source = str(message["source"])
        proposals.append(
            {
                "proposalKey": _key("fact", str(card["contactId"]), "source", source), "kind": "CONTACT_FACT",
                "title": "Where it came from", "body": "The source the platform saw.",
                "payload": {
                    "type": "LEAD_CONTACT_FACT", "contactRef": card["contactId"], "key": "source", "value": source,
                    "provenance": "OBSERVED", "evidence": [event_entry(message)],
                },
            }
        )  # fmt: skip
    return proposals, withheld, unknown


def _outcome_credit(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    stop = batch_stop(res.get("credit"))
    if stop:
        return stopped_batch(KIND_OUTCOME, stop, set(data["known"]), data["proposals"])
    model = model_request(request, payload, "local", model_input("PROPOSE_LEAD_OUTCOME", {"question": "lost_reason"}))
    return Next([model], {"model": model["id"]}, data)


def _outcome_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known, card = set(data["known"]), data["card"]
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_OUTCOME, res.get("model"), [])
    parsed = {**parsed, "question": {"kind": "lost_reason"}}
    built, reason = customer_draft(
        purpose="FOLLOW_UP", channel=data["channel"], card=card, thread=card.get("threadId"), language=payload["language"], parsed=parsed,
        index=data["index"], offers=data["offers"], reach=data["reach"], templates=set(data["templates"]), rules=data["rules"],
        owned=set(data["owned"]), model=model_info(res.get("model")), needs_template=True, allow_question=True, allow_slots=False,
        platform_now=payload["platformNow"],
    )  # fmt: skip
    if built is None:
        text = checked(
            known,
            unknown=[item("nei.draft_withheld", {"reason": reason}), *data["unknown"]][:8],
            next_step=item("outcome.wait_for_result"),
        )
        return result_body(
            KIND_OUTCOME, "PARTIAL", data["proposals"], ["draft_withheld"], text, [*data["withheld"], {"code": reason}]
        )
    draft = draft_proposal("MESSAGE_OUTBOUND", "One question about why", built, "lost_reason")
    check = policy_checks(
        request,
        data["channel"],
        payload["language"],
        [draft],
        "consent.optin,channel.window,quiet_hours,claims.domain,ai.disclosure,voice.conduct",
    )
    return Next(check, {"policy": check[0]["id"]}, {**data, "draft": draft})


def _outcome_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, card = set(data["known"]), data["card"]
    held = only_allow(res.get("policy"))
    proposals = list(data["proposals"])
    withheld = list(data["withheld"])
    standing, limits = _standing(payload)
    if held is not None:
        proposals.append(policy_held_finding(FINDING, held, card))
        withheld.append({"code": held})
    else:
        draft = data["draft"]
        draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get("policy"))})
        proposals.insert(0, draft)
    text = checked(
        known, unknown=[*data["unknown"], item("limit.counsel_not_reviewed"), *standing][:8], next_step=item("outcome.approve_one_question"),
        options=[item("option.approve"), item("option.decline")],
    )  # fmt: skip
    return result_body(
        KIND_OUTCOME, "PARTIAL" if withheld else "COMPLETE", proposals, ["no_executor_run", *limits], text, withheld
    )


# ------------------------------------------------------------------------------------------------ REVIEW_LEAD_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", model_input("REVIEW_LEAD_RESULTS", {"metrics": list(DIGEST_METRICS)})),
    ]
    return requests, ids_of(requests, "ledger", "context", "credit", "model")


def _learnable(res: Results) -> tuple[set[str], set[str]]:
    """Owner exceptions the owner allowed to be learned, and every exception she gave: one never allowed is never reused."""
    given = [
        entry for entry in entries(res.get("context"), "facts") if entry.get("key") == "owner_exception" and evidence_of(entry)
    ]
    return {str(entry["id"]) for entry in given if entry.get("allowLearning") is True}, {str(entry["id"]) for entry in given}


def _without_unallowed(res: Results, allowed: set[str]) -> tuple[Results, list[dict[str, str]]]:
    """The model result with every lesson that rests on an exception the owner did not allow taken out."""
    parsed = model_json(res.get("model"))
    lessons = parsed.get("lessons") if parsed else None
    if parsed is None or not isinstance(lessons, list):
        return res, []
    kept = [
        lesson
        for lesson in lessons
        if not (as_mapping(lesson).get("exceptionId") and as_mapping(lesson)["exceptionId"] not in allowed)
    ]
    if len(kept) == len(lessons):
        return res, []
    model = dict(res["model"])
    model["data"] = {**as_mapping(model.get("data")), "text": json.dumps({**parsed, "lessons": kept})}
    return {**res, "model": model}, [{"code": "exception_not_allowed"}]


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    known = {str(entry["key"]) for entry in entries(context, "facts") if isinstance(entry.get("key"), str)}
    ready = ledger_ready(res.get("ledger"))
    allowed, _ = _learnable(res)
    cleaned, dropped = _without_unallowed(res, allowed)
    output = review_result(
        payload, cleaned, skill_id=SKILL_ID, kind=KIND_REVIEW, finding_type=FINDING, known=known, ask_key="lost_reasons_known",
        nei=["nei.lost_reasons"], thin_nei=["nei.reply_time"],
    )  # fmt: skip
    rows = _rows(res) if ready else []
    recorded = {row["metric"] for row in rows}
    output["proposals"].append(
        {
            "proposalKey": _key("digest", SKILL_ID, "week", *sorted(recorded)), "kind": "DIGEST", "title": "The week on enquiries",
            "body": "Only what the platform recorded.",
            "payload": {
                "type": "LEAD_RESULTS_DIGEST", "state": "RECORDED" if rows else "NOT_ENOUGH_DATA", "rows": rows,
                "notMeasured": [metric for metric in DIGEST_METRICS if metric not in recorded],
            },
        }
    )  # fmt: skip
    output["withheld"] = [*output["withheld"], *dropped]
    if ready:
        parsed = model_json(res.get("model"))
        index = build_index(res, ("facts", "goals"))
        prediction, _ = require_prediction(
            parsed.get("prediction") if parsed else None, index, METRICS, HORIZON_DAYS, SKILL_ID, "REVIEW_LEAD_RESULTS", "week"
        )
        if prediction is not None:
            output["proposals"].insert(0, prediction)
    return output


def _rows(res: Results) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for entry in entries(res.get("ledger"), "results"):
        value = entry.get("value")
        if (
            entry.get("metric") in DIGEST_METRICS
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
            and evidence_of(entry)
        ):
            found.append({"metric": _plain(entry["metric"], 63), "value": value, "evidenceId": entry["id"]})
    return found[:12]


# ------------------------------------------------------------------------------------------------ QUALIFY_ENQUIRY
def _judgement_of(raw: Any) -> dict[str, Any] | None:
    """The professional judgement the reasoner supplies (qualified or not, the business's own criteria it used and the evidence it rests on). Malformed means absent: it is
    never repaired, and the enquiry then stays pending."""
    held = as_mapping(raw)
    criteria, evidence = held.get("criteria"), held.get("evidenceIds")
    if (
        held.get("state") not in lead_qualification.JUDGED_STATES
        or not isinstance(criteria, list)
        or not isinstance(evidence, list)
        or not all(isinstance(entry, str) and TOKEN.fullmatch(entry) for entry in criteria[:8])
        or not all(isinstance(entry, str) and 1 <= len(entry) <= 256 for entry in evidence[:10])
    ):
        return None
    return {"state": held["state"], "criteria": criteria[:8], "evidenceIds": evidence[:10]}


def _qualification_rules(raw: Any) -> dict[str, Any]:
    """The business's own qualification rules (mandatory fields, whether contact is required, and any scoring method it declares), closed in shape."""
    held = as_mapping(raw)
    rules: dict[str, Any] = {}
    fields = held.get("mandatoryFields")
    if isinstance(fields, list) and all(isinstance(entry, str) and TOKEN.fullmatch(entry) for entry in fields[:12]):
        rules["mandatoryFields"] = fields[:12]
    if isinstance(held.get("contactRequired"), bool):
        rules["contactRequired"] = held["contactRequired"]
    methods = as_mapping(held.get("scoreMethods"))
    clean = {
        name: {"qualifiesAt": float(spec["qualifiesAt"])}
        for name, spec in methods.items()
        if isinstance(name, str)
        and TOKEN.fullmatch(name)
        and isinstance(spec, Mapping)
        and isinstance(spec.get("qualifiesAt"), (int, float))
        and not isinstance(spec.get("qualifiesAt"), bool)
    }
    if clean:
        rules["scoreMethods"] = clean
    return rules


def _validate_qualify(payload: dict[str, Any]) -> dict[str, Any]:
    clean = _validate("QUALIFY_ENQUIRY")(payload)
    clean["judgement"] = _judgement_of(payload.get("judgement"))
    clean["judgementOffered"] = payload.get("judgement") is not None
    clean["qualificationRules"] = _qualification_rules(payload.get("qualificationRules"))
    score = as_mapping(payload.get("score"))
    method, value = score.get("method"), score.get("value")
    clean["score"] = (
        {"method": method, "value": value}
        if isinstance(method, str) and TOKEN.fullmatch(method) and isinstance(value, (int, float)) and not isinstance(value, bool)
        else None
    )
    return clean


def _qualify(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    """Qualification of one enquiry: deterministic governance first (contact, the business's mandatory fields, the escalation classes, the send gate), then the professional
    judgement the reasoner supplied, accepted only when it cites evidence this enquiry has. With no judgement and no score method the business declared, nothing is
    qualified and the enquiry is reported as not yet judged. The skill proposes the move; the platform validates it again."""
    ended, card, verdict, message = _enquiry_gate(
        KIND_QUALIFY, payload, res, "reply_to_enquiry", need_window=False, need_consent=False
    )
    if ended is not None:
        return ended
    stopped = _gate_result(KIND_QUALIFY, payload, res, card, verdict, message)
    if stopped is not None:
        return stopped
    assert message is not None
    standing, limits = _standing(payload)
    channel = _channel(payload, message)
    evidence = [entry for entry in (event_entry(message), card_entry(card)) if entry is not None]
    facts = entries(res.get("context"), "facts")
    known = {str(entry["key"]) for entry in facts if isinstance(entry.get("key"), str)}
    rules = lead_qualification.load_rules(business=payload["qualificationRules"])
    enquiry: dict[str, Any] = {
        "channelAddress": card.get("contactId"),
        "source": message.get("source"),
        "evidenceIds": [entry["id"] for entry in evidence] + [str(entry["id"]) for entry in facts if entry.get("id") is not None],
    }
    enquiry.update({str(entry["key"]): entry.get("value") for entry in facts if entry.get("key") in rules.mandatory})
    if payload["reason"] in REASON_SIGNALS:
        enquiry["signals"] = [REASON_SIGNALS[str(payload["reason"])]]
    if payload["score"] is not None:
        enquiry.update({"score": payload["score"]["value"], "scoreMethod": payload["score"]["method"]})
    outcome = lead_qualification.qualify(enquiry, rules, payload["judgement"])
    lead = payload["lead"] or _card_lead(card)
    state = outcome["state"]
    limitations = ["no_reply_sent", *limits]
    if payload["judgementOffered"] and payload["judgement"] is None:
        limitations.append("judgement_malformed")
    if outcome["escalation"] is not None:
        klass = outcome["escalation"]["class"]
        proposals = handover_proposals(
            card, payload["events"], Verdict("handover", outcome["escalation"]["reason"], klass), channel, lead, with_move=True
        )
        return result_body(
            KIND_QUALIFY,
            "PARTIAL",
            proposals,
            limitations,
            handover_message(known, proposals, Verdict("handover", outcome["escalation"]["reason"], klass)),
        )
    if state in lead_qualification.JUDGED_STATES:
        move, why = lead_move(lead, state, "professional_judgement", evidence)
        if move is None:
            limitations.append(why)
        proposals = [move] if move is not None else []
        text = checked(
            known,
            observed=[
                item(
                    "lead.qualification",
                    {"state": state, "basis": outcome["basis"], "criteria": len(outcome.get("criteria", []))},
                    [e["id"] for e in evidence][:1],
                )
            ],
            unknown=[item("limit.counsel_not_reviewed"), *standing][:8],
            next_step=item("qualification.approve_move") if move is not None else item("batch.nothing_proposed"),
            options=[item("option.approve"), item("option.decline")] if move is not None else [],
            evidence_refs=[entry["id"] for entry in evidence],
        )
        return result_body(KIND_QUALIFY, "COMPLETE", proposals, limitations, text)
    reasons = [*outcome["reasons"], *(["missing_" + name.lower() for name in outcome["missing"]])]
    finding = held_finding(
        FINDING,
        "qualification_" + ("needs_input" if state == "NEEDS_INPUT" else "not_judged"),
        card,
        state="NOT_ENOUGH_DATA",
        evidence=evidence,
    )
    text = checked(
        known,
        unknown=[
            item("limit.qualification_unknown", {"state": state.lower(), "reason": reasons[0].lower() if reasons else "none"}),
            *standing,
        ][:8],
        next_step=item("qualification.judge_or_ask"),
    )
    return result_body(KIND_QUALIFY, "PARTIAL", [finding], [*limitations, *[reason.lower() for reason in reasons]], text)


_QUALIFY, _QUALIFY_STEPS = staged("QUALIFY_ENQUIRY", _validate_qualify, _plan_one, [_qualify])


# ------------------------------------------------------------------------------------------------ the operations
_REPLY, _REPLY_STEPS = staged(
    "REPLY_TO_ENQUIRY", _validate("REPLY_TO_ENQUIRY"), _plan_one, [_reply_read, _reply_credit, _reply_model, _reply_finish]
)
_HANDOVER, _HANDOVER_STEPS = staged("PREPARE_HANDOVER", _validate("PREPARE_HANDOVER"), _plan_one, [_handover])
_FOLLOW, _FOLLOW_STEPS = staged(
    "PLAN_FOLLOW_UP", _validate("PLAN_FOLLOW_UP"), _plan_one, [_follow_read, _follow_credit, _follow_model, _follow_finish]
)
_OUTCOME, _OUTCOME_STEPS = staged(
    "PROPOSE_LEAD_OUTCOME",
    _validate("PROPOSE_LEAD_OUTCOME"),
    _plan_one,
    [_outcome_read, _outcome_credit, _outcome_model, _outcome_finish],
)
_REVIEW, _REVIEW_STEPS = staged("REVIEW_LEAD_RESULTS", _validate("REVIEW_LEAD_RESULTS", contact=False), _plan_review, [_review])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "REPLY_TO_ENQUIRY"): _REPLY,
    (SKILL_ID, "PREPARE_HANDOVER"): _HANDOVER,
    (SKILL_ID, "PLAN_FOLLOW_UP"): _FOLLOW,
    (SKILL_ID, "PROPOSE_LEAD_OUTCOME"): _OUTCOME,
    (SKILL_ID, "REVIEW_LEAD_RESULTS"): _REVIEW,
    (SKILL_ID, "QUALIFY_ENQUIRY"): _QUALIFY,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "REPLY_TO_ENQUIRY"): _REPLY_STEPS,
    (SKILL_ID, "PREPARE_HANDOVER"): _HANDOVER_STEPS,
    (SKILL_ID, "PLAN_FOLLOW_UP"): _FOLLOW_STEPS,
    (SKILL_ID, "PROPOSE_LEAD_OUTCOME"): _OUTCOME_STEPS,
    (SKILL_ID, "REVIEW_LEAD_RESULTS"): _REVIEW_STEPS,
    (SKILL_ID, "QUALIFY_ENQUIRY"): _QUALIFY_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "REPLY_TO_ENQUIRY"): {
        "PREDICTION": "PREDICTION_RANGE", "MESSAGE_REPLY": "CUSTOMER_MESSAGE_DRAFT", "LEAD_TRANSITION": "LEAD_STATE_MOVE",
        "CONTACT_FACT": "LEAD_CONTACT_FACT", "HANDOVER": "LEAD_HANDOVER", "FINDING": FINDING,
    },
    (SKILL_ID, "PREPARE_HANDOVER"): {"HANDOVER": "LEAD_HANDOVER", "LEAD_TRANSITION": "LEAD_STATE_MOVE", "FINDING": FINDING},
    (SKILL_ID, "PLAN_FOLLOW_UP"): {
        "MESSAGE_OUTBOUND": "CUSTOMER_MESSAGE_DRAFT", "LEAD_TRANSITION": "LEAD_STATE_MOVE", "HANDOVER": "LEAD_HANDOVER", "FINDING": FINDING,
    },
    (SKILL_ID, "PROPOSE_LEAD_OUTCOME"): {
        "MESSAGE_OUTBOUND": "CUSTOMER_MESSAGE_DRAFT", "LEAD_TRANSITION": "LEAD_STATE_MOVE", "CONTACT_FACT": "LEAD_CONTACT_FACT",
        "HANDOVER": "LEAD_HANDOVER", "FINDING": FINDING,
    },
    (SKILL_ID, "QUALIFY_ENQUIRY"): {"HANDOVER": "LEAD_HANDOVER", "LEAD_TRANSITION": "LEAD_STATE_MOVE", "FINDING": FINDING},
    (SKILL_ID, "REVIEW_LEAD_RESULTS"): {
        "DIGEST": "LEAD_RESULTS_DIGEST", "FINDING": FINDING, "PREDICTION": "PREDICTION_RANGE", "LESSON": "LEDGER_LESSON",
    },
}  # fmt: skip

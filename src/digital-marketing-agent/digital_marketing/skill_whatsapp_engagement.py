"""Skill 7, WhatsApp business engagement: the plan of the number, templates and consent, reminders and review requests inside consent, and the monthly read-back."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §7 Skill 7 (SK-7-R001 to SK-7-R015)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R053 to WC219-R067
# Constitutional basis: C-041, C-049, C-058, C-060, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_request,
    credit_request,
    entries,
    evidence_of,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    result_body,
    cost_not_cleared,
    credit_decision,
)
from .skill_wave4f_common import build_index, fact_keys, review_result, standing_gaps
from .skill_wave6f_common import Next, as_mapping, checked, content_proposal, only_allow, policy_call, rule_set_of, staged
from .skill_wave7s1_common import (
    COUNSEL,
    SLOT_VARIABLE,
    TOKEN,
    batch_stop,
    card_facts,
    carry_context,
    clean_common,
    contact_ids,
    contact_names,
    contact_requests,
    credit_items,
    customer_draft,
    draft_proposal,
    event_entries,
    gate,
    handover_proposals,
    held_finding,
    ids_of,
    model_input,
    not_ready_gaps,
    policy_checks,
    policy_held_finding,
    read_card,
    require_prediction,
    setup_gaps,
    stopped_batch,
    text_reason,
)
from .skills import SkillInputDenied

SKILL_ID = "WHATSAPP_BUSINESS_ENGAGEMENT"
L4_LAYER = "skill_whatsapp_engagement@1"
HORIZON_DAYS = 30
METRICS = ("whatsapp_bookings", "review_request_conversion")
FINDING = "WHATSAPP_ENGAGEMENT_FINDING"
KINDS = ("profile", "facts", "connections", "approved_offers", "brand")
TEMPLATE_PURPOSES = frozenset({"reminder", "confirmation", "review_request"})
MAX_TEMPLATES = 3
# The only builder of a review request (SH7-8, WG7-14): skill 7 carries the send and writes no wording or eligibility rule.
REVIEW_BUILDER = "REPUTATION_AND_RESPONSE"
DIGEST_METRICS = ("messages_sent", "messages_received", "replies", "opted_out", "bookings")
KIND_PLAN = "WHATSAPP_SETUP_PLAN"
KIND_REMINDER = "WHATSAPP_REMINDERS"
KIND_REVIEW_REQUEST = "WHATSAPP_REVIEW_REQUESTS"
KIND_REVIEW = "WHATSAPP_PERFORMANCE_REVIEW"
# What a review request may never ask or offer (SK-P5-R016): the same objective rules as the owner of the builder.
_REVIEW_RULES = {
    "incentive": re.compile(r"\b(?:discount|free|gift|reward|coupon|voucher|prize|win|offer)\b|\d+\s*%", re.IGNORECASE),
    "gating": re.compile(
        r"\bif you (?:liked|loved|enjoyed|were happy|are happy)\b|\bonly if\b|\bhappy customers?\b", re.IGNORECASE
    ),
    "rating_request": re.compile(r"\b(?:5|five)[- ]?stars?\b|\brate us\b|\bgive us (?:a )?(?:5|five)\b", re.IGNORECASE),
    "pressure": re.compile(r"\bbefore you leave\b|\bright now\b|\bon the spot\b", re.IGNORECASE),
}


# ------------------------------------------------------------------------------------------------ input
def _review_request(raw: Any) -> dict[str, Any] | None:
    """The artifact skill P5's builder produced: its wording, its template, its disclosure and the rule it applied."""
    held = as_mapping(raw)
    text, rule = clean_text(held.get("text"), 400), held.get("ruleRef")
    disclosure = as_mapping(held.get("disclosure"))
    if held.get("builder") != REVIEW_BUILDER or text is None or not isinstance(rule, str) or not TOKEN.fullmatch(rule):
        return None
    template = held.get("templateId")
    return {
        "text": text, "ruleRef": rule, "templateId": template if isinstance(template, str) else None,
        "disclosure": {name: disclosure.get(name) for name in ("assistant", "text", "reachOwnerFactId")},
        "evidenceIds": held.get("evidenceIds") if isinstance(held.get("evidenceIds"), list) else [],
        "timingIntent": held.get("timingIntent"),
    }  # fmt: skip


def _validate(operation: str, *, batch: bool = False) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = clean_common(payload, operation, L4_LAYER, "whatsapp")
        if clean["channel"] != "whatsapp":
            raise SkillInputDenied("DMA_7_CHANNEL_NOT_WHATSAPP")
        if batch:
            clean["contactIds"] = contact_ids(payload, "DMA_7_CONTACTS_INVALID")
        if operation == "PROPOSE_REVIEW_REQUEST":
            clean["reviewRequest"] = _review_request(payload.get("reviewRequest"))
        return clean

    return validate


def _standing(payload: Mapping[str, Any], *, connected: bool) -> tuple[list[dict[str, Any]], list[str]]:
    """What the skill cannot see, always said: template results, any source a payload named, WhatsApp activity with no number."""
    limits, unknown = standing_gaps(payload["observations"])
    lines = [item("nei.template_performance")]
    if not connected:
        lines.append(item("nei.whatsapp_activity"))
    return [*lines, *unknown], [*limits, *([] if connected else ["not_measured"])]


# ------------------------------------------------------------------------------------------------ PLAN_WHATSAPP_SETUP
def _plan_setup(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, list(KINDS)), ledger_request(request, SKILL_ID, False)]
    return requests, ids_of(requests, "context", "ledger")


def _setup_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    carried = carry_context(res, KINDS)
    known = set(carried["known"])
    gaps = setup_gaps(context, templates=True)
    standing, limits = _standing(payload, connected=not any(reason.startswith("channel") for reason, _ in gaps))
    if gaps:
        return not_ready_gaps(KIND_PLAN, gaps, known, standing, limits)
    requests = [
        credit_request(request, "mid"),
        model_request(request, payload, "mid", model_input("PLAN_WHATSAPP_SETUP", {"purposes": sorted(TEMPLATE_PURPOSES)})),
    ]
    capture = next((entry for entry in entries(context, "facts") if entry.get("key") == "consent_capture_point"), None)
    return Next(
        requests,
        ids_of(requests, "credit", "model"),
        {**carried, "capture": evidence_of(capture) if capture else None, "limits": limits},
    )


def _setup_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_PLAN, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_PLAN, res.get("model"), [])
    info = model_info(res.get("model"))
    drafts: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw_templates = parsed.get("templates")
    for raw in raw_templates[:MAX_TEMPLATES] if isinstance(raw_templates, list) else []:
        built, why = _template(raw, data, payload, info)
        if built is None:
            withheld.append({"code": why})
        else:
            drafts.append(built)
    pending = {**{name: data[name] for name in ("known", "capture", "limits")}, "drafts": drafts, "withheld": withheld}
    if not drafts:
        return _setup_done(payload, pending, [])
    checks = [
        policy_call(request, "whatsapp", payload["language"], draft["payload"]["text"], "claims.domain", f"p{number}")
        for number, draft in enumerate(drafts)
    ]
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, pending)


def _template(
    raw: Any, data: Mapping[str, Any], payload: Mapping[str, Any], info: Mapping[str, str]
) -> tuple[dict[str, Any] | None, str]:
    held = as_mapping(raw)
    name, purpose, text = held.get("templateName"), held.get("purpose"), held.get("text")
    if not isinstance(name, str) or not TOKEN.fullmatch(name) or purpose not in TEMPLATE_PURPOSES or not isinstance(text, str):
        return None, "template_invalid"
    reason = text_reason(text, text.strip(), language=payload["language"], rules=data["rules"], owned=set(data["owned"]))
    evidence = cite(data["index"], held.get("evidenceIds"))
    if reason or evidence is None:
        return None, reason or "evidence_missing"
    declared = held.get("variables")
    variables: list[dict[str, str]] = []
    for entry in declared[:6] if isinstance(declared, list) else []:
        variable, fact = as_mapping(entry).get("name"), as_mapping(entry).get("factId")
        if not isinstance(variable, str) or not TOKEN.fullmatch(variable) or fact not in data["index"]:
            return None, "variable_uncited"
        variables.append({"name": variable, "factId": str(fact)})
    if {variable["name"] for variable in variables} != set(SLOT_VARIABLE.findall(text)):
        return None, "variable_uncited"
    return content_proposal(
        "WHATSAPP_TEMPLATE_DRAFT", "WhatsApp template draft", "A template for the owner to submit by hand.", name, text,
        templateName=name, purpose=purpose, category="NOT_DECIDED", text=text.strip(), variables=variables, evidence=evidence,
        limitations=["owner_submits", "counsel_not_reviewed"], **COUNSEL, **info,
    ), ""  # fmt: skip


def _setup_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    verdicts = [only_allow(res.get(f"policy_{number}")) for number in range(len(data["drafts"]))]
    kept: list[dict[str, Any]] = []
    withheld = list(data["withheld"])
    for number, held in enumerate(verdicts):
        if held is None:
            data["drafts"][number]["payload"].update(
                {"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get(f"policy_{number}"))}
            )
            kept.append(data["drafts"][number])
        else:
            withheld.append({"code": held})
    return _setup_done(payload, {**data, "withheld": withheld}, kept)


def _setup_done(payload: Mapping[str, Any], data: Mapping[str, Any], kept: list[dict[str, Any]]) -> dict[str, Any]:
    known = set(data["known"])
    proposals: list[dict[str, Any]] = list(kept)
    capture = data.get("capture")
    if capture:
        proposals.append(
            {
                "proposalKey": _key("finding", FINDING, "capture", capture["id"]), "kind": "FINDING", "title": "Where consent is captured",
                "body": "The place the owner said a customer gives consent.",
                "payload": {"type": FINDING, "state": "CONSENT_CAPTURE_POINT", "evidence": [capture], **COUNSEL, "limitations": ["counsel_not_reviewed"]},
            }
        )  # fmt: skip
    proposals.append(
        {
            "proposalKey": _key("goal", SKILL_ID, "ladder"), "kind": "GOAL", "title": "WhatsApp ladder", "body": "Month one: the number live with approved templates.",
            "payload": {
                "type": "SKILL_GOAL", "skillId": SKILL_ID, "baseline": "not_measured", "target": "month_1_number_live_with_templates",
                "evidenceSource": "owner_said", "cadence": "MONTHLY", "authorityState": "NOT_REVIEWED",
            },
        }
    )  # fmt: skip
    standing, limits = _standing(payload, connected=True)
    refs = [entry["payload"]["evidence"][0]["id"] for entry in kept]
    message = checked(
        known,
        observed=[item("plan.templates_ready", {"count": len(kept)}, refs[:6])] if kept else [],
        unknown=[item("limit.counsel_not_reviewed"), *standing][:8],
        next_step=item("plan.approve_templates") if kept else item("plan.say_what_to_send"),
        options=[item("option.approve_template"), item("option.edit"), item("option.later")] if kept else [],
        evidence_refs=refs,
    )
    status = "COMPLETE" if kept and not data["withheld"] else "PARTIAL"
    return result_body(KIND_PLAN, status, proposals, ["owner_submits", *limits], message, list(data["withheld"]))


# ------------------------------------------------------------------------------------------------ batches: reminders and review requests
def _plan_batch(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    ids = payload["contactIds"]
    requests = [*contact_requests(request, ids), context_request(request, list(KINDS)), ledger_request(request, SKILL_ID, False)]
    return requests, ids_of(requests, *contact_names(ids), "context", "ledger")


def _read_batch(
    payload: dict[str, Any], res: Results, purpose: str, *, need_booking: bool, need_visit: bool
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Gate every contact: the cards that may be drafted for, and the findings and hand-overs for the rest."""
    eligible: list[dict[str, Any]] = []
    held: list[dict[str, Any]] = []
    for name, contact in zip(contact_names(payload["contactIds"]), payload["contactIds"], strict=True):
        card = read_card(res.get(name), contact, purpose, "whatsapp", payload["asOf"])
        verdict = gate(card, payload["events"], need_window=False)
        if verdict.kind == "handover":
            held.extend(handover_proposals(card, payload["events"], verdict, "whatsapp", None, with_move=False))
            continue
        reason = verdict.reason if verdict.kind != "ok" else _extra_hold(card, need_booking, need_visit)
        if not reason:
            eligible.append(card)
        else:
            extra: dict[str, Any] = {"deferred": True} if verdict.kind == "muted" else {}
            held.append(held_finding(FINDING, reason, card, **extra))
    return eligible, held


def _extra_hold(card: Mapping[str, Any], need_booking: bool, need_visit: bool) -> str:
    """The objective holds beyond the send gate: a reminder needs a booking, a review request a completed visit not yet asked."""
    if need_booking and card.get("booking") is None:
        return "no_booking"
    if need_visit:
        visit = card.get("visit")
        if visit is None:
            return "no_completed_visit"
        if visit["reviewAsked"]:
            return "already_asked"
    return ""


def _held_lines(held: list[dict[str, Any]]) -> list[dict[str, Any]]:
    reasons = [str(entry["payload"].get("reason") or "handover") for entry in held]
    return [item("limit.contact_held", {"reason": reason}) for reason in dict.fromkeys(reasons)][:4]


def _nothing_to_send(
    kind: str, known: set[str], held: list[dict[str, Any]], standing: list[dict[str, Any]], limits: list[str]
) -> dict[str, Any]:
    message = checked(known, unknown=[*_held_lines(held), *standing][:8], next_step=item("batch.nothing_proposed"))
    return result_body(kind, "PARTIAL", held, ["no_draft", *limits], message)


def _gate_failure(
    kind: str, payload: Mapping[str, Any], known: set[str], res: Results, *, templates: bool
) -> dict[str, Any] | None:
    gaps = setup_gaps(res.get("context"), templates=templates)
    if not gaps:
        return None
    standing, limits = _standing(payload, connected=not any(reason.startswith("channel") for reason, _ in gaps))
    return not_ready_gaps(kind, gaps, known, standing, limits)


def _compact(card: Mapping[str, Any]) -> dict[str, Any]:
    return {name: card.get(name) for name in ("contactId", "evidence", "booking", "visit", "threadId", "consent", "flags")}


# ------------------------------------------------------------------------------------------------ PROPOSE_REMINDER
def _reminder_read(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = fact_keys(res.get("context"))
    failure = _gate_failure(KIND_REMINDER, payload, known, res, templates=True)
    if failure is not None:
        return failure
    standing, limits = _standing(payload, connected=True)
    if not payload["contactIds"]:
        return _nothing_to_send(KIND_REMINDER, known, [], standing, ["no_batch"])
    eligible, held = _read_batch(payload, res, "reminder", need_booking=True, need_visit=False)
    if not eligible:
        return _nothing_to_send(KIND_REMINDER, known, held, standing, limits)
    units = {"model.local": 1, "whatsapp.template_utility": len(eligible)}
    estimate = request(
        "credit.estimate", {"items": credit_items(units)}, "none", "estimate the batch before any wording", True, "e"
    )
    carried = carry_context(res, KINDS, card_facts(eligible), event_entries(payload["events"]))
    return Next(
        [estimate], {"credit": estimate["id"]}, {**carried, "eligible": [_compact(card) for card in eligible], "held": held}
    )


def _reminder_credit(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    stop = batch_stop(res.get("credit"))
    if stop:
        return stopped_batch(KIND_REMINDER, stop, set(data["known"]), data["held"])
    body = {
        "templates": data["templates"],
        "bookings": [card["booking"]["id"] for card in data["eligible"]],
        "reach": sorted(data["reach"]),
    }
    model = model_request(request, payload, "local", model_input("PROPOSE_REMINDER", body))
    return Next([model], {"model": model["id"]}, data)


def _reminder_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = set(data["known"])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_REMINDER, res.get("model"), [])
    info = model_info(res.get("model"))
    prediction, why = require_prediction(
        parsed.get("prediction"), data["index"], METRICS, HORIZON_DAYS, SKILL_ID, "PROPOSE_REMINDER", "reminder"
    )
    if prediction is None:
        message = checked(known, unknown=[item("nei.prediction", {"reason": why})], next_step=item("batch.nothing_proposed"))
        return result_body(KIND_REMINDER, "PARTIAL", data["held"], ["prediction_first"], message, [{"code": why}])
    drafts: list[dict[str, Any]] = []
    for card in data["eligible"]:
        built, reason = customer_draft(
            purpose="REMINDER", channel="whatsapp", card=card, thread=card.get("threadId"), language=payload["language"], parsed=parsed,
            index=data["index"], offers={}, reach=data["reach"], templates=set(data["templates"]), rules=data["rules"],
            owned=set(data["owned"]), model=info, needs_template=True, allow_question=False, allow_slots=True,
            platform_now=payload["platformNow"],
        )  # fmt: skip
        if built is None:
            message = checked(
                known, unknown=[item("nei.draft_withheld", {"reason": reason})], next_step=item("batch.nothing_proposed")
            )
            return result_body(
                KIND_REMINDER, "PARTIAL", [prediction, *data["held"]], ["draft_withheld"], message, [{"code": reason}]
            )
        drafts.append(draft_proposal("MESSAGE_OUTBOUND", "A reminder for one customer", built))
    pending = {**data, "prediction": prediction, "drafts": drafts}
    checks = policy_checks(
        request,
        "whatsapp",
        payload["language"],
        drafts,
        "consent.optin,channel.window,quiet_hours,claims.domain,ai.disclosure,voice.conduct",
    )
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, pending)


def _reminder_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = set(data["known"])
    kept: list[dict[str, Any]] = []
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for number, draft in enumerate(data["drafts"]):
        held = only_allow(res.get(f"policy_{number}"))
        if held is None:
            draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get(f"policy_{number}"))})
            kept.append(draft)
        else:
            withheld.append({"code": held})
            proposals.append(policy_held_finding(FINDING, held, {"contactId": draft["payload"]["contactRef"], "evidence": None}))
    standing, limits = _standing(payload, connected=True)
    refs = [entry["id"] for draft in kept for entry in draft["payload"]["factsUsed"][:1]]
    message = checked(
        known,
        observed=[item("reminders.ready", {"count": len(kept)}, refs[:6])] if kept else [],
        unknown=[item("limit.counsel_not_reviewed"), *_held_lines(data["held"]), *standing][:8],
        next_step=item("reminders.approve_exact") if kept else item("batch.nothing_proposed"),
        options=[item("option.approve"), item("option.edit"), item("option.decline")] if kept else [],
        evidence_refs=refs,
    )
    ordered = [*([data["prediction"]] if kept else []), *kept, *proposals, *data["held"]]
    status = "COMPLETE" if kept and not withheld and not data["held"] else "PARTIAL"
    return result_body(KIND_REMINDER, status, ordered, ["no_executor_run", *limits], message, withheld)


# ------------------------------------------------------------------------------------------------ PROPOSE_REVIEW_REQUEST
def _review_gate(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = fact_keys(res.get("context"))
    failure = _gate_failure(KIND_REVIEW_REQUEST, payload, known, res, templates=True)
    if failure is not None:
        return failure
    standing, limits = _standing(payload, connected=True)
    built = payload["reviewRequest"]
    if built is None:
        message = checked(
            known,
            unknown=[item("limit.missing", {"reason": "review_builder_missing"}), *standing][:8],
            next_step=item("review.wait_for_builder"),
        )
        return result_body(KIND_REVIEW_REQUEST, "NOT_READY", [], ["review_builder_missing", *limits], message)
    for name, pattern in _REVIEW_RULES.items():
        if pattern.search(built["text"]):
            message = checked(
                known, unknown=[item("limit.review_wording_refused", {"reason": name})], next_step=item("review.wait_for_builder")
            )
            return result_body(KIND_REVIEW_REQUEST, "PARTIAL", [], ["review_wording_refused"], message, [{"code": name}])
    if not payload["contactIds"]:
        return _nothing_to_send(KIND_REVIEW_REQUEST, known, [], standing, ["no_batch"])
    eligible, held = _read_batch(payload, res, "review_request", need_booking=False, need_visit=True)
    if not eligible:
        return _nothing_to_send(KIND_REVIEW_REQUEST, known, held, standing, limits)
    estimate = request(
        "credit.estimate",
        {"items": credit_items({"whatsapp.template_marketing": len(eligible)})},
        "none",
        "estimate the batch",
        True,
        "e",
    )
    carried = carry_context(res, KINDS, card_facts(eligible), event_entries(payload["events"]))
    return Next(
        [estimate], {"credit": estimate["id"]}, {**carried, "eligible": [_compact(card) for card in eligible], "held": held}
    )


def _review_drafts(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    known = set(data["known"])
    stop = batch_stop(res.get("credit"))
    if stop:
        return stopped_batch(KIND_REVIEW_REQUEST, stop, known, data["held"])
    built = payload["reviewRequest"]
    drafts: list[dict[str, Any]] = []
    # The slots of the P5 wording are bound to each customer's own completed visit; the wording itself is carried unchanged.
    variables = [{"name": name} for name in SLOT_VARIABLE.findall(built["text"])]
    for card in data["eligible"]:
        made, reason = customer_draft(
            purpose="REVIEW_REQUEST", channel="whatsapp", card=card, thread=card.get("threadId"), language=payload["language"],
            parsed={**built, "variables": variables}, index=data["index"], offers={}, reach=data["reach"],
            templates=set(data["templates"]), rules=data["rules"], owned=set(data["owned"]), model={"modelUsed": "none"},
            needs_template=True, allow_question=False, allow_slots=True, platform_now=payload["platformNow"],
        )  # fmt: skip
        if made is None:
            message = checked(
                known, unknown=[item("nei.draft_withheld", {"reason": reason})], next_step=item("batch.nothing_proposed")
            )
            return result_body(KIND_REVIEW_REQUEST, "PARTIAL", data["held"], ["draft_withheld"], message, [{"code": reason}])
        made["builderRef"] = built["ruleRef"]
        drafts.append(draft_proposal("MESSAGE_OUTBOUND", "A review request for one customer", made, built["ruleRef"]))
    checks = policy_checks(
        request, "whatsapp", payload["language"], drafts, "consent.optin,channel.window,quiet_hours,claims.domain,ai.disclosure"
    )
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, {**data, "drafts": drafts})


def _review_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = set(data["known"])
    kept: list[dict[str, Any]] = []
    extra: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for number, draft in enumerate(data["drafts"]):
        held = only_allow(res.get(f"policy_{number}"))
        if held is None:
            draft["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get(f"policy_{number}"))})
            kept.append(draft)
        else:
            withheld.append({"code": held})
            extra.append(policy_held_finding(FINDING, held, {"contactId": draft["payload"]["contactRef"], "evidence": None}))
    standing, limits = _standing(payload, connected=True)
    refs = [draft["payload"]["factsUsed"][0]["id"] for draft in kept]
    message = checked(
        known,
        observed=[item("review_requests.ready", {"count": len(kept)}, refs[:6])] if kept else [],
        unknown=[item("limit.counsel_not_reviewed"), item("limit.same_wording_for_all"), *_held_lines(data["held"]), *standing][
            :8
        ],
        next_step=item("review_requests.approve_wording") if kept else item("batch.nothing_proposed"),
        options=[item("option.approve"), item("option.decline")] if kept else [],
        evidence_refs=refs,
    )
    status = "COMPLETE" if kept and not withheld and not data["held"] else "PARTIAL"
    return result_body(
        KIND_REVIEW_REQUEST, status, [*kept, *extra, *data["held"]], ["no_executor_run", *limits], message, withheld
    )


# ------------------------------------------------------------------------------------------------ REVIEW_WHATSAPP_PERFORMANCE
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", model_input("REVIEW_WHATSAPP_PERFORMANCE", {"metrics": list(DIGEST_METRICS)})),
    ]
    return requests, ids_of(requests, "ledger", "context", "credit", "model")


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    known = {str(entry["key"]) for entry in entries(context, "facts") if isinstance(entry.get("key"), str)}
    ready = ledger_ready(res.get("ledger"))
    output = review_result(
        payload, res, skill_id=SKILL_ID, kind=KIND_REVIEW, finding_type=FINDING, known=known, ask_key="whatsapp_use_before",
        nei=["nei.template_performance"], thin_nei=["nei.whatsapp_activity"],
    )  # fmt: skip
    rows = _rows(res) if ready else []
    recorded = {row["metric"] for row in rows}
    digest = {
        "proposalKey": _key("digest", SKILL_ID, "month", *sorted(recorded)), "kind": "DIGEST", "title": "The month on WhatsApp",
        "body": "Only what the platform recorded.",
        "payload": {
            "type": "WHATSAPP_MONTHLY_NOTE", "state": "RECORDED" if rows else "NOT_ENOUGH_DATA", "rows": rows,
            "notMeasured": [metric for metric in DIGEST_METRICS if metric not in recorded] + ["template_performance"],
        },
    }  # fmt: skip
    output["proposals"].append(digest)
    if ready:
        parsed = model_json(res.get("model"))
        index = build_index(res, ("facts", "goals"))
        prediction, _ = require_prediction(
            parsed.get("prediction") if parsed else None,
            index,
            METRICS,
            HORIZON_DAYS,
            SKILL_ID,
            "REVIEW_WHATSAPP_PERFORMANCE",
            "month",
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
            found.append({"metric": entry["metric"], "value": value, "evidenceId": entry["id"]})
    return found[:12]


# ------------------------------------------------------------------------------------------------ the operations
_PLAN, _PLAN_STEPS = staged(
    "PLAN_WHATSAPP_SETUP", _validate("PLAN_WHATSAPP_SETUP"), _plan_setup, [_setup_gate, _setup_assemble, _setup_finish]
)
_REMINDER, _REMINDER_STEPS = staged(
    "PROPOSE_REMINDER", _validate("PROPOSE_REMINDER", batch=True), _plan_batch,
    [_reminder_read, _reminder_credit, _reminder_model, _reminder_finish],
)  # fmt: skip
_REQUEST, _REQUEST_STEPS = staged(
    "PROPOSE_REVIEW_REQUEST",
    _validate("PROPOSE_REVIEW_REQUEST", batch=True),
    _plan_batch,
    [_review_gate, _review_drafts, _review_finish],
)
_REVIEW, _REVIEW_STEPS = staged("REVIEW_WHATSAPP_PERFORMANCE", _validate("REVIEW_WHATSAPP_PERFORMANCE"), _plan_review, [_review])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PLAN_WHATSAPP_SETUP"): _PLAN,
    (SKILL_ID, "PROPOSE_REMINDER"): _REMINDER,
    (SKILL_ID, "PROPOSE_REVIEW_REQUEST"): _REQUEST,
    (SKILL_ID, "REVIEW_WHATSAPP_PERFORMANCE"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PLAN_WHATSAPP_SETUP"): _PLAN_STEPS,
    (SKILL_ID, "PROPOSE_REMINDER"): _REMINDER_STEPS,
    (SKILL_ID, "PROPOSE_REVIEW_REQUEST"): _REQUEST_STEPS,
    (SKILL_ID, "REVIEW_WHATSAPP_PERFORMANCE"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PLAN_WHATSAPP_SETUP"): {"CONTENT": "WHATSAPP_TEMPLATE_DRAFT", "FINDING": FINDING, "GOAL": "SKILL_GOAL"},
    (SKILL_ID, "PROPOSE_REMINDER"): {
        "PREDICTION": "PREDICTION_RANGE", "MESSAGE_OUTBOUND": "CUSTOMER_MESSAGE_DRAFT", "HANDOVER": "LEAD_HANDOVER", "FINDING": FINDING,
    },
    (SKILL_ID, "PROPOSE_REVIEW_REQUEST"): {"MESSAGE_OUTBOUND": "CUSTOMER_MESSAGE_DRAFT", "HANDOVER": "LEAD_HANDOVER", "FINDING": FINDING},
    (SKILL_ID, "REVIEW_WHATSAPP_PERFORMANCE"): {
        "DIGEST": "WHATSAPP_MONTHLY_NOTE", "FINDING": FINDING, "PREDICTION": "PREDICTION_RANGE", "LESSON": "LEDGER_LESSON",
    },
}  # fmt: skip

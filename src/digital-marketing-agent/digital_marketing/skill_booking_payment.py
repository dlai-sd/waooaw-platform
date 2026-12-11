"""Skill P8, booking, payment and catalogue: the owner's catalogue and booking flow as a plan. It never holds, moves or names money and nothing it writes is live."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill P8 (SK-P8-R001 to SK-P8-R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R174 to WC217-R186
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_shared_a import CREDENTIAL_LOOKING
from .skill_wave3_common import (
    CHANNELS,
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
    policy_state,
    result_body,
)
from .skill_wave4f_common import (
    COUNSEL_NOT_REVIEWED,
    E4_PACK,
    PENDING,
    ask_unless_known,
    brand_rules,
    build_index,
    checked_message,
    claim_hit,
    executor_needed,
    fact_keys,
    first_fact,
    gate_result,
    guard_payload,
    owner_numbers,
    prediction_for,
    review_result,
    screen_text,
    stepped_checked,
    tool_ids,
)
from .skills import SkillInputDenied

SKILL_ID = "BOOKING_PAYMENT_AND_CATALOGUE"
L4_LAYER = "skill_booking_payment@1"
HORIZON_DAYS = 30
METRICS = ("booking_completion", "paid_in_advance_share")
# The window a catalogue price stands for is not named yet (WG4-10); the plan window class is the working value.
DEFAULT_WINDOW_HOURS = 72
STEP_CODES = ("choose_service", "pick_day", "owner_confirms", "request_deposit", "send_reminder", "confirm_booking")
NOT_STATED = frozenset({"no", "none", "false", "pending", "not_ready", "not yet", "n/a"})
_KEEP = ("toolResults", "asOf")
_ACCOUNT = re.compile(r"(?<![\d])\d{9,18}(?![\d])")
_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_IFSC = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
_UPI = re.compile(r"\b[\w.\-]{2,}@[a-z]{2,12}\b")
_GATEWAY_KEY = re.compile(r"\brzp_(?:live|test)_[A-Za-z0-9]+|\b(?:key_id|key_secret|webhook_secret)\b", re.IGNORECASE)
_TAX = re.compile(r"\b(?:gst|tds|tax(?:es|able)?|invoice|vat|hsn|sac code)\b", re.IGNORECASE)
_MONEY = re.compile(
    r"\b(?:we (?:collect|hold|keep|receive)|collect(?:s|ed)? (?:the )?(?:money|payments?)|escrow|payouts?|wallet|settle(?:s|d|ment)?|"
    r"on your behalf|transfer(?:s|red)? (?:the )?(?:money|funds))\b",
    re.IGNORECASE,
)


def refuse_payment_detail(value: Any) -> None:
    """An account number, card number, IFSC, UPI id or gateway key anywhere in a payload or argument is refused, never echoed."""
    if isinstance(value, str):
        if any(pattern.search(value) for pattern in (_ACCOUNT, _CARD, _IFSC, _UPI, _GATEWAY_KEY, CREDENTIAL_LOOKING)):
            raise SkillInputDenied("DMA_PAYMENT_DETAIL_REFUSED")
    elif isinstance(value, Mapping):
        for key, child in value.items():
            refuse_payment_detail(str(key))
            refuse_payment_detail(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            refuse_payment_detail(child)


def _no_payment_args(request: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    def build(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        refuse_payment_detail(args)
        return request(tool, args, cost_class, purpose, required, suffix)

    return build


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def price_stands(observed_at: Any, as_of: Any, window_hours: int = DEFAULT_WINDOW_HOURS) -> bool:
    """A price older than the approval window, or one that cannot be dated, is shown for re-confirmation and never reused silently."""
    seen, now = _instant(observed_at), _instant(as_of)
    return seen is not None and now is not None and timedelta(0) <= now - seen <= timedelta(hours=window_hours)


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        refuse_payment_detail({name: value for name, value in payload.items() if name != "toolResults"})
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_BOOKING_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        window = payload.get("approvalWindowHours", DEFAULT_WINDOW_HOURS)
        if isinstance(window, bool) or not isinstance(window, int) or not 1 <= window <= 720:
            raise SkillInputDenied("DMA_BOOKING_WINDOW_INVALID")
        clean["approvalWindowHours"] = window
        channel = payload.get("channel", "facebook")
        if channel not in CHANNELS:
            raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
        clean["channel"] = channel
        return clean

    return validate


def _model_fields(info: dict[str, str]) -> dict[str, str]:
    return {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}


def _no_texts(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    return {}


def _no_finalize(payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    raise AssertionError("this operation has no second step")


def _services(res: Results) -> list[dict[str, Any]]:
    context = res.get("context")
    return [entry for entry in entries(context, "facts") + entries(context, "approved_offers") if entry.get("key") == "service"]


def _number(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def _stated(entry: Mapping[str, Any] | None) -> bool:
    """The owner said her own account exists or KYC is done; the value itself is never read or kept."""
    if entry is None:
        return False
    value = entry.get("value")
    if isinstance(value, bool):
        return value
    return not (isinstance(value, str) and value.strip().lower() in NOT_STATED)


# ------------------------------------------------------------------------------------------------ BUILD_SERVICE_CATALOGUE
def _plan_catalogue(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    request = _no_payment_args(request)
    requests = [
        context_request(request, ["profile", "facts", "approved_offers"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=BUILD_SERVICE_CATALOGUE"),
    ]
    return requests, tool_ids(requests)


def _standing_unknown() -> list[dict[str, Any]]:
    return [item("nei.payment_account"), item("nei.funnel_drop_offs")]


def _assemble_catalogue(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "SERVICE_CATALOGUE_PROPOSALS"
    known = fact_keys(res.get("context"))
    services = _services(res)
    if not services:
        return gate_result(kind, "services_missing", item("ask.service_list"), known)
    wording: dict[str, str] = {}
    parsed = model_json(res.get("model"))
    if credit_decision(res.get("credit")) == "PROCEED" and parsed is not None and isinstance(parsed.get("entries"), list):
        owned, rules = owner_numbers(services), brand_rules(res.get("context"))
        for raw in parsed["entries"][:30]:
            text = clean_text(raw.get("wording"), 160) if isinstance(raw, Mapping) else None
            sid = raw.get("serviceId") if isinstance(raw, Mapping) else None
            if (
                text
                and isinstance(sid, str)
                and not screen_text([text], language=payload["language"], raw_language=None, rules=rules, owned=owned)
            ):
                wording[sid] = text
    labels: list[dict[str, Any]] = []
    missing: list[dict[str, str]] = []
    stale: list[str] = []
    refs: list[str] = []
    window = payload["approvalWindowHours"]
    for entry in services:
        evidence, price, name = evidence_of(entry), _number(entry.get("price")), clean_text(entry.get("value"), 120)
        if evidence is None or name is None:
            missing.append({"serviceId": str(entry["id"]), "field": "evidence"})
            continue
        if price is None or price < 0:
            missing.append({"serviceId": str(entry["id"]), "field": "price"})
            continue
        reconfirm = not price_stands(evidence["observedAt"], payload.get("asOf"), window)
        if reconfirm:
            stale.append(str(entry["id"]))
        duration = _number(entry.get("duration"))
        refs.append(evidence["id"])
        labels.append(
            {
                "proposalKey": _key("catalogue", str(entry["id"]), str(price)),
                "kind": "PROFILE_LABEL",
                "title": wording.get(str(entry["id"]), name),
                "body": name,
                "payload": {
                    "type": "CATALOGUE_ENTRY_LABEL",
                    "serviceId": str(entry["id"]),
                    "service": name,
                    "price": price,
                    **({"duration": duration} if duration is not None else {}),
                    "provenance": evidence["provenance"],
                    "observedAt": evidence["observedAt"],
                    "evidenceRefs": [evidence["id"]],
                    "needsReconfirmation": reconfirm,
                    "approvalWindowHours": window,
                    "limitations": ["nothing_published"],
                },
            }
        )
    proposals: list[dict[str, Any]] = list(labels)
    if missing:
        proposals.append(
            finding_proposal(
                "BOOKING_FINDING", "Missing catalogue facts", "Some services lack a price or evidence.", "MISSING", "catalogue",
                missing=missing, limitations=["owner_facts_missing"],
            )
        )  # fmt: skip
    ask = None
    if missing:
        ask = ask_unless_known(known, "service_price", {"serviceId": missing[0]["serviceId"]})
    elif stale:
        ask = ask_unless_known(known, "reconfirm_price", {"serviceId": stale[0]})
    unknown = _standing_unknown()
    if missing:
        unknown.append(item("nei.prices_not_given", {"count": len(missing)}))
    if stale:
        unknown.append(item("price.reconfirm", {"count": len(stale)}))
    message = checked_message(
        known,
        observed=[item("catalogue.services_read", {"count": len(labels)}, refs[:6])] if labels else [],
        unknown=unknown,
        ask=ask,
        next_step=item("catalogue.reconfirm") if stale else item("catalogue.confirm"),
        options=[item("option.confirm"), item("option.edit"), item("option.skip")],
        evidence_refs=refs,
    )
    limits = ["payment_account_unseen", "funnel_unobserved", "nothing_published"]
    return result_body(kind, "PARTIAL" if missing or stale else "COMPLETE", proposals, limits, message)


# ------------------------------------------------------------------------------------------------ PLAN_BOOKING_FLOW
def _plan_flow(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    request = _no_payment_args(request)
    requests = [
        context_request(request, ["profile", "facts", "approved_offers"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=PLAN_BOOKING_FLOW"),
    ]
    return requests, tool_ids(requests)


def _deposits(raw: Any, facts: list[dict[str, Any]], owned: set[float]) -> tuple[list[dict[str, Any]], list[str]]:
    """Deposit options are references to the owner's own deposit facts; the model never states a figure."""
    options: list[dict[str, Any]] = []
    withheld: list[str] = []
    by_id = {str(entry["id"]): entry for entry in facts if str(entry.get("key", "")).startswith("deposit")}
    for entry in raw[:4] if isinstance(raw, list) else []:
        ref = entry.get("valueRef") if isinstance(entry, Mapping) else None
        if isinstance(entry, Mapping) and entry.get("kind") == "NONE":
            options.append({"ref": None, "value": None, "unit": None})
            continue
        fact = by_id.get(ref) if isinstance(ref, str) else None
        number = _number(fact.get("value")) if fact else None
        if fact is None or number is None or number not in owned:
            withheld.append("figure_not_owner")
            continue
        options.append({"ref": str(fact["id"]), "value": number, "unit": str(fact.get("unit", "amount"))[:20]})
    return options, withheld


def _assemble_flow(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "BOOKING_FLOW_PROPOSALS"
    context = res.get("context")
    known = fact_keys(context)
    account, kyc = first_fact(context, "payment_account"), first_fact(context, "kyc_status")
    if not _stated(account):
        return gate_result(kind, "payment_account_missing", item("ask.payment_account_ready"), known)
    if not _stated(kyc):
        return gate_result(kind, "kyc_missing", item("ask.kyc_status"), known)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    facts = [
        entry
        for entry in entries(context, "facts") + entries(context, "approved_offers")
        if entry.get("key") not in {"payment_account", "kyc_status"}
    ]
    index = build_index(res, ("profile", "facts", "approved_offers"))
    owned, info = owner_numbers(facts), model_info(res.get("model"))
    withheld: list[dict[str, str]] = []
    steps_raw = parsed.get("steps")
    raw_steps = steps_raw if isinstance(steps_raw, list) else []
    steps = list(
        dict.fromkeys(str(step.get("step")) for step in raw_steps if isinstance(step, Mapping) and step.get("step") in STEP_CODES)
    )
    takes = first_fact(context, "takes_deposits")
    options, bad = _deposits(parsed.get("depositOptions"), facts, owned) if _stated(takes) or takes is None else ([], [])
    withheld.extend({"code": code} for code in bad)
    summary = clean_text(parsed.get("summary"), 300) if parsed.get("summary") is not None else None
    if summary is not None:
        code = screen_text([summary], language=payload["language"], raw_language=None, rules=brand_rules(context), owned=owned)
        if _TAX.search(summary):
            code = "tax_text_refused"
        elif _MONEY.search(summary):
            code = "money_handling_refused"
        elif claim_hit(summary):
            code = "claim_banned"
        if code:
            withheld.append({"code": code})
            summary = None
    evidence = cite(index, parsed.get("evidenceIds"))
    refund = first_fact(context, "refund_terms")
    refund_text = clean_text(refund.get("value"), 300) if refund else None
    terms: Any = {"ref": str(refund["id"]), "text": refund_text} if refund and refund_text else "asked"
    baseline = ledger_ready(res.get("ledger"))
    prediction, why = prediction_for(
        parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, "PLAN_BOOKING_FLOW", baseline, "flow"
    )
    if why == "prediction_refused":
        withheld.append({"code": why})
    if not steps or evidence is None:
        withheld.append({"code": "flow_incomplete" if not steps else "evidence_missing"})
        return _flow_without(kind, known, withheld, [])
    flow = finding_proposal(
        "BOOKING_FLOW", "Booking flow plan", summary or "Booking flow steps drafted from the owner's facts.", "FLOW", "flow", *steps,
        steps=steps, depositOptions=options, refundTerms=terms, summary=summary, evidence=evidence,
        limitations=["nothing_live", "counsel_not_reviewed", "payment_account_unseen"], moneyStays="OWNER_ACCOUNT", live=False,
        executorNeeded=executor_needed("payment.link.create", E4_PACK), policyVerdict=None, heldForOwner=False,
        **COUNSEL_NOT_REVIEWED, **_model_fields(info),
    )  # fmt: skip
    pending = {
        "flow": flow,
        "prediction": prediction,
        "why": why,
        "withheld": withheld,
        "known": sorted(known),
        "terms": terms == "asked",
        "deposits": bool(options),
        "refs": [entry["id"] for entry in evidence],
        "hasSummary": summary is not None,
    }
    return {PENDING: pending}


def _flow_without(kind: str, known: set[str], withheld: list[dict[str, str]], limits: list[str]) -> dict[str, Any]:
    message = checked_message(
        known,
        unknown=[item("nei.flow_withheld"), *_standing_unknown()],
        ask=ask_unless_known(known, "takes_deposits"),
        next_step=item("flow.add_evidence"),
    )
    return result_body(kind, "PARTIAL", [], limits, message, withheld)


def _texts_flow(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    summary = pending["flow"]["payload"].get("summary")
    return {payload["channel"]: summary} if summary else {}


def _finalize_flow(payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    kind, flow, withheld = "BOOKING_FLOW_PROPOSALS", pending["flow"], list(pending["withheld"])
    limits = ["nothing_live", "counsel_not_reviewed", "payment_account_unseen", "funnel_unobserved"]
    unknown = [item("limit.nothing_live"), item("limit.counsel_not_reviewed"), *_standing_unknown()]
    if pending["hasSummary"]:
        verdict = policy_state(checked.get(payload["channel"]))
        if verdict == "FAIL":
            withheld.append({"code": "policy_failed"})
            flow["payload"]["summary"], flow["body"] = None, "Booking flow steps drafted from the owner's facts."
        elif verdict == "NOT_ENABLED":
            limits.append("claims_unchecked")
            unknown.insert(0, item("limit.claims_unchecked"))
        else:
            flow["payload"]["policyVerdict"] = verdict
            flow["payload"]["heldForOwner"] = verdict == "HOLD_FOR_OWNER"
    if pending["terms"]:
        unknown.append(item("nei.refund_terms"))
    if pending["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": pending["why"]}))
        limits.append("prediction_nei")
    known = set(pending["known"])
    ask = ask_unless_known(known, "takes_deposits") or (
        ask_unless_known(known, "refund_terms") if pending["terms"] and pending["deposits"] else None
    )
    refs = pending["refs"]
    message = checked_message(
        known,
        observed=[
            item("flow.drafted", {"steps": len(flow["payload"]["steps"])}, refs[:3]),
            item("money.stays_with_owner", {}, refs[:3]),
        ],
        unknown=unknown[:8],
        ask=ask,
        next_step=item("flow.review_nothing_live"),
        options=[item("option.approve"), item("option.edit"), item("option.later")],
        evidence_refs=refs,
    )
    proposals = [*([pending["prediction"]] if pending["prediction"] else []), flow]
    return result_body(kind, "PARTIAL" if withheld else "COMPLETE", proposals, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ REVIEW_BOOKING_FUNNEL
def _plan_funnel(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    request = _no_payment_args(request)
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_BOOKING_FUNNEL"),
    ]
    return requests, tool_ids(requests)


def _assemble_funnel(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    return review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind="BOOKING_FUNNEL_REVIEW",
        finding_type="BOOKING_FINDING",
        known=fact_keys(res.get("context")),
        ask_key="bookings_this_week",
        nei=["nei.funnel_drop_offs", "nei.payment_account"],
    )


_CATALOGUE, _CATALOGUE_STEPS = stepped_checked(
    "BUILD_SERVICE_CATALOGUE", _validate("BUILD_SERVICE_CATALOGUE"), _plan_catalogue, _assemble_catalogue, _no_texts, _no_finalize
)
_FLOW, _FLOW_STEPS = stepped_checked(
    "PLAN_BOOKING_FLOW", _validate("PLAN_BOOKING_FLOW"), _plan_flow, _assemble_flow, _texts_flow, _finalize_flow
)
_FUNNEL, _FUNNEL_STEPS = stepped_checked(
    "REVIEW_BOOKING_FUNNEL", _validate("REVIEW_BOOKING_FUNNEL"), _plan_funnel, _assemble_funnel, _no_texts, _no_finalize
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "BUILD_SERVICE_CATALOGUE"): _CATALOGUE,
    (SKILL_ID, "PLAN_BOOKING_FLOW"): _FLOW,
    (SKILL_ID, "REVIEW_BOOKING_FUNNEL"): _FUNNEL,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "BUILD_SERVICE_CATALOGUE"): _CATALOGUE_STEPS,
    (SKILL_ID, "PLAN_BOOKING_FLOW"): _FLOW_STEPS,
    (SKILL_ID, "REVIEW_BOOKING_FUNNEL"): _FUNNEL_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "BUILD_SERVICE_CATALOGUE"): {"PROFILE_LABEL": "CATALOGUE_ENTRY_LABEL", "FINDING": "BOOKING_FINDING"},
    (SKILL_ID, "PLAN_BOOKING_FLOW"): {"FINDING": "BOOKING_FLOW", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "REVIEW_BOOKING_FUNNEL"): {"FINDING": "BOOKING_FINDING", "LESSON": "LEDGER_LESSON"},
}

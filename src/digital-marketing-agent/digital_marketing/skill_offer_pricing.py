"""Skill OFR, offer and pricing advisor: three offers, the terms of the chosen one, and the results read-back. Every figure is the owner's."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §6 Skill OFR (SK-OFR-R001 to SK-OFR-R015)
# Implements: work-contracts/WC-214-first-release-skills.md WC214-R104 to WC214-R118
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from typing import Any

from .operation import _key
from .economics_envelope import build_envelope
from .owner_message import item, owner_message
from .skill_support_d import make_proposal
from .skill_wave3_common import (
    MONTH,
    Results,
    calendar_entries,
    cite,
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
    finish_review,
    has_banned_claim,
    is_number,
    ledger_group,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    month_bounds,
    not_ready,
    payload_language,
    pinned_layers,
    policy_request,
    policy_state,
    prediction_proposal,
    range_of,
    refuse_observations,
    result_body,
    safe_date,
    stepped,
)
from .skills import SkillInputDenied

SKILL_ID = "OFFER_AND_PRICING_ADVISOR"
ENVELOPE = "BUILD_ECONOMICS_ENVELOPE"
L4_LAYER = "skill_offer_advisor@1"
OFFER_OPTIONS = 3
HORIZON_DAYS = 28
METRICS = ("enquiries_per_offer", "offer_conversion_rate")
# The offer class is 24 hours until the Founder names a window (WG3-12): an old yes does not stand when prices change.
APPROVAL_CLASS = "WINDOW_24H"
APPROVAL_WINDOW_HOURS = 24
OWNER_FIGURE_KEYS = frozenset({"service", "price", "margin_floor", "offer_limit", "approved_discount"})
UNREAD = ["competitor_prices_unread", "demand_unread", "capacity_unchecked"]
_KEEP = ("calendar", "channel", "toolResults", "termsDraft", "supersedes")
_FIGURE = re.compile(r"(\d+(?:\.\d+)?)\s*%|(?:₹|\brs\.?|\binr)\s*(\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)
_DISCOUNT = re.compile(r"%\s*off\b|\bdiscount|\bsave\b|\bcheaper\b", re.IGNORECASE)
_WAS_NOW = re.compile(r"\bwas\b[^.]{0,40}\bnow\b|\boriginally\b|\bnormally\b[^.]{0,30}\bnow\b", re.IGNORECASE)
_LIMITED = re.compile(
    r"\blimited\b|\btoday only\b|\blast chance\b|\bhurry\b|\bwhile (?:stocks|supplies) last\b|\bonly \d+ (?:left|spots|seats|slots)\b",
    re.IGNORECASE,
)
_COMPETITOR_PRICE = re.compile(
    r"\b(?:competitors?|others?|rivals?)\b[^.]{0,40}\b(?:charge[sd]?|prices?|costs?|₹|rs)\b", re.IGNORECASE
)
_TOOL_NAMES = {
    "context.read": "context",
    "ledger.read": "ledger",
    "credit.estimate": "credit",
    "llm.complete": "model",
    "policy.check": "policy",
}


def approval_stands(approved_at: datetime, at: datetime, window_hours: int = APPROVAL_WINDOW_HOURS) -> bool:
    """An approval stands only inside its window; an older yes does not stand and a changed offer needs a new one."""
    if approved_at.tzinfo is None or at.tzinfo is None:
        return False
    return timedelta(0) <= at - approved_at <= timedelta(hours=window_hours)


def _number(value: Any) -> float | None:
    if is_number(value):
        return float(value)
    if isinstance(value, str) and re.fullmatch(r"\d+(?:\.\d+)?", value.strip()):
        return float(value)
    return None


def _owner_turn(raw: Any) -> dict[str, float]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping) or not set(raw) <= {"limit", "marginFloor", "discount"}:
        raise SkillInputDenied("DMA_OFFER_OWNER_TURN_INVALID")
    turn: dict[str, float] = {}
    for name, value in raw.items():
        number = _number(value) if is_number(value) else None
        if number is None or number < 0:
            raise SkillInputDenied("DMA_OFFER_OWNER_TURN_INVALID")
        turn[name] = number
    return turn


def _chosen_offer(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise SkillInputDenied("DMA_OFFER_CHOICE_REQUIRED")
    key, title = clean_text(raw.get("key"), 120), clean_text(raw.get("title"), 160)
    if key is None or title is None:
        raise SkillInputDenied("DMA_OFFER_CHOICE_REQUIRED")
    offer: dict[str, Any] = {"key": key, "title": title}
    for name in ("audience", "give"):
        if clean_text(raw.get(name), 200):
            offer[name] = raw[name]
    for name in ("discountValue", "limit"):
        if raw.get(name) is not None:
            if not is_number(raw[name]):
                raise SkillInputDenied("DMA_OFFER_CHOICE_REQUIRED")
            offer[name] = raw[name]
    price = raw.get("priceRef")
    if isinstance(price, Mapping) and isinstance(price.get("ref"), str) and is_number(price.get("value")):
        offer["priceRef"] = {"ref": price["ref"], "value": price["value"]}
    return offer


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        refuse_observations(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_OFFER_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["ownerTurn"] = _owner_turn(payload.get("ownerTurn"))
        month = payload.get("month")
        if operation == "PROPOSE_OFFERS" and not (isinstance(month, str) and MONTH.fullmatch(month)):
            raise SkillInputDenied("DMA_PLAN_MONTH_INVALID")
        if isinstance(month, str) and MONTH.fullmatch(month):
            clean["month"] = month
        if operation == "DRAFT_OFFER_TERMS":
            clean["offer"] = _chosen_offer(payload.get("offer"))
            if "supersedes" in clean and clean_text(clean["supersedes"], 64) is None:
                raise SkillInputDenied("DMA_OFFER_CHOICE_REQUIRED")
        if "termsDraft" in clean and clean_text(clean["termsDraft"], 1000) is None:
            raise SkillInputDenied("DMA_OFFER_TERMS_INVALID")
        if operation == ENVELOPE:
            fee = payload.get("hireFee")
            if fee is not None and not (is_number(fee) and fee >= 0):
                raise SkillInputDenied("DMA_ENVELOPE_FEE_INVALID")
            clean["hireFee"] = fee
        return clean

    return validate


def _ids(requests: list[dict[str, Any]]) -> dict[str, str]:
    return {_TOOL_NAMES[request["tool"]]: request["id"] for request in requests}


def _plan_offers(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["facts", "approved_offers", "profile", "goals"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", f"operation=PROPOSE_OFFERS; month={payload['month']}; offers={OFFER_OPTIONS}"),
    ]
    return requests, _ids(requests)


def _plan_terms(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    offer = payload["offer"]
    checked = payload.get("termsDraft") or f"{offer['title']} {offer.get('give', '')}".strip()
    requests = [
        context_request(request, ["facts", "approved_offers", "profile", "goals"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", f"operation=DRAFT_OFFER_TERMS; offer={offer['key']}"),
        policy_request(request, payload, "OFFER_TERMS", checked),
    ]
    return requests, _ids(requests)


def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_OFFER_RESULTS"),
    ]
    return requests, _ids(requests)


def _owner_figures(payload: dict[str, Any], res: Results) -> tuple[set[float], float | None]:
    """Every number the owner gave: facts under the owner-figure keys, approved offers and the owner's turn. Returns them
    with the highest discount on the owner's approved list."""
    context = res.get("context")
    owned: set[float] = set()
    discounts: set[float] = set()
    sources = [e for e in entries(context, "facts") if e.get("key") in OWNER_FIGURE_KEYS] + entries(context, "approved_offers")
    for entry in sources:
        for name in ("value", "price", "limit", "discount", "maxDiscount", "marginFloor"):
            number = _number(entry.get(name))
            if number is not None:
                owned.add(number)
        for name in ("discount", "maxDiscount"):
            number = _number(entry.get(name))
            if number is not None:
                discounts.add(number)
        if entry.get("key") == "approved_discount" and _number(entry.get("value")) is not None:
            discounts.add(float(_number(entry["value"]) or 0))
    owned.update(payload["ownerTurn"].values())
    if "discount" in payload["ownerTurn"]:
        discounts.add(payload["ownerTurn"]["discount"])
    offer = payload.get("offer", {})
    # The owner's pick counts as the owner's figure, but only the approved list and the owner's turn set the discount ceiling.
    for name in ("discountValue", "limit"):
        if is_number(offer.get(name)):
            owned.add(float(offer[name]))
    if isinstance(offer.get("priceRef"), Mapping):
        owned.add(float(offer["priceRef"]["value"]))
    return owned, max(discounts) if discounts else None


def _text_figures(*texts: str) -> list[float]:
    found: list[float] = []
    for text in texts:
        for match in _FIGURE.finditer(text):
            found.append(float((match.group(1) or match.group(2)).replace(",", "")))
    return found


def _claims(texts: list[str], has_discount: bool) -> list[str]:
    joined = " ".join(texts)
    claims = []
    if has_discount or _DISCOUNT.search(joined):
        claims.append("DISCOUNT")
    if _WAS_NOW.search(joined):
        claims.append("WAS_NOW")
    if _LIMITED.search(joined):
        claims.append("LIMITED_OFFER")
    return claims


def _screen_texts(
    texts: list[str], raw: Mapping[str, Any], index: dict[str, dict[str, str]], owned: set[float], language: str
) -> str:
    """The shared checks on offer or terms wording: language, banned claims, competitor prices, and figures the owner never gave."""
    if raw.get("language", language) != language:
        return "language_mismatch"
    if has_banned_claim(*texts):
        return "claim_banned"
    if any(_COMPETITOR_PRICE.search(text) for text in texts) and cite(index, raw.get("competitorSourceIds")) is None:
        return "competitor_price_unsourced"
    if any(figure not in owned for figure in _text_figures(*texts)):
        return "figure_not_owner"
    return ""


def _index(payload: dict[str, Any], res: Results) -> dict[str, dict[str, str]]:
    context = res.get("context")
    groups = [entries(context, kind) for kind in ("facts", "approved_offers", "profile", "goals")]
    return evidence_index(
        *groups, calendar_entries(payload), ledger_group(res.get("ledger"), "results"), ledger_group(res.get("ledger"), "lessons")
    )


def _finish_offers(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "OFFER_PROPOSALS"
    facts = entries(res.get("context"), "facts")
    services = [entry for entry in facts if entry.get("key") == "service"]
    if not services:
        return not_ready(kind, "services_missing", "ask.service_list")
    if not all(_number(entry.get("price")) is not None for entry in services):
        return not_ready(kind, "prices_missing", "ask.service_prices")
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    index, info = _index(payload, res), model_info(res.get("model"))
    owned, top_discount = _owner_figures(payload, res)
    priced = {str(entry["id"]): float(_number(entry["price"]) or 0) for entry in services}
    for entry in entries(res.get("context"), "approved_offers"):
        if _number(entry.get("price")) is not None:
            priced[str(entry["id"])] = float(_number(entry["price"]) or 0)
    floor_ref = next((str(entry["id"]) for entry in facts if entry.get("key") == "margin_floor"), None)
    first, last = month_bounds(payload["month"])
    chosen: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw_offers = parsed.get("offers")
    for raw in raw_offers[:6] if isinstance(raw_offers, list) else []:
        built, code = _offer(raw, payload, index, owned, top_discount, priced, floor_ref, (first, last))
        if built is None:
            withheld.append({"code": code})
        elif any(built["title"] == other["title"] for other in chosen):
            withheld.append({"code": "option_repeated"})
        elif len(chosen) < OFFER_OPTIONS:
            chosen.append(built)
    alternatives = _key("alternatives", payload["month"], *sorted(entry["title"] for entry in chosen))
    proposals = []
    for built in chosen:
        built["payload"]["alternativesKey"] = alternatives
        built["payload"].update(
            {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}
        )
        proposals.append(built)
    offers = list(proposals)
    if len(offers) < OFFER_OPTIONS:
        proposals.append(
            finding_proposal(
                "OFFER_FINDING", "Thin evidence", "Fewer than three offers had evidence and owner figures to stand on.", "THIN_EVIDENCE",
                payload["month"], limitations=["thin_evidence"], modelUsed=info["modelUsed"],
            )
        )  # fmt: skip
    unknown = [item("nei.competitor_prices"), item("nei.demand"), item("limit.capacity_unchecked")]
    if any(entry["payload"]["expectedRange"] is None for entry in offers):
        unknown.append(item("nei.expected_range"))
    if any(entry["payload"]["claims"] for entry in offers):
        unknown.append(item("limit.counsel_not_reviewed"))
    if not ledger_ready(res.get("ledger")):
        unknown.append(item("nei.not_enough_data"))
    message = owner_message(
        observed=[item("offers.options_ready", {"count": len(offers)})] if offers else [],
        unknown=unknown,
        next_step=item("offers.pick_and_set_limit") if offers else None,
        options=[item("offer.option", {"key": entry["proposalKey"]}) for entry in offers],
        evidence_refs=[ref["id"] for entry in offers for ref in entry["payload"]["evidence"]],
    )
    limitations = [*UNREAD, *(["counsel_not_reviewed"] if any(e["payload"]["claims"] for e in offers) else [])]
    return result_body(kind, "COMPLETE" if len(offers) == OFFER_OPTIONS else "PARTIAL", proposals, limitations, message, withheld)


def _offer(
    raw: Any,
    payload: dict[str, Any],
    index: dict[str, dict[str, str]],
    owned: set[float],
    top_discount: float | None,
    priced: dict[str, float],
    floor_ref: str | None,
    period: tuple[date, date],
) -> tuple[dict[str, Any] | None, str]:
    """One offer: structure from the model, every figure from the owner, evidence it cites; otherwise it is not emitted."""
    if not isinstance(raw, Mapping):
        return None, "option_invalid"
    title, give, audience = (
        clean_text(raw.get("title"), 160),
        clean_text(raw.get("give"), 200),
        clean_text(raw.get("audience"), 160),
    )
    why, draft = clean_text(raw.get("whyNow"), 300), raw.get("termsDraft")
    if title is None or give is None or audience is None or why is None or (draft is not None and clean_text(draft, 600) is None):
        return None, "option_invalid"
    evidence = cite(index, raw.get("evidenceIds"))
    if evidence is None:
        return None, "evidence_missing"
    texts = [title, give, audience, why, *([draft] if isinstance(draft, str) else [])]
    code = _screen_texts(texts, raw, index, owned, payload["language"])
    if code:
        return None, code
    fields: dict[str, Any] = {}
    if raw.get("priceRef") is not None:
        ref = raw["priceRef"]
        if not isinstance(ref, str) or ref not in priced:
            return None, "figure_not_owner"
        fields["priceRef"] = {"ref": ref, "value": priced[ref]}
    discount = raw.get("discountValue")
    if discount is not None:
        if not is_number(discount) or float(discount) not in owned:
            return None, "figure_not_owner"
        fields["discountValue"] = discount
    limit = raw.get("limit", payload["ownerTurn"].get("limit"))
    if limit is not None:
        if not is_number(limit) or float(limit) not in owned:
            return None, "figure_not_owner"
        fields["limit"] = limit
    if floor_ref is not None:
        fields["marginFloorRef"] = floor_ref
    missing = [name for name in ("priceRef", "limit", "marginFloorRef") if name not in fields]
    claims = _claims(texts, discount is not None)
    beyond = discount is not None and (top_discount is None or float(discount) > top_discount)
    expected = range_of(raw.get("expectedDemand"), index)
    start, end = safe_date(raw.get("startDate"), period[0]), safe_date(raw.get("endDate"), period[1])
    if start is None or end is None or start > end:
        return None, "option_invalid"
    return {
        "proposalKey": _key("offer", title, give, audience, str(fields.get("discountValue", "")), str(fields.get("limit", ""))),
        "kind": "OFFER",
        "title": title,
        "body": why,
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "sourceRef": evidence[0]["id"],
        "reason": why,
        "payload": {
            "type": "OFFER_STRUCTURE",
            "audience": audience,
            "give": give,
            "termsDraft": draft,
            **fields,
            "evidence": evidence,
            "expectedRange": expected,
            "limitations": [*UNREAD[:2], *([] if expected else ["range_nei"])],
            "needsInput": missing,
            "claims": claims,
            "heldForOwner": bool(claims) or beyond,
            "counselStatus": "NOT_REVIEWED" if claims else None,
            "counselDefault": "STRICT" if claims else None,
            "approvalClass": APPROVAL_CLASS,
            "approvalWindowHours": APPROVAL_WINDOW_HOURS,
        },
    }, ""


def _needs_input(kind: str, reason: str, question: str) -> dict[str, Any]:
    message = owner_message(unknown=[item("needs_input.reason", {"reason": reason})], ask=item(question))
    return result_body(kind, "NEEDS_INPUT", [], [reason], message)


def _finish_terms(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "OFFER_TERMS_PROPOSALS"
    offer, turn = payload["offer"], payload["ownerTurn"]
    facts = entries(res.get("context"), "facts")
    fact_number = {
        str(entry["key"]): (_number(entry.get("value")), str(entry["id"])) for entry in facts if isinstance(entry.get("key"), str)
    }
    limit = turn.get("limit", fact_number.get("offer_limit", (None, ""))[0])
    floor = turn.get("marginFloor", fact_number.get("margin_floor", (None, ""))[0])
    if limit is None:
        return _needs_input(kind, "limit_missing", "ask.offer_limit")
    if floor is None:
        return _needs_input(kind, "floor_missing", "ask.margin_floor")
    floor_ref = "owner_turn" if "marginFloor" in turn else fact_number["margin_floor"][1]
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    index, info = _index(payload, res), model_info(res.get("model"))
    owned, top_discount = _owner_figures(payload, res)
    owned.update({float(limit), float(floor)})
    withheld: list[dict[str, str]] = []
    raw_terms = parsed.get("terms")
    parts = {
        name: clean_text(raw_terms.get(name), 240) if isinstance(raw_terms, Mapping) else None
        for name in ("who", "what", "until", "limit")
    }
    evidence = cite(index, parsed.get("evidenceIds"))
    policy = policy_state(res.get("policy"))
    texts = [text for text in parts.values() if text]
    raw_discount = raw_terms.get("discountValue") if isinstance(raw_terms, Mapping) else None
    discount = raw_discount if raw_discount is not None else offer.get("discountValue")
    code = ""
    if not isinstance(raw_terms, Mapping) or not all(parts.values()):
        code = "terms_incomplete"
    elif evidence is None:
        code = "evidence_missing"
    elif policy == "FAIL":
        code = "policy_failed"
    elif discount is not None and (not is_number(discount) or float(discount) not in owned):
        code = "figure_not_owner"
    else:
        code = _screen_texts(texts, raw_terms, index, owned, payload["language"])
    if code or evidence is None or not isinstance(raw_terms, Mapping):
        withheld.append({"code": code or "terms_incomplete"})
        message = owner_message(unknown=[item("nei.terms_withheld", {"code": code or "terms_incomplete"})])
        return result_body(kind, "PARTIAL", [], [code or "terms_incomplete"], message, withheld)
    claims = _claims(texts, discount is not None)
    beyond = discount is not None and (top_discount is None or float(discount) > top_discount)
    held = bool(claims) or beyond or policy == "HOLD_FOR_OWNER"
    hold_reason = "beyond_list" if beyond else ("policy" if policy == "HOLD_FOR_OWNER" else ("claim" if claims else None))
    supersedes = payload.get("supersedes")
    terms = {
        "proposalKey": _key("terms", offer["key"], str(supersedes or ""), *texts, str(limit), str(floor), str(discount)),
        "kind": "OFFER",
        "title": offer["title"][:160],
        "body": parts["what"],
        "sourceRef": evidence[0]["id"],
        "reason": parts["who"],
        "payload": {
            "type": "OFFER_STRUCTURE",
            "offerKey": offer["key"],
            "terms": [{"part": name, "text": text} for name, text in parts.items()],
            "limit": limit,
            "marginFloorRef": floor_ref,
            **({"discountValue": discount} if discount is not None else {}),
            "evidence": evidence,
            "limitations": ["capacity_unchecked", *([] if policy != "NOT_ENABLED" else ["claims_unchecked"])],
            "policyVerdict": None if policy == "NOT_ENABLED" else policy,
            "ready": not held,
            "heldForOwner": held,
            "holdReason": hold_reason,
            "claims": claims,
            "counselStatus": "NOT_REVIEWED" if claims else None,
            "counselDefault": "STRICT" if claims else None,
            "approvalClass": APPROVAL_CLASS,
            "approvalWindowHours": APPROVAL_WINDOW_HOURS,
            "successorOf": supersedes,
            "needsNewApproval": bool(supersedes),
            "modelUsed": info["modelUsed"],
        },
    }
    prediction = prediction_proposal(parsed.get("prediction"), index, METRICS, HORIZON_DAYS, offer["key"])
    proposals = [*([prediction] if prediction else []), terms]
    unknown = [item("limit.capacity_unchecked")]
    if policy == "NOT_ENABLED":
        unknown.append(item("limit.claims_unchecked"))
    if claims:
        unknown.append(item("limit.counsel_not_reviewed"))
    if prediction is None:
        unknown.append(item("nei.prediction"))
    if held:
        unknown.append(item("hold.owner_decides", {"reason": hold_reason or "claim"}))
    message = owner_message(
        observed=[] if held else [item("terms.drafted")],
        unknown=unknown,
        next_step=item("terms.hold_review") if held else item("terms.review"),
        evidence_refs=[ref["id"] for ref in evidence],
    )
    limitations = [
        "capacity_unchecked",
        *(["claims_unchecked"] if policy == "NOT_ENABLED" else []),
        *([] if prediction else ["prediction_nei"]),
    ]
    return result_body(kind, "PARTIAL" if held else "COMPLETE", proposals, limitations, message, withheld)


def _finish_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    return finish_review(payload, res, kind="OFFER_RESULTS_REVIEW", finding_type="OFFER_FINDING", skill_id=SKILL_ID)


def _plan_envelope(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, ["facts"])]
    return requests, _ids(requests)


def _stated(facts: list[dict[str, Any]], key: str) -> tuple[float | None, str | None]:
    """The owner's stated figure under `key` (a plain number, or a typed figure with a value) and the fact it rests on; None when it is not stated."""
    for entry in facts:
        if entry.get("key") != key:
            continue
        value = entry.get("value")
        number = _number(value.get("value") if isinstance(value, Mapping) else value)
        if number is not None:
            return number, str(entry["id"])
    return None, None


def _finish_envelope(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    """The economics envelope: deterministic, no model, from figures the owner stated. The hire fee reaches it only as the customer's own expense; WAOOAW's
    commercial economics are not an input (WD-54)."""
    facts = entries(res.get("context"), "facts")
    budget, budget_ref = _stated(facts, "figure.customer_spend_cap")
    price, price_ref = _stated(facts, "price")
    cost, cost_ref = _stated(facts, "figure.variable_cost")
    baseline, baseline_ref = _stated(facts, "baseline_sales")
    evidence = [ref for ref in (budget_ref, price_ref, cost_ref, baseline_ref) if ref]
    envelope = build_envelope(budget, payload.get("hireFee"), price, cost, baseline, evidence)
    proposal = make_proposal(
        "FINDING",
        (SKILL_ID, ENVELOPE, str(payload.get("asOf", ""))),
        "Your marketing budget and what it needs to earn",
        "The hire fee is inside your budget. Figures you have not given stay unknown; nothing here is a promised return.",
        envelope,
    )
    unknown = [item("nei.not_enough_data")] if envelope["unknown"] else []
    message = owner_message(
        observed=[item("report.ready", {"rows": 1, "measured": 1 if not envelope["unknown"] else 0, "period": "envelope"})],
        unknown=unknown,
        next_step=item("report.read"),
        evidence_refs=evidence,
    )
    return result_body(
        "ECONOMICS_ENVELOPE",
        "COMPLETE" if not envelope["unknown"] else "PARTIAL",
        [proposal],
        list(envelope["limitations"]),
        message,
    )


_OFFERS, _OFFERS_STEPS = stepped("PROPOSE_OFFERS", _validate("PROPOSE_OFFERS"), _plan_offers, _finish_offers)
_ENVELOPE_OP, _ENVELOPE_STEPS = stepped(ENVELOPE, _validate(ENVELOPE), _plan_envelope, _finish_envelope)
_TERMS, _TERMS_STEPS = stepped("DRAFT_OFFER_TERMS", _validate("DRAFT_OFFER_TERMS"), _plan_terms, _finish_terms)
_REVIEW, _REVIEW_STEPS = stepped("REVIEW_OFFER_RESULTS", _validate("REVIEW_OFFER_RESULTS"), _plan_review, _finish_review)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PROPOSE_OFFERS"): _OFFERS,
    (SKILL_ID, "DRAFT_OFFER_TERMS"): _TERMS,
    (SKILL_ID, "REVIEW_OFFER_RESULTS"): _REVIEW,
    (SKILL_ID, ENVELOPE): _ENVELOPE_OP,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PROPOSE_OFFERS"): _OFFERS_STEPS,
    (SKILL_ID, "DRAFT_OFFER_TERMS"): _TERMS_STEPS,
    (SKILL_ID, "REVIEW_OFFER_RESULTS"): _REVIEW_STEPS,
    (SKILL_ID, ENVELOPE): _ENVELOPE_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PROPOSE_OFFERS"): {"OFFER": "OFFER_STRUCTURE", "FINDING": "OFFER_FINDING"},
    (SKILL_ID, "DRAFT_OFFER_TERMS"): {"OFFER": "OFFER_STRUCTURE", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "REVIEW_OFFER_RESULTS"): {"FINDING": "OFFER_FINDING", "LESSON": "LEDGER_LESSON"},
    (SKILL_ID, ENVELOPE): {"FINDING": "ECONOMICS_ENVELOPE"},
}

"""Skill 18, agency operations: the status of ONE client relationship. No skill reads across relationships (decision D-18-1)."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §6 Skill 18 (SK-18-R001 to SK-18-R007, R011 to R014)
# Implements: work-contracts/WC-214-first-release-skills.md WC214-R119 to WC214-R125, R129 to R132
# Constitutional basis: C-034, C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from .owner_message import item, owner_message
from .skill_wave3_common import (
    Results,
    clean_text,
    context_refs,
    context_request,
    credit_decision,
    credit_request,
    entries,
    evidence_index,
    evidence_of,
    finding_proposal,
    has_banned_claim,
    ledger_group,
    ledger_ready,
    ledger_request,
    model_json,
    model_request,
    not_ready,
    payload_language,
    pinned_layers,
    prediction_proposal,
    refuse_observations,
    result_body,
    stepped,
)
from .skills import SkillInputDenied

SKILL_ID = "AGENCY_OPERATIONS"
L3_LAYER = "domain_digital_marketing_agency@1"
L4_LAYER = "skill_agency_operations@1"
HORIZON_DAYS = 30
METRICS = ("delivery_score",)
# G18-2: the closed values of `accountMode` are not decided in code; the agent spec routes RESELLER to the agency path.
AGENCY_MODES = frozenset({"AGENCY", "RESELLER"})
NOT_MEASURED = "not measured"
DUE_STATES = frozenset({"APPROVED", "DELIVERED"})
_KEEP = ("toolResults",)
_LOG = logging.getLogger(__name__)
_TOOL_NAMES = {"context.read": "context", "ledger.read": "ledger", "credit.estimate": "credit", "llm.complete": "model"}


def _validate(payload: dict[str, Any]) -> dict[str, Any]:
    refuse_observations(payload)
    clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
    clean["operation"] = "BUILD_CLIENT_STATUS"
    clean["language"] = payload_language(payload)
    reference = clean_text(payload.get("relationshipRef"), 80)
    if reference is None:
        raise SkillInputDenied("DMA_AGENCY_RELATIONSHIP_REQUIRED")
    clean["relationshipRef"] = reference
    clean["promptLayers"] = pinned_layers(payload, L3_LAYER, L4_LAYER)
    clean["contextRefs"] = context_refs(payload)
    requested = payload.get("requestedRelationshipRefs", [])
    if not isinstance(requested, list) or not all(isinstance(value, str) for value in requested) or len(requested) > 50:
        raise SkillInputDenied("DMA_AGENCY_SCOPE_INVALID")
    clean["requestedRelationshipRefs"] = list(requested)
    clean["allClients"] = payload.get("allClients") is True
    clean["deliveryItems"] = _delivery_items(payload.get("deliveryItems", []))
    clean["enquiryEvents"] = _enquiry_events(payload.get("enquiryEvents", []))
    target = payload.get("replyTargetMinutes")
    if target is not None and (isinstance(target, bool) or not isinstance(target, int) or target <= 0):
        raise SkillInputDenied("DMA_AGENCY_TARGET_INVALID")
    clean["replyTargetMinutes"] = target
    return clean


def _delivery_items(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or len(raw) > 500:
        raise SkillInputDenied("DMA_AGENCY_ITEMS_INVALID")
    items = []
    for entry in raw:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("itemId"), str) or not isinstance(entry.get("state"), str):
            raise SkillInputDenied("DMA_AGENCY_ITEMS_INVALID")
        items.append({"itemId": entry["itemId"], "state": entry["state"], "dueInPeriod": entry.get("dueInPeriod") is True})
    return items


def _enquiry_events(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or len(raw) > 1000:
        raise SkillInputDenied("DMA_AGENCY_EVENTS_INVALID")
    events = []
    for entry in raw:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("enquiryId"), str):
            raise SkillInputDenied("DMA_AGENCY_EVENTS_INVALID")
        minutes = entry.get("firstReplyMinutes")
        if minutes is not None and (isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 0):
            raise SkillInputDenied("DMA_AGENCY_EVENTS_INVALID")
        events.append({"enquiryId": entry["enquiryId"], "firstReplyMinutes": minutes})
    return events


def _scope_denied(payload: dict[str, Any]) -> bool:
    """One relationship per business: a request for another relationship, or for all clients, is not served."""
    return bool(payload["allClients"]) or any(ref != payload["relationshipRef"] for ref in payload["requestedRelationshipRefs"])


def _plan(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _scope_denied(payload):
        return [], {}
    requests = [
        ledger_request(request, SKILL_ID, False),
        context_request(request, ["profile", "goals", "connections"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=BUILD_CLIENT_STATUS"),
    ]
    return requests, {_TOOL_NAMES[entry["tool"]]: entry["id"] for entry in requests}


def delivery_shares(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Per-client counts and shares computed by code from item states and platform events; never a mean across clients."""
    due = [entry for entry in payload["deliveryItems"] if entry["dueInPeriod"] and entry["state"] in DUE_STATES]
    delivered = [entry for entry in due if entry["state"] == "DELIVERED"]
    # A replayed or reordered event resolves to one logical enquiry by its id.
    enquiries = {event["enquiryId"]: event["firstReplyMinutes"] for event in payload["enquiryEvents"]}
    target = payload["replyTargetMinutes"]
    answered = [name for name, minutes in enquiries.items() if minutes is not None and target is not None and minutes <= target]
    measured_replies = bool(enquiries) and target is not None
    return {
        "delivered": len(delivered),
        "due": len(due),
        "deliveredShare": round(len(delivered) / len(due), 4) if due else NOT_MEASURED,
        "firstAnswered": len(answered),
        "enquiries": len(enquiries),
        "firstAnsweredShare": round(len(answered) / len(enquiries), 4) if measured_replies else NOT_MEASURED,
        "replyTargetMinutes": target,
    }


def _row(name: str, value: Any, entry: Mapping[str, Any] | None) -> dict[str, Any]:
    """A status row cites a context.read entry with provenance and date; an item without one reads "not measured"."""
    evidence = evidence_of(entry) if entry is not None else None
    if evidence is None or value is None or value == "":
        return {"item": name, "value": NOT_MEASURED, "provenance": None, "observedAt": None, "sourceId": None}
    return {
        "item": name,
        "value": clean_text(str(value), 120) or NOT_MEASURED,
        "provenance": evidence["provenance"],
        "observedAt": evidence["observedAt"],
        "sourceId": evidence["id"],
    }


def _rows(context: Mapping[str, Any] | None, agency_entry: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = [_row("profile", "confirmed agency profile", agency_entry)]
    for entry in entries(context, "goals")[:10]:
        rows.append(_row(f"goal.{str(entry.get('key') or entry['id'])[:48]}", entry.get("baseline"), entry))
    for entry in entries(context, "connections")[:10]:
        rows.append(
            _row(f"connection.{str(entry.get('key') or entry['id'])[:48]}", entry.get("state") or entry.get("value"), entry)
        )
    rows.append(_row("approvals_pending", None, None))
    return rows


def _finish(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "CLIENT_STATUS"
    context = res.get("context")
    if _scope_denied(payload) or (isinstance(context, Mapping) and context.get("errorCode") == "scope_denied"):
        _LOG.warning("scope_denied")
        rule = item("nei.one_relationship", {"rule": "one_relationship_per_business"})
        message = owner_message(unknown=[rule, item("nei.portfolio_view", {"owner": "platform_composed_view"})])
        return result_body(kind, "NOT_READY", [], ["scope_denied"], message)
    agency = next(
        (
            entry
            for entry in entries(context, "profile")
            if entry.get("key") == "accountMode" and entry.get("state") == "CONFIRMED" and entry.get("value") in AGENCY_MODES
        ),
        None,
    )
    if agency is None:
        return not_ready(kind, "agency_unconfirmed", "ask.account_mode")
    reference = payload["relationshipRef"]
    rows = _rows(context, agency)
    shares = delivery_shares(payload)
    ledger = {"state": "RESULTS" if ledger_ready(res.get("ledger")) else "NOT_ENOUGH_DATA"}
    index = evidence_index(
        entries(context, "profile"),
        entries(context, "goals"),
        entries(context, "connections"),
        ledger_group(res.get("ledger"), "results"),
    )
    goal_baseline = any(
        entry.get("key") == "delivery_score" and entry.get("baseline") is not None and evidence_of(entry) is not None
        for entry in entries(context, "goals")
    )
    baseline = isinstance(shares["deliveredShare"], float) or goal_baseline
    decision = credit_decision(res.get("credit"))
    parsed = model_json(res.get("model")) if decision == "PROCEED" else None
    summary = clean_text(parsed.get("summary"), 300) if parsed is not None else None
    if summary is not None and has_banned_claim(summary):
        summary = None
    prediction = (
        prediction_proposal(parsed.get("prediction"), index, METRICS, HORIZON_DAYS, reference) if parsed and baseline else None
    )
    limitations = ["portfolio_unseen", *([] if summary else ["model_unavailable"])]
    finding = finding_proposal(
        "CLIENT_STATUS_FINDING",
        "Client status",
        summary or "Status read from this client's own records.",
        "STATUS",
        reference,
        relationshipRef=reference,
        rows=rows,
        deliveryShares=shares,
        ledger=ledger,
        limitations=limitations,
    )
    proposals = [*([prediction] if prediction else []), finding]
    unmeasured = [row["item"] for row in rows if row["value"] == NOT_MEASURED]
    unknown = [item("nei.other_clients"), *(item("nei.not_measured", {"item": name}) for name in unmeasured)]
    if shares["deliveredShare"] == NOT_MEASURED or shares["firstAnsweredShare"] == NOT_MEASURED:
        unknown.append(item("nei.delivery_share"))
    if not baseline:
        unknown.append(item("nei.delivery_score_prediction"))
    if ledger["state"] == "NOT_ENOUGH_DATA":
        unknown.append(item("nei.not_enough_data"))
    message = owner_message(
        observed=[item("status.ready", {"rows": len(rows), "measured": len(rows) - len(unmeasured)})],
        unknown=unknown,
        next_step=item("status.review"),
        evidence_refs=[row["sourceId"] for row in rows if row["sourceId"]],
    )
    return result_body(kind, "COMPLETE" if summary else "PARTIAL", proposals, limitations, message)


_DIRECT, _STEPS = stepped("BUILD_CLIENT_STATUS", _validate, _plan, _finish)

# The three blocked operations (BUILD_PORTFOLIO_VIEW, ESTIMATE_CAPACITY, REVIEW_AGENCY_RHYTHM) are deliberately absent:
# D-18-2 and the unbuilt platform composed view block them, and no skill receives another relationship's data.
OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {(SKILL_ID, "BUILD_CLIENT_STATUS"): _DIRECT}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "BUILD_CLIENT_STATUS"): _STEPS
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "BUILD_CLIENT_STATUS"): {"FINDING": "CLIENT_STATUS_FINDING", "PREDICTION": "PREDICTION_RANGE"},
}

"""Skill P1, revenue attribution: BUILD_SOURCE_TABLE (which source brought which booking) and PROPOSE_SOURCE_CAPTURE (how to capture it)."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §Skill P1 (SK-P1-R001 to SK-P1-R014) and §3 (S2 to S10)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R088 to WC217-R101
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from .owner_message import item, owner_message
from .skill_support_d import (
    NOT_MEASURED,
    UNSOURCED,
    agent_stated,
    choose_tier,
    claim_text,
    contact_strings,
    count_value,
    ledger_index,
    ledger_lessons,
    make_proposal,
    own_entries,
    owner_counts,
    prediction_proposal,
    required_date,
    source_name,
    sourced_share,
    spend_by_source,
)
from .skill_wave3_common import (
    CONFIDENCE,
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
    evidence_index,
    ledger_group,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    not_ready,
    payload_language,
    pinned_layers,
    refuse_observations,
    result_body,
    stepped,
)
from .skills import SkillInputDenied

SKILL_ID = "REVENUE_ATTRIBUTION"
SKILL_VERSION = "1.0.0"
TABLE = "BUILD_SOURCE_TABLE"
CAPTURE = "PROPOSE_SOURCE_CAPTURE"
L4_LAYER = "skill_revenue_attribution@1"
HORIZON_DAYS = 7
METRICS = ("sourced_enquiry_share",)
PHASES = {TABLE: ("O", "I", "E", "S", "A", "M"), CAPTURE: ("I", "E", "S", "A")}
# Tool name -> required. Neither operation declares observe.read (no source is readable) or contact.read (no contact card
# ever reaches the skill, C-063).
TOOLS: dict[str, dict[str, bool]] = {
    TABLE: {"context.read": True, "ledger.read": True, "llm.complete": True, "credit.estimate": True},
    CAPTURE: {"context.read": True, "ledger.read": True, "llm.complete": True, "credit.estimate": True},
}
KINDS = {TABLE: "SOURCE_TABLE", CAPTURE: "SOURCE_CAPTURE_PROPOSALS"}
# What the skill cannot read today and says so (pack section 3): no inbox before step 7, no call tracking provider, no code or link producer.
NOT_OBSERVABLE = ("calls", "messages", "codes", "links")
CAPTURE_METHODS = ("QUESTION", "NUMBER", "QR", "CODE", "LINK")
# Only the question at booking needs no provider; the others need an executor and a provider that do not exist yet.
NEEDS_PROVIDER = frozenset({"NUMBER", "QR", "CODE", "LINK"})
TRACKING_KEYS = frozenset({"tracking_number", "booking_link"})
FORBIDDEN_PAYLOAD_KEYS = frozenset({"contacts", "contact", "contactId", "contactCard", "messages", "messageText", "names"})
MAXIMUM_METHODS = 3
_PERIOD = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])$|^\d{4}-W(?:0[1-9]|[1-4]\d|5[0-3])$")
_KEEP = ("toolResults", "frontier")
_TOOL_NAMES = {"context.read": "context", "ledger.read": "ledger", "credit.estimate": "credit", "llm.complete": "model"}


# ------------------------------------------------------------------------------------------------ input
def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        refuse_observations(payload)
        if FORBIDDEN_PAYLOAD_KEYS & set(payload):
            raise SkillInputDenied("DMA_SKILL_CONTACT_FORBIDDEN")
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_ATTRIBUTION_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        period = payload.get("period")
        if not isinstance(period, str) or not _PERIOD.fullmatch(period):
            raise SkillInputDenied("DMA_ATTRIBUTION_PERIOD_INVALID")
        clean["period"] = period
        clean["asOf"] = required_date(payload, "asOf", "DMA_ATTRIBUTION_DATES_INVALID").isoformat()
        relationship = clean_text(payload.get("relationshipRef"), 80)
        if relationship is None:
            raise SkillInputDenied("DMA_ATTRIBUTION_RELATIONSHIP_REQUIRED")
        clean["relationshipRef"] = relationship
        if "frontier" in payload and not isinstance(payload["frontier"], Mapping):
            raise SkillInputDenied("DMA_ATTRIBUTION_FRONTIER_INVALID")
        return clean

    return validate


def tier_for(operation: str, payload: Mapping[str, Any]) -> str:
    """The model tier of an operation. Only the ranking of capture methods is a recommendation the owner acts on; reading the
    counts, linking bookings and wording a question are never frontier work (SK-P1-R014)."""
    return choose_tier("simulate", operation == CAPTURE, payload.get("frontier"))


def _plan(
    operation: str,
) -> Callable[[dict[str, Any], Callable[..., dict[str, Any]]], tuple[list[dict[str, Any]], dict[str, str]]]:
    def plan(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
        """`ledger.read` is the first request. Only facts are read: no inbox, no contact card."""
        tier = tier_for(operation, payload)
        requests = [
            ledger_request(request, SKILL_ID, True),
            context_request(request, ["facts"]),
            credit_request(request, tier),
            model_request(request, payload, tier, f"operation={operation}; period={payload['period']}"),
        ]
        return requests, {_TOOL_NAMES[entry["tool"]]: entry["id"] for entry in requests}

    return plan


# ------------------------------------------------------------------------------------------------ the table
def _tracking(facts: list[dict[str, Any]]) -> bool:
    """The owner said she has a tracking number or a booking link. Only the fact that she has one is used, never its value."""
    return any(fact.get("key") in TRACKING_KEYS and fact.get("provenance") in {"OWNER_SAID", "SAID"} for fact in facts)


def _cost(source: str, counts: Mapping[str, Mapping[str, Mapping[str, Any]]], spend: Mapping[str, Mapping[str, Any]]) -> Any:
    """Cost per paying customer only where a `spend_used` event and the owner's paying-customer count both exist (SK-P1-R011)."""
    paying, spent = counts.get(source, {}).get("paying"), spend.get(source)
    if paying is None or spent is None or paying["value"] <= 0:
        return NOT_MEASURED
    return {
        "value": round(spent["value"] / paying["value"], 2),
        "unit": "spend units",
        "evidenceIds": [*spent["ids"], paying["id"]],
    }


def _source_rows(
    counts: Mapping[str, Mapping[str, Mapping[str, Any]]], spend: Mapping[str, Mapping[str, Any]], window: str, as_of: str
) -> list[dict[str, Any]]:
    """One row per source the owner counted, each with its provenance. Unsourced counts stay unsourced."""
    rows: list[dict[str, Any]] = []
    for source in sorted(counts):
        by = counts[source]
        cost = _cost(source, counts, spend)
        evidence = [by[name]["id"] for name in ("enquiries", "bookings", "paying") if name in by]
        if isinstance(cost, dict):
            evidence.extend(cost["evidenceIds"])
        rows.append(
            {
                "source": source,
                "enquiries": by["enquiries"]["value"] if "enquiries" in by else NOT_MEASURED,
                "bookings": by["bookings"]["value"] if "bookings" in by else NOT_MEASURED,
                "cost": cost,
                "confidence": "low" if source == UNSOURCED else "medium",
                "method": "owner_count",
                "window": next((by[name]["window"] for name in by if by[name]["window"]), window),
                "provenance": "OWNER_SAID",
                "observedAt": max(entry["observedAt"] for entry in by.values()) or as_of,
                "evidenceIds": list(dict.fromkeys(evidence)),
            }
        )
    return rows


def _links(
    parsed: Mapping[str, Any], counts: Mapping[str, Mapping[str, Mapping[str, Any]]], index: dict[str, dict[str, str]],
    window: str, as_of: str, withheld: list[dict[str, str]], forbidden: set[str],
) -> list[dict[str, Any]]:  # fmt: skip
    """A booking is linked to a source only with an evidence id or the owner's words, and never beyond the bookings that were
    unsourced. A link the evidence does not support is dropped: the booking stays unsourced (SK-P1-R003)."""
    raw_links = parsed.get("links")
    left = counts.get(UNSOURCED, {}).get("bookings", {}).get("value", 0)
    rows: list[dict[str, Any]] = []
    for raw in raw_links[:5] if isinstance(raw_links, list) else []:
        source = raw.get("source") if isinstance(raw, Mapping) else None
        evidence = cite(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        number = count_value(raw.get("count")) if isinstance(raw, Mapping) else None
        confident = isinstance(raw, Mapping) and raw.get("confidence") in CONFIDENCE
        if not (isinstance(source, str) and source_name(source) == source and source != UNSOURCED and source not in forbidden):
            withheld.append({"code": "link_unevidenced"})
        elif evidence is None or not number or number > left or not confident:
            withheld.append({"code": "link_unevidenced"})
        else:
            left -= number
            rows.append(
                {
                    "source": source,
                    "enquiries": NOT_MEASURED,
                    "bookings": number,
                    "cost": NOT_MEASURED,
                    "confidence": raw["confidence"],
                    "method": "inferred_link",
                    "window": window,
                    "provenance": "INFERRED",
                    "observedAt": max(entry["observedAt"] for entry in evidence) or as_of,
                    "evidenceIds": [entry["id"] for entry in evidence],
                }
            )
    return rows


def _next_request(counts: Mapping[str, Mapping[str, Mapping[str, Any]]]) -> str | None:
    """At most one request: the first count still missing."""
    for measure, code in (("enquiries", "weekly_counts"), ("bookings", "bookings_count"), ("paying", "paying_customers_count")):
        if not any(measure in by for by in counts.values()):
            return code
    return None


@dataclass
class _Reads:
    """What both operations read: this relationship's facts, the owner's counts, and the ids a claim may cite."""

    facts: list[dict[str, Any]]
    counts: dict[str, dict[str, dict[str, Any]]]
    index: dict[str, dict[str, str]]
    withheld: list[dict[str, str]] = field(default_factory=list)


def _gate(payload: dict[str, Any], res: Results) -> _Reads | dict[str, Any]:
    """The readiness gate: with no weekly owner input and no tracking number or link, only the weekly question is returned."""
    facts, others = own_entries(entries(res.get("context"), "facts"), payload["relationshipRef"])
    counts = owner_counts(facts)
    if not counts and not _tracking(facts):
        return not_ready(KINDS[payload["operation"]], "no_owner_input", "ask.weekly_counts")
    ledger = res.get("ledger")
    groups: dict[str, list[dict[str, Any]]] = {}
    for name in ("predictions", "results", "reconciliations", "lessons"):
        groups[name], dropped = own_entries(ledger_group(ledger, name), payload["relationshipRef"])
        others += dropped
    index = {**evidence_index(facts), **ledger_index(groups)}
    return _Reads(facts, counts, index, [{"code": "other_relationship"}] if others else [])


def _model(payload: dict[str, Any], res: Results, kind: str) -> tuple[Mapping[str, Any] | None, dict[str, Any] | None]:
    """The model's JSON when the cost is cleared and the call returned; otherwise the plain answer that says why."""
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return None, cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return None, model_unavailable(kind, res.get("model"), [])
    return parsed, None


def _prediction_and_finding(
    parsed: Mapping[str, Any], payload: dict[str, Any], index: dict[str, dict[str, str]], used: str, withheld: list[dict[str, str]],
    forbidden: set[str],
) -> list[dict[str, Any]]:  # fmt: skip
    raw = parsed.get("finding")
    if raw is None:
        return []
    title = claim_text(raw.get("title"), 160, forbidden) if isinstance(raw, Mapping) else None
    body = claim_text(raw.get("body"), 400, forbidden) if isinstance(raw, Mapping) else None
    action = claim_text(raw.get("ownerAction"), 200, forbidden) if isinstance(raw, Mapping) else None
    evidence = cite(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
    if title is None or body is None or action is None or evidence is None:
        withheld.append({"code": "evidence_missing"})
        return []
    prediction = prediction_proposal(parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, TABLE, payload["period"])
    if prediction is None:
        withheld.append({"code": "prediction_missing"})
        return []
    expected = {name: prediction["payload"][name] for name in ("low", "high", "unit", "confidence", "horizonDays")}
    body_payload = {
        "type": "SOURCE_TABLE_FINDING",
        "recommendation": body,
        "evidence": evidence,
        "ownerAction": action,
        "limitations": [],
        "expectedRange": expected,
        "predictionKey": prediction["proposalKey"],
        "modelUsed": used,
    }
    finding = make_proposal(
        "FINDING", (SKILL_ID, TABLE, payload["period"], title), title, body, body_payload, sourceRef=evidence[0]["id"]
    )
    return [prediction, finding]


def _finish_table(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = KINDS[TABLE]
    reads = _gate(payload, res)
    if isinstance(reads, dict):
        return reads
    counts, index, facts = reads.counts, reads.index, reads.facts
    withheld = reads.withheld
    window, as_of = payload["period"], payload["asOf"]
    forbidden = contact_strings(facts)
    ledger = res.get("ledger")
    ledger_ok = ledger_ready(ledger)
    share = sourced_share(counts)
    rows = _source_rows(counts, spend_by_source(facts, require_boost=False), window, as_of)
    parsed, refusal = _model(payload, res, kind)
    limitations = ["calls_unobservable", "messages_unobservable", "codes_links_unobservable"]
    proposals: list[dict[str, Any]] = []
    used = model_info(res.get("model"))["modelUsed"] if parsed is not None else "none"
    if parsed is not None:
        links = _links(parsed, counts, index, window, as_of, withheld, forbidden)
        linked = sum(link["bookings"] for link in links)
        for row in rows:
            if row["source"] == UNSOURCED and isinstance(row["bookings"], int):
                row["bookings"] = max(row["bookings"] - linked, 0)
        rows.extend(links)
        if share is None:
            withheld.append({"code": "counts_missing"})
        else:
            proposals = _prediction_and_finding(parsed, payload, index, used, withheld, forbidden)
        lessons = ledger_lessons(parsed, ledger, SKILL_ID, withheld, forbidden)
    else:
        lessons = []
        limitations.append(str(refusal["limitations"][-1]) if refusal else "model_unavailable")
    request = _next_request(counts)
    digest_payload = {
        "type": "SOURCE_TABLE_DIGEST",
        "period": window,
        "rows": rows,
        "sourcedShare": {"value": share[0], "unit": "percent", "evidenceIds": share[1]} if share else NOT_MEASURED,
        "request": request,
        "notObservable": list(NOT_OBSERVABLE),
        "improvement": {"state": "AVAILABLE" if ledger_ok else "NOT_ENOUGH_DATA"},
        "modelUsed": used,
    }
    digest = make_proposal("DIGEST", (SKILL_ID, TABLE, window), f"{window} source table", "source table", digest_payload)
    proposals = [digest, *proposals, *lessons]
    unknown = [item("nei.source_not_observable", {"source": name}) for name in NOT_OBSERVABLE]
    if not ledger_ok:
        unknown.append(item("nei.not_enough_data"))
    if share is None:
        unknown.append(item("nei.counts_missing"))
    message = owner_message(
        observed=[item("table.ready", {"rows": len(rows), "period": window})],
        unknown=unknown,
        ask=item(f"ask.{request}") if request else None,
        next_step=item("table.read"),
        evidence_refs=list(index)[:20],
    )
    if agent_stated(entries(ledger, "results")) and ledger_ok:
        limitations.append("agent_stated_excluded")
    has_finding = any(proposal["kind"] == "FINDING" for proposal in proposals)
    return result_body(kind, "COMPLETE" if has_finding else "PARTIAL", proposals, limitations, message, withheld)


# ------------------------------------------------------------------------------------------------ the capture methods
def _method_findings(
    parsed: Mapping[str, Any], payload: dict[str, Any], index: dict[str, dict[str, str]], used: str, withheld: list[dict[str, str]],
    forbidden: set[str], prediction: dict[str, Any],
) -> list[dict[str, Any]]:  # fmt: skip
    """The capture methods, ranked in the order the model gave them, each tied to the one prediction placed before them. Nothing
    is issued: a tracking number, QR or link needs a provider and an executor that do not exist yet."""
    findings: list[dict[str, Any]] = []
    raw_methods = parsed.get("methods")
    for raw in raw_methods if isinstance(raw_methods, list) else []:
        if len(findings) == MAXIMUM_METHODS:
            break
        method = raw.get("method") if isinstance(raw, Mapping) else None
        rationale = claim_text(raw.get("rationale"), 300, forbidden) if isinstance(raw, Mapping) else None
        evidence = cite(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        wording = claim_text(raw.get("wording"), 160, forbidden) if isinstance(raw, Mapping) and raw.get("wording") else None
        if method not in CAPTURE_METHODS or rationale is None or evidence is None:
            withheld.append({"code": "method_invalid"})
            continue
        if isinstance(raw, Mapping) and raw.get("wording") and wording is None:
            withheld.append({"code": "wording_refused"})
            continue
        needs_provider = method in NEEDS_PROVIDER
        body_payload = {
            "type": "SOURCE_CAPTURE",
            "method": method,
            "rank": len(findings) + 1,
            "rationale": rationale,
            "wording": wording if method == "QUESTION" else None,
            "evidence": evidence,
            "limitations": ["provider_missing"] if needs_provider else [],
            "ownerSetsUp": True,
            "canIssue": False,
            "predictionKey": prediction["proposalKey"],
            "modelUsed": used,
        }
        title = f"Capture source with {str(method).lower()}"
        findings.append(
            make_proposal(
                "FINDING",
                (SKILL_ID, CAPTURE, payload["period"], str(method)),
                title,
                rationale,
                body_payload,
                sourceRef=evidence[0]["id"],
            )
        )
    return findings


def _finish_capture(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = KINDS[CAPTURE]
    reads = _gate(payload, res)
    if isinstance(reads, dict):
        return reads
    counts, index, facts = reads.counts, reads.index, reads.facts
    withheld = reads.withheld
    forbidden = contact_strings(facts)
    parsed, refusal = _model(payload, res, kind)
    if parsed is None and refusal is not None:
        return refusal
    assert parsed is not None
    used = model_info(res.get("model"))["modelUsed"]
    limitations = ["calls_unobservable", "codes_links_unobservable"]
    frontier = payload.get("frontier")
    if isinstance(frontier, Mapping) and frontier.get("requested") is True and tier_for(CAPTURE, payload) != "frontier":
        limitations.append("frontier_declined")
    prediction = prediction_proposal(parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, CAPTURE, payload["period"])
    proposals: list[dict[str, Any]] = []
    if sourced_share(counts) is None:
        withheld.append({"code": "counts_missing"})
    elif prediction is None:
        withheld.append({"code": "prediction_missing"})
    else:
        findings = _method_findings(parsed, payload, index, used, withheld, forbidden, prediction)
        proposals = [prediction, *findings] if findings else []
    unknown = [item("nei.source_not_observable", {"source": name}) for name in ("calls", "codes", "links")]
    if not proposals:
        unknown.append(item("nei.prediction"))
    message = owner_message(
        observed=[item("capture.ready", {"count": len(proposals) - 1})] if proposals else [],
        unknown=unknown,
        next_step=item("capture.review") if proposals else None,
        evidence_refs=list(index)[:20],
    )
    return result_body(kind, "COMPLETE" if proposals else "PARTIAL", proposals, limitations, message, withheld)


_TABLE, _TABLE_STEPS = stepped(TABLE, _validate(TABLE), _plan(TABLE), _finish_table)
_CAPTURE, _CAPTURE_STEPS = stepped(CAPTURE, _validate(CAPTURE), _plan(CAPTURE), _finish_capture)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, TABLE): _TABLE,
    (SKILL_ID, CAPTURE): _CAPTURE,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, TABLE): _TABLE_STEPS,
    (SKILL_ID, CAPTURE): _CAPTURE_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, TABLE): {
        "DIGEST": "SOURCE_TABLE_DIGEST",
        "FINDING": "SOURCE_TABLE_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "LEDGER_LESSON",
    },
    (SKILL_ID, CAPTURE): {"FINDING": "SOURCE_CAPTURE", "PREDICTION": "PREDICTION_RANGE"},
}

"""Skill 9, performance analytics: BUILD_PERFORMANCE_REPORT, the weekly or monthly report of what moved, why, and what to do next."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §Skill 9 (SK-9-R001 to SK-9-R014) and §3 (S2 to S10)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R074 to WC217-R087
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .owner_message import item, owner_message
from .skill_comparison import comparison_rows
from .skill_support_b import error_of, observation, plain
from .skill_support_d import (
    NOT_AVAILABLE,
    NOT_MEASURED,
    UNSOURCED,
    agent_stated,
    build_row,
    claim_text,
    iso_date,
    ledger_index,
    ledger_lessons,
    make_proposal,
    model_row,
    own_entries,
    owner_counts,
    prediction_proposal,
    required_date,
    sourced_share,
    spend_by_source,
)
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_refs,
    context_request,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    evidence_index,
    is_number,
    ledger_group,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    not_ready,
    payload_language,
    pinned_layers,
    result_body,
    stepped,
)
from .skills import SkillInputDenied

SKILL_ID = "MARKETING_PERFORMANCE_AND_IMPROVEMENT"
SKILL_VERSION = "1.0.0"
REPORT = "BUILD_PERFORMANCE_REPORT"
L4_LAYER = "skill_performance_analytics@1"
KIND = "PERFORMANCE_REPORT"
PHASES = {REPORT: ("O", "I", "E", "S", "A", "M")}
# Tool name -> required. The report asks for exactly these five tools (SK-9-R001); BUILD_DIGEST keeps its own behaviour.
TOOLS: dict[str, dict[str, bool]] = {
    REPORT: {"context.read": True, "ledger.read": True, "observe.read": False, "llm.complete": True, "credit.estimate": True}
}
# The sources the report may request (pack C section 4, buildable now). meta.page_insights, google.business_profile and analytics
# are not selectable: asking for one is refused before any request is built.
BUILDABLE_SOURCES = {"google.place_public": "public_read", "instagram.connected_media": "connected_read"}
MAXIMUM_OBSERVATIONS = 2
HORIZONS = {"WEEKLY": 7, "MONTHLY": 28}
METRICS = ("sourced_enquiry_share",)
POOLED_KEYS = frozenset({"relationshipId", "tenantId", "customerId", "clientId"})
_PERIOD = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])$|^\d{4}-W(?:0[1-9]|[1-4]\d|5[0-3])$")
_QUESTION = re.compile(r"^[a-z_]{3,64}$")
_METRIC = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
_STABLE_ID = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_BUDGET = re.compile(r"\b(?:budget|boost|spend|ad spend)\b", re.IGNORECASE)
_KEEP = ("toolResults",)


# ------------------------------------------------------------------------------------------------ input
def _observations(raw: Any) -> list[dict[str, Any]]:
    """The reads the owner's report may use: a buildable source, a closed question and a small target. Anything else is refused."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAXIMUM_OBSERVATIONS:
        raise SkillInputDenied("DMA_REPORT_INPUT_INVALID")
    planned: list[dict[str, Any]] = []
    for entry in raw:
        if not isinstance(entry, Mapping) or entry.get("source") not in BUILDABLE_SOURCES:
            raise SkillInputDenied("DMA_REPORT_SOURCE_FORBIDDEN")
        question, target = entry.get("question"), entry.get("target")
        if not isinstance(question, str) or not _QUESTION.fullmatch(question) or not isinstance(target, dict) or len(target) > 4:
            raise SkillInputDenied("DMA_REPORT_INPUT_INVALID")
        read: dict[str, Any] = {"source": entry["source"], "target": target, "question": question}
        for optional in ("window", "freshness"):
            if optional in entry:
                read[optional] = entry[optional]
        planned.append(read)
    return planned


def _validate(payload: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
    clean["operation"] = REPORT
    clean["language"] = payload_language(payload)
    if clean_text(payload.get("domain"), 80) is None:
        raise SkillInputDenied("DMA_REPORT_DOMAIN_INVALID")
    clean["domain"] = payload["domain"]
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
    clean["contextRefs"] = context_refs(payload)
    cadence, period = payload.get("cadence", "MONTHLY"), payload.get("period")
    if cadence not in HORIZONS or not isinstance(period, str) or not _PERIOD.fullmatch(period):
        raise SkillInputDenied("DMA_REPORT_PERIOD_INVALID")
    clean["cadence"], clean["period"] = cadence, period
    clean["asOf"] = required_date(payload, "asOf", "DMA_REPORT_DATES_INVALID").isoformat()
    relationship = clean_text(payload.get("relationshipRef"), 80)
    if relationship is None:
        raise SkillInputDenied("DMA_REPORT_RELATIONSHIP_REQUIRED")
    clean["relationshipRef"] = relationship
    clean["observations"] = _observations(payload.get("observations"))
    benchmarks = payload.get("benchmarks", [])
    clean["benchmarks"] = benchmarks[:10] if isinstance(benchmarks, list) else []
    return clean


# ------------------------------------------------------------------------------------------------ the reads
def _plan(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """`ledger.read` is the first request: what happened before decides whether anything can be said to have improved."""
    requests = [ledger_request(request, SKILL_ID, True), context_request(request, ["facts", "connections"])]
    ids = {"ledger": requests[0]["id"], "context": requests[1]["id"]}
    for number, read in enumerate(payload["observations"], 1):
        args = {**read, "purpose": "performance_review"}
        requests.append(request("observe.read", args, "read", f"read {read['source']}", False, f"o{number}"))
        ids[f"observe{number}"] = requests[-1]["id"]
    requests.append(credit_request(request, "mid"))
    requests.append(model_request(request, payload, "mid", f"operation={REPORT}; period={payload['period']}"))
    ids["credit"], ids["model"] = requests[-2]["id"], requests[-1]["id"]
    return requests, ids


# ------------------------------------------------------------------------------------------------ rows
def _missing_row(metric: str, source: str, window: str, as_of: str, **extra: Any) -> dict[str, Any]:
    return build_row(
        metric=metric, value=None, unit="count", source=source, method="not_read", window=window, provenance=NOT_AVAILABLE,
        observed_at=as_of, confidence="low", evidence_ids=[], instead="owner_counts", **extra,
    )  # fmt: skip


def _count_rows(counts: Mapping[str, Mapping[str, Mapping[str, Any]]], window: str) -> list[dict[str, Any]]:
    """Enquiries and bookings per source exactly as the owner counted them. An unsourced count is shown as unsourced."""
    rows: list[dict[str, Any]] = []
    for source in sorted(counts):
        for measure in ("enquiries", "bookings"):
            entry = counts[source].get(measure)
            if entry is None:
                continue
            rows.append(
                build_row(
                    metric=measure, value=entry["value"], unit=measure, source="owner_said", method="owner_count",
                    window=entry["window"] or window, provenance="OWNER_SAID", observed_at=entry["observedAt"],
                    confidence="low" if source == UNSOURCED else "medium", evidence_ids=[entry["id"]],
                    channel=source, attributed=source != UNSOURCED,
                )
            )  # fmt: skip
    return rows


def _share_row(counts: Mapping[str, Mapping[str, Mapping[str, Any]]], window: str, as_of: str) -> dict[str, Any]:
    share = sourced_share(counts)
    return build_row(
        metric="enquiries_sourced_share", value=share[0] if share else None, unit="percent", source="owner_said", method="owner_count",
        window=window, provenance="OWNER_SAID", observed_at=as_of, confidence="medium", evidence_ids=share[1] if share else [],
    )  # fmt: skip


def _observation_rows(
    payload: Mapping[str, Any],
    res: Results,
    index: dict[str, dict[str, str]],
    unknown: list[dict[str, Any]],
    limitations: list[str],
) -> list[dict[str, Any]]:
    """What each requested source returned. A source that could not be read is a "not enough information" row that says what
    the owner can give instead; no value is invented (S5)."""
    rows: list[dict[str, Any]] = []
    window, as_of = payload["period"], payload["asOf"]
    for number, read in enumerate(payload["observations"], 1):
        source, result = read["source"], res.get(f"observe{number}")
        parsed = observation(result)
        if parsed is None:
            status = error_of(result)
            rows.append(
                _missing_row(
                    f"{source.split('.')[0]}_read", source, window, as_of, state="NOT_ENOUGH_INFORMATION", limitations=(status,)
                )
            )
            unknown.append(item("source.unavailable", {"source": source, "status": plain(status, 40)}))
            unknown.append(item("nei.use_owner_counts", {"source": source}))
            limitations.append(plain(status, 40))
            continue
        facts, observed_at = parsed
        for name, fact in facts.items():
            evidence = plain(fact.get("evidence"), 256)
            if not _METRIC.fullmatch(name) or not is_number(fact.get("value")) or not evidence:
                continue
            index.setdefault(evidence, {"id": evidence, "provenance": "OBSERVED", "observedAt": observed_at or as_of})
            unit = plain(fact.get("unit"), 30) if isinstance(fact.get("unit"), str) and fact["unit"].strip() else "count"
            rows.append(
                build_row(
                    metric=name, value=fact["value"], unit=unit, source=source, method=BUILDABLE_SOURCES[source],
                    window="latest" if source == "google.place_public" else window, provenance="OBSERVED",
                    observed_at=observed_at or as_of, confidence="medium", evidence_ids=[evidence],
                )
            )  # fmt: skip
    return rows


def _spend_rows(
    facts: list[dict[str, Any]], counts: Mapping[str, Mapping[str, Mapping[str, Any]]], window: str, as_of: str
) -> list[dict[str, Any]]:
    """Spend per enquiry, in named units, only where a boost ran and `spend_used` events exist beside an owner count. With none
    the row reads "Not measured" and nothing about a budget move is proposed (SK-9-R014)."""
    rows: list[dict[str, Any]] = []
    for source, spent in sorted(spend_by_source(facts, require_boost=True).items()):
        enquiries = counts.get(source, {}).get("enquiries")
        if enquiries is None or enquiries["value"] <= 0:
            continue
        rows.append(
            build_row(
                metric="spend_per_enquiry", value=round(spent["value"] / enquiries["value"], 2), unit="spend units",
                source="spend_used", method="spend_events_over_owner_count", window=window, provenance="OBSERVED",
                observed_at=spent["observedAt"] or as_of, confidence="low", evidence_ids=[*spent["ids"], enquiries["id"]], channel=source,
            )
        )  # fmt: skip
    return rows or [_missing_row("spend_per_enquiry", "spend_used", window, as_of, state="NOT_MEASURED")]


def _benchmark_rows(
    payload: Mapping[str, Any], index: dict[str, dict[str, str]], withheld: list[dict[str, str]]
) -> list[dict[str, Any]]:
    """A public benchmark only with its source and date; another customer's figure is never shown."""
    rows: list[dict[str, Any]] = []
    for entry in payload["benchmarks"]:
        if not isinstance(entry, Mapping) or POOLED_KEYS & set(entry):
            withheld.append({"code": "pooled_refused"})
            continue
        source, observed = clean_text(entry.get("source"), 80), iso_date(entry.get("date"))
        reference = entry.get("id")
        metric = entry.get("metric")
        if source is None or observed is None or not isinstance(reference, str) or not isinstance(metric, str):
            withheld.append({"code": "benchmark_dropped"})
            continue
        if not _METRIC.fullmatch(metric) or not is_number(entry.get("value")) or not reference:
            withheld.append({"code": "benchmark_dropped"})
            continue
        unit = plain(entry.get("unit"), 30) if isinstance(entry.get("unit"), str) and entry["unit"].strip() else "count"
        index.setdefault(reference, {"id": reference, "provenance": "DOMAIN_LAYER", "observedAt": str(entry["date"])[:40]})
        rows.append(
            build_row(
                metric=metric, value=entry["value"], unit=unit, source=source, method="public_benchmark", window=payload["period"],
                provenance="DOMAIN_LAYER", observed_at=str(entry["date"])[:40], confidence="low", evidence_ids=[reference],
                scope="PUBLIC_BENCHMARK",
            )
        )  # fmt: skip
    return rows


# ------------------------------------------------------------------------------------------------ the model's part
def _sourced_channel(counts: Mapping[str, Mapping[str, Mapping[str, Any]]], channel: Any) -> bool:
    return isinstance(channel, str) and channel != UNSOURCED and "enquiries" in counts.get(channel, {})


def _recommendation(
    parsed: Mapping[str, Any], payload: Mapping[str, Any], index: dict[str, dict[str, str]],
    counts: Mapping[str, Mapping[str, Mapping[str, Any]]], spend_measured: bool, used: str, withheld: list[dict[str, str]],
) -> list[dict[str, Any]]:  # fmt: skip
    """The next experiment as a FINDING with its PREDICTION placed before it. Without a range and a basis there is no finding;
    a channel is named only when the owner's own count names it; no budget move is proposed without spend events."""
    raw = parsed.get("finding")
    if raw is None:
        return []
    if not isinstance(raw, Mapping):
        withheld.append({"code": "finding_invalid"})
        return []
    title, body, action = (
        claim_text(raw.get("title"), 160),
        claim_text(raw.get("body"), 400),
        claim_text(raw.get("ownerAction"), 200),
    )
    evidence, target = cite(index, raw.get("evidenceIds")), raw.get("targetSkill")
    if (
        title is None
        or body is None
        or action is None
        or evidence is None
        or not isinstance(target, str)
        or not _STABLE_ID.fullmatch(target)
    ):
        withheld.append({"code": "evidence_missing"})
        return []
    if raw.get("attributedChannel") is not None and not _sourced_channel(counts, raw["attributedChannel"]):
        withheld.append({"code": "attribution_unsourced"})
        return []
    if not spend_measured and (raw.get("budgetMove") or _BUDGET.search(f"{title} {body} {action}")):
        withheld.append({"code": "budget_move_refused"})
        return []
    prediction = prediction_proposal(
        parsed.get("prediction"), index, METRICS, HORIZONS[payload["cadence"]], SKILL_ID, REPORT, payload["period"]
    )
    if prediction is None:
        withheld.append({"code": "prediction_missing"})
        return []
    expected = {name: prediction["payload"][name] for name in ("low", "high", "unit", "confidence", "horizonDays")}
    body_payload = {
        "type": "PERFORMANCE_FINDING",
        "recommendation": body,
        "evidence": evidence,
        "ownerAction": action,
        "limitations": [],
        "expectedRange": expected,
        "targetSkill": target,
        "predictionKey": prediction["proposalKey"],
        "modelUsed": used,
    }
    finding = make_proposal(
        "FINDING", (SKILL_ID, payload["period"], title), title, body, body_payload, sourceRef=evidence[0]["id"]
    )
    return [prediction, finding]


# ------------------------------------------------------------------------------------------------ the report
def _finish(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    window, as_of = payload["period"], payload["asOf"]
    context = res.get("context")
    facts, other_facts = own_entries(entries(context, "facts"), payload["relationshipRef"])
    connections, other_connections = own_entries(entries(context, "connections"), payload["relationshipRef"])
    counts = owner_counts(facts)
    if not [entry for entry in connections if entry.get("state") == "connected"] and not counts:
        return not_ready(KIND, "channels_not_connected", "ask.weekly_counts")
    ledger = res.get("ledger")
    ledger_groups: dict[str, list[dict[str, Any]]] = {}
    other_ledger = 0
    for name in ("predictions", "results", "reconciliations", "lessons"):
        ledger_groups[name], dropped = own_entries(ledger_group(ledger, name), payload["relationshipRef"])
        other_ledger += dropped
    ledger_ok = ledger_ready(ledger)
    withheld: list[dict[str, str]] = [{"code": "other_relationship"}] if other_facts or other_connections or other_ledger else []
    index = {**evidence_index(facts), **ledger_index(ledger_groups)}
    unknown: list[dict[str, Any]] = []
    limitations = ["reach_unobservable"]
    rows = [*_count_rows(counts, window), _share_row(counts, window, as_of)]
    rows.extend(_observation_rows(payload, res, index, unknown, limitations))
    rows.append(_missing_row("reach_engagement", "not_selectable", window, as_of, state="NOT_OBSERVABLE_YET"))
    spend_rows = _spend_rows(facts, counts, window, as_of)
    rows.extend(spend_rows)
    rows.extend(_benchmark_rows(payload, index, withheld))
    rows.extend(comparison_rows(ledger_groups["reconciliations"], index, as_of))
    spend_measured = any(row["value"] != NOT_MEASURED for row in spend_rows)
    decision = credit_decision(res.get("credit"))
    parsed = model_json(res.get("model")) if decision == "PROCEED" else None
    used = model_info(res.get("model"))["modelUsed"] if parsed is not None else "none"
    proposals: list[dict[str, Any]] = []
    extra_rows = parsed.get("rows") if parsed is not None else None
    extras = extra_rows if isinstance(extra_rows, list) else []
    for raw in extras[:5]:
        extra = model_row(raw, index, window)
        if extra is None:
            withheld.append({"code": "row_invalid"})
        else:
            rows.append(extra)
    recommended = _recommendation(parsed, payload, index, counts, spend_measured, used, withheld) if parsed is not None else []
    lessons = ledger_lessons(parsed, ledger, SKILL_ID, withheld) if parsed is not None else []
    if parsed is None:
        limitations.append("model_unavailable" if decision == "PROCEED" else "cost_not_cleared")
    needs_counts = not any("enquiries" in by for by in counts.values())
    stated = agent_stated(entries(ledger, "results")) if ledger_ok else []
    digest_payload = {
        "type": "PERFORMANCE_REPORT_DIGEST",
        "cadence": payload["cadence"],
        "period": window,
        "rows": rows,
        "recommendation": recommended[-1]["title"] if recommended else None,
        "request": "weekly_counts" if needs_counts else None,
        "goalChanges": [],
        "improvement": {"state": "AVAILABLE" if ledger_ok else "NOT_ENOUGH_DATA"},
        "modelUsed": used,
    }
    digest = make_proposal(
        "DIGEST",
        (SKILL_ID, payload["cadence"], window),
        f"{window} report",
        f"{payload['cadence'].lower()} report",
        digest_payload,
    )
    proposals.extend([digest, *recommended, *lessons])
    measured = sum(1 for row in rows if row["value"] != NOT_MEASURED)
    if not ledger_ok:
        unknown.append(item("nei.not_enough_data"))
    unknown.append(item("nei.reach_engagement"))
    message = owner_message(
        observed=[item("report.ready", {"rows": len(rows), "measured": measured, "period": window})],
        unknown=unknown,
        ask=item("ask.weekly_counts") if needs_counts else None,
        next_step=item("report.read"),
        evidence_refs=list(index)[:20],
    )
    if stated:
        limitations.append("agent_stated_excluded")
    return result_body(KIND, "COMPLETE" if recommended else "PARTIAL", proposals, limitations, message, withheld)


_REPORT, _REPORT_STEPS = stepped(REPORT, _validate, _plan, _finish)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {(SKILL_ID, REPORT): _REPORT}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {(SKILL_ID, REPORT): _REPORT_STEPS}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, REPORT): {
        "DIGEST": "PERFORMANCE_REPORT_DIGEST",
        "FINDING": "PERFORMANCE_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "LEDGER_LESSON",
    }
}
__all__ = ["OPERATIONS", "PAYLOAD_TYPES", "STEPPED_OPERATIONS"]

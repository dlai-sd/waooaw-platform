"""Shared support of the WC-217 skills 21, 9 and P1: report rows, owner counts, predictions, evidence of the ledger and the model tier."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §3 (S2 analytics fact set, S3 source attribution, S4 evidence,
#   S5 "not available", S6 recommendation shape, S7 prediction and "not enough data", S8 owner counts, S10 readiness refusal)
# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill 21 sections 3 and 5 (ledger evidence, honest predictions)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R061 to WC217-R101
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from datetime import date
from typing import Any

from .operation import _key
from .skill_wave3_common import CONFIDENCE, PROVENANCE, cite, clean_text, entries, has_banned_claim, is_number, ledger_ready
from .skills import SkillInputDenied

NOT_MEASURED = "Not measured"
NOT_AVAILABLE = "NOT_AVAILABLE"
UNSOURCED = "unsourced"
# The closed units of a PREDICTION_RANGE payload (contracts/proposal-payloads/PREDICTION_RANGE.schema.json).
PREDICTION_UNITS = ("enquiries", "bookings", "points", "percent", "posts", "reviews", "calls", "score", "people", "count")
# What observe.read answers when a source cannot be read now (pack C status codes, S5).
SOURCE_UNAVAILABLE = frozenset(
    {"needs_connection", "scope_missing", "source_not_enabled", "source_unavailable", "read_budget_reached"}
)
FRONTIER_STEPS = frozenset({"infer", "explain", "simulate", "improve"})
FRONTIER_CEILING = 2
OWNER_PROVENANCE = frozenset({"OWNER_SAID", "SAID"})
COUNT_KEYS = {"enquiries_count": "enquiries", "bookings_count": "bookings", "paying_customers_count": "paying"}
MAXIMUM_COUNT = 1_000_000
ROW_REQUIRED = ("metric", "value", "unit", "source", "method", "window", "provenance", "observedAt", "confidence", "evidenceIds")
_SOURCE_CODE = re.compile(r"^[a-z][a-z_]{1,31}$")
_METRIC = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
_MONEY = re.compile(r"₹|\brs\.?\s*\d|\binr\b|rupee|\$|\busd\b", re.IGNORECASE)
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_EMAIL = re.compile(r"\S+@\S+\.\S+")
_LINK = re.compile(r"https?://|www\.|\.com\b|\.in\b", re.IGNORECASE)


class ReportRowInvalidError(SkillInputDenied):
    """A report row without its source, method, window, provenance, date or confidence (S3 and S4)."""


def has_money(text: str) -> bool:
    """A rupee or dollar figure in text: no amount appears without a Thread Catalog or Pricing Console basis."""
    return _MONEY.search(text) is not None


def has_contact_data(text: str) -> bool:
    """A phone number, an e-mail address or a link in text: the skill output never carries these."""
    return _PHONE.search(text) is not None or _EMAIL.search(text) is not None or _LINK.search(text) is not None


def iso_date(value: Any) -> date | None:
    """An ISO date (a longer timestamp is cut to its date); None when absent or malformed."""
    if not isinstance(value, str) or len(value) < 10:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def required_date(payload: Mapping[str, Any], name: str, code: str) -> date:
    found = iso_date(payload.get(name))
    if found is None:
        raise SkillInputDenied(code)
    return found


# ------------------------------------------------------------------------------------------------ the model tier
def choose_tier(step: str, ranked_recommendation: bool, frontier: Any) -> str:
    """`mid`, unless the owner acts on the output as a ranked or simulated recommendation (infer, explain, simulate or improve
    step, never reading, drafting or formatting) and fewer than two frontier calls were used this month. An unknown count is `mid`."""
    if not isinstance(frontier, Mapping) or frontier.get("requested") is not True:
        return "mid"
    used = frontier.get("usedThisMonth")
    if step not in FRONTIER_STEPS or not ranked_recommendation or isinstance(used, bool) or not isinstance(used, int):
        return "mid"
    return "frontier" if 0 <= used < FRONTIER_CEILING else "mid"


# ------------------------------------------------------------------------------------------------ rows
def build_row(
    *,
    metric: str,
    value: Any,
    unit: str,
    source: str,
    method: str,
    window: str,
    provenance: str,
    observed_at: str,
    confidence: str,
    evidence_ids: list[str],
    limitations: tuple[str, ...] = (),
    **extra: Any,
) -> dict[str, Any]:
    """One report row. Without an evidence id the value reads "Not measured" and is never zero (S2, S4)."""
    measured = bool(evidence_ids) and is_number(value)
    row: dict[str, Any] = {
        "metric": metric,
        "value": value if measured else NOT_MEASURED,
        "unit": unit,
        "source": source,
        "method": method if measured else "not_read",
        "window": window,
        "provenance": provenance if measured else NOT_AVAILABLE,
        "observedAt": observed_at,
        "confidence": confidence if measured else "low",
        "evidenceIds": list(dict.fromkeys(evidence_ids)) if measured else [],
        "limitations": list(limitations),
        **extra,
    }
    validate_row(row)
    return row


def validate_row(row: Mapping[str, Any]) -> None:
    """A row is valid only with every field of S3 and S4, a confidence, a number only beside its evidence, and no zero without one."""
    missing = [name for name in ROW_REQUIRED if name not in row]
    if missing:
        raise ReportRowInvalidError(missing[0])
    if row["confidence"] not in CONFIDENCE:
        raise ReportRowInvalidError("confidence")
    for name in ("metric", "unit", "source", "method", "window", "observedAt"):
        if not isinstance(row[name], str) or not row[name]:
            raise ReportRowInvalidError(name)
    evidence = row["evidenceIds"]
    if not isinstance(evidence, list) or not all(isinstance(ref, str) and ref for ref in evidence):
        raise ReportRowInvalidError("evidenceIds")
    if row["value"] == NOT_MEASURED:
        if evidence or row["provenance"] != NOT_AVAILABLE:
            raise ReportRowInvalidError("value")
    elif not is_number(row["value"]) or not evidence or row["provenance"] not in PROVENANCE:
        raise ReportRowInvalidError("value")


def model_row(raw: Any, index: Mapping[str, dict[str, str]], window: str) -> dict[str, Any] | None:
    """A row the model proposes: only with a metric, a number, a unit, a method, a confidence and evidence that was returned.
    Its source, provenance and date come from the first evidence entry, never from the model. None when anything is missing."""
    if not isinstance(raw, Mapping) or not isinstance(raw.get("metric"), str) or not _METRIC.fullmatch(raw["metric"]):
        return None
    evidence = cite(index, raw.get("evidenceIds"))
    unit, method = raw.get("unit"), raw.get("method")
    if evidence is None or not is_number(raw.get("value")) or not isinstance(unit, str) or not isinstance(method, str):
        return None
    if not (_SOURCE_CODE.fullmatch(method) and _SOURCE_CODE.fullmatch(unit.replace(" ", "_").lower())):
        return None
    try:
        return build_row(
            metric=raw["metric"],
            value=raw["value"],
            unit=unit,
            source=evidence[0]["id"],
            method=method,
            window=window,
            provenance=evidence[0]["provenance"],
            observed_at=evidence[0]["observedAt"],
            confidence=str(raw.get("confidence")),
            evidence_ids=[entry["id"] for entry in evidence],
        )
    except ReportRowInvalidError:
        return None


# ------------------------------------------------------------------------------------------------ owner counts (S8)
def count_value(raw: Any) -> int | None:
    """A whole, non-negative count the owner gave; a name, a phone number or a negative number is not a count."""
    value: Any = raw
    if isinstance(raw, str) and re.fullmatch(r"\d{1,7}", raw.strip()):
        value = int(raw.strip())
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAXIMUM_COUNT:
        return None
    return value


def source_name(raw: Any) -> str:
    """A source as a short lower-case code, or `unsourced`: a name or number never becomes a source label."""
    if isinstance(raw, str) and raw != "unknown" and _SOURCE_CODE.fullmatch(raw):
        return raw
    return UNSOURCED


def owner_counts(facts: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]:
    """source -> measure -> {value, id, window, observedAt}, from the facts the owner said. The latest fact wins."""
    found: dict[str, dict[str, dict[str, Any]]] = {}
    for fact in facts:
        measure = COUNT_KEYS.get(str(fact.get("key")))
        value, observed = count_value(fact.get("value")), iso_date(fact.get("observedAt"))
        if measure is None or value is None or observed is None or fact.get("provenance") not in OWNER_PROVENANCE:
            continue
        entry = {
            "value": value,
            "id": str(fact["id"]),
            "window": str(fact.get("window", ""))[:32],
            "observedAt": str(fact["observedAt"])[:40],
            "date": observed,
        }
        current = found.setdefault(source_name(fact.get("source")), {}).get(measure)
        if current is None or entry["date"] >= current["date"]:
            found[source_name(fact.get("source"))][measure] = entry
    return found


def same_window(entries: list[Mapping[str, Any]]) -> bool:
    """Whether counts may be added: they cover the same window. All of them naming no window (older records) is the same unknown and is accepted; one that
    names a window beside one that does not, or two different windows, would add counts of different periods (WC229-R018), so they are not added."""
    return len({str(entry.get("window") or "") for entry in entries}) <= 1


def total_of(counts: Mapping[str, Mapping[str, Mapping[str, Any]]], measure: str) -> int | None:
    found = [by_measure[measure] for by_measure in counts.values() if measure in by_measure]
    if not found or not same_window(found):
        return None
    return sum(entry["value"] for entry in found)


def sourced_share(counts: Mapping[str, Mapping[str, Mapping[str, Any]]]) -> tuple[float, list[str]] | None:
    """The share of enquiries with a known source (percent) and the fact ids it rests on; None when no enquiry count exists or the counts cover different windows."""
    total = total_of(counts, "enquiries")
    if not total:
        return None
    sourced = sum(by["enquiries"]["value"] for name, by in counts.items() if name != UNSOURCED and "enquiries" in by)
    refs = [by["enquiries"]["id"] for by in counts.values() if "enquiries" in by]
    return round(100 * sourced / total, 1), refs


def spend_by_source(facts: list[dict[str, Any]], require_boost: bool) -> dict[str, dict[str, Any]]:
    """Spend in named units per source from platform `spend_used` events; with `require_boost`, only where a `boost_ran` fact
    names the same source. Money is never a unit here."""
    boosted = {
        source_name(fact.get("source"))
        for fact in facts
        if fact.get("key") == "boost_ran" and fact.get("value") in (True, "true")
    }
    spend: dict[str, dict[str, Any]] = {}
    for fact in facts:
        source = source_name(fact.get("source"))
        if fact.get("key") != "spend_used" or source == UNSOURCED or not is_number(fact.get("value")) or fact["value"] <= 0:
            continue
        if require_boost and source not in boosted:
            continue
        previous = spend.get(source)
        spend[source] = {
            "value": (previous["value"] if previous else 0) + float(fact["value"]),
            "ids": [*(previous["ids"] if previous else []), str(fact["id"])],
            "observedAt": str(fact.get("observedAt", ""))[:40],
        }
    return spend


# ------------------------------------------------------------------------------------------------ evidence of the ledger
def dated(entry: Mapping[str, Any]) -> str | None:
    for name in ("observedAt", "recordedAt", "createdAt", "startedAt", "date"):
        if isinstance(entry.get(name), str) and iso_date(entry[name]) is not None:
            return str(entry[name])[:40]
    return None


def ledger_index(groups: Mapping[str, list[dict[str, Any]]]) -> dict[str, dict[str, str]]:
    """The ids a review may cite. Goals and predictions are the owner's and the skill's records; a result counts only when the
    ledger says it was INDEPENDENT; an AGENT_STATED value is never evidence of a result (GL-R004)."""
    provenance = {
        "goals": "OWNER_SAID",
        "predictions": "INFERRED",
        "results": "OBSERVED",
        "lessons": "INFERRED",
        "reconciliations": "OBSERVED",
    }
    index: dict[str, dict[str, str]] = {}
    for kind, records in groups.items():
        for entry in records:
            when = dated(entry)
            if when is None or (kind == "results" and entry.get("derivation") != "INDEPENDENT"):
                continue
            given = entry.get("provenance")
            kept = str(given) if given in PROVENANCE else provenance.get(kind, "OBSERVED")
            index.setdefault(str(entry["id"]), {"id": str(entry["id"]), "provenance": kept, "observedAt": when})
    return index


def agent_stated(results: list[dict[str, Any]]) -> list[str]:
    return [str(entry["id"]) for entry in results if entry.get("derivation") == "AGENT_STATED"]


def own_entries(found: list[dict[str, Any]], relationship_ref: str) -> tuple[list[dict[str, Any]], int]:
    """Only this relationship's entries: one that names another relationship is dropped and counted. Nothing is pooled (GB-R008)."""
    kept = [entry for entry in found if entry.get("relationshipId", relationship_ref) == relationship_ref]
    return kept, len(found) - len(kept)


# ------------------------------------------------------------------------------------------------ proposals
def make_proposal(
    kind: str, key_parts: tuple[str, ...], title: str, body: str, payload: dict[str, Any], **extra: Any
) -> dict[str, Any]:
    """A proposal: owner-facing structure only, an empty `sideEffects`, and nothing the platform could send, publish or pay."""
    return {
        "proposalKey": _key(kind.lower(), *key_parts),
        "kind": kind,
        "title": title.strip()[:160] or kind.title(),
        "body": body,
        "payload": payload,
        "sideEffects": [],
        **extra,
    }


def prediction_proposal(
    raw: Any,
    index: Mapping[str, dict[str, str]],
    metrics: Collection[str] | None,
    default_horizon: int,
    skill_id: str,
    operation: str,
    *key_parts: str,
) -> dict[str, Any] | None:
    """A PREDICTION proposal: a range (low below high) in a closed unit, a confidence, a horizon and a basis that cites evidence
    that was returned. A single number, an empty basis or a unit outside the closed list is refused, never repaired."""
    if not isinstance(raw, Mapping) or raw.get("confidence") not in CONFIDENCE:
        return None
    metric, low, high, unit = raw.get("metric"), raw.get("low"), raw.get("high"), raw.get("unit")
    horizon = raw.get("horizonDays", default_horizon)
    basis = cite(index, raw.get("basisIds"))
    if not isinstance(metric, str) or not _METRIC.fullmatch(metric) or (metrics is not None and metric not in metrics):
        return None
    if (
        low is None
        or high is None
        or not (is_number(low) and is_number(high) and low < high)
        or unit not in PREDICTION_UNITS
        or basis is None
    ):
        return None
    if isinstance(horizon, bool) or not isinstance(horizon, int) or not 1 <= horizon <= 365:
        return None
    payload = {
        "type": "PREDICTION_RANGE",
        "metric": metric,
        "low": low,
        "high": high,
        "unit": unit,
        "confidence": raw["confidence"],
        "horizonDays": horizon,
        "basis": [entry["id"] for entry in basis],
        "skillId": skill_id,
        "operation": operation,
    }
    return make_proposal(
        "PREDICTION", (skill_id, operation, metric, *key_parts), metric.replace("_", " "),
        f"Expected {low} to {high} {unit} in {horizon} days.", payload,
    )  # fmt: skip


def lowered(confidence: str) -> str:
    """One step down: a result outside its range lowers the stated confidence of the next forecast."""
    position = CONFIDENCE.index(confidence) if confidence in CONFIDENCE else 0
    return CONFIDENCE[max(position - 1, 0)]


# ------------------------------------------------------------------------------------------------ text the model wrote
CONTACT_KEYS = ("name", "contactName", "phone", "phoneNumber", "message", "messageText", "email")


def contact_strings(found: list[dict[str, Any]]) -> set[str]:
    """Names, numbers and message text that sit in the entries read: no text the skill returns may repeat one (C-063)."""
    strings: set[str] = set()
    for entry in found:
        for name in CONTACT_KEYS:
            value = entry.get(name)
            if isinstance(value, str) and len(value.strip()) >= 3:
                strings.add(value.strip().casefold())
    return strings


def claim_text(value: Any, limit: int, forbidden: Collection[str] = ()) -> str | None:
    """Plain owner-facing text with no banned claim, no amount, no contact detail and none of the `forbidden` strings."""
    text = clean_text(value, limit)
    if text is None or has_banned_claim(text) or has_money(text) or has_contact_data(text):
        return None
    lowered_text = text.casefold()
    return None if any(name in lowered_text for name in forbidden) else text


def ledger_lessons(
    parsed: Mapping[str, Any],
    ledger: Mapping[str, Any] | None,
    skill_id: str,
    withheld: list[dict[str, str]],
    forbidden: Collection[str] = (),
) -> list[dict[str, Any]]:
    """A LESSON only against a reconciliation the ledger returned, and only when the ledger holds enough to say anything."""
    raw_lessons = parsed.get("lessons")
    if not isinstance(raw_lessons, list) or not raw_lessons:
        return []
    allowed = {str(entry["id"]) for entry in entries(ledger, "reconciliations")} if ledger_ready(ledger) else set()
    lessons: list[dict[str, Any]] = []
    for raw in raw_lessons[:3]:
        text = claim_text(raw.get("text"), 300, forbidden) if isinstance(raw, Mapping) else None
        hypothesis = claim_text(raw.get("hypothesis"), 200, forbidden) if isinstance(raw, Mapping) else None
        outcome = claim_text(raw.get("outcome"), 200, forbidden) if isinstance(raw, Mapping) else None
        if not (text and hypothesis and outcome) or raw.get("reconciliationId") not in allowed:
            withheld.append({"code": "lesson_uncited"})
            continue
        payload = {
            "type": "LEDGER_LESSON",
            "text": text,
            "experiment": {"hypothesis": hypothesis, "outcome": outcome},
            "reconciliationId": str(raw["reconciliationId"]),
        }
        lessons.append(make_proposal("LESSON", (skill_id, str(raw["reconciliationId"]), text), text[:160], text, payload))
    return lessons

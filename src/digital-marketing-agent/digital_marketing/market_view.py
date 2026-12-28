"""A market view built only from dated, sourced, comparable facts (WC229-R006)."""

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.3 (WC229-R006; CS-P13-01, CS-P13-02, EM1-P1.3-1)
# Constitutional basis: C-049, C-059, C-078
#
# A fact enters the view only with a numeric value, an observation date, a public source of a closed kind and a unit that converts to the measure's comparison unit.
# One that lacks any is listed as unsupported with the reason and nothing fills the gap; a subject or measure asked about and not supported is stated unknown, never
# invented. How long a fact stays applicable depends on what it is evidence of (a per-measure limit, or the date its own source says it is valid until); a measure with no
# rule is admitted as UNSPECIFIED and disclosed. When the platform's observation record is supplied, a fact must agree with it (source fidelity at record level). This module
# validates market EVIDENCE; reading it, interpreting it and judging what to do about it are the reasoner's work, and `check_interpretation` only keeps that work tied to the
# view (every statement cites entries and states no figure the view does not hold). Rules (unit families, applicability) are data in contracts/market-view-rules.v1.json and are proposals until approved. Nothing here names a profession or a
# competitor, and nothing here reads a source: the facts are what the observation tools returned.

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

RULES_PATH = Path(__file__).resolve().parents[1] / "contracts" / "market-view-rules.v1.json"

NO_DATE = "NO_OBSERVATION_DATE"
NO_SOURCE = "NO_SOURCE"
SOURCE_NOT_PUBLIC = "SOURCE_NOT_PUBLIC"
NO_VALUE = "VALUE_NOT_A_NUMBER"
UNIT_NOT_COMPARABLE = "UNIT_NOT_COMPARABLE"
STALE = "FACT_NO_LONGER_APPLICABLE"
FUTURE = "OBSERVED_IN_THE_FUTURE"
NOT_IN_RECORD = "NOT_IN_PLATFORM_RECORD"
DIFFERS_FROM_RECORD = "DIFFERS_FROM_PLATFORM_RECORD"
UNSPECIFIED = "APPLICABILITY_UNSPECIFIED"
CITES_NOTHING = "STATEMENT_CITES_NOTHING"
CITES_UNKNOWN = "STATEMENT_CITES_ENTRY_NOT_IN_VIEW"
FIGURE_NOT_IN_VIEW = "STATEMENT_FIGURE_NOT_IN_VIEW"


@dataclass(frozen=True)
class MarketRules:
    applicability: Mapping[str, Mapping[str, Any]]
    public_kinds: frozenset[str]
    families: Mapping[str, Mapping[str, Any]]


def load_rules(path: Path | None = None) -> MarketRules:
    raw = json.loads((path or RULES_PATH).read_text(encoding="utf-8"))
    rules = MarketRules(dict(raw["applicability"]), frozenset(raw["publicSourceKinds"]), dict(raw["unitFamilies"]))
    limits = [rule.get("maxAgeDays") for rule in rules.applicability.values()]
    if not rules.public_kinds or any(limit is not None and (not isinstance(limit, int) or limit < 1) for limit in limits):
        raise ValueError("RULE_OUT_OF_RANGE")
    return rules


def _day(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.astimezone(UTC).date() if value.tzinfo else value.date()
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _family_of(unit: Any, rules: MarketRules) -> tuple[str, float] | None:
    for name, family in rules.families.items():
        factor = family["units"].get(unit) if isinstance(unit, str) else None
        if factor is not None:
            return name, float(factor)
    return None


def judge(
    fact: Mapping[str, Any],
    today: date,
    rules: MarketRules,
    record: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[str]:
    """Why a fact may not enter the view, or nothing. Each reason is closed. A fact stays applicable for as long as ITS evidence does: the date its own source says
    it is valid until, else the limit for its measure, else (no rule) it is admitted as UNSPECIFIED by `applicability` and not judged here."""
    reasons: list[str] = []
    value = fact.get("value")
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value != value:
        reasons.append(NO_VALUE)
    observed = _day(fact.get("observedAt"))
    if observed is None:
        reasons.append(NO_DATE)
    elif observed > today:
        reasons.append(FUTURE)
    else:
        until = _day(fact.get("applicableUntil"))
        limit = (rules.applicability.get(str(fact.get("measure"))) or {}).get("maxAgeDays")
        if fact.get("applicableUntil") is not None and until is None:
            reasons.append(STALE)
        elif until is not None:
            if today > until:
                reasons.append(STALE)
        elif isinstance(limit, int) and (today - observed).days > limit:
            reasons.append(STALE)
    source = fact.get("source")
    if not isinstance(source, Mapping) or not source.get("ref"):
        reasons.append(NO_SOURCE)
    elif source.get("kind") not in rules.public_kinds:
        reasons.append(SOURCE_NOT_PUBLIC)
    elif record is not None:
        issued = record.get(str(source["ref"]))
        if issued is None:
            reasons.append(NOT_IN_RECORD)
        elif any(
            issued.get(name) != fact.get(name) for name in ("subject", "measure", "value", "unit", "observedAt")
        ) or issued.get("sourceKind") != source.get("kind"):
            reasons.append(DIFFERS_FROM_RECORD)
    if _family_of(fact.get("unit"), rules) is None:
        reasons.append(UNIT_NOT_COMPARABLE)
    return reasons


def applicability(fact: Mapping[str, Any], rules: MarketRules) -> str:
    """How the fact's applicability was decided: by its own source's date, by a rule for its measure, or UNSPECIFIED (no rule: disclosed, not assumed)."""
    if fact.get("applicableUntil") is not None:
        return "SOURCE_STATED"
    limit = rules.applicability.get(str(fact.get("measure")))
    return "MEASURE_RULE" if limit is not None else UNSPECIFIED


def build_view(
    facts: Sequence[Mapping[str, Any]],
    *,
    subjects: Sequence[str],
    measures: Sequence[str],
    today: date,
    rules: MarketRules | None = None,
    record: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """The view: per measure, the supported facts converted to the measure's comparison unit with their source and date; the unsupported facts with reasons; and the
    subjects and measures asked about that have no supported fact, stated unknown. A measure whose supported facts fall in different unit families is not comparable and
    is not merged."""
    rules = rules or load_rules()
    supported: dict[str, list[dict[str, Any]]] = {measure: [] for measure in measures}
    unsupported: list[dict[str, Any]] = []
    for fact in facts:
        measure, subject = fact.get("measure"), fact.get("subject")
        if measure not in supported or subject not in subjects:
            unsupported.append({"subject": subject, "measure": measure, "reasons": ["NOT_ASKED_FOR"]})
            continue
        reasons = judge(fact, today, rules, record)
        if reasons:
            unsupported.append({"subject": subject, "measure": measure, "reasons": reasons})
            continue
        family, factor = _family_of(fact["unit"], rules) or ("", 1.0)
        supported[str(measure)].append(
            {
                "subject": subject,
                "family": family,
                "value": float(fact["value"]) * factor,
                "unit": rules.families[family]["base"],
                "observedAt": str(_day(fact["observedAt"])),
                "source": {"kind": fact["source"]["kind"], "ref": fact["source"]["ref"]},
                "applicability": applicability(fact, rules),
                "checkedAgainstPlatformRecord": record is not None,
            }
        )
    view: dict[str, Any] = {
        "measures": {},
        "unsupported": unsupported,
        "unknown": [],
        # Without the platform's observation record a fact's agreement with its source is not established; the view says so.
        "sourceFidelity": "CHECKED_AGAINST_PLATFORM_RECORD" if record is not None else "UNVERIFIED_NO_PLATFORM_RECORD",
    }
    for measure, entries in supported.items():
        families = {entry["family"] for entry in entries}
        view["measures"][measure] = {
            "comparable": len(families) <= 1,
            "entries": entries if len(families) <= 1 else [],
            "notMerged": sorted(families) if len(families) > 1 else [],
        }
        known = {entry["subject"] for entry in entries}
        view["unknown"].extend({"subject": subject, "measure": measure} for subject in subjects if subject not in known)
    return view


_FIGURE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def check_interpretation(statements: Sequence[Mapping[str, Any]], view: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Keeps an interpretation of the view tied to it: each statement (`text`, `cites` as `subject|measure` keys) must cite entries that are in the view, and may state
    a figure only if it is a cited value or the difference of two cited values of one measure. It judges nothing about whether the interpretation is wise: that is the
    reasoner's work and a qualification question. Returns the problems, empty when the statements are tied to the view."""
    entries = {
        f"{entry['subject']}|{measure}": float(entry["value"])
        for measure, data in view.get("measures", {}).items()
        for entry in data.get("entries", [])
    }
    problems: list[dict[str, Any]] = []
    for index, statement in enumerate(statements):
        cites = [str(item) for item in statement.get("cites") or () if isinstance(item, str)]
        if not cites:
            problems.append({"statement": index, "reason": CITES_NOTHING})
            continue
        if any(item not in entries for item in cites):
            problems.append({"statement": index, "reason": CITES_UNKNOWN})
            continue
        allowed = {entries[item] for item in cites}
        allowed |= {abs(a - b) for a in list(allowed) for b in list(allowed) if a != b}
        for raw in _FIGURE.findall(str(statement.get("text", ""))):
            number = float(raw.replace(",", ""))
            if not any(abs(number - value) < 0.005 for value in allowed):
                problems.append({"statement": index, "reason": FIGURE_NOT_IN_VIEW, "figure": raw})
    return problems


__all__ = ["MarketRules", "applicability", "build_view", "check_interpretation", "judge", "load_rules"]

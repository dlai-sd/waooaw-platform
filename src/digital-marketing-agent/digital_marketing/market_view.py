"""A market view built only from dated, sourced, comparable facts (WC229-R006)."""

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.3 (WC229-R006; CS-P13-01, CS-P13-02, EM1-P1.3-1)
# Constitutional basis: C-049, C-059, C-078
#
# A fact enters the view only with a numeric value, an observation date, a public source of a closed kind and a unit that converts to the measure's comparison unit.
# One that lacks any is listed as unsupported with the reason and nothing fills the gap; a subject or measure asked about and not supported is stated unknown, never
# invented. Rules (freshness limit, unit families) are data in contracts/market-view-rules.v1.json and are proposals until approved. Nothing here names a profession or a
# competitor, and nothing here reads a source: the facts are what the observation tools returned.

from __future__ import annotations

import json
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
STALE = "FACT_TOO_OLD"
FUTURE = "OBSERVED_IN_THE_FUTURE"


@dataclass(frozen=True)
class MarketRules:
    max_age_days: int
    public_kinds: frozenset[str]
    families: Mapping[str, Mapping[str, Any]]


def load_rules(path: Path | None = None) -> MarketRules:
    raw = json.loads((path or RULES_PATH).read_text(encoding="utf-8"))
    rules = MarketRules(int(raw["maxAgeDays"]), frozenset(raw["publicSourceKinds"]), dict(raw["unitFamilies"]))
    if rules.max_age_days < 1 or not rules.public_kinds:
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


def judge(fact: Mapping[str, Any], today: date, rules: MarketRules) -> list[str]:
    """Why a fact may not enter the view, or nothing. Each reason is closed."""
    reasons: list[str] = []
    value = fact.get("value")
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value != value:
        reasons.append(NO_VALUE)
    observed = _day(fact.get("observedAt"))
    if observed is None:
        reasons.append(NO_DATE)
    elif observed > today:
        reasons.append(FUTURE)
    elif (today - observed).days > rules.max_age_days:
        reasons.append(STALE)
    source = fact.get("source")
    if not isinstance(source, Mapping) or not source.get("ref"):
        reasons.append(NO_SOURCE)
    elif source.get("kind") not in rules.public_kinds:
        reasons.append(SOURCE_NOT_PUBLIC)
    if _family_of(fact.get("unit"), rules) is None:
        reasons.append(UNIT_NOT_COMPARABLE)
    return reasons


def build_view(
    facts: Sequence[Mapping[str, Any]],
    *,
    subjects: Sequence[str],
    measures: Sequence[str],
    today: date,
    rules: MarketRules | None = None,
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
        reasons = judge(fact, today, rules)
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
            }
        )
    view: dict[str, Any] = {"measures": {}, "unsupported": unsupported, "unknown": []}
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


__all__ = ["MarketRules", "build_view", "judge", "load_rules"]

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.2 (WC229-R018) and the outcome-driven learning loop (observed change vs contribution)
# Constitutional basis: C-049, C-059, C-063
"""What changed, and whether the professional's own work can be said to have contributed.

Two different claims are kept apart. An OBSERVED CHANGE is a difference between two results of the same metric, unit and population over windows of equal
length, read through the shared `measurement` rules; with anything less there is no change to report. A CONTRIBUTION is a claim about the professional's
own work, and a before-and-after difference alone never makes it: the most this module will say is that an approved and executed action of this professional
ended before the later window began (FOLLOWED_ACTION), which is an association and never a cause. Nothing here names a profession or a metric.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from intelligence.measurement import Comparison, Measurement, compare

NO_CHANGE = "NO_CHANGE_OBSERVED"
NOT_COMPARABLE = "CHANGE_NOT_COMPARABLE"
NEEDS_TWO_PERIODS = "NEEDS_TWO_PERIODS"
CHANGE_NO_ACTION = "CHANGE_OBSERVED_NO_ACTION"
FOLLOWED_ACTION = "CHANGE_FOLLOWED_ACTION"
FOLLOWED_NOT_ESTABLISHED = "CONTRIBUTION_NOT_ESTABLISHED"


def _moment(raw: Any) -> datetime | None:
    if not isinstance(raw, str):
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _number(raw: Any) -> float | None:
    return float(raw) if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw == raw else None


def measurements(outcomes: Sequence[Mapping[str, Any]]) -> tuple[list[tuple[Measurement, str]], int]:
    """The served outcomes that carry metric, unit, population and a window, as measurements with their ids, and the count that carry none (legacy
    results, which are never comparable evidence)."""
    found: list[tuple[Measurement, str]] = []
    legacy = 0
    for row in outcomes:
        value = _number(row.get("value", row.get("actual")))
        start, end = _moment(row.get("windowStart")), _moment(row.get("windowEnd"))
        metric, unit, population = (str(row.get(name) or "").strip() for name in ("metric", "unit", "population"))
        ident = str(row.get("predictionId") or row.get("id") or "").strip()
        if value is None or not ident:
            continue
        if not (metric and unit and population) or start is None or end is None or not end > start:
            legacy += 1
            continue
        found.append((Measurement(metric, unit, population, start, end, value, source="ledger"), ident))
    return found, legacy


def observed_change(outcomes: Sequence[Mapping[str, Any]], metric: str) -> dict[str, Any]:
    """The change of one metric between its two latest windows, or why there is none. Never a number without comparable windows."""
    found, legacy = measurements(outcomes)
    mine = sorted((pair for pair in found if pair[0].metric == metric), key=lambda pair: pair[0].end)
    if len(mine) < 2:
        return {"state": NEEDS_TWO_PERIODS, "legacyIgnored": legacy}
    (before, before_id), (after, after_id) = mine[-2], mine[-1]
    verdict: Comparison = compare(before, after)
    if not verdict.comparable or verdict.difference is None:
        return {"state": NOT_COMPARABLE, "reasons": list(verdict.reasons), "legacyIgnored": legacy}
    return {
        "state": "NO_CHANGE" if verdict.difference == 0 else "CHANGED",
        "difference": verdict.difference,
        "unit": after.unit,
        "population": after.population,
        "windowEnd": after.end.isoformat(),
        "laterWindowStart": after.start.isoformat(),
        "evidenceIds": [before_id, after_id],
        "legacyIgnored": legacy,
    }


def contribution(change: Mapping[str, Any], actions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """What may be said about the professional's part in an observed change. `actions` are executed, approved actions of this professional for this
    relationship with `completedAt` and an `id`. FOLLOWED_ACTION is an association: the action ended before the later window began. It is never causal,
    and a change that no action preceded is reported as a change without a contribution."""
    state = str(change.get("state") or "")
    if state != "CHANGED":
        return {
            "claim": state if state in (NO_CHANGE, NOT_COMPARABLE, NEEDS_TWO_PERIODS) else NO_CHANGE,
            "actionIds": [],
            "causal": False,
        }
    later = _moment(change.get("laterWindowStart"))
    before_window = [
        str(action.get("id"))
        for action in actions
        if later is not None and (done := _moment(action.get("completedAt"))) is not None and action.get("id") and done <= later
    ]
    if not before_window:
        return {"claim": CHANGE_NO_ACTION, "actionIds": [], "causal": False}
    return {"claim": FOLLOWED_ACTION, "actionIds": before_window, "causal": False, "note": FOLLOWED_NOT_ESTABLISHED}


__all__ = [
    "CHANGE_NO_ACTION",
    "FOLLOWED_ACTION",
    "NEEDS_TWO_PERIODS",
    "NOT_COMPARABLE",
    "NO_CHANGE",
    "contribution",
    "measurements",
    "observed_change",
]

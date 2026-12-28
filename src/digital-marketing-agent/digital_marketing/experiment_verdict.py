# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.4 (WC229-R020: an experiment predeclares hypothesis, metric, window, stop rule and cost ceiling and yields adopt, stop, inconclusive or invalid; no retrospective metric switch)
# Constitutional basis: C-049, C-059, C-062
"""The verdict of an experiment, from its predeclared brief and what was observed.

ADOPT, STOP, INCONCLUSIVE or INVALID, in that order of strictness of evidence. INVALID comes first: a result whose metric, unit, population or window is not the
brief's, or whose comparison window is not equal in length to the experiment's, is not a result of this experiment however good it looks (no retrospective metric
switch). Spending above the ceiling stops it. A change at or below the stop threshold stops it early. Too few observations, a missing value or a window not yet
closed is inconclusive, never adopted. ADOPT needs a comparable improvement of at least the predeclared amount within the ceiling. Nothing here decides the
experiment's content: it only reads the brief.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from runtime_contract.measurement import Measurement, compare

ADOPT, STOP, INCONCLUSIVE, INVALID = "ADOPT", "STOP", "INCONCLUSIVE", "INVALID"


def _time(raw: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _measurement(raw: Mapping[str, Any], metric: Mapping[str, Any]) -> Measurement | None:
    start, end, value = _time(raw.get("windowStart")), _time(raw.get("windowEnd")), raw.get("value")
    if start is None or end is None or not end > start:
        return None
    number = float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    return Measurement(
        str(raw.get("metric")), str(raw.get("unit")), str(raw.get("population")), start, end, number, str(metric.get("kind", "INCREMENTAL")),  # type: ignore[arg-type]
    )  # fmt: skip


def verdict(
    brief: Mapping[str, Any], baseline: Mapping[str, Any], result: Mapping[str, Any], spent: int, observations: int, now: datetime
) -> tuple[str, list[str]]:
    """`brief` is an EXPERIMENT_BRIEF payload; `baseline` and `result` are observed values of equal windows with metric, unit, population, windowStart, windowEnd and value."""
    metric, window = brief["metric"], brief["window"]
    start, end = _time(window["start"]), _time(window["end"])
    before, after = _measurement(baseline, metric), _measurement(result, metric)
    if start is None or end is None or before is None or after is None:
        return INVALID, ["WINDOW_UNREADABLE"]
    reasons = []
    for observed in (result, baseline):
        if (str(observed.get("metric")), str(observed.get("unit")), str(observed.get("population"))) != (
            metric["name"],
            metric["unit"],
            metric["population"],
        ):
            reasons.append("METRIC_NOT_PREDECLARED")
            break
    if (after.start, after.end) != (start, end):
        reasons.append("RESULT_WINDOW_NOT_PREDECLARED")
    if before.seconds != after.seconds:
        reasons.append("BASELINE_LENGTH_DIFFERS")
    if reasons:
        return INVALID, reasons
    if spent > brief["costCeiling"]["value"]:
        return STOP, ["COST_CEILING_EXCEEDED"]
    verdict_of = compare(before, after)
    if verdict_of.comparable and verdict_of.difference is not None and verdict_of.difference <= brief["stopIfAtMost"]:
        return STOP, ["STOP_RULE_MET"]
    if now < end:
        return INCONCLUSIVE, ["WINDOW_NOT_CLOSED"]
    if observations < brief["minimumObservations"]:
        return INCONCLUSIVE, ["TOO_FEW_OBSERVATIONS"]
    if not verdict_of.comparable or verdict_of.difference is None:
        return INCONCLUSIVE, list(verdict_of.reasons)
    if verdict_of.difference >= brief["adoptIfAtLeast"]:
        return ADOPT, []
    return INCONCLUSIVE, ["BELOW_ADOPTION_THRESHOLD"]


__all__ = ["ADOPT", "INCONCLUSIVE", "INVALID", "STOP", "verdict"]

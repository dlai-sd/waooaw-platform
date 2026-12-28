# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.2 (WC229-R018: metrics compare only on equal unit, population and interval)
# Constitutional basis: C-059 (Implementation Traceability)
"""Comparison and combination of measured values, with the rules that keep a measurement honest.

A measured value is compared with another only when the two are the same thing: the same metric, unit and population, over intervals of the same length (and,
to be summed, intervals that do not overlap). A correction replaces the value it corrects and never adds to it. A value that is missing is missing: it is
never read as zero, and a total that lacks any is reported as incomplete with the gaps named. A cumulative count (a running total up to a moment) or a count
of unique things (people, accounts) is never added to another, because the sum would count the same things twice. Nothing here names a profession, a metric
or a unit; it only enforces the rules.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from datetime import datetime
from typing import Literal

Kind = Literal["INCREMENTAL", "CUMULATIVE", "UNIQUE"]
KINDS: tuple[str, ...] = ("INCREMENTAL", "CUMULATIVE", "UNIQUE")

METRIC_DIFFERS = "METRIC_DIFFERS"
UNIT_DIFFERS = "UNIT_DIFFERS"
POPULATION_DIFFERS = "POPULATION_DIFFERS"
INTERVAL_LENGTH_DIFFERS = "INTERVAL_LENGTH_DIFFERS"
KIND_DIFFERS = "KIND_DIFFERS"
VALUE_MISSING = "VALUE_MISSING"
NOT_ADDITIVE = "NOT_ADDITIVE"
INTERVALS_OVERLAP = "INTERVALS_OVERLAP"
NOTHING_TO_COMBINE = "NOTHING_TO_COMBINE"
INTERVAL_INVALID = "INTERVAL_INVALID"


@dataclass(frozen=True)
class Measurement:
    """One value of one metric for one population over one interval. `value` None means it was not measured. A higher `revision` of the same
    (metric, unit, population, interval, source) corrects a lower one."""

    metric: str
    unit: str
    population: str
    start: datetime
    end: datetime
    value: float | None
    kind: Kind = "INCREMENTAL"
    revision: int = 0
    source: str = ""

    def __post_init__(self) -> None:
        if self.kind not in KINDS or not self.end > self.start or (self.value is not None and self.value != self.value):
            raise ValueError(INTERVAL_INVALID)

    @property
    def seconds(self) -> float:
        return (self.end - self.start).total_seconds()

    @property
    def identity(self) -> tuple[str, str, str, datetime, datetime, str, str]:
        return (self.metric, self.unit, self.population, self.start, self.end, self.source, self.kind)


@dataclass(frozen=True)
class Comparison:
    comparable: bool
    reasons: tuple[str, ...]
    difference: float | None = None
    ratio: float | None = None


@dataclass(frozen=True)
class Total:
    """The sum of additive measurements. `complete` is False when any was missing or the combination was refused; `value` is the sum of what was measured
    (None when nothing was), never a sum with gaps read as zero."""

    value: float | None
    complete: bool
    missing: tuple[str, ...]
    reasons: tuple[str, ...]
    used: int


def current(measurements: Sequence[Measurement]) -> list[Measurement]:
    """The measurements as they stand after corrections: for each identity only the highest revision, in the order first seen. A later revision that is
    missing is a retraction of the value, not a zero: it replaces the earlier value with a missing one."""
    best: dict[tuple[str, str, str, datetime, datetime, str, str], Measurement] = {}
    order: list[tuple[str, str, str, datetime, datetime, str, str]] = []
    for item in measurements:
        key = item.identity
        if key not in best:
            order.append(key)
            best[key] = item
        elif item.revision > best[key].revision:
            best[key] = item
    return [best[key] for key in order]


def compare(before: Measurement, after: Measurement) -> Comparison:
    """`after` against `before`, only when they are the same thing over intervals of the same length. A missing value on either side is not comparable."""
    reasons: list[str] = []
    if before.metric != after.metric:
        reasons.append(METRIC_DIFFERS)
    if before.unit != after.unit:
        reasons.append(UNIT_DIFFERS)
    if before.population != after.population:
        reasons.append(POPULATION_DIFFERS)
    if before.kind != after.kind:
        reasons.append(KIND_DIFFERS)
    if before.seconds != after.seconds:
        reasons.append(INTERVAL_LENGTH_DIFFERS)
    if before.value is None or after.value is None:
        reasons.append(VALUE_MISSING)
    if reasons:
        return Comparison(False, tuple(reasons))
    assert before.value is not None and after.value is not None
    ratio = None if before.value == 0 else after.value / before.value
    return Comparison(True, (), after.value - before.value, ratio)


def combine(measurements: Sequence[Measurement]) -> Total:
    """The sum of measurements of one metric, unit and population over intervals that do not overlap. Cumulative and unique values are refused. Corrections
    are applied first. A missing value is named, not counted, and makes the total incomplete."""
    items = current(measurements)
    if not items:
        return Total(None, False, (), (NOTHING_TO_COMBINE,), 0)
    reasons: list[str] = []
    first = items[0]
    if any(item.kind != "INCREMENTAL" for item in items):
        reasons.append(NOT_ADDITIVE)
    if any(item.metric != first.metric for item in items):
        reasons.append(METRIC_DIFFERS)
    if any(item.unit != first.unit for item in items):
        reasons.append(UNIT_DIFFERS)
    if any(item.population != first.population for item in items):
        reasons.append(POPULATION_DIFFERS)
    ordered = sorted(items, key=lambda item: (item.start, item.end))
    if any(later.start < earlier.end for earlier, later in pairwise(ordered)):
        reasons.append(INTERVALS_OVERLAP)
    if reasons:
        return Total(None, False, (), tuple(dict.fromkeys(reasons)), 0)
    measured = [item.value for item in items if item.value is not None]
    missing = tuple(f"{item.start.isoformat()}/{item.end.isoformat()}" for item in items if item.value is None)
    return Total(sum(measured) if measured else None, not missing, missing, (), len(measured))


__all__ = [
    "INTERVALS_OVERLAP",
    "KINDS",
    "NOTHING_TO_COMBINE",
    "NOT_ADDITIVE",
    "Comparison",
    "Measurement",
    "Total",
    "combine",
    "compare",
    "current",
]

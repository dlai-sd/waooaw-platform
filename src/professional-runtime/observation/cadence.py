# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1 (WC229-R017: supported incremental metrics collected daily, receipts reconciled, anomalies flagged, no mandatory model call or owner message)
# Constitutional basis: C-049, C-059, C-063
"""The daily collection of measured values.

Deliberately without a model port and without an owner-message port: collecting a number, recording it against the ledger and noticing that it is unusual are
deterministic acts, so nothing here can call a model or message the owner. Only incremental metrics are collected (a cumulative count or a count of unique
things cannot be summed or compared per day), a value the source does not give is recorded as missing and never as zero, a day is collected once, and a
recording the ledger did not acknowledge stays pending and is retried on the next run instead of being reported as recorded.
"""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Protocol

MINIMUM_HISTORY = 7
ANOMALY_DEVIATIONS = 3.5
NOT_INCREMENTAL = "NOT_INCREMENTAL"
SOURCE_DOWN = "SOURCE_DOWN"
VALUE_MISSING = "VALUE_MISSING"
RECORD_NOT_ACKNOWLEDGED = "RECORD_NOT_ACKNOWLEDGED"


@dataclass(frozen=True)
class Target:
    """One thing to collect: a metric of a source for a population, with its unit and kind."""

    relationship_id: str
    source: str
    metric: str
    unit: str
    population: str
    kind: str = "INCREMENTAL"


class SourcePort(Protocol):  # pragma: no cover
    def read(self, target: Target, day: date) -> Mapping[str, Any]:
        """`{"value": number | None, "receipt": str}` for that day; raises on a source that is down."""
        ...


class LedgerPort(Protocol):  # pragma: no cover
    def history(self, target: Target, days: int) -> Sequence[float]: ...

    def record(self, target: Target, day: date, value: float | None, receipt: str) -> bool:
        """True only when the ledger acknowledged the record; recording the same day again changes nothing."""
        ...


@dataclass
class Collected:
    recorded: list[tuple[str, date]] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)
    pending: list[tuple[str, str]] = field(default_factory=list)
    anomalies: list[dict[str, Any]] = field(default_factory=list)


def anomaly(history: Sequence[float], value: float) -> dict[str, Any] | None:
    """The value against the median and the median absolute deviation of its own recent days. With too little history, or a history that never varied
    (no scale to judge against), nothing is flagged: an unknown scale is not an anomaly."""
    if len(history) < MINIMUM_HISTORY:
        return None
    middle = statistics.median(history)
    spread = statistics.median(abs(point - middle) for point in history)
    if spread == 0:
        return None
    score = 0.6745 * (value - middle) / spread
    if abs(score) < ANOMALY_DEVIATIONS:
        return None
    return {"direction": "HIGH" if score > 0 else "LOW", "value": value, "median": middle, "score": round(score, 2)}


class DailyCollector:
    def __init__(self, source: SourcePort, ledger: LedgerPort) -> None:
        self._source = source
        self._ledger = ledger
        self._done: set[tuple[str, str, str, date]] = set()

    def collect(self, targets: Sequence[Target], day: date) -> Collected:
        out = Collected()
        for target in targets:
            key = (target.relationship_id, target.source, target.metric, day)
            if target.kind != "INCREMENTAL":
                out.skipped.append((target.metric, NOT_INCREMENTAL))
                continue
            if key in self._done:
                continue
            try:
                read = self._source.read(target, day)
            except Exception:
                out.pending.append((target.metric, SOURCE_DOWN))
                continue
            raw = read.get("value")
            value = float(raw) if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw == raw else None
            receipt = str(read.get("receipt") or "")
            if not receipt:
                out.pending.append((target.metric, RECORD_NOT_ACKNOWLEDGED))
                continue
            if not self._ledger.record(target, day, value, receipt):
                out.pending.append((target.metric, RECORD_NOT_ACKNOWLEDGED))
                continue
            self._done.add(key)
            out.recorded.append((target.metric, day))
            if value is None:
                out.skipped.append((target.metric, VALUE_MISSING))
                continue
            flagged = anomaly(self._ledger.history(target, 28), value)
            if flagged is not None:
                out.anomalies.append({"metric": target.metric, "source": target.source, "day": day.isoformat(), **flagged})
        return out


def day_window(day: date) -> tuple[datetime, datetime]:
    """The interval a day's value covers, as the ledger records a window."""
    start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    return start, start + timedelta(days=1)


__all__ = ["Collected", "DailyCollector", "Target", "anomaly", "day_window"]

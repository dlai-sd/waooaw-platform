"""WC229-R017: daily collection of incremental metrics, receipts reconciled, anomalies flagged, with no model call and no owner message."""

import inspect
from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any

from observation import cadence
from observation.cadence import DailyCollector, Target, anomaly, day_window

TARGET = Target("rel-1", "gbp", "calls", "count", "all_callers")
DAY = date(2026, 12, 20)


class Source:
    def __init__(self, values: dict[date, float | None], down: bool = False) -> None:
        self.values, self.down, self.calls = values, down, 0

    def read(self, target: Target, day: date) -> Mapping[str, Any]:
        self.calls += 1
        if self.down:
            raise RuntimeError("source unreachable")
        return {"value": self.values.get(day), "receipt": f"rcpt-{day}"}


class Ledger:
    def __init__(self, history: list[float], acknowledge: bool = True) -> None:
        self.rows: dict[date, float | None] = {}
        self._history, self.acknowledge = history, acknowledge

    def history(self, target: Target, days: int) -> list[float]:
        return self._history

    def record(self, target: Target, day: date, value: float | None, receipt: str) -> bool:
        if not self.acknowledge:
            return False
        self.rows.setdefault(day, value)
        return True


def test_a_day_is_collected_once_recorded_with_its_receipt_and_nothing_can_call_a_model_or_message_the_owner() -> None:
    source, ledger = Source({DAY: 12}), Ledger([10, 11, 12, 10, 11, 12, 11])
    collector = DailyCollector(source, ledger)
    first = collector.collect([TARGET], DAY)
    again = collector.collect([TARGET], DAY)
    assert first.recorded == [("calls", DAY)] and ledger.rows == {DAY: 12} and again.recorded == [] and source.calls == 1
    parameters = set(inspect.signature(DailyCollector.__init__).parameters) - {"self"}
    assert parameters == {"source", "ledger"} and not any(
        word in inspect.getsource(cadence).lower() for word in ("model_port", "notify(", "send_message")
    )


def test_an_unusual_value_is_flagged_only_against_a_history_that_gives_a_scale() -> None:
    steady = [10.0, 11.0, 12.0, 10.0, 11.0, 12.0, 11.0, 10.0]
    flagged = anomaly(steady, 40)
    assert flagged is not None and flagged["direction"] == "HIGH"
    assert anomaly(steady, 11) is None and anomaly(steady[:3], 40) is None and anomaly([5.0] * 10, 40) is None
    low = DailyCollector(Source({DAY: 0}), Ledger(steady)).collect([TARGET], DAY)
    assert low.anomalies and low.anomalies[0]["direction"] == "LOW"


def test_a_missing_value_is_recorded_missing_never_zero_and_a_down_source_or_unacknowledged_record_stays_pending() -> None:
    ledger = Ledger([])
    missing = DailyCollector(Source({DAY: None}), ledger).collect([TARGET], DAY)
    assert ledger.rows == {DAY: None} and ("calls", "VALUE_MISSING") in missing.skipped
    down = DailyCollector(Source({}, down=True), Ledger([])).collect([TARGET], DAY)
    assert down.pending == [("calls", "SOURCE_DOWN")] and down.recorded == []
    retry = Ledger([], acknowledge=False)
    collector = DailyCollector(Source({DAY: 5}), retry)
    assert collector.collect([TARGET], DAY).pending == [("calls", "RECORD_NOT_ACKNOWLEDGED")]
    retry.acknowledge = True
    assert collector.collect([TARGET], DAY).recorded == [("calls", DAY)]


def test_cumulative_and_unique_metrics_are_not_collected_per_day_and_the_window_is_one_whole_day() -> None:
    source = Source({DAY: 3})
    out = DailyCollector(source, Ledger([])).collect(
        [Target("rel-1", "gbp", "followers", "count", "all", kind="CUMULATIVE")], DAY
    )
    assert out.skipped == [("followers", "NOT_INCREMENTAL")] and source.calls == 0
    start, end = day_window(DAY)
    assert end - start == timedelta(days=1)

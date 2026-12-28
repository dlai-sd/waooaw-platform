# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.2 (WC229-R018: before and after only on equal metric, unit, population and window)
# Constitutional basis: C-059, C-062
"""Before-and-after rows for the performance report, from the governed ledger's reconciled results.

Only a result the ledger recorded with its population and observation window can be compared; the rules themselves are the shared
`runtime_contract.measurement`. A result without them (a legacy count) is never a comparable figure: the report says the window is unknown and shows no
change. Nothing here is read from the owner's free-text counts.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from runtime_contract.measurement import Measurement, compare

from .skill_support_d import build_row
from .skill_wave3_common import is_number

WINDOW_UNKNOWN = "WINDOW_UNKNOWN"
NOT_ENOUGH_PERIODS = "NOT_ENOUGH_PERIODS"


def _time(raw: Any) -> datetime | None:
    if not isinstance(raw, str):
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _text(raw: Any) -> str:
    return raw.strip() if isinstance(raw, str) else ""


_NAME = re.compile(r"[a-z][a-z0-9_]{2,63}")
_LABEL = re.compile(r"[A-Za-z][A-Za-z0-9_ ]{0,31}")


def _safe(metric: str, ident: str, unit: str, population: str) -> bool:
    """What reaches a report row from the ledger is a closed name, never free text: a metric, unit, population or id that is not is dropped as not comparable,
    so an instruction hidden in a ledger field cannot reach the owner's report (WC229-R032)."""
    return (
        bool(_NAME.fullmatch(metric))
        and bool(_LABEL.fullmatch(unit or "x"))
        and bool(_LABEL.fullmatch(population or "x"))
        and len(ident) <= 128
        and ident.isprintable()
    )


def comparison_rows(
    reconciliations: Sequence[Mapping[str, Any]], index: dict[str, dict[str, str]], as_of: str
) -> list[dict[str, Any]]:
    """One row per metric the ledger holds a reconciled result for. A change is shown only between the two latest comparable windows; otherwise the row
    reads "Not measured" and names why."""
    series: dict[tuple[str, str, str], list[tuple[Measurement, str]]] = {}
    legacy: set[str] = set()
    for entry in reconciliations:
        metric = _text(entry.get("metric"))
        ident = _text(entry.get("predictionId")) or _text(entry.get("id"))
        value = entry.get("value", entry.get("actual"))
        if not metric or not ident or not is_number(value):
            continue
        unit, population = _text(entry.get("unit")), _text(entry.get("population"))
        if not _safe(metric, ident, unit, population):
            continue
        start, end = _time(entry.get("windowStart")), _time(entry.get("windowEnd"))
        if not unit or not population or start is None or end is None or not end > start:
            legacy.add(metric)
            continue
        item = Measurement(metric, unit, population, start, end, float(value), source="ledger")
        series.setdefault((metric, unit, population), []).append((item, ident))
    rows: list[dict[str, Any]] = []
    for metric in sorted(legacy - {key[0] for key in series}):
        rows.append(_unmeasured(metric, as_of, (WINDOW_UNKNOWN,)))
    for (metric, unit, population), found in sorted(series.items()):
        ordered = sorted(found, key=lambda pair: pair[0].end)
        if metric in legacy:
            # A result of this metric with no window exists beside these: the comparison rests only on the windowed ones, and says so.
            note: tuple[str, ...] = (WINDOW_UNKNOWN,)
        else:
            note = ()
        if len(ordered) < 2:
            rows.append(_unmeasured(metric, as_of, (NOT_ENOUGH_PERIODS, *note)))
            continue
        (before, before_id), (after, after_id) = ordered[-2], ordered[-1]
        verdict = compare(before, after)
        if not verdict.comparable or verdict.difference is None:
            rows.append(_unmeasured(metric, as_of, verdict.reasons))
            continue
        for ident, when in ((before_id, before.end), (after_id, after.end)):
            index.setdefault(ident, {"id": ident, "provenance": "OBSERVED", "observedAt": when.isoformat()[:40]})
        rows.append(
            build_row(
                metric=f"{metric}_change", value=round(verdict.difference, 4), unit=unit, source="improvement_ledger",
                method="ledger_before_after", window=f"{before.start.date()}..{after.end.date()}", provenance="OBSERVED",
                observed_at=after.end.isoformat()[:40], confidence="medium", evidence_ids=[before_id, after_id],
                limitations=note, population=population,
            )
        )  # fmt: skip
    return rows


def _unmeasured(metric: str, as_of: str, reasons: tuple[str, ...]) -> dict[str, Any]:
    return build_row(
        metric=f"{metric}_change", value=None, unit="count", source="improvement_ledger", method="not_read", window="unknown",
        provenance="NOT_AVAILABLE", observed_at=as_of, confidence="low", evidence_ids=[], limitations=tuple(reasons), state="NOT_COMPARABLE",
    )  # fmt: skip


__all__ = ["NOT_ENOUGH_PERIODS", "WINDOW_UNKNOWN", "comparison_rows"]

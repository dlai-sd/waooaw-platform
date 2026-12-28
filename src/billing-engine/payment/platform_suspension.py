# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (the credit owed for a suspension the platform caused, from its recorded start and end)
# Constitutional basis: C-034, C-038, C-059
"""A suspension the platform caused, read from its append-only start and end events.

Each suspension is a start and, once it is over, an end. A suspension with no end yet is still running and is counted up to the moment asked about; one with an end but no start is
not a suspension at all (it is reported as unmatched, never guessed). The credit for each is the pro-rata fee of the time beyond its own first 24 hours, to the second, inside the
period (`prorata.platform_suspension_credit_paise`), and the credits of one period together never exceed the fee that was not already refunded. This computes an amount; whether a
credit is issued, and as what, waits for the counsel-gated credit mechanism (WC230-S07), so nothing here writes anything.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from payment.prorata import platform_suspension_credit_paise
from wallet.entity_models import as_utc


@dataclass(frozen=True)
class SuspensionWindow:
    suspension_id: str
    started_at: datetime
    ended_at: datetime | None  # None: still running


def windows_from_events(events: Iterable[Mapping[str, Any]]) -> tuple[list[SuspensionWindow], list[str]]:
    """The suspensions and the ids that cannot be one: an end with no start, or an end not after its start."""
    starts: dict[str, datetime] = {}
    ends: dict[str, datetime] = {}
    for event in events:
        target = starts if event["event"] == "STARTED" else ends
        target.setdefault(str(event["suspension_id"]), as_utc(event["occurred_at"]))
    unmatched = sorted(sid for sid, ended in ends.items() if sid not in starts or ended <= starts[sid])
    windows = [SuspensionWindow(sid, started, ends.get(sid) if sid not in unmatched else None) for sid, started in starts.items() if sid not in unmatched]
    return sorted(windows, key=lambda window: (window.started_at, window.suspension_id)), unmatched


def credit_due_paise(
    events: Iterable[Mapping[str, Any]],
    fee_paid_paise: int,
    refunded_fee_paise: int,
    period_start: datetime,
    period_end: datetime,
    as_of: datetime,
) -> tuple[int, list[str]]:
    """The credit owed for the period, and the unmatched suspension ids. A running suspension counts up to `as_of`."""
    windows, unmatched = windows_from_events(events)
    total = sum(
        platform_suspension_credit_paise(fee_paid_paise, refunded_fee_paise, period_start, period_end, window.started_at, window.ended_at or as_utc(as_of))
        for window in windows
    )
    return min(total, max(fee_paid_paise - refunded_fee_paise, 0)), unmatched


__all__ = ["SuspensionWindow", "credit_due_paise", "windows_from_events"]

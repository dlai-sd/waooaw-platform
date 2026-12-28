# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (the credit owed for a suspension the platform caused, from its recorded start and end)
# Constitutional basis: C-034, C-038, C-059
"""A suspension the platform caused, read from its append-only start and end events.

Each suspension is a start and, once it is over, an end. A suspension with no end yet is still running and is counted up to the moment asked about; one with an end but no start is
not a suspension at all (it is reported as unmatched, never guessed). The credit is the pro-rata fee, to the second, of the suspended time beyond the free 24 hours, inside the period, and the credits of one period together never exceed the fee
that was not already refunded.

WHICH 24 HOURS is not settled by the accepted wording ("a platform suspension beyond 24 hours is credited", WD-03, WC230-R006, CM-20): it does not say whether the free allowance is
per incident or cumulative over the period. This module therefore takes the mode as a required argument and has NO default, so no commercial policy is established by a silent
choice; the question is recorded for the Founder (WD-55 question). It computes an amount; whether a credit is issued, and as what, waits for the counsel-gated credit mechanism
(WC230-S07), so nothing here writes anything.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from payment.prorata import PLATFORM_SUSPENSION_FREE_SECONDS, period_seconds, platform_suspension_credit_paise, prorated_share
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


PER_INCIDENT = "PER_INCIDENT"
CUMULATIVE = "CUMULATIVE"
MODES = (PER_INCIDENT, CUMULATIVE)


def credit_due_paise(
    events: Iterable[Mapping[str, Any]],
    fee_paid_paise: int,
    refunded_fee_paise: int,
    period_start: datetime,
    period_end: datetime,
    as_of: datetime,
    *,
    mode: str,
) -> tuple[int, list[str]]:
    """The credit owed for the period, and the unmatched suspension ids. A running suspension counts up to `as_of`. `mode` is PER_INCIDENT (each suspension has its own free 24 hours) or
    CUMULATIVE (one free 24 hours for all the suspended time of the period, overlapping time counted once); there is deliberately no default."""
    if mode not in MODES:
        raise ValueError("SUSPENSION_ALLOWANCE_MODE_REQUIRED")
    windows, unmatched = windows_from_events(events)
    unrefunded = max(fee_paid_paise - refunded_fee_paise, 0)
    start, end = as_utc(period_start), as_utc(period_end)
    if mode == PER_INCIDENT:
        total = sum(
            platform_suspension_credit_paise(fee_paid_paise, refunded_fee_paise, start, end, window.started_at, window.ended_at or as_utc(as_of))
            for window in windows
        )
        return min(total, unrefunded), unmatched
    inside = sorted(
        (max(window.started_at, start), min(window.ended_at or as_utc(as_of), end)) for window in windows
    )
    seconds, reach = 0, start
    for begin, finish in inside:
        begin = max(begin, reach)
        if finish > begin:
            seconds += int((finish - begin).total_seconds())
            reach = finish
    over = seconds - PLATFORM_SUSPENSION_FREE_SECONDS
    if over <= 0 or fee_paid_paise <= 0:
        return 0, unmatched
    return min(prorated_share(fee_paid_paise, over, period_seconds(start, end)), unrefunded), unmatched


__all__ = ["CUMULATIVE", "MODES", "PER_INCIDENT", "SuspensionWindow", "credit_due_paise", "windows_from_events"]

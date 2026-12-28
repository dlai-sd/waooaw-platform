# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (WC230-T11, T17)
# Constitutional basis: C-034, C-059
"""A suspension the platform caused: read from its start and end events, the first 24 hours free, the rest credited to the second, never beyond the fee not already refunded."""

from datetime import datetime, timedelta, timezone

import pytest

from payment.platform_suspension import CUMULATIVE, PER_INCIDENT, credit_due_paise, windows_from_events

START = datetime(2027, 1, 1, tzinfo=timezone.utc)
END = datetime(2027, 1, 31, tzinfo=timezone.utc)
FEE = 100_000


def event(sid: str, kind: str, at: datetime) -> dict[str, object]:
    return {"suspension_id": sid, "event": kind, "occurred_at": at}


def test_a_suspension_inside_the_free_day_earns_nothing_and_a_longer_one_is_credited_for_the_time_beyond_it_to_the_second() -> None:
    short = [event("s1", "STARTED", START + timedelta(days=2)), event("s1", "ENDED", START + timedelta(days=2, hours=20))]
    assert credit_due_paise(short, FEE, 0, START, END, END, mode=PER_INCIDENT)[0] == 0
    long = [event("s1", "STARTED", START + timedelta(days=2)), event("s1", "ENDED", START + timedelta(days=5))]
    credit, unmatched = credit_due_paise(long, FEE, 0, START, END, END, mode=PER_INCIDENT)
    assert credit == (FEE * 2 * 2 + 30) // 60 and unmatched == []  # two days of a thirty day period, rounded half up


def test_a_running_suspension_counts_up_to_the_moment_asked_and_an_end_with_no_start_is_reported_not_guessed() -> None:
    running = [event("s1", "STARTED", START + timedelta(days=2))]
    assert credit_due_paise(running, FEE, 0, START, END, START + timedelta(days=2, hours=23), mode=PER_INCIDENT)[0] == 0
    assert credit_due_paise(running, FEE, 0, START, END, START + timedelta(days=4), mode=PER_INCIDENT)[0] == FEE * 86400 // (30 * 86400)
    orphan = [event("s9", "ENDED", START + timedelta(days=3))]
    assert credit_due_paise(orphan, FEE, 0, START, END, END, mode=PER_INCIDENT) == (0, ["s9"])
    backwards = [event("s2", "STARTED", START + timedelta(days=5)), event("s2", "ENDED", START + timedelta(days=3))]
    assert windows_from_events(backwards) == ([], ["s2"])


def test_several_suspensions_are_each_given_their_own_free_day_and_together_never_exceed_the_unrefunded_fee() -> None:
    two = [
        event("a", "STARTED", START + timedelta(days=1)), event("a", "ENDED", START + timedelta(days=3)),
        event("b", "STARTED", START + timedelta(days=10)), event("b", "ENDED", START + timedelta(days=12)),
    ]  # fmt: skip
    each = FEE * 86400 // (30 * 86400)
    assert credit_due_paise(two, FEE, 0, START, END, END, mode=PER_INCIDENT)[0] == 2 * each
    assert credit_due_paise(two, FEE, FEE - 100, START, END, END, mode=PER_INCIDENT)[0] == 100
    assert credit_due_paise(two, 0, 0, START, END, END, mode=PER_INCIDENT)[0] == 0
    assert credit_due_paise([event("a", "STARTED", START - timedelta(days=9)), event("a", "ENDED", START + timedelta(days=2))], FEE, 0, START, END, END, mode=PER_INCIDENT)[0] == FEE * 86400 // (30 * 86400)  # only the part inside the period


def test_t18_allowance_mode_is_required_and_cumulative_counts_overlap_once():
    two = [
        event("a", "STARTED", START + timedelta(days=1)),
        event("a", "ENDED", START + timedelta(days=1, hours=20)),
        event("b", "STARTED", START + timedelta(days=5)),
        event("b", "ENDED", START + timedelta(days=5, hours=20)),
    ]
    assert credit_due_paise(two, FEE, 0, START, END, END, mode=PER_INCIDENT)[0] == 0
    assert credit_due_paise(two, FEE, 0, START, END, END, mode=CUMULATIVE)[0] == FEE * 16 * 3600 // (30 * 86400)
    overlap = [
        event("a", "STARTED", START + timedelta(days=1)),
        event("a", "ENDED", START + timedelta(days=2)),
        event("b", "STARTED", START + timedelta(days=1, hours=12)),
        event("b", "ENDED", START + timedelta(days=2, hours=12)),
    ]
    assert credit_due_paise(overlap, FEE, 0, START, END, END, mode=CUMULATIVE)[0] == 1667
    with pytest.raises(ValueError, match="SUSPENSION_ALLOWANCE_MODE_REQUIRED"):
        credit_due_paise(two, FEE, 0, START, END, END, mode="")

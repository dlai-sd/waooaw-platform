# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (WC230-T11: a platform suspension beyond 24 hours is credited)
# Constitutional basis: C-034, C-088
"""The amount of the platform-suspension credit. Pure arithmetic; recording and issuing it is the counsel-gated credit mechanism (WC230-S07), not this."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from payment.prorata import platform_suspension_credit_paise

START = datetime(2026, 12, 1, tzinfo=timezone.utc)
END = START + timedelta(days=30)
FEE = 118_000


def test_nothing_is_credited_for_a_suspension_of_24_hours_or_less() -> None:
    assert platform_suspension_credit_paise(FEE, 0, START, END, START + timedelta(days=2), START + timedelta(days=3)) == 0
    elapsed = START + timedelta(days=2, hours=5)
    assert platform_suspension_credit_paise(FEE, 0, START, END, START + timedelta(days=2), elapsed) == 0


def test_the_credit_is_the_pro_rata_fee_of_the_time_beyond_the_first_24_hours_to_the_second() -> None:
    credit = platform_suspension_credit_paise(FEE, 0, START, END, START + timedelta(days=2), START + timedelta(days=5))
    assert credit == 7_867  # three days suspended, the first day free: two days of 118,000 over 30 days, 7,866.67 rounded half up
    one_second_over = platform_suspension_credit_paise(FEE, 0, START, END, START, START + timedelta(days=1, seconds=1))
    assert one_second_over == 0  # 118,000 paise over 2,592,000 s rounds a single second down to zero


def test_only_the_part_inside_the_period_counts_and_the_credit_never_exceeds_the_fee_not_already_refunded() -> None:
    spills = platform_suspension_credit_paise(FEE, 0, START, END, END - timedelta(days=3), END + timedelta(days=10))
    assert spills == 7_867
    assert platform_suspension_credit_paise(FEE, FEE - 100, START, END, START, END) == 100
    assert platform_suspension_credit_paise(0, 0, START, END, START, END) == 0

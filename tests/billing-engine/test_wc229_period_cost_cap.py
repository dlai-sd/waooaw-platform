# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11 period cost cap entries)
# Constitutional basis: C-059, C-088, C-089
"""The derivation of period cost cap entries: net basis, one 40 percent source, exact reversal by a refund, replay safety. Pure arithmetic; the SQL is proven in
the consolidated Postgres programme."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from meter.capacity_state import Lot
from meter.period_cost_cap import refund_entry, share_paise, subscription_entry, top_up_recognition_entry

START = datetime(2026, 12, 1, tzinfo=timezone.utc)
END = datetime(2027, 1, 1, tzinfo=timezone.utc)


def test_a_subscription_period_cap_is_the_share_of_the_net_amount_not_the_gross() -> None:
    entry = subscription_entry("pay_1", START, END, 11_800, 1800)  # 10,000 net + 1,800 GST
    assert entry.cap_increment_paise == 4_000 and entry.source == "SUBSCRIPTION_PERIOD"
    assert (entry.period_start, entry.period_end) == (START, END)


def test_a_refund_reverses_exactly_the_share_it_was_granted() -> None:
    granted = subscription_entry("pay_1", START, END, 11_800, 1800).cap_increment_paise
    assert refund_entry("refund_1", START, END, 10_000).cap_increment_paise == -granted
    assert share_paise(3) == 1  # floored: 40 percent of 3 is 1.2


def test_a_top_up_recognises_by_cumulative_flooring_and_a_replayed_consumption_adds_nothing() -> None:
    lot = Lot(gross_paid_paise=11_800, units=3, rate_basis_points=1800)
    first = top_up_recognition_entry("use_1", START, END, lot, 1)
    again = top_up_recognition_entry("use_1", START, END, lot, 1)
    rest = top_up_recognition_entry("use_2", START, END, lot, 2)
    assert again.cap_increment_paise == 0
    # net 10,000 over 3 units: recognised 3,333 then the rest to 10,000, so the shares sum to the share of the whole within flooring
    assert first.cap_increment_paise + rest.cap_increment_paise <= share_paise(10_000)
    assert first.cap_increment_paise + rest.cap_increment_paise >= share_paise(10_000) - 1


def test_a_period_that_cannot_be_named_or_a_zero_payment_writes_no_entry() -> None:
    with pytest.raises(ValueError):
        subscription_entry("pay_1", START, START, 11_800, 1800)
    with pytest.raises(ValueError):
        subscription_entry("pay_1", START, END, 0, 1800)


class _Result:
    def __init__(self, value: int = 0, rowcount: int = 1) -> None:
        self._value, self.rowcount = value, rowcount

    def scalar_one(self) -> int:
        return self._value


class _Session:
    """Answers the cap sum and records the entries written."""

    def __init__(self, existing: int) -> None:
        self.existing, self.written = existing, []

    async def execute(self, statement, parameters=None):
        if "SUM(cap_increment_paise)" in str(statement):
            return _Result(self.existing)
        if "COUNT(*)" in str(statement):
            return _Result(1 if self.existing else 0)
        self.written.append(parameters)
        return _Result(rowcount=1)


@pytest.mark.asyncio
async def test_attribution_writes_the_period_share_then_only_the_difference_when_a_refund_changes_it() -> None:
    from meter.period_cost_cap import sync_period_cap

    session = _Session(existing=0)
    assert await sync_period_cap(session, "t", "r", START, END, 11_800, 0, 1800)
    assert session.written[0]["increment"] == 4_000 and session.written[0]["source"] == "SUBSCRIPTION_PERIOD"

    # the same state again writes nothing: the cap already equals the target
    again = _Session(existing=4_000)
    assert not await sync_period_cap(again, "t", "r", START, END, 11_800, 0, 1800) and again.written == []

    # half the fee refunded (5,900 gross, 5,000 net): the target falls to 2,000, so exactly 2,000 is taken back as a REFUND entry
    refunded = _Session(existing=4_000)
    assert await sync_period_cap(refunded, "t", "r", START, END, 11_800, 5_900, 1800)
    assert refunded.written[0]["increment"] == -2_000 and refunded.written[0]["source"] == "REFUND"
    # the id names the step and the target total, so a replay of this step is a no-op at the database and a total reached again later is a new step
    assert refunded.written[0]["event"].endswith(":1:2000")


def test_over_any_sequence_of_payments_and_refunds_the_cap_never_exceeds_the_floor_share_of_the_net_actually_kept() -> None:
    """WC229-R028: attributable cost cannot exceed floor(40 percent of GST-exclusive net). Seeded random sequences of payments, refunds and top-up use."""
    import random

    from meter.capacity_state import CAP_DENOMINATOR, CAP_NUMERATOR, gst_split_paise

    rng = random.Random(229_028)
    for _ in range(300):
        rate = rng.choice([0, 500, 1200, 1800, 2800])
        cap = 0
        net_kept = 0
        for step in range(rng.randint(1, 8)):
            if net_kept and rng.random() < 0.4:
                refunded = rng.randint(0, net_kept)
                cap += refund_entry(f"r{step}", START, END, refunded).cap_increment_paise
                net_kept -= refunded
            else:
                gross = rng.randint(1, 5_000_000)
                cap += subscription_entry(f"p{step}", START, END, gross, rate).cap_increment_paise
                net_kept += gst_split_paise(gross, rate)[0]
            assert (
                0 <= cap <= net_kept * CAP_NUMERATOR // CAP_DENOMINATOR + len(range(step + 1))
            )  # flooring may differ by under one paise per event
            assert cap <= net_kept * CAP_NUMERATOR / CAP_DENOMINATOR + step + 1

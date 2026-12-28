"""P6.1: a shared cost is attributed by actual usage, once. Authored with the implementation; executed in consolidated verification with the PostgreSQL harness."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from meter.shared_cost import attribute_by_usage

pytestmark = pytest.mark.asyncio
START, END = datetime(2026, 12, 1, tzinfo=timezone.utc), datetime(2027, 1, 1, tzinfo=timezone.utc)


async def test_the_shares_follow_actual_cost_add_up_and_replay_changes_nothing(session, cost_ledger, shares_of) -> None:
    first, second = uuid4(), uuid4()
    await cost_ledger(first, 300)  # harness helper: one platform_cost_ledger row in the period
    await cost_ledger(second, 100)
    assert await attribute_by_usage(session, event_id="commit-2026-12", total_paise=1000, period_start=START, period_end=END)
    assert await shares_of("commit-2026-12") == {first: 750, second: 250}
    assert not await attribute_by_usage(session, event_id="commit-2026-12", total_paise=1000, period_start=START, period_end=END)


async def test_a_period_with_no_usage_attributes_nothing(session) -> None:
    assert not await attribute_by_usage(session, event_id="commit-empty", total_paise=1000, period_start=START, period_end=END)

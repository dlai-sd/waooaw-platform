"""G-30 Reading B on real PostgreSQL: earmark in the reservation period, reversal there, recognition in the settlement period, all or nothing.
Authored with the implementation; executed in consolidated verification with the existing PostgreSQL harness (scripts/test-wc229-init-chain-postgres.sh)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import text

from meter.capacity_state import Lot
from meter.period_cost_cap import period_cap_paise
from meter.top_up_cap import Period, settle_earmark, write_earmark

pytestmark = pytest.mark.asyncio

P1 = Period(datetime(2026, 12, 1, tzinfo=timezone.utc), datetime(2027, 1, 1, tzinfo=timezone.utc))
P2 = Period(P1.end, P1.end + timedelta(days=31))


def _lot() -> Lot:
    return Lot(gross_paid_paise=11800, units=100)  # net 10,000


async def test_the_worked_example_nets_to_the_specified_cap(
    session,
) -> None:  # `session`, tenant and relationship come from the harness fixture
    tenant, relationship, reservation = uuid4(), uuid4(), uuid4()
    lot = _lot()
    await write_earmark(session, tenant, relationship, reservation, P1, lot, 10)
    assert await period_cap_paise(session, tenant, relationship, P1.start) == 400
    assert await settle_earmark(session, tenant, relationship, reservation, P1, P2, lot, "settle-1", 8) == "APPLIED"
    assert await period_cap_paise(session, tenant, relationship, P1.start) == 0
    assert await period_cap_paise(session, tenant, relationship, P2.start) == 320
    assert await settle_earmark(session, tenant, relationship, reservation, P1, P2, lot, "settle-1", 8) == "REPLAY"
    assert await period_cap_paise(session, tenant, relationship, P2.start) == 320


async def test_a_release_reverses_the_whole_earmark_and_recognises_nothing(session) -> None:
    tenant, relationship, reservation = uuid4(), uuid4(), uuid4()
    lot = _lot()
    await write_earmark(session, tenant, relationship, reservation, P1, lot, 10)
    assert await settle_earmark(session, tenant, relationship, reservation, P1, P1, lot, "release-1", 0) == "APPLIED"
    assert await period_cap_paise(session, tenant, relationship, P1.start) == 0
    assert lot.consumed_units == 0


async def test_the_step_is_refused_whole_when_the_reservation_period_would_lose_its_cost_cover(
    session, uncovered_exposure
) -> None:
    tenant, relationship, reservation = uuid4(), uuid4(), uuid4()
    lot = _lot()
    await write_earmark(session, tenant, relationship, reservation, P1, lot, 10)
    await uncovered_exposure(tenant, relationship, P1, 300)  # the harness writes a settled reservation of 300 paise in P1
    assert (
        await settle_earmark(session, tenant, relationship, reservation, P1, P2, lot, "settle-2", 8) == "GATED_CROSS_PERIOD"
    )  # settled cost already incurred in P1 would lose its cover: the Founder-gated conflict
    assert await period_cap_paise(session, tenant, relationship, P1.start) == 400
    assert await period_cap_paise(session, tenant, relationship, P2.start) == 0
    assert lot.consumed_units == 0


async def test_a_settlement_without_an_earmark_writes_nothing(session) -> None:
    tenant, relationship = uuid4(), uuid4()
    assert await settle_earmark(session, tenant, relationship, uuid4(), P1, P2, _lot(), "settle-3", 5) == "NO_EARMARK"
    assert (
        await session.execute(
            text("SELECT COUNT(*) FROM business.relationship_period_cost_cap_entries WHERE tenant_id=:t"), {"t": str(tenant)}
        )
    ).scalar_one() == 0


async def test_unresolved_exposure_is_held_for_retry_not_gated(session, unresolved_exposure) -> None:
    tenant, relationship, reservation = uuid4(), uuid4(), uuid4()
    lot = _lot()
    await write_earmark(session, tenant, relationship, reservation, P1, lot, 10)
    await unresolved_exposure(tenant, relationship, P1, 300)  # the harness writes a still-RESERVED reservation of 300 paise in P1
    assert await settle_earmark(session, tenant, relationship, reservation, P1, P2, lot, "settle-4", 8) == "HELD_EXPOSURE"
    assert await period_cap_paise(session, tenant, relationship, P1.start) == 400

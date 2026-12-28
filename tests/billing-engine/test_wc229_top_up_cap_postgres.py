# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.11 (WC229-R055; G-30 Reading B)
# Constitutional basis: C-023, C-059, C-088
"""Top-up funded reservations through the production reserve, settle and release path on PostgreSQL built from the whole init chain (WC229_INIT_CHAIN_URL).

The earmark is written in the reserve transaction; settling or releasing reverses it and recognises what was consumed, all or nothing. Caller-stated lot units are required."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_wc212_credit_guard_postgres import identity, seed
from test_wc229_period_cost_cap_postgres import ENFORCED, cap, world  # noqa: F401

pytestmark = pytest.mark.integration


def _funded(row: dict) -> SimpleNamespace:
    # the one component of the seed is declared as WORK_CAPACITY: a lot funds nothing else (G-31.1)
    return SimpleNamespace(**{**vars(ENFORCED), "TOPUP_FUNDING_ENABLED": True, "TOPUP_CAPACITY_COMPONENT_IDS": row["component"]})


async def _lot(sessions, row: dict):
    from meter.capacity_state import Lot
    from payment.topup_lot_store import TopUpLotStore

    lot_id = uuid4()
    async with sessions() as session, session.begin():
        await TopUpLotStore(session).create(
            lot_id, UUID(row["tenant"]), UUID(row["relationship"]), Lot(gross_paid_paise=11800, units=100, rate_basis_points=1800)
        )
    return lot_id


async def _cap_total(sessions, row: dict) -> int:
    from sqlalchemy import text

    async with sessions() as session:
        return int(
            (
                await session.execute(
                    text(
                        "SELECT COALESCE(SUM(cap_increment_paise),0) FROM business.relationship_period_cost_cap_entries WHERE relationship_id=:r"
                    ),
                    {"r": row["relationship"]},
                )
            ).scalar_one()
        )


def test_a_funded_settlement_nets_to_the_cap_increment_and_replays_to_nothing(world) -> None:  # noqa: F811
    from meter.allowance_service import OfferingAllowanceService
    from meter.top_up_funding import TopUpFunding

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 500)
        lot_id = await _lot(sessions, row)
        service = OfferingAllowanceService(sessions, _funded(row))
        who = identity(row, units_digest="a" * 64)
        receipt = await service.reserve(who, 3, top_up=TopUpFunding(lot_id))
        assert await _cap_total(sessions, row) == 500 + 120  # the earmark: 40 percent of 10,000 * 3 // 100
        evidence = uuid4()
        await service.settle(who, receipt.reservation_id, 3, evidence)
        assert await _cap_total(sessions, row) == 500 + 120  # reversed, then recognised once: the same increment, never twice
        await service.settle(who, receipt.reservation_id, 3, evidence)
        assert await _cap_total(sessions, row) == 500 + 120
        await engine.dispose()

    asyncio.run(run())


def test_a_release_gives_the_whole_earmark_back_and_consumes_nothing(world) -> None:  # noqa: F811
    from meter.allowance_service import OfferingAllowanceService
    from meter.top_up_funding import TopUpFunding

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 500)
        lot_id = await _lot(sessions, row)
        service = OfferingAllowanceService(sessions, _funded(row))
        who = identity(row, units_digest="b" * 64)
        receipt = await service.reserve(who, 3, top_up=TopUpFunding(lot_id))
        await service.release(who, receipt.reservation_id, uuid4())
        assert await _cap_total(sessions, row) == 500
        await engine.dispose()

    asyncio.run(run())


def test_a_lot_funds_only_a_declared_capacity_component_and_never_more_than_it_has_left(world) -> None:  # noqa: F811
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService
    from meter.top_up_funding import TopUpFunding

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 20_000)
        lot_id = await _lot(sessions, row)
        service = OfferingAllowanceService(sessions, _funded(row))
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_TOP_UP_UNAVAILABLE"):
            await service.reserve(identity(row, units_digest="d" * 64), 101, top_up=TopUpFunding(lot_id))  # the lot has 100 units
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_TOP_UP_COMPONENT_NOT_CAPACITY"):
            undeclared = SimpleNamespace(**{**vars(ENFORCED), "TOPUP_FUNDING_ENABLED": True})
            await OfferingAllowanceService(sessions, undeclared).reserve(
                identity(row, units_digest="f" * 64), 1, top_up=TopUpFunding(lot_id)
            )
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_TOP_UP_NOT_ENABLED"):
            await OfferingAllowanceService(sessions, ENFORCED).reserve(
                identity(row, units_digest="e" * 64), 1, top_up=TopUpFunding(lot_id)
            )
        await engine.dispose()

    asyncio.run(run())

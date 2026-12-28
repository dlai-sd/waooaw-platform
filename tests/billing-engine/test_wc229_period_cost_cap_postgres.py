# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.11 (WC229-R055; ADR-066 Addendum 1)
# Constitutional basis: C-023, C-059, C-088
"""The period cost cap enforced inside the real reserve-and-settle path against PostgreSQL built from the whole init chain (WC134_METER_POSTGRES_ADMIN_URL).

The service is the production OfferingAllowanceService; the seed rows are the WC-212 harness's own. Exposure is decided under one advisory lock per relationship and period, so
concurrent reservations of different digests cannot each pass on a stale total."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_wc212_credit_guard_postgres import _url, identity, seed

pytestmark = pytest.mark.integration
ENFORCED = SimpleNamespace(
    WALLET_AUTHORITY="LEGACY",
    DMA_RESERVATION_EXPIRY_ENABLED=True,
    DMA_RESERVATION_HOLD_MINUTES=15,
    DMA_CREDIT_ESTIMATE_ENABLED=True,
    PERIOD_COST_CAP_ENFORCED=True,
)
UNIT_PAISE = 100  # the seed component's raw cost per unit


@pytest.fixture
def world():
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    url = _url().replace("postgresql://", "postgresql+asyncpg://", 1)
    # the seed tables' foreign keys and triggers are off: the rows are this test's own, the cap logic under test is the service's
    engine = create_async_engine(url, connect_args={"server_settings": {"session_replication_role": "replica"}})
    return async_sessionmaker(engine, expire_on_commit=False), engine


async def cap(sessions, row: dict, paise: int, source: str = "SUBSCRIPTION_PERIOD") -> None:
    from sqlalchemy import text

    now = datetime.now(timezone.utc)
    async with sessions() as session, session.begin():
        await session.execute(
            text(
                "INSERT INTO business.relationship_period_cost_cap_entries (event_id, tenant_id, relationship_id, period_start, period_end, cap_increment_paise, source) "
                "VALUES (:e, :t, :r, :s, :end, :p, :source)"
            ),
            {
                "e": f"evt-{uuid4()}",
                "t": row["tenant"],
                "r": row["relationship"],
                "s": now - timedelta(days=1),
                "end": now + timedelta(days=29),
                "p": paise,
                "source": source,
            },
        )


def test_a_period_with_no_cap_entries_is_refused_never_unlimited(world) -> None:
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_PERIOD_CAP_UNSET"):
            await OfferingAllowanceService(sessions, ENFORCED).reserve(identity(row), 1)
        await engine.dispose()

    asyncio.run(run())


def test_concurrent_reservations_of_different_digests_cannot_each_pass_on_a_stale_total(world) -> None:
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 5 * UNIT_PAISE)
        service = OfferingAllowanceService(sessions, ENFORCED)
        outcomes = await asyncio.gather(
            *(service.reserve(identity(row, units_digest=f"{index:x}" * 64), 3) for index in range(1, 6)), return_exceptions=True
        )
        admitted = [outcome for outcome in outcomes if not isinstance(outcome, Exception)]
        refused = [
            outcome
            for outcome in outcomes
            if isinstance(outcome, AllowanceDenied) and str(outcome) == "ALLOWANCE_PERIOD_COST_CAP"
        ]
        assert len(admitted) == 1 and len(refused) == 4  # 3 units fit in a cap of 5; a second 3 never does
        await engine.dispose()

    asyncio.run(run())


def test_a_settled_reservation_counts_its_actual_so_the_unused_part_is_free_again(world) -> None:
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 5 * UNIT_PAISE)
        service = OfferingAllowanceService(sessions, ENFORCED)
        first_identity = identity(row, units_digest="a" * 64)
        first = await service.reserve(first_identity, 4)
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_PERIOD_COST_CAP"):
            await service.reserve(identity(row, units_digest="b" * 64), 2)  # 400 reserved + 200 > 500
        await service.settle(first_identity, first.reservation_id, 1, uuid4())  # only one unit was used
        await service.reserve(identity(row, units_digest="c" * 64), 4)  # 100 actual + 400 fits exactly
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_PERIOD_COST_CAP"):
            await service.reserve(identity(row, units_digest="d" * 64), 1)  # 500 held; one more does not fit
        await engine.dispose()

    asyncio.run(run())


def test_an_expired_reservation_keeps_its_exposure_until_a_late_settlement_records_the_actual(world) -> None:
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService
    from meter.reservation_sweeper import ReservationSweeper

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 5 * UNIT_PAISE)
        service = OfferingAllowanceService(sessions, ENFORCED)
        who = identity(row, units_digest="a" * 64)
        held = await service.reserve(who, 4)
        later = datetime.now(timezone.utc) + timedelta(minutes=16)
        assert (
            await ReservationSweeper(sessions, ENFORCED, now=lambda: later).run() >= 1
        )  # an expiry releases no allowance units...
        with pytest.raises(
            AllowanceDenied, match="ALLOWANCE_PERIOD_COST_CAP"
        ):  # ...but the unresolved exposure stays in the period (ADR-066 Addendum 1 point 12)
            await service.reserve(identity(row, units_digest="b" * 64), 2)
        assert await service.record_late_settlement(who, held.reservation_id, 1, uuid4()) is True
        # a late settlement means a provider call ran after expiry: the allocation is fenced for new admission (WC-212), by design and before any cap arithmetic
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_ADMISSION_FENCED"):
            await service.reserve(identity(row, units_digest="c" * 64), 2)
        await engine.dispose()

    asyncio.run(run())


def test_with_the_cap_not_enforced_the_reserve_behaves_as_before(world) -> None:
    from meter.allowance_service import OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)  # no cap entries at all
        off = SimpleNamespace(**{**vars(ENFORCED), "PERIOD_COST_CAP_ENFORCED": False})
        receipt = await OfferingAllowanceService(sessions, off).reserve(identity(row), 2)
        assert receipt.state == "RESERVED"
        await engine.dispose()

    asyncio.run(run())


def test_the_cap_follows_the_fee_through_a_refund_and_a_recapture_and_converges_every_time(world) -> None:
    from sqlalchemy import text

    from meter.period_cost_cap import sync_period_cap

    sessions, engine = world

    async def run() -> None:
        tenant, relationship = uuid4(), uuid4()
        start = datetime(2027, 1, 1, tzinfo=timezone.utc)
        end = datetime(2027, 1, 31, tzinfo=timezone.utc)

        async def total() -> int:
            async with sessions() as session:
                return int(
                    (
                        await session.execute(
                            text(
                                "SELECT COALESCE(SUM(cap_increment_paise), 0) FROM business.relationship_period_cost_cap_entries WHERE relationship_id=:r"
                            ),
                            {"r": str(relationship)},
                        )
                    ).scalar_one()
                )

        async def sync(fee: int, refunded: int) -> bool:
            async with sessions() as session, session.begin():
                return await sync_period_cap(session, tenant, relationship, start, end, fee, refunded, 1800)

        assert await sync(11_800, 0) and await total() == 4_000
        assert not await sync(11_800, 0) and await total() == 4_000  # the same state writes nothing
        assert await sync(11_800, 5_900) and await total() == 2_000  # half refunded
        assert (
            await sync(11_800, 0) and await total() == 4_000
        )  # the refund is reversed: the fee stands again (the same target total as the first write)
        assert await sync(11_800, 11_800) and await total() == 0  # fully refunded
        assert (
            await sync(11_800, 0) and await total() == 4_000
        )  # and recaptured once more: the cap converges to the fee every time
        await engine.dispose()

    asyncio.run(run())


def _period(tenant, relationship, fee: int):
    from payment.lifecycle import RelationshipPeriod

    start = datetime(2027, 2, 1, tzinfo=timezone.utc)
    return RelationshipPeriod(
        tenant,
        relationship,
        start,
        start + timedelta(days=30),
        uuid4(),
        fee,
        "ACTIVE",
        (),
        0,
        None,
        None,
        f"pay_{uuid4().hex[:8]}",
    )


def test_the_lifecycle_store_writes_the_cap_when_a_period_opens_and_follows_its_refunds_and_only_when_switched_on(
    world, monkeypatch
) -> None:
    from sqlalchemy import text

    from payment import lifecycle

    sessions, engine = world

    async def total(relationship) -> tuple[int, int]:
        async with sessions() as session:
            row = (
                await session.execute(
                    text(
                        "SELECT COALESCE(SUM(cap_increment_paise), 0), COUNT(*) FROM business.relationship_period_cost_cap_entries WHERE relationship_id=:r"
                    ),
                    {"r": str(relationship)},
                )
            ).one()
        return int(row[0]), int(row[1])

    async def run() -> None:
        tenant, relationship = uuid4(), uuid4()
        # switched off (the default): the period is recorded and no cap entry is written
        monkeypatch.setattr(lifecycle, "settings", SimpleNamespace(PERIOD_COST_CAP_WRITE_ENABLED=False))
        quiet = _period(tenant, uuid4(), 11_800)
        async with sessions() as session, session.begin():
            await lifecycle.PeriodStore(session).insert(quiet, datetime.now(timezone.utc))
        assert await total(quiet.relationship_id) == (0, 0)

        monkeypatch.setattr(lifecycle, "settings", SimpleNamespace(PERIOD_COST_CAP_WRITE_ENABLED=True))
        period = _period(tenant, relationship, 11_800)
        async with sessions() as session, session.begin():
            await lifecycle.PeriodStore(session).insert(period, datetime.now(timezone.utc))
        assert await total(relationship) == (4_000, 1)
        async with sessions() as session, session.begin():  # a replay of the same period inserts nothing and writes nothing
            await lifecycle.PeriodStore(session).insert(period, datetime.now(timezone.utc))
        assert await total(relationship) == (4_000, 1)
        async with sessions() as session, session.begin():  # a refund lowers the cap by exactly its share
            await lifecycle.PeriodStore(session).update(period, datetime.now(timezone.utc), refunded_fee_paise=5_900)
        assert await total(relationship) == (2_000, 2)
        await engine.dispose()

    asyncio.run(run())


def test_pausing_and_resuming_under_an_exhausted_allocation_deduct_nothing_and_call_no_reserve_or_settle(
    world, monkeypatch
) -> None:
    from sqlalchemy import text

    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService
    from payment import lifecycle

    sessions, engine = world

    async def counters(row) -> tuple:
        async with sessions() as session:
            allocation = (
                await session.execute(
                    text(
                        "SELECT reserved_units, settled_units, granted_units FROM business.offering_component_allocations WHERE allocation_id=:a"
                    ),
                    {"a": row["allocation"]},
                )
            ).one()
            reservations = (
                await session.execute(
                    text("SELECT COUNT(*) FROM business.offering_component_reservations WHERE relationship_id=:r"),
                    {"r": row["relationship"]},
                )
            ).scalar_one()
            costs = (
                await session.execute(
                    text("SELECT COUNT(*) FROM institutional.platform_cost_ledger WHERE relationship_id=:r"),
                    {"r": row["relationship"]},
                )
            ).scalar_one()
        return tuple(allocation), int(reservations), int(costs)

    async def run() -> None:
        row = await seed(sessions, granted=2)
        service = OfferingAllowanceService(sessions, ENFORCED.__class__(**{**vars(ENFORCED), "PERIOD_COST_CAP_ENFORCED": False}))
        await service.reserve(identity(row, units_digest="a" * 64), 2)  # the professional's work capacity is now fully reserved
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_EXHAUSTED"):
            await service.reserve(identity(row, units_digest="b" * 64), 1)
        before = await counters(row)

        async def forbidden(*args, **kwargs):  # an essential control must never reserve or settle professional work capacity
            raise AssertionError("an essential control touched the allowance")

        monkeypatch.setattr(OfferingAllowanceService, "reserve", forbidden)
        monkeypatch.setattr(OfferingAllowanceService, "settle", forbidden)
        monkeypatch.setattr(lifecycle, "settings", SimpleNamespace(PERIOD_COST_CAP_WRITE_ENABLED=False))
        tenant, relationship = __import__("uuid").UUID(row["tenant"]), __import__("uuid").UUID(row["relationship"])
        period = _period(tenant, relationship, 11_800)
        async with sessions() as session, session.begin():
            await lifecycle.PeriodStore(session).insert(period, datetime.now(timezone.utc))
        for status in ("PAUSED", "ACTIVE", "PAUSED"):  # pause, resume, pause: the lifecycle states the commands write
            async with sessions() as session, session.begin():
                await lifecycle.PeriodStore(session).update(period, datetime.now(timezone.utc), status=status)
        async with sessions() as session:
            state = (
                await session.execute(
                    text("SELECT status FROM business.relationship_periods WHERE relationship_id=:r"), {"r": row["relationship"]}
                )
            ).scalar_one()
        assert (
            state == "PAUSED" and await counters(row) == before
        )  # the controls worked; nothing was deducted, reserved, settled or attributed
        await engine.dispose()

    asyncio.run(run())


def test_a_provider_overrun_is_recorded_in_full_once_a_replay_adds_nothing_and_a_conflicting_replay_is_refused(world) -> None:
    from sqlalchemy import text

    from meter.allowance_service import AllowanceConflict, AllowanceDenied, OfferingAllowanceService

    sessions, engine = world

    async def ledger(row) -> list[tuple]:
        async with sessions() as session:
            result = await session.execute(
                text(
                    "SELECT raw_cost_inr_paise, marked_up_cost_inr_paise FROM institutional.platform_cost_ledger WHERE relationship_id=:r ORDER BY recorded_at"
                ),
                {"r": row["relationship"]},
            )
            return [tuple(item) for item in result]

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 50 * UNIT_PAISE)
        service = OfferingAllowanceService(sessions, ENFORCED)
        zero = identity(row, units_digest="c" * 64)
        attempt = await service.reserve(zero, 1)
        await service.settle(
            zero, attempt.reservation_id, 0, uuid4()
        )  # a failed attempt that cost nothing is still a recorded event
        assert [item[0] for item in await ledger(row)] == [0]
        held = identity(row, units_digest="a" * 64)
        reservation = await service.reserve(held, 2)
        evidence = uuid4()
        await service.settle(held, reservation.reservation_id, 5, evidence)  # the provider used 5 units against a hold for 2
        assert (await ledger(row))[-1][0] == 5 * UNIT_PAISE  # the actual cost is recorded in full, not clamped to what was held
        await service.settle(held, reservation.reservation_id, 5, evidence)  # a retry of the same settlement
        assert len(await ledger(row)) == 2  # counted once
        with pytest.raises(AllowanceConflict, match="ALLOWANCE_SETTLEMENT_CONFLICT"):
            await service.settle(held, reservation.reservation_id, 4, uuid4())  # a different claim never rewrites the record
        assert len(await ledger(row)) == 2
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_ADMISSION_FENCED"):
            await service.reserve(
                identity(row, units_digest="b" * 64), 2
            )  # the overrun is never hidden: admission stops until it is reviewed
        await engine.dispose()

    asyncio.run(run())

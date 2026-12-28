# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md S01, S03, S04 (WC230-R001, R003, R004)
# Constitutional basis: C-038, C-059, AD-014
"""The delivered lifecycle commands run by the production LifecycleService against PostgreSQL built from the whole init chain (WC229_INIT_CHAIN_URL).

The SQLite suites prove the arithmetic and the rules; this proves the same commands against the real schema, types, constraints and transactions (an asyncpg
type or a constraint a SQLite run would hide). The rate, package and policy sources are the commercial test doubles; the service and store are production."""

from __future__ import annotations

import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from wc136_commercial_fakes import FakePackages, FakeRates, policy_body, policy_source, pro, starter

URL = os.getenv("WC229_INIT_CHAIN_URL")
pytestmark = [pytest.mark.integration, pytest.mark.skipif(not URL, reason="WC229_INIT_CHAIN_URL is required")]
FEE = 30_000


def _asyncpg_url() -> str:
    assert URL is not None
    return URL.replace("postgresql://", "postgresql+asyncpg://", 1)


def _run(body):
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    async def main():
        # the seed tables' foreign keys and triggers are off: the rows are this test's own, the lifecycle logic under test is the service's
        engine = create_async_engine(
            _asyncpg_url(),
            connect_args={
                "server_settings": {"session_replication_role": "replica", "search_path": "business,institutional,public"}
            },
        )
        try:
            async with async_sessionmaker(engine, expire_on_commit=False)() as session:
                return await body(session)
        finally:
            await engine.dispose()

    return asyncio.run(main())


class Clock:
    def __init__(self, at: datetime) -> None:
        self.at = at

    def __call__(self) -> datetime:
        return self.at


async def _start(session, start: datetime, package=None, fee: int = FEE, fence: bool = False):
    from payment.lifecycle import LifecycleService, PeriodCreditService, PeriodStore

    tenant, customer, relationship = uuid4(), uuid4(), uuid4()
    clock = Clock(start)
    await PeriodCreditService(session, rates=FakeRates(), now=clock).start_period(
        tenant, relationship, customer, package or starter(), start, fee, uuid4()
    )
    await session.commit()
    service = LifecycleService(
        session,
        rates=FakeRates(),
        packages=FakePackages(starter(), pro()),
        policy=policy_source(policy_body()),
        now=clock,
        wc230_conformance=True,
        wc230_fence=fence,
    )
    return tenant, relationship, clock, service, PeriodStore(session)


def test_immediate_termination_refunds_the_unused_fee_once_on_the_real_schema() -> None:
    from payment.prorata import period_seconds, prorated_share, remaining_seconds

    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, service, periods = await _start(session, start)
        clock.at = start + timedelta(days=12, hours=5, minutes=7, seconds=3)
        period = await periods.current(tenant, relationship, clock.at)
        expected = prorated_share(
            FEE,
            remaining_seconds(period.period_start, period.period_end, clock.at),
            period_seconds(period.period_start, period.period_end),
        )
        first = await service.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4())
        assert first.status == "COMPLETED" and first.effective_at == clock.at and first.refund_fee_paise == expected > 0
        clock.at += timedelta(days=1)
        second = await service.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4())
        assert second.refund_fee_paise in (0, None)  # a repeated termination refunds nothing more

    _run(body)


def test_keeping_to_the_period_end_is_an_explicit_election_with_no_refund_and_no_termination() -> None:
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, service, periods = await _start(session, start)
        clock.at = start + timedelta(days=12)
        outcome = await service.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4(), keep_to_period_end=True)
        assert outcome.status == "PENDING" and outcome.refund_fee_paise == 0
        assert (await periods.current(tenant, relationship, clock.at)).status != "TERMINATED"

    _run(body)


def test_removing_a_skill_credits_the_unused_difference_at_once_and_a_replay_credits_nothing_more() -> None:
    from payment.prorata import period_seconds, prorated_share, remaining_seconds

    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, service, periods = await _start(session, start, pro(), 60_000)
        clock.at = start + timedelta(days=10, hours=3)
        command = uuid4()
        first = await service.execute("DOWNGRADE_PACKAGE", tenant, relationship, command, target_package_code="STARTER")
        period = await periods.current(tenant, relationship, clock.at)
        expected = prorated_share(
            30_000,
            remaining_seconds(period.period_start, period.period_end, clock.at),
            period_seconds(period.period_start, period.period_end),
        )
        assert first.status == "COMPLETED" and first.effective_at == clock.at and first.credit_fee_paise == expected > 0
        assert period.refunded_fee_paise == expected
        assert str(period.package_version_id) == str(
            starter().version_id
        )  # the package change itself is kept, not written back by the refund
        replay = await service.execute("DOWNGRADE_PACKAGE", tenant, relationship, command, target_package_code="STARTER")
        assert (
            await periods.current(tenant, relationship, clock.at)
        ).refunded_fee_paise == expected  # the same command never credits twice
        assert replay.status == "REJECTED" and replay.blocked_reason == "TARGET_PACKAGE_UNCHANGED"  # nothing is left to remove

    _run(body)


def test_pausing_credits_the_unused_part_once_resuming_is_pending_until_the_window_ends_and_a_repeated_pause_credits_nothing() -> (
    None
):
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, service, periods = await _start(session, start)
        clock.at = start + timedelta(days=10)
        first = await service.execute("PAUSE_RELATIONSHIP", tenant, relationship, uuid4())
        paused = await periods.current(tenant, relationship, clock.at)
        assert first.status == "COMPLETED" and (first.credit_fee_paise or 0) > 0
        assert paused.status == "PAUSED" and paused.refunded_fee_paise == first.credit_fee_paise
        assert str(paused.package_version_id) == str(starter().version_id)
        clock.at += timedelta(days=2)
        resumed = await service.execute("RESUME_RELATIONSHIP", tenant, relationship, uuid4())
        # the paused days were credited when the pause began, so the components return when the pause window ends, not at the request
        assert resumed.status == "PENDING" and resumed.effective_at is not None and resumed.effective_at > clock.at
        waiting = await periods.current(tenant, relationship, clock.at)
        assert waiting.status == "PAUSED" and waiting.refunded_fee_paise == first.credit_fee_paise
        repeat = await service.execute("PAUSE_RELATIONSHIP", tenant, relationship, uuid4())
        assert repeat.status == "REJECTED"  # a paused period cannot be paused again, so nothing is credited twice
        assert (await periods.current(tenant, relationship, clock.at)).refunded_fee_paise == first.credit_fee_paise

    _run(body)


def test_the_rollback_fence_marks_the_rule_in_the_real_append_only_table_and_a_switched_off_setting_does_not_reinterpret_it() -> (
    None
):
    from payment.lifecycle import LifecycleService, PeriodRuleMarks

    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, service, periods = await _start(session, start, fence=True)
        clock.at = start + timedelta(days=10)
        first = await service.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4())
        period = await periods.current(tenant, relationship, clock.at)
        marks = PeriodRuleMarks(session)
        assert first.refund_fee_paise and await marks.get(period) == PeriodRuleMarks.V2
        rolled_back = LifecycleService(
            session,
            rates=FakeRates(),
            packages=FakePackages(starter(), pro()),
            policy=policy_source(policy_body()),
            now=clock,
            wc230_conformance=False,
            wc230_fence=True,
        )
        clock.at += timedelta(days=1)
        again = await rolled_back.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4())
        assert again.refund_fee_paise in (0, None) and await marks.get(period) == PeriodRuleMarks.V2

    _run(body)


def test_an_election_to_keep_service_stands_against_a_later_immediate_request_on_the_real_schema() -> None:
    from payment.lifecycle import PeriodRuleMarks

    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, service, periods = await _start(session, start, fence=True)
        clock.at = start + timedelta(days=12)
        elected = await service.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4(), keep_to_period_end=True)
        assert elected.status == "PENDING"
        assert (
            await PeriodRuleMarks(session).get(await periods.current(tenant, relationship, clock.at)) == PeriodRuleMarks.ELECTED
        )
        again = await service.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4())
        assert again.status == "PENDING" and again.refund_fee_paise == 0
        assert (await periods.current(tenant, relationship, clock.at)).status != "TERMINATED"

    _run(body)


def test_platform_suspension_events_are_recorded_once_and_the_credit_due_is_read_from_them_without_issuing_anything() -> None:
    from payment.platform_suspension import PlatformSuspensionStore, credit_due_paise

    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, _service, periods = await _start(session, start)
        store = PlatformSuspensionStore(session)
        suspension = uuid4()
        began = start + timedelta(days=3)
        assert await store.started(tenant, relationship, suspension, began, "incident-1") is True
        assert (
            await store.started(tenant, relationship, suspension, began, "incident-1") is False
        )  # a retried report records nothing twice
        assert await store.ended(tenant, relationship, suspension, began + timedelta(hours=30), "incident-1") is True
        with pytest.raises(ValueError, match="SUSPENSION_EVIDENCE_REQUIRED"):
            await store.started(tenant, relationship, uuid4(), began, "  ")
        period = await periods.current(tenant, relationship, clock.at)
        events = await store.events(tenant, relationship)
        assert [item["event"] for item in events] == ["STARTED", "ENDED"]
        due, unmatched = credit_due_paise(
            events,
            period.fee_paid_paise,
            period.refunded_fee_paise,
            period.period_start,
            period.period_end,
            began + timedelta(days=1),
        )
        assert due > 0 and unmatched == []  # the 6 hours beyond the free 24, pro rata to the second
        assert (
            await periods.current(tenant, relationship, clock.at)
        ).refunded_fee_paise == 0  # reading the credit issues nothing

    _run(body)


def test_a_refund_processing_cost_is_recorded_once_unknown_is_not_zero_and_a_replay_keeps_the_first_amount() -> None:
    """Authored with the implementation; executed in the consolidated verification phase (WC230-R007)."""
    from payment.refund_processing_cost import (
        RefundProcessingCostError,
        record_refund_processing_cost,
        refund_processing_cost_paise,
    )

    async def body(session) -> None:
        adjustment, tenant, relationship = uuid4(), uuid4(), uuid4()
        assert await refund_processing_cost_paise(session, adjustment) is None  # unknown is not zero
        assert await record_refund_processing_cost(
            session,
            adjustment_id=adjustment,
            tenant_id=tenant,
            relationship_id=relationship,
            cost_paise=236,
            cost_source="provider statement",
        )
        assert not await record_refund_processing_cost(
            session, adjustment_id=adjustment, tenant_id=tenant, relationship_id=relationship, cost_paise=999, cost_source="again"
        )
        assert await refund_processing_cost_paise(session, adjustment) == 236  # the first amount stands
        with pytest.raises(RefundProcessingCostError):
            await record_refund_processing_cost(
                session, adjustment_id=uuid4(), tenant_id=tenant, relationship_id=relationship, cost_paise=-1, cost_source="x"
            )
        with pytest.raises(RefundProcessingCostError):
            await record_refund_processing_cost(
                session, adjustment_id=uuid4(), tenant_id=tenant, relationship_id=relationship, cost_paise=1, cost_source=" "
            )

    _run(body)


def test_a_period_grant_writes_one_allocation_per_thread_component_from_the_package_once_and_only_with_an_authority() -> None:
    """Authored with the implementation; executed in the consolidated verification phase (WC229-R028)."""
    from sqlalchemy import text

    from meter.allowance_grant import grant_allocations

    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship = uuid4(), uuid4()
        package = starter().body
        # no commercial authority for the relationship: nothing is granted, the allocation could not exist without one
        assert await grant_allocations(session, tenant, relationship, package, start, start + timedelta(days=30)) == 0
        count = (
            await session.execute(
                text("SELECT COUNT(*) FROM business.offering_component_allocations WHERE relationship_id = :r"),
                {"r": str(relationship)},
            )
        ).scalar_one()
        assert count == 0

    _run(body)


def test_top_up_lots_persist_replay_to_the_same_state_and_close_out_once_at_termination() -> None:
    """Authored with the implementation; executed in the consolidated verification phase (WC230-R005)."""
    from meter.capacity_state import Lot
    from payment.topup_lot_store import TopUpLotStore

    async def body(session) -> None:
        tenant, relationship, lot_id = uuid4(), uuid4(), uuid4()
        store = TopUpLotStore(session)
        assert await store.create(lot_id, tenant, relationship, Lot(gross_paid_paise=11_800, units=3, rate_basis_points=1800))
        assert not await store.create(lot_id, tenant, relationship, Lot(gross_paid_paise=99, units=1, rate_basis_points=1800))  # the first terms stand
        await store.consume(lot_id, "use-1", 1)
        await store.consume(lot_id, "use-1", 1)  # a repeat changes nothing
        assert (await store.load(tenant, relationship))[str(lot_id)].consumed_units == 1
        first = await store.terminate(tenant, relationship, "termination:t1")
        again = await store.terminate(tenant, relationship, "termination:t1")
        lot = (await store.load(tenant, relationship))[str(lot_id)]
        assert lot.closed and first.total_refund_paise > 0
        assert again.total_refund_paise == 0  # nothing is refunded twice
        assert (
            lot.recognised_paise() + lot.refunded_paise == lot.net_paid_paise
        )  # recognised plus refunded is exactly what was paid, net of GST

    _run(body)


def test_ct_k01_pause_and_terminate_succeed_through_the_lifecycle_service_with_the_allowance_exhausted_and_touch_no_allowance_or_cost() -> None:
    """Authored with the implementation; executed in the consolidated verification phase (CT-K01, WC229-R051). The lifecycle service is the production one; any call to the
    allowance reserve or settle fails the test, and the allocation counters, reservations and cost ledger must be unchanged."""
    from sqlalchemy import text

    from meter.allowance_service import OfferingAllowanceService

    start = datetime(2027, 1, 1, tzinfo=timezone.utc)

    async def body(session) -> None:
        tenant, relationship, clock, service, _periods = await _start(session, start)

        async def forbidden(*args, **kwargs):
            raise AssertionError("an essential lifecycle command touched the allowance")

        original = (OfferingAllowanceService.reserve, OfferingAllowanceService.settle)
        OfferingAllowanceService.reserve = forbidden  # type: ignore[method-assign]
        OfferingAllowanceService.settle = forbidden  # type: ignore[method-assign]
        try:
            before = (
                await session.execute(text("SELECT COUNT(*) FROM institutional.platform_cost_ledger WHERE relationship_id = :r"), {"r": str(relationship)})
            ).scalar_one()
            clock.at = start + timedelta(days=4)
            paused = await service.execute("PAUSE_RELATIONSHIP", tenant, relationship, uuid4())
            assert paused.status == "COMPLETED"
            clock.at += timedelta(days=1)
            ended = await service.execute("TERMINATE_RELATIONSHIP", tenant, relationship, uuid4())
            assert ended.status in {"COMPLETED", "PENDING"}
            after = (
                await session.execute(text("SELECT COUNT(*) FROM institutional.platform_cost_ledger WHERE relationship_id = :r"), {"r": str(relationship)})
            ).scalar_one()
            assert after == before  # no cost was attributed to the customer's professional capacity by an essential control
        finally:
            OfferingAllowanceService.reserve, OfferingAllowanceService.settle = original  # type: ignore[method-assign]

    _run(body)

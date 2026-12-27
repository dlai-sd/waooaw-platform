# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R001, WC230-R002
# Constitutional basis: C-038, C-059
"""WC-230 S01 and S02: under the conformance setting a termination ends service at the customer's request instant and refunds the unused fee pro rata to
the second; keeping service to the period end is an explicit election only. The delivered period-end rule stays when the setting is off."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import pytest_asyncio

sys.path.insert(0, str(Path(__file__).parent))

from payment.lifecycle import LifecycleService, PeriodCreditService, PeriodStore  # noqa: E402
from payment.prorata import period_seconds, prorated_share, remaining_seconds  # noqa: E402
from wc136_commercial_ddl import install  # noqa: E402
from wc136_commercial_fakes import (  # noqa: E402
    FakePackages,
    FakeRates,
    policy_body,
    policy_source,
    pro,
    starter,
)

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
TENANT = UUID("11111111-1111-4111-8111-111111111111")
CUSTOMER = UUID("22222222-2222-4222-8222-222222222222")
RELATIONSHIP = UUID("44444444-4444-4444-8444-444444444444")
FEE = 30_000
HIRE_EVIDENCE = UUID("77777777-7777-4777-8777-777777777777")


class _Clock:
    def __init__(self, at: datetime) -> None:
        self.at = at

    def __call__(self) -> datetime:
        return self.at


@pytest_asyncio.fixture
async def env(wallet_db):
    async with wallet_db() as session:
        await install(session)
        clock = _Clock(START)
        await PeriodCreditService(session, rates=FakeRates(), now=clock).start_period(
            TENANT, RELATIONSHIP, CUSTOMER, starter(), START, FEE, HIRE_EVIDENCE
        )
        yield SimpleNamespace(session=session, clock=clock)


def _service(env, *, conformance: bool) -> LifecycleService:
    return LifecycleService(
        env.session,
        rates=FakeRates(),
        packages=FakePackages(starter(), pro()),
        policy=policy_source(policy_body()),
        now=env.clock,
        wc230_conformance=conformance,
    )


async def _period(env):
    return await PeriodStore(env.session).current(TENANT, RELATIONSHIP, env.clock.at)


async def _expected_refund(env, at: datetime) -> int:
    period = await PeriodStore(env.session).current(TENANT, RELATIONSHIP, START)
    assert period is not None
    return prorated_share(
        FEE, remaining_seconds(period.period_start, period.period_end, at), period_seconds(period.period_start, period.period_end)
    )


@pytest.mark.asyncio
async def test_wc230_t01_immediate_termination_refunds_the_unused_fee_to_the_second(env) -> None:
    env.clock.at = START + timedelta(days=12, hours=5, minutes=7, seconds=3)
    outcome = await _service(env, conformance=True).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert outcome.status == "COMPLETED" and outcome.effective_at == env.clock.at
    assert outcome.refund_fee_paise == await _expected_refund(env, env.clock.at) > 0
    assert outcome.export_available_until == env.clock.at + timedelta(days=90)


@pytest.mark.asyncio
async def test_wc230_t22_boundaries_refund_everything_at_the_period_start_and_almost_nothing_at_the_end(env) -> None:
    outcome = await _service(env, conformance=True).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert outcome.refund_fee_paise == FEE


@pytest.mark.asyncio
async def test_wc230_t22b_one_second_before_the_period_end_rounds_half_up_once(env) -> None:
    period = await _period(env)
    env.clock.at = period.period_end - timedelta(seconds=1)
    outcome = await _service(env, conformance=True).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert outcome.refund_fee_paise == await _expected_refund(env, env.clock.at) == 0


@pytest.mark.asyncio
async def test_wc230_t04_continuing_to_the_period_end_is_an_explicit_election_with_no_refund(env) -> None:
    env.clock.at = START + timedelta(days=12)
    outcome = await _service(env, conformance=True).execute(
        "TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4(), keep_to_period_end=True
    )
    assert outcome.status == "PENDING" and outcome.refund_fee_paise == 0
    assert (await _period(env)).status != "TERMINATED"


@pytest.mark.asyncio
async def test_wc230_t02_a_repeated_termination_refunds_nothing_more(env) -> None:
    env.clock.at = START + timedelta(days=10)
    service = _service(env, conformance=True)
    first = await service.execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    env.clock.at = START + timedelta(days=11)
    second = await service.execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert first.refund_fee_paise and first.refund_fee_paise > 0
    assert second.refund_fee_paise in (0, None)


@pytest.mark.asyncio
async def test_the_delivered_period_end_rule_stays_when_the_setting_is_off(env) -> None:
    env.clock.at = START + timedelta(days=12)
    outcome = await _service(env, conformance=False).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert outcome.status == "PENDING" and outcome.refund_fee_paise == 0


@pytest.mark.asyncio
async def test_wc230_t06_an_unredeemed_pause_credit_is_refunded_as_money_at_termination(env) -> None:
    from payment.lifecycle import BillingAdjustments

    env.clock.at = START + timedelta(days=5)
    service = _service(env, conformance=True)
    paused = await service.execute("PAUSE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert paused.credit_fee_paise and paused.credit_fee_paise > 0
    env.clock.at = START + timedelta(days=6)
    outcome = await service.execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert outcome.refund_fee_paise is not None and outcome.refund_fee_paise >= paused.credit_fee_paise
    assert await BillingAdjustments(env.session, now=env.clock).available_credit_paise(TENANT, RELATIONSHIP) == 0


@pytest.mark.asyncio
async def test_wc230_t17_suspension_expires_only_the_period_allowance_and_never_a_paid_fee(env) -> None:
    from wallet.ledger import WalletLedger

    env.clock.at = START + timedelta(days=31)
    await _service(env, conformance=True).record_payment_failure(TENANT, RELATIONSHIP)
    env.clock.at = START + timedelta(days=34)
    assert await _service(env, conformance=True).suspend_expired_grace() == 1
    period = await _period(env)
    assert period.status == "SUSPENDED" and period.refunded_fee_paise == 0 and period.fee_paid_paise == FEE
    ledger = WalletLedger(env.session, now=env.clock)
    account = await ledger.find_account(TENANT, "SUBSCRIPTION", relationship_id=RELATIONSHIP)
    assert (await ledger.balance(account, env.clock.at)).available_paise == 0

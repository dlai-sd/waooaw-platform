# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R004
# Constitutional basis: C-038, C-059
"""WC-230 S04: under the conformance setting removing a skill (a downgrade) takes effect at once and the unused part of the price difference goes back
as money, pro rata to the second; the delivered next-period downgrade stays when the setting is off."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import pytest_asyncio

sys.path.insert(0, str(Path(__file__).parent))

from payment.lifecycle import LifecycleService, PeriodCreditService, PeriodStore
from payment.prorata import period_seconds, prorated_share, remaining_seconds
from wc136_commercial_ddl import install
from wc136_commercial_fakes import FakePackages, FakeRates, policy_body, policy_source, pro, starter

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
TENANT = UUID("11111111-1111-4111-8111-111111111111")
CUSTOMER = UUID("22222222-2222-4222-8222-222222222222")
RELATIONSHIP = UUID("44444444-4444-4444-8444-444444444444")
FEE = 60_000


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
            TENANT, RELATIONSHIP, CUSTOMER, pro(), START, FEE, UUID("77777777-7777-4777-8777-777777777777")
        )
        yield SimpleNamespace(session=session, clock=clock)


def _service(env, *, conformance: bool) -> LifecycleService:
    return LifecycleService(
        env.session,
        rates=FakeRates(),
        packages=FakePackages(pro(), starter()),
        policy=policy_source(policy_body()),
        now=env.clock,
        wc230_conformance=conformance,
    )


@pytest.mark.asyncio
async def test_wc230_t08_removing_a_skill_stops_billing_at_once_with_a_pro_rata_credit(env) -> None:
    env.clock.at = START + timedelta(days=10, hours=3)
    outcome = await _service(env, conformance=True).execute(
        "DOWNGRADE_PACKAGE", TENANT, RELATIONSHIP, uuid4(), target_package_code="STARTER"
    )
    period = await PeriodStore(env.session).current(TENANT, RELATIONSHIP, env.clock.at)
    expected = prorated_share(
        FEE * (60_000 - 30_000) // 60_000,
        remaining_seconds(period.period_start, period.period_end, env.clock.at),
        period_seconds(period.period_start, period.period_end),
    )
    assert outcome.status == "COMPLETED" and outcome.effective_at == env.clock.at
    assert outcome.credit_fee_paise == expected > 0
    assert period.refunded_fee_paise == expected
    assert (
        period.package_version_id == starter().version_id
    )  # the credit update must not write the old package back over the switch


@pytest.mark.asyncio
async def test_wc230_t08b_the_delivered_next_period_downgrade_stays_when_the_setting_is_off(env) -> None:
    env.clock.at = START + timedelta(days=10)
    outcome = await _service(env, conformance=False).execute(
        "DOWNGRADE_PACKAGE", TENANT, RELATIONSHIP, uuid4(), target_package_code="STARTER"
    )
    assert outcome.status == "PENDING"

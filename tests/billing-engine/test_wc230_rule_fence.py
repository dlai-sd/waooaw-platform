# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R010 (rollback fence: a decision taken under the corrected rule is not reinterpreted)
# Constitutional basis: C-034, C-038, C-059
"""The lifecycle rule that governed a termination is kept beside its period; a period decided under the corrected rule stays under it when the setting is
switched off or on again. The fence is off by default (WC230_LIFECYCLE_FENCE), so nothing here changes the delivered behaviour."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent))

from payment.lifecycle import LifecycleService, PeriodCreditService, PeriodRuleMarks, PeriodStore  # noqa: E402
from wc136_commercial_ddl import install  # noqa: E402
from wc136_commercial_fakes import FakePackages, FakeRates, policy_body, policy_source, pro, starter  # noqa: E402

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
        await session.execute(
            text(
                """CREATE TABLE business.relationship_period_rule_marks (
                    tenant_id TEXT NOT NULL, relationship_id TEXT NOT NULL, period_start TIMESTAMP NOT NULL,
                    rule_version TEXT NOT NULL, command_id TEXT NOT NULL, applied_at TIMESTAMP NOT NULL,
                    PRIMARY KEY (tenant_id, relationship_id, period_start)
                )"""
            )
        )
        clock = _Clock(START)
        await PeriodCreditService(session, rates=FakeRates(), now=clock).start_period(
            TENANT, RELATIONSHIP, CUSTOMER, starter(), START, FEE, HIRE_EVIDENCE
        )
        yield SimpleNamespace(session=session, clock=clock)


def _service(env, *, conformance: bool, fence: bool = True) -> LifecycleService:
    return LifecycleService(
        env.session,
        rates=FakeRates(),
        packages=FakePackages(starter(), pro()),
        policy=policy_source(policy_body()),
        now=env.clock,
        wc230_conformance=conformance,
        wc230_fence=fence,
    )


async def _mark(env) -> str | None:
    period = await PeriodStore(env.session).current(TENANT, RELATIONSHIP, env.clock.at)
    assert period is not None
    return await PeriodRuleMarks(env.session).get(period)


@pytest.mark.asyncio
async def test_an_election_to_keep_service_to_the_period_end_is_not_overridden_by_a_repeated_immediate_request(env) -> None:
    env.clock.at = START + timedelta(days=12)
    first = await _service(env, conformance=True).execute(
        "TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4(), keep_to_period_end=True
    )
    assert first.status == "PENDING" and await _mark(env) == PeriodRuleMarks.ELECTED

    again = await _service(env, conformance=True).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert again.status == "PENDING" and again.refund_fee_paise == 0  # the election stands; no silent immediate refund
    period = await PeriodStore(env.session).current(TENANT, RELATIONSHIP, env.clock.at)
    assert period is not None and period.status != "TERMINATED"


@pytest.mark.asyncio
async def test_an_immediate_termination_is_marked_and_a_rollback_does_not_refund_or_change_it_again(env) -> None:
    env.clock.at = START + timedelta(days=10)
    first = await _service(env, conformance=True).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert first.status == "COMPLETED" and first.refund_fee_paise and first.refund_fee_paise > 0
    assert await _mark(env) == PeriodRuleMarks.V2

    env.clock.at = START + timedelta(days=11)
    rolled_back = await _service(env, conformance=False).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert rolled_back.status == "COMPLETED" and rolled_back.refund_fee_paise in (0, None)
    assert await _mark(env) == PeriodRuleMarks.V2


@pytest.mark.asyncio
async def test_with_the_fence_off_nothing_is_marked_and_the_delivered_behaviour_is_unchanged(env) -> None:
    env.clock.at = START + timedelta(days=10)
    outcome = await _service(env, conformance=True, fence=False).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    assert outcome.status == "COMPLETED" and await _mark(env) is None

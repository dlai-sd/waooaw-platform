# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R008 (WC230-T13: pending terminations keep their scheduled end; nothing completed is altered)
# Constitutional basis: C-034, C-038, C-059
"""Selecting the pending terminations under the old rule is read-only and keeps every scheduled end; the election is offered only when it has been cleared."""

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

from payment.lifecycle import LifecycleService, PeriodCreditService, PeriodStore  # noqa: E402
from payment.lifecycle_migration import offer_for, pending_under_old_rule  # noqa: E402
from wc136_commercial_ddl import install  # noqa: E402
from wc136_commercial_fakes import FakePackages, FakeRates, policy_body, policy_source, pro, starter  # noqa: E402

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
TENANT = UUID("11111111-1111-4111-8111-111111111111")
CUSTOMER = UUID("22222222-2222-4222-8222-222222222222")
RELATIONSHIP = UUID("44444444-4444-4444-8444-444444444444")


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
            TENANT, RELATIONSHIP, CUSTOMER, starter(), START, 30_000, UUID("77777777-7777-4777-8777-777777777777")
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


async def _counts(env) -> tuple[int, ...]:
    counts = []
    for table in ("relationship_periods", "relationship_period_marks"):
        counts.append((await env.session.execute(text(f"SELECT count(*) FROM business.{table}"))).scalar_one())
    return tuple(counts)


@pytest.mark.asyncio
async def test_a_termination_scheduled_under_the_old_rule_is_selected_and_its_end_is_kept(env) -> None:
    env.clock.at = START + timedelta(days=12)
    await _service(env, conformance=False).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    period = await PeriodStore(env.session).current(TENANT, RELATIONSHIP, env.clock.at)
    assert period is not None and period.status != "TERMINATED"

    pending = await pending_under_old_rule(env.session, env.clock.at)
    assert [(p.relationship_id, p.scheduled_end) for p in pending] == [(RELATIONSHIP, period.period_end)]
    # no longer pending after its end
    assert await pending_under_old_rule(env.session, period.period_end + timedelta(seconds=1)) == []


@pytest.mark.asyncio
async def test_the_selection_writes_nothing_and_a_completed_termination_is_not_selected(env) -> None:
    env.clock.at = START + timedelta(days=12)
    await _service(env, conformance=False).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    before = await _counts(env)
    await pending_under_old_rule(env.session, env.clock.at)
    assert await _counts(env) == before

    # now ends at the request instant
    await _service(env, conformance=True).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    period = await PeriodStore(env.session).current(TENANT, RELATIONSHIP, env.clock.at)
    assert (period is None) or period.status == "TERMINATED"
    assert await pending_under_old_rule(env.session, env.clock.at) == []


@pytest.mark.asyncio
async def test_the_election_is_offered_only_when_it_has_been_cleared(env) -> None:
    env.clock.at = START + timedelta(days=12)
    await _service(env, conformance=False).execute("TERMINATE_RELATIONSHIP", TENANT, RELATIONSHIP, uuid4())
    termination = (await pending_under_old_rule(env.session, env.clock.at))[0]
    waiting = offer_for(termination, election_lawful=False)
    assert waiting.scheduled_end_kept and not waiting.election_available
    assert waiting.reason_unavailable == "ELECTION_AWAITING_COUNSEL"
    cleared = offer_for(termination, election_lawful=True)
    assert cleared.scheduled_end_kept and cleared.election_available and cleared.reason_unavailable is None

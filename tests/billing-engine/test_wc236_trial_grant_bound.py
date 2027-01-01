# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R002, R007 (the trial grant is the spending limit; finding B1)
# Constitutional basis: C-059 (Implementation Traceability)
"""The Rs 50 trial bound: a pricing lookup failure never credits the Rs 200 fallback, and the credited lot is what every reservation is held against.

The first group needs no database. The second group runs on real PostgreSQL (the repository's init chain applied to a throwaway database):
it skips unless WC236_DIAG_DATABASE_URL is set.
"""

from __future__ import annotations

import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from trial.service import TrialService
from wallet.entity_models import ReservationIdentity, WalletError
from wallet.ledger import WalletLedger
from wallet.platform_accounts import PlatformAccounts, PlatformGrant

URL_ENV = "WC236_DIAG_DATABASE_URL"
ON = SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=True)
FOUNDER_GRANT_PAISE = 5000


class _BrokenSession:
    """A session factory whose pricing read fails the way a dropped connection does."""

    def __call__(self) -> _BrokenSession:
        return self

    async def __aenter__(self) -> _BrokenSession:
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None

    async def execute(self, *_args: object, **_kwargs: object) -> None:
        raise OperationalError("SELECT", {}, Exception("connection reset"))


async def test_r002_a_pricing_lookup_error_under_wallet_authority_starts_no_trial_and_credits_no_fallback_lot() -> None:
    service = TrialService(session_factory=_BrokenSession(), settings=ON)  # type: ignore[arg-type]
    with pytest.raises(HTTPException) as refused:
        await service._lookup_trial_grant("DIGITAL_MARKETING_LOCAL_SERVICE", "1.0.0", fail_closed=True)
    assert refused.value.status_code == 503
    assert refused.value.detail["code"] == "TRIAL_GRANT_UNAVAILABLE"  # type: ignore[index]


async def test_r002_the_same_error_outside_wallet_authority_keeps_the_delivered_settings_fallback() -> None:
    service = TrialService(session_factory=_BrokenSession(), settings=ON)  # type: ignore[arg-type]
    fallback = await service._lookup_trial_grant("DIGITAL_MARKETING_LOCAL_SERVICE", "1.0.0")
    assert fallback is not None and fallback.paise == 20000


def test_r002_start_trial_asks_for_a_fail_closed_lookup_exactly_when_the_wallet_is_the_authority() -> None:
    import inspect

    source = inspect.getsource(TrialService.start_trial)
    assert 'fail_closed=wallet_mode == "WALLET"' in source
    credit = inspect.getsource(TrialService._credit_wallet)
    assert "Trial grant credited: credited_paise=%s source=%s" in credit


# ---------------------------------------------------------------- real PostgreSQL: the lot is the bound


@pytest_asyncio.fixture
async def factory():
    url = os.environ.get(URL_ENV)
    if not url:
        pytest.skip(f"set {URL_ENV} to a throwaway superuser database built from the init chain")
    target = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    engine = create_async_engine(
        target, connect_args={"statement_cache_size": 0, "server_settings": {"search_path": "business,institutional,public"}}
    )
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await engine.dispose()


def _grant(paise: int = FOUNDER_GRANT_PAISE) -> PlatformGrant:
    return PlatformGrant(
        version_id=uuid.uuid4(),
        grant_kind="TRIAL",
        agent_type="DIGITAL_MARKETING_LOCAL_SERVICE",
        agent_version="1.0.0",
        paise=paise,
        duration_days=7,
        disabled=False,
    )


async def _credited_account(factory, paise: int = FOUNDER_GRANT_PAISE) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    tenant, relationship, trial = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    now = datetime.now(timezone.utc)
    async with factory() as session, session.begin():
        receipt = await PlatformAccounts(session).credit_trial_grant(
            tenant,
            relationship,
            "DIGITAL_MARKETING_LOCAL_SERVICE",
            "1.0.0",
            trial,
            now,
            now + timedelta(days=7),
            grant=_grant(paise),
        )
    assert receipt is not None and receipt.credited_paise == paise
    return tenant, relationship, trial


async def _reserve(
    factory,
    tenant: uuid.UUID,
    relationship: uuid.UUID,
    paise: int,
    key: uuid.UUID | None = None,
    expires_at: datetime | None = None,
):
    expires = expires_at or datetime.now(timezone.utc) + timedelta(minutes=15)
    async with factory() as session, session.begin():
        ledger = WalletLedger(session)
        account = await ledger.find_account(tenant, "TRIAL", relationship_id=relationship)
        return await ledger.reserve(account, "model.mid", paise, expires, ReservationIdentity(), key or uuid.uuid4())


async def _held_paise(factory, tenant: uuid.UUID) -> int:
    async with factory() as session:
        row = await session.execute(
            text(
                "SELECT COALESCE(SUM(reserved_paise), 0) FROM business.wallet_reservations WHERE tenant_id = :t AND state IN ('RESERVED','UNKNOWN')"
            ),
            {"t": tenant},
        )
        return int(row.scalar_one())


async def test_r002_concurrent_reservations_can_never_hold_more_than_the_credited_lot(factory) -> None:
    tenant, relationship, _ = await _credited_account(factory)
    results = await asyncio.gather(*(_reserve(factory, tenant, relationship, 540) for _ in range(20)), return_exceptions=True)
    granted = [item for item in results if not isinstance(item, Exception)]
    refused = [item for item in results if isinstance(item, WalletError)]
    assert len(granted) == FOUNDER_GRANT_PAISE // 540 == 9  # nine reserves of 540 paise fit in Rs 50; the rest are refused
    assert len(refused) == 11 and all(item.code == "WALLET_INSUFFICIENT" for item in refused)
    assert await _held_paise(factory, tenant) <= FOUNDER_GRANT_PAISE


async def test_r002_a_retry_with_the_same_identity_holds_once_and_a_failed_settle_keeps_the_hold(factory) -> None:
    tenant, relationship, _ = await _credited_account(factory)
    key = uuid.uuid4()
    expires = datetime.now(timezone.utc) + timedelta(minutes=15)
    first = await _reserve(factory, tenant, relationship, 540, key, expires)
    again = await _reserve(factory, tenant, relationship, 540, key, expires)
    assert again.replayed and again.reservation_id == first.reservation_id
    assert await _held_paise(factory, tenant) == 540
    # an uncertain outcome keeps the hold (it still reduces availability) instead of freeing it
    async with factory() as session, session.begin():
        await WalletLedger(session).mark_unknown(tenant, first.reservation_id)
    assert await _held_paise(factory, tenant) == 540
    for _ in range(8):
        await _reserve(factory, tenant, relationship, 540)
    with pytest.raises(WalletError):
        await _reserve(factory, tenant, relationship, 540)
    assert await _held_paise(factory, tenant) <= FOUNDER_GRANT_PAISE


async def test_r002_a_fallback_sized_lot_is_visible_by_amount_so_the_gate_can_refuse_to_start(factory) -> None:
    tenant, _relationship, _ = await _credited_account(factory, paise=20000)
    async with factory() as session:
        rows = await session.execute(
            text(
                "SELECT l.credited_paise FROM business.wallet_lots l JOIN business.wallet_accounts a ON a.tenant_id = l.tenant_id AND a.account_id = l.account_id "
                "WHERE l.tenant_id = :t AND a.account_class = 'TRIAL'"
            ),
            {"t": tenant},
        )
        assert [row[0] for row in rows] == [20000]  # the amount PIE's zero-turn gate compares with the Founder's 5000

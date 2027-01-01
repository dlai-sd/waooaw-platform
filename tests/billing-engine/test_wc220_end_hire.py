# Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §7 T6-04 to T6-08 (WC220-R031, R033, R051, R056)
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §7 T4-10 and architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §7 T1-07 (WC220-R036, R048)
# Constitutional basis: C-001, C-059, C-101
"""The hire start on the payment confirmation time, a payment before the end never lost, the exact offer boundary, the acquisition-cost
view and the India-day ceiling window. Every new behaviour is behind trial_end_hire_enabled; the off state is the delivered conversion."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from main import app
from payment.capture_records import CaptureLedger, capture_options, provider_time_of
from trial.acquisition_cost import TrialAcquisitionCost
from trial.daily_ceiling import TrialDailyCeiling, admits, india_day_start
from trial.hire_conversion import (
    days_left,
    end_hire_enabled,
    india_date,
    offer_applies,
    offer_disclosure,
    provider_confirmed_at_of,
)
from trial.router import _get_settings, _get_trial_service
from trial.service import TrialService
from wallet.entity_models import ReservationIdentity, as_utc
from wallet.ledger import WalletLedger

NOW = datetime(2026, 12, 18, 9, 30, tzinfo=timezone.utc)
TENANT = uuid.UUID("11111111-1111-4111-8111-111111111111")

_TRIAL_DDL = (
    """CREATE TABLE IF NOT EXISTS trial_allocations (
        trial_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, agent_type TEXT NOT NULL, agent_version TEXT NOT NULL,
        started_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'ACTIVE',
        converted_at TEXT, new_subscription_id TEXT, UNIQUE (customer_id, agent_type, agent_version)
    )""",
    """CREATE TABLE IF NOT EXISTS hire_starts (
        payment_reference TEXT PRIMARY KEY, customer_id TEXT NOT NULL, agent_type TEXT NOT NULL, subscription_id TEXT,
        trial_id TEXT, hire_started_at TEXT NOT NULL, hire_started_at_source TEXT NOT NULL, trial_started_at TEXT,
        trial_ends_at TEXT, offer_applies INTEGER, recorded_at TEXT NOT NULL,
        confirmation_mode TEXT NOT NULL DEFAULT 'PROVIDER', provider_time_basis TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS simulated_payment_confirmations (
        payment_reference TEXT PRIMARY KEY, order_reference TEXT NOT NULL, checkout_intent_id TEXT NOT NULL, amount_paise INTEGER NOT NULL,
        confirmed_at TEXT NOT NULL, environment TEXT NOT NULL, recorded_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS razorpay_captures (
        payment_id TEXT PRIMARY KEY, order_id TEXT NOT NULL DEFAULT '', amount_paise INTEGER NOT NULL,
        currency TEXT NOT NULL DEFAULT 'INR', notes TEXT NOT NULL DEFAULT '{}', source TEXT NOT NULL,
        status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT, first_seen_at TEXT NOT NULL,
        completed_at TEXT, refund_due_at TEXT, refund_reference TEXT, provider_confirmed_at TEXT, provider_time_basis TEXT
    )""",
)


def _ts(moment: datetime) -> str:
    """The form SQLAlchemy writes a timestamp in on SQLite, so a raw insert compares correctly with a bound timestamp."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")


def _settings(*, on: bool | None) -> MagicMock:
    settings = MagicMock(TRIAL_FREE_UNITS={"DMA": {"llm_cloud": 50}}, TRIAL_DURATION_DAYS=14)
    if on is not None:
        settings.TRIAL_END_HIRE_ENABLED = on
    return settings


class _Wallet:
    """Stands for WalletService.activate_subscription: it records the call, or refuses like an unauthorised billing profile."""

    def __init__(self, refuse: bool = False) -> None:
        self.refuse = refuse
        self.calls: list[dict] = []

    async def activate_subscription(self, **kwargs):
        self.calls.append(kwargs)
        if self.refuse:
            raise HTTPException(status_code=403, detail={"code": "BILLING_PROFILE_NOT_AUTHORIZED"})
        return SimpleNamespace(subscription_id=uuid.uuid4())


@pytest.fixture
async def session_factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    async with engine.begin() as connection:
        for statement in _TRIAL_DDL:
            await connection.execute(text(statement))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def _insert_trial(
    session_factory, *, started_at: datetime, ends_at: datetime, status: str = "ACTIVE", customer: uuid.UUID | None = None
) -> uuid.UUID:
    trial_id = uuid.uuid4()
    async with session_factory() as session:
        await session.execute(
            text(
                "INSERT INTO trial_allocations (trial_id, customer_id, agent_type, agent_version, started_at, expires_at, status) "
                "VALUES (:trial_id, :customer_id, 'DMA', '1.0.0', :started_at, :expires_at, :status)"
            ),
            {
                "trial_id": str(trial_id),
                "customer_id": str(customer or uuid.uuid4()),
                "started_at": _ts(started_at),
                "expires_at": _ts(ends_at),
                "status": status,
            },
        )
        await session.commit()
    return trial_id


async def _scalar(session_factory, sql: str, **parameters):
    async with session_factory() as session:
        return (await session.execute(text(sql), parameters)).fetchone()


def _service(session_factory, *, on: bool | None = True) -> TrialService:
    return TrialService(session_factory=session_factory, settings=_settings(on=on))


# --- T6-04 the hire start is the provider's time -------------------------------------------------------------------


async def test_t6_04_the_hire_start_is_the_provider_time_and_a_late_call_does_not_move_it(session_factory):
    started = NOW - timedelta(days=10)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))
    confirmed = NOW - timedelta(days=3)  # the payment was confirmed three days before this call arrives

    result = await _service(session_factory).convert_to_paid(
        trial_id, "pay_late_call", wallet_service=_Wallet(), payment_confirmed_at=confirmed
    )

    assert result.hire_started_at == confirmed
    assert result.hire_started_at_source == "PROVIDER"
    row = await _scalar(session_factory, "SELECT hire_started_at, hire_started_at_source FROM hire_starts")
    assert as_utc(row[0]) == confirmed and row[1] == "PROVIDER"


async def test_t6_04_the_time_recorded_with_the_captured_payment_is_used_when_the_caller_sends_none(session_factory):
    started = NOW - timedelta(days=5)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))
    recorded = NOW - timedelta(days=2)
    async with session_factory() as session:
        await session.execute(
            text(
                "INSERT INTO razorpay_captures (payment_id, amount_paise, source, status, first_seen_at, provider_confirmed_at) "
                "VALUES ('pay_recorded', 100, 'WEBHOOK', 'RECEIVED', :seen, :confirmed)"
            ),
            {"seen": _ts(NOW), "confirmed": _ts(recorded)},
        )
        await session.commit()

    result = await _service(session_factory).convert_to_paid(trial_id, "pay_recorded", wallet_service=_Wallet())

    assert result.hire_started_at == recorded and result.hire_started_at_source == "PROVIDER"


async def test_t6_04_a_missing_provider_time_is_recorded_as_a_server_fallback_never_hidden(session_factory):
    started = NOW - timedelta(days=5)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))

    result = await _service(session_factory).convert_to_paid(trial_id, "pay_no_time", wallet_service=_Wallet())

    assert result.hire_started_at_source == "SERVER_FALLBACK"
    row = await _scalar(session_factory, "SELECT hire_started_at_source FROM hire_starts")
    assert row[0] == "SERVER_FALLBACK"


# --- T6-05 activation and conversion are one transaction, idempotent on the payment reference ----------------------


async def test_t6_05_conversion_activates_the_subscription_and_marks_the_trial_converted(session_factory):
    started = NOW - timedelta(days=4)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))
    wallet = _Wallet()

    result = await _service(session_factory).convert_to_paid(
        trial_id, "pay_activate", bundle_tier="B1", wallet_service=wallet, payment_confirmed_at=NOW
    )

    assert len(wallet.calls) == 1
    assert wallet.calls[0]["razorpay_payment_id"] == "pay_activate" and wallet.calls[0]["commit"] is False
    row = await _scalar(session_factory, "SELECT status, converted_at, new_subscription_id FROM trial_allocations")
    assert row[0] == "CONVERTED" and as_utc(row[1]) == NOW and row[2] == str(result.new_subscription_id)


async def test_t6_05_a_replay_returns_the_same_result_and_activates_nothing_twice(session_factory):
    started = NOW - timedelta(days=4)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))
    wallet = _Wallet()
    service = _service(session_factory)

    first = await service.convert_to_paid(trial_id, "pay_replay", wallet_service=wallet, payment_confirmed_at=NOW)
    again = await service.convert_to_paid(trial_id, "pay_replay", wallet_service=wallet, payment_confirmed_at=NOW)

    assert len(wallet.calls) == 1
    assert again.replayed is True and again.new_subscription_id == first.new_subscription_id
    assert again.hire_started_at == first.hire_started_at
    assert (await _scalar(session_factory, "SELECT COUNT(*) FROM hire_starts"))[0] == 1


async def test_t6_05_a_second_payment_cannot_convert_a_trial_that_was_already_converted(session_factory):
    started = NOW - timedelta(days=4)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))
    service = _service(session_factory)
    await service.convert_to_paid(trial_id, "pay_first", wallet_service=_Wallet(), payment_confirmed_at=NOW)

    with pytest.raises(HTTPException) as refused:
        await service.convert_to_paid(trial_id, "pay_second", wallet_service=_Wallet(), payment_confirmed_at=NOW)

    assert refused.value.status_code == 409 and refused.value.detail["code"] == "TRIAL_ALREADY_CONVERTED"


# --- T6-06 a payment before the end is never lost to expiry --------------------------------------------------------


async def test_t6_06_a_payment_confirmed_before_the_end_converts_an_expired_trial(session_factory):
    started = NOW - timedelta(days=20)
    ends = started + timedelta(days=14)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=ends, status="EXPIRED")
    confirmed = ends - timedelta(hours=1)  # paid an hour before the end, the call arrives six days later

    result = await _service(session_factory).convert_to_paid(
        trial_id, "pay_before_end", wallet_service=_Wallet(), payment_confirmed_at=confirmed
    )

    assert result.trial_converted is True and result.grandfather_applied is True
    assert result.offer_disclosure["applies"] is True
    row = await _scalar(session_factory, "SELECT status, converted_at FROM trial_allocations")
    assert row[0] == "CONVERTED" and as_utc(row[1]) == confirmed


async def test_t6_06_a_payment_confirmed_after_the_end_is_a_normal_hire_with_no_trial_link_and_no_offer(session_factory):
    started = NOW - timedelta(days=20)
    ends = started + timedelta(days=14)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=ends, status="EXPIRED")
    confirmed = ends + timedelta(hours=1)

    result = await _service(session_factory).convert_to_paid(
        trial_id, "pay_after_end", wallet_service=_Wallet(), payment_confirmed_at=confirmed
    )

    assert result.trial_converted is False and result.grandfather_applied is False
    assert result.offer_disclosure is None and result.hire_started_at == confirmed
    assert (await _scalar(session_factory, "SELECT status FROM trial_allocations"))[0] == "EXPIRED"
    assert (await _scalar(session_factory, "SELECT trial_id FROM hire_starts"))[0] is None


async def test_t6_06_a_trial_still_marked_active_after_its_end_is_expired_by_a_later_payment(session_factory):
    started = NOW - timedelta(days=16)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))

    result = await _service(session_factory).convert_to_paid(
        trial_id, "pay_overdue", wallet_service=_Wallet(), payment_confirmed_at=NOW
    )

    assert result.trial_converted is False
    assert (await _scalar(session_factory, "SELECT status FROM trial_allocations"))[0] == "EXPIRED"


# --- T6-07 the hire step is not offered when the billing profile cannot activate ------------------------------------


async def test_t6_07_a_profile_that_cannot_activate_converts_nothing_and_records_no_hire(session_factory):
    started = NOW - timedelta(days=4)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))

    with pytest.raises(HTTPException) as refused:
        await _service(session_factory).convert_to_paid(
            trial_id, "pay_not_open", wallet_service=_Wallet(refuse=True), payment_confirmed_at=NOW
        )

    assert refused.value.status_code == 403 and refused.value.detail["code"] == "BILLING_PROFILE_NOT_AUTHORIZED"
    assert (await _scalar(session_factory, "SELECT status FROM trial_allocations"))[0] == "ACTIVE"
    assert (await _scalar(session_factory, "SELECT COUNT(*) FROM hire_starts"))[0] == 0


# --- T6-08 the offer is disclosed exactly as billing computes it ---------------------------------------------------


@pytest.mark.parametrize(
    ("elapsed", "applies"),
    [
        (timedelta(days=0), True),  # start of the trial
        (timedelta(days=13, hours=22), True),  # 13.9 days
        (timedelta(days=14), True),  # exactly the trial end
        (timedelta(days=14, seconds=1), False),
        (timedelta(days=14, hours=12), False),  # 14.5 days: under 15 days, but after the end
        (timedelta(days=15, hours=2), False),  # 15.1 days
    ],
)
def test_t6_08_the_offer_applies_exactly_when_the_payment_is_confirmed_on_or_before_the_trial_end(elapsed, applies):
    started = NOW
    ends = started + timedelta(days=14)
    disclosure = offer_disclosure(started, ends, started + elapsed)

    assert offer_applies(started + elapsed, ends) is applies
    assert disclosure["applies"] is applies
    assert disclosure["ruleKey"] == "offer.trial_conversion_price"
    assert disclosure["appliesIf"] == "the payment is confirmed on or before the trial end"
    assert set(disclosure["computedFrom"]) == {"startedAt", "trialEndsAt", "paymentConfirmedAt"}


async def test_t6_08_a_payment_at_14_5_days_no_longer_gets_the_offer_the_delivered_boundary_gave(session_factory):
    started = NOW - timedelta(days=14, hours=12)
    trial_id = await _insert_trial(session_factory, started_at=started, ends_at=started + timedelta(days=14))

    result = await _service(session_factory).convert_to_paid(
        trial_id, "pay_boundary", wallet_service=_Wallet(), payment_confirmed_at=NOW
    )

    assert result.grandfather_applied is False


# --- R056 the off state is the delivered behaviour --------------------------------------------------------------------


@pytest.mark.parametrize("on", [None, False])
async def test_r056_with_the_switch_off_an_expired_trial_is_refused_and_the_delivered_boundary_applies(session_factory, on):
    service = _service(session_factory, on=on)
    expired = await _insert_trial(
        session_factory, started_at=NOW - timedelta(days=20), ends_at=NOW - timedelta(days=6), status="EXPIRED"
    )
    with pytest.raises(HTTPException) as refused:
        await service.convert_to_paid(expired, "pay_off_1", payment_confirmed_at=NOW - timedelta(days=7))
    assert refused.value.status_code == 409 and refused.value.detail["code"] == "TRIAL_NOT_ACTIVE"

    # The delivered conversion reads the server clock, so this trial is placed relative to the real time, not the fixed NOW.
    real_now = datetime.now(tz=timezone.utc)
    late = await _insert_trial(
        session_factory, started_at=real_now - timedelta(days=14, hours=12), ends_at=real_now - timedelta(hours=12)
    )
    result = await service.convert_to_paid(late, "pay_off_2", payment_confirmed_at=real_now - timedelta(days=1))
    assert result.grandfather_applied is True  # the delivered "under 15 days" rule
    assert result.hire_started_at is None and result.offer_disclosure is None
    assert (await _scalar(session_factory, "SELECT COUNT(*) FROM hire_starts"))[0] == 0


def test_r056_the_switch_reads_only_an_exact_true_and_the_capture_option_follows_the_environment(monkeypatch):
    assert end_hire_enabled(MagicMock()) is False  # an unset or mocked setting is off
    assert end_hire_enabled(_settings(on=False)) is False
    assert end_hire_enabled(_settings(on=True)) is True
    monkeypatch.delenv("TRIAL_END_HIRE_ENABLED", raising=False)
    assert capture_options() == {}
    monkeypatch.setenv("TRIAL_END_HIRE_ENABLED", "true")
    assert capture_options() == {"record_provider_time": True}


# --- R031 days left and the end date are billing's --------------------------------------------------------------------


def test_r031_days_left_round_up_and_never_go_below_zero():
    ends = NOW + timedelta(days=2, hours=1)
    assert days_left(ends, NOW) == 3
    assert days_left(NOW + timedelta(hours=1), NOW) == 1
    assert days_left(NOW, NOW) == 0 and days_left(NOW - timedelta(days=2), NOW) == 0
    assert india_date(datetime(2026, 12, 17, 19, 0, tzinfo=timezone.utc)).isoformat() == "2026-12-18"


def _status(ends_at: datetime, status: str = "ACTIVE"):
    return SimpleNamespace(
        trial_id=uuid.uuid4(),
        agent_type="DMA",
        agent_version="1.0.0",
        started_at=ends_at - timedelta(days=14),
        expires_at=ends_at,
        status=status,
        units_consumed={},
        units_remaining={},
    )


async def _get_status(settings, status):
    service = MagicMock()
    service.get_status = AsyncMock(return_value=status)
    app.dependency_overrides[_get_trial_service] = lambda: service
    app.dependency_overrides[_get_settings] = lambda: settings
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return (await client.get(f"/trial/status/{uuid.uuid4()}")).json()
    finally:
        app.dependency_overrides.clear()


async def test_r031_the_status_carries_the_end_date_and_days_left_only_while_the_switch_is_on():
    ends = datetime.now(tz=timezone.utc) + timedelta(days=2, hours=3)

    on = await _get_status(_settings(on=True), _status(ends))
    off = await _get_status(_settings(on=None), _status(ends))

    assert on["days_left"] == 3 and on["ends_at"] == ends.isoformat() and on["ends_on"]
    assert "days_left" not in off and "ends_at" not in off


async def test_r031_an_expired_trial_reports_zero_days_left():
    on = await _get_status(_settings(on=True), _status(datetime.now(tz=timezone.utc) - timedelta(days=1), "EXPIRED"))
    assert on["days_left"] == 0 and on["status"] == "EXPIRED"


# --- R033 the provider's time reaches billing through the capture record ---------------------------------------------


def test_r033_the_provider_time_is_the_payment_created_at_in_unix_seconds_and_nothing_implausible():
    assert provider_time_of({"created_at": 1766050000}) == datetime.fromtimestamp(1766050000, tz=timezone.utc)
    for bad in (
        {},
        {"created_at": None},
        {"created_at": "1766050000"},
        {"created_at": True},
        {"created_at": -5},
        {"created_at": 1e30},
    ):
        assert provider_time_of(bad) is None


async def test_r033_a_capture_keeps_the_provider_time_only_when_asked_and_the_first_record_wins(session_factory):
    payment = {"id": "pay_cap", "order_id": "order_1", "amount": 49900, "created_at": 1766050000, "notes": {}}
    async with session_factory() as session:
        ledger = CaptureLedger(session, now=lambda: NOW)
        assert await ledger.record_capture(payment, "WEBHOOK", record_provider_time=True) is True
        assert await ledger.record_capture({**payment, "created_at": 1}, "WEBHOOK", record_provider_time=True) is False
        assert await ledger.record_capture({**payment, "id": "pay_plain"}, "WEBHOOK") is True
        assert await provider_confirmed_at_of(session, "pay_cap") == datetime.fromtimestamp(1766050000, tz=timezone.utc)
        assert await provider_confirmed_at_of(session, "pay_plain") is None


# --- T4-10 the acquisition-cost view equals the wallet's settlements -----------------------------------------------------


class _Clock:
    def __init__(self, value: datetime) -> None:
        self.value = value

    def __call__(self) -> datetime:
        return self.value


async def _trial_account(session, ledger: WalletLedger, trial_id: uuid.UUID, now: datetime, cap: int = 20000):
    account = await ledger.open_account(TENANT, "TRIAL", relationship_id=uuid.uuid4(), agent_type="DMA", agent_version="1.0.0")
    await ledger.credit(
        account,
        "GRANT",
        cap,
        now - timedelta(hours=1),
        now + timedelta(days=14),
        f"trial:{trial_id}",
        {"grant": "test"},
        uuid.uuid4(),
        source_kind="TRIAL_GRANT",
    )
    return account


async def _spend(ledger: WalletLedger, account, now: datetime, component: str, reserved: int, settled: int | None, tranche: str):
    receipt = await ledger.reserve(
        account,
        component,
        reserved,
        now + timedelta(hours=1),
        ReservationIdentity(pinned_versions={"tranche": tranche}),
        uuid.uuid4(),
    )
    if settled is not None:
        await ledger.settle(TENANT, receipt.reservation_id, settled, uuid.uuid4())


async def test_t4_10_the_acquisition_cost_sums_equal_the_wallet_settlements_and_hold_nothing_personal(wallet_db):
    clock = _Clock(NOW)
    async with wallet_db() as session:
        for statement in _TRIAL_DDL:
            await session.execute(text(statement))
        ledger = WalletLedger(session, overrun_tolerance_paise=10, now=clock)
        trial_id = uuid.uuid4()
        account = await _trial_account(session, ledger, trial_id, NOW)
        await _spend(ledger, account, NOW, "model.mid", 3000, 2500, "T1")
        await _spend(ledger, account, NOW, "observe.read", 900, 800, "T2")
        await _spend(ledger, account, NOW, "model.mid", 500, None, "T2")  # still held: not yet cost
        await session.execute(
            text(
                "INSERT INTO trial_allocations (trial_id, customer_id, agent_type, agent_version, started_at, expires_at, status) "
                "VALUES (:t, :c, 'DMA', '1.0.0', :s, :e, 'ACTIVE')"
            ),
            # The cost read judges expiry by the real clock, so the trial's end is relative to real time, not the fixed NOW.
            {"t": str(trial_id), "c": str(TENANT), "s": _ts(NOW), "e": _ts(datetime.now(tz=timezone.utc) + timedelta(days=14))},
        )
        await session.commit()

        [row] = await TrialAcquisitionCost(session).for_window(NOW - timedelta(days=1), NOW + timedelta(days=1))

    assert row["settledPaise"] == 3300 and row["capPaise"] == 20000
    assert row["byTranche"] == [{"tranche": "T1", "settledPaise": 2500}, {"tranche": "T2", "settledPaise": 800}]
    assert {item["component"]: item["settledPaise"] for item in row["byComponent"]} == {"model.mid": 2500, "observe.read": 800}
    assert row["outcome"] == "ACTIVE"
    assert not {"customerText", "credentials", "agencyMoney", "perCustomerAdSpend", "tenantId", "customerId"} & set(row)


# --- T1-07 the ceiling window is the India day and gates new starts only ---------------------------------------------------


def test_t1_07_the_india_day_starts_at_half_past_six_in_the_evening_utc():
    before_midnight = datetime(2026, 12, 17, 18, 29, tzinfo=timezone.utc)  # 23:59 India time
    after_midnight = datetime(2026, 12, 17, 18, 31, tzinfo=timezone.utc)  # 00:01 India time
    assert india_day_start(before_midnight) == datetime(2026, 12, 16, 18, 30, tzinfo=timezone.utc)
    assert india_day_start(after_midnight) == datetime(2026, 12, 17, 18, 30, tzinfo=timezone.utc)


def test_t1_07_a_start_is_admitted_only_when_not_paused_and_one_first_slice_fits():
    assert admits(paused=False, remaining_paise=100, first_slice_paise=100) is True
    assert admits(paused=False, remaining_paise=99, first_slice_paise=100) is False
    assert admits(paused=True, remaining_paise=10**9, first_slice_paise=100) is False
    assert admits(paused=False, remaining_paise=10**9, first_slice_paise=0) is False


async def test_t1_07_spend_yesterday_is_ignored_and_unspent_first_slices_of_todays_starts_are_held_back(wallet_db):
    clock = _Clock(datetime(2026, 12, 17, 18, 29, tzinfo=timezone.utc))  # 23:59 India time
    async with wallet_db() as session:
        for statement in _TRIAL_DDL:
            await session.execute(text(statement))
        ledger = WalletLedger(session, overrun_tolerance_paise=10, now=clock)
        trial_id = uuid.uuid4()
        account = await _trial_account(session, ledger, trial_id, clock.value)
        await _spend(ledger, account, clock.value, "model.mid", 1000, 1000, "T1")
        await session.execute(
            text(
                "INSERT INTO trial_allocations (trial_id, customer_id, agent_type, agent_version, started_at, expires_at, status) "
                "VALUES (:t, :c, 'DMA', '1.0.0', :s, :e, 'ACTIVE')"
            ),
            {"t": str(trial_id), "c": str(TENANT), "s": _ts(clock.value), "e": _ts(clock.value + timedelta(days=14))},
        )
        await session.commit()
        ceiling = TrialDailyCeiling(session)

        same_day = await ceiling.usage(clock.value, ceiling_paise=10000, first_slice_paise=3000)
        next_day = await ceiling.usage(clock.value + timedelta(minutes=3), ceiling_paise=10000, first_slice_paise=3000)

    assert same_day.spent_today_paise == 1000
    assert same_day.unspent_first_slices_paise == 2000  # the trial started today and has spent 1000 of its 3000 first slice
    assert same_day.remaining_today_paise == 7000
    assert next_day.spent_today_paise == 0  # a new India day: yesterday's spend is ignored
    assert next_day.unspent_first_slices_paise == 0  # the trial started yesterday; the ceiling never cuts it
    assert next_day.remaining_today_paise == 10000

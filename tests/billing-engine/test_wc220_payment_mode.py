# Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §7 T6-13 (WC220-R065, R033, R051)
# Constitutional basis: C-001, C-059, C-101
"""The payment confirmation mode per environment: each mode starts the hire, the mode is recorded, a replay changes nothing in either mode,
production and an unknown environment refuse a simulated confirmation, and the default is the provider's confirmation."""

from __future__ import annotations

import importlib.util
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from payment import router as payment_router
from payment.capture_records import CaptureLedger, provider_event_time_of
from payment.confirmation_mode import (
    ConfirmationRefused,
    is_simulated_reference,
    mode_of,
    record_simulated_confirmation,
    simulated_references,
    simulation_allowed,
)
from trial.hire_conversion import (
    SOURCE_SIMULATED,
    convert_for_payment,
    hire_modes_for_trials,
    hire_start,
    recorded_hire_start,
)
from trial.service import TrialService
from wallet.entity_models import as_utc

NOW = datetime(2026, 12, 18, 9, 30, tzinfo=timezone.utc)

_DDL = (
    """CREATE TABLE trial_allocations (
        trial_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, agent_type TEXT NOT NULL, agent_version TEXT NOT NULL,
        started_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'ACTIVE',
        converted_at TEXT, new_subscription_id TEXT
    )""",
    """CREATE TABLE hire_starts (
        payment_reference TEXT PRIMARY KEY, customer_id TEXT NOT NULL, agent_type TEXT NOT NULL, subscription_id TEXT,
        trial_id TEXT, hire_started_at TEXT NOT NULL, hire_started_at_source TEXT NOT NULL, trial_started_at TEXT,
        trial_ends_at TEXT, offer_applies INTEGER, recorded_at TEXT NOT NULL,
        confirmation_mode TEXT NOT NULL DEFAULT 'PROVIDER', provider_time_basis TEXT
    )""",
    """CREATE TABLE simulated_payment_confirmations (
        payment_reference TEXT PRIMARY KEY, order_reference TEXT NOT NULL, checkout_intent_id TEXT NOT NULL, amount_paise INTEGER NOT NULL,
        confirmed_at TEXT NOT NULL, environment TEXT NOT NULL, recorded_at TEXT NOT NULL
    )""",
    """CREATE TABLE razorpay_captures (
        payment_id TEXT PRIMARY KEY, order_id TEXT NOT NULL DEFAULT '', amount_paise INTEGER NOT NULL,
        currency TEXT NOT NULL DEFAULT 'INR', notes TEXT NOT NULL DEFAULT '{}', source TEXT NOT NULL,
        status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT, first_seen_at TEXT NOT NULL,
        completed_at TEXT, refund_due_at TEXT, refund_reference TEXT, provider_confirmed_at TEXT, provider_time_basis TEXT
    )""",
)


def _ts(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")


def _settings(environment: object) -> MagicMock:
    return MagicMock(
        TRIAL_FREE_UNITS={"DMA": {"llm_cloud": 50}},
        TRIAL_DURATION_DAYS=14,
        TRIAL_END_HIRE_ENABLED=True,
        WAOOAW_ENVIRONMENT=environment,
    )


class _Wallet:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def activate_subscription(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(subscription_id=uuid.uuid4())


@pytest.fixture
async def session_factory():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    async with engine.begin() as connection:
        for statement in _DDL:
            await connection.execute(text(statement))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def _trial(session_factory, *, started: datetime | None = None, customer: uuid.UUID | None = None) -> tuple[uuid.UUID, uuid.UUID]:
    trial_id, customer_id = uuid.uuid4(), customer or uuid.uuid4()
    started = started or NOW - timedelta(days=5)
    async with session_factory() as session:
        await session.execute(
            text(
                "INSERT INTO trial_allocations (trial_id, customer_id, agent_type, agent_version, started_at, expires_at, status) "
                "VALUES (:t, :c, 'DMA', '1.0.0', :s, :e, 'ACTIVE')"
            ),
            {"t": str(trial_id), "c": str(customer_id), "s": _ts(started), "e": _ts(started + timedelta(days=14))},
        )
        await session.commit()
    return trial_id, customer_id


async def _one(session_factory, sql: str, **parameters):
    async with session_factory() as session:
        return (await session.execute(text(sql), parameters)).fetchone()


def _service(session_factory, environment: object) -> TrialService:
    return TrialService(session_factory=session_factory, settings=_settings(environment))


async def _simulate(session_factory, environment: object = "demo", when: datetime = NOW) -> str:
    async with session_factory() as session:
        confirmation = await record_simulated_confirmation(
            session, checkout_intent_id=uuid.uuid4(), amount_paise=49900, environment=environment, now=when
        )
        await session.commit()
    return confirmation.payment_reference


# --- the setting and the environment rule ----------------------------------------------------------------------------


def _real_config():
    spec = importlib.util.spec_from_file_location(
        "billing_config_real", Path(__file__).parent.parent.parent / "src" / "billing-engine" / "config.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["billing_config_real"] = module
    spec.loader.exec_module(module)
    return module


def _env(monkeypatch, **values: str) -> None:
    base = {
        "DATABASE_URL": "postgresql://x",
        "REDIS_URL": "redis://x",
        "OPS_AUTH_TOKEN": "t",
        "CONSTITUTIONAL_ENGINE_ADDRESS": "ce:80",
        "BILLING_CONTRACT_ID": "c",
    }
    monkeypatch.delenv("PAYMENT_CONFIRMATION_MODE", raising=False)
    for name, value in {**base, **values}.items():
        monkeypatch.setenv(name, value)


def test_r065_the_setting_defaults_to_the_provider_and_simulated_is_refused_outside_demo_and_uat(monkeypatch):
    _env(monkeypatch, WAOOAW_ENVIRONMENT="production")
    config = _real_config()
    assert config.Settings().PAYMENT_CONFIRMATION_MODE == "PROVIDER"
    _env(monkeypatch, WAOOAW_ENVIRONMENT="production", PAYMENT_CONFIRMATION_MODE="SIMULATED")
    with pytest.raises(Exception, match="SIMULATED"):
        config.Settings()
    for environment in ("demo", "uat"):
        _env(monkeypatch, WAOOAW_ENVIRONMENT=environment, PAYMENT_CONFIRMATION_MODE="SIMULATED")
        assert config.Settings().PAYMENT_CONFIRMATION_MODE == "SIMULATED"


def test_r065_only_demo_and_uat_allow_a_simulated_confirmation_and_an_unknown_environment_fails_closed():
    assert simulation_allowed("demo") and simulation_allowed("UAT")
    for environment in ("production", "prod", "staging", "", None, 7):
        assert simulation_allowed(environment) is False
    assert mode_of("PROVIDER") == "PROVIDER" and mode_of("SIMULATED") == "SIMULATED"
    with pytest.raises(ConfirmationRefused):
        mode_of("simulated")


def test_r065_the_checkout_routes_follow_the_setting_and_the_default_keeps_the_provider(monkeypatch):
    monkeypatch.setattr(payment_router, "_settings", SimpleNamespace(PAYMENT_CONFIRMATION_MODE="PROVIDER", WAOOAW_ENVIRONMENT="demo"))
    assert payment_router._simulated_mode() is False
    monkeypatch.setattr(payment_router, "_settings", MagicMock())  # an unset or mocked setting is the delivered behaviour
    assert payment_router._simulated_mode() is False
    monkeypatch.setattr(payment_router, "_settings", SimpleNamespace(PAYMENT_CONFIRMATION_MODE="SIMULATED", WAOOAW_ENVIRONMENT="demo"))
    assert payment_router._simulated_mode() is True
    payment_router._require_simulation()
    for environment in ("production", "staging"):
        monkeypatch.setattr(
            payment_router, "_settings", SimpleNamespace(PAYMENT_CONFIRMATION_MODE="SIMULATED", WAOOAW_ENVIRONMENT=environment)
        )
        with pytest.raises(HTTPException) as refused:
            payment_router._require_simulation()
        assert refused.value.status_code == 403 and refused.value.detail == {"code": "SIMULATED_CONFIRMATION_REFUSED"}


# --- the simulated confirmation ------------------------------------------------------------------------------------------


async def test_r065_a_simulated_confirmation_is_labelled_has_its_own_time_and_never_moves_on_replay(session_factory):
    intent = uuid.uuid4()
    async with session_factory() as session:
        first = await record_simulated_confirmation(session, checkout_intent_id=intent, amount_paise=49900, environment="demo", now=NOW)
        again = await record_simulated_confirmation(
            session, checkout_intent_id=intent, amount_paise=49900, environment="demo", now=NOW + timedelta(hours=1)
        )
        await session.commit()
    assert first.payment_reference.startswith("sim_") and is_simulated_reference(first.payment_reference)
    assert first.source == "SIMULATED" and first.payment_reference == again.payment_reference == simulated_references(intent)[1]
    assert again.confirmed_at == first.confirmed_at == NOW
    assert (await _one(session_factory, "SELECT COUNT(*) FROM simulated_payment_confirmations"))[0] == 1
    assert (await _one(session_factory, "SELECT COUNT(*) FROM razorpay_captures"))[0] == 0  # the provider reconciliation never sees it


@pytest.mark.parametrize("environment", ["production", "prod", "staging", None])
async def test_r065_production_and_an_unknown_environment_refuse_a_simulated_confirmation(session_factory, environment):
    async with session_factory() as session:
        with pytest.raises(ConfirmationRefused) as refused:
            await record_simulated_confirmation(
                session, checkout_intent_id=uuid.uuid4(), amount_paise=100, environment=environment, now=NOW
            )
    assert refused.value.code == "SIMULATED_CONFIRMATION_REFUSED"
    assert (await _one(session_factory, "SELECT COUNT(*) FROM simulated_payment_confirmations"))[0] == 0


# --- each mode starts the hire, records its mode, and replays change nothing -------------------------------------------------


async def test_r065_a_simulated_confirmation_starts_the_hire_and_records_its_mode(session_factory):
    trial_id, customer = await _trial(session_factory)
    reference = await _simulate(session_factory, when=NOW - timedelta(minutes=3))
    wallet = _Wallet()

    result = await _service(session_factory, "demo").convert_to_paid(
        trial_id, reference, wallet_service=wallet, payment_confirmed_at=NOW - timedelta(days=9)
    )

    assert result.confirmation_mode == "SIMULATED" and result.hire_started_at_source == SOURCE_SIMULATED
    assert result.hire_started_at == NOW - timedelta(minutes=3)  # its own time, never the caller's
    assert result.trial_converted is True and result.replayed is False and len(wallet.calls) == 1
    row = await _one(
        session_factory,
        "SELECT confirmation_mode, hire_started_at_source, provider_time_basis, trial_id FROM hire_starts WHERE payment_reference = :r",
        r=reference,
    )
    assert tuple(row) == ("SIMULATED", "SIMULATED", None, str(trial_id))
    assert (await _one(session_factory, "SELECT status FROM trial_allocations"))[0] == "CONVERTED"


async def test_r065_a_simulated_replay_returns_the_first_answer_and_activates_nothing_twice(session_factory):
    trial_id, _ = await _trial(session_factory)
    reference = await _simulate(session_factory)
    wallet = _Wallet()
    service = _service(session_factory, "uat")
    first = await service.convert_to_paid(trial_id, reference, wallet_service=wallet)
    second = await service.convert_to_paid(trial_id, reference, wallet_service=wallet)

    assert second.replayed is True and second.confirmation_mode == "SIMULATED"
    assert second.new_subscription_id == first.new_subscription_id and second.hire_started_at == first.hire_started_at
    assert len(wallet.calls) == 1 and (await _one(session_factory, "SELECT COUNT(*) FROM hire_starts"))[0] == 1


async def test_r065_the_provider_mode_starts_the_hire_on_the_event_time_and_records_its_mode(session_factory):
    trial_id, _ = await _trial(session_factory)
    event_time = provider_event_time_of({"created_at": 1766050000})
    payment = {"id": "pay_real", "order_id": "order_1", "amount": 49900, "created_at": 1766040000, "notes": {}}
    async with session_factory() as session:
        await CaptureLedger(session, now=lambda: NOW).record_capture(payment, "WEBHOOK", record_provider_time=True, event_time=event_time)
    wallet = _Wallet()
    service = _service(session_factory, "production")

    first = await service.convert_to_paid(trial_id, "pay_real", wallet_service=wallet)
    second = await service.convert_to_paid(trial_id, "pay_real", wallet_service=wallet)

    assert first.confirmation_mode == "PROVIDER" and first.hire_started_at_source == "PROVIDER"
    assert first.hire_started_at == datetime.fromtimestamp(1766050000, tz=timezone.utc)
    row = await _one(session_factory, "SELECT confirmation_mode, provider_time_basis FROM hire_starts")
    assert tuple(row) == ("PROVIDER", "PROVIDER_EVENT_TIME")
    assert second.replayed is True and len(wallet.calls) == 1


async def test_r065_a_capture_without_an_event_time_says_its_time_is_the_payment_created_at(session_factory):
    payment = {"id": "pay_a", "order_id": "order_1", "amount": 49900, "created_at": 1766040000, "notes": {}}
    async with session_factory() as session:
        ledger = CaptureLedger(session, now=lambda: NOW)
        await ledger.record_capture(payment, "RECONCILIATION", record_provider_time=True)
        await ledger.record_capture({**payment, "id": "pay_b"}, "WEBHOOK", record_provider_time=True, event_time=NOW)
    first = await _one(session_factory, "SELECT provider_time_basis FROM razorpay_captures WHERE payment_id = 'pay_a'")
    second = await _one(session_factory, "SELECT provider_time_basis FROM razorpay_captures WHERE payment_id = 'pay_b'")
    assert first[0] == "PROVIDER_PAYMENT_CREATED" and second[0] == "PROVIDER_EVENT_TIME"


# --- production refuses a simulated confirmation ------------------------------------------------------------------------------


@pytest.mark.parametrize("environment", ["production", "staging", None])
async def test_r065_production_and_an_unknown_environment_refuse_to_start_a_hire_from_a_simulated_reference(session_factory, environment):
    trial_id, _ = await _trial(session_factory)
    reference = await _simulate(session_factory, environment="demo")  # a record that should never be honoured elsewhere
    wallet = _Wallet()

    with pytest.raises(HTTPException) as refused:
        await _service(session_factory, environment).convert_to_paid(trial_id, reference, wallet_service=wallet)

    assert refused.value.status_code == 403 and refused.value.detail == {"code": "SIMULATED_CONFIRMATION_REFUSED"}
    assert wallet.calls == [] and (await _one(session_factory, "SELECT COUNT(*) FROM hire_starts"))[0] == 0
    assert (await _one(session_factory, "SELECT status FROM trial_allocations"))[0] == "ACTIVE"


async def test_r065_a_simulated_reference_with_no_simulated_record_is_refused(session_factory):
    trial_id, _ = await _trial(session_factory)
    with pytest.raises(HTTPException) as refused:
        await _service(session_factory, "demo").convert_to_paid(trial_id, "sim_pay_" + "0" * 32, wallet_service=_Wallet())
    assert refused.value.status_code == 409 and refused.value.detail == {"code": "SIMULATED_CONFIRMATION_NOT_FOUND"}


async def test_r065_the_hire_record_refuses_an_unlabelled_or_misplaced_simulation_in_any_path(session_factory, monkeypatch):
    customer = uuid.uuid4()
    monkeypatch.delenv("WAOOAW_ENVIRONMENT", raising=False)  # unset reads as unknown
    async with session_factory() as session:
        with pytest.raises(ConfirmationRefused):
            await convert_for_payment(
                session, customer_id=customer, agent_type="DMA", payment_reference="sim_pay_x", subscription_id=None,
                confirmed_at=NOW, source=SOURCE_SIMULATED, confirmation_mode="SIMULATED",
            )
        with pytest.raises(ConfirmationRefused):  # a simulation must carry its own source and reference
            await convert_for_payment(
                session, customer_id=customer, agent_type="DMA", payment_reference="pay_real", subscription_id=None,
                confirmed_at=NOW, source="PROVIDER", confirmation_mode="SIMULATED", environment="demo",
            )
        with pytest.raises(ConfirmationRefused):  # a provider confirmation cannot claim the simulated source
            await convert_for_payment(
                session, customer_id=customer, agent_type="DMA", payment_reference="pay_real", subscription_id=None,
                confirmed_at=NOW, source=SOURCE_SIMULATED, confirmation_mode="PROVIDER",
            )
        assert await recorded_hire_start(session, "sim_pay_x") is None


def test_r065_a_simulated_start_is_labelled_and_a_provider_start_is_unchanged():
    assert hire_start(NOW, NOW + timedelta(hours=1), "SIMULATED") == (NOW, "SIMULATED")
    assert hire_start(NOW, NOW + timedelta(hours=1)) == (NOW, "PROVIDER")
    assert hire_start(None, NOW) == (NOW, "SERVER_FALLBACK")


# --- the board never mixes a simulated hire into a real one ----------------------------------------------------------------


async def test_r065_the_hire_modes_of_the_window_separate_simulated_hires_from_real_ones(session_factory):
    real_trial, real_customer = await _trial(session_factory, started=NOW - timedelta(days=4))
    simulated_trial, simulated_customer = await _trial(session_factory, started=NOW - timedelta(days=3))
    outside_trial, outside_customer = await _trial(session_factory, started=NOW - timedelta(days=40))
    async with session_factory() as session:
        await convert_for_payment(
            session, customer_id=real_customer, agent_type="DMA", payment_reference="pay_r", subscription_id=None,
            confirmed_at=NOW - timedelta(days=1), source="PROVIDER", trial_id=real_trial,
        )
        await convert_for_payment(
            session, customer_id=simulated_customer, agent_type="DMA", payment_reference="sim_pay_s", subscription_id=None,
            confirmed_at=NOW - timedelta(days=1), source=SOURCE_SIMULATED, confirmation_mode="SIMULATED",
            trial_id=simulated_trial, environment="demo",
        )
        await convert_for_payment(
            session, customer_id=outside_customer, agent_type="DMA", payment_reference="pay_o", subscription_id=None,
            confirmed_at=NOW - timedelta(days=35), source="PROVIDER", trial_id=outside_trial,
        )
        await session.commit()
        modes = await hire_modes_for_trials(session, as_utc(NOW - timedelta(days=7)), as_utc(NOW))

    assert {item["trialId"]: item["confirmationMode"] for item in modes} == {
        str(real_trial): "PROVIDER",
        str(simulated_trial): "SIMULATED",
    }

# Architecture-Asset: as-implemented-reference-architecture.md#12.3 | finding F9 | story S2 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 3 (Billing): "a trial customer hires the professional after completing profiling". CHARACTERISATION tests.

Each test asserts the ACTUAL behaviour of the UNCHANGED implementation and carries the PREDICTION (reference architecture section 12.3) and the INVARIANT it
relates to. Select with the file name (the repository runs --strict-markers): tests/billing-engine/test_wc236_diag_conversion_billing.py.

Levels: the REAL trial/hire_conversion.py (`convert_for_payment`), the REAL wallet PlatformAccounts/WalletLedger/TrialSpend and the REAL statements of
payment/paid_activation.py (extracted from its source, not retyped) over a REAL PostgreSQL in which the REAL init files 99zzzzzzzz-wc136-05 and
99zzzzzzzz-wc179-01 are applied. trial_allocations and hire_starts are created from the DDL of init files 13 and 99zzzzzzzz-wc220-02 / -06 (the foreign key to
organisations and the wc220-06 column additions are reproduced in the same shape; no other tables are needed by these functions). The connecting role is a
superuser, so row-level security is bypassed. The full PaidActivationService.activate needs the payment, contract and package tables; its ORDER and its
absence of any readiness read are asserted on its source (AST), and its trial statements are executed as they are written.
The tests skip unless WC236_DIAG_DATABASE_URL (a superuser URL of a throwaway database holding the wallet schema) is set.
"""

from __future__ import annotations

import ast
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from payment.models import PaidActivationRequest
from trial.hire_conversion import convert_for_payment, end_hire_enabled_from_environment
from trial.spend_cap import TranchePolicy, TrialSpend, cap_grant
from wallet.ledger import WalletLedger
from wallet.platform_accounts import PlatformAccounts

ROOT = Path(__file__).resolve().parents[2]
BILLING = ROOT / "src" / "billing-engine"
URL_ENV = "WC236_DIAG_DATABASE_URL"
NOW = datetime(2027, 1, 1, 9, 0, tzinfo=timezone.utc)
SHARES = {"T1": 40, "T2": 20, "T3": 20, "T4": 20}
SETTINGS = SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=True, TRIAL_SPEND_CAP_PAISE=20000, TRIAL_TRANCHE_SHARES=SHARES)

_DDL = (
    "DROP TABLE IF EXISTS business.hire_starts, business.trial_allocations CASCADE",
    """CREATE TABLE business.trial_allocations (
        trial_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), customer_id UUID NOT NULL,
        agent_type VARCHAR(20) NOT NULL CHECK (agent_type IN ('DMA','DPA','DCA','DSA')),
        agent_version VARCHAR(32) NOT NULL CHECK (agent_version ~ '^[0-9]+\\.[0-9]+\\.[0-9]+$'),
        started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), expires_at TIMESTAMPTZ NOT NULL,
        status VARCHAR(10) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','EXPIRED','CONVERTED')),
        converted_at TIMESTAMPTZ, new_subscription_id UUID,
        CONSTRAINT trial_one_per_agent_version UNIQUE (customer_id, agent_type, agent_version))""",
    """CREATE TABLE business.hire_starts (
        payment_reference TEXT PRIMARY KEY CHECK (length(payment_reference) BETWEEN 1 AND 200),
        customer_id UUID NOT NULL, agent_type VARCHAR(64) NOT NULL, subscription_id UUID, trial_id UUID,
        hire_started_at TIMESTAMPTZ NOT NULL,
        hire_started_at_source TEXT NOT NULL CHECK (hire_started_at_source IN ('PROVIDER','SERVER_FALLBACK','SIMULATED')),
        trial_started_at TIMESTAMPTZ, trial_ends_at TIMESTAMPTZ, offer_applies BOOLEAN,
        recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        confirmation_mode TEXT NOT NULL DEFAULT 'PROVIDER', provider_time_basis TEXT,
        CONSTRAINT hire_starts_trial_shape CHECK (
            (trial_id IS NULL AND offer_applies IS NULL AND trial_started_at IS NULL AND trial_ends_at IS NULL)
            OR (trial_id IS NOT NULL AND offer_applies IS NOT NULL AND trial_started_at IS NOT NULL AND trial_ends_at IS NOT NULL)))""",
)


@pytest_asyncio.fixture
async def factory():
    url = os.environ.get(URL_ENV)
    if not url:
        pytest.skip(f"set {URL_ENV} to a throwaway superuser database that holds the wallet schema")
    target = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    engine = create_async_engine(
        target, connect_args={"statement_cache_size": 0, "server_settings": {"search_path": "business,institutional,public"}}
    )
    async with engine.begin() as connection:
        for statement in _DDL:
            await connection.execute(text(statement))
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False), engine
    await engine.dispose()


async def _trial(
    session: AsyncSession,
    customer: uuid.UUID,
    agent: str,
    version: str,
    started: datetime,
    ends: datetime,
    status: str = "ACTIVE",
) -> uuid.UUID:
    trial_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO trial_allocations (trial_id, customer_id, agent_type, agent_version, started_at, expires_at, status) "
            "VALUES (:t, :c, :a, :v, :s, :e, :st)"
        ),
        {"t": trial_id, "c": customer, "a": agent, "v": version, "s": started, "e": ends, "st": status},
    )
    return trial_id


async def _statuses(session: AsyncSession, customer: uuid.UUID) -> dict[uuid.UUID, str]:
    rows = await session.execute(text("SELECT trial_id, status FROM trial_allocations WHERE customer_id = :c"), {"c": customer})
    return {row[0]: str(row[1]) for row in rows.all()}


def _activate_source() -> ast.AsyncFunctionDef:
    tree = ast.parse((BILLING / "payment" / "paid_activation.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "activate":
            return node
    raise AssertionError("PaidActivationService.activate not found")


def _calls_in_order(function: ast.AsyncFunctionDef) -> list[str]:
    calls: list[tuple[int, int, str]] = []
    for node in ast.walk(function):
        if isinstance(node, ast.Call):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            calls.append((node.lineno, node.col_offset, name))
    return [name for _, _, name in sorted(calls)]


async def test_s3_billing_converts_the_latest_active_or_expired_trial_of_the_agent_type_not_the_trial_bp_validated(
    factory,
) -> None:
    """S3. PREDICTION (12.3 Authority and the trial side): Billing selects the converted trial as the customer's latest ACTIVE or EXPIRED trial for that agent
    type, not by the `fromTrialId` BP validated.
    INVARIANT: the trial that BP linked (and carried the picture from) is the trial Billing converts.
    ACTUAL: CONFIRMED. The activation request has no trial field and paid_activation calls convert_for_payment with no trial_id, so `_find_trial` takes the
    newest started_at among ACTIVE/EXPIRED trials of the customer and agent type. With two trials (two agent versions: one trial per version is the rule) the
    newer is converted and the older (the one BP validated) stays ACTIVE; a second payment for the same agent type then converts the older one.
    """
    session_factory, _ = factory
    customer = uuid.uuid4()
    async with session_factory() as session:
        validated = await _trial(session, customer, "DMA", "1.0.0", NOW - timedelta(days=12), NOW + timedelta(days=2))
        newer = await _trial(session, customer, "DMA", "1.1.0", NOW - timedelta(days=3), NOW + timedelta(days=11))
        first = await convert_for_payment(
            session,
            customer_id=customer,
            agent_type="DMA",
            payment_reference="pay_one",
            subscription_id=uuid.uuid4(),
            confirmed_at=NOW,
            source="PROVIDER",
        )
        states = await _statuses(session, customer)
        assert first.trial_id == newer and first.trial_converted and first.offer_applies
        assert states == {validated: "ACTIVE", newer: "CONVERTED"}
        second = await convert_for_payment(
            session,
            customer_id=customer,
            agent_type="DMA",
            payment_reference="pay_two",
            subscription_id=uuid.uuid4(),
            confirmed_at=NOW,
            source="PROVIDER",
        )
        assert second.trial_id == validated
        assert await _statuses(session, customer) == {validated: "CONVERTED", newer: "CONVERTED"}
        await session.commit()
    # BP sends Billing no trial id: no field on the request, no kwarg on the call.
    assert "trial_id" not in {field for field in PaidActivationRequest.__dataclass_fields__}
    convert_call = next(
        node
        for node in ast.walk(_activate_source())
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "convert_for_payment"
    )
    assert "trial_id" not in {keyword.arg for keyword in convert_call.keywords}


async def test_s3_with_the_end_hire_switch_off_payment_converts_every_active_trial_of_the_customer_of_any_agent_type(
    factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """S3. PREDICTION (12.3): with end_hire_enabled off, the legacy branch converts every ACTIVE trial of the tenant.
    INVARIANT: a payment for one professional converts only that professional's trial.
    ACTUAL: CONFIRMED, and wider than predicted: the statement filters on customer_id and status only, so an ACTIVE trial of a DIFFERENT agent type is converted
    too; EXPIRED trials are untouched (so a trial expired before the payment is never marked). The branch is chosen by the TRIAL_END_HIRE_ENABLED environment
    variable (read by `end_hire_enabled_from_environment`), which is unset by default.
    """
    monkeypatch.delenv("TRIAL_END_HIRE_ENABLED", raising=False)
    assert end_hire_enabled_from_environment() is False
    tree = ast.parse((BILLING / "payment" / "paid_activation.py").read_text(encoding="utf-8"))
    legacy = next(
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.startswith("UPDATE trial_allocations SET status = 'CONVERTED'")
    )
    assert "WHERE customer_id = :customer_id AND status = 'ACTIVE'" in legacy and "agent_type" not in legacy
    session_factory, _ = factory
    customer = uuid.uuid4()
    async with session_factory() as session:
        dma = await _trial(session, customer, "DMA", "1.0.0", NOW - timedelta(days=3), NOW + timedelta(days=11))
        dpa = await _trial(session, customer, "DPA", "1.0.0", NOW - timedelta(days=2), NOW + timedelta(days=12))
        lapsed = await _trial(
            session, customer, "DCA", "1.0.0", NOW - timedelta(days=30), NOW - timedelta(days=16), status="EXPIRED"
        )
        await session.execute(text(legacy), {"now": NOW, "subscription_id": uuid.uuid4(), "customer_id": customer})
        assert await _statuses(session, customer) == {dma: "CONVERTED", dpa: "CONVERTED", lapsed: "EXPIRED"}
        await session.commit()


async def test_s3_conversion_touches_only_the_trial_allocation_and_hire_start_so_the_trial_grant_lot_stays_spendable(
    factory,
) -> None:
    """S3. PREDICTION (12.3): the trial grant lot is not expired at conversion; it lapses on its date; the hire's lot is a separate period credit; the trial spend cap,
    planner state and pass are untouched.
    INVARIANT: after conversion one spending authority (the paid allowance) should act; a converted trial should not keep a spendable lot.
    ACTUAL: CONFIRMED. The statements of convert_for_payment name only trial_allocations, hire_starts (and razorpay_captures is not read on this path). The trial
    lot's available balance and the tranche snapshot are identical before and after, and the lot's valid_until is still in the future: the trial can keep spending
    its 200 rupees (20,000 paise) after the customer has paid.
    """
    session_factory, engine = factory
    tenant, trial_relationship, _customer = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    statements: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        statements.append(statement)

    async with session_factory() as session, session.begin():
        grant = cap_grant(SETTINGS, None, "DMA", "1.0.0")
        await PlatformAccounts(session).credit_trial_grant(
            tenant,
            trial_relationship,
            "DMA",
            "1.0.0",
            uuid.uuid4(),
            NOW - timedelta(days=3),
            NOW + timedelta(days=11),
            grant=grant,
        )
    async with session_factory() as session:
        ledger = WalletLedger(session)
        account = await ledger.find_account(tenant, "TRIAL", relationship_id=trial_relationship)
        before = (await ledger.balance(account, NOW)).available_paise
        snapshot_before = (
            await TrialSpend(session, TranchePolicy(SHARES)).snapshot(tenant, trial_relationship, "T1")
        ).as_payload()
        trial = await _trial(session, tenant, "DMA", "1.0.0", NOW - timedelta(days=3), NOW + timedelta(days=11))
        event.listen(engine.sync_engine, "before_cursor_execute", record)
        try:
            converted = await convert_for_payment(
                session,
                customer_id=tenant,
                agent_type="DMA",
                payment_reference="pay_lot",
                subscription_id=uuid.uuid4(),
                confirmed_at=NOW,
                source="PROVIDER",
            )
            await session.commit()
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", record)
        assert converted.trial_id == trial
        touched = {match for statement in statements for match in re.findall(r"(?:FROM|INTO|UPDATE)\s+([a-z_\.]+)", statement)}
        assert touched == {"trial_allocations", "hire_starts"}
    async with session_factory() as session:
        ledger = WalletLedger(session)
        account = await ledger.find_account(tenant, "TRIAL", relationship_id=trial_relationship)
        assert (await ledger.balance(account, NOW)).available_paise == before == 20000
        assert (
            await TrialSpend(session, TranchePolicy(SHARES)).snapshot(tenant, trial_relationship, "T1")
        ).as_payload() == snapshot_before
        valid_until = (
            await session.execute(text("SELECT max(valid_until) FROM wallet_lots WHERE tenant_id = :t"), {"t": tenant})
        ).scalar_one()
        assert valid_until > NOW


def test_s4_activation_captures_then_activates_converts_pins_credits_and_commits_with_no_readiness_read() -> None:
    """S4. PREDICTION (12.3 step 5, Readiness): Billing, in one transaction under a row lock, activates the subscription, converts the trial, pins the package, credits
    the period lot and commits; no readiness gate exists before the charge.
    INVARIANT: the customer should not be charged for a product that cannot answer its first message (see the BP authority test for what the first turn returns).
    ACTUAL: CONFIRMED on the source of PaidActivationService.activate (AST). The precondition is a CAPTURED payment (money already taken by the provider); the order
    is activate_subscription, convert_for_payment, the payment_intents ACTIVATED update, pin_hire_package (only when the wallet authority is not LEGACY),
    credit_paid_period, commit. Nothing in the function or its request reads a goal, a mandate, a runtime binding or any readiness state. The hire lot therefore
    exists only when the wallet authority is not LEGACY (and then a package is pinned).
    """
    function = _activate_source()
    order = [
        name
        for name in _calls_in_order(function)
        if name in {"activate_subscription", "convert_for_payment", "pin_hire_package", "credit_paid_period", "commit"}
    ]
    assert order[:3] == ["activate_subscription", "convert_for_payment", "pin_hire_package"]
    assert (
        order.index("pin_hire_package")
        < order.index("credit_paid_period")
        < max(i for i, name in enumerate(order) if name == "commit")
    )
    source = (BILLING / "payment" / "paid_activation.py").read_text(encoding="utf-8")
    assert '"CAPTURED", "FAILED_RETRYABLE"' in source  # the charge (capture) is the precondition of activation
    assert 'if authority != "LEGACY":' in source
    for word in ("goal", "mandate", "readiness", "runtime_binding", "skill_configuration", "relationship_goals"):
        assert word not in ast.unparse(function).lower(), word

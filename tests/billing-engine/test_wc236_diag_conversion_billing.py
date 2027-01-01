# Architecture-Asset: as-implemented-reference-architecture.md#12.3 | finding F9 | story S2 | desired behaviour (WC236-R005, R021): converted from the batch 3 characterisation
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
from trial.hire_conversion import close_trial_entitlement, convert_for_payment, end_hire_enabled_from_environment
from trial.spend_cap import cap_grant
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


async def test_r005_billing_converts_the_exact_trial_bp_validated_and_a_trial_converts_once(factory) -> None:
    """R005 (desired behaviour; was the diagnostic prediction that Billing converts the latest trial): the trial BP validated and linked is the trial Billing converts,
    by its identity, and a trial converts once.
    With two trials of one customer and agent type (two agent versions) the payment that names the older converts the older and leaves the newer ACTIVE; a second
    payment naming the same trial is a normal hire (no trial link, no offer), never a second conversion; a trial of another agent type is not converted by a payment for
    this one, even when named.
    """
    session_factory, _ = factory
    customer = uuid.uuid4()
    async with session_factory() as session:
        validated = await _trial(session, customer, "DMA", "1.0.0", NOW - timedelta(days=12), NOW + timedelta(days=2))
        newer = await _trial(session, customer, "DMA", "1.1.0", NOW - timedelta(days=3), NOW + timedelta(days=11))
        other = await _trial(session, customer, "DPA", "1.0.0", NOW - timedelta(days=2), NOW + timedelta(days=12))
        first = await convert_for_payment(
            session,
            customer_id=customer,
            agent_type="DMA",
            payment_reference="pay_one",
            subscription_id=uuid.uuid4(),
            confirmed_at=NOW,
            source="PROVIDER",
            trial_id=validated,
        )
        assert first.trial_id == validated and first.trial_converted and first.offer_applies
        assert await _statuses(session, customer) == {validated: "CONVERTED", newer: "ACTIVE", other: "ACTIVE"}
        second = await convert_for_payment(
            session,
            customer_id=customer,
            agent_type="DMA",
            payment_reference="pay_two",
            subscription_id=uuid.uuid4(),
            confirmed_at=NOW,
            source="PROVIDER",
            trial_id=validated,
        )
        assert second.trial_id is None and not second.trial_converted and second.offer is None
        wrong_type = await convert_for_payment(
            session,
            customer_id=customer,
            agent_type="DMA",
            payment_reference="pay_three",
            subscription_id=uuid.uuid4(),
            confirmed_at=NOW,
            source="PROVIDER",
            trial_id=other,
        )
        assert wrong_type.trial_id is None
        assert await _statuses(session, customer) == {validated: "CONVERTED", newer: "ACTIVE", other: "ACTIVE"}
        await session.commit()
    # The activation request carries the trial id and the activation passes it on by name.
    assert "from_trial_id" in PaidActivationRequest.__dataclass_fields__
    convert_call = next(
        node
        for node in ast.walk(_activate_source())
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "convert_for_payment"
    )
    assert "trial_id" in {keyword.arg for keyword in convert_call.keywords}


def test_r005_the_conversion_takes_the_trial_row_lock_so_two_payments_cannot_claim_one_trial() -> None:
    """R005: the trial row is read FOR UPDATE on PostgreSQL, so two payments that name the same trial take turns and the second reads CONVERTED."""
    source = (BILLING / "trial" / "hire_conversion.py").read_text(encoding="utf-8")
    assert '" FOR UPDATE" if session.bind is not None and session.bind.dialect.name == "postgresql"' in source
    assert "WHERE trial_id = :trial_id AND customer_id = :customer_id AND agent_type = :agent_type" in source
    init = (ROOT / "infrastructure" / "postgres" / "init" / "99zzzzzzzz-wc236-11-billing-hire-start-one-per-trial.sql").read_text(
        encoding="utf-8"
    )
    assert "uq_hire_starts_one_per_trial" in init
    assert "ON business.hire_starts (trial_id) WHERE trial_id IS NOT NULL AND NOT trial_claim_quarantined" in init
    bp_init = (ROOT / "infrastructure" / "postgres" / "init" / "99zzzzzzzz-wc236-10-trial-conversion-identity.sql").read_text(
        encoding="utf-8"
    )
    # Historical duplicates are quarantined with a reconciliation record and stay queryable; the index is always created; nothing is skipped with a notice.
    for text_ in (init, bp_init):
        assert (
            "RAISE NOTICE" not in text_ and "quarantine" in text_ and "reconciliation_id" in text_ and "_quarantine_open" in text_
        )
    assert "ON business.trial_hire_links (tenant_id, trial_id) WHERE NOT claim_quarantined" in bp_init
    # No historical link is marked carried without evidence: the carry-over stays pending until the sweep carries it.
    assert "SET carry_completed_at" not in bp_init


async def test_r005_with_the_end_hire_switch_off_payment_converts_only_the_professionals_own_trial(
    factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R005 (desired behaviour; was the diagnostic prediction that the legacy branch converts every ACTIVE trial of the customer): with end_hire_enabled off a payment
    for one professional converts only that professional's trial, and only the validated one when the trial id is named. Other agent types stay ACTIVE and an EXPIRED
    trial is untouched by this branch. The branch is chosen by the TRIAL_END_HIRE_ENABLED environment variable, unset by default.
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
    assert "WHERE customer_id = :customer_id AND status = 'ACTIVE'" in legacy and "AND agent_type = :agent_type" in legacy
    session_factory, _ = factory
    customer = uuid.uuid4()
    async with session_factory() as session:
        dma = await _trial(session, customer, "DMA", "1.0.0", NOW - timedelta(days=3), NOW + timedelta(days=11))
        dpa = await _trial(session, customer, "DPA", "1.0.0", NOW - timedelta(days=2), NOW + timedelta(days=12))
        lapsed = await _trial(
            session, customer, "DCA", "1.0.0", NOW - timedelta(days=30), NOW - timedelta(days=16), status="EXPIRED"
        )
        await session.execute(
            text(legacy),
            {"now": NOW, "subscription_id": uuid.uuid4(), "customer_id": customer, "agent_type": "DMA"},
        )
        assert await _statuses(session, customer) == {dma: "CONVERTED", dpa: "ACTIVE", lapsed: "EXPIRED"}
        await session.commit()


async def test_r005_conversion_records_only_the_trial_and_the_hire_start_and_closing_the_entitlement_retires_the_trial_lot(
    factory,
) -> None:
    """R005 (desired behaviour; was the diagnostic prediction that the trial grant lot stays spendable after conversion): the conversion statements name only
    trial_allocations and hire_starts; closing the entitlement (the step paid activation takes in the same transaction when the wallet authority is not LEGACY)
    writes off the converted trial's unspent lot as an EXPIRE entry, so the trial has nothing left to spend and the hire's own lot is the one allowance. Closing is
    idempotent, and another trial's lot is untouched.
    """
    session_factory, engine = factory
    tenant, trial_relationship, other_relationship = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    statements: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        statements.append(statement)

    async with session_factory() as session:
        trial = await _trial(session, tenant, "DMA", "1.0.0", NOW - timedelta(days=3), NOW + timedelta(days=11))
        other_trial = await _trial(session, tenant, "DPA", "1.0.0", NOW - timedelta(days=3), NOW + timedelta(days=11))
        await session.commit()
    async with session_factory() as session, session.begin():
        grant = cap_grant(SETTINGS, None, "DMA", "1.0.0")
        accounts = PlatformAccounts(session)
        await accounts.credit_trial_grant(
            tenant, trial_relationship, "DMA", "1.0.0", trial, NOW - timedelta(days=3), NOW + timedelta(days=11), grant=grant
        )
        await accounts.credit_trial_grant(
            tenant,
            other_relationship,
            "DPA",
            "1.0.0",
            other_trial,
            NOW - timedelta(days=3),
            NOW + timedelta(days=11),
            grant=grant,
        )
    async with session_factory() as session:
        ledger = WalletLedger(session)
        account = await ledger.find_account(tenant, "TRIAL", relationship_id=trial_relationship)
        assert (await ledger.balance(account, NOW)).available_paise == 20000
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
                trial_id=trial,
            )
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", record)
        assert converted.trial_id == trial
        touched = {match for statement in statements for match in re.findall(r"(?:FROM|INTO|UPDATE)\s+([a-z_\.]+)", statement)}
        assert touched == {"trial_allocations", "hire_starts"}
        assert await close_trial_entitlement(session, tenant, trial) == 20000
        await session.commit()
    async with session_factory() as session:
        ledger = WalletLedger(session)
        account = await ledger.find_account(tenant, "TRIAL", relationship_id=trial_relationship)
        other_account = await ledger.find_account(tenant, "TRIAL", relationship_id=other_relationship)
        balance = await ledger.balance(account, NOW)
        assert balance.available_paise == 0 and balance.expired_paise == 20000
        assert (await ledger.balance(other_account, NOW)).available_paise == 20000
        # A replay writes nothing more.
        assert await close_trial_entitlement(session, tenant, trial) == 0
        await session.commit()


def test_r021_billing_activation_runs_after_the_capture_and_holds_no_readiness_read_because_bp_gates_before_any_order() -> None:
    """R021: Billing activates only a CAPTURED payment, in one transaction under a row lock (activate the subscription, convert and close the trial, pin the package,
    credit the period lot, commit), and holds no readiness read of its own. The readiness of the purchased capabilities is read by Business Platform before any order or
    capture exists (RelationshipPaymentService, covered by the Business Platform tests), so no capture is taken for an offering that cannot be delivered; Billing's
    source order and its retryable failure state (FAILED_RETRYABLE, replayed by the payment reference) are what makes a partial activation recoverable.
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

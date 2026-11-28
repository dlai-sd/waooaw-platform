# Implements: work-contracts/WC-179-login-defects.md WC179-R018 (the faults R004, R005, R008, R013, R016)
# constitutional_basis: C-023, C-026, C-059, C-088
"""The Trial chain against a database built from the REAL init files, as the real billing role.

Every fault a customer found one click at a time (a legacy wallet_buckets shape, forced row security without a billing
policy, a row lock without UPDATE privilege) lived in the gap between code and the real database definitions, because
each side was tested against its own hand-made copy. Here nothing is copied: scripts/test-wc179-trial-chain-postgres.sh
starts a throwaway PostgreSQL whose schema is every file in infrastructure/postgres/init applied in order, and this test
runs the real /trial/start router and service on a connection of the real `billing_runtime` login (a member of
`wbe_app`, NOSUPERUSER NOBYPASSRLS) with the row security migration 60 forced.

The database must be disposable: wallet tables are append-only, so the test leaves its throwaway tenant behind.
It skips unless WC179_TRIAL_CHAIN_DATABASE_URL (a superuser URL of that database) is set.
"""

from __future__ import annotations

import hashlib
import importlib.util
import logging
import os
import secrets
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

import httpx
import psycopg2
import pytest
import pytest_asyncio
from fastapi import FastAPI
from psycopg2 import sql
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from trial.router import _get_trial_service, router as trial_router
from trial.service import TrialService

URL_ENV = "WC179_TRIAL_CHAIN_DATABASE_URL"
BILLING_LOGIN = "billing_runtime"
AGENT_TYPE = "DIGITAL_MARKETING_LOCAL_SERVICE"
AGENT_VERSION = "1.0.0"
FREE_UNITS = {"llm_cloud": 50, "llm_local": 200}
BILLING_SOURCE = Path(__file__).resolve().parents[2] / "src" / "billing-engine"
APPLICATION_ROLES = (
    "business_app",
    "wbe_app",
    "runtime_app",
    "ai_runtime_app",
    "constitutional_app",
    "domain_adapter_app",
)


@contextmanager
def _admin(url: str):
    connection = psycopg2.connect(url)
    connection.autocommit = True
    try:
        with connection.cursor() as cursor:
            yield cursor
    finally:
        connection.close()


@pytest.fixture(scope="module")
def admin_url() -> str:
    url = os.getenv(URL_ENV)
    if not url:
        if os.getenv("WC179_TRIAL_CHAIN_REQUIRED") == "1":
            pytest.fail(f"{URL_ENV} is required when WC179_TRIAL_CHAIN_REQUIRED=1")
        pytest.skip("run through scripts/test-wc179-trial-chain-postgres.sh")
    return url


@pytest.fixture(scope="module")
def billing_url(admin_url: str):
    """A URL for the real billing login; its password exists only for this run of the throwaway database."""
    password = secrets.token_hex(16)
    with _admin(admin_url) as cursor:
        cursor.execute("SELECT to_regclass('business.wallet_accounts') IS NOT NULL")
        assert cursor.fetchone()[0], "the database was not built from infrastructure/postgres/init"
        cursor.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(sql.Identifier(BILLING_LOGIN), sql.Literal(password)))
    parts = urlsplit(admin_url)
    netloc = f"{BILLING_LOGIN}:{password}@{parts.hostname}:{parts.port or 5432}"
    yield urlunsplit((parts.scheme, netloc, parts.path, "", ""))
    with _admin(admin_url) as cursor:
        cursor.execute(sql.SQL("ALTER ROLE {} PASSWORD NULL").format(sql.Identifier(BILLING_LOGIN)))


def _production_database_module():
    """The billing engine's own engine target (asyncpg, no startup parameters), not a test imitation of it."""
    spec = importlib.util.spec_from_file_location("wbe_production_database", BILLING_SOURCE / "database.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest_asyncio.fixture
async def session_factory(billing_url: str):
    database = _production_database_module()
    target, connect_args = database.asyncpg_engine_target(billing_url)
    engine = create_async_engine(target, connect_args=connect_args, **database.POOL_LIVENESS)
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def customer(admin_url: str) -> SimpleNamespace:
    """A new organisation, as registration leaves it, with its own tenant and relationship."""
    created = SimpleNamespace(customer_id=uuid4(), tenant_id=uuid4(), relationship_id=uuid4())
    with _admin(admin_url) as cursor:
        cursor.execute(
            "INSERT INTO business.organisations (id, tenant_id, name) VALUES (%s, %s, %s)",
            (str(created.customer_id), str(created.tenant_id), "WC179 throwaway tenant"),
        )
    return created


def _client(factory: async_sessionmaker[AsyncSession]) -> httpx.AsyncClient:
    # The deployed configuration: WALLET authority, the identity hash recorded, the Demo agent's free units.
    settings = SimpleNamespace(
        TRIAL_FREE_UNITS={AGENT_TYPE: FREE_UNITS},
        WALLET_AUTHORITY="WALLET",
        TRIAL_IDENTITY_BINDING_MODE="RECORD",
    )
    app = FastAPI()
    app.include_router(trial_router)
    app.dependency_overrides[_get_trial_service] = lambda: TrialService(session_factory=factory, settings=settings)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://billing-engine")


def _start_body(customer: SimpleNamespace) -> dict:
    return {
        "customer_id": str(customer.customer_id),
        "agent_type": AGENT_TYPE,
        "agent_version": AGENT_VERSION,
        "phone_verified": True,
        "identity_subject_hash": hashlib.sha256(str(customer.customer_id).encode()).hexdigest(),
        "tenant_id": str(customer.tenant_id),
        "relationship_id": str(customer.relationship_id),
    }


def test_the_connection_is_the_real_billing_role_under_forced_row_security(admin_url: str, billing_url: str) -> None:
    with _admin(admin_url) as cursor:
        cursor.execute("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = %s", (BILLING_LOGIN,))
        assert cursor.fetchone() == (False, False)
        cursor.execute("SELECT pg_has_role(%s, 'wbe_app', 'USAGE')", (BILLING_LOGIN,))
        assert cursor.fetchone()[0], "billing_runtime must be a member of wbe_app"
        cursor.execute(
            "SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid = 'business.trial_allocations'::regclass"
        )
        assert cursor.fetchone()[0], "migration 60 no longer forces row security on trial_allocations; the test proves nothing"


async def test_trial_start_records_the_trial_and_credits_the_wallet(
    admin_url: str, session_factory, customer: SimpleNamespace, caplog
) -> None:
    with caplog.at_level(logging.WARNING):
        async with _client(session_factory) as client:
            response = await client.post("/trial/start", json=_start_body(customer))

    assert response.status_code == 200, response.text
    started = response.json()
    assert started["free_unit_caps"] == FREE_UNITS
    # WALLET authority: the relationship's TRIAL account is the entitlement; no legacy bucket row exists (R013).
    assert started["wallet_bucket_ids"] == []
    # Failures the service deliberately absorbs (pricing lookup, SHADOW credit) must not have happened.
    assert "Trial grant lookup unavailable" not in caplog.text
    assert "Trial wallet credit failed" not in caplog.text

    with _admin(admin_url) as cursor:
        cursor.execute(
            "SELECT status, agent_type, agent_version FROM business.trial_allocations WHERE trial_id = %s AND customer_id = %s",
            (started["trial_id"], str(customer.customer_id)),
        )
        assert cursor.fetchall() == [("ACTIVE", AGENT_TYPE, AGENT_VERSION)]
        cursor.execute(
            "SELECT thread_type, units_granted, units_consumed FROM business.trial_free_unit_ledger "
            "WHERE trial_id = %s ORDER BY thread_type",
            (started["trial_id"],),
        )
        assert cursor.fetchall() == [(thread, units, 0) for thread, units in sorted(FREE_UNITS.items())]
        cursor.execute("SELECT count(*) FROM business.trial_identity_claims WHERE trial_id = %s", (started["trial_id"],))
        assert cursor.fetchone()[0] == 1

        cursor.execute(
            """
            SELECT a.account_class, a.owner_kind, l.lot_kind, l.source_kind, l.credited_paise, l.pinned_versions::text
            FROM business.wallet_accounts a
            JOIN business.wallet_lots l ON l.tenant_id = a.tenant_id AND l.account_id = a.account_id
            WHERE a.tenant_id = %s AND a.relationship_id = %s
            """,
            (str(customer.tenant_id), str(customer.relationship_id)),
        )
        account_class, owner_kind, lot_kind, source_kind, credited, pinned = cursor.fetchone()
        assert (account_class, owner_kind, lot_kind, source_kind) == ("TRIAL", "PLATFORM", "GRANT", "TRIAL_GRANT")
        cursor.execute(
            "SELECT (body->>'amountPaise')::int FROM institutional.pricing_versions "
            "WHERE kind = 'GRANT' AND subject_key = %s AND state = 'EFFECTIVE' ORDER BY version_no DESC LIMIT 1",
            (f"grant:TRIAL|{AGENT_TYPE}|{AGENT_VERSION}",),
        )
        baseline = cursor.fetchone()
        assert baseline is not None, "the Demo pricing baseline no longer carries this agent's TRIAL grant"
        # The grant came from the pricing tables the billing role read, not from the settings fallback.
        assert credited == baseline[0]
        assert "settings" not in pinned
        cursor.execute("SELECT count(*) FROM business.wallet_entries WHERE tenant_id = %s", (str(customer.tenant_id),))
        assert cursor.fetchone()[0] >= 1


async def test_a_retry_after_a_recorded_trial_is_refused_and_the_status_resumes_it(
    session_factory, customer: SimpleNamespace
) -> None:
    async with _client(session_factory) as client:
        first = await client.post("/trial/start", json=_start_body(customer))
        retry = await client.post("/trial/start", json=_start_body(customer))
        status = await client.get(
            f"/trial/status/{customer.customer_id}", params={"agent_type": AGENT_TYPE, "agent_version": AGENT_VERSION}
        )

    assert first.status_code == 200, first.text
    assert retry.status_code == 409
    assert retry.json()["detail"]["code"] == "TRIAL_ALREADY_USED"
    # This is the path the Business Platform takes after a 409 (HttpRelationshipTrialOwnerGateway.StartWbeTrialAsync).
    assert status.status_code == 200, status.text
    assert status.json()["status"] == "ACTIVE"
    assert status.json()["trial_id"] == first.json()["trial_id"]


def _unpoliced_writes(admin_url: str, roles: tuple[str, ...], *, policy_for_role_only: bool) -> list[str]:
    """Tables with forced row security that a role may write but where no policy lets that role's write through."""
    applicable = (
        """
        (0 = ANY (p.polroles) OR EXISTS (
            SELECT 1 FROM unnest(p.polroles) AS m(role_oid) WHERE m.role_oid <> 0 AND pg_has_role(%(role)s, m.role_oid, 'USAGE')))
        """
        if policy_for_role_only
        else "TRUE"
    )
    query = f"""
        SELECT r.rolname || ' ' || n.nspname || '.' || c.relname || ' ' || w.command
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        CROSS JOIN pg_roles r
        CROSS JOIN (VALUES ('INSERT', ARRAY['*', 'a']), ('UPDATE', ARRAY['*', 'w'])) AS w(command, commands)
        WHERE c.relkind IN ('r', 'p') AND c.relrowsecurity AND c.relforcerowsecurity
          AND n.nspname IN ('business', 'institutional', 'billing', 'professional', 'constitutional', 'ai_runtime')
          AND r.rolname = ANY (%(roles)s)
          AND has_any_column_privilege(r.rolname, c.oid, w.command)
          AND NOT EXISTS (
              SELECT 1 FROM pg_policy p
              WHERE p.polrelid = c.oid AND p.polpermissive AND p.polcmd::text = ANY (w.commands)
                AND {applicable.replace("%(role)s", "r.rolname")})
        ORDER BY 1
    """
    with _admin(admin_url) as cursor:
        cursor.execute(query, {"roles": list(roles)})
        return [row[0] for row in cursor.fetchall()]


def test_the_billing_role_can_write_through_every_forced_row_security_table_it_may_write(admin_url: str) -> None:
    # R005: trial_allocations had a billing grant and forced row security but no policy for the billing role, so
    # every insert was refused. The same shape sat on eleven Hire-path tables.
    assert _unpoliced_writes(admin_url, (BILLING_LOGIN,), policy_for_role_only=True) == []


def test_no_application_role_holds_a_write_grant_on_a_table_whose_row_security_has_no_policy(admin_url: str) -> None:
    # R021: my_agents_selection_flash had a business_app grant, forced row security and no policy at all.
    # These tables belong to other agents' journeys (trading, farming, ad spend) and the skills catalog; no Trial or
    # Hire step writes them today. They are listed so that a NEW table in this state fails the build; a journey
    # that starts writing one of them must add its policy in the same change and remove it from this list.
    known_unreached = {
        "ai_runtime_app business.ad_spend_ledger INSERT",
        "business_app business.ad_spend_ledger INSERT",
        "business_app business.ad_spend_ledger UPDATE",
        "business_app business.agent_progressive_state INSERT",
        "business_app business.agent_progressive_state UPDATE",
        "business_app business.client_delivery_score INSERT",
        "business_app business.client_delivery_score UPDATE",
        "business_app business.customer_locations INSERT",
        "business_app business.customer_locations UPDATE",
        "business_app business.farmer_profiles INSERT",
        "business_app business.farmer_profiles UPDATE",
        "business_app business.professional_skills INSERT",
        "business_app business.professional_skills UPDATE",
        "business_app business.professional_templates INSERT",
        "business_app business.professional_templates UPDATE",
        "business_app business.skill_performance_records INSERT",
        "business_app business.skill_performance_records UPDATE",
        "business_app business.subscription_billing_events INSERT",
        "business_app business.subscription_billing_events UPDATE",
        "business_app business.trading_profiles INSERT",
        "business_app business.trading_profiles UPDATE",
        "business_app business.weather_alert_log INSERT",
        "business_app business.weather_alert_log UPDATE",
        "constitutional_app professional.trust_ledger INSERT",
    }
    new_gaps = set(_unpoliced_writes(admin_url, APPLICATION_ROLES, policy_for_role_only=False)) - known_unreached
    assert new_gaps == set()

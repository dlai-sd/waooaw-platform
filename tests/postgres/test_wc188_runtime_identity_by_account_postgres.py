# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md D1 Trial cause 5
# constitutional_basis: C-023, C-026, C-059, C-063
"""The runtime identity fence for a web customer, against a database built from the REAL init files.

scripts/test-wc188-runtime-identity-postgres.sh starts a throwaway PostgreSQL whose schema is every file in
infrastructure/postgres/init applied in order. Identity rows are seeded as a superuser; every call to
identity.lock_conversation_runtime_membership runs on a connection of the real `bp_runtime` login (a member of
`business_app`, NOSUPERUSER NOBYPASSRLS), the role the Business Platform uses.

A web customer's runtime actor is the workspace membership's account id while the binding's subject is the provider
(Keycloak) sub; a channel actor's subject is the account id. Both must resolve, and nothing else may.
It skips unless WC188_RUNTIME_IDENTITY_DATABASE_URL (a superuser URL of that database) is set.
"""

from __future__ import annotations

import os
import secrets
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit, urlunsplit
from uuid import UUID, uuid4

import psycopg2
import pytest
from psycopg2 import errors, sql

URL_ENV = "WC188_RUNTIME_IDENTITY_DATABASE_URL"
LOGIN = "bp_runtime"
ISSUER = "https://identity.test/realms/waooaw"
MIGRATION = Path(__file__).resolve().parents[2] / "infrastructure/postgres/init/99zzzzzzzz-wc188-02-runtime-identity-by-account.sql"
SETTINGS = ("app.identity_issuer", "app.identity_subject", "app.identity_account")
LOCK = "SELECT account_id, membership_id, roles FROM identity.lock_conversation_runtime_membership(%s, %s, %s, %s)"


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
        if os.getenv("WC188_RUNTIME_IDENTITY_REQUIRED") == "1":
            pytest.fail(f"{URL_ENV} is required when WC188_RUNTIME_IDENTITY_REQUIRED=1")
        pytest.skip("run through scripts/test-wc188-runtime-identity-postgres.sh")
    return url


@pytest.fixture(scope="module")
def app_url(admin_url: str):
    """A URL for the real application login; its password exists only for this run of the throwaway database."""
    password = secrets.token_hex(16)
    with _admin(admin_url) as cursor:
        cursor.execute("SELECT to_regprocedure('identity.lock_conversation_runtime_membership(text, uuid, uuid, uuid)') IS NOT NULL")
        assert cursor.fetchone()[0], "the database was not built from infrastructure/postgres/init"
        cursor.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(sql.Identifier(LOGIN), sql.Literal(password)))
    parts = urlsplit(admin_url)
    yield urlunsplit((parts.scheme, f"{LOGIN}:{password}@{parts.hostname}:{parts.port or 5432}", parts.path, "", ""))
    with _admin(admin_url) as cursor:
        cursor.execute(sql.SQL("ALTER ROLE {} PASSWORD NULL").format(sql.Identifier(LOGIN)))


@pytest.fixture
def app(app_url: str):
    connection = psycopg2.connect(app_url)
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


def _seed(
    admin_url: str,
    *,
    subject: str | None = None,
    binding: str = "ACTIVE",
    login: str = "ACTIVE",
    account: str = "ACTIVE",
    membership: str = "ACTIVE",
    organisation: str = "ACTIVE",
    managed: bool = True,
    role: str = "OWNER",
    issuer: str = ISSUER,
) -> SimpleNamespace:
    """One account with a membership in its own organisation; subject defaults to a Keycloak-like uuid (a web customer)."""
    ids = SimpleNamespace(
        tenant=uuid4(),
        account=uuid4(),
        membership=uuid4(),
        login=uuid4(),
        keycloak_sub=str(uuid4()),
        issuer=issuer,
    )
    subject = subject or ids.keycloak_sub
    with _admin(admin_url) as cursor:
        # Foreign keys and guard triggers belong to the registration flow, which is not under test.
        cursor.execute("SET session_replication_role = replica")
        cursor.execute(
            "INSERT INTO business.organisations (id, tenant_id, name, identity_managed, identity_status) VALUES (%s, %s, %s, %s, %s)",
            (str(ids.tenant), str(ids.tenant), "WC188 throwaway", managed, organisation),
        )
        cursor.execute(
            "INSERT INTO identity.accounts (account_id, initial_tenant_id, origin_registration_id, status) VALUES (%s, %s, %s, %s)",
            (str(ids.account), str(ids.tenant), str(uuid4()), account),
        )
        cursor.execute(
            "INSERT INTO identity.login_methods (login_method_id, provider_issuer, broker_alias, provider_subject, account_id, status)"
            " VALUES (%s, %s, 'keycloak', %s, %s, %s)",
            (str(ids.login), issuer, subject, str(ids.account), login),
        )
        _insert_binding(cursor, ids, issuer, subject, binding, ids.login)
        cursor.execute(
            "INSERT INTO identity.memberships (membership_id, account_id, tenant_id, roles, status) VALUES (%s, %s, %s, %s, %s)",
            (str(ids.membership), str(ids.account), str(ids.tenant), [role], membership),
        )
    return ids


def _insert_binding(cursor, ids: SimpleNamespace, issuer: str, subject: str, status: str, login_method: UUID) -> None:
    cursor.execute(
        "INSERT INTO identity.actor_bindings (actor_binding_id, actor_issuer, actor_subject, login_method_id, account_id, status,"
        " proof_source, verified_at, auth_time, trust_config_digest, correlation_id)"
        " VALUES (%s, %s, %s, %s, %s, %s, 'KEYCLOAK_FEDERATED_IDENTITY', now(), now(), %s, %s)",
        (str(uuid4()), issuer, subject, str(login_method), str(ids.account), status, "a" * 64, str(uuid4())),
    )


def _lock(app, issuer: str, actor, tenant, membership=None) -> list[tuple]:
    with app.cursor() as cursor:
        cursor.execute(LOCK, (issuer, str(actor), str(tenant), str(membership) if membership else None))
        rows = cursor.fetchall()
    app.rollback()
    return rows


def _expected(ids: SimpleNamespace, role: str = "OWNER") -> list[tuple]:
    return [(str(ids.account), str(ids.membership), [role])]


def test_web_customer_resolves_by_participant_account_id(admin_url: str, app) -> None:
    ids = _seed(admin_url)

    assert _lock(app, ISSUER, ids.account, ids.tenant) == _expected(ids)
    assert _lock(app, ISSUER, ids.account, ids.tenant, ids.membership) == _expected(ids)
    # The provider subject keeps resolving by subject, as before.
    assert _lock(app, ISSUER, ids.keycloak_sub, ids.tenant) == _expected(ids)


def test_manager_web_customer_resolves(admin_url: str, app) -> None:
    ids = _seed(admin_url, role="MANAGER")

    assert _lock(app, ISSUER, ids.account, ids.tenant) == _expected(ids, "MANAGER")


def test_channel_actor_still_resolves_by_its_subject(admin_url: str, app) -> None:
    ids = _seed(admin_url)
    channel = _seed(admin_url)
    with _admin(admin_url) as cursor:
        cursor.execute("UPDATE identity.actor_bindings SET actor_subject = %s WHERE account_id = %s", (str(channel.account), str(channel.account)))

    assert _lock(app, ISSUER, channel.account, channel.tenant) == _expected(channel)
    assert _lock(app, ISSUER, ids.account, ids.tenant) == _expected(ids)


@pytest.mark.parametrize("channel", [False, True], ids=["web", "channel"])
def test_wrong_issuer_resolves_nothing(admin_url: str, app, channel: bool) -> None:
    ids = _seed(admin_url, subject=None)
    if channel:
        with _admin(admin_url) as cursor:
            cursor.execute("UPDATE identity.actor_bindings SET actor_subject = %s WHERE account_id = %s", (str(ids.account), str(ids.account)))

    assert _lock(app, ISSUER, ids.account, ids.tenant) == _expected(ids)
    assert _lock(app, "https://other.test/realms/waooaw", ids.account, ids.tenant) == []


@pytest.mark.parametrize(
    "state",
    [
        {"binding": "RETIRED"},
        {"login": "RETIRED"},
        {"account": "INACTIVE"},
        {"membership": "SUSPENDED"},
        {"membership": "REMOVED"},
        {"organisation": "INACTIVE"},
        {"managed": False},
        {"role": "VIEWER"},
    ],
    ids=lambda state: "-".join(f"{key}-{value}" for key, value in state.items()),
)
def test_web_customer_that_is_not_current_resolves_nothing(admin_url: str, app, state: dict) -> None:
    ids = _seed(admin_url, **state)

    assert _lock(app, ISSUER, ids.account, ids.tenant) == []


def test_other_tenant_and_other_membership_resolve_nothing(admin_url: str, app) -> None:
    ids = _seed(admin_url)
    other = _seed(admin_url)

    assert _lock(app, ISSUER, ids.account, other.tenant) == []
    assert _lock(app, ISSUER, ids.account, ids.tenant, other.membership) == []
    assert _lock(app, ISSUER, uuid4(), ids.tenant) == []


def test_channel_actor_with_a_retired_binding_is_not_resolved_through_its_account(admin_url: str, app) -> None:
    ids = _seed(admin_url)
    with _admin(admin_url) as cursor:
        cursor.execute("SET session_replication_role = replica")
        _insert_binding(cursor, ids, ISSUER, str(ids.account), "RETIRED", uuid4())

    assert _lock(app, ISSUER, ids.account, ids.tenant) == []
    assert _lock(app, ISSUER, ids.keycloak_sub, ids.tenant) == _expected(ids)


def test_session_settings_are_restored(admin_url: str, app) -> None:
    ids = _seed(admin_url)
    with app.cursor() as cursor:
        for setting in SETTINGS:
            cursor.execute("SELECT set_config(%s, 'before', true)", (setting,))
        for actor in (ids.account, ids.keycloak_sub, uuid4()):
            cursor.execute(LOCK, (ISSUER, str(actor), str(ids.tenant), None))
            cursor.fetchall()
            for setting in SETTINGS:
                cursor.execute("SELECT current_setting(%s, true)", (setting,))
                assert cursor.fetchone()[0] == "before"
    app.rollback()


def test_new_policies_belong_to_the_function_owner_alone(admin_url: str, app) -> None:
    with _admin(admin_url) as cursor:
        cursor.execute(
            "SELECT tablename, policyname, cmd, roles::text, with_check FROM pg_policies"
            " WHERE policyname IN ('runtime_account_read', 'runtime_account_row_lock', 'resolver_account_scope', 'resolver_account_row_lock')"
            " ORDER BY tablename, policyname"
        )
        policies = cursor.fetchall()
        cursor.execute(
            "SELECT p.prosecdef, p.proowner::regrole::text, p.proconfig, p.proacl::text FROM pg_proc p"
            " WHERE p.oid = 'identity.lock_conversation_runtime_membership(text, uuid, uuid, uuid)'::regprocedure"
        )
        function = cursor.fetchone()
    assert [(row[0], row[1], row[2], row[3]) for row in policies] == [
        ("actor_bindings", "runtime_account_read", "SELECT", "{identity_resolver_owner}"),
        ("actor_bindings", "runtime_account_row_lock", "UPDATE", "{identity_resolver_owner}"),
        ("organisations", "resolver_account_row_lock", "UPDATE", "{identity_resolver_owner}"),
        ("organisations", "resolver_account_scope", "SELECT", "{identity_resolver_owner}"),
    ]
    assert [row[4] for row in policies if row[2] == "UPDATE"] == ["false", "false"]
    assert function[0] and function[1] == "identity_resolver_owner"
    assert "search_path=pg_catalog" in function[2] and "row_security=on" in function[2]
    assert not any(entry.startswith("=") for entry in function[3].strip("{}").split(","))
    assert "business_app=X/identity_resolver_owner" in function[3]


def test_business_app_cannot_use_the_account_policy(admin_url: str, app) -> None:
    ids = _seed(admin_url)
    with app.cursor() as cursor:
        cursor.execute("SELECT set_config('app.identity_issuer', %s, true), set_config('app.identity_account', %s, true)", (ISSUER, str(ids.account)))
        cursor.execute("SELECT count(*) FROM identity.actor_bindings")
        assert cursor.fetchone()[0] == 0
        cursor.execute("SELECT count(*) FROM identity.memberships")
        assert cursor.fetchone()[0] == 0
    app.rollback()
    with app.cursor() as cursor, pytest.raises(errors.InsufficientPrivilege):
        cursor.execute("SET ROLE identity_resolver_owner")
    app.rollback()


def test_account_policy_never_lets_the_function_owner_change_a_binding(admin_url: str) -> None:
    ids = _seed(admin_url)
    with _admin(admin_url) as cursor:
        cursor.execute("SET ROLE identity_resolver_owner")
        cursor.execute("SELECT set_config('app.identity_issuer', %s, false), set_config('app.identity_account', %s, false)", (ISSUER, str(ids.account)))
        cursor.execute("SELECT count(*) FROM identity.actor_bindings")
        assert cursor.fetchone()[0] == 1
        with pytest.raises(errors.InsufficientPrivilege):
            cursor.execute("UPDATE identity.actor_bindings SET status = 'RETIRED' WHERE account_id = %s", (str(ids.account),))


def test_migration_replay_keeps_the_fence(admin_url: str, app) -> None:
    ids = _seed(admin_url)
    migration = MIGRATION.read_text(encoding="utf-8")
    with _admin(admin_url) as cursor:
        cursor.execute(migration)
        cursor.execute(migration)

    assert _lock(app, ISSUER, ids.account, ids.tenant) == _expected(ids)

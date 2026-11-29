# Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R011
# constitutional_basis: C-023, C-026, C-059, C-063
"""The Professional Runtime execution state against a database built from the REAL init files, as the real runtime role.

test_wc180_execution_state.py proves the store's behaviour over a fake database. Here nothing is faked: the
asyncpg executor the runtime ships runs as the real `pr_runtime` login (a member of `runtime_app`, NOSUPERUSER
NOBYPASSRLS) against the real professional.relationship_execution_* tables, grants and row-security policies, built by
scripts/test-wc179-trial-chain-postgres.sh from every file in infrastructure/postgres/init.

The database must be disposable. It skips unless WC180_EXECUTION_STATE_DATABASE_URL (a superuser URL of that database)
is set, and fails instead when WC180_EXECUTION_STATE_REQUIRED=1.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import secrets
import threading
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

asyncpg = pytest.importorskip("asyncpg")

from execution_state_persistence import AsyncpgSqlExecutor, ExecutionStateUnavailableError, PostgresExecutionState  # noqa: E402
from relationship_workspace import RelationshipExecutionStore  # noqa: E402
from workload_identity import ServiceAuthError  # noqa: E402

URL_ENV = "WC180_EXECUTION_STATE_DATABASE_URL"
RUNTIME_LOGIN = "pr_runtime"
STATE_TABLES = (
    "relationship_execution_projections",
    "relationship_execution_work_items",
    "relationship_execution_controls",
    "relationship_execution_idempotency",
    "relationship_execution_trials",
)


def _unit_helpers():
    path = Path(__file__).with_name("test_wc180_execution_state.py")
    spec = importlib.util.spec_from_file_location("wc180_execution_state_unit_helpers", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


helpers = _unit_helpers()


def _admin(url: str, statement: str, *args: object, fetch: bool = False):
    async def run():
        connection = await asyncpg.connect(url)
        try:
            return await (connection.fetch if fetch else connection.execute)(statement, *args)
        finally:
            await connection.close()

    return asyncio.run(run())


@pytest.fixture(scope="module")
def admin_url() -> str:
    url = os.getenv(URL_ENV)
    if not url:
        if os.getenv("WC180_EXECUTION_STATE_REQUIRED") == "1":
            pytest.fail(f"{URL_ENV} is required when WC180_EXECUTION_STATE_REQUIRED=1")
        pytest.skip("run through scripts/test-wc179-trial-chain-postgres.sh")
    return url


@pytest.fixture(scope="module")
def runtime_url(admin_url: str):
    """A URL for the real runtime login; its password exists only for this run of the throwaway database."""
    password = secrets.token_hex(16)
    present = _admin(admin_url, "SELECT to_regclass('professional.relationship_execution_trials') IS NOT NULL", fetch=True)
    assert present[0][0], "the database was not built from infrastructure/postgres/init"
    _admin(admin_url, f"ALTER ROLE {RUNTIME_LOGIN} PASSWORD '{password}'")
    parts = urlsplit(admin_url)
    netloc = f"{RUNTIME_LOGIN}:{password}@{parts.hostname}:{parts.port or 5432}"
    yield urlunsplit((parts.scheme, netloc, parts.path, "", ""))
    _admin(admin_url, f"ALTER ROLE {RUNTIME_LOGIN} PASSWORD NULL")


@pytest.fixture
def replicas(runtime_url: str):
    """Each store has its own pool, as each replica or restarted process would."""
    executors: list[AsyncpgSqlExecutor] = []

    def build() -> RelationshipExecutionStore:
        executor = AsyncpgSqlExecutor(runtime_url)
        executors.append(executor)
        return RelationshipExecutionStore(PostgresExecutionState(executor))

    yield build
    for executor in executors:
        executor.close()


@pytest.fixture
def tenants(admin_url: str):
    owned = [str(uuid.uuid4()), str(uuid.uuid4())]
    yield owned
    for table in ("idempotency", "controls", "trials", "work_items", "projections"):
        _admin(admin_url, f"DELETE FROM professional.relationship_execution_{table} WHERE tenant_id = ANY($1::uuid[])", owned)


def test_the_connection_is_the_real_runtime_role_under_forced_row_security(admin_url: str, runtime_url: str) -> None:
    role = _admin(
        admin_url,
        "SELECT rolsuper, rolbypassrls, pg_has_role(rolname, 'runtime_app', 'USAGE') FROM pg_roles WHERE rolname = $1",
        RUNTIME_LOGIN,
        fetch=True,
    )
    assert tuple(role[0].values()) == (False, False, True)
    secured = _admin(
        admin_url,
        "SELECT relname FROM pg_class WHERE relnamespace = 'professional'::regnamespace AND relname = ANY($1::text[]) "
        "AND relrowsecurity AND relforcerowsecurity",
        list(STATE_TABLES),
        fetch=True,
    )
    assert sorted(row[0] for row in secured) == sorted(STATE_TABLES)


def test_no_state_table_is_writable_by_the_runtime_role_without_a_policy_for_it(admin_url: str) -> None:
    unpoliced = _admin(
        admin_url,
        """
        SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'professional' AND c.relname LIKE 'relationship_execution_%' AND c.relkind = 'r'
          AND (has_any_column_privilege('runtime_app', c.oid, 'INSERT') OR has_any_column_privilege('runtime_app', c.oid, 'UPDATE'))
          AND NOT EXISTS (
              SELECT 1 FROM pg_policy p
              WHERE p.polrelid = c.oid AND p.polpermissive AND p.polcmd::text IN ('*', 'a')
                AND (0 = ANY (p.polroles) OR EXISTS (
                    SELECT 1 FROM unnest(p.polroles) AS m(role_oid)
                    WHERE m.role_oid <> 0 AND pg_has_role('runtime_app', m.role_oid, 'USAGE'))))
        """,
        fetch=True,
    )
    assert unpoliced == []


def test_state_written_by_one_process_is_read_back_by_a_new_one(replicas, tenants: list[str]) -> None:
    tenant, relationship = tenants[0], uuid.uuid4()
    context = helpers._context(tenant, relationship_id=str(relationship))
    trial = helpers._trial()
    work_item = helpers._work_item()
    before_restart = replicas()
    started = before_restart.start_trial(context, relationship, trial)
    before_restart.record_work(tenant, relationship, work_item)
    projection = before_restart.projection(tenant, relationship)
    receipt = before_restart.submit(context, helpers._control(projection.projection_version), "idempotency-a", "digest-a")

    after_restart = replicas()

    assert after_restart.projection(tenant, relationship) == projection
    assert after_restart.start_trial(context, relationship, trial) == started.model_copy(update={"replayed": True})
    replay = after_restart.submit(context, helpers._control("ignored"), "idempotency-a", "digest-a")
    assert (replay.control_id, replay.replayed) == (receipt.control_id, True)
    assert after_restart.outcome(context, receipt.control_id).status == "PENDING"
    with pytest.raises(ServiceAuthError, match="EXECUTION_IDEMPOTENCY_CONFLICT"):
        after_restart.submit(context, helpers._control("ignored"), "idempotency-a", "digest-b")
    with pytest.raises(ServiceAuthError, match="EXECUTION_WORK_REVISION_CONFLICT"):
        after_restart.record_work(tenant, relationship, work_item)


def test_two_replicas_receiving_the_same_request_together_accept_it_once(replicas, tenants: list[str]) -> None:
    tenant, relationship = tenants[0], uuid.uuid4()
    context = helpers._context(tenant, relationship_id=str(relationship))
    first, second = replicas(), replicas()
    first.start_trial(context, relationship, helpers._trial())
    version = first.projection(tenant, relationship).projection_version
    results: list = []
    start = threading.Barrier(2)

    def submit(replica: RelationshipExecutionStore) -> None:
        start.wait()
        results.append(replica.submit(context, helpers._control(version), "idempotency-a", "digest-a"))

    threads = [threading.Thread(target=submit, args=(replica,)) for replica in (first, second)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(result.replayed for result in results) == [False, True]
    assert results[0].control_id == results[1].control_id


def test_the_database_isolates_tenants_even_for_the_same_relationship_and_key(replicas, tenants: list[str]) -> None:
    owner_tenant, other_tenant = tenants
    relationship = uuid.uuid4()
    store = replicas()
    store.start_trial(helpers._context(owner_tenant, relationship_id=str(relationship)), relationship, helpers._trial())
    receipt = store.submit(
        helpers._context(owner_tenant, relationship_id=str(relationship)),
        helpers._control(store.projection(owner_tenant, relationship).projection_version),
        "idempotency-a",
        "digest-a",
    )

    other_context = helpers._context(other_tenant, relationship_id=str(relationship))
    assert store.projection(other_tenant, relationship).state == "UNAVAILABLE"
    assert store.outcome(other_context, receipt.control_id) is None
    own = store.submit(other_context, helpers._control("none"), "idempotency-a", "digest-a")
    assert own.replayed is False and own.control_id != receipt.control_id


def test_the_runtime_role_sees_no_row_without_a_tenant_and_cannot_delete_or_rewrite_what_it_wrote(
    admin_url: str, runtime_url: str, replicas, tenants: list[str]
) -> None:
    tenant, relationship = tenants[0], uuid.uuid4()
    replicas().start_trial(helpers._context(tenant, relationship_id=str(relationship)), relationship, helpers._trial())
    assert (
        _admin(
            admin_url,
            "SELECT count(*) FROM professional.relationship_execution_trials WHERE tenant_id = $1::uuid",
            tenant,
            fetch=True,
        )[0][0]
        == 1
    )

    executor = AsyncpgSqlExecutor(runtime_url)
    try:
        with executor.transaction() as session:
            assert session.fetch("SELECT count(*) AS n FROM professional.relationship_execution_trials")[0]["n"] == 0
        for statement in (
            "DELETE FROM professional.relationship_execution_trials WHERE tenant_id = $1::uuid",
            "UPDATE professional.relationship_execution_trials SET body = '{}'::jsonb WHERE tenant_id = $1::uuid",
            "UPDATE professional.relationship_execution_controls SET outcome = '{}'::jsonb WHERE tenant_id = $1::uuid",
        ):
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                with executor.transaction() as session:
                    session.execute("SELECT set_config('app.current_tenant_id', $1, true)", tenant)
                    session.execute(statement, tenant)
        with pytest.raises(asyncpg.PostgresError):
            with executor.transaction() as session:
                session.execute("SELECT set_config('app.current_tenant_id', $1, true)", tenants[1])
                session.execute(
                    "INSERT INTO professional.relationship_execution_trials (tenant_id, relationship_id, trial_id, body) "
                    "VALUES ($1::uuid, $2::uuid, $3::uuid, '{}'::jsonb)",
                    tenant,
                    str(uuid.uuid4()),
                    str(uuid.uuid4()),
                )
    finally:
        executor.close()


def test_an_unreachable_database_is_reported_unavailable_not_invented() -> None:
    executor = AsyncpgSqlExecutor("postgresql://pr_runtime:unused@127.0.0.1:1/waooaw", timeout_seconds=2)
    store = RelationshipExecutionStore(PostgresExecutionState(executor))
    tenant, relationship = str(uuid.uuid4()), uuid.uuid4()
    try:
        assert store.projection(tenant, relationship).state == "UNAVAILABLE"
        with pytest.raises(ExecutionStateUnavailableError):
            store.start_trial(helpers._context(tenant, relationship_id=str(relationship)), relationship, helpers._trial())
    finally:
        executor.close()

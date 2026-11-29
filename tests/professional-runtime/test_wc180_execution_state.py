# Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R011
# constitutional_basis: C-023, C-026, C-049, C-059, C-063
"""The Professional Runtime's execution state survives a restart, is shared by replicas and is tenant isolated.

The durable store runs over a fake database that behaves like the real tables: it keeps rows across store objects, scopes
every row to the tenant the transaction set (as the row-security policy does), rolls a failed transaction back and
serialises writers of a relationship (as the advisory lock does). The real tables, grants and policies are proved by
test_wc180_execution_state_postgres.py when a database is available.
"""

from __future__ import annotations

import json
import logging
import sys
import threading
import types
import uuid
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import execution_state_persistence as persistence
import relationship_workspace as module
from execution_state_persistence import (
    AsyncpgSqlExecutor,
    ExecutionStateUnavailableError,
    InMemoryExecutionState,
    PostgresExecutionState,
)
from relationship_workspace import (
    ExecutionControlRequest,
    ExecutionWorkItem,
    RelationshipExecutionStore,
    RelationshipTrialStartRequest,
)
from workload_identity import DelegatedContext, ServiceAuthError

TENANT_A = str(uuid.uuid4())
TENANT_B = str(uuid.uuid4())
RELATIONSHIP_ID = uuid.uuid4()


class FakeDatabase:
    """Rows live here, not in a store, so a new store over the same database is a restarted or second replica."""

    def __init__(self) -> None:
        self.rows: dict[str, dict[tuple, object]] = {}
        self.lock = threading.Lock()
        self.down = False
        self.fail_statement: str | None = None
        self.transactions: list[list[tuple]] = []

    def backend(self) -> PostgresExecutionState:
        return PostgresExecutionState(FakeExecutor(self))

    def count(self, table: str) -> int:
        return len(self.rows.get(table, {}))


class FakeExecutor:
    def __init__(self, database: FakeDatabase) -> None:
        self._database = database

    @contextmanager
    def transaction(self):
        database = self._database
        if database.down:
            raise ConnectionError("database is down")
        with database.lock:
            snapshot = deepcopy(database.rows)
            statements: list[tuple] = []
            try:
                yield FakeSession(database, statements)
            except BaseException:
                database.rows = snapshot
                raise
            finally:
                database.transactions.append(statements)


class FakeSession:
    def __init__(self, database: FakeDatabase, statements: list[tuple]) -> None:
        self._database = database
        self._statements = statements
        self._tenant: str | None = None

    def execute(self, statement: str, *args: object) -> None:
        self.fetch(statement, *args)

    def fetch(self, statement: str, *args: object):
        database = self._database
        if database.down or database.fail_statement == statement:
            raise ConnectionError("database failed")
        self._statements.append((statement, *args))
        if statement == persistence.SET_TENANT:
            self._tenant = args[0]
            return []
        if statement == persistence.LOCK_RELATIONSHIP:
            return []
        visible = self._tenant is not None and args[0] == self._tenant
        read = {
            persistence.GET_PROJECTION: ("projections", 2, lambda row: [{"body": row}]),
            persistence.GET_WORK_ITEM: ("work", 3, lambda row: [{"body": row[1]}]),
            persistence.GET_TRIAL: ("trials", 2, lambda row: [{"body": row[1]}]),
            persistence.FIND_CONTROL_ID: ("idempotency", 5, lambda row: [{"control_id": row}]),
            persistence.GET_CONTROL: ("controls", 2, lambda row: [row]),
        }
        if statement in read:
            table, key_size, shape = read[statement]
            row = database.rows.get(table, {}).get(tuple(args[:key_size]))
            return shape(row) if visible and row is not None else []
        if statement == persistence.LIST_WORK_ITEMS:
            rows = database.rows.get("work", {})
            owned = sorted(key for key in rows if key[:2] == tuple(args[:2]))
            return [{"body": rows[key][1]} for key in owned] if visible else []
        if not visible:
            raise PermissionError("new row violates row-level security policy")
        if statement == persistence.PUT_PROJECTION:
            database.rows.setdefault("projections", {})[tuple(args[:2])] = args[3]
        elif statement == persistence.PUT_WORK_ITEM:
            work = database.rows.setdefault("work", {})
            current = work.get(tuple(args[:3]))
            if current is not None and current[0] >= args[3]:
                return []
            work[tuple(args[:3])] = (args[3], args[4])
            return [{"revision": args[3]}]
        elif statement == persistence.PUT_CONTROL:
            controls = database.rows.setdefault("controls", {})
            key = (args[0], args[2])
            assert key not in controls, "duplicate control"
            controls[key] = {
                "control_id": args[2],
                "relationship_id": args[1],
                "request_digest": args[3],
                "receipt": args[4],
                "outcome": args[5],
            }
        elif statement == persistence.PUT_IDEMPOTENCY:
            idempotency = database.rows.setdefault("idempotency", {})
            key = tuple(args[:5])
            assert key not in idempotency, "duplicate idempotency binding"
            idempotency[key] = args[5]
        elif statement == persistence.PUT_TRIAL:
            trials = database.rows.setdefault("trials", {})
            key = tuple(args[:2])
            assert key not in trials, "second trial for a relationship"
            trials[key] = (args[2], args[3])
        else:
            raise AssertionError(f"unexpected statement {statement}")
        return []


def _volatile_backend_factory():
    shared = InMemoryExecutionState()
    return lambda: shared


def _durable_backend_factory():
    database = FakeDatabase()
    return database.backend


@pytest.fixture(params=["shared-process-memory", "durable-database"])
def backend_factory(request):
    return _volatile_backend_factory() if request.param == "shared-process-memory" else _durable_backend_factory()


def _context(tenant_id: str = TENANT_A, **overrides) -> DelegatedContext:
    context = DelegatedContext(
        schema_version="1.0",
        key_id="key-1",
        issuer_uri="spiffe://waooaw.ci/workload/business-platform",
        target_audience="urn:waooaw:service:professional-runtime",
        method="POST",
        route="/api/v1/internal/relationships/{relationshipId}/workspace-controls",
        operation="submitRelationshipExecutionControl",
        contract_major=1,
        actor_subject="actor-a",
        actor_source="BP_SESSION",
        effective_role="EMPLOYER",
        tenant_id=tenant_id,
        relationship_id=str(RELATIONSHIP_ID),
        purpose="PAUSE_WORK",
        subject_reference="work-a",
        request_digest="a" * 64,
        command_id="command-a",
        idempotency_key="idempotency-a",
        expected_versions={"execution": "7"},
        issued_at=1,
        not_before=1,
        expires_at=2,
        envelope_id="envelope-a",
        correlation_id=str(uuid.uuid4()),
    )
    return replace(context, **overrides)


def _control(expected_version: str) -> ExecutionControlRequest:
    return ExecutionControlRequest.model_validate(
        {
            "schemaVersion": "1.0",
            "expectedProjectionVersion": expected_version,
            "payload": {"controlKind": "PAUSE_WORK", "workItemId": str(uuid.uuid4()), "reason": "Customer pause"},
        }
    )


def _trial() -> RelationshipTrialStartRequest:
    starts_at = datetime.now(timezone.utc)
    return RelationshipTrialStartRequest.model_validate(
        {
            "schemaVersion": "1.0",
            "agentInstanceId": str(uuid.uuid4()),
            "professionalAdmissionId": str(uuid.uuid4()),
            "professionalType": "DMA",
            "professionalVersion": "1.0.0",
            "trialId": str(uuid.uuid4()),
            "startsAt": starts_at.isoformat(),
            "expiresAt": (starts_at + timedelta(days=14)).isoformat(),
            "inferenceTier": "LOCAL",
            "paidProviderFallback": False,
            "credentialUseAllowed": False,
            "externalActionsAllowed": False,
        }
    )


def _work_item(revision: int = 1, work_item_id: uuid.UUID | None = None, **overrides) -> ExecutionWorkItem:
    values = {
        "workItemId": str(work_item_id or uuid.uuid4()),
        "agentInstanceId": str(uuid.uuid4()),
        "skillId": "draft-post",
        "skillVersion": "1.0.0",
        "invocationId": str(uuid.uuid4()),
        "revision": revision,
        "state": "RUNNING",
        "effect": "Draft a post",
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }
    return ExecutionWorkItem.model_validate({**values, **overrides})


def test_a_restarted_runtime_keeps_the_trial_the_control_and_the_idempotency_record(backend_factory) -> None:
    before_restart = RelationshipExecutionStore(backend_factory())
    trial = _trial()
    started = before_restart.start_trial(_context(), RELATIONSHIP_ID, trial)
    projection = before_restart.projection(TENANT_A, RELATIONSHIP_ID)
    receipt = before_restart.submit(_context(), _control(projection.projection_version), "idempotency-a", "digest-a")

    after_restart = RelationshipExecutionStore(backend_factory())

    assert after_restart.projection(TENANT_A, RELATIONSHIP_ID) == projection
    assert projection.state == "CURRENT"
    replayed_trial = after_restart.start_trial(_context(), RELATIONSHIP_ID, trial)
    assert replayed_trial == started.model_copy(update={"replayed": True})
    replayed_control = after_restart.submit(_context(), _control("ignored"), "idempotency-a", "digest-a")
    assert replayed_control.control_id == receipt.control_id
    assert replayed_control.replayed is True
    assert replayed_control.status == "PENDING"
    outcome = after_restart.outcome(_context(), receipt.control_id)
    assert outcome is not None and outcome.control_id == receipt.control_id and outcome.status == "PENDING"
    with pytest.raises(ServiceAuthError, match="EXECUTION_IDEMPOTENCY_CONFLICT"):
        after_restart.submit(_context(), _control("ignored"), "idempotency-a", "digest-b")


def test_a_restarted_runtime_keeps_work_items_and_still_refuses_a_stale_revision(backend_factory) -> None:
    work_item = _work_item()
    RelationshipExecutionStore(backend_factory()).record_work(TENANT_A, RELATIONSHIP_ID, work_item)

    after_restart = RelationshipExecutionStore(backend_factory())
    current = after_restart.is_current_work_item(
        TENANT_A,
        RELATIONSHIP_ID,
        work_item.work_item_id,
        1,
        work_item.invocation_id,
        work_item.agent_instance_id,
        "draft-post",
        "1.0.0",
    )
    assert current is True
    assert after_restart.projection(TENANT_A, RELATIONSHIP_ID).projection_version == "work-1"
    with pytest.raises(ServiceAuthError, match="EXECUTION_WORK_REVISION_CONFLICT"):
        after_restart.record_work(TENANT_A, RELATIONSHIP_ID, work_item)

    after_restart.record_work(TENANT_A, RELATIONSHIP_ID, work_item.model_copy(update={"revision": 2, "state": "STOPPED"}))
    third_replica = RelationshipExecutionStore(backend_factory())
    assert third_replica.projection(TENANT_A, RELATIONSHIP_ID).items[0].state == "STOPPED"
    assert (
        third_replica.is_current_work_item(
            TENANT_A,
            RELATIONSHIP_ID,
            work_item.work_item_id,
            2,
            work_item.invocation_id,
            work_item.agent_instance_id,
            "draft-post",
            "1.0.0",
        )
        is False
    )


def test_two_replicas_accept_one_request_once_even_when_both_receive_it_together(backend_factory) -> None:
    replicas = [RelationshipExecutionStore(backend_factory()), RelationshipExecutionStore(backend_factory())]
    replicas[0].start_trial(_context(), RELATIONSHIP_ID, _trial())
    version = replicas[0].projection(TENANT_A, RELATIONSHIP_ID).projection_version
    results: list = []
    start = threading.Barrier(2)

    def submit(replica: RelationshipExecutionStore) -> None:
        start.wait()
        results.append(replica.submit(_context(), _control(version), "idempotency-a", "digest-a"))

    threads = [threading.Thread(target=submit, args=(replica,)) for replica in replicas]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(result.replayed for result in results) == [False, True]
    assert results[0].control_id == results[1].control_id


def test_a_trial_accepted_by_one_replica_conflicts_with_a_different_trial_on_another(backend_factory) -> None:
    first, second = RelationshipExecutionStore(backend_factory()), RelationshipExecutionStore(backend_factory())
    first.start_trial(_context(), RELATIONSHIP_ID, _trial())

    with pytest.raises(ServiceAuthError, match="TRIAL_BINDING_CONFLICT"):
        second.start_trial(_context(), RELATIONSHIP_ID, _trial())


def test_a_tenant_never_reads_or_replays_another_tenants_state(backend_factory) -> None:
    owner = RelationshipExecutionStore(backend_factory())
    other = RelationshipExecutionStore(backend_factory())
    owner.start_trial(_context(TENANT_A), RELATIONSHIP_ID, _trial())
    receipt = owner.submit(
        _context(TENANT_A), _control(owner.projection(TENANT_A, RELATIONSHIP_ID).projection_version), "idempotency-a", "digest-a"
    )
    work_item = _work_item()
    owner.record_work(TENANT_A, RELATIONSHIP_ID, work_item)

    assert other.projection(TENANT_B, RELATIONSHIP_ID).state == "UNAVAILABLE"
    assert other.outcome(_context(TENANT_B), receipt.control_id) is None
    assert not other.is_current_work_item(
        TENANT_B,
        RELATIONSHIP_ID,
        work_item.work_item_id,
        1,
        work_item.invocation_id,
        work_item.agent_instance_id,
        "draft-post",
        "1.0.0",
    )
    own = other.submit(_context(TENANT_B), _control("none"), "idempotency-a", "digest-a")
    assert own.replayed is False and own.control_id != receipt.control_id and own.status == "BLOCKED"
    assert other.start_trial(_context(TENANT_B), RELATIONSHIP_ID, _trial()).replayed is False


def test_the_database_transaction_names_the_tenant_and_locks_the_relationship_before_any_row_is_touched() -> None:
    database = FakeDatabase()
    store = RelationshipExecutionStore(database.backend())
    store.start_trial(_context(TENANT_B), RELATIONSHIP_ID, _trial())
    store.projection(TENANT_A, RELATIONSHIP_ID)

    write, read = database.transactions
    assert write[0] == (persistence.SET_TENANT, TENANT_B)
    assert write[1] == (persistence.LOCK_RELATIONSHIP, f"{TENANT_B}:{RELATIONSHIP_ID}")
    assert read[0] == (persistence.SET_TENANT, TENANT_A)
    assert all(statement[0] != persistence.LOCK_RELATIONSHIP for statement in read)


def test_a_session_for_one_tenant_cannot_read_or_write_the_rows_of_another() -> None:
    database = FakeDatabase()
    backend = database.backend()
    with backend.transaction(TENANT_A, RELATIONSHIP_ID) as transaction:
        transaction.put_trial(RELATIONSHIP_ID, uuid.uuid4(), json.dumps({"owner": "a"}))

    with backend.transaction(TENANT_B) as transaction:
        assert transaction.get_trial(RELATIONSHIP_ID) is None
    with pytest.raises(PermissionError):
        with FakeExecutor(database).transaction() as session:
            session.execute(persistence.SET_TENANT, TENANT_B)
            session.execute(persistence.PUT_TRIAL, TENANT_A, str(RELATIONSHIP_ID), str(uuid.uuid4()), "{}")
    assert database.count("trials") == 1


def test_an_unavailable_database_answers_unavailable_and_never_invents_state() -> None:
    database = FakeDatabase()
    store = RelationshipExecutionStore(database.backend())
    store.start_trial(_context(), RELATIONSHIP_ID, _trial())
    work_item = _work_item()
    store.record_work(TENANT_A, RELATIONSHIP_ID, work_item)

    database.down = True
    projection = store.projection(TENANT_A, RELATIONSHIP_ID)
    assert (projection.state, projection.projection_version, projection.items) == ("UNAVAILABLE", "unavailable-1", [])
    assert (
        store.is_current_work_item(
            TENANT_A,
            RELATIONSHIP_ID,
            work_item.work_item_id,
            1,
            work_item.invocation_id,
            work_item.agent_instance_id,
            "draft-post",
            "1.0.0",
        )
        is False
    )
    for write in (
        lambda: store.start_trial(_context(), uuid.uuid4(), _trial()),
        lambda: store.submit(_context(), _control("x"), "idempotency-b", "digest-b"),
        lambda: store.record_work(TENANT_A, RELATIONSHIP_ID, _work_item(2, work_item.work_item_id)),
        lambda: store.outcome(_context(), uuid.uuid4()),
    ):
        with pytest.raises(ExecutionStateUnavailableError):
            write()

    database.down = False
    assert store.projection(TENANT_A, RELATIONSHIP_ID).state == "CURRENT"
    assert database.count("controls") == 0


def test_a_failure_in_the_middle_of_a_write_leaves_nothing_behind_and_the_retry_is_not_a_replay() -> None:
    database = FakeDatabase()
    store = RelationshipExecutionStore(database.backend())
    store.start_trial(_context(), RELATIONSHIP_ID, _trial())
    version = store.projection(TENANT_A, RELATIONSHIP_ID).projection_version

    database.fail_statement = persistence.PUT_IDEMPOTENCY
    with pytest.raises(ExecutionStateUnavailableError):
        store.submit(_context(), _control(version), "idempotency-a", "digest-a")
    database.fail_statement = None

    assert database.count("controls") == 0 and database.count("idempotency") == 0
    retry = store.submit(_context(), _control(version), "idempotency-a", "digest-a")
    assert retry.replayed is False and retry.status == "PENDING"


def test_a_tenant_that_is_not_a_uuid_is_refused_by_the_durable_store_instead_of_being_stored() -> None:
    store = RelationshipExecutionStore(FakeDatabase().backend())

    with pytest.raises(ExecutionStateUnavailableError):
        store.start_trial(_context("tenant-a"), RELATIONSHIP_ID, _trial())
    assert store.projection("tenant-a", RELATIONSHIP_ID).state == "UNAVAILABLE"


def test_the_endpoints_answer_503_when_the_state_cannot_be_written_and_unavailable_when_it_cannot_be_read(
    monkeypatch,
) -> None:
    async def authorize(request, route, operation, relationship_id, body=None, *args, request_digest=None, **kwargs):
        return _context()

    monkeypatch.setattr(module, "authorize_service_request", authorize)
    database = FakeDatabase()
    app = FastAPI()
    app.state.relationship_execution_store = RelationshipExecutionStore(database.backend())
    app.include_router(module.router)
    client = TestClient(app)
    base = f"/api/v1/internal/relationships/{RELATIONSHIP_ID}"
    trial_body = _trial().model_dump(by_alias=True, mode="json")
    control_body = _control("1").model_dump(by_alias=True, mode="json")
    headers = {"Idempotency-Key": str(uuid.uuid4())}

    database.down = True
    trial = client.post(f"{base}/evaluation-trial", json=trial_body)
    control = client.post(f"{base}/workspace-controls", json=control_body, headers=headers)
    projection = client.get(f"{base}/workspace-execution")
    reconciliation = client.get(f"{base}/workspace-controls/{uuid.uuid4()}")

    assert (trial.status_code, control.status_code, reconciliation.status_code) == (503, 503, 503)
    assert trial.json()["code"] == control.json()["code"] == "EXECUTION_STATE_UNAVAILABLE"
    assert projection.status_code == 200
    assert projection.json()["state"] == "UNAVAILABLE" and projection.json()["projectionVersion"] == "unavailable-1"

    database.down = False
    accepted = client.post(f"{base}/evaluation-trial", json=trial_body)
    restarted = TestClient(_app_over(database))
    assert accepted.status_code == 200 and accepted.json()["replayed"] is False
    assert restarted.get(f"{base}/workspace-execution").json()["state"] == "CURRENT"


def _app_over(database: FakeDatabase) -> FastAPI:
    app = FastAPI()
    app.state.relationship_execution_store = RelationshipExecutionStore(database.backend())
    app.include_router(module.router)
    return app


def test_without_a_database_url_the_runtime_uses_volatile_state_and_says_so_once(caplog) -> None:
    with caplog.at_level(logging.WARNING, logger=module.logger.name):
        volatile = module.build_execution_state_backend(None)
    durable = module.build_execution_state_backend("postgresql://pr_runtime:secret@pgbouncer:5432/waooaw")

    assert volatile.durable is False and durable.durable is True
    assert [record.getMessage().startswith("volatile execution state") for record in caplog.records] == [True]
    assert "secret" not in caplog.text
    store = RelationshipExecutionStore(volatile)
    store.start_trial(_context(), RELATIONSHIP_ID, _trial())
    assert (
        RelationshipExecutionStore(module.build_execution_state_backend(None)).projection(TENANT_A, RELATIONSHIP_ID).state
        == "UNAVAILABLE"
    )


class _FakeConnection:
    def __init__(self, log: list[str]) -> None:
        self.log = log

    def transaction(self):
        return self

    async def start(self) -> None:
        self.log.append("begin")

    async def commit(self) -> None:
        self.log.append("commit")

    async def rollback(self) -> None:
        self.log.append("rollback")

    async def execute(self, statement: str, *args: object) -> None:
        self.log.append(f"execute {args}")

    async def fetch(self, statement: str, *args: object):
        self.log.append(f"fetch {args}")
        return [{"body": "{}"}]


def test_the_asyncpg_executor_commits_on_success_rolls_back_on_failure_and_opens_one_pool(monkeypatch) -> None:
    log: list[str] = []
    pools: list[dict] = []

    class Pool:
        async def acquire(self):
            return _FakeConnection(log)

        async def release(self, connection) -> None:
            log.append("release")

        async def close(self) -> None:
            log.append("close")

    async def create_pool(dsn, **options):
        pools.append({"dsn": dsn, **options})
        return Pool()

    monkeypatch.setitem(sys.modules, "asyncpg", types.SimpleNamespace(create_pool=create_pool))
    executor = AsyncpgSqlExecutor("postgresql+asyncpg://pr_runtime@pgbouncer/waooaw")
    try:
        with executor.transaction() as session:
            session.execute("SELECT 1", "x")
            assert session.fetch("SELECT 2", "y") == [{"body": "{}"}]
        with pytest.raises(ValueError):
            with executor.transaction() as session:
                session.execute("SELECT 3")
                raise ValueError("business rule")
    finally:
        executor.close()

    assert len(pools) == 1
    assert pools[0]["dsn"] == "postgresql://pr_runtime@pgbouncer/waooaw"
    assert pools[0]["statement_cache_size"] == 0
    assert log == [
        "begin",
        "execute ('x',)",
        "fetch ('y',)",
        "commit",
        "release",
        "begin",
        "execute ()",
        "rollback",
        "release",
        "close",
    ]

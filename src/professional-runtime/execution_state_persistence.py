"""Durable storage for the Professional Runtime relationship execution state (WC180-R011)."""

# Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R011; adr/ADR-057 section 7
# constitutional_basis: C-023, C-026, C-049, C-059, C-063

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import threading
import uuid
from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from threading import Lock
from typing import Any, Protocol

logger = logging.getLogger(__name__)

SET_TENANT = "SELECT set_config('app.current_tenant_id', $1, true)"
# Serialises writers of one relationship across replicas for the length of the transaction.
LOCK_RELATIONSHIP = "SELECT pg_advisory_xact_lock(hashtextextended($1, 0))"
GET_PROJECTION = (
    "SELECT body FROM professional.relationship_execution_projections WHERE tenant_id = $1::uuid AND relationship_id = $2::uuid"
)
PUT_PROJECTION = (
    "INSERT INTO professional.relationship_execution_projections "
    "(tenant_id, relationship_id, projection_version, body) VALUES ($1::uuid, $2::uuid, $3, $4::jsonb) "
    "ON CONFLICT (tenant_id, relationship_id) DO UPDATE SET "
    "projection_version = EXCLUDED.projection_version, body = EXCLUDED.body, updated_at = clock_timestamp()"
)
GET_WORK_ITEM = (
    "SELECT body FROM professional.relationship_execution_work_items "
    "WHERE tenant_id = $1::uuid AND relationship_id = $2::uuid AND work_item_id = $3::uuid"
)
LIST_WORK_ITEMS = (
    "SELECT body FROM professional.relationship_execution_work_items "
    "WHERE tenant_id = $1::uuid AND relationship_id = $2::uuid ORDER BY work_item_id"
)
PUT_WORK_ITEM = (
    "INSERT INTO professional.relationship_execution_work_items "
    "(tenant_id, relationship_id, work_item_id, revision, body) VALUES ($1::uuid, $2::uuid, $3::uuid, $4, $5::jsonb) "
    "ON CONFLICT (tenant_id, relationship_id, work_item_id) DO UPDATE SET "
    "revision = EXCLUDED.revision, body = EXCLUDED.body, updated_at = clock_timestamp() "
    "WHERE professional.relationship_execution_work_items.revision < EXCLUDED.revision "
    "RETURNING revision"
)
FIND_CONTROL_ID = (
    "SELECT control_id FROM professional.relationship_execution_idempotency "
    "WHERE tenant_id = $1::uuid AND relationship_id = $2::uuid AND actor_subject = $3 "
    "AND operation = $4 AND idempotency_key = $5"
)
GET_CONTROL = (
    "SELECT control_id, relationship_id, request_digest, receipt, outcome "
    "FROM professional.relationship_execution_controls WHERE tenant_id = $1::uuid AND control_id = $2::uuid"
)
PUT_CONTROL = (
    "INSERT INTO professional.relationship_execution_controls "
    "(tenant_id, relationship_id, control_id, request_digest, receipt, outcome) "
    "VALUES ($1::uuid, $2::uuid, $3::uuid, $4, $5::jsonb, $6::jsonb)"
)
PUT_IDEMPOTENCY = (
    "INSERT INTO professional.relationship_execution_idempotency "
    "(tenant_id, relationship_id, actor_subject, operation, idempotency_key, control_id) "
    "VALUES ($1::uuid, $2::uuid, $3, $4, $5, $6::uuid)"
)
GET_TRIAL = (
    "SELECT body FROM professional.relationship_execution_trials WHERE tenant_id = $1::uuid AND relationship_id = $2::uuid"
)
PUT_TRIAL = (
    "INSERT INTO professional.relationship_execution_trials (tenant_id, relationship_id, trial_id, body) "
    "VALUES ($1::uuid, $2::uuid, $3::uuid, $4::jsonb)"
)


class ExecutionStateUnavailableError(RuntimeError):
    """The execution state could not be read or written; the caller must say so and must not invent a state."""


@dataclass(frozen=True)
class ControlRecord:
    control_id: uuid.UUID
    relationship_id: uuid.UUID
    request_digest: str
    receipt_json: str
    outcome_json: str


class ExecutionStateTransaction(Protocol):
    """One tenant's view of the state; it cannot name another tenant's rows."""

    def get_projection(self, relationship_id: uuid.UUID) -> str | None: ...

    def put_projection(self, relationship_id: uuid.UUID, projection_version: str, body: str) -> None: ...

    def get_work_item(self, relationship_id: uuid.UUID, work_item_id: uuid.UUID) -> str | None: ...

    def list_work_items(self, relationship_id: uuid.UUID) -> list[str]: ...

    def put_work_item(self, relationship_id: uuid.UUID, work_item_id: uuid.UUID, revision: int, body: str) -> bool: ...

    def find_control_id(
        self, relationship_id: uuid.UUID, actor_subject: str, operation: str, idempotency_key: str
    ) -> uuid.UUID | None: ...

    def get_control(self, control_id: uuid.UUID) -> ControlRecord | None: ...

    def put_control(self, record: ControlRecord, actor_subject: str, operation: str, idempotency_key: str) -> None:
        """Store the control and its idempotency binding together."""

    def get_trial(self, relationship_id: uuid.UUID) -> str | None: ...

    def put_trial(self, relationship_id: uuid.UUID, trial_id: uuid.UUID, body: str) -> None: ...


class ExecutionStateBackend(Protocol):
    durable: bool

    def transaction(
        self, tenant_id: str, relationship_id: uuid.UUID | None = None
    ) -> AbstractContextManager[ExecutionStateTransaction]:
        """Open an atomic unit of work; with a relationship it also excludes other writers of that relationship."""


class InMemoryExecutionState:
    """Process-local state for unit tests and for a runtime with no database; it is lost on restart."""

    durable = False

    def __init__(self) -> None:
        self._lock = Lock()
        self._projections: dict[tuple[str, uuid.UUID], tuple[str, str]] = {}
        self._work: dict[tuple[str, uuid.UUID, uuid.UUID], tuple[int, str]] = {}
        self._controls: dict[tuple[str, uuid.UUID], ControlRecord] = {}
        self._idempotency: dict[tuple[str, uuid.UUID, str, str, str], uuid.UUID] = {}
        self._trials: dict[tuple[str, uuid.UUID], tuple[uuid.UUID, str]] = {}

    def transaction(
        self, tenant_id: str, relationship_id: uuid.UUID | None = None
    ) -> AbstractContextManager[ExecutionStateTransaction]:
        return _InMemoryUnitOfWork(self, tenant_id)


class _InMemoryUnitOfWork:
    def __init__(self, state: InMemoryExecutionState, tenant_id: str) -> None:
        self._state = state
        self._tenant = tenant_id

    def __enter__(self) -> ExecutionStateTransaction:
        self._state._lock.acquire()
        return _InMemoryTransaction(self._state, self._tenant)

    def __exit__(self, *_: object) -> None:
        self._state._lock.release()


class _InMemoryTransaction:
    def __init__(self, state: InMemoryExecutionState, tenant_id: str) -> None:
        self._state = state
        self._tenant = tenant_id

    def get_projection(self, relationship_id: uuid.UUID) -> str | None:
        entry = self._state._projections.get((self._tenant, relationship_id))
        return None if entry is None else entry[1]

    def put_projection(self, relationship_id: uuid.UUID, projection_version: str, body: str) -> None:
        self._state._projections[(self._tenant, relationship_id)] = (projection_version, body)

    def get_work_item(self, relationship_id: uuid.UUID, work_item_id: uuid.UUID) -> str | None:
        entry = self._state._work.get((self._tenant, relationship_id, work_item_id))
        return None if entry is None else entry[1]

    def list_work_items(self, relationship_id: uuid.UUID) -> list[str]:
        return [
            body
            for (tenant, relationship, _), (_, body) in sorted(self._state._work.items(), key=lambda item: str(item[0][2]))
            if (tenant, relationship) == (self._tenant, relationship_id)
        ]

    def put_work_item(self, relationship_id: uuid.UUID, work_item_id: uuid.UUID, revision: int, body: str) -> bool:
        key = (self._tenant, relationship_id, work_item_id)
        current = self._state._work.get(key)
        if current is not None and current[0] >= revision:
            return False
        self._state._work[key] = (revision, body)
        return True

    def find_control_id(
        self, relationship_id: uuid.UUID, actor_subject: str, operation: str, idempotency_key: str
    ) -> uuid.UUID | None:
        return self._state._idempotency.get((self._tenant, relationship_id, actor_subject, operation, idempotency_key))

    def get_control(self, control_id: uuid.UUID) -> ControlRecord | None:
        return self._state._controls.get((self._tenant, control_id))

    def put_control(self, record: ControlRecord, actor_subject: str, operation: str, idempotency_key: str) -> None:
        self._state._controls[(self._tenant, record.control_id)] = record
        self._state._idempotency[(self._tenant, record.relationship_id, actor_subject, operation, idempotency_key)] = (
            record.control_id
        )

    def get_trial(self, relationship_id: uuid.UUID) -> str | None:
        entry = self._state._trials.get((self._tenant, relationship_id))
        return None if entry is None else entry[1]

    def put_trial(self, relationship_id: uuid.UUID, trial_id: uuid.UUID, body: str) -> None:
        self._state._trials[(self._tenant, relationship_id)] = (trial_id, body)


class SqlSession(Protocol):
    def execute(self, statement: str, *args: object) -> None: ...

    def fetch(self, statement: str, *args: object) -> Sequence[Mapping[str, Any]]: ...


class SqlExecutor(Protocol):
    def transaction(self) -> AbstractContextManager[SqlSession]:
        """A database transaction that commits when the block ends and rolls back when it raises."""


def _text(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value)


class PostgresExecutionState:
    """Execution state in the runtime's own PostgreSQL schema, one transaction per operation, tenant set per transaction."""

    durable = True

    def __init__(self, executor: SqlExecutor) -> None:
        self._executor = executor

    def transaction(
        self, tenant_id: str, relationship_id: uuid.UUID | None = None
    ) -> AbstractContextManager[ExecutionStateTransaction]:
        try:
            tenant = str(uuid.UUID(tenant_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ExecutionStateUnavailableError("The tenant is not a durable execution owner") from exc
        return _PostgresUnitOfWork(self._executor, tenant, relationship_id)


class _PostgresUnitOfWork:
    def __init__(self, executor: SqlExecutor, tenant: str, relationship_id: uuid.UUID | None) -> None:
        self._executor = executor
        self._tenant = tenant
        self._relationship_id = relationship_id
        self._context: AbstractContextManager[SqlSession] | None = None

    def __enter__(self) -> ExecutionStateTransaction:
        context = self._executor.transaction()
        try:
            session = context.__enter__()
        except Exception as exc:
            raise ExecutionStateUnavailableError("The execution state database is unavailable") from exc
        try:
            session.execute(SET_TENANT, self._tenant)
            if self._relationship_id is not None:
                session.fetch(LOCK_RELATIONSHIP, f"{self._tenant}:{self._relationship_id}")
        except Exception as exc:
            try:
                context.__exit__(type(exc), exc, exc.__traceback__)
            except Exception:
                logger.warning("execution state rollback failed", exc_info=True)
            raise ExecutionStateUnavailableError("The execution state database is unavailable") from exc
        self._context = context
        return _PostgresTransaction(session, self._tenant)

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool | None:
        assert self._context is not None
        try:
            return self._context.__exit__(exc_type, exc, tb)  # type: ignore[arg-type]
        except Exception as error:
            if exc_type is None:
                raise ExecutionStateUnavailableError("The execution state could not be committed") from error
            raise


class _PostgresTransaction:
    def __init__(self, session: SqlSession, tenant: str) -> None:
        self._session = session
        self._tenant = tenant

    def _fetch(self, statement: str, *args: object) -> list[Mapping[str, Any]]:
        try:
            return list(self._session.fetch(statement, self._tenant, *args))
        except Exception as exc:
            raise ExecutionStateUnavailableError("The execution state database is unavailable") from exc

    def get_projection(self, relationship_id: uuid.UUID) -> str | None:
        rows = self._fetch(GET_PROJECTION, str(relationship_id))
        return _text(rows[0]["body"]) if rows else None

    def put_projection(self, relationship_id: uuid.UUID, projection_version: str, body: str) -> None:
        self._fetch(PUT_PROJECTION, str(relationship_id), projection_version, body)

    def get_work_item(self, relationship_id: uuid.UUID, work_item_id: uuid.UUID) -> str | None:
        rows = self._fetch(GET_WORK_ITEM, str(relationship_id), str(work_item_id))
        return _text(rows[0]["body"]) if rows else None

    def list_work_items(self, relationship_id: uuid.UUID) -> list[str]:
        return [_text(row["body"]) for row in self._fetch(LIST_WORK_ITEMS, str(relationship_id))]

    def put_work_item(self, relationship_id: uuid.UUID, work_item_id: uuid.UUID, revision: int, body: str) -> bool:
        return bool(self._fetch(PUT_WORK_ITEM, str(relationship_id), str(work_item_id), revision, body))

    def find_control_id(
        self, relationship_id: uuid.UUID, actor_subject: str, operation: str, idempotency_key: str
    ) -> uuid.UUID | None:
        rows = self._fetch(FIND_CONTROL_ID, str(relationship_id), actor_subject, operation, idempotency_key)
        return uuid.UUID(str(rows[0]["control_id"])) if rows else None

    def get_control(self, control_id: uuid.UUID) -> ControlRecord | None:
        rows = self._fetch(GET_CONTROL, str(control_id))
        if not rows:
            return None
        row = rows[0]
        return ControlRecord(
            control_id=uuid.UUID(str(row["control_id"])),
            relationship_id=uuid.UUID(str(row["relationship_id"])),
            request_digest=row["request_digest"],
            receipt_json=_text(row["receipt"]),
            outcome_json=_text(row["outcome"]),
        )

    def put_control(self, record: ControlRecord, actor_subject: str, operation: str, idempotency_key: str) -> None:
        self._fetch(
            PUT_CONTROL,
            str(record.relationship_id),
            str(record.control_id),
            record.request_digest,
            record.receipt_json,
            record.outcome_json,
        )
        self._fetch(
            PUT_IDEMPOTENCY,
            str(record.relationship_id),
            actor_subject,
            operation,
            idempotency_key,
            str(record.control_id),
        )

    def get_trial(self, relationship_id: uuid.UUID) -> str | None:
        rows = self._fetch(GET_TRIAL, str(relationship_id))
        return _text(rows[0]["body"]) if rows else None

    def put_trial(self, relationship_id: uuid.UUID, trial_id: uuid.UUID, body: str) -> None:
        self._fetch(PUT_TRIAL, str(relationship_id), str(trial_id), body)


class AsyncpgSqlExecutor:
    """Runs asyncpg on a private event-loop thread so the store stays synchronous for its callers.

    The pool is opened on first use, so a database that is down when the runtime starts never prevents it from
    serving and each later operation retries the connection. The URL is the provisioned `pr_runtime` PgBouncer URL:
    statement caching is off because transaction pooling does not keep server-side prepared statements.
    """

    def __init__(self, database_url: str, *, max_connections: int = 5, timeout_seconds: float = 10.0) -> None:
        self._dsn = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
        self._max_connections = max_connections
        self._timeout = timeout_seconds
        self._start = Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._pool: Any = None
        self._pool_lock: asyncio.Lock | None = None

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        with self._start:
            if self._loop is None:
                loop = asyncio.new_event_loop()
                self._pool_lock = asyncio.Lock()
                self._thread = threading.Thread(target=loop.run_forever, name="execution-state-database", daemon=True)
                self._thread.start()
                self._loop = loop
            return self._loop

    def _call(self, coroutine: Any) -> Any:
        future = asyncio.run_coroutine_threadsafe(coroutine, self._ensure_loop())
        try:
            return future.result(self._timeout + 5)
        except concurrent.futures.TimeoutError:
            future.cancel()
            raise

    async def _acquire(self) -> tuple[Any, Any]:
        import asyncpg

        assert self._pool_lock is not None
        async with self._pool_lock:
            if self._pool is None:
                self._pool = await asyncpg.create_pool(
                    self._dsn,
                    min_size=1,
                    max_size=self._max_connections,
                    statement_cache_size=0,
                    timeout=self._timeout,
                    command_timeout=self._timeout,
                )
        connection = await self._pool.acquire()
        transaction = connection.transaction()
        try:
            await transaction.start()
        except BaseException:
            await self._pool.release(connection)
            raise
        return connection, transaction

    async def _finish(self, connection: Any, transaction: Any, commit: bool) -> None:
        try:
            await (transaction.commit() if commit else transaction.rollback())
        finally:
            await self._pool.release(connection)

    def transaction(self) -> AbstractContextManager[SqlSession]:
        return _AsyncpgTransaction(self)

    def close(self) -> None:
        with self._start:
            loop, pool, thread = self._loop, self._pool, self._thread
            self._loop = self._pool = self._thread = None
        if loop is not None:
            if pool is not None:
                asyncio.run_coroutine_threadsafe(pool.close(), loop).result(self._timeout)
            loop.call_soon_threadsafe(loop.stop)
            # The loop must be closed after its thread stops running it, or it is reported as an unclosed event loop.
            if thread is not None:
                thread.join(self._timeout)
            if not loop.is_running():
                loop.close()


class _AsyncpgTransaction:
    def __init__(self, executor: AsyncpgSqlExecutor) -> None:
        self._executor = executor
        self._connection: Any = None
        self._transaction: Any = None

    def __enter__(self) -> SqlSession:
        self._connection, self._transaction = self._executor._call(self._executor._acquire())
        return _AsyncpgSession(self._executor, self._connection)

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        try:
            self._executor._call(self._executor._finish(self._connection, self._transaction, exc_type is None))
        except Exception:
            if exc_type is None:
                raise
            logger.warning("execution state rollback failed", exc_info=True)
        return False


class _AsyncpgSession:
    def __init__(self, executor: AsyncpgSqlExecutor, connection: Any) -> None:
        self._executor = executor
        self._connection = connection

    def execute(self, statement: str, *args: object) -> None:
        self._executor._call(self._connection.execute(statement, *args))

    def fetch(self, statement: str, *args: object) -> list[dict[str, Any]]:
        rows = self._executor._call(self._connection.fetch(statement, *args))
        return [dict(row) for row in rows]

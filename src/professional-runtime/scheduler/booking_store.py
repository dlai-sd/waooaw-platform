# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §4 K3, §8 (ScheduleBookingStore), §12 GK-R005, GK-R012 (WC216-R037, WC216-R044)
# Constitutional basis: C-023, C-049, C-059, C-063
"""The booking record: a workflow's own record keyed by item, digest and channel, tenant and relationship scoped. It is not the calendar."""

from __future__ import annotations

import threading
from collections.abc import Callable
from contextlib import AbstractContextManager, suppress
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Protocol
from uuid import UUID

from execution_state_persistence import LOCK_RELATIONSHIP, SET_TENANT, SqlExecutor, SqlSession

REQUESTED = "REQUESTED"
SCHEDULED = "SCHEDULED"
WAITING = "WAITING"
DISPATCHING = "DISPATCHING"
RETRYING = "RETRYING"
COMPLETED = "COMPLETED"
SLIPPED = "SLIPPED"
CANCELLED = "CANCELLED"
HALTED = "HALTED"
BOOKING_STATES = (REQUESTED, SCHEDULED, WAITING, DISPATCHING, RETRYING, COMPLETED, SLIPPED, CANCELLED, HALTED)
# A finished booking is never moved again; its history stays on the timeline.
TERMINAL_STATES = frozenset({COMPLETED, SLIPPED, CANCELLED, HALTED})

SET_RELATIONSHIP = "SELECT set_config('app.current_relationship_id', $1, true)"
_COLUMNS = (
    "booking_id, tenant_id, relationship_id, item_id, item_version, artifact_id, artifact_digest, channel, "
    "scheduled_for, state, attempts, reason, created_at, updated_at"
)
FIND_BOOKING = (
    f"SELECT {_COLUMNS} FROM professional.schedule_bookings "  # noqa: S608 - the column list is a constant
    "WHERE tenant_id = $1::uuid AND relationship_id = $2::uuid AND artifact_digest = $3 AND channel = $4"
)
GET_BOOKING = f"SELECT {_COLUMNS} FROM professional.schedule_bookings WHERE tenant_id = $1::uuid AND booking_id = $2::uuid"  # noqa: S608
LIST_BOOKINGS = (
    f"SELECT {_COLUMNS} FROM professional.schedule_bookings "  # noqa: S608
    "WHERE tenant_id = $1::uuid AND relationship_id = $2::uuid AND channel = $3 ORDER BY scheduled_for, booking_id"
)
INSERT_BOOKING = (
    "INSERT INTO professional.schedule_bookings (booking_id, tenant_id, relationship_id, item_id, item_version, artifact_id, "
    "artifact_digest, channel, scheduled_for, state, attempts, reason, created_at, updated_at) "
    "VALUES ($1::uuid, $2::uuid, $3::uuid, $4::uuid, $5, $6::uuid, $7, $8, $9, $10, $11, $12, $13, $14) "
    "ON CONFLICT (relationship_id, artifact_digest, channel) DO NOTHING RETURNING booking_id"
)
UPDATE_BOOKING = (
    "UPDATE professional.schedule_bookings SET state = COALESCE($3::text, state), "  # noqa: S608 - the column list is a constant
    "scheduled_for = COALESCE($4::timestamptz, scheduled_for), attempts = COALESCE($5::integer, attempts), "
    "reason = COALESCE($6::text, reason), item_version = COALESCE($7::integer, item_version), updated_at = clock_timestamp() "
    "WHERE tenant_id = $1::uuid AND booking_id = $2::uuid AND state NOT IN ('COMPLETED', 'SLIPPED', 'CANCELLED', 'HALTED') "
    f"RETURNING {_COLUMNS}"
)


class ScheduleStoreUnavailableError(RuntimeError):
    """The booking record could not be read or written; the caller says so and does not invent a booking."""


class DuplicateBookingError(Exception):
    """One booking per relationship, artifact digest and channel: the record refuses a second."""


class BookingNotFoundError(KeyError):
    """No booking of this tenant has that id."""


@dataclass(frozen=True)
class Booking:
    booking_id: str
    tenant_id: str
    relationship_id: str
    item_id: str
    item_version: int
    artifact_id: str
    artifact_digest: str
    channel: str
    scheduled_for: datetime
    state: str
    attempts: int
    reason: str
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if self.state not in BOOKING_STATES:
            raise ValueError(f"unknown booking state {self.state!r}")
        if self.scheduled_for.tzinfo is None or self.created_at.tzinfo is None or self.updated_at.tzinfo is None:
            raise ValueError("booking times carry a time zone")


class ScheduleBookingStore(Protocol):
    """Everything is scoped by tenant: a call can never read or write another tenant's booking."""

    durable: bool

    def find(self, tenant_id: str, relationship_id: str, artifact_digest: str, channel: str) -> Booking | None: ...

    def get(self, tenant_id: str, booking_id: str) -> Booking | None: ...

    def list_channel(self, tenant_id: str, relationship_id: str, channel: str) -> list[Booking]: ...

    def add(self, booking: Booking) -> Booking:
        """Insert; raises DuplicateBookingError when the relationship already holds that digest and channel."""

    def book(
        self,
        tenant_id: str,
        relationship_id: str,
        artifact_digest: str,
        channel: str,
        decide: Callable[[list[Booking]], Booking | None],
    ) -> tuple[Booking | None, bool]:
        """Atomic per relationship: the existing booking when there is one (False), else `decide(bookings of the channel)` stored (True)."""

    def update(
        self,
        tenant_id: str,
        booking_id: str,
        *,
        state: str | None = None,
        scheduled_for: datetime | None = None,
        attempts: int | None = None,
        reason: str | None = None,
        item_version: int | None = None,
    ) -> Booking:
        """Change a booking that is not finished; a finished one is returned unchanged. Raises BookingNotFoundError."""


class InMemoryScheduleBookingStore:
    """Process-local store for tests and for a runtime with no database; it is lost on restart."""

    durable = False

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._lock = threading.RLock()
        self._rows: dict[tuple[str, str], Booking] = {}
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def find(self, tenant_id: str, relationship_id: str, artifact_digest: str, channel: str) -> Booking | None:
        with self._lock:
            return next(
                (
                    row
                    for (tenant, _), row in self._rows.items()
                    if tenant == tenant_id
                    and row.relationship_id == relationship_id
                    and row.artifact_digest == artifact_digest
                    and row.channel == channel
                ),
                None,
            )

    def get(self, tenant_id: str, booking_id: str) -> Booking | None:
        with self._lock:
            return self._rows.get((tenant_id, booking_id))

    def list_channel(self, tenant_id: str, relationship_id: str, channel: str) -> list[Booking]:
        with self._lock:
            rows = [
                row
                for (tenant, _), row in self._rows.items()
                if tenant == tenant_id and row.relationship_id == relationship_id and row.channel == channel
            ]
        return sorted(rows, key=lambda row: (row.scheduled_for, row.booking_id))

    def add(self, booking: Booking) -> Booking:
        with self._lock:
            # The unique key of the table is (relationship, digest, channel) whoever owns the row.
            if any(
                row.relationship_id == booking.relationship_id
                and row.artifact_digest == booking.artifact_digest
                and row.channel == booking.channel
                for row in self._rows.values()
            ):
                raise DuplicateBookingError(booking.artifact_digest)
            self._rows[(booking.tenant_id, booking.booking_id)] = booking
            return booking

    def book(
        self,
        tenant_id: str,
        relationship_id: str,
        artifact_digest: str,
        channel: str,
        decide: Callable[[list[Booking]], Booking | None],
    ) -> tuple[Booking | None, bool]:
        with self._lock:
            existing = self.find(tenant_id, relationship_id, artifact_digest, channel)
            if existing is not None:
                return existing, False
            draft = decide(self.list_channel(tenant_id, relationship_id, channel))
            if draft is None:
                return None, False
            return self.add(draft), True

    def update(
        self,
        tenant_id: str,
        booking_id: str,
        *,
        state: str | None = None,
        scheduled_for: datetime | None = None,
        attempts: int | None = None,
        reason: str | None = None,
        item_version: int | None = None,
    ) -> Booking:
        with self._lock:
            current = self._rows.get((tenant_id, booking_id))
            if current is None:
                raise BookingNotFoundError(booking_id)
            if current.state in TERMINAL_STATES:
                return current
            changed = replace(
                current,
                state=state or current.state,
                scheduled_for=scheduled_for or current.scheduled_for,
                attempts=current.attempts if attempts is None else attempts,
                reason=reason or current.reason,
                item_version=current.item_version if item_version is None else item_version,
                updated_at=self._clock(),
            )
            self._rows[(tenant_id, booking_id)] = changed
            return changed


def _booking(row: Any) -> Booking:
    return Booking(
        booking_id=str(row["booking_id"]),
        tenant_id=str(row["tenant_id"]),
        relationship_id=str(row["relationship_id"]),
        item_id=str(row["item_id"]),
        item_version=int(row["item_version"]),
        artifact_id=str(row["artifact_id"]),
        artifact_digest=str(row["artifact_digest"]),
        channel=str(row["channel"]),
        scheduled_for=row["scheduled_for"],
        state=str(row["state"]),
        attempts=int(row["attempts"]),
        reason=str(row["reason"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class PostgresScheduleBookingStore:
    """`professional.schedule_bookings` under forced row security: the tenant is set for every transaction.

    The relationship's advisory lock is held for the length of `book`, so two replicas planning for one relationship cannot both
    take the last slot of a day.
    """

    durable = True

    def __init__(self, executor: SqlExecutor) -> None:
        self._executor = executor

    def _scoped(
        self, tenant_id: str, relationship_id: str | None = None, *, lock: bool = False
    ) -> AbstractContextManager[SqlSession]:
        try:
            tenant = str(UUID(tenant_id))
            relationship = str(UUID(relationship_id)) if relationship_id is not None else None
        except (ValueError, TypeError, AttributeError) as error:
            raise ScheduleStoreUnavailableError("the tenant or relationship is not a durable owner") from error
        return _ScopedTransaction(self._executor, tenant, relationship, lock)

    def find(self, tenant_id: str, relationship_id: str, artifact_digest: str, channel: str) -> Booking | None:
        with self._scoped(tenant_id, relationship_id) as session:
            rows = session.fetch(FIND_BOOKING, tenant_id, relationship_id, artifact_digest, channel)
        return _booking(rows[0]) if rows else None

    def get(self, tenant_id: str, booking_id: str) -> Booking | None:
        with self._scoped(tenant_id) as session:
            rows = session.fetch(GET_BOOKING, tenant_id, booking_id)
        return _booking(rows[0]) if rows else None

    def list_channel(self, tenant_id: str, relationship_id: str, channel: str) -> list[Booking]:
        with self._scoped(tenant_id, relationship_id) as session:
            rows = session.fetch(LIST_BOOKINGS, tenant_id, relationship_id, channel)
        return [_booking(row) for row in rows]

    @staticmethod
    def _insert(session: SqlSession, booking: Booking) -> bool:
        rows = session.fetch(
            INSERT_BOOKING,
            booking.booking_id,
            booking.tenant_id,
            booking.relationship_id,
            booking.item_id,
            booking.item_version,
            booking.artifact_id,
            booking.artifact_digest,
            booking.channel,
            booking.scheduled_for,
            booking.state,
            booking.attempts,
            booking.reason,
            booking.created_at,
            booking.updated_at,
        )
        return bool(rows)

    def add(self, booking: Booking) -> Booking:
        with self._scoped(booking.tenant_id, booking.relationship_id) as session:
            if not self._insert(session, booking):
                raise DuplicateBookingError(booking.artifact_digest)
        return booking

    def book(
        self,
        tenant_id: str,
        relationship_id: str,
        artifact_digest: str,
        channel: str,
        decide: Callable[[list[Booking]], Booking | None],
    ) -> tuple[Booking | None, bool]:
        with self._scoped(tenant_id, relationship_id, lock=True) as session:
            found = session.fetch(FIND_BOOKING, tenant_id, relationship_id, artifact_digest, channel)
            if found:
                return _booking(found[0]), False
            draft = decide([_booking(row) for row in session.fetch(LIST_BOOKINGS, tenant_id, relationship_id, channel)])
            if draft is None:
                return None, False
            if not self._insert(session, draft):
                raise DuplicateBookingError(artifact_digest)
            return draft, True

    def update(
        self,
        tenant_id: str,
        booking_id: str,
        *,
        state: str | None = None,
        scheduled_for: datetime | None = None,
        attempts: int | None = None,
        reason: str | None = None,
        item_version: int | None = None,
    ) -> Booking:
        with self._scoped(tenant_id) as session:
            rows = session.fetch(UPDATE_BOOKING, tenant_id, booking_id, state, scheduled_for, attempts, reason, item_version)
            if rows:
                return _booking(rows[0])
            current = session.fetch(GET_BOOKING, tenant_id, booking_id)
        if not current:
            raise BookingNotFoundError(booking_id)
        return _booking(current[0])


class _ScopedTransaction:
    """One transaction with the tenant (and relationship) set for row security; opening it can fail only as `unavailable`."""

    def __init__(self, executor: SqlExecutor, tenant: str, relationship: str | None, lock: bool) -> None:
        self._executor = executor
        self._tenant = tenant
        self._relationship = relationship
        self._lock = lock
        self._context: AbstractContextManager[SqlSession] | None = None

    def __enter__(self) -> SqlSession:
        context = self._executor.transaction()
        try:
            session = context.__enter__()
        except Exception as error:
            raise ScheduleStoreUnavailableError("the schedule database is unavailable") from error
        try:
            session.execute(SET_TENANT, self._tenant)
            if self._relationship is not None:
                session.execute(SET_RELATIONSHIP, self._relationship)
                if self._lock:
                    session.fetch(LOCK_RELATIONSHIP, f"{self._tenant}:{self._relationship}")
        except Exception as error:
            with suppress(Exception):
                context.__exit__(type(error), error, error.__traceback__)
            raise ScheduleStoreUnavailableError("the schedule database is unavailable") from error
        self._context = context
        return session

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool | None:
        assert self._context is not None
        return self._context.__exit__(exc_type, exc, tb)  # type: ignore[arg-type]

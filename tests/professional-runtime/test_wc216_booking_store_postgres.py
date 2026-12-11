# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §8, §12 GK-R005, GK-R012
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R037, WC216-R044
# constitutional_basis: C-023, C-026, C-059, C-063
"""The booking record against a database built from the REAL init files, as the real `pr_runtime` login under forced row security.

It skips unless WC216_SCHEDULE_DATABASE_URL (a superuser URL of a disposable database) is set, and fails instead when
WC216_SCHEDULE_REQUIRED=1. scripts/test-wc179-trial-chain-postgres.sh builds that database and runs this file.
"""

from __future__ import annotations

import asyncio
import os
import secrets
import threading
from urllib.parse import urlsplit, urlunsplit

import pytest

asyncpg = pytest.importorskip("asyncpg")

import wc216_support as support  # noqa: E402
from execution_state_persistence import SET_TENANT, AsyncpgSqlExecutor  # noqa: E402
from scheduler.booking_store import DuplicateBookingError, PostgresScheduleBookingStore  # noqa: E402

URL_ENV = "WC216_SCHEDULE_DATABASE_URL"
RUNTIME_LOGIN = "pr_runtime"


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
        if os.getenv("WC216_SCHEDULE_REQUIRED") == "1":
            pytest.fail(f"{URL_ENV} is required when WC216_SCHEDULE_REQUIRED=1")
        pytest.skip("run through scripts/test-wc179-trial-chain-postgres.sh")
    return url


@pytest.fixture(scope="module")
def runtime_url(admin_url: str):
    password = secrets.token_hex(16)
    present = _admin(admin_url, "SELECT to_regclass('professional.schedule_bookings') IS NOT NULL", fetch=True)
    assert present[0][0], "the database was not built from infrastructure/postgres/init"
    _admin(admin_url, f"ALTER ROLE {RUNTIME_LOGIN} PASSWORD '{password}'")
    parts = urlsplit(admin_url)
    yield urlunsplit((parts.scheme, f"{RUNTIME_LOGIN}:{password}@{parts.hostname}:{parts.port or 5432}", parts.path, "", ""))
    _admin(admin_url, f"ALTER ROLE {RUNTIME_LOGIN} PASSWORD NULL")


@pytest.fixture
def executors(runtime_url: str, admin_url: str):
    opened: list[AsyncpgSqlExecutor] = []

    def build() -> AsyncpgSqlExecutor:
        executor = AsyncpgSqlExecutor(runtime_url)
        opened.append(executor)
        return executor

    yield build
    for executor in opened:
        executor.close()
    _admin(
        admin_url,
        "DELETE FROM professional.schedule_bookings WHERE tenant_id = ANY($1::uuid[])",
        [support.TENANT, support.OTHER_TENANT],
    )


def test_the_table_is_under_forced_row_security_for_the_real_runtime_role(admin_url: str) -> None:
    role = _admin(admin_url, "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = $1", RUNTIME_LOGIN, fetch=True)
    assert tuple(role[0].values()) == (False, False)
    table = _admin(
        admin_url,
        "SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE oid = 'professional.schedule_bookings'::regclass",
        fetch=True,
    )
    assert tuple(table[0].values()) == (True, True)


def test_the_database_refuses_a_duplicate_booking(executors, admin_url: str) -> None:
    """WC216-R037: one booking per relationship, digest and channel, in the store and in the table itself."""
    store = PostgresScheduleBookingStore(executors())
    first, created = store.book(
        support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram", lambda _rows: support.booking()
    )
    again, created_again = store.book(
        support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram", lambda _rows: support.booking(booking_id="x")
    )
    assert (created, created_again, again.booking_id) == (True, False, first.booking_id)
    with pytest.raises(DuplicateBookingError):
        store.add(support.booking(booking_id="66666666-6666-4666-8666-666666666666"))
    with pytest.raises(asyncpg.UniqueViolationError):
        _admin(
            admin_url,
            "INSERT INTO professional.schedule_bookings (booking_id, tenant_id, relationship_id, item_id, item_version, artifact_id, "
            "artifact_digest, channel, scheduled_for, state) VALUES (gen_random_uuid(), $1::uuid, $2::uuid, $3::uuid, 1, $4::uuid, $5, 'instagram', now(), 'SCHEDULED')",
            support.TENANT,
            support.RELATIONSHIP,
            support.ITEM,
            support.ARTIFACT,
            support.DIGEST,
        )


def test_two_replicas_planning_at_once_book_the_slot_once(executors) -> None:
    stores = [PostgresScheduleBookingStore(executors()), PostgresScheduleBookingStore(executors())]
    results: list[bool] = []

    def book(store: PostgresScheduleBookingStore) -> None:
        _, created = store.book(
            support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram", lambda _rows: support.booking()
        )
        results.append(created)

    threads = [threading.Thread(target=book, args=(store,)) for store in stores]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert sorted(results) == [False, True]


def test_schedule_rows_are_invisible_across_tenants(executors) -> None:
    """WC216-R044: another tenant's login context reads nothing and cannot write a row that is not its own."""
    executor = executors()
    store = PostgresScheduleBookingStore(executor)
    row = store.add(support.booking())
    assert store.get(support.TENANT, row.booking_id) is not None
    assert store.get(support.OTHER_TENANT, row.booking_id) is None
    assert store.find(support.OTHER_TENANT, support.RELATIONSHIP, support.DIGEST, "instagram") is None
    assert store.list_channel(support.OTHER_TENANT, support.RELATIONSHIP, "instagram") == []
    with executor.transaction() as session:
        session.execute(SET_TENANT, support.OTHER_TENANT)
        assert session.fetch("SELECT booking_id FROM professional.schedule_bookings") == []
    with pytest.raises(Exception):  # noqa: B017 - the policy's WITH CHECK refuses a row of another tenant
        with executor.transaction() as session:
            session.execute(SET_TENANT, support.OTHER_TENANT)
            session.execute(
                "INSERT INTO professional.schedule_bookings (booking_id, tenant_id, relationship_id, item_id, item_version, artifact_id, "
                "artifact_digest, channel, scheduled_for, state) VALUES (gen_random_uuid(), $1::uuid, $2::uuid, $3::uuid, 1, $4::uuid, 'zz', 'x', now(), 'SCHEDULED')",
                support.TENANT,
                support.RELATIONSHIP,
                support.ITEM,
                support.ARTIFACT,
            )


def test_a_booking_is_updated_in_place_and_a_finished_one_stays_finished(executors) -> None:
    store = PostgresScheduleBookingStore(executors())
    row = store.add(support.booking())
    moved = store.update(support.TENANT, row.booking_id, state="WAITING", scheduled_for=support.ist(11, 9), reason="OWNER_MOVED")
    assert (moved.state, moved.scheduled_for, moved.reason) == ("WAITING", support.ist(11, 9), "OWNER_MOVED")
    done = store.update(support.TENANT, row.booking_id, state="COMPLETED", attempts=1)
    assert done.state == "COMPLETED"
    assert store.update(support.TENANT, row.booking_id, state="RETRYING").state == "COMPLETED"

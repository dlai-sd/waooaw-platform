"""WC-229 P6.11 and WC-230 S10: the append-only structures of the commercial migrations, exercised on a real PostgreSQL built from the repository's whole init chain.

Gated by WC229_INIT_CHAIN_URL (a superuser URL of a database the init chain built). Skipped without it, so the ordinary suite is unchanged; the consolidated
programme runs it. It tests the database's own protections as the application role, not the Python that calls them."""

import os
import uuid
from collections.abc import Iterator

import psycopg2
import pytest

URL = os.getenv("WC229_INIT_CHAIN_URL")
pytestmark = pytest.mark.skipif(not URL, reason="WC229_INIT_CHAIN_URL is required")

TENANT, RELATIONSHIP = str(uuid.uuid4()), str(uuid.uuid4())


@pytest.fixture()
def cursor() -> Iterator[psycopg2.extensions.cursor]:
    assert URL is not None
    connection = psycopg2.connect(URL)
    connection.autocommit = False
    cur = connection.cursor()
    cur.execute("SET ROLE wbe_app")
    try:
        yield cur
    finally:
        connection.rollback()
        connection.close()


def cap(
    cur: psycopg2.extensions.cursor, event: str, paise: int = 1000, source: str = "SUBSCRIPTION_PERIOD", end: str = "2027-01-31"
) -> None:
    cur.execute(
        "INSERT INTO business.relationship_period_cost_cap_entries (event_id, tenant_id, relationship_id, period_start, period_end, cap_increment_paise, source) "
        "VALUES (%s, %s, %s, '2027-01-01', %s, %s, %s)",
        (event, TENANT, RELATIONSHIP, end, paise, source),
    )


def attempt(cur: psycopg2.extensions.cursor, sql: str, *params: object) -> str | None:
    cur.execute("SAVEPOINT attempt")
    try:
        cur.execute(sql, params)
    except psycopg2.Error as error:
        cur.execute("ROLLBACK TO SAVEPOINT attempt")
        return type(error).__name__
    cur.execute("RELEASE SAVEPOINT attempt")
    return None


def test_a_cap_entry_is_written_once_by_event_id_and_the_application_role_cannot_rewrite_or_remove_it(
    cursor: psycopg2.extensions.cursor,
) -> None:
    event = f"evt-{uuid.uuid4()}"
    cap(cursor, event)
    assert (
        attempt(
            cursor,
            "INSERT INTO business.relationship_period_cost_cap_entries (event_id, tenant_id, relationship_id, period_start, period_end, cap_increment_paise, source) "
            "VALUES (%s, %s, %s, '2027-01-01', '2027-01-31', 5, 'REFUND')",
            event,
            TENANT,
            RELATIONSHIP,
        )
        == "UniqueViolation"
    )
    assert (
        attempt(
            cursor, "UPDATE business.relationship_period_cost_cap_entries SET cap_increment_paise = 1 WHERE event_id = %s", event
        )
        is not None
    )
    assert attempt(cursor, "DELETE FROM business.relationship_period_cost_cap_entries WHERE event_id = %s", event) is not None
    cursor.execute("SELECT cap_increment_paise FROM business.relationship_period_cost_cap_entries WHERE event_id = %s", (event,))
    assert cursor.fetchone() == (1000,)


def test_the_cap_is_the_sum_of_entries_so_a_refund_lowers_it_and_a_bad_source_or_period_is_refused(
    cursor: psycopg2.extensions.cursor,
) -> None:
    cap(cursor, f"e-{uuid.uuid4()}", 8000)
    cap(cursor, f"e-{uuid.uuid4()}", -3000, "REFUND")
    cursor.execute(
        "SELECT sum(cap_increment_paise) FROM business.relationship_period_cost_cap_entries WHERE tenant_id = %s AND relationship_id = %s AND period_start = '2027-01-01'",
        (TENANT, RELATIONSHIP),
    )
    assert cursor.fetchone() == (5000,)
    assert (
        attempt(
            cursor,
            "INSERT INTO business.relationship_period_cost_cap_entries (event_id, tenant_id, relationship_id, period_start, period_end, cap_increment_paise, source) "
            "VALUES ('x1', %s, %s, '2027-01-01', '2027-01-31', 1, 'GIFT')",
            TENANT,
            RELATIONSHIP,
        )
        == "CheckViolation"
    )
    assert (
        attempt(
            cursor,
            "INSERT INTO business.relationship_period_cost_cap_entries (event_id, tenant_id, relationship_id, period_start, period_end, cap_increment_paise, source) "
            "VALUES ('x2', %s, %s, '2027-02-01', '2027-01-01', 1, 'REFUND')",
            TENANT,
            RELATIONSHIP,
        )
        == "CheckViolation"
    )


def test_a_period_is_marked_with_its_rule_version_once_and_the_mark_cannot_be_changed(cursor: psycopg2.extensions.cursor) -> None:
    insert = "INSERT INTO business.relationship_period_rule_marks (tenant_id, relationship_id, period_start, rule_version, command_id) VALUES (%s, %s, '2027-01-01', %s, %s)"
    cursor.execute(insert, (TENANT, RELATIONSHIP, "WC230_V2", str(uuid.uuid4())))
    assert attempt(cursor, insert, TENANT, RELATIONSHIP, "WC230_V2_ELECTED_PERIOD_END", str(uuid.uuid4())) == "UniqueViolation"
    assert attempt(cursor, insert, TENANT, str(uuid.uuid4()), "WC230_V1", str(uuid.uuid4())) == "CheckViolation"
    assert (
        attempt(
            cursor,
            "UPDATE business.relationship_period_rule_marks SET rule_version = 'WC230_V2_ELECTED_PERIOD_END' WHERE tenant_id = %s",
            TENANT,
        )
        is not None
    )
    assert attempt(cursor, "DELETE FROM business.relationship_period_rule_marks WHERE tenant_id = %s", TENANT) is not None


def test_exposure_resolutions_held_units_and_escalations_are_tied_to_a_real_reservation_and_are_append_only(
    cursor: psycopg2.extensions.cursor,
) -> None:
    ghost = str(uuid.uuid4())
    for table, columns, values in (
        (
            "offering_exposure_resolutions",
            "(reservation_id, tenant_id, relationship_id, kind, authorised_by, authority_ref)",
            (ghost, TENANT, RELATIONSHIP, "AUTHORISED_WRITE_OFF", "founder", "ref"),
        ),
        ("offering_held_units", "(reservation_id, allocation_id, units)", (ghost, str(uuid.uuid4()), 3)),
        (
            "offering_exposure_escalations",
            "(reservation_id, tenant_id, relationship_id, horizon_hours)",
            (ghost, TENANT, RELATIONSHIP, 72),
        ),
    ):
        marks = ", ".join(["%s"] * len(values))
        assert attempt(cursor, f"INSERT INTO business.{table} {columns} VALUES ({marks})", *values) == "ForeignKeyViolation", (
            table
        )
    for table in ("offering_exposure_resolutions", "offering_held_units", "offering_exposure_escalations"):
        cursor.execute(
            f"SELECT has_table_privilege('wbe_app', 'business.{table}', 'UPDATE'), has_table_privilege('wbe_app', 'business.{table}', 'DELETE')"
        )
        assert cursor.fetchone() == (False, False), table


def suspension(cur: psycopg2.extensions.cursor, sid: str, event: str, at: str, evidence: str = "incident-2027-01-03") -> str | None:
    return attempt(
        cur,
        "INSERT INTO business.platform_suspension_events (tenant_id, relationship_id, suspension_id, event, occurred_at, evidence_ref) VALUES (%s, %s, %s, %s, %s, %s)",
        TENANT,
        RELATIONSHIP,
        sid,
        event,
        at,
        evidence,
    )


def test_a_platform_suspension_is_recorded_once_per_event_with_its_evidence_and_can_be_neither_rewritten_nor_removed(
    cursor: psycopg2.extensions.cursor,
) -> None:
    sid = str(uuid.uuid4())
    assert suspension(cursor, sid, "STARTED", "2027-01-03T00:00:00Z") is None
    assert suspension(cursor, sid, "STARTED", "2027-01-03T01:00:00Z") == "UniqueViolation"
    assert suspension(cursor, sid, "ENDED", "2027-01-06T00:00:00Z") is None
    assert suspension(cursor, str(uuid.uuid4()), "PAUSED", "2027-01-06T00:00:00Z") == "CheckViolation"
    assert suspension(cursor, str(uuid.uuid4()), "STARTED", "2027-01-06T00:00:00Z", evidence="  ") == "CheckViolation"
    assert attempt(cursor, "UPDATE business.platform_suspension_events SET evidence_ref = 'x' WHERE suspension_id = %s", sid) is not None
    assert attempt(cursor, "DELETE FROM business.platform_suspension_events WHERE suspension_id = %s", sid) is not None
    cursor.execute("SELECT count(*) FROM business.platform_suspension_events WHERE suspension_id = %s", (sid,))
    assert cursor.fetchone() == (2,)
    cursor.execute("SELECT has_table_privilege('wbe_app', 'business.platform_suspension_events', 'UPDATE'), has_table_privilege('business_app', 'business.platform_suspension_events', 'INSERT')")
    assert cursor.fetchone() == (False, False)

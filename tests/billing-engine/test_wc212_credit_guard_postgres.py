# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §9 (GM-R002, R005 to R008, R010, R020)
# Implements: work-contracts/WC-212-skill-engine.md WC212-R004, WC212-R005, WC212-R030, WC212-R039, WC212-R040
# Constitutional basis: C-023, C-059, C-088, C-091
"""WC-212 credit guard against real PostgreSQL: the unit catalogue, expiry, late settlement, concurrency and balance isolation."""

from __future__ import annotations

import asyncio
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

pytestmark = pytest.mark.integration
CATALOGUE_SQL = Path("infrastructure/postgres/init/99zzzzzzzz-wc212-01-dma-engine-catalogue-and-registry.sql")
EXPIRY_SQL = Path("infrastructure/postgres/init/99zzzzzzzz-wc212-02-reservation-expiry.sql")
SETTINGS = SimpleNamespace(
    WALLET_AUTHORITY="LEGACY",
    DMA_RESERVATION_EXPIRY_ENABLED=True,
    DMA_RESERVATION_HOLD_MINUTES=15,
    DMA_CREDIT_ESTIMATE_ENABLED=True,
)


def _url() -> str:
    url = os.getenv("WC134_METER_POSTGRES_ADMIN_URL")
    if not url:
        pytest.skip("WC134_METER_POSTGRES_ADMIN_URL is required")
    return url


@pytest.fixture
def cursor():
    import psycopg2

    connection = psycopg2.connect(_url())
    try:
        with connection.cursor() as opened:
            yield opened
    finally:
        connection.rollback()
        connection.close()


def test_every_unit_is_pending_with_value_zero_and_cannot_resolve_for_a_reservation(cursor) -> None:
    """WC212-R004: the migration is idempotent, registers the units pending, and an unvalued unit is not a priced unit."""
    cursor.execute(CATALOGUE_SQL.read_text(encoding="utf-8"))
    cursor.execute(CATALOGUE_SQL.read_text(encoding="utf-8"))
    cursor.execute(
        "SELECT status, raw_cost_inr_paise, founder_authorized_at FROM institutional.thread_catalog "
        "WHERE thread_id LIKE 'observation.read.%' OR thread_id LIKE 'model.%' OR thread_id LIKE 'media.%' "
        "OR thread_id IN ('print.export','email.message','whatsapp.service_reply')"
    )
    rows = cursor.fetchall()
    assert len(rows) == 22 and {tuple(row) for row in rows} == {("PENDING_FOUNDER_AUTH", 0, None)}
    # The condition the reserve statement applies to resolve a component: ACTIVE and authorized by the Founder.
    cursor.execute(
        "SELECT count(*) FROM institutional.thread_catalog WHERE thread_id = 'media.image' AND status = 'ACTIVE' AND founder_authorized_at IS NOT NULL"
    )
    assert cursor.fetchone()[0] == 0


def test_the_places_provider_row_has_no_credential_and_no_placeholder(cursor) -> None:
    """WC212-R005."""
    cursor.execute(CATALOGUE_SQL.read_text(encoding="utf-8"))
    cursor.execute(
        "SELECT active_credential_version_id, provider_kind, vault_path_key, source_policy->>'costComponent' "
        "FROM business.provider_configs WHERE provider_name = 'google-places' AND tenant_id IS NULL"
    )
    active, kind, _vault_path, component = cursor.fetchone()
    assert (active, kind, component) == (None, "observation", "observation.read.google_place")
    cursor.execute(
        "SELECT count(*) FROM business.provider_credential_versions v JOIN business.provider_configs c ON c.id = v.provider_config_id WHERE c.provider_name = 'google-places'"
    )
    assert cursor.fetchone()[0] == 0
    assert not re.search(r"AIza|sk-|BEGIN [A-Z ]*KEY|secret\s*=", CATALOGUE_SQL.read_text(encoding="utf-8"))


# --- the service, with the foreign keys and triggers of the seed tables off (the rows are the test's own) -----------------
@pytest.fixture
def world():
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    url = _url().replace("postgresql://", "postgresql+asyncpg://", 1)
    engine = create_async_engine(url, connect_args={"server_settings": {"session_replication_role": "replica"}})
    return async_sessionmaker(engine, expire_on_commit=False), engine


async def seed(sessions, *, granted: int = 10, price_known: bool = True) -> dict:
    from sqlalchemy import text

    tenant, relationship, customer, provider = (str(uuid4()) for _ in range(4))
    component = f"wc212.t{uuid4().hex[:12]}"
    bundle, authority_evidence = str(uuid4()), str(uuid4())
    now = datetime.now(timezone.utc)
    async with sessions() as session, session.begin():
        await session.execute(
            text("INSERT INTO institutional.provider_accounts (id, provider_name, display_name) VALUES (:id, :name, 'test')"),
            {"id": provider, "name": f"p{uuid4().hex[:10]}"},
        )
        await session.execute(
            text(
                """INSERT INTO institutional.thread_catalog (thread_id, display_name, provider, unit_description, raw_cost_inr_paise,
                   is_platform_thread, status, founder_authorized_at, provider_account_id)
                   VALUES (:c, 'test', 'test', 'test', 100, TRUE, :status, :authorized, :provider)"""
            ),
            {
                "c": component,
                "status": "ACTIVE" if price_known else "PENDING_FOUNDER_AUTH",
                "authorized": now if price_known else None,
                "provider": provider,
            },
        )
        await session.execute(
            text(
                "INSERT INTO institutional.bundle_profiles (id, agent_type, bundle_tier, display_name, thread_rations, cost_floor_paise, status, founder_authorized_at, is_active, agent_version) VALUES (:id, :agent, 'T', 'test', '{}', 1, 'ACTIVE', :now, TRUE, '1.0.0')"
            ),
            {"id": bundle, "agent": f"A{uuid4().hex[:8]}", "now": now},
        )
        agent = (
            await session.execute(text("SELECT agent_type FROM institutional.bundle_profiles WHERE id = :id"), {"id": bundle})
        ).scalar_one()
        await session.execute(
            text(
                """INSERT INTO business.relationship_commercial_authorities (tenant_id, relationship_id, customer_id, authority_kind, accepted_contract_id,
                   contract_version, bundle_profile_id, professional_type, professional_version, active, valid_from, evidence_id)
                   VALUES (:t, :r, :c, 'ACCEPTED_OFFERING', :contract, 1, :bundle, :agent, '1.0.0', TRUE, :start, :evidence)"""
            ),
            {
                "t": tenant,
                "r": relationship,
                "c": customer,
                "contract": str(uuid4()),
                "bundle": bundle,
                "agent": agent,
                "start": now - timedelta(days=1),
                "evidence": authority_evidence,
            },
        )
        allocation = str(uuid4())
        await session.execute(
            text(
                """INSERT INTO business.offering_component_allocations (allocation_id, tenant_id, relationship_id, component_id, period_start, period_end,
                   granted_units, authority_evidence_id) VALUES (:a, :t, :r, :c, :start, :end, :granted, :evidence)"""
            ),
            {
                "a": allocation,
                "t": tenant,
                "r": relationship,
                "c": component,
                "start": now - timedelta(days=1),
                "end": now + timedelta(days=29),
                "granted": granted,
                "evidence": authority_evidence,
            },
        )
    return {"tenant": tenant, "relationship": relationship, "component": component, "agent": agent, "allocation": allocation}


def identity(world_row: dict, *, units_digest: str | None = None):
    from uuid import UUID

    from meter.allowance_service import AllowanceIdentity

    return AllowanceIdentity(
        tenant_id=UUID(world_row["tenant"]),
        relationship_id=UUID(world_row["relationship"]),
        agent_instance_id=uuid4(),
        professional_type=world_row["agent"],
        professional_version="1.0.0",
        skill_id="SKILL_X",
        skill_version="1.0.0",
        work_item_id=uuid4(),
        invocation_id=uuid4(),
        component_id=world_row["component"],
        idempotency_key=uuid4(),
        request_digest=units_digest or "a" * 64,
        owner_evidence_id=uuid4(),
    )


def test_an_estimate_holds_nothing_and_an_unvalued_unit_is_price_unknown(world) -> None:
    """WC212-R035 and R041 against the real tables."""
    from sqlalchemy import text

    from meter.credit_guard import CreditEstimateService, EstimateItem

    sessions, engine = world

    async def run() -> None:
        valued, unvalued = await seed(sessions), await seed(sessions, price_known=False)
        service = CreditEstimateService(sessions)
        from uuid import UUID

        answer = await service.estimate(
            UUID(valued["tenant"]), UUID(valued["relationship"]), [EstimateItem(valued["component"], 3)]
        )
        assert answer["decision"] == "PROCEED" and answer["allowance"]["remainingUnits"] == 10
        assert (
            await service.estimate(UUID(valued["tenant"]), UUID(valued["relationship"]), [EstimateItem(valued["component"], 3)])
            == answer
        )
        too_much = await service.estimate(
            UUID(valued["tenant"]), UUID(valued["relationship"]), [EstimateItem(valued["component"], 11)]
        )
        assert (too_much["decision"], too_much["reason"]) == ("NEEDS_OWNER_YES", "ALLOWANCE_REACHED")
        refused = await service.estimate(
            UUID(unvalued["tenant"]), UUID(unvalued["relationship"]), [EstimateItem(unvalued["component"], 1)]
        )
        assert (refused["decision"], refused["reason"]) == ("DENY", "PRICE_UNKNOWN")
        async with sessions() as session:
            held = (
                await session.execute(
                    text("SELECT count(*) FROM business.offering_component_reservations WHERE tenant_id = :t"),
                    {"t": valued["tenant"]},
                )
            ).scalar_one()
        assert held == 0
        await engine.dispose()

    asyncio.run(run())


def test_two_concurrent_reserves_cannot_exceed_the_allowance(world) -> None:
    """WC212-R039."""
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=5)
        service = OfferingAllowanceService(sessions, SETTINGS)
        outcomes = await asyncio.gather(
            service.reserve(identity(row, units_digest="b" * 64), 3),
            service.reserve(identity(row, units_digest="c" * 64), 3),
            return_exceptions=True,
        )
        assert sum(not isinstance(o, Exception) for o in outcomes) == 1
        assert any(isinstance(o, AllowanceDenied) and str(o) == "ALLOWANCE_EXHAUSTED" for o in outcomes)
        await engine.dispose()

    asyncio.run(run())


def test_an_unused_reservation_expires_frees_its_units_and_settle_after_expiry_is_refused(world) -> None:
    """WC212-R040 and, with the late settlement, WC212-R030."""
    from sqlalchemy import text

    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService
    from meter.reservation_sweeper import ReservationSweeper

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=5)
        service = OfferingAllowanceService(sessions, SETTINGS)
        who = identity(row)
        receipt = await service.reserve(who, 3)
        async with sessions() as session:
            expires = (
                await session.execute(
                    text("SELECT expires_at FROM business.offering_component_reservations WHERE reservation_id = :r"),
                    {"r": str(receipt.reservation_id)},
                )
            ).scalar_one()
        assert expires is not None
        early = await ReservationSweeper(sessions, SETTINGS, now=lambda: datetime.now(timezone.utc)).run()
        assert early == 0
        later = datetime.now(timezone.utc) + timedelta(minutes=16)
        assert await ReservationSweeper(sessions, SETTINGS, now=lambda: later).run() >= 1
        async with sessions() as session, session.begin():
            state, reserved = (
                await session.execute(
                    text(
                        "SELECT r.state, a.reserved_units FROM business.offering_component_reservations r JOIN business.offering_component_allocations a USING (allocation_id) WHERE r.reservation_id = :r"
                    ),
                    {"r": str(receipt.reservation_id)},
                )
            ).one()
        assert (state, reserved) == ("EXPIRED", 0)
        with pytest.raises(AllowanceDenied, match="ESTIMATE_EXPIRED"):
            await service.settle(who, receipt.reservation_id, 2, uuid4())
        # A provider call ran anyway: the cost is the platform's and the customer's counters do not move.
        evidence = uuid4()
        assert await service.record_late_settlement(who, receipt.reservation_id, 2, evidence) is True
        assert await service.record_late_settlement(who, receipt.reservation_id, 2, evidence) is False
        async with sessions() as session:
            settled, fenced, absorbed = (
                await session.execute(
                    text(
                        "SELECT a.settled_units, a.admission_fenced, l.absorbed_by FROM business.offering_component_allocations a JOIN business.offering_late_settlements l ON l.reservation_id = :r WHERE a.allocation_id = :a"
                    ),
                    {"r": str(receipt.reservation_id), "a": row["allocation"]},
                )
            ).one()
        assert (settled, fenced, absorbed) == (0, True, "PLATFORM")
        await engine.dispose()

    asyncio.run(run())


def test_balance_reads_only_the_relationships_own_rows_and_names_no_units(world) -> None:
    """WC212-R043."""
    from uuid import UUID

    from meter.credit_guard import CreditEstimateService

    sessions, engine = world

    async def run() -> None:
        mine, theirs = await seed(sessions, granted=10), await seed(sessions, granted=7)
        answer = await CreditEstimateService(sessions).balance(UUID(mine["tenant"]), UUID(mine["relationship"]))
        assert [c["remainingUnits"] for c in answer["components"]] == [10] and answer["components"][0]["componentId"] == mine[
            "component"
        ]
        assert theirs["component"] not in str(answer) and answer["summary"] == {"capacity": "AVAILABLE"}
        nothing = await CreditEstimateService(sessions).balance(UUID(mine["tenant"]), UUID(theirs["relationship"]))
        assert nothing["components"] == []
        await engine.dispose()

    asyncio.run(run())


def test_the_trigger_allows_reserved_to_expired_and_nothing_after_it(cursor) -> None:
    """WC212-R040: the invariant trigger, with the seed's foreign keys off and the trigger itself on."""
    import psycopg2

    cursor.execute(EXPIRY_SQL.read_text(encoding="utf-8"))
    # The migration runs as the table owner; the seed insert below needs the test connection's own role.
    cursor.execute("RESET ROLE")
    cursor.execute("SET LOCAL session_replication_role = replica")
    reservation, allocation, tenant, relationship = (str(uuid4()) for _ in range(4))
    cursor.execute(
        """INSERT INTO business.offering_component_reservations (reservation_id, allocation_id, tenant_id, customer_id, relationship_id, agent_instance_id,
           professional_type, professional_version, skill_id, skill_version, work_item_id, invocation_id, component_id, idempotency_key, request_digest,
           owner_evidence_id, catalogue_thread_id, provider_account_id, rate_version, raw_unit_cost_paise, marked_up_unit_cost_paise, maximum_units,
           reserved_raw_paise, reserved_marked_up_paise, state, reserved_at, expires_at)
           VALUES (%s, %s, %s, %s, %s, %s, 'A', '1', 'S', '1', %s, %s, 'c', %s, %s, %s, 'c', %s, 'r', 1, 1, 1, 1, 1, 'RESERVED', now(), now())""",
        (
            reservation,
            allocation,
            tenant,
            str(uuid4()),
            relationship,
            str(uuid4()),
            str(uuid4()),
            str(uuid4()),
            str(uuid4()),
            "a" * 64,
            str(uuid4()),
            str(uuid4()),
        ),
    )
    cursor.execute("ALTER TABLE business.offering_component_reservations ENABLE ALWAYS TRIGGER offering_usage_immutable")
    cursor.execute(
        "UPDATE business.offering_component_reservations SET state='EXPIRED', actual_units=0, actual_raw_paise=0, actual_marked_up_paise=0, settled_at=now() WHERE reservation_id=%s",
        (reservation,),
    )
    for sql in (
        "UPDATE business.offering_component_reservations SET state='SETTLED', actual_units=1, actual_raw_paise=1, actual_marked_up_paise=1, settlement_evidence_id=gen_random_uuid() WHERE reservation_id=%s",
        "UPDATE business.offering_component_reservations SET expires_at = now() + interval '1 day' WHERE reservation_id=%s",
    ):
        cursor.execute("SAVEPOINT attempt")
        with pytest.raises(psycopg2.Error) as error:
            cursor.execute(sql, (reservation,))
        assert error.value.pgcode == "55000"
        cursor.execute("ROLLBACK TO SAVEPOINT attempt")

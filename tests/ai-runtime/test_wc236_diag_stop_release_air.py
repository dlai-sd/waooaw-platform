# Architecture-Asset: as-implemented-reference-architecture.md#12.5 | finding F8 | story S9 | characterisation: convert to desired-behaviour assertions when the story lands
# Architecture-Asset: as-implemented-reference-architecture.md#12.5 | finding F8 | story S9 | WC236-R019 | converted to desired-behaviour assertions
"""WC-236 R019 (AI Runtime): a stop landing during governed generation, and a release.

Converted from the diagnostic batch 1 characterisation tests (evidence: validation/evidence/wc236/diag-batch1-stop-release.md) into assertions of the
desired behaviour. Select with: pytest -k wc236_diag   (the repository runs --strict-markers, so the selector is the file name).

Levels:
  * tests named *_in_memory use the real GovernedGenerationService and the real HTTP handler `_execute` with a fake owner (the Business Platform
    reservation owner, a recording double), a fake provider and an in-memory store whose save/begin_dispatch raise the error the real store raises.
  * tests named *_real_store_postgres use the REAL ConversationGenerationStore (asyncpg, the `ai_runtime_app` login, RLS forced) over a real
    PostgreSQL in which the REAL infrastructure/postgres/init/85 fence script is applied. They skip unless WC236_DIAG_DATABASE_URL (a superuser
    URL of a throwaway database) is set; run them through scripts in the evidence record. No provider is called: the provider is a stub.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import asyncpg
import httpx
import psycopg2
import pytest

from conversation_generation import GovernedGenerationService, _execute
from conversation_generation_provider import AdapterRoutingProvider, HostedGovernedProvider, InstitutionalOllamaProvider
from conversation_generation_store import ConversationGenerationStore
from ctg.governed_inference import GovernedInferenceToolGateway
from employment_persistence import EmploymentDispatchStoppedError
from test_conversation_generation import Provider, StandInKeys, Store, hosted_scenario, openai_reply, scenario

ROOT = Path(__file__).resolve().parents[2]
URL_ENV = "WC236_DIAG_DATABASE_URL"


class StopWindowStore(Store):
    """The in-memory store with a stop that can land at one of the fenced calls; the raise is what ConversationGenerationStore._lock raises. A stop is
    durable: once it has landed, every later call refuses too (the real store checks the fence under the lock in each call)."""

    def __init__(self, stop_at: str) -> None:
        super().__init__()
        self.stop_at, self.events, self.stopped = stop_at, [], False

    async def begin_dispatch(self, *args):
        self.events.append("begin_dispatch")
        if self.stop_at == "begin_dispatch":
            self.stopped = True
            raise EmploymentDispatchStoppedError("Generation stopped")
        return await super().begin_dispatch(*args)

    async def save(self, *args):
        self.events.append("save")
        if self.stop_at == "save" or self.stopped:
            raise EmploymentDispatchStoppedError("Generation stopped")
        await super().save(*args)


def _http(service, request, context, key):
    class Auth:
        def authorize(self, *_):
            return SimpleNamespace(**vars(context), purpose="CONVERSATION_GENERATION")

    app = SimpleNamespace(state=SimpleNamespace(employment_workload_auth=Auth(), conversation_generation_service=service))
    return _execute(request, SimpleNamespace(app=app), key, False)


async def test_r019_stop_between_reserve_and_begin_dispatch_releases_the_reservation_because_no_execution_occurred_in_memory():
    """R019 (S3, F8). DESIRED: a stop after the reserve and before any provider call is evidence that execution did not occur, so the reservation is
    released by its original identity (never settled, never left RESERVED), nothing is dispatched, no result is stored, and the HTTP answer is 423.
    INVARIANT: every reservation reaches a terminal financial state; expiry is not proof of non-consumption."""
    request, context, key, owner, _permit = scenario()
    provider, store = Provider(), StopWindowStore("begin_dispatch")
    service = GovernedGenerationService(store, owner, provider)
    with pytest.raises(EmploymentDispatchStoppedError):
        await service.execute(request, context, key, recovery=False)
    assert owner.reserve.await_count == 1 and owner.release.await_count == 1 and owner.settle.await_count == 0
    assert provider.calls == 0 and store.result is None
    request, context, key, owner, _permit = scenario()
    service = GovernedGenerationService(StopWindowStore("begin_dispatch"), owner, Provider())
    response = await _http(service, request, context, key)
    assert response.status_code == 423 and json.loads(response.body) == {"code": "GENERATION_STOPPED", "executionOccurred": False}
    assert owner.reserve.await_count == 1 and owner.release.await_count == 1 and owner.settle.await_count == 0


async def test_r019_stop_after_the_provider_started_settles_actual_tokens_then_discards_the_text_in_memory():
    """R019 (S3). DESIRED: after the provider starts, the gateway settles actual tokens before the post-call authorize, then the text is discarded
    (result save under the lock raises; HTTP 423 GENERATION_STOPPED; no stored text). Settlement remains permitted after a stop; the reservation is not
    released (the provider ran)."""
    request, context, key, owner, _permit = scenario()
    events = []
    provider = Provider(prompt_tokens=10, output_tokens=7)
    owner.settle.side_effect = lambda *args: events.append(("settle", args[-2:]))
    store = StopWindowStore("save")
    service = GovernedGenerationService(store, owner, provider)
    response = await _http(service, request, context, key)
    assert response.status_code == 423 and json.loads(response.body) == {"code": "GENERATION_STOPPED", "executionOccurred": True}
    assert provider.calls == 1 and events == [("settle", (10, 7))]
    assert store.result is None and store.events == ["begin_dispatch", "save"]
    assert owner.release.await_count == 0 and owner.reserve.await_count == 1
    assert "Synthetic professional output" not in response.body.decode()


async def test_r019_hosted_gateway_settles_actual_usage_before_the_post_call_authorize_and_the_stopped_text_is_not_returned():
    """R019 (S3). DESIRED: through the real hosted gateway the order is resolve(s) -> HTTP dispatch -> settle(actual usage) -> post-call authorize
    (owner.resolve) -> save; with a stop whose effect is a 423 on the post-call authorize and on save, the text is never returned or stored, and the
    reservation is settled at the provider's reported usage, so it is terminal."""
    request, context, key, owner, _permit = hosted_scenario()
    log = []
    state = {"stopped": False}
    binding = owner.resolve.return_value

    async def resolve(*_):
        log.append("resolve")
        if state["stopped"]:
            raise httpx.HTTPStatusError(
                "stopped", request=httpx.Request("POST", "https://bp.invalid"), response=httpx.Response(423)
            )
        return binding

    async def settle(*args):
        log.append(("settle", args[-2:]))

    owner.resolve.side_effect = resolve
    owner.settle.side_effect = settle

    def handler(http_request):
        log.append("dispatch")
        state["stopped"] = True  # the stop lands while the provider call is in flight
        return httpx.Response(200, json=openai_reply(10, 7))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False, trust_env=False)
    hosted = HostedGovernedProvider(StandInKeys(), client)
    router = AdapterRoutingProvider(InstitutionalOllamaProvider(Path("/synthetic-unavailable-tokenizers"), AsyncMock()), hosted)
    gateway = GovernedInferenceToolGateway(router)
    store = StopWindowStore("save")
    service = GovernedGenerationService(store, owner, gateway)
    response = await _http(service, request, context, key)
    assert response.status_code == 423 and json.loads(response.body) == {"code": "GENERATION_STOPPED", "executionOccurred": True}
    settles = [index for index, entry in enumerate(log) if isinstance(entry, tuple)]
    assert len(settles) == 1 and log.index("dispatch") < settles[0]
    assert (
        log[settles[0]][1][1] == 7 and "resolve" in log[settles[0] + 1 :]
    )  # settled at actual output tokens, a resolve (the post-call authorize) follows
    assert store.result is None and owner.release.await_count == 0
    assert b"Synthetic hosted output" not in response.body


# --------------------------------------------------------------------------------------------------------------------------
# Real persistence: the real store and the real fence script.


def _admin(url: str):
    connection = psycopg2.connect(url)
    connection.autocommit = True
    return connection


def _app_url(url: str, password: str, role: str = "ai_runtime_app") -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(url)
    return urlunsplit((parts.scheme, f"{role}:{password}@{parts.hostname}:{parts.port}", parts.path, "", ""))


@pytest.fixture(scope="module")
def database():
    url = os.getenv(URL_ENV)
    if not url:
        pytest.skip(f"set {URL_ENV} to a throwaway PostgreSQL superuser URL to run the real-store tests")
    password = uuid4().hex
    with _admin(url) as connection, connection.cursor() as cursor:
        cursor.execute(
            f"""
            DROP SCHEMA IF EXISTS business, ai_runtime, constitutional CASCADE;
            DROP ROLE IF EXISTS business_app, ai_runtime_app, constitutional_app, bp_owner, ce_owner, air_owner;
            CREATE ROLE bp_owner NOLOGIN NOSUPERUSER NOBYPASSRLS;
            CREATE ROLE ce_owner NOLOGIN NOSUPERUSER NOBYPASSRLS;
            CREATE ROLE air_owner NOLOGIN NOSUPERUSER NOBYPASSRLS;
            CREATE ROLE business_app LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '{password}';
            CREATE ROLE ai_runtime_app LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '{password}';
            CREATE ROLE constitutional_app LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '{password}';
            CREATE SCHEMA business AUTHORIZATION bp_owner;
            CREATE SCHEMA ai_runtime AUTHORIZATION air_owner;
            CREATE SCHEMA constitutional AUTHORIZATION ce_owner;
            GRANT USAGE ON SCHEMA constitutional TO constitutional_app;
            CREATE TABLE business.employment_relationships (
                tenant_id UUID NOT NULL, relationship_id UUID NOT NULL, PRIMARY KEY (tenant_id, relationship_id));
            ALTER TABLE business.employment_relationships OWNER TO bp_owner;
            CREATE TABLE business.relationship_emergency_stop_latches (
                latch_id UUID NOT NULL DEFAULT gen_random_uuid(),
                tenant_id UUID NOT NULL, relationship_id UUID NOT NULL,
                state VARCHAR(32) NOT NULL DEFAULT 'LATCHED', evidence_id UUID,
                PRIMARY KEY (tenant_id, relationship_id));
            ALTER TABLE business.relationship_emergency_stop_latches OWNER TO bp_owner;
            ALTER TABLE business.relationship_emergency_stop_latches ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.relationship_emergency_stop_latches FORCE ROW LEVEL SECURITY;
            CREATE POLICY tenant ON business.relationship_emergency_stop_latches
                USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid)
                WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid);
            GRANT USAGE ON SCHEMA business TO business_app, constitutional_app, ai_runtime_app;
            """
        )
        cursor.execute((ROOT / "infrastructure/postgres/init/85-wc134-employment-dispatch-stop-fence.sql").read_text())
        cursor.execute(
            "BEGIN;\n"
            + (ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc236-01-effective-stop-state.sql").read_text()
            + "\nCOMMIT;"
        )
        ddl = (ROOT / "infrastructure/postgres/init/95-wc134-governed-conversation-generation.sql").read_text()
        cursor.execute(ddl[: ddl.index("CREATE TABLE IF NOT EXISTS business.conversation_inference_bindings")] + "\nCOMMIT;")
    _PASSWORD["value"] = password
    yield SimpleNamespace(admin_url=url, app_url=_app_url(url, password), password=password)


def _latch(admin_url: str, tenant: str, relationship: UUID) -> str:
    """A stop through Business Platform's own insert path: the insert trigger writes the dispatch-stop row and the STOPPED version under the shared
    advisory lock. The relationship exists for the tenant first. Returns the latch id."""
    with _admin(admin_url) as connection, connection.cursor() as cursor:
        cursor.execute("BEGIN")
        cursor.execute("SELECT set_config('app.current_tenant_id', %s, true)", (tenant,))
        cursor.execute(
            "INSERT INTO business.employment_relationships (tenant_id, relationship_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (tenant, str(relationship)),
        )
        cursor.execute(
            "INSERT INTO business.relationship_emergency_stop_latches (tenant_id, relationship_id) VALUES (%s, %s) RETURNING latch_id",
            (tenant, str(relationship)),
        )
        latch_id = str(cursor.fetchone()[0])
        cursor.execute("COMMIT")
        return latch_id


def _latch_state(admin_url: str, tenant: str, relationship: UUID, state: str, evidence: str | None) -> None:
    """Confirms (EVIDENCE_CONFIRMED with the stop's evidence id) or re-arms (LATCHED, no evidence) the latch, as the stop service does."""
    with _admin(admin_url) as connection, connection.cursor() as cursor:
        cursor.execute(
            "UPDATE business.relationship_emergency_stop_latches SET state = %s, evidence_id = %s::uuid WHERE tenant_id = %s AND relationship_id = %s",
            (state, evidence, tenant, str(relationship)),
        )


def _record(
    admin_url: str,
    tenant: str,
    relationship: UUID,
    state: str,
    authority: str,
    origin: str | None = None,
    *,
    setting: str | None = None,
    login: str | None = None,
):
    """The append-only effective-state record, written through its one function. `login` connects as a real application role (its password is in the
    fixture); `setting` is the tenant setting the session carries (the one row-level security reads), by default the tenant argument."""
    with _connect(admin_url, login) as connection, connection.cursor() as cursor:
        cursor.execute("BEGIN")
        cursor.execute("SELECT set_config('app.current_tenant_id', %s, true)", (setting or tenant,))
        cursor.execute(
            "SELECT business.record_employment_stop_state(%s::uuid, %s, %s, %s, %s)",
            (tenant, str(relationship), state, authority, origin),
        )
        version = cursor.fetchone()[0]
        cursor.execute("COMMIT")
        return version


def _connect(admin_url: str, login: str | None):
    if login is None:
        return _admin(admin_url)
    connection = psycopg2.connect(_app_url(admin_url, _PASSWORD["value"], login))
    connection.autocommit = True
    return connection


_PASSWORD: dict[str, str] = {}


def _row(admin_url: str, tenant: str, relationship: UUID):
    with _admin(admin_url) as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT admission_claimed, dispatch_claimed, result_json IS NULL FROM ai_runtime.conversation_generations "
            "WHERE tenant_id = %s AND relationship_id = %s",
            (tenant, str(relationship)),
        )
        return cursor.fetchone()


async def test_r019_stop_between_reserve_and_begin_dispatch_releases_the_reservation_real_store_postgres(database):
    """R019 with real persistence. The stop lands inside `owner.reserve` (after the claim, before begin_dispatch), written by the real latch insert trigger.
    DESIRED: begin_dispatch refuses under the advisory lock; the reservation is released by its original identity (execution did not occur), never
    settled; the provider is not called; a redelivery is refused at the claim and reserves nothing."""
    request, context, key, owner, permit = scenario()
    tenant, relationship = context.tenant_id, request.relationship_ref

    async def reserve_then_stop(*_):
        _latch(database.admin_url, tenant, relationship)
        return permit

    owner.reserve.side_effect = reserve_then_stop
    pool = await asyncpg.create_pool(database.app_url, min_size=1, max_size=2)
    try:
        provider = Provider()
        service = GovernedGenerationService(ConversationGenerationStore(pool), owner, provider)
        with pytest.raises(EmploymentDispatchStoppedError):
            await service.execute(request, context, key, recovery=False)
        assert owner.reserve.await_count == 1 and owner.release.await_count == 1 and owner.settle.await_count == 0
        assert provider.calls == 0
        assert _row(database.admin_url, tenant, relationship) == (True, False, True)
        with pytest.raises(EmploymentDispatchStoppedError):
            await service.execute(request, context, key, recovery=False)  # a redelivery is refused at the claim
        assert owner.reserve.await_count == 1
    finally:
        await pool.close()


async def test_r019_stop_after_provider_started_real_store_postgres(database):
    """R019 with real persistence. The stop lands inside the provider call. DESIRED: actual tokens are settled, the save is refused under the lock,
    the HTTP answer is 423, and no text is stored (dispatch_claimed=true, result_json NULL, settle called once with 10/7)."""
    request, context, key, owner, _permit = scenario()
    tenant, relationship = context.tenant_id, request.relationship_ref
    provider = Provider(prompt_tokens=10, output_tokens=7)
    original = provider.generate

    async def generate_then_stop(binding, dispatch, permit_, authorize, settle):
        _latch(database.admin_url, tenant, relationship)
        return await original(binding, dispatch, permit_, authorize, settle)

    provider.generate = generate_then_stop
    pool = await asyncpg.create_pool(database.app_url, min_size=1, max_size=2)
    try:
        service = GovernedGenerationService(ConversationGenerationStore(pool), owner, provider)
        response = await _http(service, request, context, key)
        assert response.status_code == 423 and json.loads(response.body) == {
            "code": "GENERATION_STOPPED",
            "executionOccurred": True,
        }
        assert owner.settle.await_count == 1 and owner.settle.await_args.args[-2:] == (10, 7) and owner.release.await_count == 0
        assert _row(database.admin_url, tenant, relationship) == (True, True, True)
    finally:
        await pool.close()


async def test_r019_air_store_refuses_every_entry_while_stopped_and_the_runtime_logins_cannot_clear_the_fence_real_postgres(
    database,
):
    """R019 (AIR consumer). DESIRED: claim, lookup, begin_dispatch and save all refuse while the relationship is effectively stopped, and no AIR/CE/BP
    runtime login holds UPDATE or DELETE on the fence row or the effective-state record: only a recorded RELEASED version lifts the stop."""
    request, context, key, _owner, _permit = scenario()
    tenant, relationship = context.tenant_id, request.relationship_ref
    _latch(database.admin_url, tenant, relationship)
    pool = await asyncpg.create_pool(database.app_url, min_size=1, max_size=2)
    try:
        store = ConversationGenerationStore(pool)
        for call in (
            store.claim(tenant, relationship, key, request),
            store.lookup(tenant, relationship, key, request),
            store.begin_dispatch(tenant, relationship, key, request),
            store.save(tenant, relationship, key, SimpleNamespace(model_dump=lambda **_: {})),
        ):
            with pytest.raises(EmploymentDispatchStoppedError):
                await call
    finally:
        await pool.close()
    with _admin(database.admin_url) as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid = 'constitutional.employment_dispatch_stops'::regclass"
        )
        assert cursor.fetchone()[0] == "ce_owner"
        for role in ("ai_runtime_app", "constitutional_app", "business_app", "bp_owner", "air_owner"):
            cursor.execute(
                "SELECT has_table_privilege(%s, 'constitutional.employment_dispatch_stops', 'UPDATE'), "
                "has_table_privilege(%s, 'constitutional.employment_dispatch_stops', 'DELETE')",
                (role, role),
            )
            assert cursor.fetchone() == (False, False), role
        cursor.execute("SELECT has_table_privilege('ce_owner', 'constitutional.employment_dispatch_stops', 'DELETE')")
        assert cursor.fetchone()[0] is True  # the owning role (migration principal) can; nothing in src uses it


async def test_r019_release_restores_dispatch_a_repeated_stop_fences_again_and_stale_or_replayed_authority_is_refused_real_postgres(
    database,
):
    """R019. DESIRED: the effective stop is the newest version of the append-only record. Stop -> refused; release (RELEASED version, latch and fence
    row untouched) -> the AIR store admits again; a second stop after the release -> refused again; a release whose originating stop evidence was
    already used, or one with no stop to release, is refused; the record cannot be updated or deleted."""
    request, context, key, _owner, _permit = scenario()
    tenant, relationship = context.tenant_id, request.relationship_ref
    latch = _latch(database.admin_url, tenant, relationship)  # version 1: STOPPED, authority = the latch
    stop_1, stop_2, stop_3 = str(uuid4()), str(uuid4()), str(uuid4())
    _latch_state(database.admin_url, tenant, relationship, "EVIDENCE_CONFIRMED", stop_1)
    pool = await asyncpg.create_pool(database.app_url, min_size=1, max_size=2)
    try:
        store = ConversationGenerationStore(pool)
        with pytest.raises(EmploymentDispatchStoppedError):
            await store.claim(tenant, relationship, key, request)
        assert _record(database.admin_url, tenant, relationship, "RELEASED", "release-1", stop_1) == 2
        assert (
            _record(database.admin_url, tenant, relationship, "RELEASED", "release-1", stop_1) == 2
        )  # an exact replay is idempotent
        fresh, _prior = await store.claim(tenant, relationship, key, request)
        assert fresh  # dispatch is restored; the halted work is not re-authorised (nothing is replayed by the release)
        # A second emergency re-arms the latch (pending, no evidence) and appends STOPPED under the latch's authority.
        _latch_state(database.admin_url, tenant, relationship, "LATCHED", None)
        assert _record(database.admin_url, tenant, relationship, "STOPPED", f"{latch}:rearm:{uuid4().hex}") == 3
        with pytest.raises(EmploymentDispatchStoppedError):
            await store.begin_dispatch(tenant, relationship, key, request)
        with pytest.raises(psycopg2.Error):  # the stop is still pending: no current stop evidence exists to release it
            _record(database.admin_url, tenant, relationship, "RELEASED", "release-2", stop_1)
        _latch_state(database.admin_url, tenant, relationship, "EVIDENCE_CONFIRMED", stop_2)
        with pytest.raises(psycopg2.Error):  # the first stop's evidence is stale and was already used
            _record(database.admin_url, tenant, relationship, "RELEASED", "release-3", stop_1)
        with pytest.raises(psycopg2.Error):  # evidence that is not this relationship's stop evidence at all
            _record(database.admin_url, tenant, relationship, "RELEASED", "release-4", stop_3)
        assert _record(database.admin_url, tenant, relationship, "RELEASED", "release-5", stop_2) == 4
        with pytest.raises(psycopg2.Error):  # nothing is stopped now: a further release is stale
            _record(database.admin_url, tenant, relationship, "RELEASED", "release-6", stop_3)
        with _admin(database.admin_url) as connection, connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM constitutional.employment_dispatch_stops")
            assert cursor.fetchone()[0] >= 1  # the fence row is never removed (other tests of this database leave their own rows)
            with pytest.raises(psycopg2.Error):
                cursor.execute("DELETE FROM business.employment_effective_stop_states")
    finally:
        await pool.close()


def test_r019_application_roles_cannot_record_or_release_for_another_tenant_an_unstopped_relationship_or_foreign_authority(
    database,
):
    """R019 (B). With REAL application logins: the record function binds the mutation to the tenant setting, to the relationship of that tenant, and to
    the current stop (its latch and evidence), not to a string the caller supplies. ai_runtime_app cannot call it at all; no login can call the core
    append function or write the table directly."""
    tenant_a, tenant_b = str(uuid4()), str(uuid4())
    relationship_a, relationship_b, idle = uuid4(), uuid4(), uuid4()
    latch_a = _latch(database.admin_url, tenant_a, relationship_a)
    _latch(database.admin_url, tenant_b, relationship_b)
    evidence_a = str(uuid4())
    _latch_state(database.admin_url, tenant_a, relationship_a, "EVIDENCE_CONFIRMED", evidence_a)
    with (
        _admin(database.admin_url) as connection,
        connection.cursor() as cursor,
    ):  # a relationship of tenant A that was never stopped
        cursor.execute("INSERT INTO business.employment_relationships VALUES (%s, %s)", (tenant_a, str(idle)))

    def refused(login: str, *args, **kwargs):
        with pytest.raises(psycopg2.Error) as caught:
            _record(database.admin_url, *args, login=login, **kwargs)
        return caught.value.pgcode

    for login in ("business_app", "constitutional_app"):
        # another tenant: the session setting carries B while the call names A (and the converse): refused, nothing is written for A
        assert refused(login, tenant_a, relationship_a, "RELEASED", "r", evidence_a, setting=tenant_b) == "42501"
        assert refused(login, tenant_b, relationship_a, "RELEASED", "r", evidence_a) == "42501"  # A's relationship is not B's
        # a relationship with no stop (or no latch): release refused; stop refused for the application login
        assert refused(login, tenant_a, idle, "RELEASED", "r", evidence_a) == "55000"
        # a stale, foreign or replayed authority for the real current stop
        assert refused(login, tenant_a, relationship_a, "RELEASED", "r", str(uuid4())) == "55000"
        assert refused(login, tenant_a, relationship_a, "RELEASED", "r", latch_a) == "55000"  # the latch id is not stop evidence
    assert refused("business_app", tenant_a, idle, "STOPPED", "made-up") == "42501"
    assert refused("business_app", tenant_a, relationship_a, "STOPPED", "made-up") == "42501"
    assert refused("business_app", tenant_a, relationship_a, "STOPPED", str(uuid4())) == "42501"
    # the Constitutional Engine login may stop a relationship of the tenant without a BP latch; for a contract that is no relationship of the tenant it
    # writes nothing (returns 0) rather than failing the stop
    assert _record(database.admin_url, tenant_a, uuid4(), "STOPPED", "e", login="constitutional_app") == 0
    assert refused("ai_runtime_app", tenant_a, relationship_a, "STOPPED", latch_a) == "42501"  # no EXECUTE on the function
    with _admin(database.admin_url) as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT count(*) FROM business.employment_effective_stop_states WHERE tenant_id = %s AND relationship_ref = %s",
            (tenant_a, str(relationship_a)),
        )
        assert cursor.fetchone()[0] == 1  # only the latch insert's STOPPED: no refused call left a row
    # The core function and the table are closed to every application login.
    for login in ("business_app", "constitutional_app", "ai_runtime_app"):
        with _connect(database.admin_url, login) as connection, connection.cursor() as cursor:
            with pytest.raises(psycopg2.Error) as caught:
                cursor.execute(
                    "SELECT business.append_employment_stop_state(%s::uuid, %s, 'RELEASED', 'x', 'y')",
                    (tenant_a, str(relationship_a)),
                )
            assert caught.value.pgcode == "42501"
            connection.rollback()
            with pytest.raises(psycopg2.Error) as caught:
                cursor.execute(
                    "INSERT INTO business.employment_effective_stop_states (tenant_id, relationship_ref, state_version, effective_state, authority_ref) "
                    "VALUES (%s, %s, 99, 'RELEASED', 'x')",
                    (tenant_a, str(relationship_a)),
                )
            assert caught.value.pgcode == "42501"
    # The genuine release, by the application login with the current stop's evidence, succeeds exactly once.
    assert _record(database.admin_url, tenant_a, relationship_a, "RELEASED", "r-ok", evidence_a, login="business_app") == 2

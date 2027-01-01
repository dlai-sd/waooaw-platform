# Architecture-Asset: as-implemented-reference-architecture.md#12.5 | finding F8 | story S9 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 1 (AI Runtime): a stop landing during governed generation. CHARACTERISATION tests.

Each test asserts the ACTUAL behaviour of the UNCHANGED implementation and carries the PREDICTION (reference architecture section 12.5) and the
INVARIANT it relates to. Select with: pytest -k wc236_diag   (the repository runs --strict-markers, so the selector is the file name).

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
    """The in-memory store with a stop that can land at one of the fenced calls; the raise is what ConversationGenerationStore._lock raises."""

    def __init__(self, stop_at: str) -> None:
        super().__init__()
        self.stop_at, self.events = stop_at, []

    async def begin_dispatch(self, *args):
        self.events.append("begin_dispatch")
        if self.stop_at == "begin_dispatch":
            raise EmploymentDispatchStoppedError("Generation stopped")
        return await super().begin_dispatch(*args)

    async def save(self, *args):
        self.events.append("save")
        if self.stop_at == "save":
            raise EmploymentDispatchStoppedError("Generation stopped")
        await super().save(*args)


def _http(service, request, context, key):
    class Auth:
        def authorize(self, *_):
            return SimpleNamespace(**vars(context), purpose="CONVERSATION_GENERATION")

    app = SimpleNamespace(state=SimpleNamespace(employment_workload_auth=Auth(), conversation_generation_service=service))
    return _execute(request, SimpleNamespace(app=app), key, False)


async def test_s3_stop_between_reserve_and_begin_dispatch_leaves_the_reservation_neither_released_nor_settled_in_memory():
    """S3. PREDICTION: EmploymentDispatchStoppedError (a RuntimeError) is not in the handler's caught exceptions (ValueError, OSError, TimeoutError,
    httpx.HTTPError), so the reservation is neither released nor settled and stays RESERVED; the HTTP layer answers 423 GENERATION_STOPPED.
    INVARIANT: every reservation reaches a terminal financial state (release/settle/unknown); reservation expiry is not proof of non-consumption.
    ACTUAL: CONFIRMED. owner.reserve ran once; owner.release and owner.settle never ran; the provider was never called; nothing was saved; the HTTP
    answer is 423 GENERATION_STOPPED. The exception is NOT caught by `execute`, so no UNRESOLVED/FAILED result is persisted either."""
    request, context, key, owner, _permit = scenario()
    provider, store = Provider(), StopWindowStore("begin_dispatch")
    service = GovernedGenerationService(store, owner, provider)
    with pytest.raises(EmploymentDispatchStoppedError):
        await service.execute(request, context, key, recovery=False)
    assert isinstance(EmploymentDispatchStoppedError("x"), RuntimeError)
    assert owner.reserve.await_count == 1 and owner.release.await_count == 0 and owner.settle.await_count == 0
    assert provider.calls == 0 and store.result is None and store.events == ["begin_dispatch"]
    # The HTTP layer, on a fresh delivery of the same kind of call, answers 423.
    request, context, key, owner, _permit = scenario()
    service = GovernedGenerationService(StopWindowStore("begin_dispatch"), owner, Provider())
    response = await _http(service, request, context, key)
    assert response.status_code == 423 and json.loads(response.body) == {"code": "GENERATION_STOPPED"}
    assert owner.reserve.await_count == 1 and owner.release.await_count == 0 and owner.settle.await_count == 0


async def test_s3_stop_after_the_provider_started_settles_actual_tokens_then_discards_the_text_in_memory():
    """S3. PREDICTION: after the provider starts, the gateway settles actual tokens before the post-call authorize, then the text is discarded
    (result save under the lock raises; HTTP 423 GENERATION_STOPPED; no stored text). Settlement remains permitted after a stop.
    INVARIANT: result suppression after a stop; money spent is recorded at actual cost.
    ACTUAL: CONFIRMED. Order of events: provider settle(actual 10/7 tokens) -> save (raises) ; owner.release never; stored result None; 423."""
    request, context, key, owner, _permit = scenario()
    events = []
    provider = Provider(prompt_tokens=10, output_tokens=7)
    owner.settle.side_effect = lambda *args: events.append(("settle", args[-2:]))
    store = StopWindowStore("save")
    service = GovernedGenerationService(store, owner, provider)
    response = await _http(service, request, context, key)
    assert response.status_code == 423 and json.loads(response.body) == {"code": "GENERATION_STOPPED"}
    assert provider.calls == 1 and events == [("settle", (10, 7))]
    assert store.result is None and store.events == ["begin_dispatch", "save"]
    assert owner.release.await_count == 0 and owner.reserve.await_count == 1
    assert "Synthetic professional output" not in response.body.decode()


async def test_s3_hosted_gateway_settles_actual_usage_before_the_post_call_authorize_and_the_stopped_text_is_not_returned():
    """S3. PREDICTION: through the real hosted gateway the order is resolve(s) -> HTTP dispatch -> settle(actual usage) -> post-call authorize
    (owner.resolve) -> save; with a stop whose effect is a 423 on the post-call authorize and on save, the text is never returned or stored.
    ACTUAL: CONFIRMED: the recorded order has `settle` before the last `resolve`, the settle carries the provider's reported usage (10/7), the
    post-call authorize failure is caught as an httpx error (UNRESOLVED PROVIDER_OUTCOME_UNKNOWN is built), the save then raises the stop, and the
    response is 423 with no text. The reservation was settled at actual, so it is terminal (unlike the reserve/begin_dispatch window)."""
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
    assert response.status_code == 423 and json.loads(response.body) == {"code": "GENERATION_STOPPED"}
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


def _app_url(url: str, password: str) -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(url)
    return urlunsplit((parts.scheme, f"ai_runtime_app:{password}@{parts.hostname}:{parts.port}", parts.path, "", ""))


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
            CREATE TABLE business.relationship_emergency_stop_latches (
                tenant_id UUID NOT NULL, relationship_id UUID NOT NULL, PRIMARY KEY (tenant_id, relationship_id));
            ALTER TABLE business.relationship_emergency_stop_latches OWNER TO bp_owner;
            ALTER TABLE business.relationship_emergency_stop_latches ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.relationship_emergency_stop_latches FORCE ROW LEVEL SECURITY;
            CREATE POLICY tenant ON business.relationship_emergency_stop_latches
                USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid)
                WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid);
            GRANT USAGE ON SCHEMA business TO business_app;
            """
        )
        cursor.execute((ROOT / "infrastructure/postgres/init/85-wc134-employment-dispatch-stop-fence.sql").read_text())
        ddl = (ROOT / "infrastructure/postgres/init/95-wc134-governed-conversation-generation.sql").read_text()
        cursor.execute(ddl[: ddl.index("CREATE TABLE IF NOT EXISTS business.conversation_inference_bindings")] + "\nCOMMIT;")
    yield SimpleNamespace(admin_url=url, app_url=_app_url(url, password))


def _latch(admin_url: str, tenant: str, relationship: UUID) -> None:
    """A stop through Business Platform's own insert path: the insert trigger writes the dispatch-stop row under the shared advisory lock."""
    with _admin(admin_url) as connection, connection.cursor() as cursor:
        cursor.execute("BEGIN")
        cursor.execute("SELECT set_config('app.current_tenant_id', %s, true)", (tenant,))
        cursor.execute("INSERT INTO business.relationship_emergency_stop_latches VALUES (%s, %s)", (tenant, str(relationship)))
        cursor.execute("COMMIT")


def _row(admin_url: str, tenant: str, relationship: UUID):
    with _admin(admin_url) as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT admission_claimed, dispatch_claimed, result_json IS NULL FROM ai_runtime.conversation_generations "
            "WHERE tenant_id = %s AND relationship_id = %s",
            (tenant, str(relationship)),
        )
        return cursor.fetchone()


async def test_s3_stop_between_reserve_and_begin_dispatch_real_store_postgres(database):
    """S3 with real persistence. The stop lands inside `owner.reserve` (after the claim, before begin_dispatch), written by the real latch insert trigger.
    PREDICTION: begin_dispatch raises under the advisory lock; reservation neither released nor settled; row stays admission_claimed with no dispatch claim.
    ACTUAL: CONFIRMED (see the assertions). INVARIANT: as the in-memory twin; additionally the durable claim is stranded (admission_claimed=true,
    dispatch_claimed=false, no result), so a later delivery cannot dispatch either (claim refuses under the fence)."""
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
        assert owner.reserve.await_count == 1 and owner.release.await_count == 0 and owner.settle.await_count == 0
        assert provider.calls == 0
        assert _row(database.admin_url, tenant, relationship) == (True, False, True)
        with pytest.raises(EmploymentDispatchStoppedError):
            await service.execute(request, context, key, recovery=False)  # a redelivery is refused at the claim
        assert owner.reserve.await_count == 1
    finally:
        await pool.close()


async def test_s3_stop_after_provider_started_real_store_postgres(database):
    """S3 with real persistence. The stop lands inside the provider call. PREDICTION: actual tokens are settled, the save is refused under the lock,
    the HTTP answer is 423, and no text is stored. ACTUAL: CONFIRMED: dispatch_claimed=true, result_json NULL, settle called once with 10/7."""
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
        assert response.status_code == 423 and json.loads(response.body) == {"code": "GENERATION_STOPPED"}
        assert owner.settle.await_count == 1 and owner.settle.await_args.args[-2:] == (10, 7) and owner.release.await_count == 0
        assert _row(database.admin_url, tenant, relationship) == (True, True, True)
    finally:
        await pool.close()


async def test_s2_air_store_refuses_every_entry_while_the_dispatch_stop_row_exists_and_the_app_login_cannot_remove_it_real_postgres(
    database,
):
    """S2 (AIR consumer). PREDICTION: claim, lookup, begin_dispatch and save all refuse once employment_dispatch_stops has the row, and no AIR/CE/BP
    runtime login holds UPDATE or DELETE on it, so release (which changes only BP relationship state) cannot lift the AIR fence.
    ACTUAL: CONFIRMED for the AIR store (every call raises EmploymentDispatchStoppedError) and for the grants as applied by the real script: the
    runtime logins ai_runtime_app, constitutional_app and business_app get `permission denied` on UPDATE and DELETE. NOT a full statement that no
    code or role can clear it: the table owner (ce_owner) and superusers can; no src code does. The release transition itself is exercised in the
    Business Platform twin (Wc236DiagStopReleasePostgresTests)."""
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

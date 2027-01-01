# Architecture-Asset: as-implemented-reference-architecture.md#12.4 | findings F6, F7 | story S5 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 2 (trial path, Professional Runtime -> Billing): inference succeeded, settlement or billing fails. CHARACTERISATION tests.

Each test asserts the ACTUAL behaviour of the UNCHANGED implementation and carries the PREDICTION (reference architecture sections 9 and 12.4) and the
INVARIANT it relates to. Select with: pytest -k wc236_diag (the repository runs --strict-markers, so the selector is the file name).

Levels (nothing paid, no provider: the model handler under ToolHandlerModel is a stub that answers like a finished call):
  * REAL: PR trial_planner_runtime.ToolHandlerModel -> PR TrialSpendPort/TrialSpend/TrialSpendClient (signing included) -> an in-process ASGI
    Billing app made of the REAL trial/spend_routes.py and wallet/private_routes.py routers -> the REAL WalletLedger/TrialSpend on a REAL PostgreSQL
    in which the REAL init files 99zzzzzzzz-wc136-05 and -wc179-01 are applied (table triggers, the wallet_available function and grants included).
    The connecting role is a superuser, so row-level security is bypassed; the tranche check constraint of -wc220-05 is not applied (that file needs
    observation tables); the tests use only valid tranches.
  * The only substitution on the Billing side is `_verify` (mTLS and delegated-context verification): the stand-in derives the context from the
    request headers and body exactly as the routes' predicates expect, so the real predicate still runs.
  * Faults are injected at the PR->Billing transport: connect error before delivery, or a reply lost AFTER Billing committed (delivered, then ReadTimeout).
The tests skip unless WC236_DIAG_DATABASE_URL (a superuser URL of a throwaway database that already holds the wallet schema) is set.
"""

from __future__ import annotations

import ast
import dataclasses
import asyncio
import importlib
import logging
import os
import re
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import test_wc236_diag_stop_release_pr as b1
from trial_measure import RateUnavailable, paise_from_tokens
from trial_planner_runtime import TenantScope, ToolHandlerModel
from trial_ports import CapReached
from trial_spend import STILL_LEARNING_KEY, TrialSpend, TrialSpendClient, TrialSpendPort

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
BILLING = SRC / "billing-engine"
URL_ENV = "WC236_DIAG_DATABASE_URL"
RATES = {"model.mid": 540, "observe.read": 100, "context.read": 0}
SHARES = {"T1": 40, "T2": 20, "T3": 20, "T4": 20}
SETTINGS = SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=True, TRIAL_SPEND_CAP_PAISE=20000, TRIAL_TRANCHE_SHARES=SHARES)
MODEL_RATES = {"TRIAL_MODEL_INPUT_PAISE_PER_MILLION": "2600", "TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION": "21200"}
READ_TOKENS = (
    2000,
    100,
)  # 9 paise at 2600/21200 per million (each component rounded up), inside the measured 5 to 19 paise of a read
COMPOSE_TOKENS = (1500, 100)  # 7 paise, inside the measured 6 to 7 paise of a composer call


def _load_billing() -> SimpleNamespace:
    """The Billing routers and ledger, imported beside the PR modules. Only `workload_identity` and `relationship_workspace` exist in both services,
    so PR's copies are parked while Billing's are imported and restored afterwards; `database` and `config` are stubbed because the real ones read the
    process environment at import (the session factory and settings are supplied by the tests)."""
    parked = {name: sys.modules.pop(name) for name in ("workload_identity", "relationship_workspace") if name in sys.modules}
    stubs = {}
    if "database" not in sys.modules:
        stubs["database"] = types.ModuleType("database")
        stubs["database"].get_session_factory = lambda: None  # type: ignore[attr-defined]
    if "config" not in sys.modules:
        stubs["config"] = types.ModuleType("config")
        stubs["config"].Settings = lambda: SETTINGS  # type: ignore[attr-defined]
        stubs["config"].settings = SETTINGS  # type: ignore[attr-defined]
    sys.modules.update(stubs)
    sys.path.insert(0, str(BILLING))
    try:
        names = {
            "private_routes": "wallet.private_routes",
            "spend_routes": "trial.spend_routes",
            "spend_cap": "trial.spend_cap",
            "ledger": "wallet.ledger",
            "platform_accounts": "wallet.platform_accounts",
            "entity_models": "wallet.entity_models",
            "reservation_proof": "trial.reservation_proof",
            "spend_events": "wallet.spend_events",
            "hold_reconciliation": "wallet.hold_reconciliation",
        }
        return SimpleNamespace(**{key: importlib.import_module(module) for key, module in names.items()})
    finally:
        sys.path.remove(str(BILLING))
        for name in ("workload_identity", "relationship_workspace", *stubs):
            sys.modules.pop(name, None)
        sys.modules.update(parked)


BE = _load_billing()


class Bridge(httpx.BaseTransport):
    """The PR->Billing wire. Each request is served by the in-process ASGI Billing app on the test's event loop (PR code runs in a worker thread).
    faults: (path fragment, mode, remaining) with mode connect_error (not delivered) or lost_response (delivered and committed, then ReadTimeout)."""

    def __init__(self, loop: asyncio.AbstractEventLoop, client: httpx.AsyncClient) -> None:
        self._loop, self._client = loop, client
        self.faults: list[list[Any]] = []
        self.outage = False
        self.log: list[tuple[str, str]] = []

    def fault(self, fragment: str, mode: str, times: int | None = 1) -> None:
        self.faults.append([fragment, mode, times])

    def _mode(self, path: str) -> str | None:
        if self.outage:
            return "connect_error"
        for fault in self.faults:
            if fault[0] in path and (fault[2] is None or fault[2] > 0):
                if fault[2] is not None:
                    fault[2] -= 1
                return str(fault[1])
        return None

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        path, name = request.url.path, request.url.path.rsplit("/", 1)[-1]
        mode = self._mode(path)
        if mode == "connect_error":
            self.log.append((name, "NOT_DELIVERED"))
            raise httpx.ConnectError("billing unreachable", request=request)
        headers = {
            key: value
            for key, value in request.headers.items()
            if key.lower() in ("content-type", "idempotency-key", "x-correlation-id")
        }
        future = asyncio.run_coroutine_threadsafe(
            self._client.request(request.method, path, content=request.read(), headers=headers), self._loop
        )
        response = future.result(timeout=60)
        self.log.append((name, f"DELIVERED_{response.status_code}"))
        if mode == "lost_response":
            raise httpx.ReadTimeout("the reply was lost after billing committed", request=request)
        return httpx.Response(response.status_code, headers=response.headers, content=response.content, request=request)


class Rig:
    def __init__(
        self, factory: async_sessionmaker[AsyncSession], client: httpx.AsyncClient, loop: asyncio.AbstractEventLoop
    ) -> None:
        self.factory, self.client, self.loop = factory, client, loop
        self.tenant, self.rel = uuid4(), uuid4()
        self.tranche = "T1"
        self.bridge = Bridge(loop, client)
        signer = TrialSpendClient(
            "http://billing",
            httpx.Client(transport=self.bridge),
            "spiffe://demo/workload/professional-runtime",
            "key-1",
            "urn:wbe",
            ec.generate_private_key(ec.SECP256R1()),
        )
        self.spend = TrialSpend(signer, RATES, enabled=True)
        self.port = TrialSpendPort(self.spend, lambda relationship: self.tenant, lambda relationship: self.tranche)
        self.scope = TenantScope()
        self.scope.bind(
            SimpleNamespace(
                tenant_id=str(self.tenant),
                relationship_id=str(self.rel),
                agent_instance_id="agent-1",
                skill_id="CUSTOMER_PROFILING",
                skill_version="1.0.0",
                stopped=False,
                relationship_lifecycle="TRIAL_ACTIVE",
                engagement_mode="TRIAL",
                constitutional_decision_ref="d",
                constitutional_evidence_ref="e",
                actor_id="actor-1",
                actor_role="OWNER",
                mandate_id="11111111-1111-4111-8111-111111111111",
                mandate_digest="sha256:" + "a" * 64,
            ),
            "exec-1",
        )

    @property
    def rel_s(self) -> str:
        return str(self.rel)

    def run(self, coroutine: Any) -> Any:
        """From a PR worker thread back onto the test's loop."""
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(timeout=60)

    def model(self, reserve: int, handler: Any, layer: str = "skill_trial_reader@1") -> ToolHandlerModel:
        return ToolHandlerModel(handler, self.port, self.scope, "demo", layer=layer, tier="mid", reserve_paise=reserve)

    async def grant(self, relationship: UUID | None = None, *, hours_ago: int = 1) -> None:
        relationship = relationship or self.rel
        now = datetime.now(timezone.utc)
        async with self.factory() as session, session.begin():
            grant = BE.spend_cap.cap_grant(SETTINGS, None, "DMA", "1.0.0")
            await BE.platform_accounts.PlatformAccounts(session).credit_trial_grant(
                self.tenant,
                relationship,
                "DMA",
                "1.0.0",
                uuid4(),
                now - timedelta(hours=hours_ago),
                now + timedelta(days=14),
                grant=grant,
            )

    async def holds(self) -> list[tuple[str, int, int | None]]:
        async with self.factory() as session:
            rows = await session.execute(
                text(
                    "SELECT state, reserved_paise, actual_paise FROM business.wallet_reservations "
                    "WHERE tenant_id = :t ORDER BY created_at, reservation_id"
                ),
                {"t": str(self.tenant)},
            )
            return [
                (str(state), int(reserved), None if actual is None else int(actual)) for state, reserved, actual in rows.all()
            ]

    async def available(self) -> int:
        async with self.factory() as session:
            ledger = BE.ledger.WalletLedger(session)
            account = await ledger.find_account(self.tenant, "TRIAL", relationship_id=self.rel)
            return (await ledger.balance(account, datetime.now(timezone.utc))).available_paise

    async def reserved_ids(self) -> list[str]:
        async with self.factory() as session:
            rows = await session.execute(
                text("SELECT reservation_id FROM business.wallet_reservations WHERE tenant_id = :t AND state = 'RESERVED'"),
                {"t": str(self.tenant)},
            )
            return [str(row[0]) for row in rows.all()]

    async def remaining(self) -> dict[str, Any]:
        async with self.factory() as session:
            snapshot = await BE.spend_cap.TrialSpend(session, BE.spend_cap.TranchePolicy(SHARES)).snapshot(
                self.tenant, self.rel, self.tranche
            )
            return snapshot.as_payload()


class ReplyHandler:
    """The tool handler under ToolHandlerModel: a finished governed call (stub for the provider boundary only)."""

    def __init__(
        self, tokens: tuple[int, int] | None = READ_TOKENS, *, status: str = "OK", code: str | None = None, before: Any = None
    ) -> None:
        self.calls, self.tokens, self.status, self.code, self._before = 0, tokens, status, code, before

    def handle(self, context: Any, request: dict[str, Any]) -> Any:
        self.calls += 1
        if self._before is not None:
            self._before()
        data: dict[str, Any] = {"text": '{"answer": "customer content"}'}
        if self.tokens is not None:
            data["tokens"] = {"input": self.tokens[0], "output": self.tokens[1]}
        return SimpleNamespace(
            status=self.status, data=data if self.status == "OK" else {}, error_code=self.code, cost_rupees=0.0
        )


CONTENT = {"answer": "customer content"}


@pytest_asyncio.fixture
async def rig(monkeypatch: pytest.MonkeyPatch):
    url = os.environ.get(URL_ENV)
    if not url:
        pytest.skip(f"set {URL_ENV} to a throwaway superuser database that holds the wallet schema")
    for name, value in MODEL_RATES.items():
        monkeypatch.setenv(name, value)
    target = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    engine = create_async_engine(target, pool_size=30, max_overflow=30, connect_args={"statement_cache_size": 0})
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    holder: dict[str, Rig] = {}

    def verified(request: Any, route: str, operation: str, payload: dict[str, Any], predicate: Any) -> Any:
        key = request.headers.get("Idempotency-Key", "")
        context = SimpleNamespace(
            tenant_id=str(holder["rig"].tenant),
            relationship_id=str(holder["rig"].rel),
            actor_subject="professional-runtime",
            correlation_id=request.headers.get("X-Correlation-ID", ""),
            idempotency_key=key,
            subject_reference=str(payload.get("reservationId") or key),
        )
        assert predicate(context), "the route's own predicate refused the stand-in context"
        return context

    monkeypatch.setattr(BE.private_routes, "_verify", verified)
    monkeypatch.setattr(BE.spend_routes, "_verify", verified)
    monkeypatch.setattr(BE.private_routes, "get_session_factory", lambda: factory)
    monkeypatch.setattr(BE.spend_routes, "get_session_factory", lambda: factory)
    monkeypatch.setattr(BE.spend_routes, "Settings", lambda: SETTINGS)
    app = FastAPI()
    app.include_router(BE.spend_routes.router)
    app.include_router(BE.private_routes.router)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://billing")
    holder["rig"] = Rig(factory, client, asyncio.get_running_loop())
    await holder["rig"].grant()
    yield holder["rig"]
    await client.aclose()
    await engine.dispose()


async def _thread(function: Any, *args: Any, **kwargs: Any) -> Any:
    return await asyncio.to_thread(function, *args, **kwargs)


# ---------------------------------------------------------------------------------------------------------------------------------------
# A1 settle raises after the reserve succeeded


async def test_a1_a_settle_that_cannot_reach_billing_returns_the_content_and_leaves_the_hold_reserved_at_540(rig: Rig) -> None:
    """A1. PREDICTION (12.4 Path A): a thrown connection error on the settle is swallowed by the port; content is returned; the hold stays RESERVED
    at the full 540 with nothing recorded; nobody recovers it.
    INVARIANT: every reservation reaches a terminal financial state; a swallowed error is not a successful settlement; a reserved amount is not actual cost.
    ACTUAL: CONFIRMED on the real routes and Postgres. The reader returns the parsed content; the hold is RESERVED 540 with actual NULL; wallet available falls
    from 20,000 to 19,460 (the real call cost about 9 paise at 2600/21200 per million); Billing never saw the settle (NOT_DELIVERED). State per the
    interpretation rules: a THROWN exception, partial commit none, content RETURNED, reservation STUCK. This is a stuck hold (over-restriction by 531 paise),
    not unrecorded spend in the wallet (the wallet is over-holding) and not unbilled consumption in the customer's favour beyond 9 paise of provider cost."""
    handler = ReplyHandler(READ_TOKENS)
    before = await rig.available()
    rig.bridge.fault("/wallet/reservations/settle", "connect_error")
    answer = await _thread(rig.model(540, handler).read_words, rig.rel_s, "reader:a1", "owner words")
    assert answer == CONTENT and handler.calls == 1
    assert await rig.holds() == [("RESERVED", 540, None)]
    assert (before, await rig.available()) == (20000, 19460)
    assert rig.bridge.log == [("reserve", "DELIVERED_200"), ("settle", "NOT_DELIVERED")]
    assert paise_from_tokens(*READ_TOKENS) == 9


async def test_a1_the_composer_hold_of_70_is_stranded_the_same_way(rig: Rig) -> None:
    """A1. PREDICTION: the composer (reserve 70, actual about 6 to 7) is stranded identically. ACTUAL: CONFIRMED: content returned, hold RESERVED 70, available 19,930,
    the real cost 7 paise (so the stuck hold overstates by 63 paise, 10x). INVARIANT: as above."""
    rig.bridge.fault("/wallet/reservations/settle", "connect_error")
    answer = await _thread(
        rig.model(70, ReplyHandler(COMPOSE_TOKENS), "skill_trial_composer@1").read_words, rig.rel_s, "composer:a1", "payload"
    )
    assert answer == CONTENT
    assert await rig.holds() == [("RESERVED", 70, None)] and await rig.available() == 19930
    assert paise_from_tokens(*COMPOSE_TOKENS) == 7


async def test_a1_a_refused_settle_is_an_unsuccessful_return_value_not_an_exception_and_is_equally_swallowed(rig: Rig) -> None:
    """A1 variant (unsuccessful return value, not a thrown exception). PREDICTION: TrialSpend.release returns False for a non-200 and TrialSpendPort.release ignores it.
    ACTUAL: CONFIRMED with a real 409 from the real ledger (a settle of an already RELEASED hold; the exception-free path: release(...) returns False, the port returns None).
    Other non-2xx classes (404 unknown reservation, 5xx) take the same `response.status_code == 200` branch; the 409 is the only one this Billing produces for a settle of a known hold."""
    reservation = await _thread(rig.port.reserve, rig.rel_s, "reader:a1b", 540)
    assert not isinstance(reservation, CapReached)
    released = await _thread(rig.spend.release, rig.tenant, rig.rel, UUID(reservation.reservation_id), 0)
    assert released is True and await rig.holds() == [("RELEASED", 540, 0)]
    assert await _thread(rig.spend.release, rig.tenant, rig.rel, UUID(reservation.reservation_id), 9) is False
    assert await _thread(rig.port.release, reservation, 9) is None  # ignored, no exception
    assert await rig.holds() == [("RELEASED", 540, 0)]


# ---------------------------------------------------------------------------------------------------------------------------------------
# A2 Billing answers 409 on the settle


async def test_a2_a_409_on_the_settle_returns_the_content_and_the_first_writer_keeps_the_ledger(rig: Rig) -> None:
    """A2. PREDICTION: non-2xx (409 changed amount or already resolved) returns content and is ignored; the hold is whatever the other resolver left.
    INVARIANT: one terminal state per reservation; the later actual cost is not recorded anywhere (unrecorded detail, not a stuck hold).
    ACTUAL: CONFIRMED with real 409s from the real ledger. (a) The reservation was settled at 7 by another actor before this call settled at 9: Billing answers
    409 WALLET_IDEMPOTENCY_CONFLICT; the ledger keeps SETTLED 7; the content is returned. (b) The reservation was already RELEASED: the settle is refused 409
    (`reservation already resolved`); the ledger keeps RELEASED 0 although the call happened, so that call's 9 paise is unrecorded. Neither case leaves a stuck hold."""
    results = []
    for first in ("settle7", "release"):
        turn = f"reader:a2{first}"

        def other_actor(first: str = first, turn: str = turn) -> None:
            identifier = rig.run(rig.reserved_ids())[-1]
            reservation = SimpleNamespace(reservation_id=identifier, relationship_id=rig.rel_s, turn_id=turn, paise=540)
            rig.port.release(reservation, 7 if first == "settle7" else 0)

        handler = ReplyHandler(READ_TOKENS, before=other_actor)
        answer = await _thread(rig.model(540, handler).read_words, rig.rel_s, turn, "owner words")
        results.append(answer)
    assert results == [CONTENT, CONTENT]
    assert await rig.holds() == [("SETTLED", 540, 7), ("RELEASED", 540, 0)]
    statuses = [status for name, status in rig.bridge.log if name in ("settle", "release")]
    assert statuses == ["DELIVERED_200", "DELIVERED_409", "DELIVERED_200", "DELIVERED_409"]


# ---------------------------------------------------------------------------------------------------------------------------------------
# A3 lost response (Billing committed, caller timed out)


async def test_a3_a_lost_settle_response_commits_the_settle_and_a_replay_is_idempotent_only_for_the_same_amount(rig: Rig) -> None:
    """A3. PREDICTION: Billing committed SETTLED; replay with the same amount returns the stored receipt; a different amount gets 409.
    INVARIANT: an uncertain transport outcome is not a failed settlement; idempotency keys derive from (reservation, amount).
    ACTUAL: CONFIRMED. Timeout after commit: PR sees ReadTimeout -> False (ignored); the ledger is SETTLED at 9 and available is 19,991 (no stuck hold: the timeout
    lost the reply, not the write). Replay at 9 -> True (Billing replays the receipt). A retry at a different amount (13) -> False (409), ledger unchanged at 9.
    PR itself never retries (no caller replays); the replay here is driven by the test. Content is returned in every case."""
    reservation = await _thread(rig.port.reserve, rig.rel_s, "reader:a3", 540)
    rig.bridge.fault("/wallet/reservations/settle", "lost_response")
    assert await _thread(rig.port.release, reservation, 9) is None
    assert rig.bridge.log[-1] == ("settle", "DELIVERED_200")
    assert await rig.holds() == [("SETTLED", 540, 9)] and await rig.available() == 19991
    assert await _thread(rig.spend.release, rig.tenant, rig.rel, UUID(reservation.reservation_id), 9) is True
    assert await _thread(rig.spend.release, rig.tenant, rig.rel, UUID(reservation.reservation_id), 13) is False
    assert rig.bridge.log[-2:] == [("settle", "DELIVERED_200"), ("settle", "DELIVERED_409")]
    assert await rig.holds() == [("SETTLED", 540, 9)] and await rig.available() == 19991


# ---------------------------------------------------------------------------------------------------------------------------------------
# A4 Billing outage on the NEXT reserve


async def test_a4_a_billing_outage_on_the_next_reserve_makes_reader_composer_and_planner_model_fall_back_without_a_call_or_a_hold(
    rig: Rig,
) -> None:
    """A4. PREDICTION: reserve returns UNAVAILABLE -> CapReached -> no model call, no hold; the reader, composer and planner model each return None and the
    rules / declared wording / code scorer are used; no error reaches the customer.
    INVARIANT: fail closed on spend (no call without a hold) and degrade, not fail, the conversation.
    ACTUAL: CONFIRMED. With every Billing route unreachable, the handler is never called (0 calls), read_words, the composer's read_words and propose all return None,
    and `tranche_open` reads False; the ledger stays empty. The customer sees the agent's rules-based reading and the declared reply, indistinguishable from a
    model that declined; reader and composer show the customer nothing at all about an outage; the planner is different (next test)."""
    rig.bridge.outage = True
    handler = ReplyHandler()
    reader, composer, planner_model = (
        rig.model(540, handler),
        rig.model(70, handler, "skill_trial_composer@1"),
        rig.model(540, handler, "skill_trial_planner@1"),
    )
    assert await _thread(reader.read_words, rig.rel_s, "reader:a4", "owner words") is None
    assert await _thread(composer.read_words, rig.rel_s, "composer:a4", "payload") is None
    assert await _thread(planner_model.propose, {"relationshipId": rig.rel_s, "runId": "r", "stepIndex": 0}) is None
    assert handler.calls == 0 and await rig.holds() == []
    assert await _thread(rig.port.tranche_open, rig.rel_s) is False
    held = await _thread(rig.spend.reserve, rig.tenant, rig.rel, "reader:a4b", "model.mid", 540, "T1")
    assert (held.status, held.wait, held.message_key) == ("UNAVAILABLE", True, "trial.spend.checking")


async def test_a4_a_planner_turn_during_a_billing_outage_reports_a_spent_allowance_to_the_owner(rig: Rig) -> None:
    """A4 (planner). PREDICTION: the planner runs on its code scorer when its reserves are unavailable; an outage is distinguishable from a spent budget.
    INVARIANT: a fault in a dependency must not be presented to the customer as a fact about her allowance.
    ACTUAL: DISPROVED IN PART. The planner does not fall back to a scorer: `_budget` reads `tranche_open` (False when Billing is unreadable) as BUDGET_SPENT, so the turn is a single
    WAIT record with stop reason BUDGET_SPENT and the owner is shown the `cap.line` (kind CAP): "I am still learning ... I have used what a trial allows." An outage is reported as a
    spent allowance. No model call, no observation, no hold."""
    rig.bridge.outage = True
    handler = b1.ObserveModelHandler(lambda number: None)
    stop = b1.BpStopPort(b1.StubBpClient(), rig.scope, None, {"TRIAL_PLANNER_ENABLED": "true"}, gateway=None)
    planner = b1._planner(stop, rig.port, handler, rig.scope)  # the real port stands where the in-memory spend port stood

    def run() -> Any:
        return asyncio.run(planner.run(dataclasses.replace(b1._wake(), relationship_id=rig.rel_s), max_steps=4))

    result = await _thread(run)
    assert handler.calls == 0
    assert await rig.holds() == []
    assert [(record.get("stop"), record.get("action")) for record in result.records] == [({"reason": "BUDGET_SPENT"}, "WAIT")]
    assert [line["kind"] for line in result.owner_lines] == ["CAP"] and "used what a trial allows" in result.owner_lines[0][
        "text"
    ]


# ---------------------------------------------------------------------------------------------------------------------------------------
# A5 uncertain provider outcome


async def test_r007_an_unknown_provider_outcome_keeps_the_hold_as_exposure_and_is_never_settled_at_the_reserve(rig: Rig) -> None:
    """R007/R008. An uncertain provider outcome (outcome_unknown) is exposure with a reconciliation obligation, not a charge: the content is withheld and the hold stays
    RESERVED at 540 (the Billing hold reconciler moves it to UNKNOWN after its expiry); nothing is settled at the reserve and nothing is released."""
    handler = ReplyHandler(None, status="FAILED", code="outcome_unknown")
    with pytest.raises(TimeoutError):
        await _thread(
            rig.model(540, handler, "skill_trial_planner@1").propose, {"relationshipId": rig.rel_s, "runId": "r5", "stepIndex": 0}
        )
    assert await _thread(rig.model(540, handler).read_words, rig.rel_s, "reader:a5", "words") is None
    assert await rig.holds() == [("RESERVED", 540, None), ("RESERVED", 540, None)]
    assert await rig.available() == 20000 - 1080


async def test_r008_a_call_that_reports_no_tokens_is_not_final_consumption_and_a_binding_conflict_keeps_the_hold(
    rig: Rig,
) -> None:
    """R008. Content without reported usage is not priced at the reserve: the hold stays as exposure. binding_conflict keeps its hold as before. AIR returns no costRupees,
    so the only priced path is tokens at the approved rate."""
    assert await _thread(rig.model(540, ReplyHandler(None)).read_words, rig.rel_s, "reader:a5b", "words") == CONTENT
    conflict = ReplyHandler(None, status="REFUSED", code="binding_conflict")
    assert await _thread(rig.model(540, conflict).read_words, rig.rel_s, "reader:a5c", "words") is None
    assert await rig.holds() == [("RESERVED", 540, None), ("RESERVED", 540, None)]
    ai_runtime = "".join(path.read_text(encoding="utf-8") for path in (SRC / "ai-runtime").glob("*.py"))
    assert "costRupees" not in ai_runtime


# ---------------------------------------------------------------------------------------------------------------------------------------
# E stuck exposure versus actual cost, and the T1 effect


@pytest.mark.parametrize(
    ("tranche", "holds", "refusal"),
    [
        ("T1", 14, "TRIAL_TRANCHE_NOT_RELEASED"),
        ("T2", 22, "TRIAL_TRANCHE_NOT_RELEASED"),
        ("T3", 29, "TRIAL_TRANCHE_NOT_RELEASED"),
        ("T4", 37, "TRIAL_CAP_REACHED"),
    ],
)
async def test_e_stuck_540_holds_exhaust_a_tranche_long_before_real_spend_does(
    rig: Rig, tranche: str, holds: int, refusal: str
) -> None:
    """E. PREDICTION: cap 20,000, T1 8,000 (40%): 14 stuck 540 holds refuse the 15th reserve in T1 (7,560 + 540 > 8,000); T2 22, T3 29, T4 37 (19,980 + 540 > 20,000).
    Stuck holds reduce availability, not the spend bound. After the refusal the model is never asked: reader, composer and planner all use their rules; the composer's
    70-paise holds still fit in the remainder until it too is exhausted.
    INVARIANT: the trial cap protects the customer's and the platform's money; a fault in settlement must not silently end the model's usefulness (over-restriction).
    ACTUAL: CONFIRMED for every tranche, each through ToolHandlerModel with a persistently failing settle. Real cost of those holds at a 5 to 19 paise read: 14 x 9 =
    126 paise against 7,560 held (60x). The refusal is TRIAL_TRANCHE_NOT_RELEASED for T1 to T3 (no message key: the customer is not told) and TRIAL_CAP_REACHED for
    T4 (message key trial.spend.still_learning). The lot is untouched: SETTLED is 0 and no more than the cap is ever held."""
    rig.tranche = tranche
    rig.bridge.fault("/wallet/reservations/settle", "connect_error", times=None)
    handler = ReplyHandler(READ_TOKENS)
    reader = rig.model(540, handler)

    def cycle() -> int:
        served = 0
        for number in range(holds + 3):
            if reader.read_words(rig.rel_s, f"reader:e{tranche}{number}", "owner words") == CONTENT:
                served += 1
        return served

    served = await _thread(cycle)
    assert served == holds and handler.calls == holds
    held = await rig.holds()
    assert held == [("RESERVED", 540, None)] * holds
    position = await rig.remaining()
    assert (position["reservedPaise"], position["settledPaise"], position["capPaise"]) == (540 * holds, 0, 20000)
    refused = await _thread(rig.spend.reserve, rig.tenant, rig.rel, "reader:final", "model.mid", 540, tranche)
    assert (refused.status, refused.reason) == ("REFUSED", refusal)
    assert refused.message_key == (STILL_LEARNING_KEY if tranche == "T4" else None)
    assert await _thread(rig.model(540, handler).propose, {"relationshipId": rig.rel_s, "runId": "e", "stepIndex": 0}) is None
    assert handler.calls == holds  # the model is never asked once the reserve is refused
    assert holds * 9 < holds * 540  # real cost versus held, at 2600/21200 per million (540 is 9 times 60)


async def test_e_real_spend_of_the_same_calls_is_a_small_fraction_and_the_composer_keeps_working_in_the_remainder(
    rig: Rig,
) -> None:
    """E. PREDICTION: after 14 stuck reader holds in T1 (7,560), 440 paise remain in T1 and the 70-paise composer still fits 6 times (420).
    ACTUAL: CONFIRMED: six composer calls are served and the seventh is refused; together 7,980 of 8,000 are held while the real cost of all 20 calls is
    14 x 9 + 6 x 7 = 168 paise (about 2% of what is held)."""
    rig.bridge.fault("/wallet/reservations/settle", "connect_error", times=None)
    reader, composer = (
        rig.model(540, ReplyHandler(READ_TOKENS)),
        rig.model(70, ReplyHandler(COMPOSE_TOKENS), "skill_trial_composer@1"),
    )

    def cycle() -> tuple[int, int]:
        read = sum(reader.read_words(rig.rel_s, f"reader:f{n}", "w") == CONTENT for n in range(16))
        composed = sum(composer.read_words(rig.rel_s, f"composer:f{n}", "p") == CONTENT for n in range(8))
        return read, composed

    assert await _thread(cycle) == (14, 6)
    position = await rig.remaining()
    assert position["reservedPaise"] == 14 * 540 + 6 * 70 == 7980
    assert 14 * paise_from_tokens(*READ_TOKENS) + 6 * paise_from_tokens(*COMPOSE_TOKENS) == 168


# ---------------------------------------------------------------------------------------------------------------------------------------
# D3 stuck holds consume availability forever; recovery actors


async def test_d3_a_hold_past_its_expiry_still_counts_and_only_the_read_only_proof_route_looks_at_expires_at(rig: Rig) -> None:
    """D3. PREDICTION: wallet reservation `expires_at` (900 s) releases nothing: a RESERVED hold past it still reduces availability; the lot-expiry job writes EXPIRE only
    for unspent value and leaves the hold.
    INVARIANT: reservation expiry is not proof of non-consumption; every hold reaches a terminal state.
    ACTUAL: CONFIRMED on Postgres. A hold made with a clock two hours back (expires_at 1h45m ago) is still RESERVED, still counts in `balance` and `wallet_available`,
    and blocks a reserve of 19,500 (19,460 would fit; 19,500 is refused TRIAL_CAP_REACHED). reservation_proof (the proof route's reader) reports it as no longer held (expired) while the ledger still counts it.
    `ledger.expire` past the lot end writes an EXPIRE entry for only the unspent 19,460 and leaves the hold RESERVED."""
    relationship = uuid4()
    rig.rel = relationship
    await rig.grant(relationship, hours_ago=3)
    past = datetime.now(timezone.utc) - timedelta(hours=2)
    async with rig.factory() as session, session.begin():
        spend = BE.spend_cap.TrialSpend(session, BE.spend_cap.TranchePolicy(SHARES), now=lambda: past)
        receipt = await spend.reserve(rig.tenant, relationship, "reader:d3", "model.mid", 540, "T4", uuid4())
    async with rig.factory() as session:
        proof = await BE.reservation_proof.reservation_proof(session, rig.tenant, relationship, receipt.reservation_id)
        available_sql = (
            await session.execute(
                text(
                    "SELECT business.wallet_available(:t, (SELECT account_id FROM business.wallet_accounts WHERE tenant_id = :t AND relationship_id = :r), now())"
                ),
                {"t": str(rig.tenant), "r": str(relationship)},
            )
        ).scalar_one()
    assert proof is not None and proof["held"] is False
    assert (await rig.holds()) == [("RESERVED", 540, None)]
    assert await rig.available() == 19460 == int(available_sql)
    big = await _thread(rig.spend.reserve, rig.tenant, rig.rel, "reader:d3big", "model.mid", 19500, "T4")
    assert (big.status, big.reason) == ("REFUSED", "TRIAL_CAP_REACHED")
    async with rig.factory() as session, session.begin():
        ledger = BE.ledger.WalletLedger(session)
        account = await ledger.find_account(rig.tenant, "TRIAL", relationship_id=relationship)
        written = await ledger.expire(account, datetime.now(timezone.utc) + timedelta(days=15))
    assert [entry.expired_paise for entry in written] == [19460]
    assert await rig.holds() == [("RESERVED", 540, None)]


def _python_sources() -> list[Path]:
    return [path for path in sorted(SRC.rglob("*.py")) if not {"proto", "node_modules"} & set(path.parts)]


async def _apply_obligation_table(rig: Rig) -> None:
    """The wc236 init file, minus its role switches (the throwaway database is owned by a superuser)."""
    source = (ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc236-01-wallet-reconciliation-obligations.sql").read_text(
        encoding="utf-8"
    )
    body = "\n".join(line for line in source.splitlines() if not line.startswith("--"))
    for statement in body.split(";"):
        statement = statement.strip()
        if statement and not statement.upper().startswith(("SET LOCAL", "RESET ROLE", "GRANT")):
            async with rig.factory() as session, session.begin():
                await session.execute(text(statement))


async def test_r007_an_expired_hold_becomes_unknown_with_an_obligation_and_is_resolved_by_its_original_reservation(
    rig: Rig,
) -> None:
    """R007. The flag-gated reconciler moves a RESERVED hold past its expiry to UNKNOWN (it still reduces availability) with one obligation keyed by the reservation; a
    settle by the same reservation identity resolves both and is idempotent; the report keeps exposure (held) apart from consumption (settled)."""
    await _apply_obligation_table(rig)
    reservation = await _thread(rig.port.reserve, rig.rel_s, "reader:r007", 540)
    assert not isinstance(reservation, CapReached)
    reservation_id = UUID(reservation.reservation_id)
    later = datetime.now(timezone.utc) + timedelta(hours=2)
    off = BE.hold_reconciliation.WalletHoldReconciler(rig.factory, SimpleNamespace(), lambda: later)
    assert await off.run() == 0 and await rig.holds() == [("RESERVED", 540, None)]
    on = BE.hold_reconciliation.WalletHoldReconciler(
        rig.factory,
        SimpleNamespace(WALLET_HOLD_RECONCILIATION_ENABLED=True, WALLET_HOLD_RECONCILIATION_GRACE_MINUTES=15),
        lambda: later,
    )
    assert (
        await on.run() >= 1 and await on.run() == 0
    )  # the reconciler is global: holds left by earlier tests in the same database are resolved too
    assert await rig.holds() == [("UNKNOWN", 540, None)] and await rig.available() == 19460
    async with rig.factory() as session:
        account = (await BE.ledger.WalletLedger(session).find_account(rig.tenant, "TRIAL", relationship_id=rig.rel)).account_id
    report = await on.exposure_report(rig.tenant, account)
    assert (report["heldUnknownPaise"], report["consumedSettledPaise"], report["openObligations"]) == (
        540,
        0,
        [str(reservation_id)],
    )
    # time alone, however long, neither settles nor releases: the hold stays UNKNOWN and the obligation stays open
    much_later = later + timedelta(days=30)
    forever = BE.hold_reconciliation.WalletHoldReconciler(
        rig.factory,
        SimpleNamespace(WALLET_HOLD_RECONCILIATION_ENABLED=True, WALLET_HOLD_RECONCILIATION_GRACE_MINUTES=1),
        lambda: much_later,
    )
    assert await forever.run() == 0 and await forever.run() == 0
    assert await rig.holds() == [("UNKNOWN", 540, None)]
    assert (await on.exposure_report(rig.tenant, account))["openObligations"] == [str(reservation_id)]
    # evidence of the wrong kind, a nil id or an empty reference is refused before any ledger write
    Evidence = BE.hold_reconciliation.OutcomeEvidence
    for refused in (
        lambda: on.settle(rig.tenant, reservation_id, 9, Evidence("NON_DISPATCH", uuid4(), "x")),
        lambda: on.release(rig.tenant, reservation_id, Evidence("USAGE", uuid4(), "x")),
        lambda: on.settle(rig.tenant, reservation_id, 9, Evidence("USAGE", UUID(int=0), "x")),
        lambda: on.release(rig.tenant, reservation_id, Evidence("NON_DISPATCH", uuid4(), " ")),
    ):
        with pytest.raises(BE.entity_models.WalletError) as error:
            await refused()
        assert error.value.code == "WALLET_OUTCOME_EVIDENCE_REQUIRED"
    assert await rig.holds() == [("UNKNOWN", 540, None)]
    evidence = Evidence("USAGE", uuid4(), "provider-usage:turn-r007")
    assert await on.settle(rig.tenant, reservation_id, 9, evidence) == "SETTLED"
    assert await on.settle(rig.tenant, reservation_id, 9, evidence) == "SETTLED"
    async with rig.factory() as session:
        recorded = (
            await session.execute(
                text(
                    "SELECT resolution, evidence_kind, evidence_id::text FROM business.wallet_reconciliation_obligations WHERE reservation_id = :r"
                ),
                {"r": str(reservation_id)},
            )
        ).one()
    assert tuple(recorded) == ("SETTLED", "USAGE", str(evidence.evidence_id))
    report = await on.exposure_report(rig.tenant, account)
    assert (report["exposurePaise"], report["consumedSettledPaise"], report["openObligations"]) == (0, 9, [])
    assert await rig.available() == 20000 - 9


def test_r007_a_wallet_hold_is_marked_unknown_only_by_the_reconciler_and_nothing_releases_one_on_expiry() -> None:
    """R007. `mark_unknown` is defined by the ledger and called only by the flag-gated WalletHoldReconciler; the only writers of a wallet reservation's state remain the
    ledger's settle/release/mark_unknown; the readers of `expires_at` on wallet_reservations are the proof route (a read), the ledger's own INSERT and the reconciler, which
    moves a due hold to UNKNOWN with an obligation and releases nothing."""
    mentions = sorted(
        {
            str(path.relative_to(ROOT))
            for path in _python_sources()
            for line in path.read_text(encoding="utf-8").splitlines()
            if "mark_unknown" in line
        }
    )
    assert mentions == ["src/billing-engine/wallet/hold_reconciliation.py", "src/billing-engine/wallet/ledger.py"]
    assert not list(SRC.rglob("*.cs")) or not any(
        "mark_unknown" in path.read_text(encoding="utf-8", errors="ignore") for path in SRC.rglob("*.cs")
    )
    updates = sorted(
        {
            str(path.relative_to(ROOT))
            for path in SRC.rglob("*")
            if path.suffix in (".py", ".cs", ".sql")
            and re.search(
                r"(UPDATE\s+(business\.)?wallet_reservations|wallet_reservations\s+SET)",
                path.read_text(encoding="utf-8", errors="ignore"),
            )
        }
    )
    assert updates == ["src/billing-engine/wallet/ledger.py"]
    readers = sorted(
        {
            f"{path.relative_to(ROOT)}:{node.lineno}"
            for path in _python_sources()
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and "wallet_reservations" in node.value
            and "expires_at" in node.value
        }
    )
    assert [reader.split(":")[0] for reader in readers] == [
        "src/billing-engine/trial/reservation_proof.py",
        "src/billing-engine/wallet/hold_reconciliation.py",
        "src/billing-engine/wallet/ledger.py",
    ]
    assert "offering_component_reservations" in (BILLING / "meter" / "reservation_sweeper.py").read_text(encoding="utf-8")
    assert "wallet_reservations" not in (BILLING / "meter" / "reservation_sweeper.py").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------------------------------
# D2 concurrency


async def test_d2_twelve_simultaneous_ledger_reserves_against_one_lot_never_over_reserve(rig: Rig) -> None:
    """D2. PREDICTION: WalletLedger.reserve locks the account row (SELECT ... FOR UPDATE), so simultaneous reserves serialise and the lot is never over-reserved.
    ACTUAL: CONFIRMED on Postgres with 12 concurrent sessions each asking 3,000 of a 20,000 lot: exactly 6 are reserved (18,000), 6 refused WALLET_INSUFFICIENT; available 2,000."""
    async with rig.factory() as session:
        account = await BE.ledger.WalletLedger(session).find_account(rig.tenant, "TRIAL", relationship_id=rig.rel)

    async def one(number: int) -> str:
        async with rig.factory() as session:
            try:
                async with session.begin():
                    await BE.ledger.WalletLedger(session).reserve(
                        account,
                        "model.mid",
                        3000,
                        datetime.now(timezone.utc) + timedelta(hours=1),
                        BE.entity_models.ReservationIdentity(),
                        uuid4(),
                    )
                return "RESERVED"
            except BE.entity_models.WalletError as error:
                return error.code

    outcomes = await asyncio.gather(*(one(number) for number in range(12)))
    assert sorted(outcomes) == ["RESERVED"] * 6 + ["WALLET_INSUFFICIENT"] * 6
    assert await rig.available() == 2000 and sum(reserved for _, reserved, _ in await rig.holds()) == 18000


async def test_d2_thirty_simultaneous_trial_spend_route_reserves_in_t1_never_exceed_the_tranche(rig: Rig) -> None:
    """D2. PREDICTION: the per-relationship advisory lock plus the account lock make the tranche bound (8,000) hold under concurrent route calls.
    ACTUAL: CONFIRMED through the real route with 30 concurrent 540-paise reserves (distinct turns): exactly 14 RESERVED (7,560), 16 REFUSED, none over 8,000."""

    async def one(number: int) -> str:
        turn = f"reader:d2{number}"
        key = str(BE.spend_cap.turn_key(rig.rel, turn))
        body = {"turnId": turn, "componentId": "model.mid", "paise": 540, "tranche": "T1", "ownerEvidenceId": str(uuid4())}
        response = await rig.client.post(
            f"/internal/v1/relationships/{rig.rel}/trial-spend/reserve",
            json=body,
            headers={"Idempotency-Key": key, "X-Correlation-ID": key},
        )
        assert response.status_code == 200, response.text
        return str(response.json()["status"])

    outcomes = await asyncio.gather(*(one(number) for number in range(30)))
    assert (outcomes.count("RESERVED"), outcomes.count("REFUSED")) == (14, 16)
    assert sum(reserved for _, reserved, _ in await rig.holds()) == 7560 <= 8000


# ---------------------------------------------------------------------------------------------------------------------------------------
# D4 spend events are emitted before the caller commits


async def test_d4_a_spend_event_is_logged_before_the_transaction_commits_so_a_rolled_back_reserve_leaves_an_event_and_no_row(
    rig: Rig, caplog: pytest.LogCaptureFixture
) -> None:
    """D4. PREDICTION: WalletLedger.reserve/settle emit the spend event inside the caller's transaction and the ledger never commits; a later rollback leaves a
    `spend_reserved` log line with no reservation. INVARIANT: telemetry must not claim a state the ledger does not hold.
    ACTUAL: CONFIRMED. The reserve is followed by a raised error inside the transaction: the log contains spend_reserved for 540 and the table has zero reservations.
    Source: the emit is at ledger.py:485 and the module states the caller owns commit (ledger.py:6)."""
    caplog.set_level(logging.INFO, logger="waooaw.spend")
    async with rig.factory() as session:
        account = await BE.ledger.WalletLedger(session).find_account(rig.tenant, "TRIAL", relationship_id=rig.rel)
    async with rig.factory() as session:
        with pytest.raises(RuntimeError):
            async with session.begin():
                await BE.ledger.WalletLedger(session).reserve(
                    account,
                    "model.mid",
                    540,
                    datetime.now(timezone.utc) + timedelta(hours=1),
                    BE.entity_models.ReservationIdentity(),
                    uuid4(),
                )
                raise RuntimeError("the commit fails or the work around it raises")
    assert any("spend_reserved" in record.getMessage() and "540" in record.getMessage() for record in caplog.records)
    assert await rig.holds() == [] and await rig.available() == 20000
    source = (BILLING / "wallet" / "ledger.py").read_text(encoding="utf-8")
    assert source.index("spend_events.emit_spend_event(\n            spend_events.SPEND_RESERVED") < source.index(
        "return WalletReservationReceipt("
    )
    assert "commit(" not in source.replace("never commits", "")


# ---------------------------------------------------------------------------------------------------------------------------------------
# D1 pricing: PR trial_measure versus the Business Platform Cost ceiling


PAIRS = [
    (1, 1, 2, 2),
    (400, 60, 4, 4),
    (1000, 100, 6, 6),
    (1500, 100, 7, 7),
    (2000, 150, 10, 10),
    (3000, 200, 13, 13),
    (8192, 2048, 66, 66),
    (0, 100, 3, 3),
    (1000, 0, 3, 3),
]


@pytest.mark.parametrize(("tokens_in", "tokens_out", "pr_paise", "bp_paise"), PAIRS)
def test_r008_pr_and_the_business_platform_price_the_same_tokens_identically_from_one_rate_artifact(
    monkeypatch: pytest.MonkeyPatch, tokens_in: int, tokens_out: int, pr_paise: int, bp_paise: int
) -> None:
    """R008. One pricing basis: the approved artifact rounds each component up (CEIL_COMPONENT_PER_MILLION), in PR as in the Business Platform. The same token pair
    is the same paise (the .NET Wc236DiagSettlementTests holds the same table). A missing rate raises RateUnavailable (asserted below), never an upper-bound charge."""
    for name, value in MODEL_RATES.items():
        monkeypatch.setenv(name, value)
    assert paise_from_tokens(tokens_in, tokens_out) == pr_paise == bp_paise
    assert -(-(tokens_in * 2600) // 1_000_000) + -(-(tokens_out * 21200) // 1_000_000) == bp_paise
    monkeypatch.delenv("TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION")
    with pytest.raises(RateUnavailable):
        paise_from_tokens(tokens_in, tokens_out)

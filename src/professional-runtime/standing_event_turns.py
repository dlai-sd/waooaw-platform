# Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decisions 1, 3, 7, 9, 10, 12 (WC-229)
# Constitutional basis: C-001, C-023, C-041, C-049
"""The runtime side of an autonomous event turn. Business Platform alone starts one (mandate, reservation, claims and admission are its); this module only
validates what it was handed, runs the existing employed loop with a trigger, and reports a conclusion and the reasoning spend. It issues no mandate, no
reservation and no approval, and a repeated dispatch id returns the first outcome."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import threading
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, Literal

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from workload_identity import ServiceAuthError

from intelligence.employed_model_port import ReasoningReservation
from intelligence import standing_fence
from intelligence.reasoning_contract import TRIGGER_KINDS
from relationship_workspace import _problem, authorize_service_request
from routers.conversation_models import OperationalMandateV1

logger = logging.getLogger(__name__)

PURPOSE = "STANDING_EVENT_REASONING"
ROUTE = "/api/v1/internal/relationships/{relationshipId}/standing-event-turns"
CANCEL_ROUTE = "/api/v1/internal/relationships/{relationshipId}/standing-event-turns/{dispatchId}"
STANDING_ACTION_PREFIXES = ("READ_", "RESEARCH_", "PRESENT_", "PROPOSE_", "OBSERVE_")
MAXIMUM_RECORDS = 50
REMEMBERED = 256


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class TriggerRecordV1(StrictModel):
    kind: str
    ref: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{3,63}$")


class ReservationV1(StrictModel):
    id: uuid.UUID
    paise: int = Field(ge=1)
    expires_at: datetime = Field(alias="expiresAt")
    execution_ref: uuid.UUID = Field(alias="executionRef")


class StandingEventTurnRequest(StrictModel):
    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    dispatch_id: uuid.UUID = Field(alias="dispatchId")
    mandate: OperationalMandateV1
    reservation: ReservationV1
    trigger_identity: str = Field(alias="triggerIdentity", pattern=r"^sha256:[0-9a-f]{64}$")
    records: list[TriggerRecordV1] = Field(min_length=1, max_length=MAXIMUM_RECORDS)
    lineage_id: str = Field(alias="lineageId", min_length=1, max_length=100)
    stage: int = Field(ge=0)
    authority_revision: int = Field(alias="authorityRevision", ge=1)


class StandingEventTurnResult(StrictModel):
    schema_version: Literal["1.0"] = Field(default="1.0", alias="schemaVersion")
    dispatch_id: uuid.UUID = Field(alias="dispatchId")
    conclusion: Literal["COMPLETED", "NO_ACTION_REQUIRED", "FAILED"]
    code: str | None = None
    reasoning_spend: dict[str, Any] | None = Field(default=None, alias="reasoningSpend")


def mandate_digest(mandate: OperationalMandateV1) -> str:
    """The digest Business Platform signed, rebuilt the way the conversation route rebuilds it."""
    canonical = json.dumps(
        {
            **mandate.model_dump(by_alias=True, mode="json", exclude={"mandate_digest"}),
            "deadline": mandate.deadline.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def validation_code(request: StandingEventTurnRequest, relationship_id: uuid.UUID, now: datetime) -> str | None:
    """The first reason the dispatch cannot be trusted, or None. Everything here re-checks what Business Platform signed; none of it is new authority."""
    mandate = request.mandate
    if mandate.operational_purpose != PURPOSE:
        return "STANDING_PURPOSE_INVALID"
    if (
        mandate.relationship_id != str(relationship_id)
        or mandate.engagement_mode != "LIVE"
        or mandate.stopped
        or mandate.stop_evidence_ref is not None
        or not hmac.compare_digest(mandate.mandate_digest, mandate_digest(mandate))
    ):
        return "STANDING_MANDATE_INVALID"
    if mandate.idempotency_identity != request.dispatch_id or request.reservation.execution_ref != request.dispatch_id:
        return "STANDING_IDENTITY_MISMATCH"
    if mandate.deadline <= now or request.reservation.expires_at <= now:
        return "STANDING_MANDATE_EXPIRED"
    if f"standing-authority:{relationship_id}:{request.authority_revision}" not in mandate.approval_refs:
        return "STANDING_AUTHORITY_NOT_CITED"
    if any(not action.startswith(STANDING_ACTION_PREFIXES) for action in mandate.permitted_actions):
        return "STANDING_ACTION_NOT_ALLOWED"
    if any(record.kind not in TRIGGER_KINDS for record in request.records):
        return "TRIGGER_KIND_INVALID"
    return None


def conclusion_of(outcome: Any) -> Literal["COMPLETED", "NO_ACTION_REQUIRED"]:
    """NO_ACTION_REQUIRED when the turn proposed nothing, escalated nothing and said nothing; otherwise COMPLETED."""
    result = getattr(outcome, "result", None)
    produced = (
        getattr(result, "proposals", None)
        or getattr(result, "escalations", None)
        or getattr(result, "owner_lines", None)
        or (getattr(outcome, "turn_records", None) and any(record.get("proposed") for record in outcome.turn_records))
    )
    return "COMPLETED" if produced else "NO_ACTION_REQUIRED"


class StandingTurnLedger:
    """Remembers outcomes by dispatch id (bounded) so a replay returns the first outcome, and the dispatches Business Platform has asked to cancel."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._done: OrderedDict[uuid.UUID, tuple[str, StandingEventTurnResult]] = OrderedDict()
        self._running: set[uuid.UUID] = set()
        self._cancelled: set[uuid.UUID] = set()

    def begin(self, dispatch_id: uuid.UUID, digest: str) -> StandingEventTurnResult | str | None:
        with self._lock:
            if dispatch_id in self._done:
                known, result = self._done[dispatch_id]
                return result if known == digest else "STANDING_DISPATCH_CONFLICT"
            if dispatch_id in self._running:
                return "STANDING_TURN_IN_PROGRESS"
            self._running.add(dispatch_id)
            return None

    def finish(self, dispatch_id: uuid.UUID, digest: str, result: StandingEventTurnResult) -> None:
        with self._lock:
            self._running.discard(dispatch_id)
            self._done[dispatch_id] = (digest, result)
            while len(self._done) > REMEMBERED:
                self._done.popitem(last=False)

    def abandon(self, dispatch_id: uuid.UUID) -> None:
        with self._lock:
            self._running.discard(dispatch_id)

    def cancel(self, dispatch_id: uuid.UUID) -> None:
        with self._lock:
            self._cancelled.add(dispatch_id)

    def cancelled(self, dispatch_id: uuid.UUID) -> bool:
        with self._lock:
            return dispatch_id in self._cancelled


router = APIRouter(prefix="/api/v1/internal/relationships", tags=["Internal"])


def _ledger(request: Request) -> StandingTurnLedger:
    ledger: StandingTurnLedger | None = getattr(request.app.state, "standing_turn_ledger", None)
    if ledger is None:
        ledger = StandingTurnLedger()
        request.app.state.standing_turn_ledger = ledger
    return ledger


def _correlation(request: Request) -> str:
    return request.headers.get("X-Correlation-ID", str(uuid.uuid4()))


@router.post("/{relationship_id}/standing-event-turns", response_model=StandingEventTurnResult, response_model_by_alias=True)
async def start_standing_event_turn(
    relationship_id: uuid.UUID, turn: StandingEventTurnRequest, request: Request
) -> StandingEventTurnResult | JSONResponse:
    raw = await request.body()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        await authorize_service_request(
            request,
            ROUTE,
            "startStandingEventTurn",
            relationship_id,
            turn.model_dump(by_alias=True, mode="json"),
            request_digest=digest,
        )
    except ServiceAuthError as exc:
        logger.warning(
            "service_auth decision=deny target=professional-runtime operation=standing-event-turn reason_class=%s", exc.code
        )
        return _problem(exc.code, 401, _correlation(request))
    now = datetime.now(timezone.utc)
    code = validation_code(turn, relationship_id, now)
    if code is not None:
        return _problem(code, 400, _correlation(request))
    ledger = _ledger(request)
    seen = ledger.begin(turn.dispatch_id, digest)
    if isinstance(seen, StandingEventTurnResult):
        return seen
    if isinstance(seen, str):
        return _problem(seen, 409, _correlation(request))
    loop_runtime = getattr(getattr(request.app.state, "trial_planner_hook", None), "employed_loop", None)
    try:
        if loop_runtime is None or not loop_runtime.enabled():
            result = StandingEventTurnResult(dispatchId=turn.dispatch_id, conclusion="FAILED", code="PROFESSIONAL_LOOP_OFF")
        else:
            first = turn.records[0]
            body = SimpleNamespace(operational_mandate=turn.mandate, content=SimpleNamespace(language="en", text=""))
            reservation = ReasoningReservation(
                turn.reservation.id, turn.reservation.paise, turn.reservation.expires_at, turn.reservation.execution_ref
            )

            def fenced_run() -> Any:
                standing_fence.set_fence(lambda: ledger.cancelled(turn.dispatch_id), str(turn.dispatch_id))
                try:
                    return loop_runtime.run(body, reservation, turn.dispatch_id, now, (first.kind, first.ref))
                finally:
                    standing_fence.set_fence(None)

            outcome = await run_in_threadpool(fenced_run)
            spend = getattr(outcome, "reasoning_spend", None)
            if ledger.cancelled(turn.dispatch_id):
                # Revoked while running: the work is not reported as done; only the spend that happened is reported for settlement.
                result = StandingEventTurnResult(
                    dispatchId=turn.dispatch_id, conclusion="FAILED", code="STANDING_AUTHORITY_REVOKED", reasoningSpend=spend
                )
            else:
                result = StandingEventTurnResult(
                    dispatchId=turn.dispatch_id, conclusion=conclusion_of(outcome), reasoningSpend=spend
                )
    except Exception:
        logger.warning("Standing event turn %s failed", str(turn.dispatch_id).replace("\r", "").replace("\n", ""), exc_info=True)
        ledger.abandon(turn.dispatch_id)
        return _problem("STANDING_TURN_FAILED", 503, _correlation(request))
    ledger.finish(turn.dispatch_id, digest, result)
    return result


@router.delete("/{relationship_id}/standing-event-turns/{dispatch_id}", status_code=202)
async def cancel_standing_event_turn(relationship_id: uuid.UUID, dispatch_id: uuid.UUID, request: Request) -> JSONResponse:
    try:
        await authorize_service_request(
            request,
            CANCEL_ROUTE,
            "cancelStandingEventTurn",
            relationship_id,
            None,
            request_digest=hashlib.sha256(b"").hexdigest(),
        )
    except ServiceAuthError as exc:
        return _problem(exc.code, 401, _correlation(request))
    _ledger(request).cancel(dispatch_id)
    return JSONResponse(status_code=202, content={"dispatchId": str(dispatch_id), "state": "CANCEL_REQUESTED"})

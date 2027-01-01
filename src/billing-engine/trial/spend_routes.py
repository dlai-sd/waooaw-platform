# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5, §6.6, §6.9 (WC220-R018)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# Constitutional basis: C-001, C-059, C-063, C-101
"""Private trial-spend routes, over the same mTLS and delegated-context path as the wallet routes.

Reserve holds paise against the relationship's trial lot for one turn and remaining reads what is left; both answer 404 until the
Founder switch TRIAL_SPEND_CAP_ENABLED is on. Settling (the actual cost, which returns the unused part of the hold) and releasing a
hold that was never dispatched use the delivered wallet routes. The tenant is the one the signed context names, never the body.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from config import Settings
from database import get_session_factory
from trial.reservation_proof import reservation_proof
from trial.spend_cap import (
    CAP_REACHED,
    NO_GRANT,
    TRANCHE_NOT_RELEASED,
    TranchePolicy,
    TrialSpend,
    spend_cap_enabled,
    turn_key,
)
from wallet.entity_models import WalletError
from wallet.private_routes import _unauthorized, _verify
from workload_identity import ServiceAuthError

RESERVE_ROUTE = "/internal/v1/relationships/{relationshipId}/trial-spend/reserve"
RESERVE_OPERATION = "wbeReserveTrialSpend"
REMAINING_ROUTE = "/internal/v1/relationships/{relationshipId}/trial-spend/remaining"
REMAINING_OPERATION = "wbeGetTrialSpend"
PROOF_ROUTE = "/internal/v1/relationships/{relationshipId}/trial-spend/proof"
PROOF_OPERATION = "wbeGetTrialSpendProof"
_TRANCHE = Literal["T1", "T2", "T3", "T4"]
_TYPED_REFUSALS = frozenset({CAP_REACHED, TRANCHE_NOT_RELEASED, NO_GRANT})

router = APIRouter(prefix="/internal/v1/relationships", tags=["Trial Spend Private"])


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class TrialSpendReserveRequest(_Strict):
    turn_id: str = Field(alias="turnId", min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._:-]+$")
    component_id: str = Field(alias="componentId", min_length=1, max_length=100)
    paise: int = Field(ge=1, le=100_000_000)
    tranche: _TRANCHE
    owner_evidence_id: uuid.UUID = Field(alias="ownerEvidenceId")


class TrialSpendRemainingRequest(_Strict):
    tranche: _TRANCHE


class TrialSpendProofRequest(_Strict):
    reservation_id: uuid.UUID = Field(alias="reservationId")
    # WC236-R002: a hire's advice-only profiling pass rests on the per-hire SETUP_GRANT account; absent, the trial's (the body a trial sends is unchanged).
    account_class: Literal["SETUP_GRANT"] | None = Field(default=None, alias="accountClass")


def _enabled() -> Settings:
    settings = Settings()
    if not spend_cap_enabled(settings):
        raise HTTPException(status_code=404, detail="WBE_TRIAL_SPEND_DISABLED")
    return settings


def _tenant(request: Request, route: str, operation: str, relationship_id: uuid.UUID, payload: dict, key: str) -> uuid.UUID:
    correlation_id = request.headers.get("X-Correlation-ID", "")
    try:
        uuid.UUID(key)
        context = _verify(
            request,
            route,
            operation,
            payload,
            lambda ctx: (
                ctx.relationship_id == str(relationship_id)
                and bool(ctx.tenant_id)
                and bool(ctx.actor_subject)
                and ctx.correlation_id == correlation_id
                and ctx.idempotency_key == key
            ),
        )
        return uuid.UUID(context.tenant_id)
    except ServiceAuthError as error:
        raise _unauthorized(operation, error) from None
    except ValueError:
        raise HTTPException(status_code=401, detail="WBE_WALLET_UNAUTHORIZED") from None


@router.post("/{relationship_id}/trial-spend/reserve")
async def reserve_trial_spend(
    relationship_id: uuid.UUID,
    body: TrialSpendReserveRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> dict[str, object]:
    settings = _enabled()
    tenant = _tenant(
        request,
        RESERVE_ROUTE,
        RESERVE_OPERATION,
        relationship_id,
        body.model_dump(by_alias=True, mode="json", exclude_none=True),
        idempotency_key,
    )
    if idempotency_key != str(turn_key(relationship_id, body.turn_id)):
        raise HTTPException(status_code=422, detail="WBE_TRIAL_SPEND_KEY_MISMATCH")
    try:
        policy = TranchePolicy.from_settings(settings)
        async with get_session_factory()() as session, session.begin():
            spend = TrialSpend(session, policy)
            try:
                receipt = await spend.reserve(
                    tenant,
                    relationship_id,
                    body.turn_id,
                    body.component_id,
                    body.paise,
                    body.tranche,
                    body.owner_evidence_id,
                )
            except WalletError as error:
                if error.code not in _TYPED_REFUSALS:
                    raise
                # A refusal is a result the planner acts on ("still learning"), not a failure of the route.
                snapshot = None
                try:
                    snapshot = (await spend.snapshot(tenant, relationship_id, body.tranche)).as_payload()
                except WalletError:
                    pass
                return {"status": "REFUSED", "code": error.code, "reservationId": None, "reservedPaise": 0, "spend": snapshot}
            snapshot = (await spend.snapshot(tenant, relationship_id, body.tranche)).as_payload()
    except WalletError as error:
        raise HTTPException(status_code=409, detail={"code": error.code}) from None
    return {
        "status": "RESERVED",
        "code": None,
        "reservationId": str(receipt.reservation_id),
        "reservedPaise": receipt.reserved_paise,
        "replayed": receipt.replayed,
        "spend": snapshot,
    }


@router.post("/{relationship_id}/trial-spend/proof")
async def trial_spend_proof(
    relationship_id: uuid.UUID,
    body: TrialSpendProofRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> dict[str, object]:
    """WC223-R001: whether this reservation really is held on the relationship's own TRIAL account, asked by the Business Platform before it mints
    a trial model pass. The tenant is the one the signed context names; another tenant's or relationship's reservation is a 404."""
    _enabled()
    tenant = _tenant(
        request,
        PROOF_ROUTE,
        PROOF_OPERATION,
        relationship_id,
        body.model_dump(by_alias=True, mode="json", exclude_none=True),
        idempotency_key,
    )
    async with get_session_factory()() as session:
        proof = await reservation_proof(
            session, tenant, relationship_id, body.reservation_id, account_class=body.account_class or "TRIAL"
        )
    if proof is None:
        raise HTTPException(status_code=404, detail={"code": "TRIAL_RESERVATION_NOT_FOUND"})
    return proof


@router.post("/{relationship_id}/trial-spend/remaining")
async def trial_spend_remaining(
    relationship_id: uuid.UUID,
    body: TrialSpendRemainingRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> dict[str, object]:
    settings = _enabled()
    tenant = _tenant(
        request,
        REMAINING_ROUTE,
        REMAINING_OPERATION,
        relationship_id,
        body.model_dump(by_alias=True, mode="json", exclude_none=True),
        idempotency_key,
    )
    try:
        async with get_session_factory()() as session:
            snapshot = await TrialSpend(session, TranchePolicy.from_settings(settings)).snapshot(
                tenant, relationship_id, body.tranche
            )
    except WalletError as error:
        if error.code == NO_GRANT:
            raise HTTPException(status_code=404, detail={"code": error.code}) from None
        raise HTTPException(status_code=409, detail={"code": error.code}) from None
    return snapshot.as_payload()

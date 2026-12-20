# Implements: work-contracts/WC-031-goal005-wbe-trial-promotions.md §WC031-01
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C3-02
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C3-03
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.8 (WC220-R068)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# constitutional_basis: C-059 (Implementation Traceability), C-003 (Ops Auth on internal endpoints)
# Constitutional basis: C-001, C-059, C-063 (WC-223 reservation proof)
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from config import Settings
from trial.acquisition_cost import TrialAcquisitionCost
from trial.daily_ceiling import TrialDailyCeiling
from trial.hire_conversion import days_left, end_hire_enabled, hire_modes_for_trials, india_date, recorded_hire_start
from trial.measured_costs import TrialMeasuredCosts
from trial.package_economics import package_economics
from trial.reservation_proof import reservation_proof
from trial.service import TrialService
from wallet.service import WalletService, _billing_profile_status

router = APIRouter(prefix="/trial", tags=["trial"])


# ---------------------------------------------------------------------------
# Dependency helpers
# ---------------------------------------------------------------------------

def _get_settings() -> Settings:
    return Settings()


def _get_trial_service(
    settings: Settings = Depends(_get_settings),
) -> TrialService:
    from database import get_session_factory
    sf = get_session_factory()
    return TrialService(session_factory=sf, settings=settings)


async def _require_ops_auth(
    x_ops_token: str | None = Header(default=None),
    settings: Settings = Depends(_get_settings),
) -> None:
    if not x_ops_token or x_ops_token != settings.OPS_AUTH_TOKEN:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Valid ops token required"})


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class TrialStartRequest(BaseModel):
    customer_id: uuid.UUID
    agent_type: str
    agent_version: str
    phone_verified: bool
    # Hash of the verified phone subject held by BP; never the number itself.
    identity_subject_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    tenant_id: uuid.UUID | None = None
    relationship_id: uuid.UUID | None = None


class TrialStartResponse(BaseModel):
    trial_id: uuid.UUID
    started_at: datetime
    expires_at: datetime
    free_unit_caps: dict[str, int]
    wallet_bucket_ids: list[uuid.UUID]


class TrialConvertRequest(BaseModel):
    trial_id: uuid.UUID
    payment_reference: str
    bundle_tier: str = "STANDARD"
    # WC-220: the payment provider's confirmation time. Used only while trial_end_hire_enabled is on.
    payment_confirmed_at: datetime | None = None


class TrialConvertResponse(BaseModel):
    new_subscription_id: uuid.UUID
    grandfather_applied: bool
    hire_started_at: datetime | None = None
    hire_started_at_source: str | None = None
    hire_started_on: str | None = None
    trial_converted: bool | None = None
    offer_disclosure: dict | None = None
    replayed: bool | None = None
    confirmation_mode: str | None = None
    provider_time_basis: str | None = None


class TrialExpireRequest(BaseModel):
    trial_id: uuid.UUID


class TrialExpireResponse(BaseModel):
    trial_id: uuid.UUID
    status: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/start", response_model=TrialStartResponse)
async def start_trial(
    body: TrialStartRequest,
    service: TrialService = Depends(_get_trial_service),
) -> TrialStartResponse:
    result = await service.start_trial(
        customer_id=body.customer_id,
        agent_type=body.agent_type,
        agent_version=body.agent_version,
        phone_verified=body.phone_verified,
        identity_subject_hash=body.identity_subject_hash,
        tenant_id=body.tenant_id,
        relationship_id=body.relationship_id,
    )
    return TrialStartResponse(
        trial_id=result.trial_id,
        started_at=result.started_at,
        expires_at=result.expires_at,
        free_unit_caps=result.free_unit_caps,
        wallet_bucket_ids=result.wallet_bucket_ids,
    )


@router.get("/status/{customer_id}")
async def get_trial_status(
    customer_id: uuid.UUID,
    trial_id: uuid.UUID | None = None,
    agent_type: str | None = None,
    agent_version: str | None = None,
    service: TrialService = Depends(_get_trial_service),
    settings: Settings = Depends(_get_settings),
) -> dict:
    if (agent_type is None) != (agent_version is None):
        raise HTTPException(status_code=422, detail={"code": "TRIAL_IDENTITY_INCOMPLETE"})
    status = await service.get_status(customer_id, trial_id, agent_type, agent_version)
    if status is None:
        raise HTTPException(status_code=404, detail={"code": "TRIAL_NOT_FOUND"})
    payload = {
        "trial_id": str(status.trial_id),
        "agent_type": status.agent_type,
        "agent_version": status.agent_version,
        "started_at": status.started_at.isoformat(),
        "expires_at": status.expires_at.isoformat(),
        "status": status.status,
        "units_consumed": status.units_consumed,
        "units_remaining": status.units_remaining,
    }
    if end_hire_enabled(settings):
        # WC-220 R031: the end date and the days left are billing's, so no other component computes a trial date.
        now = datetime.now(tz=timezone.utc)
        payload["ends_at"] = status.expires_at.isoformat()
        payload["ends_on"] = india_date(status.expires_at).isoformat()
        payload["days_left"] = days_left(status.expires_at, now) if status.status == "ACTIVE" else 0
        payload["server_time"] = now.isoformat()
    return payload


@router.post("/convert", dependencies=[Depends(_require_ops_auth)])
async def convert_trial(
    body: TrialConvertRequest,
    service: TrialService = Depends(_get_trial_service),
    settings: Settings = Depends(_get_settings),
) -> TrialConvertResponse:
    if not end_hire_enabled(settings):
        result = await service.convert_to_paid(
            trial_id=body.trial_id,
            payment_reference=body.payment_reference,
            bundle_tier=body.bundle_tier,
        )
        return TrialConvertResponse(
            new_subscription_id=result.new_subscription_id,
            grandfather_applied=result.grandfather_applied,
        )
    # WC-220 R033, R051: activation, conversion and the hire start are one transaction on the payment confirmation time.
    redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        result = await service.convert_to_paid(
            trial_id=body.trial_id,
            payment_reference=body.payment_reference,
            bundle_tier=body.bundle_tier,
            payment_confirmed_at=body.payment_confirmed_at,
            wallet_factory=lambda session: WalletService(db=session, redis_client=redis_client),
        )
    finally:
        await redis_client.aclose()
    return TrialConvertResponse(
        new_subscription_id=result.new_subscription_id,
        grandfather_applied=result.grandfather_applied,
        hire_started_at=result.hire_started_at,
        hire_started_at_source=result.hire_started_at_source,
        hire_started_on=None if result.hire_started_at is None else india_date(result.hire_started_at).isoformat(),
        trial_converted=result.trial_converted,
        offer_disclosure=result.offer_disclosure,
        replayed=result.replayed,
        confirmation_mode=result.confirmation_mode,
        provider_time_basis=result.provider_time_basis,
    )


@router.get("/hire-readiness", dependencies=[Depends(_require_ops_auth)])
async def get_hire_readiness(agent_type: str) -> dict:
    """Whether a hire can activate: the billing profile must be FOUNDER_AUTHORIZED. The hire step is offered only when it is."""
    from database import get_session_factory

    async with get_session_factory()() as session:
        profile = await _billing_profile_status(session, agent_type)
    ready = profile == "FOUNDER_AUTHORIZED"
    return {"agent_type": agent_type, "open": ready, "code": "OPEN" if ready else "BILLING_PROFILE_NOT_AUTHORIZED"}


@router.get("/hire-start/{payment_reference}", dependencies=[Depends(_require_ops_auth)])
async def get_hire_start(payment_reference: str) -> dict:
    from database import get_session_factory

    async with get_session_factory()() as session:
        recorded = await recorded_hire_start(session, payment_reference)
    if recorded is None:
        raise HTTPException(status_code=404, detail={"code": "HIRE_START_NOT_FOUND"})
    return {
        "payment_reference": payment_reference,
        "hire_started_at": recorded.hire_started_at.isoformat(),
        "hire_started_on": india_date(recorded.hire_started_at).isoformat(),
        "hire_started_at_source": recorded.hire_started_at_source,
        "confirmation_mode": recorded.confirmation_mode,
        "provider_time_basis": recorded.provider_time_basis,
        "trial_id": None if recorded.trial_id is None else str(recorded.trial_id),
        "offer_disclosure": recorded.offer,
    }


@router.get("/hire-modes", dependencies=[Depends(_require_ops_auth)])
async def get_hire_modes(started_from: datetime, started_to: datetime) -> dict:
    """The confirmation mode of the hire of each trial that started in the window (WC-220 R065), for the Founder board."""
    from database import get_session_factory

    if started_to <= started_from or started_to - started_from > timedelta(days=93):
        raise HTTPException(status_code=422, detail={"code": "COST_WINDOW_INVALID"})
    async with get_session_factory()() as session:
        hires = await hire_modes_for_trials(session, started_from, started_to)
    return {"startedFrom": started_from.isoformat(), "startedTo": started_to.isoformat(), "hires": hires}


@router.get("/ceiling", dependencies=[Depends(_require_ops_auth)])
async def get_trial_ceiling(ceiling_paise: int, first_slice_paise: int) -> dict:
    """The India-day window of the platform trial spend ceiling (WC-220 R048). The values are the Founder's, passed by the caller."""
    from database import get_session_factory

    if ceiling_paise < 0 or first_slice_paise <= 0:
        raise HTTPException(status_code=422, detail={"code": "CEILING_VALUES_INVALID"})
    async with get_session_factory()() as session:
        usage = await TrialDailyCeiling(session).usage(datetime.now(tz=timezone.utc), ceiling_paise, first_slice_paise)
    return usage.as_payload(first_slice_paise)


@router.get("/acquisition-cost", dependencies=[Depends(_require_ops_auth)])
async def get_trial_acquisition_cost(started_from: datetime, started_to: datetime | None = None) -> dict:
    """trialAcquisitionCost for every trial that started in the window (default: one week), WC-220 R036."""
    from database import get_session_factory

    until = started_to or started_from + timedelta(days=7)
    if until <= started_from or until - started_from > timedelta(days=93):
        raise HTTPException(status_code=422, detail={"code": "COST_WINDOW_INVALID"})
    async with get_session_factory()() as session:
        trials = await TrialAcquisitionCost(session).for_window(started_from, until)
    return {"startedFrom": started_from.isoformat(), "startedTo": until.isoformat(), "trials": trials}


@router.get("/reservation-proof", dependencies=[Depends(_require_ops_auth)])
async def get_reservation_proof(tenant_id: uuid.UUID, relationship_id: uuid.UUID, reservation_id: uuid.UUID) -> dict:
    """Whether a trial spend reservation exists for this tenant and relationship, is still held, and the paise it holds (WC-223 R001).

    404 for a reservation that is not on this relationship's TRIAL account, so nothing is revealed about another tenant's reservations.
    """
    from database import get_session_factory

    async with get_session_factory()() as session:
        proof = await reservation_proof(session, tenant_id, relationship_id, reservation_id)
    if proof is None:
        raise HTTPException(status_code=404, detail={"code": "TRIAL_RESERVATION_NOT_FOUND"})
    return proof


@router.get("/cost-report", dependencies=[Depends(_require_ops_auth)])
async def get_trial_cost_report(settled_from: datetime | None = None, settled_to: datetime | None = None) -> dict:
    """The measured cost report: per component calls, mean, p50 and p90 measured paise, and the proposed rates and tranche shares.

    A proposal the Founder reviews (WC-220 R068); it changes no rate. Without a window it reads every settled trial call to date.
    """
    from database import get_session_factory

    if (settled_from is None) != (settled_to is None) or (
        settled_from is not None and settled_to is not None and (settled_to <= settled_from or settled_to - settled_from > timedelta(days=93))
    ):
        raise HTTPException(status_code=422, detail={"code": "COST_WINDOW_INVALID"})
    async with get_session_factory()() as session:
        return await TrialMeasuredCosts(session).report(settled_from, settled_to)


@router.get("/package-economics", dependencies=[Depends(_require_ops_auth)])
async def get_package_economics(agent_type: str) -> dict:
    """The price excluding GST per month and the Founder-entered delivery cost of the agent's packages, for the trial payback (WC-220 R068)."""
    from database import get_session_factory

    async with get_session_factory()() as session:
        return await package_economics(session, agent_type)


@router.post("/expire", response_model=TrialExpireResponse, dependencies=[Depends(_require_ops_auth)])
async def expire_trial(
    body: TrialExpireRequest,
    service: TrialService = Depends(_get_trial_service),
) -> TrialExpireResponse:
    status = await service.check_expiry(body.trial_id)
    return TrialExpireResponse(trial_id=body.trial_id, status=status)

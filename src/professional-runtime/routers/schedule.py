# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §4 K5, §5.1, §5.2, §8 (ScheduleProposalRoute) (WC216-R033, WC216-R037, WC216-R046)
# Constitutional basis: C-023, C-059, C-063, ADR-046
"""POST /internal/v1/schedule/proposals: a signed workload call that plans one slot. Off (no service composed), the route answers as if it did not exist."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from relationship_workspace import authorize_service_request
from real_work_runtime import RunContext
from scheduler.ports import SlotProposalRefusedError
from scheduler.service import (
    ProposalRequest,
    ScheduleConflictError,
    ScheduleFactsUnavailableError,
    ScheduleProposalService,
    SchedulerNotEnabledError,
)
from scheduler.stop_barrier import RunContextRegistry
from workload_identity import ServiceAuthError

logger = logging.getLogger(__name__)

PROPOSAL_ROUTE = "/internal/v1/schedule/proposals"
PROPOSAL_OPERATION = "proposeSchedule"

router = APIRouter(tags=["Internal"])


class ScheduleProposalBody(BaseModel):
    """Pack K 5.1 with the item it is for. `lockedDigest` and `channelReady` are accepted but never read: the runtime reads the facts itself."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    tenant_id: UUID = Field(alias="tenantId")
    relationship_id: UUID = Field(alias="relationshipId")
    item_id: UUID = Field(alias="itemId")
    item_version: int = Field(alias="itemVersion", ge=1)
    artifact_id: UUID = Field(alias="artifactId")
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    channel: str = Field(pattern=r"^[a-z_]{2,32}$")
    platform_id: str = Field(alias="platformId", min_length=1, max_length=64)
    preferred_at: datetime = Field(alias="preferredAt")
    latest_acceptable_at: datetime | None = Field(default=None, alias="latestAcceptableAt")
    locked_digest: str | None = Field(default=None, alias="lockedDigest", pattern=r"^[0-9a-f]{64}$")
    channel_ready: bool = Field(default=False, alias="channelReady")
    spends_money: bool = Field(default=False, alias="spendsMoney")
    policy: dict[str, str] | None = None
    contract_id: UUID | None = Field(default=None, alias="contractId")
    decision_space_version: int | None = Field(default=None, alias="decisionSpaceVersion", ge=1)
    delegated_actor_id: str | None = Field(default=None, alias="delegatedActorId", min_length=1, max_length=128)

    def run_context(self) -> RunContext | None:
        """The contract the stop fence is asked about at dispatch; only a complete set is kept."""
        if self.contract_id is None or self.decision_space_version is None or self.delegated_actor_id is None:
            return None
        return RunContext(str(self.contract_id), self.tenant_id, self.decision_space_version, self.delegated_actor_id)

    def to_request(self) -> ProposalRequest:
        if self.preferred_at.tzinfo is None or (
            self.latest_acceptable_at is not None and self.latest_acceptable_at.tzinfo is None
        ):
            raise ValueError("times carry a time zone")
        # `lockedDigest` and `channelReady` are still accepted on the wire but never read: Business Platform's own facts decide.
        return ProposalRequest(
            tenant_id=str(self.tenant_id),
            relationship_id=str(self.relationship_id),
            item_id=str(self.item_id),
            item_version=self.item_version,
            artifact_id=str(self.artifact_id),
            artifact_digest=self.digest,
            channel=self.channel,
            platform_id=self.platform_id,
            preferred_at=self.preferred_at,
            latest_acceptable_at=self.latest_acceptable_at,
            spends_money=self.spends_money,
            policy=self.policy,
        )


def _code(status: int, code: str) -> JSONResponse:
    return JSONResponse({"code": code}, status_code=status)


@router.post(PROPOSAL_ROUTE, include_in_schema=False)
async def propose_schedule(request: Request) -> JSONResponse:
    service: ScheduleProposalService | None = getattr(request.app.state, "schedule_proposals", None)
    if service is None:
        return _code(404, "not_enabled")
    try:
        raw: Any = await request.json()
        body = ScheduleProposalBody.model_validate(raw)
        proposal = body.to_request()
    except (ValueError, ValidationError):
        return _code(400, "request_invalid")
    try:
        await authorize_service_request(
            request, PROPOSAL_ROUTE, PROPOSAL_OPERATION, body.relationship_id, raw, expected_tenant_id=str(body.tenant_id)
        )
    except ServiceAuthError as error:
        logger.warning(
            "service_auth decision=deny target=professional-runtime operation=%s reason_class=%s", PROPOSAL_OPERATION, error.code
        )
        return _code(401, error.code)
    run = body.run_context()
    run_contexts: RunContextRegistry | None = getattr(request.app.state, "scheduler_run_contexts", None)
    if run is not None and run_contexts is not None:
        run_contexts.record(body.relationship_id, run)
    try:
        result = await service.propose(proposal)
    except SchedulerNotEnabledError:
        return _code(404, "not_enabled")
    except ScheduleFactsUnavailableError:
        return _code(503, "schedule_facts_unavailable")
    except ScheduleConflictError:
        return _code(409, "schedule_conflict")
    except SlotProposalRefusedError as refused:
        return _code(409, refused.code)
    return JSONResponse(result.to_wire())

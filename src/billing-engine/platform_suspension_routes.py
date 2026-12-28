# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (reporting a suspension the platform caused)
# Constitutional basis: C-034, C-038, C-059, ADR-046
"""Reporting a platform-caused suspension: an operational fact, recorded append-only with who reported it and what it covered.

It uses the existing private workload-identity path (mutually authenticated peer, delegated context bound to the route, operation, method and body digest) and the purpose binding
`reportPlatformSuspension`. Only an authorised platform service identity (effective role SYSTEM) acting for that purpose may report. No human role is given this authority here: the
roles that exist for pricing administration (PRICING_ADMIN) and the Founder are authorised by their own declarations for their own routes, and no declaration authorises them to report
or correct a suspension, so manual reporting and every correction (VOIDED) are GATED: refused until an operational role is authorised for them by the constitutional declarations.
Recording is all this does. A VOIDED event never silently reverses a credit already calculated, communicated or issued: until the governed reconciliation path exists it is not accepted.
The credit calculation (payment.platform_suspension) and the issuing of any credit (counsel-gated, WC230-S07) are separate and untouched here. A repeat of the same report is the same
record (the key is the suspension and the event), so a retry can never create a second suspension period or a second credit obligation."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field

from database import get_session_factory
from payment.platform_suspension import PlatformSuspensionStore
from relationship_workspace import CamelStrictModel, _authorize
from workload_identity import DelegatedContext, ServiceAuthError

logger = logging.getLogger(__name__)

PURPOSE = "reportPlatformSuspension"
REPORTABLE_EVENTS = frozenset({"STARTED", "ENDED"})  # VOIDED is gated: no role is authorised for corrections yet
OPERATION = "reportPlatformSuspension"
SYSTEM_ROLES = frozenset({"SYSTEM"})

router = APIRouter(prefix="/internal/v1/relationships", tags=["Platform Suspension Reporting Private"])


class SuspensionReport(CamelStrictModel):
    schema_version: Literal["1.0"]
    suspension_id: uuid.UUID
    event: Literal["STARTED", "ENDED", "VOIDED"]
    # A correction states why; it is required for VOIDED and only recorded once a role is authorised for corrections.
    correction_reason: str | None = Field(default=None, min_length=1, max_length=200)
    occurred_at: datetime
    evidence_ref: str = Field(min_length=1, max_length=200)
    affected_scope: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9_.:,-]+$")


def authorised_role(context: DelegatedContext, event: str) -> str:
    """The role the caller acts in, when it may make this report; ServiceAuthError otherwise. Only a SYSTEM identity bound to the purpose reports; a correction is gated."""
    role = context.effective_role.strip().upper()
    if context.purpose != PURPOSE or role not in SYSTEM_ROLES or event not in REPORTABLE_EVENTS:
        raise ServiceAuthError("SERVICE_AUTHORIZATION_DENIED")
    return role


@router.post("/{relationship_id}/platform-suspensions")
async def report_platform_suspension(
    relationship_id: uuid.UUID,
    body: SuspensionReport,
    request: Request,
) -> dict[str, object]:
    route = "/internal/v1/relationships/{relationshipId}/platform-suspensions"
    payload = body.model_dump(by_alias=True, mode="json")
    try:
        context = _authorize(request, route, OPERATION, relationship_id, payload, request.headers.get("Idempotency-Key"))
        role = authorised_role(context, body.event)
    except ServiceAuthError as error:
        logger.warning("service_auth decision=deny target=billing-engine operation=%s reason_class=%s", OPERATION, error.code)
        raise HTTPException(status_code=401, detail="WBE_SUSPENSION_UNAUTHORIZED") from None
    if body.event == "VOIDED":  # unreachable while authorised_role refuses it; kept so the gate is explicit if the allowed set is widened without the reconciliation path
        raise HTTPException(status_code=409, detail="WBE_SUSPENSION_CORRECTION_GATED")
    who = {"reported_by": context.actor_subject, "reporter_role": role, "affected_scope": body.affected_scope}
    async with get_session_factory()() as session, session.begin():
        store = PlatformSuspensionStore(session)
        tenant = uuid.UUID(context.tenant_id)
        args = (tenant, relationship_id, body.suspension_id, body.occurred_at, body.evidence_ref)
        recorded = await (
            store.started(*args, **who) if body.event == "STARTED" else store.ended(*args, **who) if body.event == "ENDED" else store.voided(*args, **who)
        )
    return {"schemaVersion": "1.0", "event": body.event, "recorded": recorded}

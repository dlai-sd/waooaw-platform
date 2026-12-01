# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
# Constitutional basis: C-023, C-059, C-063, C-088
"""Private WBE billing-profile routes for a customer's own tenant, over the workload-identity path the tax-document
routes use: mutually authenticated peer certificate plus a delegated context bound to the route, operation, tenant,
the customer (subject reference) and, for the write, the digest of the exact body bytes sent.

The Business Platform names the tenant and the customer from the signed-in session, never from the request body. The
profile is stored under that tenant, and a customer of another tenant can neither read nor overwrite it."""

from __future__ import annotations

import hashlib
import logging
import uuid
from typing import Annotated, Any

from cryptography import x509
from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from database import get_session_factory
from invoicing.profile import BillingProfileError, BillingProfileStore
from workload_identity import (
    PEER_CERTIFICATE_STATE_KEY,
    DelegatedContext,
    ServiceAuthError,
    extract_peer_identity,
)

logger = logging.getLogger(__name__)

ROUTE = "/internal/v1/billing-profile"
GET_OPERATION = "wbeGetBillingProfile"
PUT_OPERATION = "wbePutBillingProfile"

router = APIRouter(prefix=ROUTE, tags=["Billing Profile Private"])


class BillingProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    legal_name: str = Field(alias="legalName", max_length=1000)
    gstin: str | None = Field(default=None, max_length=64)
    address: str | None = Field(default=None, max_length=2000)
    state_code: str = Field(alias="stateCode", max_length=8)


def _verify(request: Request, operation: str, digest: str, predicate: Any) -> DelegatedContext:
    auth = getattr(request.app.state, "relationship_workload_auth", None)
    certificate_der = request.scope.get("state", {}).get(PEER_CERTIFICATE_STATE_KEY)
    authorization = request.headers.get("Authorization", "")
    if auth is None or certificate_der is None or not authorization.startswith("Bearer "):
        raise ServiceAuthError("SERVICE_AUTHENTICATION_FAILED")
    peer_identity = extract_peer_identity(x509.load_der_x509_certificate(certificate_der), auth.trust_domain)
    return auth.verifier.verify(
        authorization.removeprefix("Bearer "),
        peer_identity,
        auth.audience,
        request.method,
        ROUTE,
        operation,
        1,
        digest,
        predicate,
    )


def _unauthorized(operation: str, error: ServiceAuthError) -> HTTPException:
    logger.warning(
        "service_auth decision=deny target=billing-engine operation=%s reason_class=%s", operation, error.code
    )
    return HTTPException(status_code=401, detail="WBE_BILLING_PROFILE_UNAUTHORIZED")


def _bound(request: Request, operation: str, digest: str, tenant_id: uuid.UUID, customer_id: uuid.UUID) -> None:
    correlation_id = request.headers.get("X-Correlation-ID", "")
    try:
        _verify(
            request,
            operation,
            digest,
            lambda context: context.tenant_id == str(tenant_id)
            and context.subject_reference == str(customer_id)
            and bool(context.actor_subject)
            and context.correlation_id == correlation_id,
        )
    except ServiceAuthError as error:
        raise _unauthorized(operation, error) from None


@router.get("")
async def get_billing_profile(
    request: Request,
    tenant_id: Annotated[uuid.UUID, Query(alias="tenantId")],
    customer_id: Annotated[uuid.UUID, Query(alias="customerId")],
) -> dict[str, Any]:
    _bound(request, GET_OPERATION, hashlib.sha256(b"").hexdigest(), tenant_id, customer_id)
    async with get_session_factory()() as session, session.begin():
        profile = await BillingProfileStore(session).get(tenant_id, customer_id)
    return {"schemaVersion": "1.0", "profile": None if profile is None else profile.as_public()}


@router.put("")
async def put_billing_profile(
    request: Request,
    tenant_id: Annotated[uuid.UUID, Query(alias="tenantId")],
    customer_id: Annotated[uuid.UUID, Query(alias="customerId")],
) -> dict[str, Any]:
    raw = await request.body()
    _bound(request, PUT_OPERATION, hashlib.sha256(raw).hexdigest(), tenant_id, customer_id)
    try:
        body = BillingProfileRequest.model_validate_json(raw)
    except ValidationError:
        raise HTTPException(status_code=422, detail={"code": "BILLING_PROFILE_INVALID"}) from None
    try:
        async with get_session_factory()() as session, session.begin():
            profile = await BillingProfileStore(session).put(
                tenant_id,
                customer_id,
                legal_name=body.legal_name,
                gstin=body.gstin,
                address=body.address,
                state_code=body.state_code,
            )
    except BillingProfileError as error:
        raise HTTPException(status_code=409 if error.code == "PROFILE_NOT_OWNED" else 422, detail={"code": error.code}) from None
    return {"schemaVersion": "1.0", "profile": profile.as_public()}

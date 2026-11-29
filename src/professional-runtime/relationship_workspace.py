"""PR-owned WC-034 F4 relationship execution projection and controls."""

# Implements: professional-runtime.openapi.yaml 1.2.0 relationship workspace operations
# constitutional_basis: C-001, C-023, C-026, C-059, C-063, C-083, C-084, C-085

from __future__ import annotations

import hashlib
import json
import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal

from cryptography import x509
from fastapi import APIRouter, FastAPI, Header, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from execution_state_persistence import (
    AsyncpgSqlExecutor,
    ControlRecord,
    ExecutionStateBackend,
    ExecutionStateUnavailableError,
    InMemoryExecutionState,
    PostgresExecutionState,
)

from runtime_workload_credentials import (
    CredentialHolder,
    authenticate_peer,
    credential_holder_from_environment,
    load_directory_snapshot,
    register_holder,
)
from workload_identity import (
    DelegatedContext,
    DelegatedContextVerifier,
    PEER_CERTIFICATE_STATE_KEY,
    ReplayStore,
    ServiceAuthError,
    extract_peer_identity,
)


SCHEMA_VERSION: Literal["1.0"] = "1.0"
ControlStatus = Literal[
    "COMPLETED",
    "PENDING",
    "PARTIAL",
    "UNKNOWN",
    "REJECTED",
    "CONFLICT",
    "BLOCKED",
]
TARGET_NAME = "professional-runtime"
SERVICE_LINK_ROUTE = "/internal/v1/service-link"
SERVICE_LINK_OPERATION = "probeServiceLink"
logger = logging.getLogger(__name__)
DATABASE_URL_ENVIRONMENT = "DATABASE_URL"


def _json(model: BaseModel) -> str:
    return model.model_dump_json(by_alias=True)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ExecutionWorkItem(StrictModel):
    work_item_id: uuid.UUID = Field(alias="workItemId")
    agent_instance_id: uuid.UUID = Field(alias="agentInstanceId")
    skill_id: str = Field(alias="skillId", min_length=1, max_length=100)
    skill_version: str = Field(alias="skillVersion", pattern=r"^\d+\.\d+\.\d+$")
    invocation_id: uuid.UUID = Field(alias="invocationId")
    revision: int = Field(ge=1)
    state: Literal["PENDING", "RUNNING", "PARTIAL", "SUCCEEDED", "FAILED", "STOPPED"]
    effect: str = Field(min_length=1, max_length=500)
    result_ref: str | None = Field(default=None, alias="resultRef", min_length=1, max_length=256)
    updated_at: datetime = Field(alias="updatedAt")


class ExecutionProjection(StrictModel):
    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    relationship_id: uuid.UUID = Field(alias="relationshipId")
    projection_version: str = Field(alias="projectionVersion", min_length=1, max_length=64)
    state: Literal["CURRENT", "STALE", "UNKNOWN", "UNAVAILABLE", "BLOCKED"]
    produced_at: datetime = Field(alias="producedAt")
    next_review_at: datetime | None = Field(default=None, alias="nextReviewAt")
    items: list[ExecutionWorkItem] = Field(default_factory=list)


class PauseWorkPayload(StrictModel):
    control_kind: Literal["PAUSE_WORK"] = Field(alias="controlKind")
    work_item_id: uuid.UUID = Field(alias="workItemId")
    reason: str = Field(min_length=1, max_length=240)


class ResumeWorkPayload(StrictModel):
    control_kind: Literal["RESUME_WORK"] = Field(alias="controlKind")
    work_item_id: uuid.UUID = Field(alias="workItemId")


class ProvideWorkInputPayload(StrictModel):
    control_kind: Literal["PROVIDE_WORK_INPUT"] = Field(alias="controlKind")
    work_item_id: uuid.UUID = Field(alias="workItemId")
    input_text: str = Field(alias="inputText", min_length=1, max_length=2000)


ControlPayload = Annotated[
    PauseWorkPayload | ResumeWorkPayload | ProvideWorkInputPayload,
    Field(discriminator="control_kind"),
]


class ExecutionControlRequest(StrictModel):
    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    expected_projection_version: str = Field(alias="expectedProjectionVersion", min_length=1, max_length=64)
    payload: ControlPayload


class ExecutionControlReceipt(StrictModel):
    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    control_id: uuid.UUID = Field(alias="controlId")
    control_kind: Literal["PAUSE_WORK", "RESUME_WORK", "PROVIDE_WORK_INPUT"] = Field(alias="controlKind")
    status: ControlStatus
    accepted_at: datetime = Field(alias="acceptedAt")
    replayed: bool


class ExecutionControlOutcome(StrictModel):
    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    control_id: uuid.UUID = Field(alias="controlId")
    control_kind: Literal["PAUSE_WORK", "RESUME_WORK", "PROVIDE_WORK_INPUT"] = Field(alias="controlKind")
    status: ControlStatus
    relationship_id: uuid.UUID = Field(alias="relationshipId")
    resolved_at: datetime | None = Field(default=None, alias="resolvedAt")


class RelationshipTrialStartRequest(StrictModel):
    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    agent_instance_id: uuid.UUID = Field(alias="agentInstanceId")
    professional_admission_id: uuid.UUID = Field(alias="professionalAdmissionId")
    professional_type: str = Field(alias="professionalType", min_length=1, max_length=64)
    professional_version: str = Field(alias="professionalVersion", min_length=1, max_length=64)
    trial_id: uuid.UUID = Field(alias="trialId")
    starts_at: datetime = Field(alias="startsAt")
    expires_at: datetime = Field(alias="expiresAt")
    inference_tier: Literal["LOCAL"] = Field(alias="inferenceTier")
    paid_provider_fallback: Literal[False] = Field(alias="paidProviderFallback")
    credential_use_allowed: Literal[False] = Field(alias="credentialUseAllowed")
    external_actions_allowed: Literal[False] = Field(alias="externalActionsAllowed")


class RelationshipTrialStartResult(StrictModel):
    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    relationship_id: uuid.UUID = Field(alias="relationshipId")
    agent_instance_id: uuid.UUID = Field(alias="agentInstanceId")
    professional_admission_id: uuid.UUID = Field(alias="professionalAdmissionId")
    professional_type: str = Field(alias="professionalType")
    professional_version: str = Field(alias="professionalVersion")
    trial_id: uuid.UUID = Field(alias="trialId")
    workflow_state: Literal["TRIAL_DEMONSTRATING"] = Field(alias="workflowState")
    expires_at: datetime = Field(alias="expiresAt")
    replayed: bool


class RelationshipExecutionStore:
    """Owner state with explicit unavailable defaults and replay semantics.

    The state lives in a backend: durable PostgreSQL when the runtime has a database URL, process memory otherwise.
    Every write is committed by the backend before the method returns, so an HTTP answer is never produced from state
    that a restart, a second replica or a deployment could lose. Nothing is cached in the process: a replica that
    held a copy would answer from state another replica has since changed, so every read goes to the backend.
    """

    def __init__(self, backend: ExecutionStateBackend | None = None) -> None:
        self._backend: ExecutionStateBackend = backend if backend is not None else InMemoryExecutionState()

    @property
    def durable(self) -> bool:
        return self._backend.durable

    def projection(self, tenant_id: str, relationship_id: uuid.UUID) -> ExecutionProjection:
        body: str | None = None
        try:
            with self._backend.transaction(tenant_id) as transaction:
                body = transaction.get_projection(relationship_id)
        except ExecutionStateUnavailableError:
            logger.error("execution_state read failed operation=projection; answering unavailable", exc_info=True)
        if body is not None:
            return ExecutionProjection.model_validate_json(body)
        return ExecutionProjection(
            schemaVersion=SCHEMA_VERSION,
            relationshipId=relationship_id,
            projectionVersion="unavailable-1",
            state="UNAVAILABLE",
            producedAt=datetime.now(timezone.utc),
        )

    def set_projection(self, tenant_id: str, projection: ExecutionProjection) -> None:
        with self._backend.transaction(tenant_id, projection.relationship_id) as transaction:
            transaction.put_projection(projection.relationship_id, projection.projection_version, _json(projection))

    def record_work(self, tenant_id: str, relationship_id: uuid.UUID, item: ExecutionWorkItem) -> None:
        with self._backend.transaction(tenant_id, relationship_id) as transaction:
            stored = transaction.get_work_item(relationship_id, item.work_item_id)
            if stored is not None:
                current = ExecutionWorkItem.model_validate_json(stored)
                immutable_binding = (
                    current.agent_instance_id == item.agent_instance_id
                    and current.skill_id == item.skill_id
                    and current.skill_version == item.skill_version
                    and current.invocation_id == item.invocation_id
                )
                if not immutable_binding or item.revision <= current.revision:
                    raise ServiceAuthError("EXECUTION_WORK_REVISION_CONFLICT")
            if not transaction.put_work_item(relationship_id, item.work_item_id, item.revision, _json(item)):
                raise ServiceAuthError("EXECUTION_WORK_REVISION_CONFLICT")
            items = [ExecutionWorkItem.model_validate_json(value) for value in transaction.list_work_items(relationship_id)]
            revision = max(value.revision for value in items)
            projection = ExecutionProjection(
                schemaVersion=SCHEMA_VERSION,
                relationshipId=relationship_id,
                projectionVersion=f"work-{revision}",
                state="CURRENT",
                producedAt=item.updated_at,
                items=sorted(items, key=lambda value: str(value.work_item_id)),
            )
            transaction.put_projection(relationship_id, projection.projection_version, _json(projection))

    def is_current_work_item(
        self,
        tenant_id: str,
        relationship_id: uuid.UUID,
        work_item_id: uuid.UUID,
        revision: int,
        invocation_id: uuid.UUID,
        agent_instance_id: uuid.UUID | str,
        skill_id: str,
        skill_version: str,
    ) -> bool:
        try:
            with self._backend.transaction(tenant_id) as transaction:
                projection_body = transaction.get_projection(relationship_id)
                item_body = transaction.get_work_item(relationship_id, work_item_id)
        except ExecutionStateUnavailableError:
            # Fail closed: work that cannot be proven current must not run.
            logger.error("execution_state read failed operation=work_item_current; refusing", exc_info=True)
            return False
        if projection_body is None or item_body is None:
            return False
        projection = ExecutionProjection.model_validate_json(projection_body)
        item = ExecutionWorkItem.model_validate_json(item_body)
        return bool(
            projection.state == "CURRENT"
            and item.revision == revision
            and item.invocation_id == invocation_id
            and str(item.agent_instance_id) == str(agent_instance_id)
            and item.skill_id == skill_id
            and item.skill_version == skill_version
            and item.state in {"PENDING", "RUNNING", "PARTIAL"}
        )

    def submit(
        self,
        context: DelegatedContext,
        request: ExecutionControlRequest,
        idempotency_key: str,
        request_digest: str,
    ) -> ExecutionControlReceipt:
        relationship_id = uuid.UUID(context.relationship_id)
        with self._backend.transaction(context.tenant_id, relationship_id) as transaction:
            existing_id = transaction.find_control_id(relationship_id, context.actor_subject, context.operation, idempotency_key)
            if existing_id is not None:
                existing = transaction.get_control(existing_id)
                if existing is None:
                    raise ExecutionStateUnavailableError("The idempotency record has no control")
                if existing.request_digest != request_digest:
                    raise ServiceAuthError("EXECUTION_IDEMPOTENCY_CONFLICT")
                return ExecutionControlReceipt.model_validate_json(existing.receipt_json).model_copy(update={"replayed": True})

            projection_body = transaction.get_projection(relationship_id)
            projection = None if projection_body is None else ExecutionProjection.model_validate_json(projection_body)
            status: ControlStatus
            if projection is None or projection.state != "CURRENT":
                status = "BLOCKED"
            elif projection.projection_version != request.expected_projection_version:
                status = "CONFLICT"
            else:
                status = "PENDING"
            control_id = uuid.uuid4()
            accepted_at = datetime.now(timezone.utc)
            receipt = ExecutionControlReceipt(
                schemaVersion=SCHEMA_VERSION,
                controlId=control_id,
                controlKind=request.payload.control_kind,
                status=status,
                acceptedAt=accepted_at,
                replayed=False,
            )
            outcome = ExecutionControlOutcome(
                schemaVersion=SCHEMA_VERSION,
                controlId=control_id,
                controlKind=request.payload.control_kind,
                status=status,
                relationshipId=relationship_id,
                resolvedAt=accepted_at if status in {"BLOCKED", "CONFLICT"} else None,
            )
            transaction.put_control(
                ControlRecord(control_id, relationship_id, request_digest, _json(receipt), _json(outcome)),
                context.actor_subject,
                context.operation,
                idempotency_key,
            )
            return receipt

    def outcome(self, context: DelegatedContext, control_id: uuid.UUID) -> ExecutionControlOutcome | None:
        with self._backend.transaction(context.tenant_id) as transaction:
            control = transaction.get_control(control_id)
        if control is None or control.relationship_id != uuid.UUID(context.relationship_id):
            return None
        return ExecutionControlOutcome.model_validate_json(control.outcome_json)

    def start_trial(
        self,
        context: DelegatedContext,
        relationship_id: uuid.UUID,
        trial: RelationshipTrialStartRequest,
    ) -> RelationshipTrialStartResult:
        if trial.expires_at - trial.starts_at != timedelta(days=14):
            raise ServiceAuthError("TRIAL_DURATION_INVALID")
        with self._backend.transaction(context.tenant_id, relationship_id) as transaction:
            stored = transaction.get_trial(relationship_id)
            if stored is not None:
                existing = RelationshipTrialStartResult.model_validate_json(stored)
                if (
                    existing.trial_id != trial.trial_id
                    or existing.expires_at != trial.expires_at
                    or existing.agent_instance_id != trial.agent_instance_id
                    or existing.professional_admission_id != trial.professional_admission_id
                    or existing.professional_type != trial.professional_type
                    or existing.professional_version != trial.professional_version
                ):
                    raise ServiceAuthError("TRIAL_BINDING_CONFLICT")
                return existing.model_copy(update={"replayed": True})
            result = RelationshipTrialStartResult(
                schemaVersion=SCHEMA_VERSION,
                relationshipId=relationship_id,
                agentInstanceId=trial.agent_instance_id,
                professionalAdmissionId=trial.professional_admission_id,
                professionalType=trial.professional_type,
                professionalVersion=trial.professional_version,
                trialId=trial.trial_id,
                workflowState="TRIAL_DEMONSTRATING",
                expiresAt=trial.expires_at,
                replayed=False,
            )
            projection = ExecutionProjection(
                schemaVersion=SCHEMA_VERSION,
                relationshipId=relationship_id,
                projectionVersion=f"trial-{trial.trial_id}",
                state="CURRENT",
                producedAt=datetime.now(timezone.utc),
                nextReviewAt=trial.expires_at,
            )
            transaction.put_trial(relationship_id, trial.trial_id, _json(result))
            transaction.put_projection(relationship_id, projection.projection_version, _json(projection))
            return result


class WorkloadAuth:
    def __init__(
        self,
        verifier: DelegatedContextVerifier,
        trust_domain: str,
        audience: str | None,
        holder: CredentialHolder | None = None,
    ) -> None:
        self.verifier = verifier
        self.trust_domain = trust_domain
        self.holder = holder
        self._audience = audience

    @property
    def audience(self) -> str:
        audience = self._audience or (self.holder.audience() if self.holder is not None else None)
        if audience is None:
            raise ServiceAuthError("SERVICE_IDENTITY_UNAVAILABLE")
        return audience

    def authenticate_peer(self, certificate: x509.Certificate) -> str:
        if self.holder is not None and self.holder.enforced:
            return authenticate_peer(self.holder, certificate)
        return extract_peer_identity(certificate, self.trust_domain)

    @classmethod
    def from_holder(cls, holder: CredentialHolder) -> WorkloadAuth:
        verifier = DelegatedContextVerifier(holder.grants, holder.delegation_keys, ReplayStore(), anchors=holder.anchors)
        audience = None if holder.enforced else holder.audience()
        return cls(verifier, holder.trust_domain, audience, holder)

    @classmethod
    def from_credentials(cls, credentials: Path) -> WorkloadAuth:
        return cls.from_holder(CredentialHolder.static(load_directory_snapshot(credentials, TARGET_NAME)))


def _canonical_digest(value: object | None) -> str:
    payload = b"" if value is None else json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _problem(code: str, status: int, correlation_id: str) -> JSONResponse:
    try:
        normalized_correlation_id = str(uuid.UUID(correlation_id))
    except ValueError:
        normalized_correlation_id = str(uuid.uuid4())
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        content={
            "type": f"https://waooaw.com/problems/{code.lower().replace('_', '-')}",
            "title": "The requested execution operation could not be completed",
            "status": status,
            "code": code,
            "correlationId": normalized_correlation_id,
        },
    )


def _state_unavailable(request: Request, operation: str, error: BaseException) -> JSONResponse:
    logger.error("execution_state unavailable operation=%s; nothing was accepted", operation, exc_info=error)
    response = _problem("EXECUTION_STATE_UNAVAILABLE", 503, request.headers.get("X-Correlation-ID", str(uuid.uuid4())))
    response.headers["Retry-After"] = "5"
    return response


async def authorize_service_request(
    request: Request,
    route: str,
    operation: str,
    relationship_id: uuid.UUID | None,
    body: object | None = None,
    idempotency_key: str | None = None,
    expected_tenant_id: str | None = None,
    request_digest: str | None = None,
) -> DelegatedContext:
    correlation_id = request.headers.get("X-Correlation-ID", "00000000-0000-0000-0000-000000000000")
    auth: WorkloadAuth | None = getattr(request.app.state, "relationship_workload_auth", None)
    certificate_der = request.scope.get("state", {}).get(PEER_CERTIFICATE_STATE_KEY)
    authorization = request.headers.get("Authorization", "")
    if auth is None or certificate_der is None or not authorization.startswith("Bearer "):
        raise ServiceAuthError("SERVICE_AUTHENTICATION_FAILED")
    certificate = x509.load_der_x509_certificate(certificate_der)
    peer_identity = auth.authenticate_peer(certificate)
    digest = request_digest if request_digest is not None else _canonical_digest(body)
    context = auth.verifier.verify(
        authorization.removeprefix("Bearer "),
        peer_identity,
        auth.audience,
        request.method,
        route,
        operation,
        1,
        digest,
        lambda context: (
            bool(context.relationship_id)
            and (relationship_id is None or context.relationship_id == str(relationship_id))
            and bool(context.tenant_id)
            and (expected_tenant_id is None or context.tenant_id == expected_tenant_id)
            and bool(context.actor_subject)
            and context.correlation_id == correlation_id
            and (idempotency_key is None or context.idempotency_key == idempotency_key)
        ),
    )
    logger.info("service_auth decision=allow target=professional-runtime operation=%s policy_version=1.0", operation)
    return context


async def authorize_paas_session_start(
    request: Request,
    relationship_id: uuid.UUID,
    body: object,
    tenant_id: str,
) -> DelegatedContext:
    return await authorize_service_request(
        request,
        "/api/v1/paas/sessions",
        "startPAASSession",
        relationship_id,
        body,
        expected_tenant_id=tenant_id,
    )


router = APIRouter(prefix="/api/v1/internal/relationships", tags=["Internal"])


@router.get("/{relationship_id}/workspace-execution", response_model=ExecutionProjection, response_model_by_alias=True)
async def get_relationship_execution_projection(
    relationship_id: uuid.UUID,
    request: Request,
) -> ExecutionProjection | JSONResponse:
    try:
        context = await authorize_service_request(
            request,
            "/api/v1/internal/relationships/{relationshipId}/workspace-execution",
            "getRelationshipExecutionProjection",
            relationship_id,
        )
    except ServiceAuthError as exc:
        logger.warning("service_auth decision=deny target=professional-runtime operation=projection reason_class=%s", exc.code)
        return _problem(exc.code, 401, request.headers.get("X-Correlation-ID", str(uuid.uuid4())))
    store: RelationshipExecutionStore = request.app.state.relationship_execution_store
    return await run_in_threadpool(store.projection, context.tenant_id, relationship_id)


@router.post(
    "/{relationship_id}/evaluation-trial",
    response_model=RelationshipTrialStartResult,
    response_model_by_alias=True,
)
async def start_relationship_trial(
    relationship_id: uuid.UUID,
    trial: RelationshipTrialStartRequest,
    request: Request,
) -> RelationshipTrialStartResult | JSONResponse:
    body = trial.model_dump(by_alias=True, mode="json")
    try:
        # The Business Platform signs the SHA-256 of the exact bytes it sends. Re-serialising the parsed model changes
        # the timestamp text (+00:00 becomes Z), so a digest of the model never matches and no Trial could verify.
        context = await authorize_service_request(
            request,
            "/api/v1/internal/relationships/{relationshipId}/evaluation-trial",
            "startRelationshipTrial",
            relationship_id,
            body,
            request_digest=hashlib.sha256(await request.body()).hexdigest(),
        )
        store: RelationshipExecutionStore = request.app.state.relationship_execution_store
        return await run_in_threadpool(store.start_trial, context, relationship_id, trial)
    except ServiceAuthError as exc:
        logger.warning("service_auth decision=deny target=professional-runtime operation=trial reason_class=%s", exc.code)
        status = 409 if exc.code == "TRIAL_BINDING_CONFLICT" else 422 if exc.code == "TRIAL_DURATION_INVALID" else 401
        return _problem(exc.code, status, request.headers.get("X-Correlation-ID", str(uuid.uuid4())))
    except ExecutionStateUnavailableError as exc:
        return _state_unavailable(request, "trial", exc)


@router.post("/{relationship_id}/workspace-controls", response_model=ExecutionControlReceipt, response_model_by_alias=True)
async def submit_relationship_execution_control(
    relationship_id: uuid.UUID,
    control: ExecutionControlRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
) -> ExecutionControlReceipt | JSONResponse:
    body = control.model_dump(by_alias=True, mode="json")
    try:
        context = await authorize_service_request(
            request,
            "/api/v1/internal/relationships/{relationshipId}/workspace-controls",
            "submitRelationshipExecutionControl",
            relationship_id,
            body,
            idempotency_key,
        )
        store: RelationshipExecutionStore = request.app.state.relationship_execution_store
        return await run_in_threadpool(store.submit, context, control, idempotency_key, _canonical_digest(body))
    except ServiceAuthError as exc:
        logger.warning("service_auth decision=deny target=professional-runtime operation=control reason_class=%s", exc.code)
        status = 409 if exc.code == "EXECUTION_IDEMPOTENCY_CONFLICT" else 401
        return _problem(exc.code, status, request.headers.get("X-Correlation-ID", str(uuid.uuid4())))
    except ExecutionStateUnavailableError as exc:
        return _state_unavailable(request, "control", exc)


@router.get(
    "/{relationship_id}/workspace-controls/{control_id}",
    response_model=ExecutionControlOutcome,
    response_model_by_alias=True,
)
async def get_relationship_execution_control(
    relationship_id: uuid.UUID,
    control_id: uuid.UUID,
    request: Request,
) -> ExecutionControlOutcome | JSONResponse:
    try:
        context = await authorize_service_request(
            request,
            "/api/v1/internal/relationships/{relationshipId}/workspace-controls/{controlId}",
            "getRelationshipExecutionControl",
            relationship_id,
        )
    except ServiceAuthError as exc:
        logger.warning(
            "service_auth decision=deny target=professional-runtime operation=reconciliation reason_class=%s", exc.code
        )
        return _problem(exc.code, 401, request.headers.get("X-Correlation-ID", str(uuid.uuid4())))
    store: RelationshipExecutionStore = request.app.state.relationship_execution_store
    try:
        outcome = await run_in_threadpool(store.outcome, context, control_id)
    except ExecutionStateUnavailableError as exc:
        return _state_unavailable(request, "reconciliation", exc)
    if outcome is None:
        return _problem("EXECUTION_NOT_ACCESSIBLE", 404, request.headers.get("X-Correlation-ID", str(uuid.uuid4())))
    return outcome


service_link_router = APIRouter(tags=["Internal"])


@service_link_router.get("/internal/v1/service-link", include_in_schema=False)
async def probe_service_link(request: Request) -> JSONResponse:
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    auth: WorkloadAuth | None = getattr(request.app.state, "relationship_workload_auth", None)
    certificate_der = request.scope.get("state", {}).get(PEER_CERTIFICATE_STATE_KEY)
    try:
        if auth is None or certificate_der is None:
            raise ServiceAuthError("SERVICE_AUTHENTICATION_FAILED")
        peer_identity = auth.authenticate_peer(x509.load_der_x509_certificate(certificate_der))
        auth.verifier.authorize_peer(peer_identity, auth.audience, "GET", SERVICE_LINK_ROUTE, SERVICE_LINK_OPERATION, 1)
    except ServiceAuthError as exc:
        logger.warning(
            "service_auth decision=deny target=professional-runtime operation=%s reason_class=%s",
            SERVICE_LINK_OPERATION,
            exc.code,
        )
        return _problem(exc.code, 503 if exc.code == "SERVICE_IDENTITY_UNAVAILABLE" else 401, correlation_id)
    logger.info("service_auth decision=allow target=professional-runtime operation=%s policy_version=1.0", SERVICE_LINK_OPERATION)
    holder = auth.holder
    snapshot = None if holder is None else holder.current()
    return JSONResponse(
        {
            "status": "ok",
            "peer_identity_uri": peer_identity,
            "bundle_version": 0 if snapshot is None else snapshot.bundle_version,
            "remaining_seconds": 0 if holder is None else holder.remaining_seconds(),
        }
    )


def build_execution_state_backend(database_url: str | None) -> ExecutionStateBackend:
    """Durable PostgreSQL state when the runtime has a database URL; volatile process memory otherwise."""
    if database_url:
        return PostgresExecutionState(AsyncpgSqlExecutor(database_url))
    logger.warning(
        "volatile execution state: %s is not set, so accepted Trials, stop controls, work items and idempotency "
        "records are kept in process memory and are lost on restart, scale-out or deployment",
        DATABASE_URL_ENVIRONMENT,
    )
    return InMemoryExecutionState()


def configure_relationship_workspace(application: FastAPI) -> None:
    application.state.relationship_execution_store = RelationshipExecutionStore(
        build_execution_state_backend(os.getenv(DATABASE_URL_ENVIRONMENT))
    )
    holder = credential_holder_from_environment()
    register_holder(holder)
    application.state.workload_credentials = holder
    application.state.relationship_workload_auth = None if holder is None else WorkloadAuth.from_holder(holder)

"""Business Platform to domain adapter channel authorization (peer certificate plus signed delegated context)."""

# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.2, A.3 and A.4; ADR-046 sections 3.2, 3.3 and 5.1
# Constitutional basis: C-002, C-003, C-005, C-023, C-059, C-063, C-065

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID

from cryptography import x509
from fastapi import Request
from fastapi.responses import JSONResponse

from .runtime_workload_credentials import CredentialHolder, authenticate_peer
from .workload_identity import (
    PEER_CERTIFICATE_STATE_KEY,
    DelegatedContext,
    DelegatedContextVerifier,
    ReplayStore,
    ServiceAuthError,
    extract_peer_identity,
)

LOGGER = logging.getLogger(__name__)

TARGET_NAME = "domain-adapter-dma"
CONTRACT_MAJOR = 1
SERVICE_LINK_ROUTE = "/internal/v1/service-link"
SERVICE_LINK_OPERATION = "probeServiceLink"
_OPERATIONS: dict[tuple[str, str], str] = {
    ("GET", "/internal/v1/employment-interface/manifest"): "getEmploymentInterfaceManifest",
    ("GET", "/internal/v1/relationships/{relationshipId}/employment/induction-requirements"): "getInductionRequirementSet",
    ("POST", "/internal/v1/relationships/{relationshipId}/employment/plan-validation"): "validatePlanCandidate",
    (
        "POST",
        "/internal/v1/relationships/{relationshipId}/employment/material-change-classification",
    ): "classifyMaterialChange",
    ("POST", "/internal/v1/relationships/{relationshipId}/employment/dependency-isolation"): "evaluateDependencyIsolation",
    (
        "GET",
        "/internal/v1/relationships/{relationshipId}/employment/performance-assessments/{reviewPeriodRef}",
    ): "getPerformanceAssessment",
    ("GET", SERVICE_LINK_ROUTE): SERVICE_LINK_OPERATION,
}
_PARAMETER = re.compile(r"\{(\w+)\}")


def _camel(name: str) -> str:
    head, *tail = name.split("_")
    return head + "".join(part.title() for part in tail)


def registry_route(request: Request) -> str:
    """The route template as the workload registry names it, taken from the matched route and never from the raw path."""
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if not isinstance(path, str):
        raise ServiceAuthError("SERVICE_AUTHORIZATION_DENIED")
    return _PARAMETER.sub(lambda match: "{" + _camel(match.group(1)) + "}", path)


def _same_identifier(left: str, right: str) -> bool:
    try:
        return UUID(left) == UUID(right)
    except ValueError:
        return False


def problem_response(error: ServiceAuthError, correlation_id: str) -> JSONResponse:
    """Stable class and correlation id only; no detail about which check failed beyond the closed code."""
    try:
        normalized = str(UUID(correlation_id))
    except ValueError:
        normalized = "00000000-0000-0000-0000-000000000000"
    status = 503 if error.code == "SERVICE_IDENTITY_UNAVAILABLE" else 401
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        content={
            "type": f"https://waooaw.com/problems/{error.code.lower().replace('_', '-')}",
            "title": "The service request could not be authorized",
            "status": status,
            "code": error.code,
            "correlationId": normalized,
        },
    )


class EmploymentChannelAuthorizer:
    """Authorizes one request on the private listener before any protected lookup."""

    def __init__(
        self,
        holder: CredentialHolder,
        replay_store: ReplayStore | None = None,
        now: Callable[[], int] | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._holder = holder
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._verifier = DelegatedContextVerifier(
            holder.grants,
            holder.delegation_keys,
            replay_store or ReplayStore(),
            now=now,
            anchors=holder.anchors,
        )

    def _peer_identity(self, request: Request) -> str:
        certificate_der = request.scope.get("state", {}).get(PEER_CERTIFICATE_STATE_KEY)
        if certificate_der is None:
            raise ServiceAuthError("SERVICE_AUTHENTICATION_FAILED")
        try:
            certificate = x509.load_der_x509_certificate(certificate_der)
        except ValueError as exc:
            raise ServiceAuthError("SERVICE_AUTHENTICATION_FAILED") from exc
        if self._holder.enforced:
            return authenticate_peer(self._holder, certificate, self._clock())
        return extract_peer_identity(certificate, self._holder.trust_domain, now=self._clock())

    def _audience(self) -> str:
        audience = self._holder.audience()
        if audience is None:
            raise ServiceAuthError("SERVICE_IDENTITY_UNAVAILABLE")
        return audience

    def _operation(self, request: Request) -> tuple[str, str]:
        route = registry_route(request)
        operation = _OPERATIONS.get((request.method.upper(), route))
        if operation is None:
            raise ServiceAuthError("SERVICE_AUTHORIZATION_DENIED")
        return route, operation

    async def __call__(self, request: Request) -> None:
        route, operation = self._operation(request)
        peer_identity = self._peer_identity(request)
        authorization = request.headers.get("Authorization", "")
        if not authorization.startswith("Bearer "):
            raise ServiceAuthError("SERVICE_AUTHENTICATION_FAILED")
        digest = hashlib.sha256(await request.body()).hexdigest()
        correlation_id = request.headers.get("X-Correlation-ID", "")
        path_relationship = request.path_params.get("relationship_id")
        manifest_version = request.query_params.get("manifestVersion")
        idempotency_key = request.headers.get("Idempotency-Key")

        def rebind(context: DelegatedContext) -> bool:
            return (
                bool(context.relationship_id)
                and (path_relationship is None or _same_identifier(context.relationship_id, str(path_relationship)))
                and bool(context.tenant_id)
                and bool(context.actor_subject)
                and context.correlation_id == correlation_id
                and (idempotency_key is None or context.idempotency_key == idempotency_key)
                and (
                    operation != "getEmploymentInterfaceManifest" or context.expected_versions.get("manifest") == manifest_version
                )
            )

        context = self._verifier.verify(
            authorization.removeprefix("Bearer "),
            peer_identity,
            self._audience(),
            request.method,
            route,
            operation,
            CONTRACT_MAJOR,
            digest,
            rebind,
        )
        request.state.delegated_context = context
        LOGGER.info("service_auth decision=allow target=%s operation=%s policy_version=1.0", TARGET_NAME, operation)

    async def probe(self, request: Request) -> JSONResponse:
        """Answer the Business Platform link probe: the peer is authenticated and holds the probe grant."""
        route, operation = self._operation(request)
        peer_identity = self._peer_identity(request)
        self._verifier.authorize_peer(peer_identity, self._audience(), "GET", route, operation, CONTRACT_MAJOR)
        LOGGER.info("service_auth decision=allow target=%s operation=%s policy_version=1.0", TARGET_NAME, operation)
        snapshot = self._holder.current()
        return JSONResponse(
            {
                "status": "ok",
                "peer_identity_uri": peer_identity,
                "bundle_version": 0 if snapshot is None else snapshot.bundle_version,
                "remaining_seconds": self._holder.remaining_seconds(),
            }
        )

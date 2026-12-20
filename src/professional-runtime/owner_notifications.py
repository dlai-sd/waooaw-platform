"""PR side of owner notifications: declare what happened to Business Platform, which classifies it; never a class or channel."""

# Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §6, §8 (WC213-R058)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Constitutional basis: C-023, C-049, C-059, C-063, ADR-046
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

import httpx

from holder_client_support import SigningIdentity, verify_peer
from runtime_workload_credentials import CredentialError
from workload_identity import DelegatedContext, DelegationPrivateKey, sign_delegated_context

ALERT_ROUTE = "/internal/v1/alerts/declare"
ALERT_OPERATION = "declareAlert"
ALERT_PURPOSE = "ALERT_DECLARE"
ACTOR_SOURCE = "PR_RUNTIME"
SOURCE = "AGENT_DECLARED"

# The declarable signals and the category Business Platform's policy table fixes for each. The class is never carried.
EXECUTION_SLIPPED = "EXECUTION_SLIPPED"
CONNECTION_ACTION = "CONNECTION_ACTION"
APPROVALS_WAITING = "APPROVALS_WAITING"
SAFETY_CONCERN = "SAFETY_CONCERN"
WEEKLY_NOTE = "WEEKLY_NOTE"
NUDGE = "NUDGE"
SIGNAL_CATEGORIES: Mapping[str, str] = {
    APPROVALS_WAITING: "APPROVALS",
    SAFETY_CONCERN: "SAFETY",
    EXECUTION_SLIPPED: "EXECUTION",
    CONNECTION_ACTION: "CONNECTION",
    WEEKLY_NOTE: "WEEKLY_NOTE",
    NUDGE: "NUDGE",
}
SEVERITIES = frozenset({"INFO", "LOW", "WARNING", "MEDIUM", "HIGH", "CRITICAL"})
_TITLE_LIMIT = 60


def canonical_numbers(value: Any) -> Any:
    """An integral float becomes an integer, as Business Platform's canonical form writes it (1.0 is 1), so both sides hash the same bytes."""
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return int(value)
    if isinstance(value, dict):
        return {key: canonical_numbers(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [canonical_numbers(item) for item in value]
    return value


class BusinessPlatformCallError(Exception):
    """Business Platform refused the call or could not be reached. The code is BP's closed code when it gave one."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class AlertDeclarationError(BusinessPlatformCallError):
    """The declaration was never well formed, or its response was not the policy's answer."""


@dataclass(frozen=True)
class DeclarationResult:
    """The policy's answer. Nothing here was chosen by the producer."""

    alert_id: str | None
    alert_class: str
    channels: tuple[str, ...]
    whatsapp_decision: str
    deduplicated: bool


class BusinessPlatformTransport(Protocol):  # pragma: no cover
    async def post(self, payload: dict[str, Any], key: str) -> dict[str, Any]: ...


class SignedBusinessPlatformPost:
    """Signed PR-to-BP call (ADR-046): mTLS, a route grant, and an envelope bound to the digest of the exact body."""

    def __init__(
        self,
        *,
        base_url: str,
        client: httpx.AsyncClient,
        route: str,
        operation: str,
        purpose: str,
        issuer_uri: str | None = None,
        key_id: str | None = None,
        audience: str | None = None,
        private_key: DelegationPrivateKey | None = None,
        identity: Callable[[], SigningIdentity] | None = None,
    ) -> None:
        """Either the fixed identity (a credentials folder) or `identity`, read at every call so a rotated Key Vault snapshot is used at once."""
        self._base_url = base_url.rstrip("/")
        self._client = client
        self._identity: Callable[[], SigningIdentity]
        if identity is not None:
            self._identity = identity
        elif issuer_uri is None or key_id is None or audience is None or private_key is None:
            raise ValueError("a signed post needs a fixed identity or an identity source")
        else:
            fixed = SigningIdentity(issuer_uri, key_id, audience, private_key)
            self._identity = lambda: fixed
        self._route = route
        self._operation = operation
        self._purpose = purpose

    async def post(
        self, payload: dict[str, Any], key: str, *, tenant_id: str | None = None, relationship_id: str | None = None
    ) -> dict[str, Any]:
        """The scope of the signed envelope is the body's own tenant and relationship, or the explicit pair for a route whose closed body carries neither."""
        # Same canonical form BP hashes: sorted keys, compact, and text that is not escaped to ASCII.
        canonical = json.dumps(
            canonical_numbers(payload), separators=(",", ":"), sort_keys=True, allow_nan=False, ensure_ascii=False
        ).encode("utf-8")
        try:
            identity = self._identity()
        except CredentialError as error:
            raise BusinessPlatformCallError("workload_credential_unavailable") from error
        now = int(time.time())
        context = DelegatedContext(
            schema_version="1.0",
            key_id=identity.key_id,
            issuer_uri=identity.issuer_uri,
            target_audience=identity.audience,
            method="POST",
            route=self._route,
            operation=self._operation,
            contract_major=1,
            actor_subject="professional-runtime",
            actor_source=ACTOR_SOURCE,
            effective_role="PROFESSIONAL_RUNTIME",
            tenant_id=str(tenant_id if tenant_id is not None else payload["tenantId"]),
            relationship_id=str(relationship_id if relationship_id is not None else payload["relationshipId"]),
            purpose=self._purpose,
            subject_reference=key,
            request_digest=hashlib.sha256(canonical).hexdigest(),
            command_id=key,
            idempotency_key=key,
            expected_versions={},
            # Two seconds back: the receiving container's clock may trail by a moment and refuses an envelope issued in its future.
            issued_at=now - 2,
            not_before=now - 2,
            expires_at=now + 58,
            envelope_id=str(uuid4()),
            correlation_id=key,
        )
        try:
            response = await self._client.post(
                f"{self._base_url}{self._route}",
                content=canonical,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {sign_delegated_context(context, identity.private_key)}",
                    "Idempotency-Key": key,
                    "X-Correlation-Id": key,
                },
            )
        except httpx.HTTPError as error:
            raise BusinessPlatformCallError("business_platform_unreachable") from error
        try:
            verify_peer(response, identity.peer_uri)
        except ValueError as error:
            raise BusinessPlatformCallError("business_platform_peer_mismatch") from error
        body = _json_object(response)
        if response.status_code >= 400:
            code = body.get("code")
            raise BusinessPlatformCallError(
                code if isinstance(code, str) else f"business_platform_refused_{response.status_code}"
            )
        return body


def alert_transport(
    *,
    base_url: str,
    client: httpx.AsyncClient,
    issuer_uri: str,
    key_id: str,
    audience: str,
    private_key: DelegationPrivateKey,
) -> SignedBusinessPlatformPost:
    """The signed route a declaration travels on; the route grant for it is in the workload registry."""
    return SignedBusinessPlatformPost(
        base_url=base_url,
        client=client,
        issuer_uri=issuer_uri,
        key_id=key_id,
        audience=audience,
        private_key=private_key,
        route=ALERT_ROUTE,
        operation=ALERT_OPERATION,
        purpose=ALERT_PURPOSE,
    )


def _json_object(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


class OwnerNotificationClient:
    """Declares an event. The request has no class and no channel field, so this producer cannot choose either."""

    def __init__(self, transport: BusinessPlatformTransport) -> None:
        self._transport = transport

    async def declare(
        self,
        *,
        tenant_id: UUID,
        relationship_id: UUID,
        signal: str,
        severity: str,
        period: str,
        destination_surface: str = "ALERTS",
        destination_subject_id: str | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> DeclarationResult:
        category = SIGNAL_CATEGORIES.get(signal)
        if category is None:
            raise AlertDeclarationError("ALERT_SOURCE_UNKNOWN")
        if severity not in SEVERITIES or not period or len(period) > 64:
            raise AlertDeclarationError("ALERT_REQUEST_INVALID")
        payload: dict[str, Any] = {
            "schemaVersion": "1.0",
            "tenantId": str(tenant_id),
            "relationshipId": str(relationship_id),
            "source": SOURCE,
            "signal": signal,
            "severity": severity,
            "period": period,
            "category": category,
            "destinationSurface": destination_surface,
        }
        if destination_subject_id is not None:
            payload["destinationSubjectId"] = destination_subject_id
        if context:
            payload["context"] = dict(context)
        key = str(uuid5(NAMESPACE_URL, f"waooaw:alert-declare:{tenant_id}:{relationship_id}:{signal}:{period}"))
        return _result(await self._transport.post(payload, key))


def _result(body: Mapping[str, Any]) -> DeclarationResult:
    channels = body.get("channels")
    alert_class = body.get("class")
    decision = body.get("whatsappDecision")
    deduplicated = body.get("deduplicated")
    alert_id = body.get("alertId")
    if (
        not isinstance(alert_class, str)
        or not isinstance(decision, str)
        or not isinstance(deduplicated, bool)
        or not isinstance(channels, list)
        or not all(isinstance(channel, str) for channel in channels)
        or not (alert_id is None or isinstance(alert_id, str))
    ):
        raise AlertDeclarationError("ALERT_RESPONSE_INVALID")
    return DeclarationResult(alert_id, alert_class, tuple(channels), decision, deduplicated)


class NotificationDeclarer:
    """Maps a scheduler slip or a connection event onto its declaration, once each (packs K and H).

    A declaration that Business Platform could not take is not remembered, so the caller may try again. One that it took is
    remembered, and Business Platform folds a repeat by the policy's dedup key in any case.
    """

    def __init__(self, client: OwnerNotificationClient) -> None:
        self._client = client
        self._declared: set[tuple[str, str, str]] = set()

    async def execution_slipped(
        self,
        *,
        tenant_id: UUID,
        relationship_id: UUID,
        artifact_id: UUID,
        title: str | None = None,
    ) -> DeclarationResult | None:
        """A scheduled publish did not go out at its time: family EXECUTION_SLIP, one per artifact."""
        context = {"title": title.strip()[:_TITLE_LIMIT]} if title and title.strip() else None
        return await self._declare_once(
            tenant_id,
            relationship_id,
            EXECUTION_SLIPPED,
            "MEDIUM",
            str(artifact_id),
            destination_subject_id=str(artifact_id),
            context=context,
        )

    async def connection_action(self, *, tenant_id: UUID, relationship_id: UUID, connection_id: UUID) -> DeclarationResult | None:
        """A connection needs a repair or a scope upgrade: family CONNECTION, one per connection id."""
        return await self._declare_once(
            tenant_id,
            relationship_id,
            CONNECTION_ACTION,
            "HIGH",
            str(connection_id),
            destination_subject_id=str(connection_id),
        )

    async def _declare_once(
        self,
        tenant_id: UUID,
        relationship_id: UUID,
        signal: str,
        severity: str,
        period: str,
        *,
        destination_subject_id: str,
        context: Mapping[str, Any] | None = None,
    ) -> DeclarationResult | None:
        marker = (str(relationship_id), signal, period)
        if marker in self._declared:
            return None
        try:
            result = await self._client.declare(
                tenant_id=tenant_id,
                relationship_id=relationship_id,
                signal=signal,
                severity=severity,
                period=period,
                destination_subject_id=destination_subject_id,
                context=context,
            )
        except BusinessPlatformCallError:
            return None
        self._declared.add(marker)
        return result

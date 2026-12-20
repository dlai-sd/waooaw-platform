# Implements: architecture/reference/components/professional-runtime.md §Conversation execution
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Constitutional basis: C-001, C-059, C-101
"""Signed PR-to-AIR transport for proposal-only employment interpretation."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from holder_client_support import HotReloadClientTls, SigningIdentity, holder_async_client, signing_identity, verify_peer
from runtime_workload_credentials import CredentialError, CredentialHolder
from workload_identity import DelegatedContext, DelegationPrivateKey, sign_delegated_context

AI_RUNTIME = "ai-runtime"


class EmploymentAirGateway:
    route = "/internal/v1/employment-patch-proposals"
    operation = "proposeEmploymentPatch"

    def __init__(
        self,
        base_url: str,
        client: httpx.AsyncClient,
        issuer_uri: str | None = None,
        key_id: str | None = None,
        audience: str | None = None,
        private_key: DelegationPrivateKey | None = None,
        *,
        identity: Callable[[], SigningIdentity] | None = None,
    ) -> None:
        """Either the fixed identity (a credentials folder) or `identity`, read at every call so a rotated Key Vault snapshot is used at once."""
        self._base_url = base_url.rstrip("/")
        self._client = client
        self._identity: Callable[[], SigningIdentity]
        if identity is not None:
            self._identity = identity
        elif issuer_uri is None or key_id is None or audience is None or private_key is None:
            raise ValueError("the AIR gateway needs a fixed identity or an identity source")
        else:
            fixed = SigningIdentity(issuer_uri, key_id, audience, private_key)
            self._identity = lambda: fixed

    @classmethod
    def from_holder(
        cls, base_url: str, holder: CredentialHolder, key_directory: Path | None = None, client: httpx.AsyncClient | None = None
    ) -> EmploymentAirGateway:
        """The Key Vault form: signing key, audience, client certificate and trust roots follow the holder's current verified snapshot."""
        http = client or holder_async_client(HotReloadClientTls(holder, key_directory))
        return cls(base_url, http, identity=lambda: signing_identity(holder, AI_RUNTIME))

    def _signer(self) -> SigningIdentity:
        try:
            return self._identity()
        except CredentialError as error:
            # Callers read a transport failure as "AI Runtime unreachable", which is what an unusable credential is.
            raise httpx.TransportError("workload credential unavailable") from error

    @staticmethod
    def _check_peer(response: httpx.Response, identity: SigningIdentity) -> httpx.Response:
        try:
            verify_peer(response, identity.peer_uri)
        except ValueError as error:
            raise httpx.TransportError("AI Runtime peer identity mismatch") from error
        return response

    @classmethod
    def from_credentials(
        cls,
        base_url: str,
        credentials: Path,
    ) -> EmploymentAirGateway:
        manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
        caller = manifest["workloads"]["professional-runtime"]
        target = manifest["workloads"]["ai-runtime"]
        workload = credentials / "workloads" / "professional-runtime"
        private_key = load_pem_private_key(
            (workload / "delegation-key.pem").read_bytes(),
            password=None,
        )
        if not isinstance(
            private_key,
            (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey),
        ):
            raise ValueError("PR delegation key must be ECDSA or Ed25519")
        client = httpx.AsyncClient(
            verify=str(credentials / "trust" / "ca-bundle.pem"),
            cert=(str(workload / "tls-cert.pem"), str(workload / "tls-key.pem")),
            timeout=15.0,
        )
        return cls(
            base_url,
            client,
            caller["identity_uri"],
            caller["delegation_key_id"],
            target["audience"],
            private_key,
        )

    async def propose(
        self,
        trusted_context: DelegatedContext,
        idempotency_key: UUID,
        payload: dict[str, object],
    ) -> httpx.Response:
        return await self._post(trusted_context, idempotency_key, payload, self.route, self.operation)

    async def reconcile(
        self,
        trusted_context: DelegatedContext,
        idempotency_key: UUID,
        payload: dict[str, object],
    ) -> httpx.Response:
        return await self._post(
            trusted_context,
            idempotency_key,
            payload,
            "/internal/v1/employment-patch-proposals/reconcile",
            "reconcileEmploymentPatchProposal",
        )

    async def generate(self, context: DelegatedContext, key: UUID, payload: dict[str, object]) -> httpx.Response:
        return await self._post(context, key, payload, "/internal/v1/conversation-generations", "generateConversation")

    async def reconcile_generation(self, context: DelegatedContext, key: UUID, payload: dict[str, object]) -> httpx.Response:
        return await self._post(
            context, key, payload, "/internal/v1/conversation-generations/reconcile", "reconcileConversationGeneration"
        )

    async def recover_generation_content(
        self, context: DelegatedContext, key: UUID, payload: dict[str, object]
    ) -> httpx.Response:
        return await self._post(
            context, key, payload, "/internal/v1/conversation-generations/recover-content", "recoverConversationGenerationContent"
        )

    async def _post(
        self,
        trusted_context: DelegatedContext,
        idempotency_key: UUID,
        payload: dict[str, object],
        route: str,
        operation: str,
    ) -> httpx.Response:
        relationship_id = str(payload.get("relationshipRef", ""))
        if not relationship_id or relationship_id != trusted_context.relationship_id:
            raise ValueError("AIR relationship binding does not match trusted context")
        canonical = json.dumps(
            payload,
            separators=(",", ":"),
            sort_keys=True,
            allow_nan=False,
        ).encode()
        digest = hashlib.sha256(canonical).hexdigest()
        identity = self._signer()
        now = int(time.time())
        correlation_id = trusted_context.correlation_id
        context = DelegatedContext(
            schema_version="1.0",
            key_id=identity.key_id,
            issuer_uri=identity.issuer_uri,
            target_audience=identity.audience,
            method="POST",
            route=route,
            operation=operation,
            contract_major=1,
            actor_subject=trusted_context.actor_subject,
            actor_source=trusted_context.actor_source,
            effective_role=trusted_context.effective_role,
            tenant_id=trusted_context.tenant_id,
            relationship_id=relationship_id,
            purpose={
                "proposeEmploymentPatch": "EMPLOYMENT_PATCH_PROPOSAL",
                "reconcileEmploymentPatchProposal": "EMPLOYMENT_PATCH_RECONCILIATION",
                "generateConversation": "CONVERSATION_GENERATION",
                "reconcileConversationGeneration": "CONVERSATION_GENERATION_RECONCILIATION",
                "recoverConversationGenerationContent": "CONVERSATION_CONTENT_RECOVERY",
            }[operation],
            subject_reference=trusted_context.subject_reference,
            request_digest=digest,
            command_id=trusted_context.command_id,
            idempotency_key=str(idempotency_key),
            expected_versions=trusted_context.expected_versions,
            # Two seconds back: the receiving container's clock may trail by a moment and refuses an envelope issued in its future.
            issued_at=now - 2,
            not_before=now - 2,
            expires_at=now + 58,
            envelope_id=str(uuid4()),
            correlation_id=correlation_id,
        )
        response = await self._client.post(
            f"{self._base_url}{route}",
            content=canonical,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {sign_delegated_context(context, identity.private_key)}",
                "Idempotency-Key": str(idempotency_key),
                "X-Correlation-Id": correlation_id,
            },
            timeout=55.0 if operation == "generateConversation" else 15.0,
        )
        return self._check_peer(response, identity)

    async def get(
        self,
        trusted_context: DelegatedContext,
        proposal_id: UUID,
    ) -> httpx.Response:
        route = "/internal/v1/employment-patch-proposals/{proposalId}"
        identity = self._signer()
        now = int(time.time())
        context = DelegatedContext(
            schema_version="1.0",
            key_id=identity.key_id,
            issuer_uri=identity.issuer_uri,
            target_audience=identity.audience,
            method="GET",
            route=route,
            operation="getEmploymentPatchProposal",
            contract_major=1,
            actor_subject=trusted_context.actor_subject,
            actor_source=trusted_context.actor_source,
            effective_role=trusted_context.effective_role,
            tenant_id=trusted_context.tenant_id,
            relationship_id=trusted_context.relationship_id,
            purpose="EMPLOYMENT_PATCH_RECONCILIATION",
            subject_reference=trusted_context.subject_reference,
            request_digest=hashlib.sha256(b"").hexdigest(),
            command_id=trusted_context.command_id,
            idempotency_key=None,
            expected_versions=trusted_context.expected_versions,
            issued_at=now,
            not_before=now,
            expires_at=now + 60,
            envelope_id=str(uuid4()),
            correlation_id=trusted_context.correlation_id,
        )
        return self._check_peer(
            await self._client.get(
                f"{self._base_url}/internal/v1/employment-patch-proposals/{proposal_id}",
                headers={
                    "Authorization": f"Bearer {sign_delegated_context(context, identity.private_key)}",
                    "X-Correlation-Id": trusted_context.correlation_id,
                },
            ),
            identity,
        )

    async def close(self) -> None:
        await self._client.aclose()

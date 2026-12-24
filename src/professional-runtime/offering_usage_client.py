# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §4.2 (credit estimate), §6
# Implements: adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md decisions 2, 3 and 10
# Constitutional basis: C-051, C-059, C-063, C-088
"""The Professional Runtime's client of the Billing Engine's credit estimate and balance, over the private mTLS listener with a signed delegated
context (purpose OFFERING_COMPONENT_USAGE, role PROFESSIONAL), under the grants the registry already holds.

It estimates and reads; it holds nothing and writes nothing. It is off unless OFFERING_USAGE_ESTIMATE_ENABLED is exactly "true". Any transport error,
status other than 200, or answer that is not the documented shape raises `EstimateRefused`, which the spend port reads as ESTIMATE_UNAVAILABLE."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx

from holder_client_support import SigningIdentity, delegation_private_key, signing_identity, verify_peer
from runtime_workload_credentials import CredentialError, CredentialHolder
from spend_client import ACTOR_SOURCE, _digest
from workload_identity import DelegatedContext, sign_delegated_context

ENABLED_ENVIRONMENT = "OFFERING_USAGE_ESTIMATE_ENABLED"
PURPOSE = "OFFERING_COMPONENT_USAGE"
ROLE = "PROFESSIONAL"
ESTIMATE_ROUTE = "/internal/v1/relationships/{relationshipId}/offering-usage/estimate"
BALANCE_ROUTE = "/internal/v1/relationships/{relationshipId}/offering-usage/balance"
DECISIONS = frozenset({"PROCEED", "NEEDS_OWNER_YES", "DENY"})
BILLING_ENGINE = "billing-engine"


class EstimateRefused(RuntimeError):  # noqa: N818 - a domain condition: no usable estimate
    """The estimate could not be had; the caller reads it as ESTIMATE_UNAVAILABLE."""


def estimate_enabled(environ: Mapping[str, str]) -> bool:
    return environ.get(ENABLED_ENVIRONMENT) == "true"


class OfferingUsageClient:
    def __init__(self, base_url: str, client: httpx.Client, identity: Callable[[], SigningIdentity]) -> None:
        self._base_url, self._client, self._identity = base_url.rstrip("/"), client, identity

    @classmethod
    def from_holder(cls, base_url: str, client: httpx.Client, holder: CredentialHolder) -> OfferingUsageClient:
        return cls(base_url, client, lambda: signing_identity(holder, BILLING_ENGINE))

    @classmethod
    def from_credentials(cls, base_url: str, client: httpx.Client, credentials: Path) -> OfferingUsageClient:
        manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
        caller, target = manifest["workloads"]["professional-runtime"], manifest["workloads"][BILLING_ENGINE]
        key = delegation_private_key((credentials / "workloads" / "professional-runtime" / "delegation-key.pem").read_bytes())
        fixed = SigningIdentity(caller["identity_uri"], caller["delegation_key_id"], target["audience"], key)
        return cls(base_url, client, lambda: fixed)

    def _call(
        self,
        method: str,
        route: str,
        tenant_id: UUID,
        relationship_id: UUID,
        operation: str,
        body: dict[str, Any] | None,
        key: UUID,
    ) -> dict[str, Any]:
        try:
            identity = self._identity()
            now = int(time.time())
            text = str(key)
            context = DelegatedContext(
                schema_version="1.0",
                key_id=identity.key_id,
                issuer_uri=identity.issuer_uri,
                target_audience=identity.audience,
                method=method,
                route=route,
                operation=operation,
                contract_major=1,
                actor_subject="professional-runtime",
                actor_source=ACTOR_SOURCE,
                effective_role=ROLE,
                tenant_id=str(tenant_id),
                relationship_id=str(relationship_id),
                purpose=PURPOSE,
                subject_reference=text,
                request_digest=_digest(body) if body is not None else _digest_empty(),
                command_id=text,
                idempotency_key=text,
                expected_versions={},
                issued_at=now - 2,
                not_before=now - 2,
                expires_at=now + 58,
                envelope_id=str(uuid4()),
                correlation_id=text,
            )
            headers = {
                "Authorization": f"Bearer {sign_delegated_context(context, identity.private_key)}",
                "X-Correlation-ID": text,
            }
            url = f"{self._base_url}{route.replace('{relationshipId}', str(relationship_id))}"
            if body is None:
                response = self._client.request(method, url, headers=headers)
            else:
                headers |= {"Content-Type": "application/json", "Idempotency-Key": text}
                content = json.dumps(body, separators=(",", ":"), sort_keys=True).encode()
                response = self._client.request(method, url, content=content, headers=headers)
            verify_peer(response, identity.peer_uri)
            answer = response.json() if response.status_code == 200 else None
        except (httpx.HTTPError, CredentialError, ValueError, KeyError, OSError) as error:
            raise EstimateRefused("OFFERING_USAGE_UNREACHABLE") from error
        if not isinstance(answer, dict):
            raise EstimateRefused("OFFERING_USAGE_REFUSED")
        return answer

    def estimate(
        self,
        tenant_id: UUID,
        relationship_id: UUID,
        invocation_id: UUID,
        work_item_id: UUID,
        skill_id: str,
        skill_version: str,
        items: Sequence[tuple[str, int]],
        ladder: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """The documented answer: schemaVersion 1.0, a decision (PROCEED, NEEDS_OWNER_YES, DENY), an estimate and the allowance left."""
        body: dict[str, Any] = {
            "schemaVersion": "1.0",
            "invocationId": str(invocation_id),
            "workItemId": str(work_item_id),
            "skillId": skill_id,
            "skillVersion": skill_version,
            "items": [{"componentId": component, "units": units} for component, units in items],
            # The billing handler signs the model's own dump, which always carries `ladder` (null when absent).
            "ladder": None if ladder is None else dict(ladder),
        }
        answer = self._call(
            "POST", ESTIMATE_ROUTE, tenant_id, relationship_id, "estimateOfferingComponentUsage", body, invocation_id
        )
        if answer.get("schemaVersion") != "1.0" or answer.get("decision") not in DECISIONS or "allowance" not in answer:
            raise EstimateRefused("OFFERING_USAGE_ANSWER_INVALID")
        return answer

    def balance(self, tenant_id: UUID, relationship_id: UUID) -> dict[str, Any]:
        return self._call("GET", BALANCE_ROUTE, tenant_id, relationship_id, "getOfferingComponentBalance", None, uuid4())


def _digest_empty() -> str:
    # The billing handler hashes an absent body as empty bytes (a GET), not as JSON null.
    return hashlib.sha256(b"").hexdigest()


def credit_guard(
    client: OfferingUsageClient, tenant_of: Callable[[str], UUID], turn_of: Callable[[str], Any]
) -> Callable[[str, Sequence[tuple[str, int]]], Mapping[str, Any]]:
    """The employed spend port's credit-guard hook: the delivered estimate for the step's components, for the relationship and turn in flight."""

    def guard(relationship_id: str, components: Sequence[tuple[str, int]]) -> Mapping[str, Any]:
        turn = turn_of(relationship_id)
        execution = UUID(str(turn.execution_ref))
        work_item = UUID(int=execution.int ^ 1)
        return client.estimate(
            tenant_of(relationship_id),
            UUID(relationship_id),
            execution,
            work_item,
            str(turn.skill_id),
            str(turn.skill_version),
            components,
        )

    return guard


__all__ = ["ENABLED_ENVIRONMENT", "EstimateRefused", "OfferingUsageClient", "credit_guard", "estimate_enabled"]

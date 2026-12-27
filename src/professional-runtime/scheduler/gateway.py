# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9 (signed calls to BP: publish-due, slot proposals); dma-group-i-consent-policy-build-pack.md §5 (policy checks and rechecks)
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R023, WC216-R029, WC216-R046, WC216-R047
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md package I (the run-context read)
# Constitutional basis: C-001, C-023, C-059, C-063, ADR-046
"""Signed Professional Runtime to Business Platform calls of the scheduler and the policy tool. Each carries the one relationship it is for."""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from real_work_runtime import RunContext
from scheduler.ports import ItemFacts, PublishDueResult, PublishDueTransportError, SlotProposalRefusedError
from workload_identity import DelegatedContext, DelegationPrivateKey, sign_delegated_context

ACTOR_SOURCE = "PR_RUNTIME"
ITEM_FACTS_ROUTE = "/internal/v1/agent-operation/items/facts"
ITEM_FACTS_OPERATION = "readItemFacts"
ITEM_FACTS_PURPOSE = "ITEM_FACTS_READ"
RUN_CONTEXT_ROUTE = "/internal/v1/agent-operation/run-context"
ENGAGEMENT_CONTEXT_ROUTE = "/internal/v1/agent-operation/engagement-context"
ENGAGEMENT_CONTEXT_OPERATION = "readEngagementContext"
ENGAGEMENT_CONTEXT_PURPOSE = "ENGAGEMENT_CONTEXT_READ"
RUN_CONTEXT_OPERATION = "readRunContext"
RUN_CONTEXT_PURPOSE = "RUN_CONTEXT_READ"
# The calendar states that mean the owner took the item out of the plan.
WITHDRAWN_STATES = frozenset({"HIDDEN", "REJECTED"})
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
PUBLISH_DUE_ROUTE = "/internal/v1/agent-operation/items/publish-due"
PUBLISH_DUE_OPERATION = "publishDue"
PUBLISH_DUE_PURPOSE = "PUBLISH_DUE"
SLOT_PROPOSAL_ROUTE = "/internal/v1/agent-operation/items/slot-proposals"
SLOT_PROPOSAL_OPERATION = "proposeSlot"
SLOT_PROPOSAL_PURPOSE = "SLOT_PROPOSE"
POLICY_CHECK_ROUTE = "/internal/v1/policy/checks"
POLICY_CHECK_OPERATION = "checkPolicy"
POLICY_CHECK_PURPOSE = "POLICY_CHECK"
POLICY_RECHECK_ROUTE = "/internal/v1/policy/rechecks"
POLICY_RECHECK_OPERATION = "recheckPolicy"
POLICY_RECHECK_PURPOSE = "POLICY_RECHECK"


class BusinessPlatformUnreachableError(Exception):
    """No answer came back from Business Platform (connection, TLS or timeout)."""


class PolicyServiceUnavailableError(Exception):
    """The policy service did not give a verdict. The caller treats it as a system hold, never as an allow."""


class ScopedSignedPost:
    """One signed route. The signed envelope names the tenant and relationship; the body is exactly what the route reads."""

    def __init__(
        self,
        *,
        base_url: str,
        client: httpx.AsyncClient,
        issuer_uri: str,
        key_id: str,
        audience: str,
        private_key: DelegationPrivateKey,
        route: str,
        operation: str,
        purpose: str,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = client
        self._issuer_uri = issuer_uri
        self._key_id = key_id
        self._audience = audience
        self._private_key = private_key
        self._route = route
        self._operation = operation
        self._purpose = purpose

    @classmethod
    def from_credentials(
        cls,
        base_url: str,
        credentials: Path,
        *,
        route: str,
        operation: str,
        purpose: str,
        client: httpx.AsyncClient | None = None,
    ) -> ScopedSignedPost:
        manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
        caller = manifest["workloads"]["professional-runtime"]
        target = manifest["workloads"]["business-platform"]
        workload = credentials / "workloads" / "professional-runtime"
        private_key = load_pem_private_key((workload / "delegation-key.pem").read_bytes(), password=None)
        if not isinstance(private_key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
            raise ValueError("PR delegation key must be ECDSA or Ed25519")
        http = client or httpx.AsyncClient(
            verify=str(credentials / "trust" / "ca-bundle.pem"),
            cert=(str(workload / "tls-cert.pem"), str(workload / "tls-key.pem")),
            timeout=15.0,
        )
        return cls(
            base_url=base_url,
            client=http,
            issuer_uri=caller["identity_uri"],
            key_id=caller["delegation_key_id"],
            audience=target["audience"],
            private_key=private_key,
            route=route,
            operation=operation,
            purpose=purpose,
        )

    async def post(self, tenant_id: str, relationship_id: str, body: Mapping[str, Any], key: str) -> tuple[int, dict[str, Any]]:
        # Same canonical form BP hashes: sorted keys, compact, and text that is not escaped to ASCII.
        canonical = json.dumps(body, separators=(",", ":"), sort_keys=True, allow_nan=False, ensure_ascii=False).encode("utf-8")
        now = int(time.time())
        context = DelegatedContext(
            schema_version="1.0",
            key_id=self._key_id,
            issuer_uri=self._issuer_uri,
            target_audience=self._audience,
            method="POST",
            route=self._route,
            operation=self._operation,
            contract_major=1,
            actor_subject="professional-runtime",
            actor_source=ACTOR_SOURCE,
            effective_role="PROFESSIONAL_RUNTIME",
            tenant_id=tenant_id,
            relationship_id=relationship_id,
            purpose=self._purpose,
            subject_reference=key,
            request_digest=hashlib.sha256(canonical).hexdigest(),
            command_id=key,
            idempotency_key=key,
            expected_versions={},
            issued_at=now,
            not_before=now,
            expires_at=now + 60,
            envelope_id=str(uuid4()),
            correlation_id=key,
        )
        try:
            response = await self._client.post(
                f"{self._base_url}{self._route}",
                content=canonical,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {sign_delegated_context(context, self._private_key)}",
                    "Idempotency-Key": key,
                    "X-Correlation-Id": key,
                },
            )
        except httpx.HTTPError as error:
            raise BusinessPlatformUnreachableError("business platform unreachable") from error
        try:
            answer = response.json()
        except ValueError:
            answer = {}
        return response.status_code, answer if isinstance(answer, dict) else {}


class BusinessPlatformItemFactsGateway:
    """The calendar's own answer about one item: the digest that has both records, readiness, state. Anything unclear is None, never a guess."""

    def __init__(self, transport: ScopedSignedPost) -> None:
        self._transport = transport

    async def read(self, tenant_id: str, relationship_id: str, item_id: str, channel: str) -> ItemFacts | None:
        # Business Platform answers for one exact version, so a read without one is not a read.
        return None

    async def read_version(
        self, tenant_id: str, relationship_id: str, item_id: str, channel: str, item_version: int
    ) -> ItemFacts | None:
        request_id = str(uuid4())
        body = {"itemId": item_id, "version": item_version, "requestId": request_id}
        try:
            status, answer = await self._transport.post(tenant_id, relationship_id, body, request_id)
        except BusinessPlatformUnreachableError:
            return None
        if status != 200:
            return None
        version, digest = answer.get("itemVersion"), answer.get("lockedDigest")
        ready, state = answer.get("channelReady"), answer.get("state")
        if (
            not isinstance(version, int)
            or isinstance(version, bool)
            or not isinstance(ready, bool)
            or not isinstance(state, str)
            or not (digest is None or isinstance(digest, str))
        ):
            return None
        return ItemFacts(
            item_version=version,
            locked_digest=digest if isinstance(digest, str) and _DIGEST.match(digest) else None,
            # A reply about another channel says nothing about this one.
            channel_ready=ready and answer.get("channel") == channel,
            approval_expires_at=None,
            scheduled_for=None,
            withdrawn=state in WITHDRAWN_STATES,
        )


class BusinessPlatformRunContextGateway:
    """The run context Business Platform holds for one relationship, so a restarted runtime can still ask the engine's stop fence."""

    def __init__(self, transport: ScopedSignedPost) -> None:
        self._transport = transport

    async def read(self, tenant_id: str, relationship_id: str) -> RunContext | None:
        request_id = str(uuid4())
        try:
            status, answer = await self._transport.post(tenant_id, relationship_id, {"requestId": request_id}, request_id)
        except BusinessPlatformUnreachableError:
            return None
        contract, version, actor = answer.get("contractId"), answer.get("decisionSpaceVersion"), answer.get("delegatedActorId")
        if (
            status != 200
            or not isinstance(contract, str)
            or not contract
            or not isinstance(version, int)
            or isinstance(version, bool)
            or version < 1
            or not isinstance(actor, str)
            or not 1 <= len(actor) <= 128
        ):
            return None
        try:
            tenant = UUID(tenant_id)
        except ValueError:
            return None
        return RunContext(contract, tenant, version, actor)


class BusinessPlatformEngagementGateway:
    """What the proactive review reads for one relationship: the context snapshot, the owner's engagement preferences and the record of earlier
    engagements, from one signed Business Platform call. Anything but a clean answer is no context, and the wake does nothing."""

    def __init__(self, transport: ScopedSignedPost) -> None:
        self._transport = transport

    async def read(self, tenant_id: str, relationship_id: str) -> dict[str, Any] | None:
        request_id = str(uuid4())
        try:
            status, answer = await self._transport.post(tenant_id, relationship_id, {"requestId": request_id}, request_id)
        except BusinessPlatformUnreachableError:
            return None
        if status != 200 or not isinstance(answer.get("snapshot"), dict):
            return None
        return dict(answer)


class BusinessPlatformPublishDueGateway:
    """The workflow's trigger: the same publish as the owner's click, with a system actor, so every refusal still applies."""

    def __init__(self, transport: ScopedSignedPost) -> None:
        self._transport = transport

    async def publish_due(
        self, tenant_id: str, relationship_id: str, item_id: str, version: int, request_id: str
    ) -> PublishDueResult:
        body = {"itemId": item_id, "version": version, "requestId": request_id}
        try:
            status, answer = await self._transport.post(tenant_id, relationship_id, body, request_id)
        except BusinessPlatformUnreachableError as error:
            raise PublishDueTransportError("publish-due unreachable") from error
        state, code, receipt = answer.get("state"), answer.get("code"), answer.get("receiptRef")
        if status == 200 and state in {"PUBLISHED", "REFUSED"}:
            return PublishDueResult(state, code if isinstance(code, str) else None, receipt if isinstance(receipt, str) else None)
        # A refusal BP names with its own code is a refusal: it says nothing was posted. Anything else is an unknown outcome.
        if isinstance(code, str) and status in {400, 403, 404, 409, 502}:
            return PublishDueResult("REFUSED", code)
        raise PublishDueTransportError(f"publish-due answered {status} without a result")


class BusinessPlatformSlotProposer:
    def __init__(self, transport: ScopedSignedPost) -> None:
        self._transport = transport

    async def propose_slot(
        self,
        tenant_id: str,
        relationship_id: str,
        content_id: str,
        version: int,
        platform_id: str,
        slot_date: date,
        reason: str | None,
        request_id: str,
    ) -> None:
        body: dict[str, Any] = {
            "contentId": content_id,
            "version": version,
            "platformId": platform_id,
            "date": slot_date.isoformat(),
            "plannerReason": reason,
            "requestId": request_id,
        }
        try:
            status, answer = await self._transport.post(tenant_id, relationship_id, body, request_id)
        except BusinessPlatformUnreachableError as error:
            raise SlotProposalRefusedError("business_platform_unreachable") from error
        if status != 200:
            code = answer.get("code")
            raise SlotProposalRefusedError(code if isinstance(code, str) else f"business_platform_refused_{status}")


class BusinessPlatformPolicyGateway:
    """Policy checks and rechecks. The tenant travels in the signed envelope, never in the body (pack I 5.1)."""

    def __init__(self, check: ScopedSignedPost, recheck: ScopedSignedPost) -> None:
        self._check = check
        self._recheck = recheck

    async def check(self, body: Mapping[str, object]) -> Mapping[str, object]:
        return await self._call(self._check, body)

    async def recheck(self, body: Mapping[str, object]) -> Mapping[str, object]:
        return await self._call(self._recheck, body)

    @staticmethod
    async def _call(transport: ScopedSignedPost, body: Mapping[str, object]) -> Mapping[str, object]:
        tenant_id, relationship_id = str(body["tenantId"]), str(body["relationshipId"])
        payload = {key: value for key, value in body.items() if key != "tenantId"}
        key = str(body.get("requestId") or uuid4())
        try:
            status, answer = await transport.post(tenant_id, relationship_id, payload, key)
        except BusinessPlatformUnreachableError as error:
            raise PolicyServiceUnavailableError("policy service unreachable") from error
        if status != 200 or "verdict" not in answer:
            raise PolicyServiceUnavailableError(f"policy service answered {status} without a verdict")
        return answer

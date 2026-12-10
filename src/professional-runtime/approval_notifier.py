"""approval.decided to the dispatcher: a push from Business Platform with a polling fallback, so a decision is dispatched once."""

# Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §5 F4, F5, §9 GF-R008 (WC213-R063, WC213-R064)
# Constitutional basis: C-001, C-023, C-059, C-063, ADR-046

from __future__ import annotations

import asyncio
import contextlib
import re
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

import httpx

from owner_notifications import BusinessPlatformCallError, BusinessPlatformTransport, SignedBusinessPlatformPost
from workload_identity import DelegationPrivateKey

EVENT_NAME = "approval.decided"
DECISIONS = frozenset({"APPROVAL", "SCOPE_CONFIRMATION"})
WITHDRAW_ROUTE = "/internal/v1/real-work/artifacts/withdraw"
WITHDRAW_OPERATION = "withdrawRealWorkArtifact"
WITHDRAW_PURPOSE = "REAL_WORK_ARTIFACT_WITHDRAW"
_DIGEST = re.compile(r"[0-9a-f]{64}")


class ApprovalDecidedError(Exception):
    """A notice that is not a well-formed approval.decided event. It is refused, never repaired."""


@dataclass(frozen=True)
class ApprovalDecided:
    """One owner decision recorded for one exact artifact version. The dispatcher still asks BP whether the step may run."""

    tenant_id: UUID
    relationship_id: UUID
    artifact_id: UUID
    artifact_digest: str
    decision: str
    evidence_id: UUID

    @property
    def key(self) -> tuple[str, str, str, str, str]:
        return (str(self.tenant_id), str(self.relationship_id), str(self.artifact_id), self.artifact_digest, self.decision)

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> ApprovalDecided:
        try:
            digest = str(payload["artifactDigest"])
            decision = str(payload["decision"])
            if payload.get("event") != EVENT_NAME or decision not in DECISIONS or _DIGEST.fullmatch(digest) is None:
                raise ApprovalDecidedError("approval_decided_invalid")
            return cls(
                UUID(str(payload["tenantId"])),
                UUID(str(payload["relationshipId"])),
                UUID(str(payload["artifactId"])),
                digest,
                decision,
                UUID(str(payload["evidenceId"])),
            )
        except (KeyError, ValueError) as error:
            raise ApprovalDecidedError("approval_decided_invalid") from error


class DecisionSource(Protocol):  # pragma: no cover
    """What polling reads: the decisions BP has recorded, from its own timeline and decision records."""

    async def list_decided(self) -> list[ApprovalDecided]: ...


class Dispatcher(Protocol):  # pragma: no cover
    async def dispatch(self, event: ApprovalDecided) -> None: ...


class DispatchLedger:
    """Remembers which decisions were handed to the dispatcher. Claiming is the only way to dispatch, so it happens once."""

    def __init__(self) -> None:
        self._claimed: set[tuple[str, str, str, str, str]] = set()

    def claim(self, event: ApprovalDecided) -> bool:
        if event.key in self._claimed:
            return False
        self._claimed.add(event.key)
        return True

    def release(self, event: ApprovalDecided) -> None:
        self._claimed.discard(event.key)


class ApprovalDecidedDispatcher:
    """Dispatch on the push; if the push never arrives, polling picks the decision up within one polling interval."""

    def __init__(
        self,
        source: DecisionSource,
        dispatcher: Dispatcher,
        ledger: DispatchLedger | None = None,
        *,
        poll_interval_seconds: float = 30.0,
    ) -> None:
        if poll_interval_seconds <= 0:
            raise ValueError("poll_interval_seconds must be positive")
        self._source = source
        self._dispatcher = dispatcher
        self._ledger = ledger or DispatchLedger()
        self.poll_interval_seconds = poll_interval_seconds

    async def on_push(self, payload: Mapping[str, Any]) -> bool:
        """The signed push from BP. True when this call dispatched the decision, False when it had already been dispatched."""
        return await self._dispatch_once(ApprovalDecided.from_payload(payload))

    async def poll_once(self) -> int:
        dispatched = 0
        for event in await self._source.list_decided():
            if await self._dispatch_once(event):
                dispatched += 1
        return dispatched

    async def run_polling(
        self,
        stop: asyncio.Event,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        while not stop.is_set():
            # One failed read or dispatch must not end the fallback: the claim is released and the next interval tries again.
            with contextlib.suppress(Exception):
                await self.poll_once()
            if stop.is_set():
                return
            await sleep(self.poll_interval_seconds)

    async def _dispatch_once(self, event: ApprovalDecided) -> bool:
        if not self._ledger.claim(event):
            return False
        try:
            await self._dispatcher.dispatch(event)
        except BaseException:
            # A dispatch that did not happen is claimable again, so the next poll retries it.
            self._ledger.release(event)
            raise
        return True


class ArtifactWithdrawClient:
    """Takes a PROPOSED artifact back (for example when a later policy check fails). BP refuses a locked one."""

    def __init__(self, transport: BusinessPlatformTransport) -> None:
        self._transport = transport

    async def withdraw(self, *, tenant_id: UUID, relationship_id: UUID, artifact_id: UUID) -> str:
        payload: dict[str, Any] = {
            "tenantId": str(tenant_id),
            "relationshipId": str(relationship_id),
            "artifactId": str(artifact_id),
        }
        body = await self._transport.post(payload, str(artifact_id))
        status = body.get("status")
        if not isinstance(status, str):
            raise BusinessPlatformCallError("REAL_WORK_RESPONSE_INVALID")
        return status


def withdraw_transport(
    *,
    base_url: str,
    client: httpx.AsyncClient,
    issuer_uri: str,
    key_id: str,
    audience: str,
    private_key: DelegationPrivateKey,
) -> SignedBusinessPlatformPost:
    """The signed route the withdraw call travels on; the route grant for it is in the workload registry."""
    return SignedBusinessPlatformPost(
        base_url=base_url,
        client=client,
        issuer_uri=issuer_uri,
        key_id=key_id,
        audience=audience,
        private_key=private_key,
        route=WITHDRAW_ROUTE,
        operation=WITHDRAW_OPERATION,
        purpose=WITHDRAW_PURPOSE,
    )

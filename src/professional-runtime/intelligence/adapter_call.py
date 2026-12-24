"""The employed turn's one way to the adapter: a skill operation run through the admitted adapter gateway, nothing else."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-22, SD-23
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052)
# Constitutional basis: C-059 (Implementation Traceability)
#
# `AdapterCall` runs one operation of one declared capability through `AgentRuntimeAdapterGateway.execute`: the gateway checks the emergency-stop
# barrier and the admitted binding before anything reaches the adapter. The Professional Runtime image carries no adapter contract, so the envelope is
# a plain record with the same attribute names the gateway and the adapter read. `AdapterVerify` is the loop's `verify`: it calls the declared
# verifying capability and returns its `waooaw.verdict/v1` result untouched, bound to the request it answered (`BoundVerdict`); the platform, not this module, records the verdict. Any refusal or
# failure answers None, which the loop reads as INDETERMINATE.

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from intelligence.verification_gate import BoundVerdict
from planner_declaration import Capability, PlannerDeclaration

logger = logging.getLogger(__name__)

PLAIN_VERSION = "1.0.0"
DEADLINE_SECONDS = 60


@dataclass(frozen=True)
class AdapterEnvelope:
    schema_version: str
    tenant_ref: str
    relationship_id: str
    agent_instance_id: str
    professional_type_id: str
    professional_version: str
    skill_id: str
    skill_version: str
    admission_content_digest: str
    artifact_digest: str
    customer_contract_digest: str
    decision_space_version: str
    configuration_revision: str | None
    goal_revision: str | None
    invocation_id: str
    idempotency_key: str
    payload_digest: str
    ce_decision_ref: str
    evidence_context_ref: str
    deadline: datetime
    correlation_id: str
    mode: str
    traceparent: str | None = None
    stop_evidence_ref: str | None = None

    def deadline_utc(self) -> datetime:
        return self.deadline if self.deadline.tzinfo else self.deadline.replace(tzinfo=timezone.utc)


def _digest(payload: Mapping[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def envelope_for(
    mandate: Any, capability: Capability, payload: Mapping[str, Any], idempotency_ref: str, now: datetime
) -> AdapterEnvelope:
    """The invocation envelope of one operation under the pinned mandate. The same reference gives the same idempotency key, so a replay is one effect."""
    key = str(uuid5(NAMESPACE_URL, f"{mandate.mandate_id}:{capability.capability_id}:{idempotency_ref}"))
    return AdapterEnvelope(
        PLAIN_VERSION,
        str(mandate.tenant_id),
        str(mandate.relationship_id),
        str(mandate.agent_instance_id),
        str(mandate.professional_type),
        str(mandate.professional_version),
        capability.skill_id,
        capability.skill_version,
        str(mandate.admission_content_digest),
        str(mandate.artifact_digest),
        str(mandate.customer_contract_digest),
        str(getattr(mandate, "decision_space_revision", "")),
        str(getattr(mandate, "configuration_revision", "")) or None,
        str(getattr(mandate, "goal_revision", "")) or None,
        key,
        key,
        _digest(payload),
        str(mandate.constitutional_decision_ref),
        str(mandate.constitutional_evidence_ref),
        now + timedelta(seconds=DEADLINE_SECONDS),
        key,
        str(mandate.engagement_mode),
        None,
        getattr(mandate, "stop_evidence_ref", None),
    )


def output_of(outcome: Any) -> Mapping[str, Any] | None:
    """The result document of an invocation, whether the client returned the document, a wire body or the adapter's own record."""
    if isinstance(outcome, Mapping):
        inner = outcome.get("output", outcome)
        return inner if isinstance(inner, Mapping) else None
    inner = getattr(outcome, "output", None)
    return inner if isinstance(inner, Mapping) else None


class AdapterCall:
    """Runs one operation through the adapter gateway under one turn's mandate. Raises what the gateway raises; the callers decide what that means."""

    def __init__(
        self,
        gateway: Any,
        environment: str,
        mandate: Any,
        activation: Any,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._gateway, self._environment, self._mandate, self._activation, self._now = (
            gateway,
            environment,
            mandate,
            activation,
            now,
        )

    def run(self, capability: Capability, payload: Mapping[str, Any], idempotency_ref: str) -> Mapping[str, Any] | None:
        body = {"operation": capability.operation, **payload}
        envelope = envelope_for(self._mandate, capability, body, idempotency_ref, self._now())
        return output_of(self._gateway.execute(self._environment, self._activation, envelope, body))


class AdapterVerify:
    """`verify` of the loop: the verifying capability is an ordinary skill operation, called through the adapter. Its result is returned as it is."""

    def __init__(self, declaration: PlannerDeclaration, call: AdapterCall) -> None:
        self._declaration, self._call = declaration, call

    def __call__(self, request: Mapping[str, str]) -> Any:
        capability = self._declaration.capabilities.get(str(request.get("capabilityId")))
        if capability is None or not capability.verifies:
            return None
        try:
            answer = self._call.run(capability, {"request": dict(request)}, str(request.get("claimRef", "")))
        except Exception as error:
            logger.warning("Verifying capability not answered: %s", type(error).__name__)
            return None
        if answer is None:
            return None
        claim_ref, execution_ref = str(request.get("claimRef", "")), str(request.get("executionRef", ""))
        # A reference the adapter echoes outside the closed verdict document must be the request's own; a different one is not this step's answer.
        if answer.get("claimRef", claim_ref) != claim_ref or answer.get("executionRef", execution_ref) != execution_ref:
            logger.warning("Verifying capability answered another claim: refused")
            return None
        inner = answer.get("verdict")
        return BoundVerdict(claim_ref, execution_ref, inner if isinstance(inner, Mapping) else answer)


__all__ = ["AdapterCall", "AdapterEnvelope", "AdapterVerify", "envelope_for", "output_of"]

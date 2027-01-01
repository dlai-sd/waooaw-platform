# Implements: architecture/reference/components/ai-native-trial-trial-pass-proposal.md and architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.5 (WC220-R016, R018, R067)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# Constitutional basis: C-001, C-059, C-101
"""The trial model pass on the Professional Runtime side: ask Business Platform for a one-turn pass, present it to AI Runtime, never go further.

The planner thinks with the model only inside the trial's own allowance. Before each model call the planner has reserved its paise; this module then asks
Business Platform for a pass bound to that reservation, that turn and the planner's own prompt layer, and presents it to AI Runtime through the delivered
employment gateway. Anything missing (the switch, the bound turn, the pass, the gateway, the answer) means no model call and the planner chooses with its
code scorer, exactly as it does today; nothing here ever calls a model on its own authority. AI Runtime still verifies the pass and its ceiling.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from runtime_switches import switch_is_on
from tool_handlers import ToolContext
from workload_identity import DelegatedContext

MINT_ROUTE = ("/internal/v1/trial-model-pass/mint", "mintTrialModelPass", "TRIAL_MODEL_PASS_MINT")
SWITCH = "trial_model_pass_enabled"
SCHEMA_VERSION = "1.0"
MINTED = "MINTED"
MAXIMUM_STEP = 12
ACTOR_SOURCE = "BP_SESSION"


@dataclass(frozen=True)
class PassGrant:
    """What one model call is made under: the reservation the planner holds and the pass Business Platform issued for it."""

    relationship_id: str
    turn_id: str
    reservation_id: str
    reserved_paise: int
    step_number: int
    tool_request_id: str
    invocation_id: str
    mandate: Mapping[str, Any]
    ceiling_paise: int
    operation: str = "TRIAL_PLANNER"


_ACTIVE = threading.local()


def active_grant() -> PassGrant | None:
    return getattr(_ACTIVE, "grant", None)


class use_grant:  # noqa: N801 - read as a function-style context manager, like contextlib.suppress
    """Holds the grant for the call in flight on this thread, so the generation port finds it without it travelling through the tool handler."""

    def __init__(self, grant: PassGrant | None) -> None:
        self._grant = grant

    def __enter__(self) -> PassGrant | None:
        _ACTIVE.grant = self._grant
        return self._grant

    def __exit__(self, *exc: object) -> None:
        _ACTIVE.grant = None


def skill_completion_key(invocation_id: str, step_number: int, tool_request_id: str) -> UUID:
    """The same key AI Runtime and Business Platform derive, so a repeated call returns the original answer and never a second model call."""
    return uuid5(NAMESPACE_URL, f"waooaw:skill-completion:{invocation_id}:{step_number}:{tool_request_id}")


class TrialPassSource:
    """Asks Business Platform for the pass. `call` is (relationship id, body) -> the closed answer, and raises BusinessPlatformCallError on a refusal."""

    def __init__(
        self,
        call: Callable[[str, dict[str, Any]], Mapping[str, Any]],
        turn_for: Callable[[str], Any],
        switches: object,
        environ: Mapping[str, str],
        *,
        layer: str,
        operation: str = "TRIAL_PLANNER",
    ) -> None:
        self._call, self._turn_for, self._switches, self._environ, self._layer = call, turn_for, switches, environ, layer
        # The label the generation carries: the planner's own or the reader's, so a read and a plan are told apart in the evidence.
        self._operation = operation
        self._last = threading.local()

    @property
    def last_refusal(self) -> BaseException | str | None:
        """WC236-R020: why the last grant_for on this thread gave no grant (an error, or Business Platform's own refusal word); None when it gave one."""
        return getattr(self._last, "why", None)

    def enabled(self) -> bool:
        return switch_is_on(self._switches, SWITCH, self._environ)

    def grant_for(
        self, relationship_id: str, turn_id: str, step_index: int, repairs: int, reservation_id: str, reserved_paise: int
    ) -> PassGrant | None:
        """The grant for one model call, or None (no switch, no bound turn, no reservation, or Business Platform said no): the planner then falls back."""
        self._last.why = None
        if not self.enabled() or not reservation_id or reserved_paise <= 0:
            self._last.why = "DISABLED" if not self.enabled() else "NO_RESERVATION"
            return None
        try:
            turn = self._turn_for(relationship_id)
            if not turn.mandate_id or not turn.mandate_digest:
                self._last.why = "NOT_BOUND_MANDATE"
                return None
            step = max(1, min(MAXIMUM_STEP, step_index + 1))
            tool_request_id = f"tr_planner{max(0, min(repairs, 9))}"
            invocation = str(uuid5(UUID(relationship_id), f"{turn_id.split(':')[1] if ':' in turn_id else turn_id}:invocation"))
            body = {
                "schemaVersion": SCHEMA_VERSION,
                "tenantId": turn.tenant_id,
                "relationshipId": relationship_id,
                "parentMandateId": turn.mandate_id,
                "parentMandateDigest": turn.mandate_digest,
                "turnId": turn_id,
                "invocationId": invocation,
                "stepNumber": step,
                "toolRequestId": tool_request_id,
                "reservationId": reservation_id,
                "reservedPaise": int(reserved_paise),
                "layer": self._layer,
            }
            if getattr(turn, "engagement", "") == "HIRE":
                # WC236-R002: a hire's profiling turn asks for the hire kind, proven on the setup grant (the trial's body is unchanged).
                body["engagementKind"] = "HIRE_PROFILING"
            answer = self._call(relationship_id, body)
        except Exception as error:
            self._last.why = error
            return None
        mandate = answer.get("mandate")
        if answer.get("status") != MINTED or not isinstance(mandate, Mapping):
            self._last.why = str(answer.get("code") or answer.get("status") or "NOT_MINTED")
            return None
        try:
            ceiling = int(answer["ceilingPaise"])
        except (KeyError, TypeError, ValueError):
            return None
        if ceiling <= 0 or ceiling > reserved_paise:
            return None
        return PassGrant(
            relationship_id,
            turn_id,
            reservation_id,
            int(reserved_paise),
            step,
            tool_request_id,
            invocation,
            mandate,
            ceiling,
            self._operation,
        )


class TrialPassGeneration:
    """GenerationPort of the delivered llm.complete handler: sends the planner's input to AI Runtime under the pass in force on this thread.

    The body the handler builds names a prompt layer and a tier of its own; AI Runtime takes both from the pass, so neither is sent here."""

    def __init__(self, gateway: Any, bridge: Any, turn_for: Callable[[str], Any]) -> None:
        self._gateway, self._bridge, self._turn_for = gateway, bridge, turn_for

    def generate(self, context: ToolContext, body: dict[str, Any]) -> dict[str, Any]:
        grant = active_grant()
        if grant is None or grant.relationship_id != context.relationship_id:
            raise RuntimeError("no trial pass is in force for this call")
        turn = self._turn_for(grant.relationship_id)
        idempotency = skill_completion_key(grant.invocation_id, grant.step_number, grant.tool_request_id)
        execution = uuid5(UUID(grant.relationship_id), f"{grant.turn_id}:execution")
        # AI Runtime refuses a call whose contribution is its own idempotency key (a contribution is the work, the key is the step).
        contribution = uuid5(UUID(grant.relationship_id), f"{grant.turn_id}:contribution")
        payload: dict[str, Any] = {
            "schemaVersion": SCHEMA_VERSION,
            "relationshipRef": grant.relationship_id,
            # AI Runtime hashes its own dump of the request, nulls included, so the optional members are named here exactly as it dumps them.
            "conversationId": None,
            "batch": None,
            "conversationService": None,
            "executionId": str(execution),
            "contributionRef": str(contribution),
            "operationalMandate": dict(grant.mandate),
            "input": {"text": body["input"]["text"], "language": body["input"].get("language", "en")},
            "skillCompletion": {
                "invocationId": grant.invocation_id,
                "stepNumber": grant.step_number,
                "toolRequestId": grant.tool_request_id,
                "skillId": turn.skill_id,
                "skillVersion": turn.skill_version,
                "operation": grant.operation,
            },
        }
        payload["requestDigest"] = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
        ).hexdigest()
        trusted = DelegatedContext(
            schema_version="1.0",
            key_id="trial-model-pass",
            issuer_uri="",
            target_audience="",
            method="POST",
            route="",
            operation="generateConversation",
            contract_major=1,
            actor_subject=turn.actor_id,
            actor_source=ACTOR_SOURCE,
            effective_role=turn.actor_role,
            tenant_id=turn.tenant_id,
            relationship_id=grant.relationship_id,
            purpose="CONVERSATION_GENERATION",
            subject_reference=str(contribution),
            request_digest=payload["requestDigest"],
            command_id=str(execution),
            idempotency_key=str(idempotency),
            expected_versions={},
            issued_at=0,
            not_before=0,
            expires_at=0,
            envelope_id=str(UUID(int=0)),
            correlation_id=str(execution),
        )
        response = self._bridge.call(self._gateway.generate(trusted, idempotency, payload))
        if getattr(response, "status_code", 500) == 409:
            try:
                refused_code = response.json().get("code")
            except (ValueError, AttributeError):
                refused_code = None
            if refused_code == "GENERATION_IDEMPOTENCY_BINDING_CONFLICT":
                # Raised by AI Runtime's durable lookup and claim, which run before dispatch: THIS call sent nothing to a provider. The
                # key does belong to an earlier execution, so the planner keeps the hold instead of releasing it. Every other 409, and
                # every other failure, stays an unknown outcome and settles at the reserve.
                return {"state": "REFUSED", "reason": "GENERATION_IDEMPOTENCY_BINDING_CONFLICT"}
        if getattr(response, "status_code", 500) == 423:
            try:
                stopped = response.json()
            except (ValueError, AttributeError):
                stopped = None
            if (
                isinstance(stopped, dict)
                and stopped.get("code") == "GENERATION_STOPPED"
                and stopped.get("executionOccurred") is False
            ):
                # A stop that landed before any dispatch is evidence that no execution occurred: nothing was spent, so the hold goes back at zero.
                # A stop after the provider started (or an answer that does not say) stays an unknown outcome, reconciled by the reservation identity.
                return {"state": "REFUSED", "reason": "GENERATION_STOPPED_BEFORE_DISPATCH"}
        if getattr(response, "status_code", 500) != 200:
            return {"state": "UNRESOLVED", "reason": "POLICY_OR_DEPENDENCY_UNAVAILABLE"}
        answer = response.json()
        return answer if isinstance(answer, dict) else {"state": "UNRESOLVED", "reason": "POLICY_OR_DEPENDENCY_UNAVAILABLE"}


class ReservedEstimate:
    """EstimatePort for a trial model call: the planner has already reserved the paise, so the estimate proceeds only while a grant is in force.
    It holds nothing and prices nothing (the reservation did both)."""

    def estimate(self, context: ToolContext, items: list[dict[str, Any]], ladder: dict[str, Any] | None) -> dict[str, Any]:
        grant = active_grant()
        if grant is None or grant.relationship_id != context.relationship_id:
            return {"decision": "DENY", "reason": "NO_PASS"}
        return {"decision": "PROCEED"}


__all__ = [
    "MINT_ROUTE",
    "PassGrant",
    "ReservedEstimate",
    "TrialPassGeneration",
    "TrialPassSource",
    "active_grant",
    "skill_completion_key",
    "use_grant",
]

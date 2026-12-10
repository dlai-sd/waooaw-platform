"""Deterministic private reference adapter with fail-closed lifecycle rules."""

# Implements: architecture/agent-runtime-adapter-contract-v1-execution-plan.md §5.3-5.6
# Constitutional basis: C-023, C-035, C-059, C-065, C-071, C-079, C-080

from __future__ import annotations

import hashlib
import hmac
import json
import re
from collections.abc import Callable
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import UUID, uuid4

from .models import (
    TERMINAL_STATES,
    AdapterDescriptorV1,
    AdapterEventV1,
    AdapterInvocationEnvelopeV1,
    AdapterInvocationV1,
    AdapterResultV1,
    InvocationState,
)
from .tool_loop import (
    DEFAULT_MAX_STEPS,
    MAXIMUM_REQUESTS_PER_STEP,
    MAXIMUM_STEPS,
    TOOL_LOOP_CAPABILITY,
    TOOL_LOOP_VERSION,
    Done,
    NeedsTools,
    StepHandler,
    ToolLoopError,
    continuation_is_valid,
    invocation_view,
    issue_continuation,
    validate_tool_requests,
)


_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_VERSION = re.compile(r"^1\.[0-9]+\.[0-9]+$")
_MODES = frozenset({"TRIAL", "LIVE", "PLANNING"})
_TOKEN = re.compile(r"^ct_[a-z0-9]{8,64}$")


class AdapterContractError(RuntimeError):
    """Stable privacy-safe adapter failure."""

    def __init__(self, code: str, correlation_id: str, retryable: bool = False) -> None:
        super().__init__(code)
        self.code = code
        self.correlation_id = correlation_id
        self.retryable = retryable


class ReferenceAdapter:
    """Common v1 adapter implementation; domain behavior is injected as a handler."""

    def __init__(
        self,
        descriptor: AdapterDescriptorV1,
        handler: Callable[[AdapterInvocationEnvelopeV1, dict[str, Any]], dict[str, Any]],
        now: Callable[[], datetime] | None = None,
        stepper: StepHandler | None = None,
        output_guard: Callable[[AdapterInvocationEnvelopeV1, dict[str, Any]], None] | None = None,
        max_steps: int = DEFAULT_MAX_STEPS,
        tool_declarations: dict[str, Any] | None = None,
    ) -> None:
        self._descriptor = descriptor
        self._tool_declarations = tool_declarations or {"declarations": []}
        self._handler = handler
        self._now = now or (lambda: datetime.now(timezone.utc))
        # WC-212: an adapter that lists the tool-loop capability supplies the stepper that resumes an operation from its
        # continuation; the guard checks every terminal output (empty side effects, no owner prose outside ownerMessage).
        self._stepper = stepper
        self._output_guard = output_guard
        self._max_steps = max(1, min(max_steps, MAXIMUM_STEPS))
        self._invocations: dict[str, AdapterInvocationV1] = {}
        self._replays: dict[tuple[str, str, str, str, str], tuple[str, str]] = {}
        self._events: dict[str, list[AdapterEventV1]] = {}
        self._stopped_instances: dict[tuple[str, str, str], str] = {}
        self._configuration_revisions: set[tuple[str, str, str, str]] = set()
        self._lock = RLock()

    def describe(self) -> AdapterDescriptorV1:
        return self._descriptor

    def tool_declarations(self) -> dict[str, Any]:
        """The declarations carried in the admitted image; Professional Runtime admission reads this one document (ADR-064)."""
        return self._tool_declarations

    def health(self) -> dict[str, str]:
        return {"schemaVersion": "1.0.0", "status": "READY"}

    def configure(self, envelope: AdapterInvocationEnvelopeV1, payload: dict[str, Any]) -> dict[str, Any]:
        self._validate_envelope(envelope, consequential=False)
        revision = envelope.configuration_revision
        if revision is None:
            raise self._error("ADAPTER_REQUEST_INVALID", envelope)
        binding = (envelope.tenant_ref, envelope.relationship_id, envelope.agent_instance_id, revision)
        with self._lock:
            self._configuration_revisions.add(binding)
        return {"schemaVersion": "1.0.0", "configurationRevision": revision, "valid": bool(payload)}

    def plan(self, envelope: AdapterInvocationEnvelopeV1, payload: dict[str, Any]) -> dict[str, Any]:
        self._validate_envelope(envelope, consequential=False)
        return {
            "schemaVersion": "1.0.0",
            "invocationId": envelope.invocation_id,
            "payloadDigest": self._digest(payload),
            "sideEffects": [],
        }

    def execute(self, envelope: AdapterInvocationEnvelopeV1, payload: dict[str, Any]) -> AdapterInvocationV1:
        self._validate_envelope(envelope, consequential=True)
        with self._lock:
            scope = self._scope(envelope)
            replay_key = (*scope, envelope.mode, envelope.idempotency_key)
            replay = self._replays.get(replay_key)
            if replay is not None:
                prior_digest, prior_invocation_id = replay
                if not hmac.compare_digest(prior_digest, envelope.payload_digest):
                    raise self._error("ADAPTER_IDEMPOTENCY_CONFLICT", envelope)
                return self._invocations[prior_invocation_id]
            if scope in self._stopped_instances:
                raise self._error("ADAPTER_STOPPED", envelope)

            invocation = AdapterInvocationV1(
                envelope=envelope,
                schema_version=TOOL_LOOP_VERSION if envelope.schema_version == TOOL_LOOP_VERSION else "1.0.0",
            )
            self._invocations[envelope.invocation_id] = invocation
            self._replays[replay_key] = (envelope.payload_digest, envelope.invocation_id)
            self._transition(invocation, InvocationState.VALIDATING)
            self._transition(invocation, InvocationState.ACCEPTED)
            self._transition(invocation, InvocationState.RUNNING)
        try:
            outcome = self._start_step(envelope, payload)
            if isinstance(outcome, NeedsTools):
                with self._lock:
                    if invocation.state not in TERMINAL_STATES:
                        self._wait_for_tools(invocation, outcome, 1)
                return invocation
            output = outcome.output if isinstance(outcome, Done) else self._handler(envelope, payload)
            with self._lock:
                if invocation.state in {InvocationState.STOPPED, InvocationState.CANCELLED}:
                    return invocation
                self._succeed(invocation, output)
        except AdapterContractError as error:
            with self._lock:
                if invocation.state in TERMINAL_STATES:
                    if invocation.completion_reason == error.code:
                        raise
                    return invocation
                invocation.completion_reason = "DOMAIN_DENIED"
                self._transition(invocation, InvocationState.FAILED)
            raise
        except Exception as exc:
            with self._lock:
                if invocation.state in TERMINAL_STATES:
                    return invocation
                invocation.completion_reason = "INTERNAL_FAILURE"
                self._transition(invocation, InvocationState.FAILED)
            raise self._error("ADAPTER_INTERNAL_FAILURE", envelope) from exc
        return invocation

    def submit_tool_results(
        self,
        envelope: AdapterInvocationEnvelopeV1,
        invocation_id: str,
        request: dict[str, Any],
    ) -> dict[str, Any]:
        """Continue a WAITING_TOOLS invocation from the results of the tools it asked for (ADR-062 decision 8).

        Idempotent by (invocation, step, token): a replay returns the original body with ``replayed`` true and runs
        nothing. Any replica can resume, because everything a step needs is in the continuation Professional Runtime
        returns unchanged.
        """
        self._validate_envelope(envelope, consequential=True, permit_expired=True)
        step, token = request.get("stepNumber"), request.get("continuationToken")
        results = request.get("toolResults")
        if (
            request.get("invocationId") != invocation_id
            or request.get("schemaVersion") != TOOL_LOOP_VERSION
            or envelope.invocation_id != invocation_id
            or not isinstance(step, int)
            or isinstance(step, bool)
            or step < 1
            or not isinstance(token, str)
            or not _TOKEN.fullmatch(token)
            or not isinstance(results, list)
            or not 1 <= len(results) <= MAXIMUM_REQUESTS_PER_STEP
            or self._stepper is None
        ):
            raise self._error("ADAPTER_REQUEST_INVALID", envelope)
        with self._lock:
            invocation = self._invocations.get(invocation_id)
            if invocation is None:
                invocation = self._adopt(envelope, invocation_id, step, token, request.get("continuation"))
            else:
                owned = (
                    invocation.envelope.tenant_ref == envelope.tenant_ref
                    and invocation.envelope.relationship_id == envelope.relationship_id
                    and invocation.envelope.agent_instance_id == envelope.agent_instance_id
                    and invocation.schema_version == TOOL_LOOP_VERSION
                )
                if not owned:
                    raise self._error("ADAPTER_NOT_ACCESSIBLE", envelope)
            previous = invocation.step_responses.get((step, token))
            if previous is not None:
                return {**previous, "replayed": True}
            if invocation.state in TERMINAL_STATES or invocation.state in {
                InvocationState.CANCEL_REQUESTED,
                InvocationState.STOP_REQUESTED,
            }:
                # A result that arrives after cancel or stop is evidence only; nothing is dispatched.
                late = f"late-tool-result:{token}"
                if late not in invocation.evidence_references:
                    invocation.evidence_references = (*invocation.evidence_references, late)
                return invocation_view(invocation)
            current = invocation.continuation or {}
            if (
                invocation.state != InvocationState.WAITING_TOOLS
                or step != invocation.step_number
                or token != current.get("token")
                or (
                    request.get("continuation") is not None
                    and not continuation_is_valid(invocation_id, step, request["continuation"])
                )
            ):
                raise self._error("ADAPTER_CONTINUATION_INVALID", envelope)
            expected_ids = set(current["state"]["requestIds"])
            by_id = {item.get("id"): item for item in results if isinstance(item, dict)}
            if len(by_id) != len(results) or set(by_id) != expected_ids:
                raise self._error("ADAPTER_TOOL_RESULTS_MISMATCH", envelope)
            if envelope.deadline_utc() <= self._now():
                invocation.completion_reason = "ADAPTER_STEP_DEADLINE"
                self._transition(invocation, InvocationState.FAILED)
                raise self._error("ADAPTER_STEP_DEADLINE", envelope)
            self._transition(invocation, InvocationState.RUNNING)
            try:
                outcome = self._stepper.resume(envelope, dict(current["state"]["operation"]), by_id)
                if isinstance(outcome, NeedsTools):
                    self._wait_for_tools(invocation, outcome, step + 1)
                else:
                    self._succeed(invocation, outcome.output)
            except AdapterContractError:
                raise
            except Exception as exc:
                invocation.completion_reason = "INTERNAL_FAILURE"
                self._transition(invocation, InvocationState.FAILED)
                raise self._error("ADAPTER_INTERNAL_FAILURE", envelope) from exc
            view = invocation_view(invocation)
            invocation.step_responses[(step, token)] = view
            return dict(view)

    def status(self, envelope: AdapterInvocationEnvelopeV1, invocation_id: str) -> AdapterInvocationV1:
        self._validate_envelope(envelope, consequential=False)
        with self._lock:
            invocation = self._owned_invocation(envelope, invocation_id)
            return invocation

    def events(self, envelope: AdapterInvocationEnvelopeV1, invocation_id: str) -> tuple[AdapterEventV1, ...]:
        self.status(envelope, invocation_id)
        return tuple(self._events[invocation_id])

    def cancel(self, envelope: AdapterInvocationEnvelopeV1, invocation_id: str) -> AdapterInvocationV1:
        self._validate_envelope(envelope, consequential=True)
        with self._lock:
            invocation = self._owned_invocation(envelope, invocation_id)
            if invocation.state in TERMINAL_STATES:
                return invocation
            self._transition(invocation, InvocationState.CANCEL_REQUESTED)
            invocation.completion_reason = "CANCELLED_BY_PLATFORM"
            self._transition(invocation, InvocationState.CANCELLED)
            return invocation

    def emergency_stop(self, envelope: AdapterInvocationEnvelopeV1, stop_evidence_ref: str) -> dict[str, str]:
        self._validate_envelope(envelope, consequential=False, permit_expired=True)
        if not stop_evidence_ref:
            raise self._error("ADAPTER_REQUEST_INVALID", envelope)
        with self._lock:
            scope = self._scope(envelope)
            self._stopped_instances[scope] = stop_evidence_ref
            for invocation in self._invocations.values():
                if self._scope(invocation.envelope) != scope:
                    continue
                if invocation.state not in TERMINAL_STATES:
                    self._transition(invocation, InvocationState.STOP_REQUESTED)
                    invocation.completion_reason = "EMERGENCY_STOP"
                    self._transition(invocation, InvocationState.STOPPED)
        return {
            "schemaVersion": "1.0.0",
            "relationshipId": envelope.relationship_id,
            "agentInstanceId": envelope.agent_instance_id,
            "state": "STOPPED",
            "stopEvidenceRef": stop_evidence_ref,
        }

    def resume(self, envelope: AdapterInvocationEnvelopeV1) -> dict[str, str]:
        self._validate_envelope(envelope, consequential=True)
        with self._lock:
            scope = self._scope(envelope)
            stop_ref = self._stopped_instances.get(scope)
            if stop_ref is None or not envelope.stop_evidence_ref:
                raise self._error("ADAPTER_RESUME_DENIED", envelope)
            if not hmac.compare_digest(stop_ref, envelope.stop_evidence_ref):
                raise self._error("ADAPTER_RESUME_DENIED", envelope)
            del self._stopped_instances[scope]
        return {
            "schemaVersion": "1.0.0",
            "relationshipId": envelope.relationship_id,
            "state": "ELIGIBLE",
            "authorityRef": envelope.ce_decision_ref,
        }

    def result(self, envelope: AdapterInvocationEnvelopeV1, invocation_id: str) -> AdapterResultV1:
        invocation = self.status(envelope, invocation_id)
        if invocation.state not in TERMINAL_STATES:
            raise self._error("ADAPTER_RESULT_UNRESOLVED", envelope, retryable=True)
        output = invocation.output or {}
        return AdapterResultV1(
            schema_version=invocation.schema_version,
            invocation_id=invocation_id,
            state=invocation.state,
            completion_reason=invocation.completion_reason or "UNKNOWN",
            output=output,
            output_payload_digest=self._digest(output),
            evidence_references=invocation.evidence_references,
            warnings=(),
            started_at=invocation.created_at,
            completed_at=invocation.updated_at,
        )

    def _start_step(self, envelope: AdapterInvocationEnvelopeV1, payload: dict[str, Any]) -> NeedsTools | Done | None:
        """Only a request that negotiated 1.1.0 against an adapter that lists the capability can yield (ADR-062 decision 10)."""
        if (
            self._stepper is None
            or envelope.schema_version != TOOL_LOOP_VERSION
            or TOOL_LOOP_CAPABILITY not in self._descriptor.capabilities
        ):
            return None
        return self._stepper.start(envelope, payload)

    def _fail(self, invocation: AdapterInvocationV1, code: str) -> AdapterContractError:
        invocation.completion_reason = code
        self._transition(invocation, InvocationState.FAILED)
        return self._error(code, invocation.envelope)

    def _wait_for_tools(self, invocation: AdapterInvocationV1, needs: NeedsTools, step_number: int) -> None:
        if step_number > self._max_steps:
            raise self._fail(invocation, "ADAPTER_TOOL_LIMIT_REACHED")
        envelope = invocation.envelope
        try:
            requests = validate_tool_requests(needs.tool_requests)
            if self._stepper is None or not all(
                self._stepper.declares(envelope, dict(needs.state), request["tool"]) for request in requests
            ):
                raise ToolLoopError("ADAPTER_TOOL_NOT_DECLARED")
            # The adapter wraps the operation's own state with the ids of this step, so any replica can check the results.
            continuation = issue_continuation(
                envelope.invocation_id,
                step_number,
                {"requestIds": [request["id"] for request in requests], "operation": dict(needs.state)},
            )
        except ToolLoopError as error:
            raise self._fail(invocation, error.code) from error
        invocation.step_number = step_number
        invocation.tool_requests = requests
        invocation.continuation = continuation
        invocation.limits = {"maxSteps": self._max_steps, "maxToolRequestsPerStep": MAXIMUM_REQUESTS_PER_STEP}
        self._transition(invocation, InvocationState.WAITING_TOOLS)

    def _succeed(self, invocation: AdapterInvocationV1, output: dict[str, Any]) -> None:
        if self._output_guard is not None:
            try:
                self._output_guard(invocation.envelope, output)
            except AdapterContractError as error:
                raise self._fail(invocation, error.code) from error
        invocation.output = output
        invocation.completion_reason = "COMPLETED"
        invocation.tool_requests = ()
        invocation.continuation = None
        self._transition(invocation, InvocationState.SUCCEEDED)

    def _adopt(
        self,
        envelope: AdapterInvocationEnvelopeV1,
        invocation_id: str,
        step: int,
        token: str,
        continuation: Any,
    ) -> AdapterInvocationV1:
        """Resume on a replica that never saw the invocation: the continuation is the only state there is (ADR-049)."""
        if (
            not continuation_is_valid(invocation_id, step, continuation)
            or continuation.get("token") != token
            or "requestIds" not in continuation["state"]
            or "operation" not in continuation["state"]
            or envelope.schema_version != TOOL_LOOP_VERSION
            or self._scope(envelope) in self._stopped_instances
        ):
            raise self._error("ADAPTER_CONTINUATION_INVALID", envelope)
        invocation = AdapterInvocationV1(
            envelope=envelope,
            state=InvocationState.WAITING_TOOLS,
            schema_version=TOOL_LOOP_VERSION,
            step_number=step,
            continuation=dict(continuation),
        )
        self._invocations[invocation_id] = invocation
        return invocation

    def _validate_envelope(
        self,
        envelope: AdapterInvocationEnvelopeV1,
        consequential: bool,
        permit_expired: bool = False,
    ) -> None:
        try:
            UUID(envelope.invocation_id)
            UUID(envelope.relationship_id)
            UUID(envelope.agent_instance_id)
        except ValueError as exc:
            raise self._error("ADAPTER_REQUEST_INVALID", envelope) from exc
        descriptor = self._descriptor
        exact_binding = (
            envelope.schema_version in descriptor.compatible_minor_versions
            and _VERSION.fullmatch(envelope.schema_version)
            and envelope.professional_type_id == descriptor.professional_type_id
            and envelope.professional_version == descriptor.professional_version
            and hmac.compare_digest(envelope.admission_content_digest, descriptor.admission_content_digest)
            and hmac.compare_digest(envelope.artifact_digest, descriptor.artifact_digest)
            and descriptor.skill_versions.get(envelope.skill_id) == envelope.skill_version
        )
        if not exact_binding:
            raise self._error("ADAPTER_BINDING_MISMATCH", envelope)
        if envelope.mode not in _MODES or not all(
            (
                envelope.tenant_ref,
                envelope.relationship_id,
                envelope.customer_contract_digest,
                envelope.decision_space_version,
                envelope.idempotency_key,
                envelope.ce_decision_ref,
                envelope.evidence_context_ref,
            )
        ):
            raise self._error("ADAPTER_REQUEST_INVALID", envelope)
        if not _DIGEST.fullmatch(envelope.payload_digest):
            raise self._error("ADAPTER_REQUEST_INVALID", envelope)
        if not permit_expired and envelope.deadline_utc() <= self._now():
            raise self._error("ADAPTER_DEADLINE_EXPIRED", envelope)
        if consequential and envelope.mode == "PLANNING":
            raise self._error("ADAPTER_EXECUTION_DENIED", envelope)

    def _owned_invocation(
        self,
        envelope: AdapterInvocationEnvelopeV1,
        invocation_id: str,
    ) -> AdapterInvocationV1:
        invocation = self._invocations.get(invocation_id)
        if invocation is None:
            raise self._error("ADAPTER_NOT_ACCESSIBLE", envelope)
        owned = (
            invocation.envelope.tenant_ref == envelope.tenant_ref
            and invocation.envelope.relationship_id == envelope.relationship_id
            and invocation.envelope.agent_instance_id == envelope.agent_instance_id
            and invocation.envelope.mode == envelope.mode
        )
        if not owned:
            raise self._error("ADAPTER_NOT_ACCESSIBLE", envelope)
        return invocation

    def _transition(self, invocation: AdapterInvocationV1, state: InvocationState) -> None:
        invocation.state = state
        invocation.state_version += 1
        invocation.updated_at = self._now()
        self._events.setdefault(invocation.envelope.invocation_id, []).append(
            AdapterEventV1(
                event_id=str(uuid4()),
                invocation_id=invocation.envelope.invocation_id,
                sequence=invocation.state_version,
                event_type="STATE_CHANGED",
                state=state,
                timestamp=invocation.updated_at,
                payload_digest=invocation.envelope.payload_digest,
                partial=state == InvocationState.PARTIAL,
            )
        )

    @staticmethod
    def _scope(envelope: AdapterInvocationEnvelopeV1) -> tuple[str, str, str]:
        return (envelope.tenant_ref, envelope.relationship_id, envelope.agent_instance_id)

    @staticmethod
    def _digest(payload: dict[str, Any]) -> str:
        encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode("utf-8")
        return f"sha256:{hashlib.sha256(encoded).hexdigest()}"

    @staticmethod
    def _error(
        code: str,
        envelope: AdapterInvocationEnvelopeV1,
        retryable: bool = False,
    ) -> AdapterContractError:
        return AdapterContractError(code, envelope.correlation_id, retryable)

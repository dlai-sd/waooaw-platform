"""Professional Runtime's tool-loop orchestrator: negotiation, the loop, the limits and every refusal that stops it."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.2, §4.4, §5, §6.1 and §10 (GA-R002 to GA-R021, GA-R027)
# Implements: adr/ADR-062-professional-runtime-sole-caller-and-adapter-tool-loop.md decisions 5, 6, 8, 10 and 13
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.1 (WC220-R017: the trial check)
# Constitutional basis: C-001, C-023, C-041, C-062, C-079, C-059, C-101

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Protocol

from adapter_gateway import AdapterGatewayError, AgentRuntimeAdapterGateway
from tool_catalogue import COST_RANK, ArgumentError, ToolCatalogue
from tool_handlers import ToolContext, ToolHandler, ToolOutcome
from trial_tools import MODE_UNKNOWN, TrialToolPolicy

TOOL_LOOP_VERSION = "1.1.0"
PLAIN_VERSION = "1.0.0"
TOOL_LOOP_CAPABILITY = "tool-loop"
DEFAULT_MAX_STEPS = 6
HARD_MAX_STEPS = 12
# ADR-062 decision 13: the capability carries customer facts, so it stays off where the Professional Runtime leg is not on mutual TLS.
MTLS_REQUIRED_ENVIRONMENTS = frozenset({"uat", "prod"})
_MINOR_1_1 = re.compile(r"^1\.1\.[0-9]+$")
PROSE_MINIMUM_WORDS = 4
_WORD = re.compile(r"[^\W\d_]+")
STRUCTURED_OUTPUT_KEYS = frozenset(
    {
        "ownerMessage",
        "proposals",
        "outputs",
        "understanding",
        "pieceStates",
        "goalState",
        "calibration",
        "learning",
        "plannerContext",
        "goalFlow",
        "offerConnection",
    }
)


class KillSwitchUnknownError(RuntimeError):
    """The kill switch could not be read; the loop fails closed."""


class KillSwitch(Protocol):  # pragma: no cover
    def held(self, skill_id: str, relationship_id: str) -> bool:
        """True when the Founder has set the switch for this skill or this relationship (ADR-063 section 5)."""


class ToolDeclarationSource(Protocol):  # pragma: no cover
    def tools_for(self, skill_id: str, skill_version: str, operation: str) -> dict[str, bool]: ...


class DocumentDeclarations:
    """The declarations of an admitted image (tool-declarations.v1.json), delivered through the adapter."""

    def __init__(self, document: Mapping[str, Any]) -> None:
        self._tools = {
            (entry["skillId"], entry["skillVersion"], entry["operation"]): {
                tool["tool"]: bool(tool["required"]) for tool in entry["tools"]
            }
            for entry in document.get("declarations", [])
        }

    def tools_for(self, skill_id: str, skill_version: str, operation: str) -> dict[str, bool]:
        return dict(self._tools.get((skill_id, skill_version, operation), {}))


@dataclass(frozen=True)
class ToolLoopConfig:
    environment: str
    enabled_skills: frozenset[str] = frozenset()
    max_steps: int = DEFAULT_MAX_STEPS
    mtls_on_adapter_leg: bool = False

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> ToolLoopConfig:
        skills = json.loads(environ.get("DMA_TOOL_LOOP_SKILLS", "[]") or "[]")
        steps = int(environ.get("DMA_TOOL_LOOP_MAX_STEPS", str(DEFAULT_MAX_STEPS)))
        return cls(
            environment=environ.get("WAOOAW_ENVIRONMENT", ""),
            enabled_skills=frozenset(skills),
            max_steps=max(1, min(steps, HARD_MAX_STEPS)),
            mtls_on_adapter_leg=environ.get("PR_ADAPTER_LEG_MTLS", "false").lower() == "true",
        )


def negotiate_version(
    config: ToolLoopConfig,
    descriptor: Any,
    declarations: ToolDeclarationSource,
    skill_id: str,
    skill_version: str,
    operation: str,
) -> str:
    """The schema version of the first request, which pins the invocation: there is no runtime downgrade (ADR-062 decision 10).

    1.1.0 only when the skill is switched on for the loop, the operation declares tools, and the adapter lists the capability
    and a 1.1.x minor. A required tool that cannot be served is refused here, at admission, instead of downgraded later.
    """
    declared = declarations.tools_for(skill_id, skill_version, operation)
    requires_loop = any(declared.values())
    capable = TOOL_LOOP_CAPABILITY in descriptor.capabilities and any(
        _MINOR_1_1.fullmatch(v) for v in descriptor.compatible_minor_versions
    )
    if config.environment in MTLS_REQUIRED_ENVIRONMENTS and not config.mtls_on_adapter_leg:
        if requires_loop:
            raise AdapterGatewayError("ADAPTER_TOOL_LOOP_REFUSED")
        return PLAIN_VERSION
    if declared and skill_id in config.enabled_skills and capable:
        return TOOL_LOOP_VERSION
    if requires_loop:
        raise AdapterGatewayError("ADAPTER_TOOL_LOOP_REFUSED")
    return PLAIN_VERSION


def find_owner_prose(output: Mapping[str, Any]) -> list[str]:
    """Paths of free owner prose in a terminal output (the same rule as the adapter boundary; a contract test keeps them equal)."""
    found: list[str] = []

    def walk(value: Any, path: str) -> None:
        if isinstance(value, str):
            if len(_WORD.findall(value)) >= PROSE_MINIMUM_WORDS:
                found.append(path)
        elif isinstance(value, Mapping):
            for key, child in value.items():
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(value, (list, tuple)):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    for key, child in output.items():
        if key not in STRUCTURED_OUTPUT_KEYS:
            walk(child, str(key))
    return found


class ToolLoopStore(Protocol):  # pragma: no cover
    def get_step(self, invocation_id: str, step_number: int) -> list[dict[str, Any]] | None: ...

    def record_step(self, invocation_id: str, step_number: int, results: list[dict[str, Any]], cost_rupees: float) -> None: ...

    def record_end(self, invocation_id: str, state: str, reason: str | None) -> None: ...


class InMemoryToolLoopStore:
    """Step results kept so a retried step reuses them and runs no tool twice; the durable store is the execution-state backend."""

    def __init__(self) -> None:
        self.steps: dict[tuple[str, int], list[dict[str, Any]]] = {}
        self.spend: dict[str, float] = {}
        self.ends: dict[str, tuple[str, str | None]] = {}

    def get_step(self, invocation_id: str, step_number: int) -> list[dict[str, Any]] | None:
        return self.steps.get((invocation_id, step_number))

    def record_step(self, invocation_id: str, step_number: int, results: list[dict[str, Any]], cost_rupees: float) -> None:
        self.steps[(invocation_id, step_number)] = results
        self.spend[invocation_id] = self.spend.get(invocation_id, 0.0) + cost_rupees

    def record_end(self, invocation_id: str, state: str, reason: str | None) -> None:
        self.ends[invocation_id] = (state, reason)


@dataclass
class LoopOutcome:
    state: str
    completion_reason: str | None
    steps: int
    cost_rupees: float
    view: dict[str, Any]
    result: Any = None
    evidence: list[str] = field(default_factory=list)


def _view(outcome: Any) -> dict[str, Any]:
    """The wire body of an invocation, whether the client returned it as a dict or as the adapter's own object."""
    if isinstance(outcome, Mapping):
        return dict(outcome)
    view = {
        "schemaVersion": getattr(outcome, "schema_version", PLAIN_VERSION),
        "invocationId": outcome.envelope.invocation_id,
        "state": outcome.state.value if hasattr(outcome.state, "value") else str(outcome.state),
    }
    if view["state"] == "WAITING_TOOLS":
        view.update(
            stepNumber=outcome.step_number,
            toolRequests=[dict(request) for request in outcome.tool_requests],
            continuation=outcome.continuation,
            limits=dict(outcome.limits or {}),
        )
    return view


class ToolLoopOrchestrator:
    """Drives steps 2 to 5 of the loop: it owns the step count, the deadline, the replay and every stop check."""

    def __init__(
        self,
        gateway: AgentRuntimeAdapterGateway,
        config: ToolLoopConfig,
        declarations: ToolDeclarationSource,
        handlers: Mapping[str, ToolHandler],
        kill_switch: KillSwitch,
        store: ToolLoopStore | None = None,
        now: Callable[[], datetime] | None = None,
        catalogue: ToolCatalogue | None = None,
        trial_policy: TrialToolPolicy | None = None,
    ) -> None:
        self._trial_policy = trial_policy
        self._gateway = gateway
        self._config = config
        self._declarations = declarations
        self._handlers = dict(handlers)
        self._kill_switch = kill_switch
        self._store = store or InMemoryToolLoopStore()
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._catalogue = catalogue or ToolCatalogue()

    def execute(self, activation: Any, envelope: Any, payload: dict[str, Any]) -> LoopOutcome:
        operation = str(payload.get("operation", ""))
        resolved = self._gateway.resolve_and_verify(self._config.environment, activation)
        version = negotiate_version(
            self._config, resolved.client.describe(), self._declarations, envelope.skill_id, envelope.skill_version, operation
        )
        envelope = replace(envelope, schema_version=version)
        self._require_switch_clear(envelope)
        first = _view(self._gateway.execute(self._config.environment, activation, envelope, payload))
        if version == PLAIN_VERSION:
            if first["state"] == "WAITING_TOOLS":
                raise AdapterGatewayError("ADAPTER_CONTINUATION_INVALID")
            return self._finish(activation, envelope, first, 0, 0.0, version)
        return self._loop(activation, envelope, operation, first)

    def _require_switch_clear(self, envelope: Any) -> None:
        try:
            if self._kill_switch.held(envelope.skill_id, envelope.relationship_id):
                raise AdapterGatewayError("skill_disabled")
        except KillSwitchUnknownError as error:
            raise AdapterGatewayError("kill_switch_unknown") from error

    def _loop(self, activation: Any, envelope: Any, operation: str, view: dict[str, Any]) -> LoopOutcome:
        environment, steps, spent = self._config.environment, 0, 0.0
        while view["state"] == "WAITING_TOOLS":
            invocation_id = envelope.invocation_id
            step = int(view["stepNumber"])
            limit = min(self._config.max_steps, int(view.get("limits", {}).get("maxSteps", HARD_MAX_STEPS)), HARD_MAX_STEPS)
            if self._gateway.is_stopped(envelope):
                return self._end(activation, envelope, "STOPPED", "EMERGENCY_STOP", steps, spent, view, cancel=False)
            try:
                if self._kill_switch.held(envelope.skill_id, envelope.relationship_id):
                    return self._end(activation, envelope, "CANCELLED", "KILL_SWITCH_SET", steps, spent, view)
            except KillSwitchUnknownError:
                return self._end(activation, envelope, "CANCELLED", "kill_switch_unknown", steps, spent, view)
            if step > limit:
                return self._end(activation, envelope, "FAILED", "ADAPTER_TOOL_LIMIT_REACHED", steps, spent, view)
            if self._now() >= envelope.deadline_utc():
                return self._end(activation, envelope, "FAILED", "ADAPTER_STEP_DEADLINE", steps, spent, view)
            requests = view["toolRequests"]
            declared = self._declarations.tools_for(envelope.skill_id, envelope.skill_version, operation)
            if any(request.get("tool") not in declared for request in requests):
                return self._end(activation, envelope, "FAILED", "ADAPTER_TOOL_NOT_DECLARED", steps, spent, view)
            trial_denial = self._trial_denial(envelope, declared, requests)
            if trial_denial is not None:
                return self._end(activation, envelope, "FAILED", trial_denial, steps, spent, view)
            if any(self._catalogue.looks_like_a_credential(request.get("args", {})) for request in requests):
                return self._end(activation, envelope, "FAILED", "ADAPTER_DOMAIN_INPUT_DENIED", steps, spent, view)
            results = self._store.get_step(invocation_id, step)
            if results is None:
                context = ToolContext(
                    environment=environment,
                    tenant_ref=envelope.tenant_ref,
                    relationship_id=envelope.relationship_id,
                    agent_instance_id=envelope.agent_instance_id,
                    skill_id=envelope.skill_id,
                    skill_version=envelope.skill_version,
                    operation=operation,
                    invocation_id=invocation_id,
                    step_number=step,
                    ce_decision_ref=envelope.ce_decision_ref,
                    evidence_context_ref=envelope.evidence_context_ref,
                    correlation_id=envelope.correlation_id,
                    mode=envelope.mode,
                )
                outcomes = [self._run_tool(context, request) for request in requests]
                results = [self._result(request, outcome) for request, outcome in zip(requests, outcomes, strict=True)]
                cost = sum(outcome.cost_rupees for outcome in outcomes)
                self._store.record_step(invocation_id, step, results, cost)
                spent += cost
            steps += 1
            view = _view(
                self._gateway.submit_tool_results(
                    environment,
                    activation,
                    envelope,
                    invocation_id,
                    {
                        "schemaVersion": TOOL_LOOP_VERSION,
                        "invocationId": invocation_id,
                        "stepNumber": step,
                        "continuationToken": view["continuation"]["token"],
                        "continuation": view["continuation"],
                        "toolResults": results,
                    },
                )
            )
        return self._finish(activation, envelope, view, steps, spent, TOOL_LOOP_VERSION)

    def _trial_denial(self, envelope: Any, declared: Mapping[str, bool], requests: list[dict[str, Any]]) -> str | None:
        """WC220-R017: a relationship in the trial advisory mode runs only declared, trial-safe tools. The mode comes from the platform's
        relationship state through the policy; an adapter-declared trial with no policy configured, an unknown mode and an unconfirmed or
        passed expiry all deny every tool. With no policy and no trial, nothing here changes."""
        if self._trial_policy is None:
            return MODE_UNKNOWN if envelope.mode == "TRIAL" else None
        decision = self._trial_policy.evaluate(
            envelope.relationship_id, declared, [str(request.get("tool")) for request in requests]
        )
        return None if decision.allowed else decision.reason

    def _run_tool(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        try:
            self._catalogue.validate(request)
        except ArgumentError as error:
            return ToolOutcome.refused("args_invalid", f"arguments refused at {error}")
        real = self._catalogue.real_cost_class(request["tool"], request["args"])
        if COST_RANK.get(request.get("costClass", "none"), 0) < COST_RANK[real]:
            return ToolOutcome.refused("cost_class_mismatch")
        handler = self._handlers.get(request["tool"])
        if handler is None:
            return ToolOutcome.refused("tool_not_available")
        try:
            outcome = handler.handle(context, request)
        except Exception:  # a handler failure is a result the skill can read, never an unhandled error in the loop
            return ToolOutcome(status="FAILED", error_code="tool_failed")
        return outcome

    @staticmethod
    def _result(request: Mapping[str, Any], outcome: ToolOutcome) -> dict[str, Any]:
        return {
            "id": request["id"],
            "status": outcome.status,
            "data": outcome.data,
            "costRupees": outcome.cost_rupees,
            "limitations": outcome.limitations[:20],
            "errorCode": outcome.error_code,
            # Whatever a handler says, what was read from outside WAOOAW is evidence and never an instruction (C-062).
            "untrusted": outcome.untrusted or request["tool"] == "observe.read",
        }

    def _end(
        self,
        activation: Any,
        envelope: Any,
        state: str,
        reason: str,
        steps: int,
        spent: float,
        view: dict[str, Any],
        cancel: bool = True,
    ) -> LoopOutcome:
        if cancel:
            try:
                self._gateway.cancel(self._config.environment, activation, envelope, envelope.invocation_id)
            except AdapterGatewayError:
                pass
        self._store.record_end(envelope.invocation_id, state, reason)
        return LoopOutcome(state, reason, steps, spent, view)

    def _finish(
        self, activation: Any, envelope: Any, view: dict[str, Any], steps: int, spent: float, version: str
    ) -> LoopOutcome:
        state = view["state"]
        result = None
        if state in {"SUCCEEDED", "PARTIAL"}:
            result = self._gateway.result(self._config.environment, activation, envelope, envelope.invocation_id)
            output = result.output if hasattr(result, "output") else result.get("output", {})
            if version == TOOL_LOOP_VERSION and find_owner_prose(output):
                self._store.record_end(envelope.invocation_id, "FAILED", "ADAPTER_OWNER_PROSE_REFUSED")
                raise AdapterGatewayError("ADAPTER_OWNER_PROSE_REFUSED")
        self._store.record_end(envelope.invocation_id, state, None)
        return LoopOutcome(state, None, steps, spent, view, result)

"""WC212 pack A, Professional Runtime: negotiation, the loop, its limits and every refusal that stops it."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §10 (GA-R002, R004 to R008, R012, R013, R014, R016, R017, R021)
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.1, §6.2, §7 (T4-01 to T4-03; WC220-R015, R017)
# Constitutional basis: C-001, C-023, C-041, C-062, C-071, C-079, C-059, C-101

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from adapter_gateway import (
    ActiveAdapterBinding,
    AdapterGatewayError,
    AdapterResolver,
    AgentRuntimeAdapterGateway,
    ResolvedAdapter,
)
from admission_guard import AdmissionActivationBinding
from digital_marketing import create_adapter
from runtime_contract import AdapterInvocationEnvelopeV1
from tool_catalogue import ARGUMENT_SCHEMAS, TOOLS, ArgumentError, ToolCatalogue
from tool_handlers import ToolContext, ToolOutcome
from tool_loop import (
    DocumentDeclarations,
    InMemoryToolLoopStore,
    KillSwitchUnknownError,
    ToolLoopConfig,
    ToolLoopOrchestrator,
    find_owner_prose,
    negotiate_version,
)
from trial_tools import (
    DENIED_IN_TRIAL,
    MODE_UNKNOWN,
    TRIAL_EXPIRED,
    OperationMode,
    OperationModeUnknownError,
    TrialToolPolicy,
    TrialToolSet,
    TrialToolSetInvalid,
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from extract_dma_mesh_fixtures import load_scenario  # noqa: E402

SKILL = "MARKET_RESEARCH_AND_MATURITY"
DECLARATIONS = DocumentDeclarations(
    json.loads((ROOT / "src/digital-marketing-agent/contracts/tool-declarations.v1.json").read_text())
)
OBSERVATION = {"source": "instagram.connected_media", "target": {"platform": "instagram"}, "question": "posting_rhythm"}


def payload() -> dict[str, Any]:
    return {"operation": "PUBLIC_ENRICHMENT", "observations": [OBSERVATION]}


def envelope(adapter: Any, **changes: Any) -> AdapterInvocationEnvelopeV1:
    descriptor = adapter.describe()
    values: dict[str, Any] = {
        "schema_version": "1.0.0",
        "tenant_ref": "tenant-1",
        "relationship_id": str(uuid4()),
        "agent_instance_id": str(uuid4()),
        "professional_type_id": descriptor.professional_type_id,
        "professional_version": descriptor.professional_version,
        "skill_id": SKILL,
        "skill_version": "1.0.0",
        "admission_content_digest": descriptor.admission_content_digest,
        "artifact_digest": descriptor.artifact_digest,
        "customer_contract_digest": "sha256:" + "31" * 32,
        "decision_space_version": "decision-space-7",
        "configuration_revision": "configuration-3",
        "goal_revision": "goal-4",
        "invocation_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "payload_digest": "sha256:" + hashlib.sha256(json.dumps(payload(), sort_keys=True).encode()).hexdigest(),
        "ce_decision_ref": "ce-decision-9",
        "evidence_context_ref": "evidence-context-2",
        "deadline": datetime.now(timezone.utc) + timedelta(minutes=2),
        "correlation_id": str(uuid4()),
        "mode": "LIVE",
    }
    values.update(changes)
    return AdapterInvocationEnvelopeV1(**values)


def gateway_for(client: Any) -> tuple[AgentRuntimeAdapterGateway, AdmissionActivationBinding]:
    descriptor = client.describe()
    activation = AdmissionActivationBinding(
        professional_type_id=descriptor.professional_type_id,
        professional_version=descriptor.professional_version,
        admission_state="ACTIVE",
        admission_content_digest=descriptor.admission_content_digest,
        artifact_digest=descriptor.artifact_digest,
        runtime_version="1.3.0",
        customer_contract_digest="sha256:" + "31" * 32,
    )
    binding = ActiveAdapterBinding(
        environment="demo",
        activation=activation,
        protocol_version="1.0.0",
        conformance_digest="sha256:" + "41" * 32,
        isolation_profile="ONE_ARTIFACT_PER_DEPLOYMENT",
        private_endpoint="https://adapter.internal:8443",
        workload_uri_san="spiffe://demo.waooaw.internal/workload/professional-runtime",
        audience="urn:waooaw:adapter",
    )
    resolver = AdapterResolver()
    resolver.register(ResolvedAdapter(binding, client))
    return AgentRuntimeAdapterGateway(resolver), activation


class Switch:
    def __init__(self) -> None:
        self.held_skills: set[str] = set()
        self.unknown = False

    def held(self, skill_id: str, _relationship_id: str) -> bool:
        if self.unknown:
            raise KillSwitchUnknownError
        return skill_id in self.held_skills


class Recorder:
    def __init__(self, outcome: ToolOutcome) -> None:
        self.outcome, self.calls = outcome, 0

    def handle(self, _context: ToolContext, _request: dict[str, Any]) -> ToolOutcome:
        self.calls += 1
        return replace(self.outcome)


def replay_handlers() -> dict[str, Recorder]:
    observed = load_scenario(ROOT, 1, 1)["rs"]
    return {
        "context.read": Recorder(
            ToolOutcome(data={"facts": [{"key": "posting_rhythm", "value": "weekly", "provenance": "OWNER_SAID"}]})
        ),
        "observe.read": Recorder(
            ToolOutcome(
                data={
                    "status": observed["status"],
                    "observedAt": observed["observedAt"],
                    "facts": [{**f, "evidence": "obs:" + f["key"]} for f in observed["facts"]],
                },
                cost_rupees=0.4,
            )
        ),
    }


def orchestrator(
    client: Any,
    *,
    skills: frozenset[str] = frozenset({SKILL}),
    environment: str = "demo",
    switch: Switch | None = None,
    handlers: Any = None,
    **kwargs: Any,
) -> tuple[ToolLoopOrchestrator, AdmissionActivationBinding, Any]:
    gateway, activation = gateway_for(client)
    config = ToolLoopConfig(environment="demo", enabled_skills=skills, **kwargs)
    config = replace(config, environment=environment) if environment != "demo" else config
    store = InMemoryToolLoopStore()
    return (
        ToolLoopOrchestrator(gateway, config, DECLARATIONS, handlers or replay_handlers(), switch or Switch(), store=store),
        activation,
        store,
    )


class ScriptedClient:
    """An adapter that answers with scripted views, to test what Professional Runtime does around them."""

    def __init__(self, views: list[dict[str, Any]]) -> None:
        self._real = create_adapter()
        self.views, self.submitted, self.cancelled = list(views), [], 0

    def describe(self) -> Any:
        return self._real.describe()

    def execute(self, _envelope: Any, _payload: dict[str, Any]) -> dict[str, Any]:
        return self.views.pop(0)

    def submit_tool_results(self, _envelope: Any, _invocation_id: str, request: dict[str, Any]) -> dict[str, Any]:
        self.submitted.append(request)
        return self.views.pop(0)

    def cancel(self, _envelope: Any, _invocation_id: str) -> None:
        self.cancelled += 1

    def result(self, _envelope: Any, invocation_id: str) -> dict[str, Any]:
        return {"invocationId": invocation_id, "output": getattr(self, "output", {})}


def waiting(step: int, tools: tuple[str, ...] = ("observe.read",), invocation_id: str = "i", limit: int = 6) -> dict[str, Any]:
    args = {
        "observe.read": {
            "source": "site.audit",
            "target": {"url": "https://example.org"},
            "question": "site_speed",
            "purpose": "customer_profiling",
        },
        "context.read": {"kinds": ["facts"]},
        "llm.complete": {},
    }
    groups = {"observe.read": "C", "context.read": "B", "llm.complete": "D"}
    return {
        "schemaVersion": "1.1.0",
        "invocationId": invocation_id,
        "state": "WAITING_TOOLS",
        "stepNumber": step,
        "toolRequests": [
            {
                "id": f"tr_s{step}{index}",
                "group": groups[tool],
                "tool": tool,
                "args": args[tool],
                "costClass": "read",
                "purpose": "p",
                "required": False,
            }
            for index, tool in enumerate(tools)
        ],
        "continuation": {"token": f"ct_{step:08d}", "stateDigest": "sha256:" + "0" * 64, "state": {}},
        "limits": {"maxSteps": limit, "maxToolRequestsPerStep": 8},
    }


def done(state: str = "SUCCEEDED") -> dict[str, Any]:
    return {"schemaVersion": "1.1.0", "invocationId": "i", "state": state}


# --- negotiation (GA-R002, GA-R006, GA-R007, GA-R014) ----------------------------------------------------------------
class Descriptor:
    def __init__(self, capabilities: tuple[str, ...], minors: tuple[str, ...]) -> None:
        self.capabilities, self.compatible_minor_versions = capabilities, minors


@pytest.mark.parametrize(
    ("capabilities", "minors", "skills", "expected"),
    [
        (("tool-loop",), ("1.0.0", "1.1.0"), {SKILL}, "1.1.0"),
        (("tool-loop",), ("1.0.0",), {SKILL}, "1.0.0"),
        ((), ("1.0.0", "1.1.0"), {SKILL}, "1.0.0"),
        (("tool-loop",), ("1.0.0", "1.1.0"), set(), "1.0.0"),
    ],
)
def test_1_1_0_is_sent_only_when_the_skill_is_on_the_adapter_lists_the_capability_and_a_minor(
    capabilities: tuple[str, ...], minors: tuple[str, ...], skills: set[str], expected: str
) -> None:
    config = ToolLoopConfig(environment="demo", enabled_skills=frozenset(skills))
    assert (
        negotiate_version(config, Descriptor(capabilities, minors), DECLARATIONS, SKILL, "1.0.0", "PUBLIC_ENRICHMENT") == expected
    )


def test_an_operation_with_no_declared_tools_is_always_1_0_0() -> None:
    config = ToolLoopConfig(environment="demo", enabled_skills=frozenset({SKILL}))
    assert (
        negotiate_version(config, Descriptor(("tool-loop",), ("1.1.0",)), DECLARATIONS, SKILL, "1.0.0", "INDUCTION_TURN")
        == "1.0.0"
    )


REQUIRED = DocumentDeclarations(
    {
        "declarations": [
            {"skillId": SKILL, "skillVersion": "1.0.0", "operation": "X", "tools": [{"tool": "observe.read", "required": True}]}
        ]
    }
)


def test_a_required_tool_against_an_adapter_without_the_loop_is_refused_at_admission_with_no_downgrade() -> None:
    config = ToolLoopConfig(environment="demo", enabled_skills=frozenset({SKILL}))
    with pytest.raises(AdapterGatewayError, match="ADAPTER_TOOL_LOOP_REFUSED"):
        negotiate_version(config, Descriptor((), ("1.0.0",)), REQUIRED, SKILL, "1.0.0", "X")
    with pytest.raises(AdapterGatewayError, match="ADAPTER_TOOL_LOOP_REFUSED"):
        negotiate_version(
            replace(config, enabled_skills=frozenset()), Descriptor(("tool-loop",), ("1.1.0",)), REQUIRED, SKILL, "1.0.0", "X"
        )


@pytest.mark.parametrize("environment", ["uat", "prod"])
def test_the_loop_is_refused_in_uat_and_production_while_the_adapter_leg_is_not_on_mutual_tls(environment: str) -> None:
    descriptor = Descriptor(("tool-loop",), ("1.0.0", "1.1.0"))
    config = ToolLoopConfig(environment=environment, enabled_skills=frozenset({SKILL}))
    assert negotiate_version(config, descriptor, DECLARATIONS, SKILL, "1.0.0", "PUBLIC_ENRICHMENT") == "1.0.0"
    with pytest.raises(AdapterGatewayError, match="ADAPTER_TOOL_LOOP_REFUSED"):
        negotiate_version(config, descriptor, REQUIRED, SKILL, "1.0.0", "X")
    assert (
        negotiate_version(
            replace(config, mtls_on_adapter_leg=True), descriptor, DECLARATIONS, SKILL, "1.0.0", "PUBLIC_ENRICHMENT"
        )
        == "1.1.0"
    )


def test_the_configuration_reads_the_setting_and_caps_the_steps(monkeypatch: pytest.MonkeyPatch) -> None:
    config = ToolLoopConfig.from_environ(
        {"DMA_TOOL_LOOP_SKILLS": json.dumps([SKILL]), "DMA_TOOL_LOOP_MAX_STEPS": "99", "WAOOAW_ENVIRONMENT": "demo"}
    )
    assert config.enabled_skills == {SKILL} and config.max_steps == 12 and config.mtls_on_adapter_leg is False
    assert ToolLoopConfig.from_environ({}).enabled_skills == frozenset()


# --- the loop against the real DMA adapter (GA-R016: the replayed walkthrough) ---------------------------------------------
def test_the_replayed_profiling_walkthrough_completes_through_two_tool_steps_with_no_live_provider() -> None:
    adapter = create_adapter()
    loop, activation, store = orchestrator(adapter)
    request = envelope(adapter)
    outcome = loop.execute(activation, request, payload())
    assert outcome.state == "SUCCEEDED" and outcome.steps == 1 and outcome.cost_rupees == pytest.approx(0.4)
    output = outcome.result.output
    assert output["ownerMessage"]["observed"][0]["code"] == "fact.said"
    results = store.steps[(request.invocation_id, 1)]
    assert {r["id"]: r["untrusted"] for r in results} == {"tr_s1c": False, "tr_s1o1": True}
    assert store.ends[request.invocation_id] == ("SUCCEEDED", None)


def test_a_1_0_0_request_runs_as_before_and_never_waits() -> None:
    adapter = create_adapter()
    loop, activation, _ = orchestrator(adapter, skills=frozenset())
    request = envelope(adapter)
    outcome = loop.execute(activation, request, {"operation": "PUBLIC_ENRICHMENT", "facts": []})
    assert outcome.state == "SUCCEEDED" and outcome.steps == 0
    scripted = ScriptedClient([waiting(1)])
    loop, activation, _ = orchestrator(scripted, skills=frozenset())
    with pytest.raises(AdapterGatewayError, match="ADAPTER_CONTINUATION_INVALID"):
        loop.execute(activation, envelope(scripted), payload())


# --- the limits and stops --------------------------------------------------------------------------------------------
def test_the_step_limit_ends_the_invocation_failed_on_step_seven_of_six() -> None:
    """GA-R007."""
    scripted = ScriptedClient([waiting(step) for step in range(1, 8)])
    loop, activation, store = orchestrator(scripted)
    request = envelope(scripted)
    outcome = loop.execute(activation, request, payload())
    assert (outcome.state, outcome.completion_reason, outcome.steps) == ("FAILED", "ADAPTER_TOOL_LIMIT_REACHED", 6)
    assert scripted.cancelled == 1 and store.ends[request.invocation_id][0] == "FAILED"


def test_a_step_that_would_cross_the_deadline_ends_failed() -> None:
    """GA-R008, with a fake clock."""
    scripted = ScriptedClient([waiting(1), waiting(2)])
    gateway, activation = gateway_for(scripted)
    clock = {"now": datetime.now(timezone.utc)}
    request = envelope(scripted, deadline=clock["now"] + timedelta(seconds=30))
    handlers = replay_handlers()
    original = handlers["observe.read"].handle

    def advance(context: ToolContext, call: dict[str, Any]) -> ToolOutcome:
        clock["now"] += timedelta(seconds=31)
        return original(context, call)

    handlers["observe.read"].handle = advance  # type: ignore[method-assign]
    loop = ToolLoopOrchestrator(
        gateway, ToolLoopConfig("demo", frozenset({SKILL})), DECLARATIONS, handlers, Switch(), now=lambda: clock["now"]
    )
    outcome = loop.execute(activation, request, payload())
    assert (outcome.state, outcome.completion_reason) == ("FAILED", "ADAPTER_STEP_DEADLINE")


def test_a_request_for_an_undeclared_tool_ends_failed_and_runs_no_tool() -> None:
    """GA-R004: the operation declares context.read and observe.read only."""
    scripted = ScriptedClient([waiting(1, ("observe.read", "llm.complete"))])
    handlers = replay_handlers()
    loop, activation, _ = orchestrator(scripted, handlers=handlers)
    outcome = loop.execute(activation, envelope(scripted), payload())
    assert (outcome.state, outcome.completion_reason) == ("FAILED", "ADAPTER_TOOL_NOT_DECLARED")
    assert all(handler.calls == 0 for handler in handlers.values())


def test_a_kill_switch_set_mid_loop_stops_the_loop_at_the_next_step_and_fails_closed() -> None:
    """GA-R019 (and ADR-063 section 5)."""
    switch = Switch()
    scripted = ScriptedClient([waiting(1), waiting(2)])
    handlers = replay_handlers()
    first = handlers["observe.read"].handle

    def set_switch(context: ToolContext, call: dict[str, Any]) -> ToolOutcome:
        switch.held_skills.add(SKILL)
        return first(context, call)

    handlers["observe.read"].handle = set_switch  # type: ignore[method-assign]
    loop, activation, _store = orchestrator(scripted, switch=switch, handlers=handlers)
    request = envelope(scripted)
    outcome = loop.execute(activation, request, payload())
    assert (outcome.state, outcome.completion_reason, outcome.steps) == ("CANCELLED", "KILL_SWITCH_SET", 1)
    assert handlers["observe.read"].calls == 1 and scripted.cancelled == 1

    held = Switch()
    held.held_skills.add(SKILL)
    refused, activation, _ = orchestrator(ScriptedClient([waiting(1)]), switch=held)
    with pytest.raises(AdapterGatewayError, match="skill_disabled"):
        refused.execute(activation, envelope(create_adapter()), payload())
    unknown = Switch()
    unknown.unknown = True
    closed, activation, _ = orchestrator(ScriptedClient([waiting(1)]), switch=unknown)
    with pytest.raises(AdapterGatewayError, match="kill_switch_unknown"):
        closed.execute(activation, envelope(create_adapter()), payload())


def test_an_emergency_stop_stops_dispatching_tools_at_once() -> None:
    """GA-R012."""
    scripted = ScriptedClient([waiting(1), waiting(2)])
    handlers = replay_handlers()
    loop, activation, _ = orchestrator(scripted, handlers=handlers)
    request = envelope(scripted)
    barrier = (request.tenant_ref, request.relationship_id, request.agent_instance_id)
    first_view = scripted.views.pop(0)

    def stop_after_start(_envelope: Any, _payload: dict[str, Any]) -> dict[str, Any]:
        loop._gateway._stop_barriers[barrier] = "stop-evidence-1"
        return first_view

    scripted.execute = stop_after_start  # type: ignore[method-assign]
    outcome = loop.execute(activation, request, payload())
    assert (outcome.state, outcome.completion_reason) == ("STOPPED", "EMERGENCY_STOP")
    assert all(handler.calls == 0 for handler in handlers.values()) and scripted.cancelled == 0


def test_a_retried_step_reuses_its_stored_results_and_runs_no_tool_twice() -> None:
    """GA-R005 (Professional Runtime half)."""
    scripted = ScriptedClient([waiting(1), done()])
    handlers = replay_handlers()
    loop, activation, store = orchestrator(scripted, handlers=handlers)
    request = envelope(scripted)
    store.steps[(request.invocation_id, 1)] = [
        {"id": "tr_s10", "status": "OK", "data": {}, "costRupees": 0, "limitations": [], "errorCode": None, "untrusted": True}
    ]
    scripted.views[0]["invocationId"] = request.invocation_id
    loop.execute(activation, request, payload())
    assert handlers["observe.read"].calls == 0 and scripted.submitted[0]["toolResults"][0]["id"] == "tr_s10"


# --- tools: closed arguments, own pricing, untrusted results (GA-R013, GA-R014) ---------------------------------------------
def test_every_tool_argument_schema_is_closed_and_refuses_an_unknown_property() -> None:
    catalogue = ToolCatalogue()
    samples = {
        "observe.read": {"source": "site.audit", "target": {}, "question": "site_speed", "purpose": "customer_profiling"},
        "llm.complete": {"promptLayers": {"L4": "skill_prompt@1"}, "tier": "mid", "input": {"text": "x", "language": "en"}},
        "media.estimate": {"kind": "image", "count": 1, "rung": "preview"},
        "media.render": {
            "rung": "preview",
            "kind": "image",
            "count": 1,
            "brief": {"artifactId": str(uuid4()), "digest": "a" * 64},
            "rights": {"usesPersonLikeness": False},
        },
        "policy.check": {"kind": "POST_CAPTION", "channel": "facebook", "content": {"language": "en", "text": "x"}},
        "credit.estimate": {"items": [{"componentId": "media.image", "units": 2}]},
        "context.read": {"kinds": ["facts"]},
        "ledger.read": {"skill": "X"},
        "contact.read": {"contactId": "c1"},
    }
    assert set(samples) == set(ARGUMENT_SCHEMAS)
    for tool, args in samples.items():
        catalogue.validate({"tool": tool, "args": args})
        with pytest.raises(ArgumentError):
            catalogue.validate({"tool": tool, "args": {**args, "extra": 1}})
    with pytest.raises(ArgumentError):
        catalogue.validate({"tool": "publish.post", "args": {}})


def test_a_credential_looking_argument_ends_the_invocation_and_no_tool_runs() -> None:
    scripted = ScriptedClient([waiting(1)])
    scripted.views[0]["toolRequests"][0]["args"]["target"] = {"note": "api_" + "key=" + "abcdef123456"}
    handlers = replay_handlers()
    loop, activation, _ = orchestrator(scripted, handlers=handlers)
    outcome = loop.execute(activation, envelope(scripted), payload())
    assert (outcome.state, outcome.completion_reason) == ("FAILED", "ADAPTER_DOMAIN_INPUT_DENIED")
    assert all(handler.calls == 0 for handler in handlers.values())


def test_the_platform_prices_every_request_and_a_lower_cost_class_than_the_real_one_is_refused() -> None:
    """GA-R014."""
    scripted = ScriptedClient([waiting(1, ("llm.complete",)), done()])
    scripted.views[0]["toolRequests"][0]["args"] = {
        "promptLayers": {"L4": "skill_prompt@1"},
        "tier": "frontier",
        "input": {"text": "x", "language": "en"},
    }
    scripted.views[0]["toolRequests"][0]["costClass"] = "model_local"
    handlers = {**replay_handlers(), "llm.complete": Recorder(ToolOutcome())}
    declarations = DocumentDeclarations(
        {
            "declarations": [
                {
                    "skillId": SKILL,
                    "skillVersion": "1.0.0",
                    "operation": "PUBLIC_ENRICHMENT",
                    "tools": [{"tool": "llm.complete", "required": False}],
                }
            ]
        }
    )
    gateway, activation = gateway_for(scripted)
    loop = ToolLoopOrchestrator(gateway, ToolLoopConfig("demo", frozenset({SKILL})), declarations, handlers, Switch())
    loop.execute(activation, envelope(scripted), payload())
    sent = scripted.submitted[0]["toolResults"][0]
    assert sent["status"] == "REFUSED" and sent["errorCode"] == "cost_class_mismatch" and handlers["llm.complete"].calls == 0


def test_a_tool_with_no_handler_is_refused_not_failed_and_a_handler_failure_is_a_result() -> None:
    scripted = ScriptedClient([waiting(1, ("context.read", "observe.read")), done()])

    class Broken:
        def handle(self, *_args: Any) -> ToolOutcome:
            raise RuntimeError("boom")

    loop, activation, _ = orchestrator(scripted, handlers={"observe.read": Broken()})
    loop.execute(activation, envelope(scripted), payload())
    by_id = {r["id"]: r for r in scripted.submitted[0]["toolResults"]}
    assert by_id["tr_s10"]["errorCode"] == "tool_not_available" and by_id["tr_s11"]["errorCode"] == "tool_failed"
    assert by_id["tr_s11"]["untrusted"] is True


def test_observed_content_is_always_marked_untrusted_whatever_the_handler_says() -> None:
    """GA-R013 (the loop half; the prompt composer half is pack D)."""
    scripted = ScriptedClient([waiting(1), done()])
    loop, activation, _ = orchestrator(scripted)
    loop.execute(activation, envelope(scripted), payload())
    assert scripted.submitted[0]["toolResults"][0]["untrusted"] is True


# --- the second line of defence against owner prose (GA-R021) ---------------------------------------------------------------
def test_a_result_that_carries_free_owner_prose_is_refused_and_the_owner_receives_nothing() -> None:
    scripted = ScriptedClient([done()])
    scripted.output = {"kind": "X", "opening": "Here is what I already found about your business.", "sideEffects": []}  # type: ignore[attr-defined]
    loop, activation, store = orchestrator(scripted)
    request = envelope(scripted)
    with pytest.raises(AdapterGatewayError, match="ADAPTER_OWNER_PROSE_REFUSED"):
        loop.execute(activation, request, payload())
    assert store.ends[request.invocation_id] == ("FAILED", "ADAPTER_OWNER_PROSE_REFUSED")


def test_the_prose_rule_is_the_same_in_both_images() -> None:
    from digital_marketing.owner_message import find_owner_prose as adapter_rule

    for output in (
        {
            "kind": "X",
            "proposals": [{"title": "Here is a long sentence about things"}],
            "ownerMessage": {"x": "four words are here"},
        },
        {"opening": "Here is what I already found"},
        {"nested": {"list": ["short", "one two three four"]}},
        {"kind": "INDUCTION_TURN", "summaryState": "READY", "withheld": [{"code": "LAWFUL_BASIS_NOT_DECIDED"}]},
        {
            "kind": "INDUCTION_TURN",
            "outputs": [{"fallback": [{"type": "TEXT", "data": {"text": "Two of twelve pieces are in place."}}]}],
            "understanding": {"unrouted": [{"quote": "this is a long free sentence"}]},
            "pieceStates": {"fee": {"state": "TOLD", "value": "about eight hundred rupees"}},
        },
    ):
        assert find_owner_prose(output) == adapter_rule(output)


# --- the trial check of the loop (WC220-R015, R017; T4-01 to T4-03) -------------------------------------------------------------------
TRIAL_DOCUMENT = json.loads((ROOT / "src/digital-marketing-agent/contracts/trial-tools.v1.json").read_text(encoding="utf-8"))
TRIAL_SET = TrialToolSet.from_document(TRIAL_DOCUMENT)
TRIAL_SAFE = {"context.read", "observe.read", "ledger.read", "llm.complete", "policy.check", "credit.estimate"}
EVERY_TOOL = DocumentDeclarations(
    {
        "declarations": [
            {
                "skillId": SKILL,
                "skillVersion": "1.0.0",
                "operation": "PUBLIC_ENRICHMENT",
                "tools": [{"tool": tool, "required": False} for tool in TOOLS],
            }
        ]
    }
)


def in_a_trial(days: float = 14) -> OperationMode:
    return OperationMode("TRIAL_ADVISORY", datetime.now(timezone.utc) + timedelta(days=days))


class Modes:
    """The authoritative operation mode of the relationship, one state per step (the last repeats), or an error."""

    def __init__(self, *states: Any) -> None:
        self.states, self.calls = list(states), 0

    def resolve(self, _relationship_id: str) -> OperationMode:
        state = self.states[min(self.calls, len(self.states) - 1)]
        self.calls += 1
        if isinstance(state, Exception):
            raise state
        return state


def trial_loop(
    client: Any, modes: Modes, declarations: DocumentDeclarations = EVERY_TOOL
) -> tuple[ToolLoopOrchestrator, Any, dict[str, Recorder]]:
    gateway, activation = gateway_for(client)
    handlers = replay_handlers()
    loop = ToolLoopOrchestrator(
        gateway,
        ToolLoopConfig("demo", frozenset({SKILL})),
        declarations,
        handlers,
        Switch(),
        store=InMemoryToolLoopStore(),
        trial_policy=TrialToolPolicy(TRIAL_SET, modes),
    )
    return loop, activation, handlers


def asking_for(tool: str, step: int = 1) -> dict[str, Any]:
    view = waiting(step, ("context.read",))
    view["toolRequests"][0].update(tool=tool, args={})
    return view


@pytest.mark.parametrize("tool", sorted(TOOLS))
def test_t4_01_in_a_trial_only_the_declared_trial_safe_tools_run_and_every_other_tool_is_denied(tool: str) -> None:
    scripted = ScriptedClient([asking_for(tool), done()])
    loop, activation, handlers = trial_loop(scripted, Modes(in_a_trial()))
    outcome = loop.execute(activation, envelope(scripted), payload())
    if tool in TRIAL_SAFE:
        assert (outcome.state, outcome.completion_reason) == ("SUCCEEDED", None) and scripted.cancelled == 0
    else:
        assert (outcome.state, outcome.completion_reason) == ("FAILED", DENIED_IN_TRIAL)
        assert all(handler.calls == 0 for handler in handlers.values()) and scripted.cancelled == 1


def test_t4_01_for_every_declared_operation_exactly_what_it_declares_and_the_trial_allows_is_allowed() -> None:
    policy = TrialToolPolicy(TRIAL_SET, Modes(in_a_trial()))
    entries = json.loads((ROOT / "src/digital-marketing-agent/contracts/tool-declarations.v1.json").read_text(encoding="utf-8"))[
        "declarations"
    ]
    assert entries
    for entry in entries:
        declared = {item["tool"]: bool(item["required"]) for item in entry["tools"]}
        assert policy.allowed_tools(declared) == frozenset(declared) & TRIAL_SAFE
        for tool in TOOLS:
            decision = policy.evaluate("relationship", declared, [tool])
            assert decision.allowed == (tool in declared and tool in TRIAL_SAFE)
            assert decision.allowed or decision.reason == DENIED_IN_TRIAL


def test_t4_01_a_tool_that_is_trial_safe_but_not_declared_for_the_operation_is_still_not_declared() -> None:
    scripted = ScriptedClient([waiting(1, ("llm.complete",))])
    loop, activation, _ = trial_loop(scripted, Modes(in_a_trial()), DECLARATIONS)
    outcome = loop.execute(activation, envelope(scripted), payload())
    assert (outcome.state, outcome.completion_reason) == ("FAILED", "ADAPTER_TOOL_NOT_DECLARED")


def test_t4_02_the_trial_tool_file_names_only_catalogue_tools_and_denies_everything_else_by_default() -> None:
    assert TRIAL_DOCUMENT["defaultForUnlisted"] == "DENY" and set(TRIAL_DOCUMENT["trialSafeTools"]) == TRIAL_SAFE <= set(TOOLS)
    for tool in ("contact.read", "media.estimate", "media.render"):
        assert not TRIAL_SET.allows(tool)
    with pytest.raises(TrialToolSetInvalid, match="UNKNOWN_TOOL"):
        TrialToolSet.from_document({**TRIAL_DOCUMENT, "trialSafeTools": [*TRIAL_DOCUMENT["trialSafeTools"], "net.post"]})
    with pytest.raises(TrialToolSetInvalid, match="DEFAULT_NOT_DENY"):
        TrialToolSet.from_document({**TRIAL_DOCUMENT, "defaultForUnlisted": "ALLOW"})
    with pytest.raises(TrialToolSetInvalid, match="DENIED_INVALID"):
        TrialToolSet.from_document({**TRIAL_DOCUMENT, "deniedInTrial": [{"tool": "context.read", "reason": "x"}]})


def test_t4_02_there_is_no_goal_calculator_tool_and_an_unlisted_tool_is_denied_in_trial() -> None:
    # D14: goals are judged by reasoning, not by a funnel calculation, so no goal calculator tool exists to be allowed.
    assert not TRIAL_SET.allows("goal.calculate")
    assert TRIAL_DOCUMENT["futureTrialSafeTools"] == []
    assert not TrialToolSet.from_document(TRIAL_DOCUMENT, catalogue=[*TOOLS, "goal.calculate"]).allows("goal.calculate")


@pytest.mark.parametrize(
    ("state", "reason"),
    [
        (OperationMode(None), MODE_UNKNOWN),
        (OperationMode("SOMETHING_ELSE", datetime.now(timezone.utc) + timedelta(days=1)), MODE_UNKNOWN),
        (OperationMode("TRIAL_ADVISORY", None), MODE_UNKNOWN),
        (OperationMode("TRIAL_ADVISORY", datetime.now(timezone.utc) - timedelta(seconds=1)), TRIAL_EXPIRED),
        (OperationModeUnknownError("not readable"), MODE_UNKNOWN),
        (RuntimeError("the platform is down"), MODE_UNKNOWN),
    ],
)
def test_t4_03_an_unknown_mode_an_unconfirmed_expiry_or_an_expired_trial_denies_every_tool_even_a_read(
    state: Any, reason: str
) -> None:
    scripted = ScriptedClient([asking_for("context.read"), done()])
    loop, activation, handlers = trial_loop(scripted, Modes(state))
    outcome = loop.execute(activation, envelope(scripted), payload())
    assert (outcome.state, outcome.completion_reason) == ("FAILED", reason)
    assert all(handler.calls == 0 for handler in handlers.values())


def test_t4_03_the_mode_is_read_again_at_every_step_so_a_trial_that_ends_mid_loop_stops_at_the_next_step() -> None:
    scripted = ScriptedClient([asking_for("context.read", 1), asking_for("context.read", 2), done()])
    expired = OperationMode("TRIAL_ADVISORY", datetime.now(timezone.utc) - timedelta(seconds=1))
    loop, activation, _ = trial_loop(scripted, Modes(in_a_trial(), expired))
    outcome = loop.execute(activation, envelope(scripted), payload())
    assert (outcome.state, outcome.completion_reason, outcome.steps) == ("FAILED", TRIAL_EXPIRED, 1)


def test_a_hired_relationship_is_not_restricted_by_the_trial_check() -> None:
    scripted = ScriptedClient([asking_for("contact.read"), done()])
    loop, activation, _ = trial_loop(scripted, Modes(OperationMode("ACTIVE_BOUNDED")))
    assert loop.execute(activation, envelope(scripted), payload()).state == "SUCCEEDED"


def test_an_adapter_declared_trial_with_no_trial_policy_configured_fails_closed() -> None:
    scripted = ScriptedClient([waiting(1)])
    handlers = replay_handlers()
    loop, activation, _ = orchestrator(scripted, handlers=handlers)
    outcome = loop.execute(activation, envelope(scripted, mode="TRIAL"), payload())
    assert (outcome.state, outcome.completion_reason) == ("FAILED", MODE_UNKNOWN)
    assert all(handler.calls == 0 for handler in handlers.values())

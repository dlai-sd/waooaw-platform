# Architecture-Asset: as-implemented-reference-architecture.md#12.5 | findings F8 | story S9 | WC236-R019 | converted to desired-behaviour assertions
"""WC-236 R019 (Professional Runtime): emergency stop during inference, then release.

Converted from the diagnostic batch 1 characterisation tests (evidence: validation/evidence/wc236/diag-batch1-stop-release.md) into assertions of the
desired behaviour: the planner and the employed turn read the current effective stop state live, a stop before dispatch is settled at zero and a stop
after it is kept for reconciliation, and the adapter barrier is set by the emergency-stop router.
Select with: pytest -k wc236_diag (the repository runs pytest with --strict-markers, so the selector is the file name, not a marker).
No network and no provider: the AIR reply is a stub; the spend port is in memory and records every call.
"""

from __future__ import annotations

import ast
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from adapter_gateway import AgentRuntimeAdapterGateway
from intelligence.wiring import RuntimeKillSwitch
from planner_declaration import PlannerDeclaration
from tool_catalogue import TOOLS
from tool_handlers.inference import InferenceToolHandler
from tool_loop import DocumentDeclarations
from trial_model_pass import PassGrant, ReservedEstimate, TrialPassGeneration
from trial_planner import TurnPlanner, Wake
from trial_planner_runtime import BpStopPort, TenantScope, ToolHandlerModel
from trial_ports import AskCandidate, ObservationResult, ObservedFact, ObserveTarget, PlannerContext
from trial_replay import (
    InMemoryChase,
    InMemoryFacts,
    InMemoryObservationPort,
    InMemorySpendPort,
    InMemoryStrip,
    InMemoryTimeline,
    StaticContexts,
)
from trial_tools import TrialToolSet

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
CONTRACTS = SRC / "digital-marketing-agent" / "contracts"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000a1"
TENANT = "7d0c1b6e-0000-4000-8000-000000000001"


def _bound_scope(stopped: bool = False) -> TenantScope:
    scope = TenantScope()
    scope.bind(
        SimpleNamespace(
            tenant_id=TENANT,
            relationship_id=RELATIONSHIP,
            agent_instance_id="agent-1",
            skill_id="CUSTOMER_PROFILING",
            skill_version="1.0.0",
            stopped=stopped,
            relationship_lifecycle="TRIAL_ACTIVE",
            engagement_mode="TRIAL",
            constitutional_decision_ref="d",
            constitutional_evidence_ref="e",
            actor_id="actor-1",
            actor_role="OWNER",
            mandate_id="11111111-1111-4111-8111-111111111111",
            mandate_digest="sha256:" + "a" * 64,
        ),
        "exec-1",
    )
    return scope


class RecordingSpend(InMemorySpendPort):
    """The in-memory trial lot, plus the exact `actual_paise` each release was given (the in-memory port clamps it to the hold),
    and the paise of every reservation made while `stopped` reads True (the test sets it at the moment the stop lands)."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.releases: list[tuple[str, int, int]] = []
        self.stopped = False
        self.reserved_after_stop: list[int] = []

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> Any:
        if self.stopped:
            self.reserved_after_stop.append(paise)
        return super().reserve(relationship_id, turn_id, paise)

    def release(self, reservation: Any, actual_paise: int) -> None:
        self.releases.append((reservation.reservation_id, reservation.paise, actual_paise))
        super().release(reservation, actual_paise)


class StoppedAirGateway:
    """AIR's answer to a generation that meets a dispatch stop: HTTP 423 GENERATION_STOPPED with whether the provider was reached
    (conversation_generation._execute)."""

    def __init__(self, status: int = 423, code: str = "GENERATION_STOPPED", execution_occurred: bool | None = None) -> None:
        self.status, self.code, self.calls, self.execution_occurred = status, code, 0, execution_occurred

    async def generate(self, trusted: Any, key: Any, payload: dict[str, Any]) -> httpx.Response:
        self.calls += 1
        body: dict[str, Any] = {"code": self.code}
        if self.execution_occurred is not None:
            body["executionOccurred"] = self.execution_occurred
        return httpx.Response(self.status, json=body)


class Bridge:
    def call(self, coroutine: Any) -> Any:
        return asyncio.run(coroutine)


class GrantingPasses:
    """A pass source that always issues the one-turn pass (BP mint is not the mechanism under test)."""

    def __init__(self) -> None:
        self.grants: list[PassGrant] = []

    def enabled(self) -> bool:
        return True

    def grant_for(
        self, relationship_id: str, turn_id: str, step_index: int, repairs: int, reservation_id: str, reserved_paise: int
    ) -> PassGrant:
        grant = PassGrant(
            relationship_id,
            turn_id,
            reservation_id,
            reserved_paise,
            max(1, step_index + 1),
            f"tr_planner{repairs}",
            "22222222-2222-4222-8222-222222222222",
            {"mandateId": "p1"},
            reserved_paise,
        )
        self.grants.append(grant)
        return grant


def _model_over_stopped_air(spend: RecordingSpend, reserve: int, gateway: StoppedAirGateway) -> ToolHandlerModel:
    scope = _bound_scope()
    handler = InferenceToolHandler(
        TrialPassGeneration(gateway, Bridge(), scope.turn), ReservedEstimate(), lambda context, refs: [], enabled=True
    )
    return ToolHandlerModel(
        handler, spend, scope, "demo", layer="skill_trial_planner@1", tier="mid", reserve_paise=reserve, passes=GrantingPasses()
    )


@pytest.mark.parametrize("reserve", [540, 70])
def test_r019_a_stop_before_dispatch_releases_the_hold_at_zero_because_no_execution_occurred(reserve: int) -> None:
    """R019 (S4). DESIRED: when AIR says the stop landed before any provider call (`executionOccurred` false) the model call is refused without a
    charge: the hold goes back at zero, it is neither the full reserve nor left reserved, and the planner falls back to its code scorer (None)."""
    spend = RecordingSpend()
    gateway = StoppedAirGateway(execution_occurred=False)
    model = _model_over_stopped_air(spend, reserve, gateway)
    assert model.propose({"relationshipId": RELATIONSHIP, "runId": "r1", "stepIndex": 0}) is None
    assert gateway.calls == 1 and spend.reserve_calls == 1
    assert [(paid, held) for _, held, paid in spend.releases] == [(0, reserve)]
    assert list(spend.settled.values()) == [0]


@pytest.mark.parametrize("execution_occurred", [True, None])
def test_r019_a_stop_after_the_provider_started_or_an_answer_that_does_not_say_keeps_the_hold_for_reconciliation(
    execution_occurred: bool | None,
) -> None:
    """R019 (S4). DESIRED: a stop after the provider started (or an answer that does not say) is an unknown outcome: the hold is neither released as
    unspent nor charged at the full reserve; it stays RESERVED for reconciliation by its original reservation identity."""
    spend = RecordingSpend()
    model = _model_over_stopped_air(spend, 540, StoppedAirGateway(execution_occurred=execution_occurred))
    with pytest.raises(TimeoutError):
        model.propose({"relationshipId": RELATIONSHIP, "runId": "r1", "stepIndex": 0})
    assert spend.releases == [] and spend.settled == {}
    assert len(spend.reservations) == 1


def test_r019_read_words_after_a_stop_before_dispatch_returns_none_and_releases_the_hold_at_zero() -> None:
    """R019 (S4). DESIRED: the free-text reader path (`read_words`, reserve 70) returns None after a stop before dispatch and the hold goes back at zero."""
    spend = RecordingSpend()
    model = _model_over_stopped_air(spend, 70, StoppedAirGateway(execution_occurred=False))
    assert model.read_words(RELATIONSHIP, "reader:1", "owner words") is None
    assert list(spend.settled.values()) == [0]


def test_r019_a_stop_is_not_charged_like_any_other_non_200_when_it_says_nothing_executed() -> None:
    """R019 (S4). DESIRED: the stop has its own settlement: 423 with nothing executed releases at zero, while a 503 (outcome unknown) is not released."""
    results = []
    for status, code, occurred in ((423, "GENERATION_STOPPED", False), (503, "GENERATION_AUTHORITY_UNAVAILABLE", None)):
        spend = RecordingSpend()
        try:
            _model_over_stopped_air(spend, 540, StoppedAirGateway(status, code, occurred)).propose(
                {"relationshipId": RELATIONSHIP, "runId": "r1", "stepIndex": 0}
            )
        except TimeoutError:
            pass
        results.append(list(spend.settled.values()))
    assert results == [[0], []]


# ----------------------------------------------------------------------------------------------------------------------------
# S4 part B: does the trial planner observe a stop made through BP in the middle of its turn?


def _load(name: str) -> dict[str, Any]:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


DECLARATIONS = DocumentDeclarations(_load("tool-declarations.v1.json"))
TRIAL_SET = TrialToolSet.from_document(_load("trial-tools.v1.json"))
DECLARATION = PlannerDeclaration.from_document(_load("planner-declaration.v1.json"), DECLARATIONS, TRIAL_SET)


class ObserveModelHandler:
    """The tool handler under ToolHandlerModel: each call answers one OBSERVE proposal and reports actual cost 12 paise. It is a stub for the provider only."""

    def __init__(self, on_call: Any) -> None:
        self.calls = 0
        self._on_call = on_call

    def handle(self, context: Any, request: dict[str, Any]) -> Any:
        self.calls += 1
        self._on_call(self.calls)
        step = int(json.loads(request["args"]["input"]["text"])["context"]["stepIndex"])
        target = f"public:t{step + 1}"
        return SimpleNamespace(
            status="OK",
            data={
                "text": json.dumps({"action": "OBSERVE", "capabilityId": "FIRST_PICTURE", "target": target}),
                "tokens": {"input": 10, "output": 5},
            },
            error_code=None,
            cost_rupees=0.12,
        )


class StubBpClient:
    """What BpStopPort asks Business Platform: the per-skill kill switch and the relationship's current effective stop state (`stopped`, set by a test
    at the moment a stop or a release lands)."""

    def __init__(self) -> None:
        self.kinds: list[str] = []
        self.stopped = False

    def state(self, kind: str, relationship_id: str, **kwargs: Any) -> dict[str, Any]:
        self.kinds.append(kind)
        return {"held": False, "stopped": self.stopped}


class BpLatch:
    """The Business Platform latch (a stop made through BP); a test sets it at the moment the stop lands."""

    latched = False


def _fact(key: str) -> ObservedFact:
    return ObservedFact(key, 1, f"src.{key}", "2026-12-18T03:40:00Z", f"obs_{key}", "STORE")  # type: ignore[arg-type]


def _planner(stop: Any, spend: RecordingSpend, handler: ObserveModelHandler, scope: TenantScope) -> TurnPlanner:
    facts = InMemoryFacts({"public_observation_notice": True})
    targets = tuple(ObserveTarget(f"public:t{i}", "customer_profiling", "FIRST_PICTURE", 1.0, False) for i in range(1, 7))
    results = {f"public:t{i}": ObservationResult((_fact(f"k{i}"),)) for i in range(1, 7)}
    model = ToolHandlerModel(handler, spend, scope, "demo", layer="skill_trial_planner@1", tier="mid", reserve_paise=540)
    return TurnPlanner(
        DECLARATION,
        TRIAL_SET,
        observation=InMemoryObservationPort(results, facts),
        spend=spend,
        timeline=InMemoryTimeline(),
        facts=facts,
        stop=stop,
        chase=InMemoryChase(),
        contexts=StaticContexts(
            PlannerContext(observe_targets=targets, asks=(AskCandidate("ask_who", True, False, 4.0, 2, label="Who"),))
        ),
        strip=InMemoryStrip(),
        model=model,
    )


def _wake() -> Wake:
    from datetime import datetime, timedelta, timezone

    now = datetime(2026, 12, 18, 4, 0, tzinfo=timezone.utc)
    return Wake(
        kind="TRIAL_START",
        ref="trial:1",
        relationship_id=RELATIONSHIP,
        now=now,
        mode="TRIAL_ADVISORY",
        trial_expires_at=now + timedelta(days=14),
        trial_started_at=now,
    )


def test_r019_a_stop_made_through_bp_mid_turn_halts_the_trial_planner_which_reserves_nothing_more() -> None:
    """R019 (S4). DESIRED: the planner's stop port reads the current effective stop state live; a BP stop landing after step 1 ends the turn with
    EMERGENCY_STOP at the next step and no model call or observation is reserved after it, apart from the already admitted step's own observation."""
    client = StubBpClient()
    scope = _bound_scope(stopped=False)
    spend = RecordingSpend()

    def stop_lands(call_number: int) -> None:
        if call_number == 1:
            client.stopped = True
            spend.stopped = True

    handler = ObserveModelHandler(stop_lands)
    stop_port = BpStopPort(client, scope, None, {"TRIAL_PLANNER_ENABLED": "true"}, gateway=None)
    result = asyncio.run(_planner(stop_port, spend, handler, scope).run(_wake(), max_steps=4))
    assert handler.calls == 1
    assert spend.reserved_after_stop == [100]
    assert result.records[-1]["stop"]["reason"] == "EMERGENCY_STOP"


def test_r019_an_unreadable_stop_state_stops_the_turn_and_reserves_nothing() -> None:
    """R019 (S4). DESIRED: an effective stop state that cannot be read is a stop (STOP_UNKNOWN), never a silent 'not stopped'."""

    class Unreadable(StubBpClient):
        def state(self, kind: str, relationship_id: str, **kwargs: Any) -> dict[str, Any]:
            return {"held": False}

    scope = _bound_scope()
    spend = RecordingSpend()
    handler = ObserveModelHandler(lambda call_number: None)
    stop_port = BpStopPort(Unreadable(), scope, None, {"TRIAL_PLANNER_ENABLED": "true"}, gateway=None)
    result = asyncio.run(_planner(stop_port, spend, handler, scope).run(_wake(), max_steps=4))
    assert handler.calls == 0 and spend.reserve_calls == 0
    assert result.records[-1]["stop"]["reason"] == "STOP_UNKNOWN"


def test_r019_the_stop_port_reads_the_current_effective_state_a_stop_a_release_and_a_second_stop() -> None:
    """R019 (S4/S5). DESIRED: the bound turn is only a snapshot; the current effective state decides. A stop is seen, a release is seen (and removes an
    adapter barrier that outlived it), and a second stop after the release is seen again. A turn bound while stopped stays stopped."""
    client = StubBpClient()
    barrier = AgentRuntimeAdapterGateway(resolver=None)  # type: ignore[arg-type]
    port = BpStopPort(client, _bound_scope(stopped=False), None, {}, gateway=barrier)
    assert port.emergency_stop(RELATIONSHIP) is False
    client.stopped = True
    assert port.emergency_stop(RELATIONSHIP) is True
    barrier.hold_relationship(TENANT, RELATIONSHIP, "stop-evidence")
    client.stopped = False  # the release records a new effective state
    assert port.emergency_stop(RELATIONSHIP) is False
    assert barrier.is_relationship_stopped(TENANT, RELATIONSHIP) is False
    client.stopped = True
    assert port.emergency_stop(RELATIONSHIP) is True
    client.stopped = False
    assert BpStopPort(client, _bound_scope(stopped=True), None, {}, gateway=None).emergency_stop(RELATIONSHIP) is True


# ----------------------------------------------------------------------------------------------------------------------------
# S5: callers of AgentRuntimeAdapterGateway.emergency_stop, and the barrier the loop reads.


def _calls_named(attr: str) -> list[tuple[str, int, str, int]]:
    found = []
    for path in sorted(SRC.rglob("*.py")):
        if "proto" in path.parts or "node_modules" in path.parts or "tests" in path.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == attr:
                found.append(
                    (str(path.relative_to(ROOT)), node.lineno, ast.unparse(node.func.value), len(node.args) + len(node.keywords))
                )
    return found


def test_r019_the_adapter_barrier_has_a_production_writer() -> None:
    """R019 (S5). DESIRED: the barrier `is_relationship_stopped` / `is_stopped` read is set by a production caller (the emergency-stop router, through
    `hold_relationship`) and removed by `release_relationship` or `resume`; it is no longer set only by a direct call that a test makes."""
    calls = _calls_named("hold_relationship")
    assert [(call[0], call[2]) for call in calls] == [
        ("src/professional-runtime/routers/emergency_stop.py", "gateway")
    ]
    source = (SRC / "professional-runtime" / "adapter_gateway.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    writers = set()
    for cls in [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "AgentRuntimeAdapterGateway"]:
        for method in [item for item in cls.body if isinstance(item, ast.FunctionDef)]:
            for node in ast.walk(method):
                if (
                    isinstance(node, ast.Subscript)
                    and ast.unparse(node.value) == "self._stop_barriers"
                    and isinstance(node.ctx, ast.Store)
                ):
                    writers.add(method.name)
    assert writers == {"emergency_stop", "hold_relationship"}
    assert "del self._stop_barriers" in source


def test_r019_the_pr_emergency_stop_router_sets_the_adapter_barrier_once_the_stop_is_confirmed() -> None:
    """R019 (S5). DESIRED: the PR emergency-stop router sets the adapter gateway's barrier for the relationship after Constitutional Engine confirms
    the stop, on both the REST and the WebSocket path, and a missing gateway never fails a confirmed stop."""
    from routers.emergency_stop import EmergencyStopAuthority, _hold_adapter_barrier

    text = (SRC / "professional-runtime" / "routers" / "emergency_stop.py").read_text(encoding="utf-8")
    assert text.count("_hold_adapter_barrier(") == 3  # the definition and the two confirmed paths
    gateway = AgentRuntimeAdapterGateway(resolver=None)  # type: ignore[arg-type]
    app = SimpleNamespace(state=SimpleNamespace(adapter_gateway=gateway))
    authority = EmergencyStopAuthority(tenant_id=TENANT, customer_id="c-1", contract_id=RELATIONSHIP)
    _hold_adapter_barrier(app, authority, SimpleNamespace(emergency_stop_record_id="EMERGENCY_STOP:e1"))
    assert gateway.is_relationship_stopped(TENANT, RELATIONSHIP) is True
    _hold_adapter_barrier(SimpleNamespace(state=SimpleNamespace()), authority, SimpleNamespace(emergency_stop_record_id="e1"))


def test_r019_a_bp_stop_closes_the_running_turns_kill_switch_through_the_barrier_and_a_release_reopens_it() -> None:
    """R019 (S5). DESIRED: the employed turn's kill switch is held once the barrier is set (and by the live effective state), and a release, which
    records a new effective state, removes the barrier and reopens it. An adapter execute is refused while the barrier is set."""
    from adapter_gateway import AdapterGatewayError

    gateway = AgentRuntimeAdapterGateway(resolver=None)  # type: ignore[arg-type]
    turn = SimpleNamespace(tenant_id=TENANT, stopped=False)
    live = {"stopped": False}
    switch = RuntimeKillSwitch(lambda relationship_id: turn, gateway, lambda relationship_id: live["stopped"])
    assert switch.held("CUSTOMER_PROFILING", RELATIONSHIP) is False
    live["stopped"] = True
    gateway.hold_relationship(TENANT, RELATIONSHIP, "stop-evidence")
    assert switch.held("CUSTOMER_PROFILING", RELATIONSHIP) is True
    envelope = SimpleNamespace(tenant_ref=TENANT, relationship_id=RELATIONSHIP, agent_instance_id="agent-9")
    assert gateway.is_stopped(envelope) is True
    with pytest.raises(AdapterGatewayError):
        gateway.execute("demo", None, envelope, {})  # type: ignore[arg-type]
    live["stopped"] = False
    assert switch.held("CUSTOMER_PROFILING", RELATIONSHIP) is False
    assert gateway.is_stopped(envelope) is False
    assert "llm.complete" in TOOLS

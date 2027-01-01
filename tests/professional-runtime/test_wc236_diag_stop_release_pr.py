# Architecture-Asset: as-implemented-reference-architecture.md#12.5 | findings F8 | story S9 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 1 (Professional Runtime): emergency stop during inference, then release. CHARACTERISATION tests.

Each test asserts the ACTUAL behaviour of the UNCHANGED implementation and records the PREDICTION it tests (reference architecture
sections 8 and 12.5) and the INVARIANT it relates to. Where the actual behaviour differs from the prediction the docstring says so.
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
    """AIR's answer to a generation whose result save meets a dispatch stop: HTTP 423 GENERATION_STOPPED (conversation_generation._execute)."""

    def __init__(self, status: int = 423, code: str = "GENERATION_STOPPED") -> None:
        self.status, self.code, self.calls = status, code, 0

    async def generate(self, trusted: Any, key: Any, payload: dict[str, Any]) -> httpx.Response:
        self.calls += 1
        return httpx.Response(self.status, json={"code": self.code})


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
def test_s4_a_model_call_discarded_by_a_stop_is_settled_at_the_full_reserve_not_at_actual_cost(reserve: int) -> None:
    """S4. PREDICTION: PR settles the whole reserve (540 planner / 70 reader paise) for a call AIR discarded with 423, not the actual cost.
    INVARIANT: a reserved amount is not actual cost; cost owner of a halted call is explicit (sections 9, 12.5).
    ACTUAL: CONFIRMED. AIR's 423 is a non-200, so TrialPassGeneration answers UNRESOLVED/POLICY_OR_DEPENDENCY_UNAVAILABLE, the handler maps it to
    FAILED/model_unavailable, ToolHandlerModel raises TimeoutError and its `finally` settles `actual = reserve` (the hold is the assumed cost until
    a call reports otherwise). The owner's wallet is charged the full reserve although no text was kept; AIR itself settled actual tokens on its own path."""
    spend = RecordingSpend()
    gateway = StoppedAirGateway()
    model = _model_over_stopped_air(spend, reserve, gateway)
    with pytest.raises(TimeoutError):
        model.propose({"relationshipId": RELATIONSHIP, "runId": "r1", "stepIndex": 0})
    assert gateway.calls == 1
    assert spend.reserve_calls == 1
    assert [(paid, held) for _, held, paid in spend.releases] == [(reserve, reserve)]
    assert list(spend.settled.values()) == [reserve]


def test_s4_read_words_swallows_the_stop_as_a_timeout_and_still_settles_the_full_reserve() -> None:
    """S4. PREDICTION: the free-text reader path (`read_words`, reserve 70) turns the discarded call into None and the rules run on.
    ACTUAL: CONFIRMED; None is returned (no stop is surfaced to the caller) and the whole reserve is settled.
    INVARIANT: the stop is a state, not a timeout: a 423 GENERATION_STOPPED is indistinguishable here from any other non-200."""
    spend = RecordingSpend()
    model = _model_over_stopped_air(spend, 70, StoppedAirGateway())
    assert model.read_words(RELATIONSHIP, "reader:1", "owner words") is None
    assert list(spend.settled.values()) == [70]


def test_s4_any_non_200_from_air_is_charged_the_same_so_the_stop_has_no_own_cost_owner() -> None:
    """S4. PREDICTION: no stop-specific accounting exists in PR: 423 GENERATION_STOPPED and 503 are charged identically.
    ACTUAL: CONFIRMED (same settled amount for both). INVARIANT: none violated by this test; it evidences the absence of stop-aware settlement."""
    amounts = []
    for status, code in ((423, "GENERATION_STOPPED"), (503, "GENERATION_AUTHORITY_UNAVAILABLE")):
        spend = RecordingSpend()
        with pytest.raises(TimeoutError):
            _model_over_stopped_air(spend, 540, StoppedAirGateway(status, code)).propose(
                {"relationshipId": RELATIONSHIP, "runId": "r1", "stepIndex": 0}
            )
        amounts.append(list(spend.settled.values()))
    assert amounts == [[540], [540]]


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
    """What BpStopPort asks Business Platform: only the per-skill kill switch. No call returns the relationship's latch."""

    def __init__(self) -> None:
        self.kinds: list[str] = []

    def state(self, kind: str, relationship_id: str, **kwargs: Any) -> dict[str, Any]:
        self.kinds.append(kind)
        return {"held": False}


class BpLatch:
    """The Business Platform latch (a stop made through BP). PR has no reader for it in this wiring."""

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


def test_s4_a_stop_made_through_bp_mid_turn_is_not_seen_by_the_trial_planner_which_keeps_reserving() -> None:
    """S4. PREDICTION: the planner's stop port reads the mandate snapshot flag bound at turn start plus an in-process adapter barrier; a BP stop
    landing after step 1 is neither, so the planner continues and reserves further model paise after the stop.
    INVARIANT: no new work after a stop; the fence covers admission, not a running multi-step turn (section 12.5 'Not fenced').
    ACTUAL: CONFIRMED. The run executes every step up to the cap with the BP latch set after the first model call: reserves made after the stop > 0.
    (The CE/AIR database fence is not in this path: the model handler here is the stubbed provider boundary; in production the AIR claim would refuse
    the later calls with 423, and each refused call would then be charged at the full reserve as shown in the S4 settlement tests.)"""
    latch = BpLatch()
    scope = _bound_scope(stopped=False)
    spend = RecordingSpend()

    def stop_lands(call_number: int) -> None:
        if call_number == 1:
            latch.latched = True
            spend.stopped = True

    handler = ObserveModelHandler(stop_lands)
    stop_port = BpStopPort(StubBpClient(), scope, None, {"TRIAL_PLANNER_ENABLED": "true"}, gateway=None)
    result = asyncio.run(_planner(stop_port, spend, handler, scope).run(_wake(), max_steps=4))
    assert latch.latched
    assert [record.get("stop") for record in result.records] == [None, None, None, None]
    # Steps 1 to 3 each reserve a model call (540), the last step's refused proposal is repaired with one more (540), and steps 0 to 2 each
    # reserve an observation (100): all after the stop landed.
    assert spend.reserved_after_stop.count(540) == 4 and spend.reserved_after_stop.count(100) == 3
    assert handler.calls == 5


def test_s4_control_when_the_stop_is_visible_to_the_port_the_planner_halts_and_reserves_nothing_more() -> None:
    """S4 control. The same run, but the stop is visible to the port (as it would be if PR could read the latch): the next step ends the turn with
    EMERGENCY_STOP and no reserve is made after the stop. Proves the difference above is the missing signal, not the planner."""
    from trial_replay import InMemoryStop

    stop = InMemoryStop()
    scope = _bound_scope()
    spend = RecordingSpend()

    def stop_lands(call_number: int) -> None:
        if call_number == 1:
            stop.emergency.add(RELATIONSHIP)
            spend.stopped = True

    handler = ObserveModelHandler(stop_lands)
    result = asyncio.run(_planner(stop, spend, handler, scope).run(_wake(), max_steps=4))
    assert handler.calls == 1
    # Only the already admitted step's own observation is reserved; no further model call is reserved.
    assert spend.reserved_after_stop == [100]
    assert result.records[-1]["stop"]["reason"] == "EMERGENCY_STOP"


def test_s4_the_bound_turn_is_a_snapshot_a_later_stop_does_not_change_the_flag_the_port_reads() -> None:
    """S4/S5. PREDICTION: BpStopPort.emergency_stop reads `turn.stopped` from the mandate bound at turn start; nothing refreshes it mid-turn.
    ACTUAL: CONFIRMED: with stopped=False at bind time the port answers False however long the turn runs; with stopped=True at bind it answers True."""
    port = BpStopPort(StubBpClient(), _bound_scope(stopped=False), None, {}, gateway=None)
    assert port.emergency_stop(RELATIONSHIP) is False
    assert BpStopPort(StubBpClient(), _bound_scope(stopped=True), None, {}, gateway=None).emergency_stop(RELATIONSHIP) is True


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


def test_s5_the_adapter_gateway_emergency_stop_has_no_caller_in_src_so_the_barrier_is_never_set_in_production() -> None:
    """S5. PREDICTION: AgentRuntimeAdapterGateway.emergency_stop(environment, activation, envelope, stop_evidence_ref) has no caller in src.
    INVARIANT: a stop must reach running adapter/tool calls (ADR-062 decision 8); the barrier read by `is_relationship_stopped`/`is_stopped` is set only here.
    ACTUAL: CONFIRMED by AST scan of every call named `emergency_stop` under src/: the only 4-argument call shape (gateway signature) is absent;
    every other caller is the one-argument StopPort query (`stop.emergency_stop(relationship_id)`), or the adapter-client call inside the gateway itself
    (2 arguments), and nothing assigns `_stop_barriers` except the gateway's own emergency_stop and resume methods."""
    calls = _calls_named("emergency_stop")
    assert [call for call in calls if call[3] >= 4] == []
    gateway_calls = [call for call in calls if call[3] == 4]
    assert gateway_calls == []
    assert sorted(set((call[0], call[2], call[3]) for call in calls)) == sorted(
        {
            ("src/agent-adapters/runtime_contract/http.py", "adapter", 2),
            ("src/professional-runtime/adapter_gateway.py", "resolved.client", 2),
            ("src/professional-runtime/intelligence/employed_runtime.py", "stop", 1),
            ("src/professional-runtime/intelligence/pause.py", "self._inner", 1),
            ("src/professional-runtime/trial_planner.py", "self._stop", 1),
            ("src/professional-runtime/trial_planner_runtime.py", "stop", 1),
            ("src/professional-runtime/trial_planner_runtime.py", "stop", 1),
        }
    )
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
    assert writers == {"emergency_stop"}
    assert (
        "_stop_barriers.pop" in source or "del self._stop_barriers" in source
    )  # resume clears it; only a caller of emergency_stop sets it


def test_s5_no_route_of_the_pr_emergency_stop_router_sets_the_adapter_barrier() -> None:
    """S5. PREDICTION: routers/emergency_stop.py writes CE only; the wiring docstring that says it 'sets' the barrier is wrong.
    ACTUAL: CONFIRMED: the router never mentions the adapter gateway, the barrier, or `_stop_barriers`."""
    text = (SRC / "professional-runtime" / "routers" / "emergency_stop.py").read_text(encoding="utf-8")
    assert "adapter_gateway" not in text and "_stop_barriers" not in text and "is_relationship_stopped" not in text
    assert "trigger_emergency_stop" in text


def test_s5_a_bp_stop_leaves_the_running_turns_kill_switch_open_because_the_barrier_is_empty_and_the_snapshot_is_old() -> None:
    """S5. PREDICTION: adapter and tool calls inside a running employed turn are not fenced by a stop made through BP.
    ACTUAL: CONFIRMED at the port level: RuntimeKillSwitch (the employed loop's switch) answers held=False after a BP stop because the turn snapshot says
    stopped=False and the real AgentRuntimeAdapterGateway has an empty barrier (nothing in src sets it). It answers held=True only if the snapshot says
    stopped or the barrier was set by calling the gateway directly, which only a test does."""
    gateway = AgentRuntimeAdapterGateway(resolver=None)  # type: ignore[arg-type]
    turn = SimpleNamespace(tenant_id=TENANT, stopped=False)
    switch = RuntimeKillSwitch(lambda relationship_id: turn, gateway)
    assert switch.held("CUSTOMER_PROFILING", RELATIONSHIP) is False
    gateway._stop_barriers[(TENANT, RELATIONSHIP, "agent-1")] = (
        "stop-evidence"  # what only a direct call to gateway.emergency_stop does
    )
    assert switch.held("CUSTOMER_PROFILING", RELATIONSHIP) is True
    assert "llm.complete" in TOOLS

"""WC-220 wave 6A wiring: the production adapters of the trial planner, the live switches, the hook and what the Founder switches may turn on."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.4 to §6.13 (WC220-R016, R020, R023, R049, R052, R054, R056)
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5 to §6.9 (WC220-R018)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import asyncio
import json
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from owner_notifications import BusinessPlatformCallError
from runtime_switches import SWITCH_ENVIRONMENT, RuntimeSwitches, acceptable, switch_is_on
from trial_induction_planner import InductionPlannerHook, SwitchStopPort
from trial_planner import StopChecks, TurnPlanner, Wake, run_id_for
from trial_planner_runtime import (
    RATE_BASES,
    AsyncBridge,
    BpChasePort,
    BpFactsPort,
    BpLedgerRead,
    BpPlannerClient,
    BpStopPort,
    BpTimelinePort,
    BpTrajectoryStore,
    GatedObservation,
    GatedPlannerHook,
    GatedSpend,
    PlannerStateUnavailable,
    StateContextPort,
    TenantScope,
    ToolHandlerModel,
    TrialEvents,
    build_trial_planner_hook,
    load_agent_data,
    spend_rates,
)
from trial_ports import CapReached, ObservationResult, ObservedFact, Reservation
from trial_replay import InMemoryObservationPort, InMemorySpendPort

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "src/digital-marketing-agent/contracts"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000a1"
OTHER = "b1f0c9a2-0000-4000-8000-0000000000b2"
TENANT = "7d0c1b6e-0000-4000-8000-000000000001"
NOW = datetime(2026, 12, 18, 4, 0, tzinfo=timezone.utc)

_LOOP = asyncio.new_event_loop()
threading.Thread(target=_LOOP.run_forever, daemon=True, name="test-service-loop").start()


def mandate(**changes: Any) -> SimpleNamespace:
    values: dict[str, Any] = {
        "tenant_id": TENANT,
        "relationship_id": RELATIONSHIP,
        "agent_instance_id": "agent-1",
        "skill_id": "CUSTOMER_PROFILING",
        "skill_version": "1.0.0",
        "stopped": False,
        "relationship_lifecycle": "TRIAL_ACTIVE",
        "engagement_mode": "TRIAL",
        "constitutional_decision_ref": "ce-decision:1",
        "constitutional_evidence_ref": "ce-evidence:1",
    }
    values.update(changes)
    return SimpleNamespace(**values)


class FakeBusinessPlatform:
    """What Business Platform does behind its signed routes, with the same refusals, so the adapters meet the real contract."""

    def __init__(self) -> None:
        self.facts: dict[tuple[str, str], Any] = {}
        self.turns: dict[tuple[str, str, int], tuple[str, bool, dict[str, Any]]] = {}
        self.held: set[str] = set()
        self.stopped = False
        self.unread_nudges: dict[str, int] = {}
        self.ledger_rows: list[dict[str, Any]] = []
        self.calls: list[tuple[str, dict[str, Any], str | None]] = []
        self.down = False

    def post(self, kind: str) -> Any:
        outer = self

        class Post:
            async def post(
                self, payload: dict[str, Any], key: str, *, tenant_id: str | None = None, relationship_id: str | None = None
            ) -> dict[str, Any]:
                outer.calls.append((kind, payload, tenant_id))
                if outer.down:
                    raise BusinessPlatformCallError("business_platform_unreachable")
                scope = relationship_id if relationship_id is not None else payload["relationshipId"]
                assert (tenant_id or payload.get("tenantId")) == TENANT
                assert payload.get("relationshipId", scope) == scope
                return outer.handle(kind, payload, scope)

        return Post()

    def handle(self, kind: str, payload: dict[str, Any], relationship: str) -> dict[str, Any]:
        if kind == "cancel":
            cancelled = self.unread_nudges.pop(relationship, 0)
            return {"cancelled": cancelled}
        if kind == "ledger":
            return {"lessons": [row for row in self.ledger_rows if row["skill"] == payload["skill"]]}
        op = payload["op"]
        if op == "FACT_GET":
            return {
                "found": (relationship, payload["key"]) in self.facts,
                "value": self.facts.get((relationship, payload["key"])),
            }
        if op == "FACT_PUT":
            self.facts[(relationship, payload["key"])] = payload["value"]
            return {"ok": True}
        if op == "TURN_APPEND":
            if "text" in json.dumps(payload["record"]).lower().replace("textdigest", ""):
                raise BusinessPlatformCallError("PLANNER_RECORD_TEXT_KEY")
            key = (relationship, payload["runId"], payload["stepIndex"])
            large = (payload["record"].get("delightMoment") or {}).get("size") == "LARGE"
            appended = key not in self.turns
            self.turns.setdefault(key, (payload["day"], large, payload["record"]))
            return {"appended": appended}
        if op == "TURN_GET":
            turn = self.turns.get((relationship, payload["runId"], payload["stepIndex"]))
            return {"found": turn is not None, "record": turn[2] if turn else None}
        if op == "LARGE_COUNT":
            return {
                "count": sum(
                    1
                    for (rel, _, _), (day, large, _) in self.turns.items()
                    if rel == relationship and day == payload["day"] and large
                )
            }
        if op == "SKILL_HELD":
            return {"held": any(skill in self.held for skill in payload["skills"])}
        if op == "STOP_STATE":
            return {"stopped": self.stopped}
        raise AssertionError(op)


class Stack:
    def __init__(self, platform: FakeBusinessPlatform | None = None, switches: dict[str, str] | None = None) -> None:
        self.platform = platform or FakeBusinessPlatform()
        self.scope = TenantScope()
        self.scope.bind(mandate(), "exec-1")
        self.bridge = AsyncBridge(_LOOP)
        self.client = BpPlannerClient(
            self.bridge,
            self.scope,
            state=self.platform.post("state"),
            cancel=self.platform.post("cancel"),
            ledger=self.platform.post("ledger"),
        )
        self.facts = BpFactsPort(self.client)
        self.store = BpTrajectoryStore(self.client)
        self.store.for_relationship(RELATIONSHIP)
        self.switches = RuntimeSwitches()
        self.switches._values.update({"trial_planner_enabled": "true"} if switches is None else switches)


# --- the Founder switches: exactly "true" turns anything on ------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, False), ("true", True), ("false", False), ("TRUE", False), ("yes", False), ("1", False), ("", False)],
)
def test_a_switch_is_on_only_when_its_value_is_exactly_true(value: str | None, expected: bool) -> None:
    switches = SimpleNamespace(value=lambda key: value)
    assert switch_is_on(switches, "trial_planner_enabled") is expected
    assert switch_is_on(None, "trial_planner_enabled", {"TRIAL_PLANNER_ENABLED": value} if value is not None else {}) is expected


def test_the_three_trial_switches_are_live_keys_with_closed_boolean_words_and_absent_means_off() -> None:
    for key, name in (
        ("trial_planner_enabled", "TRIAL_PLANNER_ENABLED"),
        ("trial_spend_enabled", "TRIAL_SPEND_ENABLED"),
        ("trial_observation_enabled", "TRIAL_OBSERVATION_ENABLED"),
    ):
        assert SWITCH_ENVIRONMENT[key] == (name,)
        assert acceptable(key, "true") and acceptable(key, "false") and not acceptable(key, "maybe")
        assert switch_is_on(RuntimeSwitches(), key, {}) is False
    # the poll beats the environment, and a poll that says false beats an environment that says true
    live = RuntimeSwitches()
    live._values["trial_planner_enabled"] = "false"
    assert switch_is_on(live, "trial_planner_enabled", {"TRIAL_PLANNER_ENABLED": "true"}) is False


def test_the_planner_switch_of_the_stop_port_is_off_unless_exactly_true() -> None:
    port = SwitchStopPort(RuntimeSwitches(), SimpleNamespace(held=lambda *_: False), lambda _: False, {})
    assert port.planner_enabled() is False
    assert SwitchStopPort(RuntimeSwitches(), None, None, {"TRIAL_PLANNER_ENABLED": "false"}).planner_enabled() is False
    assert SwitchStopPort(RuntimeSwitches(), None, None, {"TRIAL_PLANNER_ENABLED": "true"}).planner_enabled() is True
    on = RuntimeSwitches()
    on._values["trial_planner_enabled"] = "true"
    assert SwitchStopPort(on, None, None, {}).planner_enabled() is True


# --- the bridge and the scope -----------------------------------------------------------------------------------------------------
def test_the_bridge_runs_a_coroutine_on_the_service_loop_from_a_worker_thread_and_refuses_the_loop_thread() -> None:
    async def answer() -> int:
        return 7

    assert AsyncBridge(_LOOP).call(answer()) == 7

    async def from_the_loop() -> str:
        coroutine = answer()
        try:
            AsyncBridge(asyncio.get_running_loop()).call(coroutine)
        except RuntimeError as error:
            coroutine.close()
            return str(error)
        return "called"

    assert "worker threads" in asyncio.run_coroutine_threadsafe(from_the_loop(), _LOOP).result(5)


def test_an_unbound_relationship_is_unknown_and_never_guessed() -> None:
    scope = TenantScope()
    for read in (scope.tenant_for, scope.stopped, scope.turn):
        with pytest.raises(PlannerStateUnavailable):
            read(RELATIONSHIP)
    turn = scope.bind(mandate(), "exec-9")
    assert scope.tenant_for(RELATIONSHIP) == __import__("uuid").UUID(TENANT) and scope.stopped(RELATIONSHIP) is False
    context = scope.tool_context(RELATIONSHIP, "demo")
    assert (context.tenant_ref, context.relationship_id, context.mode, context.invocation_id) == (
        TENANT,
        RELATIONSHIP,
        "TRIAL",
        turn.execution_ref,
    )


# --- facts, trajectory and timeline over Business Platform -----------------------------------------------------------------------
def test_facts_round_trip_through_the_signed_state_route_and_missing_is_none() -> None:
    stack = Stack()
    assert stack.facts.get(RELATIONSHIP, "ask_declined:ask_a") is None
    stack.facts.put(RELATIONSHIP, "ask_declined:ask_a", True)
    stack.facts.put(RELATIONSHIP, "declined_asks", ["ask_a"])
    assert stack.facts.get(RELATIONSHIP, "ask_declined:ask_a") is True and stack.facts.get(RELATIONSHIP, "declined_asks") == [
        "ask_a"
    ]
    assert {call[0] for call in stack.platform.calls} == {"state"} and all(call[2] == TENANT for call in stack.platform.calls)


def test_a_platform_that_cannot_answer_is_an_error_and_never_a_silent_none() -> None:
    stack = Stack()
    stack.platform.down = True
    with pytest.raises(PlannerStateUnavailable):
        stack.facts.get(RELATIONSHIP, "public_observation_notice")
    with pytest.raises(PlannerStateUnavailable):
        BpFactsPort(
            BpPlannerClient(
                stack.bridge,
                TenantScope(),
                state=stack.platform.post("state"),
                cancel=stack.platform.post("cancel"),
                ledger=stack.platform.post("ledger"),
            )
        ).get(RELATIONSHIP, "x1")


def test_the_trajectory_is_unique_on_run_and_step_and_counts_large_moments_by_day() -> None:
    stack = Stack()
    run = run_id_for(RELATIONSHIP, "OWNER_TURN", "exec-1")
    record = {
        "relationshipId": RELATIONSHIP,
        "runId": run,
        "stepIndex": 0,
        "delightMoment": {"kind": "CELEBRATING", "size": "LARGE"},
        "textDigest": "sha256:ab",
    }
    first_append = stack.store.append(record, day="2026-12-18")
    second_append = stack.store.append(record, day="2026-12-18")
    assert first_append is True and second_append is False
    assert stack.store.get(run, 0) == record and stack.store.get(run, 1) is None
    assert (
        stack.store.large_moments_on(RELATIONSHIP, "2026-12-18") == 1
        and stack.store.large_moments_on(RELATIONSHIP, "2026-12-19") == 0
    )
    with pytest.raises(PlannerStateUnavailable):
        stack.store.append({**record, "stepIndex": 1, "text": "never stored"}, day="2026-12-18")
    unbound = BpTrajectoryStore(stack.client)
    with pytest.raises(PlannerStateUnavailable):
        unbound.get(run, 0)


def test_the_planner_runs_on_the_real_adapters_and_a_replay_after_a_crash_writes_one_record_per_step() -> None:
    stack = Stack()
    stack.facts.put(RELATIONSHIP, "public_observation_notice", {"factKey": "public_observation_notice"})
    stack.facts.put(
        RELATIONSHIP,
        "planner_context",
        {
            "asks": [{"askId": "ask_a", "mandatory": True, "narrowing": 3, "effort": 1, "label": "Who they are"}],
            "observeTargets": [{"targetRef": "search:x", "capabilityId": "FIRST_PICTURE", "value": 2}],
            "domain": "salon_fixture",
        },
    )
    data = load_agent_data(DATA)
    observation = InMemoryObservationPort(
        {
            "search:x": ObservationResult(
                (ObservedFact("rating", 4.5, "google.place_public", "2026-12-18T03:00:00Z", "obs_1", "STORE"),)
            )
        },
        None,
    )
    spend = InMemorySpendPort()
    stop = BpStopPort(stack.client, stack.scope, stack.switches, {})
    chase = BpChasePort(SimpleNamespace(), stack.client, stack.scope, stack.bridge)
    planner = TurnPlanner(
        *data,
        observation=observation,
        spend=spend,
        timeline=BpTimelinePort(stack.store),
        facts=stack.facts,
        stop=stop,
        chase=chase,
        contexts=StateContextPort(stack.facts),
        store=stack.store,
    )
    wake = Wake("OWNER_TURN", "exec-1", RELATIONSHIP, NOW, mode="TRIAL_ADVISORY", trial_expires_at=NOW + timedelta(days=14))

    def run_once() -> list[str]:
        stack.store.for_relationship(RELATIONSHIP)
        return asyncio.run(planner.run(wake)).actions

    assert run_once() == ["OBSERVE", "ASK"]
    count, reserved = len(stack.platform.turns), spend.reserve_calls
    assert run_once() == ["OBSERVE", "ASK"] and len(stack.platform.turns) == count == 2 and spend.reserve_calls == reserved
    assert stack.facts.get(RELATIONSHIP, "observed:rating")["value"] == 4.5


def test_the_planner_context_comes_from_the_resolved_pack_and_has_no_default_domain() -> None:
    stack = Stack()
    assert StateContextPort(stack.facts).snapshot(RELATIONSHIP, NOW).domain is None
    stack.facts.put(
        RELATIONSHIP,
        "planner_context",
        {
            "domain": "restaurant",
            "domainFlavours": {"CELEBRATING": "moment.restaurant.celebrating"},
            "satisfied": ["PICTURE_READY"],
        },
    )
    context = StateContextPort(stack.facts).snapshot(RELATIONSHIP, NOW)
    assert (
        context.domain == "restaurant"
        and context.domain_flavours == {"CELEBRATING": "moment.restaurant.celebrating"}
        and context.satisfied == {"PICTURE_READY"}
    )
    stack.facts.put(
        RELATIONSHIP,
        "planner_context",
        {
            "asks": [{"askId": "ask_b", "label": "Hours"}, "junk"],
            "observeTargets": [{"targetRef": "https://example.org", "capabilityId": "FIRST_PICTURE"}, {"targetRef": 1}],
        },
    )
    shaped = StateContextPort(stack.facts).snapshot(RELATIONSHIP, NOW)
    assert [ask.ask_id for ask in shaped.asks] == ["ask_b"] and [t.target_ref for t in shaped.observe_targets] == [
        "https://example.org"
    ]


# --- stop, chase, ledger -----------------------------------------------------------------------------------------------------------
def test_the_stop_port_reads_the_mandate_the_adapter_barrier_the_signed_kill_switch_and_the_switch() -> None:
    stack = Stack()
    port = BpStopPort(
        stack.client, stack.scope, stack.switches, {}, gateway=SimpleNamespace(is_relationship_stopped=lambda tenant, rel: False)
    )
    assert (
        port.emergency_stop(RELATIONSHIP) is False
        and port.skill_held("CUSTOMER_PROFILING", RELATIONSHIP) is False
        and port.planner_enabled() is True
    )
    stack.platform.held.add("CUSTOMER_PROFILING")
    assert port.skill_held("CUSTOMER_PROFILING", RELATIONSHIP) is True
    stack.scope.bind(mandate(stopped=True), "exec-2")
    assert port.emergency_stop(RELATIONSHIP) is True
    stack.scope.bind(mandate(relationship_lifecycle="ACTIVE"), "exec-3")
    assert port.emergency_stop(RELATIONSHIP) is True
    stack.scope.bind(mandate(), "exec-4")
    stack.platform.stopped = True  # a stop made through Business Platform after the turn began is read live
    assert (
        BpStopPort(
            stack.client,
            stack.scope,
            stack.switches,
            {},
            gateway=SimpleNamespace(is_relationship_stopped=lambda tenant, rel: False),
        ).emergency_stop(RELATIONSHIP)
        is True
    )
    stack.platform.stopped = False
    released = []
    barrier = SimpleNamespace(
        is_relationship_stopped=lambda tenant, rel: True, release_relationship=lambda tenant, rel: released.append(rel)
    )
    # A barrier that outlived a release is removed and the current effective state decides.
    assert (
        BpStopPort(stack.client, stack.scope, stack.switches, {}, gateway=barrier).emergency_stop(RELATIONSHIP) is False
        and released == [RELATIONSHIP]
    )
    assert BpStopPort(stack.client, stack.scope, RuntimeSwitches(), {}).planner_enabled() is False


def test_an_unreadable_stop_signal_stops_the_planner() -> None:
    stack = Stack()
    port = BpStopPort(stack.client, stack.scope, stack.switches, {})
    checks = StopChecks(port, {"CUSTOMER_PROFILING"})
    assert checks.reason(RELATIONSHIP) is None
    stack.platform.down = True
    assert checks.reason(RELATIONSHIP) == "STOP_UNKNOWN"
    assert StopChecks(port, {"CUSTOMER_PROFILING"}).reason(OTHER) == "STOP_UNKNOWN"


def test_the_chase_declares_the_nudge_once_per_period_and_cancel_closes_the_unread_ones() -> None:
    stack = Stack()
    declared: list[dict[str, Any]] = []

    class Declarer:
        async def declare(self, **fields: Any) -> Any:
            repeat = any(item["period"] == fields["period"] for item in declared)
            declared.append(fields)
            return SimpleNamespace(deduplicated=repeat)

    chase = BpChasePort(Declarer(), stack.client, stack.scope, stack.bridge)
    assert chase.declare_ask_digest(RELATIONSHIP, "TRIAL_ASK:2026-12-18", ["ask_a"]) is True
    assert chase.declare_ask_digest(RELATIONSHIP, "TRIAL_ASK:2026-12-18", ["ask_a"]) is False
    assert {item["signal"] for item in declared} == {"NUDGE"} and declared[0]["tenant_id"] == __import__("uuid").UUID(TENANT)
    stack.platform.unread_nudges[RELATIONSHIP] = 2
    assert chase.cancel_queued(RELATIONSHIP) == 2 and chase.cancel_queued(RELATIONSHIP) == 0


def test_the_ledger_read_counts_how_often_a_lesson_was_written_and_leaves_out_rows_with_no_kind() -> None:
    stack = Stack()
    stack.platform.ledger_rows = [
        {"skill": "CUSTOMER_PROFILING", "hypothesis": "AVOID_HASHTAGS", "text": "I learned: no hashtags on our posts."},
        {"skill": "CUSTOMER_PROFILING", "hypothesis": "AVOID_HASHTAGS", "text": "again"},
        {"skill": "CUSTOMER_PROFILING", "hypothesis": "maybe shorter", "text": "no kind"},
        {"skill": "OTHER_SKILL", "hypothesis": "AVOID_EMOJI", "text": "elsewhere"},
    ]
    lessons = BpLedgerRead(stack.client, ["CUSTOMER_PROFILING"]).lessons(RELATIONSHIP)
    assert [(lesson["kind"], lesson["count"]) for lesson in lessons] == [("AVOID_HASHTAGS", 2)]
    assert lessons[0]["lessonId"] == "ls_avoid_hashtags" and lessons[0]["text"].startswith("I learned")
    assert stack.platform.calls[-1][1] == {"relationshipId": RELATIONSHIP, "skill": "CUSTOMER_PROFILING"}


def test_the_trial_events_the_tranche_rule_reads_are_kept_once_when_once_only_and_bounded() -> None:
    stack = Stack()
    events = TrialEvents(stack.facts)
    assert events.add(RELATIONSHIP, "trial.started", NOW) and not events.add(RELATIONSHIP, "trial.started", NOW)
    for _ in range(80):
        events.add(RELATIONSHIP, "owner.responded", NOW)
    kept = events.read(RELATIONSHIP)
    assert len(kept) == 60 and kept[-1]["kind"] == "owner.responded"


# --- the switch-gated spend, observation and model ----------------------------------------------------------------------------------
def test_with_the_spend_switch_off_or_no_spend_port_nothing_can_be_estimated_reserved_or_opened() -> None:
    inner = InMemorySpendPort()
    off = GatedSpend(inner, RuntimeSwitches(), {})
    with pytest.raises(PlannerStateUnavailable):
        off.estimate(SimpleNamespace(action="OBSERVE"))
    assert (
        isinstance(off.reserve(RELATIONSHIP, "t", 10), CapReached)
        and off.remaining(RELATIONSHIP) == 0
        and off.tranche_open(RELATIONSHIP) is False
    )
    assert inner.reserve_calls == 0
    on = RuntimeSwitches()
    on._values["trial_spend_enabled"] = "true"
    live = GatedSpend(inner, on, {})
    assert (
        live.estimate(None) == 100
        and isinstance(live.reserve(RELATIONSHIP, "t", 10), Reservation)
        and live.tranche_open(RELATIONSHIP) is True
    )
    with pytest.raises(PlannerStateUnavailable):
        GatedSpend(None, on, {}).estimate(None)


def test_with_the_observation_switch_off_or_no_handler_nothing_is_read() -> None:
    inner = InMemoryObservationPort(
        {"search:x": ObservationResult((ObservedFact("k", 1, "s", "2026-12-18T00:00:00Z", "obs_1", "STORE"),))}, None
    )
    assert (
        GatedObservation(inner, RuntimeSwitches(), {})
        .observe("search:x", "customer_profiling", relationship_id=RELATIONSHIP, turn_id="t")
        .refused
        == "BLOCKED"
    )
    assert inner.calls == []
    on = RuntimeSwitches()
    on._values["trial_observation_enabled"] = "true"
    assert (
        GatedObservation(inner, on, {}).observe("search:x", "customer_profiling", relationship_id=RELATIONSHIP, turn_id="t").facts
    )
    assert (
        GatedObservation(None, on, {})
        .observe("search:x", "customer_profiling", relationship_id=RELATIONSHIP, turn_id="t")
        .refused
        == "BLOCKED"
    )


def test_the_model_reserves_before_the_trial_safe_llm_call_releases_after_and_a_closed_schema_comes_back_or_nothing() -> None:
    stack = Stack()
    seen: list[dict[str, Any]] = []

    class Handler:
        def __init__(self, outcome: SimpleNamespace) -> None:
            self.outcome = outcome

        def handle(self, context: Any, request: dict[str, Any]) -> SimpleNamespace:
            seen.append(request)
            return self.outcome

    spend = InMemorySpendPort()
    ok = SimpleNamespace(status="OK", data={"text": json.dumps({"action": "WAIT"})}, error_code=None)
    model = ToolHandlerModel(Handler(ok), spend, stack.scope, "demo", layer="planner_turn@1", tier="local", reserve_paise=30)
    context = {"relationshipId": RELATIONSHIP, "runId": "r1", "stepIndex": 0}
    assert (
        model.propose(context) == {"action": "WAIT"} and seen[0]["tool"] == "llm.complete" and seen[0]["args"]["tier"] == "local"
    )
    assert len(spend.reservations) == 1 and len(spend.settled) == 1
    assert model.repair(context, ["ASK_DECLINED"]) == {"action": "WAIT"} and len(spend.reservations) == 2
    garbled = ToolHandlerModel(
        Handler(SimpleNamespace(status="OK", data={"text": "not json"}, error_code=None)),
        spend,
        stack.scope,
        "demo",
        layer="l@1",
        tier="local",
        reserve_paise=0,
    )
    assert garbled.propose(context) is None
    down = ToolHandlerModel(
        Handler(SimpleNamespace(status="FAILED", data={}, error_code="model_unavailable")),
        spend,
        stack.scope,
        "demo",
        layer="l@1",
        tier="local",
        reserve_paise=0,
    )
    with pytest.raises(TimeoutError):
        down.propose(context)
    capped = InMemorySpendPort(cap_paise=5)
    assert (
        ToolHandlerModel(Handler(ok), capped, stack.scope, "demo", layer="l@1", tier="local", reserve_paise=30).propose(context)
        is None
    )


def test_spend_rates_are_the_founders_data_and_without_them_every_component_is_unrated() -> None:
    assert (
        spend_rates({}) == {}
        and spend_rates({"TRIAL_SPEND_RATES": "not json"}) == {}
        and spend_rates({"TRIAL_SPEND_RATES": "[1]"}) == {}
    )
    assert spend_rates(
        {"TRIAL_SPEND_RATES": json.dumps({"model.mid": 40, "observe.read": 5, "bad": "x", "worse": True, "neg": -1})}
    ) == {"model.mid": 40, "observe.read": 5}


# --- building, the hook and its gate --------------------------------------------------------------------------------------------------
def test_the_agent_data_loads_and_is_checked_and_a_missing_directory_stops_the_build(tmp_path: Path) -> None:
    declaration, tools = load_agent_data(DATA)
    assert declaration.capabilities and tools.allows("observe.read") and not tools.allows("media.render")
    with pytest.raises(OSError):
        load_agent_data(tmp_path)
    assert (
        build_trial_planner_hook(
            loop=_LOOP,
            environ={},
            switches=RuntimeSwitches(),
            bp_base_url=None,
            billing_base_url=None,
            credentials=None,
            data_directory=DATA,
            environment="demo",
        )
        is None
    )
    assert (
        build_trial_planner_hook(
            loop=_LOOP,
            environ={},
            switches=RuntimeSwitches(),
            bp_base_url="https://bp.internal",
            billing_base_url=None,
            credentials=tmp_path,
            data_directory=tmp_path,
            environment="demo",
        )
        is None
    )


def hook_for(stack: Stack, runner: Any = None, ledger: Any = None) -> tuple[InductionPlannerHook, Any]:
    declaration, _ = load_agent_data(DATA)
    chase = BpChasePort(SimpleNamespace(), stack.client, stack.scope, stack.bridge)
    hook = InductionPlannerHook(
        declaration,
        StopChecks(BpStopPort(stack.client, stack.scope, stack.switches, {}), {"CUSTOMER_PROFILING"}),
        chase,
        stack.facts,
        BpTimelinePort(stack.store),
        stack.store,
        runner=runner,
        scope=stack.scope,
        ledger=ledger,
        events=TrialEvents(stack.facts),
    )
    return hook, declaration


def test_the_hook_hands_the_agent_the_refs_the_lessons_what_was_read_and_the_pieces_it_could_not_read() -> None:
    stack = Stack()
    stack.facts.put(RELATIONSHIP, "public_observation_notice", {"factKey": "public_observation_notice"})
    stack.facts.put(RELATIONSHIP, "observation_refs", {"site": "https://example.org", "bad": 5})
    stack.facts.put(RELATIONSHIP, "planner_context", {"toObserve": ["site", "google"]})
    stack.facts.put(RELATIONSHIP, "trial_expires_at", (NOW + timedelta(days=10)).isoformat())
    stack.platform.ledger_rows = [
        {"skill": "CUSTOMER_PROFILING", "hypothesis": "AVOID_EMOJI", "text": "I learned: no emoji on our posts."}
    ]
    wakes: list[Wake] = []

    def runner(wake: Wake) -> Any:
        wakes.append(wake)
        return SimpleNamespace(
            facts=(ObservedFact("rating", 4.5, "google.place_public", "2026-12-18T03:00:00Z", "obs_1"),), stop_reason=None
        )

    hook, _ = hook_for(stack, runner, BpLedgerRead(stack.client, ["CUSTOMER_PROFILING"]))
    gate = hook.before_turn(RELATIONSHIP, "We are open on Sundays.", mandate=mandate(), execution_ref="exec-5", now=NOW)
    context = gate.planner_context
    assert not gate.stopped and context is not None
    assert (
        context["refs"] == {"site": "https://example.org"}
        and context["observationFailed"] == ["google"]
        and context["findingsConfirmed"] is False
    )
    assert context["lessons"][0]["kind"] == "AVOID_EMOJI" and context["observedFacts"][0]["evidenceRef"] == "obs_1"
    assert (
        wakes[0].mode == "TRIAL_ADVISORY"
        and wakes[0].trial_expires_at == NOW + timedelta(days=10)
        and wakes[0].kind == "OWNER_TURN"
    )
    kinds = [event["kind"] for event in TrialEvents(stack.facts).read(RELATIONSHIP)]
    assert "trial.started" in kinds and "public_observation_notice.recorded" in kinds


def test_a_relationship_that_is_not_an_active_trial_runs_the_planner_with_no_mode_so_it_fails_closed() -> None:
    stack = Stack()
    wakes: list[Wake] = []
    hook, _ = hook_for(stack, lambda wake: wakes.append(wake) or None)
    hook.before_turn(RELATIONSHIP, None, mandate=mandate(engagement_mode="LIVE"), execution_ref="exec-6", now=NOW)
    assert wakes and wakes[0].mode is None and wakes[0].trial_expires_at is None


def test_a_planner_that_fails_never_blocks_the_turn() -> None:
    stack = Stack()

    def broken(_: Wake) -> Any:
        raise RuntimeError("boom")

    hook, _ = hook_for(stack, broken)
    gate = hook.before_turn(RELATIONSHIP, None, mandate=mandate(), execution_ref="exec-7", now=NOW)
    assert gate.stopped is False and gate.planner_context is not None and gate.planner_context["declinedAsks"] == []


@pytest.mark.parametrize("changes", [{"stopped": True}, {"relationship_lifecycle": "ACTIVE"}])
def test_a_stopped_mandate_ends_the_turn_with_one_plain_line_and_cancels_the_chase(changes: dict[str, Any]) -> None:
    stack = Stack()
    stack.platform.unread_nudges[RELATIONSHIP] = 1
    hook, declaration = hook_for(stack, lambda wake: pytest.fail("no planner run after a stop"))
    gate = hook.before_turn(RELATIONSHIP, "hello", mandate=mandate(**changes), execution_ref="exec-8", now=NOW)
    assert (
        gate.stopped
        and gate.stop_reason == "EMERGENCY_STOP"
        and gate.owner_line == declaration.text("stop.line")
        and gate.cancelled_chases == 1
    )


def test_after_the_turn_the_context_is_kept_the_picture_event_is_added_and_a_replay_writes_nothing_new() -> None:
    stack = Stack()
    hook, _ = hook_for(stack)
    turn = {
        "nextQuestion": {"askId": "ask_a", "reasonKey": "ask.reason.generic", "text": "words", "skippable": True},
        "outputs": [],
        "plannerContext": {
            "domain": "restaurant",
            "pictureState": "READY",
            "asks": [{"askId": "ask_a", "label": "x" * 100}] * 60,
            "toObserve": ["site"],
        },
    }
    assert (
        hook.after_turn(RELATIONSHIP, "exec-9", turn, NOW) is True and hook.after_turn(RELATIONSHIP, "exec-9", turn, NOW) is False
    )
    stored = stack.facts.get(RELATIONSHIP, "planner_context")
    assert stored["domain"] == "restaurant" and 0 < len(stored["asks"]) < 60 and len(json.dumps(stored)) <= 3400
    assert any(event["kind"] == "picture.ready" for event in TrialEvents(stack.facts).read(RELATIONSHIP))
    assert stack.facts.get(RELATIONSHIP, "last_ask") == "ask_a" and len(stack.platform.turns) == 1


def test_a_skip_is_remembered_as_a_declined_ask_through_the_durable_facts() -> None:
    stack = Stack()
    hook, _ = hook_for(stack)
    hook.after_turn(RELATIONSHIP, "exec-10", {"nextQuestion": {"askId": "ask_a", "skippable": True, "text": "t"}}, NOW)
    gate = hook.before_turn(RELATIONSHIP, "Skip for now", mandate=mandate(), execution_ref="exec-11", now=NOW)
    assert gate.planner_context is not None and gate.planner_context["declinedAsks"] == ["ask_a"]
    assert stack.facts.get(RELATIONSHIP, "ask_declined:ask_a") is True


def test_an_ask_put_to_the_owner_three_times_without_an_answer_is_set_aside_so_she_is_never_looped() -> None:
    stack = Stack()
    hook, _ = hook_for(stack)
    ask = {"nextQuestion": {"askId": "ask_a", "skippable": True, "text": "t"}}
    other = {"nextQuestion": {"askId": "ask_b", "skippable": True, "text": "t"}}
    # The same question comes round alternating with another one: it is the count, not the neighbour, that sets it aside.
    for run, turn in enumerate((ask, other, ask, other)):
        hook.after_turn(RELATIONSHIP, f"loop-{run}", turn, NOW)
    gate = hook.before_turn(RELATIONSHIP, "mostly weekends", mandate=mandate(), execution_ref="loop-next", now=NOW)
    assert gate.planner_context is not None and gate.planner_context["declinedAsks"] == []
    assert stack.facts.get(RELATIONSHIP, "ask_count:ask_a") == 2 and stack.facts.get(RELATIONSHIP, "ask_declined:ask_a") is None
    hook.after_turn(RELATIONSHIP, "loop-4", ask, NOW)
    gate = hook.before_turn(RELATIONSHIP, "mostly weekends", mandate=mandate(), execution_ref="loop-next2", now=NOW)
    assert gate.planner_context is not None and gate.planner_context["declinedAsks"] == ["ask_a"]
    assert stack.facts.get(RELATIONSHIP, "ask_count:ask_a") == 3 and stack.facts.get(RELATIONSHIP, "ask_declined:ask_a") is True
    # A replayed turn counts once.
    hook.after_turn(RELATIONSHIP, "loop-4", ask, NOW)
    assert stack.facts.get(RELATIONSHIP, "ask_count:ask_a") == 3


def test_the_gated_hook_is_the_delivered_turn_until_the_switch_is_on_and_stops_within_one_turn_when_it_goes_off() -> None:
    stack = Stack(switches={})
    inner, declaration = hook_for(stack)
    gated = GatedPlannerHook(inner, stack.switches, {}, declaration)
    off = gated.before_turn(RELATIONSHIP, "hello", mandate=mandate(), execution_ref="e1")
    assert (off.stopped, off.planner_context) == (False, None) and stack.platform.calls == []
    assert gated.after_turn(RELATIONSHIP, "e1", {}, NOW) is False
    stack.switches._values["trial_planner_enabled"] = "true"
    on = gated.before_turn(RELATIONSHIP, "hello", mandate=mandate(), execution_ref="e2")
    assert on.stopped is False and on.planner_context is not None and on.planner_context["enabled"] is True
    stack.platform.unread_nudges[RELATIONSHIP] = 3
    stack.switches._values["trial_planner_enabled"] = "false"
    stopped = gated.before_turn(RELATIONSHIP, "hello", mandate=mandate(), execution_ref="e3")
    assert (
        stopped.stopped
        and stopped.stop_reason == "PLANNER_SWITCH_OFF"
        and stopped.owner_line == declaration.text("stop.line")
        and stopped.cancelled_chases == 3
    )
    again = gated.before_turn(RELATIONSHIP, "hello", mandate=mandate(), execution_ref="e4")
    assert (again.stopped, again.planner_context) == (False, None)


def test_the_planner_is_wired_into_the_service_the_router_and_the_image() -> None:
    main = (ROOT / "src/professional-runtime/main.py").read_text(encoding="utf-8")
    assert (
        "application.state.trial_planner_hook = build_trial_planner_hook(" in main
        and "application.state.trial_planner_hook = None" in main
    )
    router = (ROOT / "src/professional-runtime/routers/conversation_execution.py").read_text(encoding="utf-8")
    assert 'getattr(request.app.state, "trial_planner_hook", None)' in router and "mandate=body.operational_mandate" in router
    assert "agent-data/declared" in (ROOT / "src/professional-runtime/Dockerfile").read_text(encoding="utf-8")
    registry = (ROOT / "infrastructure/workload-identity/registry.yaml").read_text(encoding="utf-8")
    for route in ("/internal/v1/trial-planner/state", "/internal/v1/alerts/cancel-nudges", "/internal/v1/ledger/context"):
        assert f'route: "{route}"' in registry
    sql = (ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc220-07-planner-wiring.sql").read_text(encoding="utf-8")
    assert (
        sql.startswith("-- wc177-apply: update")
        and "business.trial_planner_state" in sql
        and "business.trial_planner_turns" in sql
    )
    assert "ADD CONSTRAINT" not in sql and "DROP TABLE" not in sql


def test_the_idempotency_key_of_a_signed_call_is_the_same_for_the_same_call_so_a_retry_is_a_repeat() -> None:
    stack = Stack()
    payload = {"op": "FACT_GET", "key": "moments_level"}
    assert stack.client._key("trial-planner", payload) == stack.client._key("trial-planner", dict(payload))
    assert stack.client._key("trial-planner", payload) != stack.client._key("trial-planner", {**payload, "key": "other"})


# --- WC-220 6A round 3: the facts the planner reads, the first turn, the rates, the model data and the environment ---------------------------
def test_findings_confirmed_is_written_once_from_the_agents_declared_context_and_never_taken_back() -> None:
    stack = Stack()
    hook, _ = hook_for(stack)
    assert stack.facts.get(RELATIONSHIP, "findings_confirmed") is None
    hook.after_turn(
        RELATIONSHIP,
        "exec-20",
        {"plannerContext": {"domain": "general_local_business", "pictureState": "READY", "findingsConfirmed": False}},
        NOW,
    )
    assert stack.facts.get(RELATIONSHIP, "findings_confirmed") is None
    hook.after_turn(
        RELATIONSHIP,
        "exec-21",
        {"plannerContext": {"domain": "general_local_business", "pictureState": "READY", "findingsConfirmed": True}},
        NOW,
    )
    hook.after_turn(
        RELATIONSHIP, "exec-22", {"plannerContext": {"domain": "general_local_business", "findingsConfirmed": False}}, NOW
    )
    assert stack.facts.get(RELATIONSHIP, "findings_confirmed") is True
    assert [event["kind"] for event in TrialEvents(stack.facts).read(RELATIONSHIP)].count("owner.finding_confirmed") == 1


def test_the_evidence_references_of_what_the_planner_stored_are_kept_bounded_and_without_repeats() -> None:
    stack = Stack()
    stack.facts.put(RELATIONSHIP, "public_observation_notice", {"factKey": "public_observation_notice"})
    seen = [ObservedFact("rating", 4.5, "google.place_public", "2026-12-18T03:00:00Z", f"obs_{index}") for index in range(30)]
    hook, _ = hook_for(stack, lambda wake: SimpleNamespace(facts=tuple(seen), stop_reason=None))
    hook.before_turn(RELATIONSHIP, "hello", mandate=mandate(), execution_ref="exec-23", now=NOW)
    hook.before_turn(RELATIONSHIP, "hello", mandate=mandate(), execution_ref="exec-24", now=NOW)
    kept = stack.facts.get(RELATIONSHIP, "observed_evidence_refs")
    assert len(kept) == len(set(kept)) <= 24 and all(ref.startswith("obs_") for ref in kept)


def first_turn_gate(stack: Stack, facts: tuple[ObservedFact, ...]) -> tuple[InductionPlannerHook, Any]:
    stack.facts.put(RELATIONSHIP, "public_observation_notice", {"factKey": "public_observation_notice"})
    hook, _ = hook_for(stack, lambda wake: SimpleNamespace(facts=facts, stop_reason=None))
    return hook, hook.before_turn(RELATIONSHIP, None, mandate=mandate(), execution_ref="exec-30", now=NOW)


def test_the_agent_speaks_first_about_something_it_observed_in_the_owners_language_and_not_counted_against_the_allowance() -> (
    None
):
    stack = Stack()
    hook, gate = first_turn_gate(stack, (ObservedFact("rating", 4.5, "google.place_public", "2026-12-18T03:00:00Z", "obs_1"),))
    english = hook.first_turn(RELATIONSHIP, gate, 0, "en")
    assert (
        english is not None
        and "4.5" in english.text
        and english.language == "en-IN"
        and english.started_by == "AGENT"
        and english.counted_against_allowance is False
    )
    hindi = hook.first_turn(RELATIONSHIP, gate, 0, "hi")
    assert hindi is not None and hindi.language == "hi-IN" and "4.5" in hindi.text
    stack.facts.put(RELATIONSHIP, "owner_language", "mr-IN")
    assert hook.first_turn(RELATIONSHIP, gate, 0, "hi").language == "mr-IN"  # type: ignore[union-attr]


def test_there_is_no_first_turn_after_the_first_with_nothing_observed_with_nothing_to_say_or_when_stopped() -> None:
    stack = Stack()
    hook, gate = first_turn_gate(stack, (ObservedFact("rating", 4.5, "google.place_public", "2026-12-18T03:00:00Z", "obs_1"),))
    assert hook.first_turn(RELATIONSHIP, gate, 1, "en") is None
    quiet_stack = Stack()
    quiet_hook, quiet_gate = first_turn_gate(quiet_stack, ())
    assert quiet_hook.first_turn(RELATIONSHIP, quiet_gate, 0, "en") is None
    other_stack = Stack()
    other_hook, other_gate = first_turn_gate(
        other_stack, (ObservedFact("unlisted_fact", 1, "site.audit", "2026-12-18T03:00:00Z", "obs_9"),)
    )
    assert other_hook.first_turn(RELATIONSHIP, other_gate, 0, "en") is None
    stopped = other_hook.before_turn(RELATIONSHIP, None, mandate=mandate(stopped=True), execution_ref="exec-31", now=NOW)
    assert other_hook.first_turn(RELATIONSHIP, stopped, 0, "en") is None


def test_the_gated_hook_gives_a_first_turn_only_while_the_planner_is_on_for_the_relationship() -> None:
    stack = Stack(switches={})
    inner, declaration = hook_for(stack)
    gated = GatedPlannerHook(inner, stack.switches, {}, declaration)
    gate = gated.before_turn(RELATIONSHIP, None, mandate=mandate(), execution_ref="e1")
    assert gated.first_turn(RELATIONSHIP, gate, 0, "en") is None


def test_the_router_puts_the_first_turn_before_the_delivered_reply_and_a_failure_never_blocks_it() -> None:
    router = (ROOT / "src/professional-runtime/routers/conversation_execution.py").read_text(encoding="utf-8")
    assert "hook.first_turn(" in router and 'text = f"{first.text}\\n\\n{text}"' in router
    assert router.index("hook.first_turn(") > router.index("render_reply(turn")
    assert "Trial first turn not composed" in router


def test_the_rates_file_is_data_with_a_basis_on_every_component_and_loads_into_the_adapter() -> None:
    document = json.loads((DATA / "trial-spend-rates.v1.json").read_text(encoding="utf-8"))
    rates = spend_rates({}, DATA)
    assert set(rates) == set(document["components"]) >= {"model.local", "model.mid", "model.frontier", "observe.read"}
    for name, row in document["components"].items():
        assert row["basis"] in RATE_BASES and row["date"] and isinstance(row["paisePerUnit"], int)
        assert row["basis"] == "ASSUMED_PENDING_MEASUREMENT" or row["source"]
        assert rates[name] == row["paisePerUnit"]
    assert (ROOT / "src/professional-runtime/Dockerfile").read_text(encoding="utf-8").count("trial-spend-rates.v1.json") == 1


def test_a_rate_without_a_basis_a_source_or_a_whole_value_is_dropped_and_the_environment_overrides_the_file(
    tmp_path: Path,
) -> None:
    (tmp_path / "trial-spend-rates.v1.json").write_text(
        json.dumps(
            {
                "components": {
                    "assumed": {"paisePerUnit": 10, "basis": "ASSUMED_PENDING_MEASUREMENT", "date": "2026-12-18"},
                    "listed": {
                        "paisePerUnit": 20,
                        "basis": "PUBLIC_LIST_PRICE",
                        "source": "https://example.org/price",
                        "date": "2026-12-18",
                    },
                    "listed_without_source": {"paisePerUnit": 30, "basis": "PUBLIC_LIST_PRICE", "date": "2026-12-18"},
                    "no_basis": {"paisePerUnit": 40},
                    "unknown_basis": {"paisePerUnit": 50, "basis": "GUESS"},
                    "fraction": {"paisePerUnit": 1.5, "basis": "MEASURED", "source": "x", "date": "2026-12-18"},
                    "negative": {"paisePerUnit": -1, "basis": "MEASURED", "source": "x", "date": "2026-12-18"},
                    "flag": {"paisePerUnit": True, "basis": "MEASURED", "source": "x", "date": "2026-12-18"},
                    "not_a_row": 7,
                }
            }
        ),
        encoding="utf-8",
    )
    assert spend_rates({}, tmp_path) == {"assumed": 10, "listed": 20}
    assert spend_rates({"TRIAL_SPEND_RATES": json.dumps({"assumed": 99, "extra": 5})}, tmp_path) == {
        "assumed": 99,
        "listed": 20,
        "extra": 5,
    }
    assert spend_rates({"TRIAL_SPEND_RATES": "not json"}, tmp_path) == {"assumed": 10, "listed": 20}
    assert spend_rates({}, tmp_path / "missing") == {} and spend_rates({}, None) == {}
    (tmp_path / "trial-spend-rates.v1.json").write_text("{not json", encoding="utf-8")
    assert spend_rates({}, tmp_path) == {}


def test_the_declared_model_has_a_pinned_layer_a_reserve_that_covers_its_rate_and_a_neutral_shared_team_layer() -> None:
    declaration, _ = load_agent_data(DATA)
    model = declaration.section("model")
    rates = spend_rates({}, DATA)
    assert model["promptLayer"] == "skill_trial_planner@1" and model["reservePaise"] >= rates["model." + model["tier"]] > 0
    layer = (DATA / "prompt-layers" / "skill_trial_planner.l4.md").read_text(encoding="utf-8")
    assert layer.startswith("# skill_trial_planner@1") and "## OUTPUT" in layer and "## EVIDENCE RULES" in layer
    assert not re.search(r"clinic|patient|dental|dentist|doctor|salon|restaurant", layer, re.IGNORECASE)
    assert re.search(r"\b(I|we|our)\b", layer)
    assert "never publish, send, post or spend" in layer.lower()


def test_without_a_model_a_timeout_or_a_refusal_the_planner_still_ends_its_turn_without_a_guess() -> None:
    declaration, tools = load_agent_data(DATA)
    stack = Stack()
    ports = dict(
        observation=InMemoryObservationPort(),
        spend=InMemorySpendPort(),
        timeline=BpTimelinePort(stack.store),
        facts=stack.facts,
        stop=BpStopPort(stack.client, stack.scope, stack.switches, {}),
        chase=BpChasePort(SimpleNamespace(), stack.client, stack.scope, stack.bridge),
        contexts=StateContextPort(stack.facts),
        store=stack.store,
    )

    class Timeout:
        def propose(self, context: Any) -> Any:
            raise TimeoutError

        def repair(self, context: Any, reasons: Any) -> Any:
            raise TimeoutError

    class Refused:
        def propose(self, context: Any) -> Any:
            return {"action": "OBSERVE", "target": "https://example.org", "capabilityId": "NOT_DECLARED"}

        def repair(self, context: Any, reasons: Any) -> Any:
            return None

    stack.facts.put(RELATIONSHIP, "public_observation_notice", {"factKey": "public_observation_notice"})
    stack.facts.put(
        RELATIONSHIP,
        "planner_context",
        {"observeTargets": [{"targetRef": "https://example.org", "capabilityId": "FIRST_PICTURE", "value": 1}]},
    )
    for index, model in enumerate((None, Timeout(), Refused())):
        planner = TurnPlanner(declaration, tools, model=model, **ports)
        result = asyncio.run(
            planner.run(
                Wake(
                    "OWNER_TURN",
                    f"exec-{40 + index}",
                    RELATIONSHIP,
                    NOW,
                    mode="TRIAL_ADVISORY",
                    trial_expires_at=NOW + timedelta(days=5),
                )
            )
        )
        assert result.records and result.facts == ()


def test_the_observation_handler_is_assembled_inside_the_builder_and_exposed_for_the_service() -> None:
    runtime = (ROOT / "src/professional-runtime/trial_planner_runtime.py").read_text(encoding="utf-8")
    assert (
        "_trial_observation_handler(facts, environ, environment, switches, routes)" in runtime
        and "observation_handler=observation_handler" in runtime
    )
    main = (ROOT / "src/professional-runtime/main.py").read_text(encoding="utf-8")
    assert (
        'application.state.observation_tool_handler = getattr(application.state.trial_planner_hook, "observation_handler", None)'
        in main
    )
    assert "llm_tool_handler stays unset on purpose" in main and "TRIAL_MODEL_PASS_ENABLED" in main


def test_the_three_switches_reach_the_services_through_the_deployment_inputs_and_the_module_with_every_default_off() -> None:
    module = (ROOT / "infrastructure/terraform/phase2/modules/workload/feature-settings.tf").read_text(encoding="utf-8")
    inputs = (ROOT / "scripts/goal006_deployment_inputs.py").read_text(encoding="utf-8")
    for name, business_platform, runtime in (
        ("trial_planner_enabled", "TrialPlanner__Enabled", "TRIAL_PLANNER_ENABLED"),
        ("trial_spend_enabled", "TrialSpend__Enabled", "TRIAL_SPEND_ENABLED"),
        ("trial_observation_enabled", "TrialObservation__Enabled", "TRIAL_OBSERVATION_ENABLED"),
        ("trial_model_pass_enabled", "TrialModelPass__Enabled", "TRIAL_MODEL_PASS_ENABLED"),
    ):
        assert f"{name}" in module and f"{name}" in inputs
        assert re.search(rf"{name}\s*=\s*optional\(bool, false\)", module)
        assert f"{business_platform}" in module and f"{runtime}" in module
        assert SWITCH_ENVIRONMENT[name] == (runtime,)

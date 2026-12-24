# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §5 (R060: the twelve faults)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R060: each of the twelve faults is injected once and ends in its exact bounded result. Faults 1-6 and 8-12 run on the loop's own
ports and the admission guard. Fault 7 uses the repo's real Temporal time-skipping environment (the convention of
test_conversation_dispatch_temporal.py) and the workflow's dispatch-result idempotency key. A scripted model proves the mechanism only (INTERIM)."""

from __future__ import annotations

import asyncio
import sys
import uuid
from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest
from temporalio import activity
from temporalio.client import Client
from temporalio.exceptions import ApplicationError
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Replayer, Worker

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import request_for
from wc225_support import NOW, RELATIONSHIP, FakeExecutor, FakeGate, Rig, v2

from admission_guard import AdmissionActivationBinding, AdmissionActivationGuard, AdmissionGuardError
from intelligence.continuity import read_continuity
from intelligence.loop import DigestingModel, build_employed_planner
from intelligence.reasoning_contract import TurnInputs
from trial_planner import run_id_for, spend_key
from trial_ports import AskCandidate, CapReached, ObservationResult, ObservedFact, ObserveTarget, PlannerContext
from trial_replay import StaticContexts
from workflows.conversation_execution_workflow import (
    ConversationExecutionInput,
    ConversationExecutionWorkflow,
    ExecutionEventSignal,
)

ASKING = PlannerContext(asks=(AskCandidate("ask_who", True, False, 4.0, 2, label="Who they are"),))
READING = ObservationResult((ObservedFact("site_title", 1, "src.site", "2026-12-22T08:00:00Z", "obs_site"),))
OBSERVING = PlannerContext(observe_targets=(ObserveTarget("public:site", "customer_profiling", "ALPHA_READ"),))
OBSERVE = v2("OBSERVE", capabilityId="ALPHA_READ", target="public:site", purpose="customer_profiling")
PROPOSE = v2("PROPOSE", capabilityId="ALPHA_DRAFT")


class Crash(BaseException):
    pass


class StepModel:
    """A scripted model by step index; a step in `crash_at` kills the process instead of answering."""

    def __init__(self, script: Mapping[int, Mapping[str, Any]], crash_at: int | None = None) -> None:
        self.script, self.crash_at = script, crash_at
        self.steps: list[int] = []

    def propose(self, context: Mapping[str, Any]) -> Mapping[str, Any] | None:
        index = int(context["stepIndex"])
        self.steps.append(index)
        if index == self.crash_at:
            raise Crash
        return self.script.get(index)

    def repair(self, context: Mapping[str, Any], reasons: Any) -> None:
        return None


def rebuild(rig: Rig, model: Any, context: PlannerContext) -> None:
    """A restart: a new planner over the same stored records and ports, with nothing remembered in memory."""
    rig.planner = build_employed_planner(
        rig.declaration,
        text_gate=rig.gate,
        observation=rig.observation,
        spend=rig.spend,
        timeline=rig.timeline,
        facts=rig.facts,
        stop=rig.stop,
        chase=rig.chase,
        contexts=StaticContexts(context),
        model=DigestingModel(model),
        store=rig.store,
        executor=rig.executor,
        strip=rig.strip,
    )


# --- fault 1: AIR provider unavailable -----------------------------------------------------------------------------------------
def test_fault_1_provider_unavailable_is_a_plain_wait_with_no_invented_fact_and_the_next_wake_retries() -> None:
    rig = Rig(context=ASKING, answers=[RuntimeError("provider down")])
    first = rig.run()
    assert first.actions == ["WAIT"] and first.records[0]["stop"] == {"reason": "TIMEOUT"} and first.facts == ()
    assert [line["kind"] for line in first.owner_lines] == ["WAIT"] and rig.facts.values == {}
    rig.generation.answers.append(v2("ASK", askId="ask_who"))
    second = rig.run(rig.wake("turn-2"))
    assert second.actions == ["ASK"] and second.records[0]["gate"]["source"] == "MODEL" and rig.port.calls == 2


# --- fault 2: invalid structured output ----------------------------------------------------------------------------------------
def test_fault_2_invalid_output_gets_one_repair_then_the_scorer_fallback_and_it_is_recorded() -> None:
    bad = {"schemaVersion": 2, "action": "ASK", "askId": "ask_who", "surprise": True}
    rig = Rig(context=ASKING, answers=[bad, bad])
    result = rig.run()
    gate = result.records[0]["gate"]
    assert rig.port.calls == 2 and gate["repairs"] == 1 and gate["source"] == "SCORER" and "PROPOSAL_SHAPE" in gate["refusals"]
    assert result.actions == ["ASK"] and rig.store.get(result.run_id, 0) is not None


# --- fault 3: model timeout ----------------------------------------------------------------------------------------------------
def test_fault_3_a_model_timeout_is_a_wait_with_reason_timeout_and_is_not_retried_in_the_turn() -> None:
    rig = Rig(context=ASKING, answers=[TimeoutError()])
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": "TIMEOUT"}
    assert rig.port.calls == 1 and result.facts == ()


# --- fault 4: WBE reservation failure ------------------------------------------------------------------------------------------
def test_fault_4_a_reasoning_reservation_that_cannot_cover_the_estimate_is_budget_spent_with_no_model_call() -> None:
    rig = Rig(context=ASKING, reservation_paise=40, estimate=50, answers=[v2("WAIT")])
    result = rig.run()
    assert result.records[0]["stop"] == {"reason": "BUDGET_SPENT"} and rig.port.calls == 0 and rig.generation.texts == []
    assert [line["kind"] for line in result.owner_lines] == ["CAP"]


def test_fault_4_a_spend_port_that_answers_cap_reached_is_budget_spent_and_the_costed_step_never_runs() -> None:
    rig = Rig(context=OBSERVING, answers=[OBSERVE])
    rig.observation.results["public:site"] = READING
    rig.spend.reserve = lambda *_args, **_kwargs: CapReached(0)  # type: ignore[method-assign]
    result = rig.run()
    assert result.records[0]["stop"] == {"reason": "BUDGET_SPENT"} and "BUDGET_SPENT" in result.records[0]["gate"]["refusals"]
    assert rig.observation.calls == [] and result.facts == () and [line["kind"] for line in result.owner_lines] == ["CAP"]


# --- fault 5: CE unavailable ---------------------------------------------------------------------------------------------------
def test_fault_5_a_constitutional_check_that_is_down_has_no_effect_gives_a_plain_reason_and_is_recorded() -> None:
    executor = FakeExecutor()
    rig = Rig(gate=FakeGate(raises=True), answers=[PROPOSE, PROPOSE], executor=executor)
    result = rig.run()
    record = result.records[0]
    assert result.actions == ["ESCALATE"] and executor.calls == 0 and result.facts == ()
    assert "TEXT_GATE_UNAVAILABLE" in record["gate"]["refusals"] and result.escalations[0]["to"] == "OWNER"
    assert [line["kind"] for line in result.owner_lines] == ["REFUSAL"] and rig.store.get(result.run_id, 0) == record


# --- fault 6: PR restart mid-run -----------------------------------------------------------------------------------------------
def test_fault_6_a_restart_between_steps_resumes_from_the_stored_step_records() -> None:
    rig = Rig(context=OBSERVING, model=StepModel({0: OBSERVE}, crash_at=1))
    rig.observation.results["public:site"] = READING
    with pytest.raises(Crash):
        rig.run()
    run_id = run_id_for(RELATIONSHIP, "OWNER_TURN", "turn-1")
    stored = rig.store.get(run_id, 0)
    assert stored is not None and rig.store.get(run_id, 1) is None
    after = StepModel({1: PROPOSE})
    rebuild(rig, after, OBSERVING)
    result = rig.run()
    assert result.actions == ["OBSERVE", "PROPOSE"] and after.steps == [1]
    assert len(rig.observation.calls) == 1 and result.records[0] == stored and rig.store.get(run_id, 1) is not None


# --- fault 7: Temporal interruption --------------------------------------------------------------------------------------------
async def test_fault_7_a_dispatch_that_is_retried_after_an_interruption_has_one_effect() -> None:
    async with await WorkflowEnvironment.start_time_skipping() as environment:
        client: Client = environment.client
        attempts: list[str] = []
        second_attempt = asyncio.Event()

        @activity.defn(name="DispatchConversationEmploymentProposal")
        async def dispatch(execution: ConversationExecutionInput) -> None:
            attempts.append(execution.request_hash)
            activity.heartbeat()
            await client.get_workflow_handle(execution.execution_id).signal(
                "AppendConversationExecutionEvent",
                ExecutionEventSignal(
                    "card.proposed",
                    {"cardId": "persisted-result"},
                    datetime.now(timezone.utc).isoformat(),
                    f"employment-proposal:{execution.execution_id}",
                ),
            )
            if len(attempts) == 1:
                raise ApplicationError("Interrupted after the effect was signalled")
            second_attempt.set()

        execution_id = str(uuid.uuid4())
        queue = f"wc225-fault-{execution_id}"
        execution = ConversationExecutionInput(
            "1.0",
            execution_id,
            str(uuid.uuid4()),
            str(uuid.uuid4()),
            "tenant-a",
            "relationship-a",
            "participant-a",
            "CUSTOMER",
            str(uuid.uuid4()),
            "sha256:" + "11" * 32,
            1,
            "en-IN",
            {"text": "x"},
            None,
            "original-request-hash",
            datetime.now(timezone.utc).isoformat(),
            {"body": {}},
        )
        async with Worker(client, task_queue=queue, workflows=[ConversationExecutionWorkflow], activities=[dispatch]):
            handle = await client.start_workflow(ConversationExecutionWorkflow.run, execution, id=execution_id, task_queue=queue)

            await asyncio.wait_for(second_attempt.wait(), 30)
            events = await handle.query("GetConversationExecutionEvents")
            assert [event["eventType"] for event in events].count("card.proposed") == 1
            assert not any(event["eventType"] == "reconciliation.required" for event in events)
            await handle.signal("EmergencyStop")
            assert (await handle.result())["state"] == "STOPPED"
            assert attempts == ["original-request-hash", "original-request-hash"]
        await Replayer(workflows=[ConversationExecutionWorkflow]).replay_workflow(await handle.fetch_history())


# --- fault 8: MCP or tool timeout ----------------------------------------------------------------------------------------------
class FailingExecutor:
    def __init__(self, error: Exception) -> None:
        self.error, self.calls = error, 0

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> Any:
        self.calls += 1
        raise self.error


@pytest.mark.parametrize(("error", "reason"), [(TimeoutError(), "TIMEOUT"), (RuntimeError("connector down"), "TOOL_FAILED")])
def test_fault_8_a_tool_timeout_or_failure_is_a_plain_line_a_recorded_step_and_no_new_authority(
    error: Exception, reason: str
) -> None:
    executor = FailingExecutor(error)
    rig = Rig(answers=[PROPOSE], executor=executor)  # type: ignore[arg-type]
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": reason} and executor.calls == 1
    assert [line["kind"] for line in result.owner_lines] == ["WAIT"] and rig.store.get(result.run_id, 0) == result.records[0]
    assert result.facts == () and result.escalations == [] and result.proposals == []


# --- fault 9: stale or conflicting context -------------------------------------------------------------------------------------
def test_fault_9_a_stale_fact_is_shown_stale_and_a_conflict_is_raised_once() -> None:
    snapshot = {
        "facts": [
            {"key": "site_title", "provenance": "OBSERVED", "value": "Old title", "observedAt": "2026-12-01T08:00:00Z"},
            {"key": "business_name", "provenance": "SAID", "value": "Alpha Shop", "observedAt": "2026-12-01T08:00:00Z"},
            {"key": "business_name", "provenance": "OWNER", "value": "Alpha Stores", "observedAt": "2026-12-10T08:00:00Z"},
        ]
    }
    continuity = read_continuity(snapshot, now=NOW, windows={"site_title": "7d"}, relationship_id=RELATIONSHIP)
    request = request_for(continuity.apply(TurnInputs(owner_said="Please help me with this week.")))
    freshness = {fact["key"]: fact["freshness"] for fact in request["facts"]}
    assert freshness["site_title"] == "STALE" and freshness["earlier value: business_name"] == "SUPERSEDED"
    assert freshness["business_name"] == "CURRENT"
    assert [item["key"] for item in request["corrections"]] == ["business_name"] and len(request["corrections"]) == 1
    assert request["corrections"][0]["was"] == "Alpha Shop" and request["corrections"][0]["now"] == "Alpha Stores"


# --- fault 10: Emergency Stop during a multi-step workflow ----------------------------------------------------------------------
def test_fault_10_an_emergency_stop_mid_workflow_dispatches_nothing_further_and_queued_work_does_not_continue() -> None:
    executor = FakeExecutor()
    model = StepModel({0: OBSERVE, 1: PROPOSE})
    rig = Rig(context=OBSERVING, model=model, executor=executor)
    rig.observation.results["public:site"] = READING
    rig.chase.queued[RELATIONSHIP] = ["TRIAL_ASK_1", "TRIAL_ASK_2"]
    original = rig.observation.observe

    def observe_then_stop(*args: Any, **kwargs: Any) -> Any:
        rig.stop.emergency.add(RELATIONSHIP)
        return original(*args, **kwargs)

    rig.observation.observe = observe_then_stop  # type: ignore[method-assign]
    result = rig.run()
    assert result.actions == ["OBSERVE", "WAIT"] and result.stop_reason == "EMERGENCY_STOP" and executor.calls == 0
    assert result.cancelled_chases == 2 and RELATIONSHIP not in rig.chase.queued and model.steps == [0]
    again = rig.run()
    assert again.actions == ["OBSERVE", "WAIT"] and executor.calls == 0 and model.steps == [0]


# --- fault 11: duplicate or replayed execution request -------------------------------------------------------------------------
def test_fault_11_the_same_request_twice_returns_the_first_result_with_one_effect() -> None:
    executor = FakeExecutor()
    rig = Rig(answers=[PROPOSE, PROPOSE], executor=executor)
    first = rig.run()
    events = len(rig.timeline.events)
    second = rig.run()
    assert executor.calls == 1 and rig.port.calls == 1 and second.records == first.records and second.run_id == first.run_id
    assert len(rig.timeline.events) == events
    assert spend_key(first.run_id, 0) == spend_key(second.run_id, 0)


# --- fault 12: professional artifact or schema incompatibility ----------------------------------------------------------------
def test_fault_12_a_mismatched_artifact_is_refused_with_a_plain_code_and_existing_engagements_are_unaffected() -> None:
    guard = AdmissionActivationGuard("1.3.0", "sha256:" + "2" * 64)
    existing = AdmissionActivationBinding(
        "SYNTHETIC_ALPHA", "3.1.0", "ACTIVE", "sha256:" + "1" * 64, "sha256:" + "2" * 64, "1.3.0", "sha256:" + "3" * 64
    )
    guard.require_admitted(existing)
    for incompatible in (
        replace(existing, runtime_version="1.4.0"),
        replace(existing, artifact_digest="sha256:" + "9" * 64),
        replace(existing, professional_version="3.1"),
        replace(existing, admission_state="WITHDRAWN"),
    ):
        with pytest.raises(AdmissionGuardError) as refused:
            guard.require_admitted(incompatible)
        assert refused.value.code == "ADMISSION_ACTIVATION_DENIED"
    guard.require_admitted(existing)

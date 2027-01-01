# Architecture-Asset: as-implemented-reference-architecture.md#12.1 | finding F5 | story S2 | desired behaviour: WC236-R020
"""WC-236 profiling path, scenario 2 (diagnostic batch 4, now asserting the DESIRED behaviour): two messages of one relationship that arrive without waiting
for each other.

The real route (`POST .../executions`) and the real dispatch activity run both turns on one event loop with a slow scripted model (real sleeps). The turns of one
relationship are now ordered: the later message waits for the earlier one, so it never re-binds the mandate the earlier turn is running under and it starts from
what the earlier turn stored (it neither repeats an answered question nor lets the earlier-finishing turn overwrite the later message's state). A replay of the same
execution is idempotent through the planner's stored steps and the one turn record. See the harness for what is real and what is substituted (the Business Platform
is represented by its source only: ordering there is NOT exercised).
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import test_conversation_execution as tce
import test_wc236_diag_profiling_harness as h
from activities.conversation_dispatch import ConversationDispatchActivity
from professional_runtime_main import app
from routers.conversation_execution import get_bp_service_context, get_conversation_service_context
from trial_planner import run_id_for
from workflows import conversation_execution_workflow as workflow_module

ROOT = h.ROOT
FIRST, SECOND = "We are in Pune", "We sell cakes to families"


@pytest.fixture(autouse=True)
def execution_state(monkeypatch: pytest.MonkeyPatch) -> tce.FakeTemporalClient:
    monkeypatch.setitem(app.dependency_overrides, get_conversation_service_context, get_bp_service_context)
    monkeypatch.setattr(app.state, "relationship_workload_auth", MagicMock())
    monkeypatch.setattr(workflow_module.workflow, "patched", lambda _patch_id: True)
    temporal = tce.FakeTemporalClient()
    app.state.bp_service_jwt_secret = tce.SECRET
    app.state.temporal_client = temporal
    app.state.conversation_constitutional_gateway = tce.FakeConstitutionalGateway()
    app.state.emergency_stop_jwt_validator = tce.FakeEmergencyStopJWTValidator()
    app.state.employment_air_gateway = tce.FakeEmploymentAirGateway()
    app.state.temporal_worker_task = MagicMock(done=MagicMock(return_value=False))
    app.state.relationship_execution_store = MagicMock(is_current_work_item=MagicMock(return_value=True))
    app.state.conversation_stream_poll_seconds = 0
    app.state.conversation_stream_heartbeat_seconds = 60
    return temporal


def wire(monkeypatch: pytest.MonkeyPatch, rig: h.Rig) -> None:
    monkeypatch.setattr(app.state, "trial_induction_client", rig.client, raising=False)
    monkeypatch.setattr(app.state, "trial_planner_hook", rig.gated, raising=False)
    monkeypatch.setattr(
        app.state,
        "runtime_switches",
        SimpleNamespace(value=lambda key: "true" if key == "ai_native_trial_ui" else None),
        raising=False,
    )


class Plans(h.PlannerScript):
    """A planner script that follows a different plan per run, so that two overlapping turns can take different time."""

    def __init__(self) -> None:
        super().__init__()
        self.by_run: dict[str, list[tuple[str, str | None]]] = {}

    def __call__(self, context: dict, refused: list[str]) -> dict:
        self.plan = self.by_run.get(context["runId"], [("WAIT", None)])
        return super().__call__(context, refused)


def start_request(rig: h.Rig, conversation: uuid.UUID, text: str, key: uuid.UUID, context: dict) -> tuple[dict, dict, dict]:
    raw = rig.raw_body(text, "en", key, context)
    headers = tce._headers(tce._service_token(tenant_id=h.TENANT, relationship_id=h.RELATIONSHIP), key)
    return raw, headers, {"url": f"/api/v1/internal/conversations/{conversation}/executions"}


async def post(client, rig: h.Rig, conversation: uuid.UUID, text: str, key: uuid.UUID, context: dict):
    raw, headers, target = start_request(rig, conversation, text, key, context)
    return await client.post(target["url"], headers=headers, json=raw), raw


async def dispatch(execution_id: str) -> None:
    handle = app.state.temporal_client.handles[execution_id]
    await ConversationDispatchActivity(app).dispatch(handle.workflow_input)


def calls_of(rig: h.Rig, message: str, run_id: str) -> list[h.ModelCall]:
    """The model calls of one turn, told apart by what each stage is given (the planner's input has the run id, the reader's and composer's the message)."""
    mine = []
    for call in rig.llm.calls:
        payload = json.loads(call.text)
        if call.stage == "planner" and payload["context"]["runId"] == run_id:
            mine.append(call)
        elif call.stage == "reader" and payload["message"] == message:
            mine.append(call)
        elif call.stage == "composer" and payload["ownerMessage"] == message:
            mine.append(call)
    return mine


def asked_by_adapter(rig: h.Rig, execution_id: str) -> str | None:
    record = rig.bp.turns.get((run_id_for(h.RELATIONSHIP, "ADAPTER_TURN", execution_id), 0))
    return record["asked"]["askId"] if record and record.get("asked") else None


def declared_states(handle: tce.FakeWorkflowHandle) -> dict:
    return next(
        event["data"]["pieceStates"]
        for event in handle.events
        if event["eventType"] == "output.declared" and "pieceStates" in event["data"]
    )


def state_word(piece: object) -> str:
    return str(piece["state"] if isinstance(piece, dict) else piece)


async def overlap(rig: h.Rig, client, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Message A is in its slow planner loop when message B arrives; B's planner is fast. Both carry the same induction context (as Business Platform built it
    before either finished)."""
    wire(monkeypatch, rig)
    first = await rig.turn("yes")  # one settled turn so that the agent's declared context and piece states exist
    context = rig.induction_context()
    conversation = uuid.uuid4()
    script = Plans()
    rig.llm.planner = script
    key_a, key_b = uuid.uuid4(), uuid.uuid4()
    response_a, raw_a = await post(client, rig, conversation, FIRST, key_a, context)
    exec_a = response_a.json()["executionId"]
    script.by_run[run_id_for(h.RELATIONSHIP, "OWNER_TURN", exec_a)] = [("WAIT", None)]
    finished: list[str] = []

    async def run(label: str, execution_id: str) -> None:
        await dispatch(execution_id)
        finished.append(label)

    task_a = asyncio.create_task(run("A", exec_a))
    await asyncio.sleep(0.12)  # 120 ms: A is inside its first model call (each model call sleeps 200 ms)
    response_b, raw_b = await post(client, rig, conversation, SECOND, key_b, context)
    accepted_while_running = response_b.status_code == 202 and not task_a.done()
    exec_b = response_b.json()["executionId"]
    script.by_run[run_id_for(h.RELATIONSHIP, "OWNER_TURN", exec_b)] = [("WAIT", None)]
    await asyncio.gather(task_a, run("B", exec_b))
    return {
        "first": first,
        "exec_a": exec_a,
        "exec_b": exec_b,
        "mandate_a": raw_a["operationalMandate"]["mandateId"],
        "mandate_b": raw_b["operationalMandate"]["mandateId"],
        "accepted_while_running": accepted_while_running,
        "finished": finished,
        "context": context,
    }


def fresh_rig() -> h.Rig:
    return h.Rig(clock=h.Clock(real_scale=0.05), model_delay=4.0)


async def test_wc236_r020_a_second_message_is_accepted_and_runs_after_the_first_never_beside_it(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B's start request is accepted (202) while A is still running, and B's turn waits for A's: no model call of B overlaps a call of A, each message gets exactly
    one reply and one completion (nothing dropped, nothing duplicated), and the turn lock that orders them is in the conversation router."""
    rig = fresh_rig()
    run = await overlap(rig, client, monkeypatch)
    assert run["accepted_while_running"] is True and run["finished"] == ["A", "B"]
    a = calls_of(rig, FIRST, run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_a"]))
    b = calls_of(rig, SECOND, run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_b"]))
    assert a and b
    assert max(call.wall[1] for call in a) <= min(
        call.wall[0] for call in b
    )  # strictly ordered: A's last call ended before B's first began
    for execution in (run["exec_a"], run["exec_b"]):
        kinds = [event["eventType"] for event in app.state.temporal_client.handles[execution].events]
        assert (
            kinds.count("response.delta") == 1
            and kinds.count("execution.completed") == 1
            and kinds.count("execution.failed") == 0
        )
    router = (ROOT / "src/professional-runtime/routers/conversation_execution.py").read_text(encoding="utf-8")
    assert "class _RelationshipTurns" in router and "_TURNS.turn(" in router


async def test_wc236_r020_the_later_message_never_rebinds_the_turn_under_the_earlier_one(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every model call of a message is made under that message's execution and mandate; the pass minted for it names that message's mandate as its parent."""
    rig = fresh_rig()
    run = await overlap(rig, client, monkeypatch)
    a = calls_of(rig, FIRST, run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_a"]))
    b = calls_of(rig, SECOND, run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_b"]))
    assert {call.invocation_id for call in a} == {run["exec_a"]}
    assert {call.invocation_id for call in b} == {run["exec_b"]}

    def mints(execution: str) -> set[str]:
        return {
            mint["parentMandateId"]
            for mint in rig.mints
            if execution in mint["turnId"] or run_id_for(h.RELATIONSHIP, "OWNER_TURN", execution) in mint["turnId"]
        }

    assert mints(run["exec_a"]) == {run["mandate_a"]} and mints(run["exec_b"]) == {run["mandate_b"]}


async def test_wc236_r020_the_second_message_starts_from_what_the_first_stored_and_does_not_repeat_an_answered_question(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B was sent with the piece states Business Platform held before A finished, but B starts after A: it reads the states A left, so it does not ask `where`
    again, declares both facts, and the later message owns the stored state."""
    rig = fresh_rig()
    run = await overlap(rig, client, monkeypatch)
    states_a = declared_states(app.state.temporal_client.handles[run["exec_a"]])
    states_b = declared_states(app.state.temporal_client.handles[run["exec_b"]])
    assert states_a["where"]["state"] != "WAIT"
    assert states_b["where"]["state"] != "WAIT" and states_b["serv"]["state"] != "WAIT"
    payload_b = rig.adapter_calls[2]  # [0] the settled first turn, [1] A, [2] B
    assert state_word(payload_b["pieceStates"]["where"]) != "WAIT"
    assert asked_by_adapter(rig, run["exec_b"]) != "ask_where"
    assert rig.bp.facts[h.RELATIONSHIP]["last_ask"] == asked_by_adapter(rig, run["exec_b"])


async def test_wc236_r020_the_same_message_sent_twice_is_one_execution(
    client, monkeypatch: pytest.MonkeyPatch, execution_state: tce.FakeTemporalClient
) -> None:
    """Idempotency is the Idempotency-Key: an identical retry gives 202 then 200 with the same execution id and ONE workflow; the same key with a different body is
    refused 409; a different key for the same text is a second execution."""
    rig = h.Rig()
    wire(monkeypatch, rig)
    conversation, key = uuid.uuid4(), uuid.uuid4()
    raw, headers, target = start_request(rig, conversation, FIRST, key, rig.induction_context())
    first = await client.post(target["url"], headers=headers, json=raw)
    again = await client.post(target["url"], headers=headers, json=raw)
    assert first.status_code == 202 and again.status_code == 200 and first.json()["executionId"] == again.json()["executionId"]
    assert len(execution_state.started) == 1
    changed, _ = await post(
        client, rig, conversation, FIRST, key, rig.induction_context()
    )  # a fresh message id under the same key
    assert (
        changed.status_code == 409
        and changed.json()["code"] == "EXECUTION_IDEMPOTENCY_CONFLICT"
        and len(execution_state.started) == 1
    )
    other, _ = await post(client, rig, conversation, FIRST, uuid.uuid4(), rig.induction_context())
    assert (
        other.status_code == 202
        and other.json()["executionId"] != first.json()["executionId"]
        and len(execution_state.started) == 2
    )


async def test_wc236_r020_a_replayed_dispatch_does_not_pay_the_planner_twice_nor_record_the_turn_twice() -> None:
    """The planner's steps are unique on (run, step): a replay finds them (TURN_GET) and makes no planner model call; the turn record is written once
    (TURN_APPEND), so a retry, a restart or a second worker repeats no planner step and no record. The replay's own reservations are idempotent (replayed)."""
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    key = uuid.uuid4()
    first = await rig.turn("yes", key=key, advance=False)
    mark = len(rig.billing.log)
    context_after_first = json.dumps(rig.bp.facts[h.RELATIONSHIP]["planner_context"], sort_keys=True)
    again = await rig.turn("yes", key=key, advance=False)
    assert first.execution_id == again.execution_id
    assert first.model["planner_propose"] >= 1 and again.model.get("planner_propose", 0) == 0
    assert len(rig.records(again)) == len(rig.records(first)) and rig.records(again) == rig.records(first)
    adapter_turns = [
        turn for turn in rig.bp.turns if turn[0] == run_id_for(h.RELATIONSHIP, "ADAPTER_TURN", str(first.execution_id))
    ]
    assert len(adapter_turns) == 1
    assert (
        json.dumps(rig.bp.facts[h.RELATIONSHIP]["planner_context"], sort_keys=True) == context_after_first
    )  # a replay remembers nothing twice
    replayed = [entry for entry in rig.billing.log[mark:] if entry["op"] == "reserve"]
    assert replayed and all(entry["replayed"] for entry in replayed)


def test_wc236_r020_business_platform_orders_the_admission_of_messages() -> None:
    """Source read only (the C# is NOT exercised here): `ConversationService` takes `LockConversationAsync` (`wc134:conversation-batch:...`) and then assigns
    `NextMessageSequence++`, so messages get an order at admission; the Professional Runtime now orders their execution per relationship."""
    service = (ROOT / "src/business-platform/Services/ConversationService.cs").read_text(encoding="utf-8")
    admission = (ROOT / "src/business-platform/Services/ConversationPendingStartAdmission.cs").read_text(encoding="utf-8")
    assert "LockConversationAsync" in service and service.index("LockConversationAsync") < service.index("NextMessageSequence++")
    assert "wc134:conversation-batch:" in admission


# ---------------------------------------------------------------- R020: the durable lease orders turns across workers and restarts
def test_wc236_r020_the_turn_lease_orders_two_workers_and_the_same_execution_takes_it_again() -> None:
    from trial_planner_runtime import BpTurnLease

    rig = h.Rig(lease=True)
    lease = rig.hook._lease
    assert lease.acquire(h.RELATIONSHIP, "exec-a") == "GRANTED"
    assert lease.acquire(h.RELATIONSHIP, "exec-b") == "BUSY"  # another worker's turn of the same relationship waits
    assert lease.acquire(h.RELATIONSHIP, "exec-a") == "GRANTED"  # a retry or a restart of the same execution
    lease.release(h.RELATIONSHIP, "exec-b")  # only the holder can release
    assert rig.bp.leases[h.RELATIONSHIP] == BpTurnLease.holder_for("exec-a")
    lease.release(h.RELATIONSHIP, "exec-a")
    assert lease.acquire(h.RELATIONSHIP, "exec-b") == "GRANTED"
    rig.bp.lease_expired = True  # the holder died and its lifetime passed
    assert lease.acquire(h.RELATIONSHIP, "exec-c") == "GRANTED"


async def test_wc236_r020_a_turn_that_cannot_get_the_lease_is_retried_never_run_beside_the_other_and_the_lease_is_released_after() -> (
    None
):
    rig = h.Rig(lease=True)
    rig.bp.leases[h.RELATIONSHIP] = "x:another-workers-execution"
    with pytest.raises(RuntimeError, match="TURN_ORDERING_BUSY"):
        await rig.turn("yes")
    assert rig.adapter_calls == [] and rig.llm.calls == []  # nothing of the turn ran
    rig.bp.leases.clear()
    answered = await rig.turn("yes")
    assert answered.reply and h.RELATIONSHIP not in rig.bp.leases  # released when the turn ended


async def test_wc236_r020_a_restarted_turn_retakes_its_own_lease_and_repeats_no_planner_step_and_no_record() -> None:
    from trial_planner_runtime import BpTurnLease

    rig = h.Rig(lease=True)
    rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    key = uuid.uuid4()
    first = await rig.turn("yes", key=key, advance=False)
    rig.bp.leases[h.RELATIONSHIP] = BpTurnLease.holder_for(str(first.execution_id))  # a crash before the release
    again = await rig.turn("yes", key=key, advance=False)
    assert again.model.get("planner_propose", 0) == 0 and rig.records(again) == rig.records(first)
    run = run_id_for(h.RELATIONSHIP, "ADAPTER_TURN", str(first.execution_id))
    assert len([turn for turn in rig.bp.turns if turn[0] == run]) == 1
    assert h.RELATIONSHIP not in rig.bp.leases


# ---------------------------------------------------------------- R020: message order, durable across workers, restarts and retries
def _workers():
    """Two workers (two lease clients) of one relationship over the same Business Platform state."""
    from trial_planner_runtime import BpTurnLease

    rig = h.Rig(lease=True)
    return (
        rig,
        BpTurnLease(rig.bp, wait_seconds=0.0, poll_seconds=0.0),
        BpTurnLease(rig.bp, wait_seconds=0.0, poll_seconds=0.0, grace_seconds=120),
    )


def test_wc236_r020_messages_run_in_acceptance_order_across_two_workers_even_if_the_later_one_is_picked_up_first() -> None:
    rig, worker_a, worker_b = _workers()
    rel = h.RELATIONSHIP
    assert (
        worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "BUSY"
    )  # the later message arrived first: it waits for message 4
    assert worker_a.acquire(rel, "exec-1", sequence=4, previous=None) == "GRANTED"
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "BUSY"  # 4 is running
    worker_a.release(rel, "exec-1")  # 4 finished: DONE
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "GRANTED"
    assert rig.bp.order[rel][4][0] == "DONE" and rig.bp.order[rel][6][0] == "RUN"


def test_wc236_r020_a_restarted_holder_resumes_its_own_place_and_the_later_message_still_waits() -> None:
    from trial_planner_runtime import BpTurnLease

    rig, worker_a, worker_b = _workers()
    rel = h.RELATIONSHIP
    assert worker_a.acquire(rel, "exec-1", sequence=4) == "GRANTED"
    restarted = BpTurnLease(
        rig.bp, wait_seconds=0.0, poll_seconds=0.0
    )  # the worker restarted: a fresh client, the same execution
    assert restarted.acquire(rel, "exec-1", sequence=4) == "GRANTED"
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "BUSY"


def test_wc236_r020_a_retry_after_a_lost_response_repeats_nothing_and_never_overtakes_the_next_message() -> None:
    rig, worker_a, worker_b = _workers()
    rel = h.RELATIONSHIP
    assert worker_a.acquire(rel, "exec-1", sequence=4) == "GRANTED"
    worker_a.release(rel, "exec-1")  # the turn finished but its response was lost
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "GRANTED"  # the next message starts
    assert (
        worker_a.acquire(rel, "exec-1", sequence=4) == "BUSY"
    )  # the retry waits for the running message: it does not overtake it
    worker_b.release(rel, "exec-2")
    assert (
        worker_a.acquire(rel, "exec-1", sequence=4) == "GRANTED"
    )  # and then finds its place DONE: the replay is idempotent (TURN_GET)
    assert rig.bp.order[rel][4][0] == "DONE"


def test_wc236_r020_a_failed_turn_keeps_its_place_for_its_own_retry() -> None:
    _rig, worker_a, worker_b = _workers()
    rel = h.RELATIONSHIP
    assert worker_a.acquire(rel, "exec-1", sequence=4) == "GRANTED"
    worker_a.release(rel, "exec-1", terminal=False)  # the turn raised: not finished
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "BUSY"
    assert worker_a.acquire(rel, "exec-1", sequence=4) == "GRANTED"


def test_wc236_r020_an_earlier_turn_whose_lease_expired_is_recorded_abandoned_and_the_next_message_goes_on() -> None:
    rig, worker_a, worker_b = _workers()
    rel = h.RELATIONSHIP
    assert worker_a.acquire(rel, "exec-1", sequence=4) == "GRANTED"  # and the worker dies
    rig.bp.lease_expired = True
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "GRANTED"
    assert rig.bp.order[rel][4][0] == "ABANDONED"


def test_wc236_r020_an_earlier_message_that_never_arrives_is_waited_for_only_for_the_grace() -> None:
    rig, _worker_a, worker_b = _workers()
    rel = h.RELATIONSHIP
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "BUSY"
    rig.bp.now = 119.0
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "BUSY"
    rig.bp.now = 121.0  # past the grace since message 6 first waited
    assert worker_b.acquire(rel, "exec-2", sequence=6, previous=4) == "GRANTED"
    assert rig.bp.order[rel][4][0] == "ABANDONED"

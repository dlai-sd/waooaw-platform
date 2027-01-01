# Architecture-Asset: as-implemented-reference-architecture.md#12.1 | finding F5 | story S2 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 4, scenario 2: two messages of one relationship that arrive without waiting for each other. CHARACTERISATION tests.

The real route (`POST .../executions`) and the real dispatch activity run both turns on one event loop with a slow scripted model (real sleeps). Question: does the
pipeline serialise per relationship or conversation (a lock, an idempotency rule, the turn binding), run in parallel, or drop or duplicate?
Answer in short: it runs in parallel, drops nothing and duplicates nothing, and shares ONE per-relationship binding and ONE per-relationship state, so the later message
re-binds the earlier one and the later-finishing turn (not the later message) wins the stored state. See the harness for what is real and what is substituted
(the Business Platform is represented by its source only: ordering there is NOT exercised).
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
    script.by_run[run_id_for(h.RELATIONSHIP, "OWNER_TURN", exec_a)] = [h._O] * 5 + [("WAIT", None)]
    finished: list[str] = []

    async def run(label: str, execution_id: str) -> None:
        await dispatch(execution_id)
        finished.append(label)

    task_a = asyncio.create_task(run("A", exec_a))
    await asyncio.sleep(0.12)  # 120 ms: A is inside its second or third planner call (each model call sleeps 50 ms)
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
    return h.Rig(clock=h.Clock(real_scale=0.05), model_delay=1.0)


async def test_wc236_diag_profiling_s2_a_second_message_is_accepted_and_run_in_parallel_with_the_first(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PREDICTION: nothing in the Professional Runtime serialises the messages of one relationship: each message is its own execution and its own workflow.
    ACTUAL: confirmed. B's start request is accepted (202) while A is still running; the two turns' model calls overlap in wall-clock time and interleave
    (A, A, B, A, B ...); both complete with exactly one reply and one completion each (nothing dropped, nothing duplicated); there is no lock, semaphore or
    per-relationship queue in the conversation router, its dispatch activity or the planner hook.
    INVARIANT: one owner, one conversation, one answer at a time: not enforced here."""
    rig = fresh_rig()
    run = await overlap(rig, client, monkeypatch)
    assert run["accepted_while_running"] is True
    a = calls_of(rig, FIRST, run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_a"]))
    b = calls_of(rig, SECOND, run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_b"]))
    assert len(a) == 8 and len(b) == 3  # A: 6 planner + reader + composer; B: 1 planner + reader + composer
    assert any(
        x.wall[0] < y.wall[1] and y.wall[0] < x.wall[1] for x in a for y in b
    )  # at least one pair of A and B calls ran at the same time
    order = "".join("A" if call in a else "B" for call in sorted(a + b, key=lambda call: call.wall[0]))
    assert "AB" in order and "BA" in order  # interleaved, not A then B
    for execution in (run["exec_a"], run["exec_b"]):
        kinds = [event["eventType"] for event in app.state.temporal_client.handles[execution].events]
        assert (
            kinds.count("response.delta") == 1
            and kinds.count("execution.completed") == 1
            and kinds.count("execution.failed") == 0
        )
    sources = "".join(
        (ROOT / "src/professional-runtime" / name).read_text(encoding="utf-8")
        for name in (
            "routers/conversation_execution.py",
            "activities/conversation_dispatch.py",
            "trial_induction_planner.py",
            "trial_planner_runtime.py",
        )
    )
    assert (
        "asyncio.Lock" not in sources and "Semaphore" not in sources and "threading.Lock" not in sources.replace("self._lock", "")
    )


async def test_wc236_diag_profiling_s2_the_later_message_rebinds_the_turn_under_the_earlier_one(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PREDICTION: `TenantScope` holds ONE bound turn per relationship (`_bound[relationship_id]`), set by `before_turn`, and the model calls read it when they are made.
    ACTUAL: after B's `before_turn`, the binding is B's (execution id and mandate). A's calls made afterwards carry B's execution as the tool context `invocation_id`,
    and the passes minted for A's later calls (planner, reader, composer) name B's mandate as `parentMandateId`; A's calls made before B arrived carry A's.
    The dict has exactly one entry. A turn can therefore spend and be authorised under another message's mandate.
    INVARIANT: a model call is authorised by the mandate of the message that caused it."""
    rig = fresh_rig()
    run = await overlap(rig, client, monkeypatch)
    a = calls_of(rig, FIRST, run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_a"]))
    assert len(rig.scope._bound) == 1 and rig.scope.turn(h.RELATIONSHIP).execution_ref == run["exec_b"]
    assert {call.invocation_id for call in a} == {run["exec_a"], run["exec_b"]}
    assert (
        a[0].invocation_id == run["exec_a"] and a[-1].invocation_id == run["exec_b"]
    )  # the first call before B arrived, the last (the composer) after
    a_mints = [
        mint
        for mint in rig.mints
        if run["exec_a"] in mint["turnId"] or run_id_for(h.RELATIONSHIP, "OWNER_TURN", run["exec_a"]) in mint["turnId"]
    ]
    assert {mint["parentMandateId"] for mint in a_mints} == {run["mandate_a"], run["mandate_b"]}
    assert a_mints[0]["parentMandateId"] == run["mandate_a"] and a_mints[-1]["parentMandateId"] == run["mandate_b"]


async def test_wc236_diag_profiling_s2_the_turn_that_finishes_last_owns_the_stored_state_and_the_second_message_repeats_an_answered_question(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PREDICTION: both turns read the piece states Business Platform held when they were sent, and the state the agent returns is stored per relationship.
    ACTUAL: A ('We are in Pune') and B ('We sell cakes to families') were sent with the same piece states, so neither saw the other's fact: A declares `where` and not
    `serv`, B declares `serv` and not `where`; B (sent second) asks `ask_where`, which A has just answered. B finishes first, A last, so the stored `last_ask` is A's
    although B is the newer message. Run one after the other the same two messages end with both facts placed and a different question asked.
    INVARIANT: the latest message should win, and the second question should follow the first answer."""
    rig = fresh_rig()
    run = await overlap(rig, client, monkeypatch)
    states_a = declared_states(app.state.temporal_client.handles[run["exec_a"]])
    states_b = declared_states(app.state.temporal_client.handles[run["exec_b"]])
    assert states_a["where"]["state"] != "WAIT" and states_a["serv"]["state"] == "WAIT"
    assert states_b["serv"]["state"] != "WAIT" and states_b["where"]["state"] == "WAIT"
    adapter_payloads = rig.adapter_calls[1:3]
    assert adapter_payloads[0]["pieceStates"] == adapter_payloads[1]["pieceStates"]
    assert asked_by_adapter(rig, run["exec_b"]) == "ask_where" and asked_by_adapter(rig, run["exec_a"]) != "ask_where"
    assert run["finished"] == ["B", "A"]
    assert (
        rig.bp.facts[h.RELATIONSHIP]["last_ask"] == asked_by_adapter(rig, run["exec_a"]) != asked_by_adapter(rig, run["exec_b"])
    )
    sequential = h.Rig()
    await sequential.turn("yes")
    await sequential.turn(FIRST)
    second = await sequential.turn(SECOND)
    assert second.turn["pieceStates"]["where"]["state"] != "WAIT" and second.turn["pieceStates"]["serv"]["state"] != "WAIT"
    assert (sequential.adapter_record(second) or {})["asked"]["askId"] != "ask_where"


async def test_wc236_diag_profiling_s2_the_same_message_sent_twice_is_one_execution(
    client, monkeypatch: pytest.MonkeyPatch, execution_state: tce.FakeTemporalClient
) -> None:
    """PREDICTION: idempotency is the Idempotency-Key: the execution id is derived from it, the workflow id is the execution id.
    ACTUAL: an identical retry (same key, same body) gives 202 then 200 with the same execution id and ONE workflow started; the same key with a different message body is
    refused 409 (idempotency conflict); a different key for the same text is a second execution (a double tap with a fresh key is a new message).
    INVARIANT: a retried send does not run twice."""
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


async def test_wc236_diag_profiling_s2_a_replayed_dispatch_finds_the_planner_steps_stored_but_runs_the_reader_composer_and_adapter_again() -> (
    None
):
    """PREDICTION: the planner's steps are unique on (run, step) in the store, so a replayed dispatch finds them (`TURN_GET`) instead of calling the model again.
    ACTUAL: the same execution dispatched twice: the second run makes NO planner model call (every step is replayed from the store) and writes no second ADAPTER_TURN
    record; it does call the reader and the composer again (their reservations are idempotent: replayed) and the adapter again, and the reply is appended again.
    The replay is NOT a replay for the adapter: the request is identical but the planner state the first run stored has changed (`observationFailed` goes from [] to
    11 pieces, derived from the stored context), so the second run asks a different question (`who` then `where`). In production the workflow's `dispatch_result_key`
    would keep the first reply (the recording handle here does not deduplicate; not exercised). Whether AIR returns the stored answer to a repeated pass is not exercised.
    INVARIANT: a replay does not pay for the planner twice; the other stages are not protected by the store and the adapter's answer is not stable across a replay."""
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    key = uuid.uuid4()
    first = await rig.turn("yes", key=key, advance=False)
    mark = len(rig.billing.log)
    again = await rig.turn("yes", key=key, advance=False)
    assert first.execution_id == again.execution_id
    assert (
        first.model["planner_propose"] == 4
        and again.model.get("planner_propose", 0) == 0
        and again.model["reader"] == 1
        and again.model["composer"] == 1
    )
    assert len(rig.records(again)) == 4 and rig.records(again) == rig.records(first)  # the same stored steps, not new ones
    assert (
        len([turn for turn in rig.bp.turns if turn[0] == run_id_for(h.RELATIONSHIP, "ADAPTER_TURN", str(first.execution_id))])
        == 1
    )
    replayed = [entry for entry in rig.billing.log[mark:] if entry["op"] == "reserve"]
    assert (
        replayed
        and all(entry["replayed"] for entry in replayed)
        and {h.category(entry["turn"]) for entry in replayed} == {"reader", "composer"}
    )
    assert (
        len(rig.adapter_calls) == 2
        and rig.adapter_calls[0]["planner"]["observationFailed"] == []
        and len(rig.adapter_calls[1]["planner"]["observationFailed"]) == 11
    )
    assert again.handle.reply() != first.handle.reply() and (rig.adapter_record(first) or {})["asked"]["askId"] == "ask_who"


def test_wc236_diag_profiling_s2_business_platform_orders_the_admission_of_messages_not_their_execution() -> None:
    """PREDICTION: BP takes a per-conversation advisory lock when it admits a message and numbers it, and starts each message's execution on its own.
    ACTUAL (source read only; the C# is NOT exercised here): `ConversationService` takes `LockConversationAsync` (`wc134:conversation-batch:...`) and then assigns
    `NextMessageSequence++`, so messages get an order; nothing between the lock and the execution start waits for an earlier execution to finish. The Professional Runtime
    (tests above) then runs them in parallel. Whether a trial message can be folded into a batch (`batchTask`) is not established.
    INVARIANT: unverified beyond the source; listed as an open item."""
    service = (ROOT / "src/business-platform/Services/ConversationService.cs").read_text(encoding="utf-8")
    admission = (ROOT / "src/business-platform/Services/ConversationPendingStartAdmission.cs").read_text(encoding="utf-8")
    assert "LockConversationAsync" in service and service.index("LockConversationAsync") < service.index("NextMessageSequence++")
    assert "wc134:conversation-batch:" in admission

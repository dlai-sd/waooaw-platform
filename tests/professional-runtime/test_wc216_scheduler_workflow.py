# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §6, §8, §12 GK-R006 to GK-R010, GK-R016, GK-R021, GK-R022
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R028, WC216-R030, WC216-R031 (the replayer shape only), WC216-R039 to WC216-R042, WC216-R048
# constitutional_basis: C-001, C-023, C-059; ADR-015
"""SchedulerWorkflow in the real Temporal test environment: timers are skipped, the dispatch activity is scripted, and every history is replayed."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

from temporalio import activity
from temporalio.exceptions import ApplicationError
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Replayer, Worker

import wc216_support as support
from scheduler import SCHEDULE_RUN_TIMEOUT_DAYS, SCHEDULER_TASK_QUEUE
from scheduler.contracts import (
    DispatchOutcome,
    DispatchRequest,
    ScheduleInput,
    ScheduleStateUpdate,
    SlotMovedSignal,
    VersionChangedSignal,
)
from scheduler.runtime import MAX_CONCURRENT_ACTIVITIES, MAX_CONCURRENT_WORKFLOW_TASKS, build_scheduler_worker
from scheduler.service import TemporalWorkflowStarter, schedule_workflow_id
from workflows.scheduler_workflow import DISPATCH_RETRY_POLICY, SchedulerWorkflow


class Script:
    """The dispatch activity scripted outcome by outcome, and every recorded step kept."""

    def __init__(self, *outcomes: DispatchOutcome | Exception) -> None:
        self.outcomes = list(outcomes)
        self.dispatches: list[DispatchRequest] = []
        self.records: list[ScheduleStateUpdate] = []

    def activities(self) -> list[Any]:
        @activity.defn(name="DispatchApprovedArtifact")
        async def dispatch(request: DispatchRequest) -> DispatchOutcome:
            self.dispatches.append(request)
            outcome = self.outcomes.pop(0) if self.outcomes else DispatchOutcome("PUBLISHED", receipt_ref="receipt-1")
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        @activity.defn(name="RecordScheduleState")
        async def record(update: ScheduleStateUpdate) -> None:
            self.records.append(update)

        return [dispatch, record]

    @property
    def states(self) -> list[str]:
        return [record.state for record in self.records]

    @property
    def events(self) -> list[str | None]:
        return [record.event for record in self.records]


def slot_after(**delta: float) -> datetime:
    return datetime.now(timezone.utc) + timedelta(**delta)


def plan(slot: datetime, **overrides: Any) -> ScheduleInput:
    values: dict[str, Any] = {
        "booking_id": str(uuid.uuid4()),
        "tenant_id": support.TENANT,
        "relationship_id": support.RELATIONSHIP,
        "item_id": support.ITEM,
        "item_version": 1,
        "artifact_id": support.ARTIFACT,
        "artifact_digest": support.DIGEST,
        "channel": "instagram",
        "scheduled_for": slot.isoformat(),
        "retry_once": True,
        "retry_delay_seconds": 300,
    }
    values.update(overrides)
    return ScheduleInput(**values)


async def run(script: Script, schedule: ScheduleInput, *signals: tuple[str, Any]) -> dict[str, Any]:
    """Start, signal while the workflow sleeps, run to the end under skipped time, then replay the recorded history."""
    async with await WorkflowEnvironment.start_time_skipping() as environment:
        queue = f"wc216-{uuid.uuid4()}"
        async with Worker(environment.client, task_queue=queue, workflows=[SchedulerWorkflow], activities=script.activities()):
            handle = await environment.client.start_workflow(
                SchedulerWorkflow.run,
                schedule,
                id=schedule_workflow_id(schedule.booking_id),
                task_queue=queue,
                run_timeout=timedelta(days=SCHEDULE_RUN_TIMEOUT_DAYS),
            )
            for name, argument in signals:
                await handle.signal(name, argument)
            result: dict[str, Any] = await handle.result()
        await Replayer(workflows=[SchedulerWorkflow]).replay_workflow(await handle.fetch_history())
    return result


async def test_the_workflow_waits_for_the_slot_dispatches_once_and_completes_with_the_receipt() -> None:
    script = Script()
    slot = slot_after(days=2)
    result = await run(script, plan(slot))
    assert (result["state"], result["receiptRef"]) == ("COMPLETED", "receipt-1")
    assert len(script.dispatches) == 1 and script.dispatches[0].attempt == 0
    assert script.states == ["WAITING", "COMPLETED"] and script.events == [None, "execution.completed"]


async def test_the_dispatch_activity_has_temporal_retries_off_and_a_crash_is_an_unknown_outcome() -> None:
    """WC216-R030 (GK-R021): one attempt, whatever happens; a Temporal retry would double-publish."""
    assert DISPATCH_RETRY_POLICY.maximum_attempts == 1
    script = Script(ApplicationError("worker died mid-call"))
    result = await run(script, plan(slot_after(days=1)))
    assert len(script.dispatches) == 1
    assert (result["state"], result["reason"]) == ("SLIPPED", "DISPATCH_ACTIVITY_FAILED")


async def test_a_non_spending_failure_retries_once_and_a_second_failure_slips_with_no_third_attempt() -> None:
    """WC216-R039 (GK-R007, level 3 case 12)."""
    failure = DispatchOutcome("RETRYABLE_FAILURE", "CONFLICT")
    script = Script(failure, failure, failure)
    result = await run(script, plan(slot_after(days=2)))
    assert (result["state"], result["reason"]) == ("SLIPPED", "CONFLICT")
    assert len(script.dispatches) == 2  # the first and the one retry; never a third
    assert script.states == ["WAITING", "RETRYING", "SLIPPED"] and script.events[-1] == "execution.slipped"
    first, retry = (datetime.fromisoformat(call.scheduled_for) for call in script.dispatches)
    assert retry - first >= timedelta(seconds=300) and script.dispatches[1].attempt == 1
    recovered = Script(failure)
    assert (await run(recovered, plan(slot_after(days=2))))["state"] == "COMPLETED"
    assert len(recovered.dispatches) == 2


async def test_a_plan_that_forbids_the_retry_slips_on_the_first_failure() -> None:
    script = Script(DispatchOutcome("RETRYABLE_FAILURE", "CONFLICT"))
    result = await run(script, plan(slot_after(days=2), retry_once=False))
    assert (result["state"], len(script.dispatches)) == ("SLIPPED", 1)


async def test_a_spending_or_unknown_outcome_action_is_never_retried_by_the_workflow() -> None:
    """WC216-R040 (GK-R008): the provider was asked by the activity; the workflow sends nothing a second time."""
    spending = Script(DispatchOutcome("RETRYABLE_FAILURE", "CONFLICT"))
    result = await run(spending, plan(slot_after(days=2), spends_money=True))
    assert (result["state"], len(spending.dispatches)) == ("SLIPPED", 1)
    unknown = Script(DispatchOutcome("UNKNOWN_OUTCOME", "UNKNOWN_OUTCOME"))
    result = await run(unknown, plan(slot_after(days=2)))
    assert (result["state"], result["reason"], len(unknown.dispatches)) == ("SLIPPED", "UNKNOWN_OUTCOME", 1)


async def test_an_emergency_stop_halts_a_waiting_schedule_before_any_dispatch() -> None:
    """WC216-R041 (GK-R009)."""
    script = Script()
    result = await run(script, plan(slot_after(days=2)), ("stop", None))
    assert (result["state"], result["reason"], script.dispatches) == ("HALTED", "EMERGENCY_STOP", [])
    assert script.events[-1] == "execution.halted"


async def test_a_late_provider_success_after_a_stop_is_evidence_only() -> None:
    """WC216-R041: the stop arrives while the call is in flight; the receipt is kept and the outcome is HALTED."""
    async with await WorkflowEnvironment.start_time_skipping() as environment:
        script = Script()
        schedule = plan(slot_after(days=1))
        workflow_id = schedule_workflow_id(schedule.booking_id)

        @activity.defn(name="DispatchApprovedArtifact")
        async def dispatch(request: DispatchRequest) -> DispatchOutcome:
            script.dispatches.append(request)
            await environment.client.get_workflow_handle(workflow_id).signal("stop")
            return DispatchOutcome("PUBLISHED", receipt_ref="receipt-late")

        _, record = script.activities()
        queue = f"wc216-{uuid.uuid4()}"
        async with Worker(environment.client, task_queue=queue, workflows=[SchedulerWorkflow], activities=[dispatch, record]):
            handle = await environment.client.start_workflow(SchedulerWorkflow.run, schedule, id=workflow_id, task_queue=queue)
            result = await handle.result()
        assert (result["state"], result["receiptRef"]) == ("HALTED", "receipt-late")
        assert script.records[-1].event == "execution.halted" and script.records[-1].receipt_ref == "receipt-late"
        await Replayer(workflows=[SchedulerWorkflow]).replay_workflow(await handle.fetch_history())


async def test_an_expired_approval_or_a_revoked_connection_cancels_the_run_with_its_reason() -> None:
    """WC216-R042 (GK-R010) and WC216-R038 (GK-R006): the activity's refusal ends the schedule; nothing is dispatched again."""
    for code in ("APPROVAL_EXPIRED", "CHANNEL_NOT_READY"):
        script = Script(DispatchOutcome("CANCELLED", code))
        result = await run(script, plan(slot_after(days=2)))
        assert (result["state"], result["reason"], len(script.dispatches)) == ("CANCELLED", code, 1)
        assert script.events[-1] == "execution.cancelled"


async def test_the_owner_moving_the_slot_is_followed() -> None:
    """WC216-R048 (GK-R016): the dispatch happens at the new slot, and the move is on the timeline."""
    script = Script()
    original = slot_after(days=2)
    moved = original + timedelta(days=1)
    result = await run(script, plan(original), ("slot_moved", SlotMovedSignal(moved.isoformat())))
    assert result["state"] == "COMPLETED"
    assert datetime.fromisoformat(script.dispatches[0].scheduled_for) == moved
    assert "schedule.moved" in script.events


async def test_the_owner_editing_the_item_cancels_the_run_on_the_new_version() -> None:
    """WC216-R048: the workflow was scheduled for version 1; version 2 is a new proposal, not this run."""
    script = Script()
    result = await run(script, plan(slot_after(days=2)), ("version_changed", VersionChangedSignal(2)))
    assert (result["state"], result["reason"], script.dispatches) == ("CANCELLED", "VERSION_CHANGED", [])
    same = Script()
    assert (await run(same, plan(slot_after(days=2)), ("version_changed", VersionChangedSignal(1))))["state"] == "COMPLETED"


async def test_a_withdrawal_signal_cancels_the_run() -> None:
    script = Script()
    result = await run(script, plan(slot_after(days=2)), ("cancel", "CHANNEL_NOT_READY"))
    assert (result["state"], result["reason"], script.dispatches) == ("CANCELLED", "CHANNEL_NOT_READY", [])


async def test_a_slot_the_activity_moves_is_waited_for_and_dispatched_again() -> None:
    """The slot no longer holds at fire time (quiet window, cap or gap): the workflow follows the activity's new slot."""
    first = slot_after(days=2)
    later = first + timedelta(hours=11)
    script = Script(DispatchOutcome("MOVED", "QUIET_WINDOW", moved_to=later.isoformat()))
    result = await run(script, plan(first))
    assert result["state"] == "COMPLETED" and len(script.dispatches) == 2
    assert datetime.fromisoformat(script.dispatches[1].scheduled_for) == later
    assert script.states == ["WAITING", "WAITING", "COMPLETED"] and script.events[1] == "schedule.moved"


async def test_a_workflow_sleeping_72_hours_runs_to_its_slot_and_its_history_replays() -> None:
    """WC216-R031, the replayer half: the 72-hour shape completes and replays. The real server's behaviour is the Demo qualification."""
    script = Script()
    result = await run(script, plan(slot_after(hours=72)))
    assert result["state"] == "COMPLETED"


async def test_the_second_worker_has_its_own_queue_and_limits_and_the_start_carries_the_explicit_run_timeout() -> None:
    """WC216-R028: `scheduler-queue`, 20 workflow tasks, 10 activities, a 15-day run timeout, no provisioning."""
    assert SCHEDULER_TASK_QUEUE == "scheduler-queue"
    assert (MAX_CONCURRENT_WORKFLOW_TASKS, MAX_CONCURRENT_ACTIVITIES, SCHEDULE_RUN_TIMEOUT_DAYS) == (20, 10, 15)
    async with await WorkflowEnvironment.start_time_skipping() as environment:
        rig = support.Rig(now=support.ist(10, 12))
        worker = build_scheduler_worker(environment.client, SimpleNamespace(activities=rig.activities))  # type: ignore[arg-type]
        config = worker.config()
        assert config["task_queue"] == "scheduler-queue"
        assert (config["max_concurrent_workflow_tasks"], config["max_concurrent_activities"]) == (20, 10)

    started: list[dict[str, Any]] = []

    class RecordingClient:
        async def start_workflow(self, workflow: Any, argument: Any, **options: Any) -> None:
            started.append({"argument": argument, **options})

    schedule = plan(slot_after(days=1))
    await TemporalWorkflowStarter(lambda: RecordingClient()).start(schedule)
    assert started[0]["task_queue"] == "scheduler-queue"
    assert started[0]["run_timeout"] == timedelta(days=15)
    assert started[0]["id"] == schedule_workflow_id(schedule.booking_id)

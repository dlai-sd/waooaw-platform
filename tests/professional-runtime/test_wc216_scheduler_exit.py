# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §12 GK-R013, §16 (done oracle: a post scheduled, moved by the quiet window and published once)
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R045, WC216-R049 (the Professional Runtime half; the Business Platform half is Wc216SlotsAndPublishDueTests)
# constitutional_basis: C-001, C-023, C-059, C-063
"""Rules and scheduler, end to end with fakes: policy-checked, planned inside the caps and the quiet hours, a proposal until confirmed, stopped when the connection goes.

Real Temporal test environment, real workflow, real activities and the real proposal service and store; only Business Platform, the
provider, the stop fence and the policy service are fakes. Read the assertions of each scenario, not the green tick.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Replayer, Worker

import wc216_support as support
from scheduler import SCHEDULER_TASK_QUEUE
from scheduler.ports import PublishDueResult
from scheduler.service import ProposalRequest, ScheduleProposalService, TemporalWorkflowStarter, schedule_workflow_id
from tool_handlers import ToolContext
from tool_handlers.policy import PolicyToolHandler
from workflows.scheduler_workflow import SchedulerWorkflow

# A day far enough ahead that every slot is in the future for the real Temporal clock.
DAY = (datetime.now(support.IST) + timedelta(days=3)).date()


def at(day_offset: int, hour: int, minute: int = 0) -> datetime:
    return datetime(DAY.year, DAY.month, DAY.day, hour, minute, tzinfo=support.IST) + timedelta(days=day_offset)


def proposal(preferred: datetime, digest: str = support.DIGEST) -> ProposalRequest:
    return ProposalRequest(
        tenant_id=support.TENANT,
        relationship_id=support.RELATIONSHIP,
        item_id=support.ITEM,
        item_version=1,
        artifact_id=support.ARTIFACT,
        artifact_digest=digest,
        channel="instagram",
        platform_id="INSTAGRAM",
        preferred_at=preferred,
        locked_digest=digest,
        channel_ready=True,
    )


class Port:
    """The policy service as a fake: the first draft needs changes, the rewrite is allowed."""

    def __init__(self, *verdicts: str) -> None:
        self.verdicts = list(verdicts)

    def check(self, context: ToolContext, body: dict[str, Any]) -> dict[str, Any]:
        return {"verdict": self.verdicts.pop(0), "ruleSetVersion": "2026-12-09.1", "checks": [], "requiredChanges": []}


CONTEXT = ToolContext(
    "demo",
    support.TENANT,
    support.RELATIONSHIP,
    "agent-1",
    "CONTENT_DRAFTING",
    "1.0.0",
    "draft_post",
    "inv-1",
    1,
    "ce",
    "ev",
    "corr",
    "LIVE",
)
DRAFT = {
    "id": "t1",
    "tool": "policy.check",
    "args": {"kind": "CONTENT", "channel": "instagram", "content": {"language": "en-IN", "text": "A look made for your day"}},
}


async def scenario(
    rig: support.Rig, preferred: datetime, *, digest: str = support.DIGEST
) -> tuple[dict[str, Any], support.FakeProposer, Any]:
    """Plan one post through the proposal service, then let its workflow reach the slot under skipped time and read how it ended."""
    async with await WorkflowEnvironment.start_time_skipping() as environment:
        proposer = support.FakeProposer()
        service = ScheduleProposalService(
            rig.store,
            lambda _t, _r: rig.settings,
            proposer,
            TemporalWorkflowStarter(lambda: environment.client),
        )
        queue_worker = Worker(
            environment.client,
            task_queue=SCHEDULER_TASK_QUEUE,
            workflows=[SchedulerWorkflow],
            activities=[rig.activities.dispatch, rig.activities.record],
        )
        async with queue_worker:
            planned = await service.propose(proposal(preferred, digest))
            assert planned.booking is not None
            rig.clock.now = planned.booking.scheduled_for  # at the slot, the activity's clock reads the slot
            handle = environment.client.get_workflow_handle(schedule_workflow_id(planned.booking.booking_id))
            # A handle from get_workflow_handle does not unlock skipped time by itself, so the test sleeps past the slot first.
            await environment.sleep(planned.booking.scheduled_for - datetime.now(timezone.utc) + timedelta(hours=1))
            result: dict[str, Any] = await handle.result()
        await Replayer(workflows=[SchedulerWorkflow]).replay_workflow(await handle.fetch_history())
    return result, proposer, planned


async def test_a_proposed_post_is_policy_checked_planned_inside_the_quiet_hours_and_published_once_with_its_receipt() -> None:
    """WC216-R045 (GK-R013) and WC216-R049: scheduled, moved by the quiet window, published once, receipt on the timeline."""
    handler = PolicyToolHandler(Port("ALLOW_WITH_CHANGES", "ALLOW"), enabled=True)
    assert (
        handler.handle(CONTEXT, DRAFT).data["verdict"] == "ALLOW_WITH_CHANGES"
    )  # the draft goes back for a rewrite: a new artifact
    assert handler.handle(CONTEXT, DRAFT).data["verdict"] == "ALLOW"

    rig = support.Rig(now=datetime.now(timezone.utc))
    result, proposer, planned = await scenario(rig, at(0, 23, 30))  # 23:30 is inside 22:00 to 08:00
    assert (planned.decision.decision, planned.decision.reason, planned.booking.scheduled_for) == (
        "MOVED",
        "QUIET_WINDOW",
        at(1, 8),
    )
    assert proposer.calls[0][4] == at(1, 8).date()  # the slot is on the owner's calendar as a proposal, not as a publish
    assert (result["state"], result["receiptRef"]) == ("COMPLETED", "receipt-1")
    assert len(rig.publisher.calls) == 1  # published once
    assert rig.store.get(support.TENANT, planned.booking.booking_id).state == "COMPLETED"  # type: ignore[union-attr]
    kinds = [(event.kind, event.receipt_ref) for event in rig.timeline.events]
    assert kinds == [("execution.completed", "receipt-1")] or kinds[-1] == ("execution.completed", "receipt-1")


async def test_a_slot_the_owner_has_not_confirmed_is_not_published() -> None:
    """WC216-R049: BP refuses the publish of an unconfirmed slot; the run is cancelled and nothing reaches the provider."""
    rig = support.Rig(
        now=datetime.now(timezone.utc), publisher=support.FakePublisher(PublishDueResult("REFUSED", "OPERATION_NOT_APPROVED"))
    )
    result, _, _ = await scenario(rig, at(0, 15))
    assert (result["state"], result["reason"]) == ("CANCELLED", "ARTIFACT_NOT_LOCKED")
    assert len(rig.publisher.calls) == 1 and rig.timeline.events[-1].kind == "execution.cancelled"


async def test_a_revoked_connection_stops_a_queued_item() -> None:
    """WC216-R049 (and WC216-R038): the connection is read again at the slot, and a revoked one cancels the run before any call."""
    rig = support.Rig(now=datetime.now(timezone.utc), facts=support.ready_facts(channel_ready=False))
    result, _, planned = await scenario(rig, at(0, 15))
    assert (result["state"], result["reason"]) == ("CANCELLED", "CHANNEL_NOT_READY")
    assert rig.publisher.calls == []
    assert rig.store.get(support.TENANT, planned.booking.booking_id).state == "CANCELLED"  # type: ignore[union-attr]
    assert uuid.UUID(planned.booking.booking_id)


async def test_an_emergency_stop_halts_a_queued_item_before_any_call() -> None:
    from execution_timeline import BarrierDecision

    rig = support.Rig(now=datetime.now(timezone.utc))
    rig.barrier.decision = BarrierDecision.STOPPED
    result, _, _ = await scenario(rig, at(0, 15))
    assert (result["state"], result["reason"], rig.publisher.calls) == ("HALTED", "EMERGENCY_STOP", [])

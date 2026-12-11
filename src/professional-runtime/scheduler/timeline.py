# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §4 K6, §8 (timeline writer; WC216-R045)
# Constitutional basis: C-023, C-049, C-059, C-063
"""Writes the schedule's events onto the relationship's timeline through the existing sink. Honest reporting: a slip is a slip, never a quiet drop."""

from __future__ import annotations

from uuid import UUID, uuid4

from execution_timeline import ReasonCode, TimelineEvent, TimelineSink, WorkItemState
from scheduler.ports import ScheduleEvent

SCHEDULED_PUBLISH = "SCHEDULED_PUBLISH"
# A cancellation reason that Business Platform's closed list already carries; every other cancellation is reported as a policy stop.
_CANCEL_REASONS = {
    "APPROVAL_EXPIRED": ReasonCode.POLICY_BLOCKED,
}


class TimelineScheduleSink:
    def __init__(self, sink: TimelineSink) -> None:
        self._sink = sink

    async def record(self, event: ScheduleEvent) -> None:
        state, reason = self._classify(event)
        evidence: tuple[str, ...] = ()
        if event.kind == "execution.halted" and event.receipt_ref:
            evidence = (event.receipt_ref, "late-result:confirmed")  # a success after the stop is evidence only
        await self._sink.deliver(
            TimelineEvent(
                event_id=uuid4(),
                tenant_id=UUID(event.tenant_id),
                relationship_id=UUID(event.relationship_id),
                work_item_id=UUID(event.item_id),
                work_item_type=SCHEDULED_PUBLISH,
                state=state,
                occurred_at=event.occurred_at,
                artifact_id=UUID(event.artifact_id),
                artifact_digest=event.artifact_digest,
                evidence_refs=evidence,
                reason_code=reason,
                provider_reference=event.receipt_ref if event.kind == "execution.completed" else None,
            )
        )

    @staticmethod
    def _classify(event: ScheduleEvent) -> tuple[WorkItemState, ReasonCode | None]:
        match event.kind:
            case "schedule.moved":
                return WorkItemState.APPROVED, ReasonCode.SCHEDULE_MOVED
            case "execution.completed":
                return WorkItemState.COMPLETED, None
            case "execution.halted":
                return WorkItemState.HALTED, ReasonCode.EMERGENCY_STOP
            case "execution.slipped":
                if event.reason == "UNKNOWN_OUTCOME":
                    return WorkItemState.EXECUTING, ReasonCode.UNKNOWN_OUTCOME
                return WorkItemState.FAILED, ReasonCode.EXECUTION_SLIPPED
            case _:
                return WorkItemState.FAILED, _CANCEL_REASONS.get(event.reason, ReasonCode.POLICY_BLOCKED)

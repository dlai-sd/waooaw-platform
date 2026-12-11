# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §6 (states), §8 (SchedulerWorkflow K1), §12 GK-R006 to GK-R010, GK-R016, GK-R021 (WC216-R028, WC216-R030, WC216-R038, WC216-R039, WC216-R040, WC216-R041, WC216-R042, WC216-R048)
# Constitutional basis: C-001, C-023, C-059; ADR-015, ADR-018
"""SchedulerWorkflow: one workflow per scheduled artifact: wait for the slot, dispatch once, record, finish.

Deterministic by construction: only `workflow.now()` and timers, no environment, no network. Every effect is an activity. The dispatch
activity runs with Temporal retries off; the single retry of pack K section 6 is decided here, after a failure that spent nothing.
Any change to this file while workflows sleep needs `workflow.patched` and the replay gate (platform architect items 1.4, 1.5).
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError

with workflow.unsafe.imports_passed_through():
    from scheduler.contracts import (
        ACTIVITY_DISPATCH,
        ACTIVITY_RECORD,
        CANCELLED,
        HALTED,
        MOVED,
        PUBLISHED,
        RETRYABLE_FAILURE,
        SLIPPED,
        UNKNOWN_OUTCOME,
        DispatchOutcome,
        DispatchRequest,
        ScheduleInput,
        ScheduleStateUpdate,
        SlotMovedSignal,
        VersionChangedSignal,
    )

# A worker that dies mid-call ends the attempt at this timeout; the answer is then an unknown outcome, never a retry (PA 3.3).
DISPATCH_START_TO_CLOSE = timedelta(seconds=60)
# The one dispatch attempt has no Temporal retry: a default retry would double-publish (platform architect item 1.4).
DISPATCH_RETRY_POLICY = RetryPolicy(maximum_attempts=1)
# Recording is idempotent, so it may retry.
RECORD_START_TO_CLOSE = timedelta(seconds=30)
RECORD_RETRY_POLICY = RetryPolicy(
    maximum_attempts=10, initial_interval=timedelta(seconds=1), maximum_interval=timedelta(seconds=30)
)


@workflow.defn(name="SchedulerWorkflow")
class SchedulerWorkflow:
    def __init__(self) -> None:
        self._plan: ScheduleInput | None = None
        self._slot: datetime | None = None
        self._item_version = 0
        self._state = "REQUESTED"
        self._reason = "NONE"
        self._receipt: str | None = None
        self._failures = 0
        self._dispatch_calls = 0
        self._stopped = False
        self._cancel_reason: str | None = None
        self._pending_move: SlotMovedSignal | None = None
        self._pending_version: VersionChangedSignal | None = None

    @workflow.signal(name="cancel")
    async def cancel(self, reason: str = "WITHDRAWN") -> None:
        """The owner withdrew the item, the artifact was superseded, or the connection was revoked."""
        if self._cancel_reason is None:
            self._cancel_reason = reason

    @workflow.signal(name="stop")
    async def stop(self) -> None:
        """Emergency stop. An optimisation only: the authoritative fence is read inside the dispatch activity."""
        self._stopped = True

    @workflow.signal(name="slot_moved")
    async def slot_moved(self, move: SlotMovedSignal) -> None:
        self._pending_move = move

    @workflow.signal(name="version_changed")
    async def version_changed(self, change: VersionChangedSignal) -> None:
        self._pending_version = change

    @workflow.query(name="state")
    def state(self) -> dict[str, Any]:
        return {
            "state": self._state,
            "reason": self._reason,
            "scheduledFor": self._slot.isoformat() if self._slot is not None else None,
            "attempts": self._dispatch_calls,
            "failures": self._failures,
            "receiptRef": self._receipt,
            "itemVersion": self._item_version,
        }

    def _signalled(self) -> bool:
        return (
            self._stopped
            or self._cancel_reason is not None
            or self._pending_move is not None
            or self._pending_version is not None
        )

    async def _record(self, state: str, reason: str, event: str | None = None, receipt: str | None = None) -> None:
        plan = self._plan
        assert plan is not None
        self._state, self._reason = state, reason
        update = ScheduleStateUpdate(
            booking_id=plan.booking_id,
            tenant_id=plan.tenant_id,
            relationship_id=plan.relationship_id,
            item_id=plan.item_id,
            artifact_id=plan.artifact_id,
            artifact_digest=plan.artifact_digest,
            state=state,
            reason=reason,
            attempts=self._dispatch_calls,
            occurred_at=workflow.now().isoformat(),
            event=event,
            scheduled_for=self._slot.isoformat() if self._slot is not None else None,
            receipt_ref=receipt,
            item_version=self._item_version,
        )
        try:
            await workflow.execute_activity(
                ACTIVITY_RECORD,
                update,
                start_to_close_timeout=RECORD_START_TO_CLOSE,
                retry_policy=RECORD_RETRY_POLICY,
            )
        except ActivityError:
            # The booking is a workflow record, not the calendar: a record that could not be written does not change what happened.
            workflow.logger.error("schedule state could not be recorded", extra={"state": state, "reason": reason})

    async def _finish(self, state: str, reason: str, event: str, receipt: str | None = None) -> dict[str, Any]:
        self._receipt = receipt
        await self._record(state, reason, event, receipt)
        return self.state()

    async def _interrupted(self) -> dict[str, Any] | None:
        """Stop, cancel, a new version and a moved slot, in that order of weight. A move is followed; the rest end the schedule."""
        if self._stopped:
            return await self._finish(HALTED, "EMERGENCY_STOP", "execution.halted")
        if self._cancel_reason is not None:
            return await self._finish(CANCELLED, self._cancel_reason, "execution.cancelled")
        change, self._pending_version = self._pending_version, None
        if change is not None and change.item_version != self._item_version:
            return await self._finish(CANCELLED, "VERSION_CHANGED", "execution.cancelled")
        move, self._pending_move = self._pending_move, None
        if move is not None:
            self._slot = datetime.fromisoformat(move.scheduled_for)
            if move.item_version is not None:
                self._item_version = move.item_version
            await self._record("WAITING", "OWNER_MOVED", "schedule.moved")
        return None

    async def _wait_for_slot(self) -> dict[str, Any] | None:
        while True:
            finished = await self._interrupted()
            if finished is not None:
                return finished
            assert self._slot is not None
            remaining = self._slot - workflow.now()
            if remaining <= timedelta(0):
                return None
            try:
                await workflow.wait_condition(self._signalled, timeout=remaining)
            except asyncio.TimeoutError:
                return None

    async def _dispatch(self, plan: ScheduleInput) -> DispatchOutcome:
        assert self._slot is not None
        self._state = "DISPATCHING"
        request = DispatchRequest(
            booking_id=plan.booking_id,
            tenant_id=plan.tenant_id,
            relationship_id=plan.relationship_id,
            item_id=plan.item_id,
            item_version=self._item_version,
            artifact_id=plan.artifact_id,
            artifact_digest=plan.artifact_digest,
            channel=plan.channel,
            scheduled_for=self._slot.isoformat(),
            attempt=self._failures,
            latest_acceptable_at=plan.latest_acceptable_at,
            spends_money=plan.spends_money,
            policy=plan.policy,
        )
        self._dispatch_calls += 1
        try:
            outcome: DispatchOutcome = await workflow.execute_activity(
                ACTIVITY_DISPATCH,
                request,
                result_type=DispatchOutcome,
                start_to_close_timeout=DISPATCH_START_TO_CLOSE,
                retry_policy=DISPATCH_RETRY_POLICY,
            )
            return outcome
        except ActivityError:
            return DispatchOutcome(UNKNOWN_OUTCOME, "DISPATCH_ACTIVITY_FAILED")

    @workflow.run
    async def run(self, plan: ScheduleInput) -> dict[str, Any]:
        self._plan = plan
        self._slot = datetime.fromisoformat(plan.scheduled_for)
        self._item_version = plan.item_version
        await self._record("WAITING", "NONE")
        while True:
            finished = await self._wait_for_slot()
            if finished is not None:
                return finished
            outcome = await self._dispatch(plan)
            if self._stopped:
                # A stop that arrived while the call was in flight: whatever came back is evidence only (DC-4).
                return await self._finish(HALTED, "EMERGENCY_STOP", "execution.halted", outcome.receipt_ref)
            if outcome.status == PUBLISHED:
                return await self._finish("COMPLETED", outcome.code or "NONE", "execution.completed", outcome.receipt_ref)
            if outcome.status == MOVED and outcome.moved_to is not None:
                self._slot = datetime.fromisoformat(outcome.moved_to)
                await self._record("WAITING", outcome.code or "MOVED", "schedule.moved")
                continue
            if outcome.status == HALTED:
                return await self._finish(HALTED, outcome.code or "EMERGENCY_STOP", "execution.halted", outcome.receipt_ref)
            if outcome.status == CANCELLED:
                return await self._finish(CANCELLED, outcome.code or "CANCELLED", "execution.cancelled")
            if outcome.status == RETRYABLE_FAILURE:
                self._failures += 1
                # One retry, only for an action that spends nothing and only after the first failure; the second slips.
                if plan.retry_once and not plan.spends_money and self._failures == 1:
                    self._slot = workflow.now() + timedelta(seconds=plan.retry_delay_seconds)
                    await self._record("RETRYING", outcome.code or "RETRYING")
                    continue
                return await self._finish(SLIPPED, outcome.code or "SLIPPED", "execution.slipped")
            # SLIPPED, UNKNOWN_OUTCOME and anything unrecognised: told once, never retried.
            return await self._finish(SLIPPED, outcome.code or "SLIPPED", "execution.slipped")

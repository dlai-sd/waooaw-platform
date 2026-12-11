# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §6, §8, §9, §1a U2 (DispatchApprovedArtifact), §12 GK-R004, GK-R006 to GK-R010, GK-R020 (WC216-R029, WC216-R036, WC216-R038, WC216-R040, WC216-R041, WC216-R042)
# Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.4 (dynamic recheck at dispatch; WC216-R002, WC216-R023)
# Constitutional basis: C-001, C-023, C-049, C-059, C-063, ADR-015
"""The scheduler's activities: dispatch one due slot, and record each step of the booking.

Dispatch runs with Temporal retries off (the workflow decides the one retry). Every check runs again at the slot: the stop fence, the
binding, the connection, the approval's age, the publishing quiet window, the day's cap and the minimum gap, and the policy's dynamic
checks. Nothing here extends an approval, creates an approval or scope record, or publishes on a verdict other than ALLOW.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from temporalio import activity

from execution_timeline import BarrierDecision, StopBarrier
from owner_notifications import NotificationDeclarer
from scheduler import booking_store
from scheduler.booking_store import ScheduleBookingStore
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
    ScheduleStateUpdate,
)
from scheduler.ports import (
    ItemFactsPort,
    PolicyGateway,
    ProviderReconciler,
    PublishDueGateway,
    PublishDueTransportError,
    ScheduleEvent,
    ScheduleTimeline,
    read_item_facts,
)
from scheduler.settings import ScheduleSettings, ScheduleSettingsError
from scheduler.slot_planner import (
    ARTIFACT_NOT_LOCKED,
    CHANNEL_NOT_READY,
    LATEST_PASSED,
    REFUSED,
    BookedSlot,
    SlotPlanner,
    SlotRequest,
)

logger = logging.getLogger(__name__)

# The verdicts of the policy service (pack I 4.2) plus the system hold of ADR-067; only ALLOW lets a dispatch go on.
ALLOW = "ALLOW"
ALLOW_WITH_CHANGES = "ALLOW_WITH_CHANGES"
HOLD_FOR_OWNER = "HOLD_FOR_OWNER"
HOLD_SYSTEM = "HOLD_SYSTEM"
BLOCK = "BLOCK"

# Business Platform's refusal codes (with or without the OPERATION_ prefix) and what each means for the schedule.
_REFUSAL_CANCELS: dict[str, str] = {
    "NOT_APPROVED": ARTIFACT_NOT_LOCKED,
    "PARENT_NOT_APPROVED": ARTIFACT_NOT_LOCKED,
    "NOT_CONNECTED": CHANNEL_NOT_READY,
    "ACCOUNT_NOT_CONNECTED": CHANNEL_NOT_READY,
    "PUBLISH_AUTHORITY_MISSING": "PUBLISH_AUTHORITY_MISSING",
    "SANDBOX_ONLY": "SANDBOX_ONLY",
    "SANDBOX_ACCOUNT_ONLY": "SANDBOX_ONLY",
    "APPROVAL_EXPIRED": "APPROVAL_EXPIRED",
    "SCOPE_CONFIRMATION_EXPIRED": "APPROVAL_EXPIRED",
    "SCOPE_TARGET_CHANGED": "SCOPE_TARGET_CHANGED",
    "PUBLISH_EVIDENCE_REFUSED": "PUBLISH_EVIDENCE_REFUSED",
    "ITEM_NOT_FOUND": "WITHDRAWN",
}
_REFUSAL_STOPPED = frozenset({"RELATIONSHIP_STOPPED", "STOPPED"})
# The provider failed and BP says nothing was posted: the only refusals the one retry may follow.
_REFUSAL_RETRYABLE = frozenset({"CONFLICT", "PUBLISH_FAILED", "PROVIDER_UNAVAILABLE"})


def _normal(code: str | None) -> str:
    return (code or "").removeprefix("OPERATION_")


def _parse(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("schedule times carry a time zone")
    return parsed


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def publish_request_id(booking_id: str, artifact_digest: str, attempt: int) -> str:
    """One request id per booking, digest and attempt: a duplicate call after a worker crash is the same request (PA item 1.4)."""
    return str(uuid5(NAMESPACE_URL, f"waooaw:publish-due:{booking_id}:{artifact_digest}:{attempt}"))


@dataclass
class SchedulerPorts:
    """What the scheduler's activities are composed from. `item_facts` and `reconciler` are optional; the rest is required."""

    store: ScheduleBookingStore
    publisher: PublishDueGateway
    barrier: StopBarrier | None = None
    item_facts: ItemFactsPort | None = None
    policy: PolicyGateway | None = None
    reconciler: ProviderReconciler | None = None
    timeline: ScheduleTimeline | None = None
    notifier: NotificationDeclarer | None = None


class SchedulerActivities:
    """The two activities of `scheduler-queue`. `settings_for` is read at dispatch (the rollback switch of platform architect request 1)."""

    def __init__(
        self,
        ports: SchedulerPorts,
        settings_for: Callable[[str, str], ScheduleSettings | None],
        *,
        policy_enabled: bool | Callable[[], bool],
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._ports = ports
        self._settings_for = settings_for
        # A callable is read at every dispatch, so the Founder's runtime switch applies at once; a plain value is fixed.
        self._policy_enabled: Callable[[], bool] = policy_enabled if callable(policy_enabled) else (lambda: policy_enabled)
        self._clock = clock
        # One dispatch at a time per relationship and channel, so a burst after an outage cannot break the gap (pack K U2).
        self._locks: dict[tuple[str, str], asyncio.Lock] = {}

    @activity.defn(name=ACTIVITY_DISPATCH)
    async def dispatch(self, request: DispatchRequest) -> DispatchOutcome:
        lock = self._locks.setdefault((request.relationship_id, request.channel), asyncio.Lock())
        async with lock:
            return await self.dispatch_due(request)

    async def dispatch_due(self, request: DispatchRequest) -> DispatchOutcome:
        """Everything that runs at the slot, in order. Callable directly so the checks are testable without Temporal."""
        try:
            settings = self._settings_for(request.tenant_id, request.relationship_id)
        except ScheduleSettingsError:
            return DispatchOutcome(RETRYABLE_FAILURE, "SETTINGS_INVALID")
        if settings is None:
            return DispatchOutcome(CANCELLED, "SCHEDULER_DISABLED")
        stopped = await self._stop_fence(request)
        if stopped is not None:
            return stopped
        now = self._clock()
        facts_outcome = await self._binding_and_readiness(request, now)
        if facts_outcome is not None:
            return facts_outcome
        replanned = await self._replan(request, settings, now)
        if replanned is not None:
            return replanned
        policy_outcome = await self._policy_recheck(request, now)
        if policy_outcome is not None:
            return policy_outcome
        await self._mark(request, booking_store.DISPATCHING)
        return await self._publish(request)

    async def _stop_fence(self, request: DispatchRequest) -> DispatchOutcome | None:
        barrier = self._ports.barrier
        if barrier is None:
            return DispatchOutcome(RETRYABLE_FAILURE, "STOP_BARRIER_UNAVAILABLE")
        try:
            decision = await barrier.decide(UUID(request.tenant_id), UUID(request.relationship_id))
        except Exception:
            logger.warning("stop barrier unavailable at dispatch", exc_info=True)
            return DispatchOutcome(RETRYABLE_FAILURE, "STOP_BARRIER_UNAVAILABLE")
        if decision is BarrierDecision.STOPPED:
            return DispatchOutcome(HALTED, "EMERGENCY_STOP")
        if decision is not BarrierDecision.CLEAR:
            return DispatchOutcome(RETRYABLE_FAILURE, "STOP_BARRIER_UNAVAILABLE")
        return None

    async def _binding_and_readiness(self, request: DispatchRequest, now: datetime) -> DispatchOutcome | None:
        facts_port = self._ports.item_facts
        if facts_port is None:
            return None  # publish-due applies the same refusals (NOT_APPROVED, NOT_CONNECTED, expiry) before any provider call
        try:
            facts = await read_item_facts(
                facts_port, request.tenant_id, request.relationship_id, request.item_id, request.channel, request.item_version
            )
        except Exception:
            logger.warning("item facts unavailable at dispatch", exc_info=True)
            facts = None
        if facts is None:
            return DispatchOutcome(RETRYABLE_FAILURE, "FACTS_UNAVAILABLE")
        if facts.withdrawn:
            return DispatchOutcome(CANCELLED, "WITHDRAWN")
        if facts.item_version != request.item_version:
            return DispatchOutcome(CANCELLED, "VERSION_CHANGED")
        if facts.locked_digest is None or facts.locked_digest != request.artifact_digest:
            return DispatchOutcome(CANCELLED, ARTIFACT_NOT_LOCKED)
        if not facts.channel_ready:
            return DispatchOutcome(CANCELLED, CHANNEL_NOT_READY)
        if facts.approval_expires_at is not None and facts.approval_expires_at <= now:
            return DispatchOutcome(CANCELLED, "APPROVAL_EXPIRED")
        slot = _parse(request.scheduled_for)
        if facts.scheduled_for is not None and facts.scheduled_for != slot and facts.scheduled_for > now:
            return DispatchOutcome(MOVED, "OWNER_MOVED", moved_to=facts.scheduled_for.isoformat())
        return None

    async def _replan(self, request: DispatchRequest, settings: ScheduleSettings, now: datetime) -> DispatchOutcome | None:
        """The slot may be due after an outage: the quiet window, the cap and the gap are checked again, and a slot past its latest time slips."""
        existing = await asyncio.to_thread(
            self._ports.store.list_channel, request.tenant_id, request.relationship_id, request.channel
        )
        latest = _parse(request.latest_acceptable_at) if request.latest_acceptable_at else None
        decision = SlotPlanner(settings, self._clock).plan(
            SlotRequest(
                artifact_digest=request.artifact_digest,
                channel=request.channel,
                preferred_at=now,
                latest_acceptable_at=latest,
                locked_digest=request.artifact_digest,
                channel_ready=True,
            ),
            [BookedSlot(row.artifact_digest, row.channel, row.scheduled_for, row.state) for row in existing],
        )
        if decision.decision == REFUSED:
            if decision.reason == LATEST_PASSED:
                return DispatchOutcome(SLIPPED, LATEST_PASSED)
            return DispatchOutcome(CANCELLED, decision.reason)
        if decision.scheduled_for is not None and decision.scheduled_for > now:
            return DispatchOutcome(MOVED, decision.reason, moved_to=decision.scheduled_for.isoformat())
        return None

    async def _policy_recheck(self, request: DispatchRequest, now: datetime) -> DispatchOutcome | None:
        if not self._policy_enabled():
            return None
        gateway = self._ports.policy
        if gateway is None:
            return DispatchOutcome(RETRYABLE_FAILURE, HOLD_SYSTEM)
        policy = request.policy or {}
        body: dict[str, object] = {
            "schemaVersion": "1.0.0",
            "tenantId": request.tenant_id,
            "relationshipId": request.relationship_id,
            "artifactId": request.artifact_id,
            "artifactDigest": request.artifact_digest,
            "kind": policy.get("kind", "CONTENT"),
            "channel": request.channel,
            "when": now.isoformat(),
        }
        for key in ("contactId", "purpose", "operation"):
            if key in policy:
                body[key] = policy[key]
        try:
            answer = await gateway.recheck(body)
        except Exception:
            logger.warning("policy recheck unavailable at dispatch", exc_info=True)
            return DispatchOutcome(RETRYABLE_FAILURE, HOLD_SYSTEM)
        verdict = answer.get("verdict")
        # Only ALLOW goes on. ALLOW_WITH_CHANGES is a request for a new artifact: it is never executed as it stands (GI-R021).
        if verdict == ALLOW:
            return None
        if verdict == HOLD_SYSTEM:
            return DispatchOutcome(RETRYABLE_FAILURE, HOLD_SYSTEM)
        if verdict == ALLOW_WITH_CHANGES:
            return DispatchOutcome(CANCELLED, "POLICY_CHANGES_REQUIRED")
        if verdict == HOLD_FOR_OWNER:
            return DispatchOutcome(CANCELLED, "POLICY_HELD")
        if verdict == BLOCK:
            return DispatchOutcome(CANCELLED, "POLICY_BLOCKED")
        return DispatchOutcome(CANCELLED, "POLICY_VERDICT_UNKNOWN")

    async def _mark(self, request: DispatchRequest, state: str) -> None:
        try:
            await asyncio.to_thread(self._ports.store.update, request.tenant_id, request.booking_id, state=state)
        except Exception:
            logger.warning("booking state could not be written before dispatch", exc_info=True)

    async def _publish(self, request: DispatchRequest) -> DispatchOutcome:
        request_id = publish_request_id(request.booking_id, request.artifact_digest, request.attempt)
        try:
            result = await self._ports.publisher.publish_due(
                request.tenant_id, request.relationship_id, request.item_id, request.item_version, request_id
            )
        except PublishDueTransportError:
            return await self._unknown_outcome(request)
        if result.state == "PUBLISHED":
            if await self._stopped_after(request):
                # The provider answered after the stop was recorded: the receipt is evidence of what happened, not a success.
                return DispatchOutcome(HALTED, "EMERGENCY_STOP", receipt_ref=result.receipt_ref)
            return DispatchOutcome(PUBLISHED, receipt_ref=result.receipt_ref)
        code = _normal(result.code)
        if code in _REFUSAL_STOPPED:
            return DispatchOutcome(HALTED, "EMERGENCY_STOP")
        if code in _REFUSAL_RETRYABLE:
            return await self._unknown_outcome(request) if request.spends_money else DispatchOutcome(RETRYABLE_FAILURE, code)
        return DispatchOutcome(CANCELLED, _REFUSAL_CANCELS.get(code, code or "PUBLISH_REFUSED"))

    async def _unknown_outcome(self, request: DispatchRequest) -> DispatchOutcome:
        """The provider may have acted. Ask it first; a post that went out is a success, and nothing is ever sent a second time."""
        reconciler = self._ports.reconciler
        if reconciler is not None:
            try:
                state = await reconciler.provider_state(
                    request.tenant_id, request.relationship_id, request.item_id, request.item_version
                )
            except Exception:
                logger.warning("provider could not be asked after an unknown outcome", exc_info=True)
                state = None
            if state is not None and state.published:
                return DispatchOutcome(PUBLISHED, "RECONCILED", receipt_ref=state.receipt_ref)
        return DispatchOutcome(UNKNOWN_OUTCOME, "UNKNOWN_OUTCOME")

    async def _stopped_after(self, request: DispatchRequest) -> bool:
        barrier = self._ports.barrier
        if barrier is None:
            return False
        try:
            decision = await barrier.decide(UUID(request.tenant_id), UUID(request.relationship_id))
        except Exception:
            return False  # real work already happened: only a positive STOPPED changes what is recorded
        return decision is BarrierDecision.STOPPED

    @activity.defn(name=ACTIVITY_RECORD)
    async def record(self, update: ScheduleStateUpdate) -> None:
        """Write the booking's new state and its timeline event, and tell the owner once when a publish slipped. Safe to run twice."""
        try:
            fields: dict[str, Any] = {"state": update.state, "reason": update.reason, "attempts": update.attempts}
            if update.scheduled_for is not None:
                fields["scheduled_for"] = _parse(update.scheduled_for)
            if update.item_version is not None:
                fields["item_version"] = update.item_version
            await asyncio.to_thread(self._ports.store.update, update.tenant_id, update.booking_id, **fields)
        except booking_store.BookingNotFoundError:
            logger.warning("schedule state recorded for a booking that is not in the store")
        slot = _parse(update.scheduled_for) if update.scheduled_for else None
        # One line per recorded step: what the scheduler's alert rule reads (slips, lateness); ids and states only, never content.
        logger.info(
            "WC216_SCHEDULER_OBSERVATION=%s",
            json.dumps(
                {
                    "bookingId": update.booking_id,
                    "state": update.state,
                    "reason": update.reason,
                    "latenessSeconds": (_parse(update.occurred_at) - slot).total_seconds() if slot is not None else 0,
                }
            ),
        )
        timeline = self._ports.timeline
        if timeline is not None and update.event is not None:
            await timeline.record(
                ScheduleEvent(
                    kind=update.event,
                    booking_id=update.booking_id,
                    tenant_id=update.tenant_id,
                    relationship_id=update.relationship_id,
                    item_id=update.item_id,
                    artifact_id=update.artifact_id,
                    artifact_digest=update.artifact_digest,
                    reason=update.reason,
                    occurred_at=_parse(update.occurred_at),
                    receipt_ref=update.receipt_ref,
                    scheduled_for=_parse(update.scheduled_for) if update.scheduled_for else None,
                )
            )
        if update.state == booking_store.SLIPPED and self._ports.notifier is not None:
            await self._ports.notifier.execution_slipped(
                tenant_id=UUID(update.tenant_id),
                relationship_id=UUID(update.relationship_id),
                artifact_id=UUID(update.artifact_id),
            )

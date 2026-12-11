# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §4 K5, §5.1, §5.2, §7 idempotency, §12 GK-R004, GK-R005, GK-R014 (WC216-R036, WC216-R037, WC216-R046)
# Constitutional basis: C-023, C-049, C-059, C-063
"""Plans a slot for an approved item, writes the booking once, places the slot on the owner's calendar as a proposal and starts the workflow."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol
from uuid import NAMESPACE_URL, uuid5

from scheduler import SCHEDULE_RUN_TIMEOUT_DAYS, SCHEDULER_TASK_QUEUE
from scheduler import slot_planner as planner
from scheduler.booking_store import SCHEDULED, Booking, ScheduleBookingStore
from scheduler.contracts import ScheduleInput
from scheduler.ports import ItemFactsPort, SlotProposer, read_item_facts
from scheduler.settings import ScheduleSettings
from scheduler.slot_planner import BookedSlot, SlotDecision, SlotPlanner, SlotRequest


class SchedulerNotEnabledError(Exception):
    """The scheduler is off for this plan: nothing is planned, booked or started."""


class ScheduleFactsUnavailableError(Exception):
    """The lock and readiness of the item could not be read; the planner does not plan on a guess."""


class ScheduleConflictError(Exception):
    """Another proposal took the slot between planning and booking. The same proposal can be sent again."""


class WorkflowStarter(Protocol):  # pragma: no cover
    async def start(self, plan: ScheduleInput) -> None:
        """Starts the workflow of one booking; starting it twice is the same workflow."""


@dataclass(frozen=True)
class ProposalRequest:
    """Pack K 5.1 plus the item the slot is for. `locked_digest` and `channel_ready` are the caller's facts unless a facts port overrides them."""

    tenant_id: str
    relationship_id: str
    item_id: str
    item_version: int
    artifact_id: str
    artifact_digest: str
    channel: str
    platform_id: str
    preferred_at: datetime
    latest_acceptable_at: datetime | None = None
    locked_digest: str | None = None
    channel_ready: bool = False
    spends_money: bool = False
    policy: dict[str, str] | None = None


@dataclass(frozen=True)
class ProposalResult:
    decision: SlotDecision
    booking: Booking | None
    created: bool

    def to_wire(self) -> dict[str, Any]:
        wire = self.decision.to_wire()
        if self.booking is not None:
            wire["bookingId"] = self.booking.booking_id
            wire["state"] = self.booking.state
            wire["scheduledFor"] = self.booking.scheduled_for.isoformat()
        wire["created"] = self.created
        return wire


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ScheduleProposalService:
    def __init__(
        self,
        store: ScheduleBookingStore,
        settings_for: Callable[[str, str], ScheduleSettings | None],
        proposer: SlotProposer,
        starter: WorkflowStarter,
        item_facts: ItemFactsPort | None = None,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._store = store
        self._settings_for = settings_for
        self._proposer = proposer
        self._starter = starter
        self._facts = item_facts
        self._clock = clock

    async def propose(self, request: ProposalRequest) -> ProposalResult:
        settings = self._settings_for(request.tenant_id, request.relationship_id)
        if settings is None:
            raise SchedulerNotEnabledError
        # Idempotent: one booking per relationship, digest and channel; the same proposal again returns the same booking.
        existing = await asyncio.to_thread(
            self._store.find, request.tenant_id, request.relationship_id, request.artifact_digest, request.channel
        )
        if existing is not None:
            await self._starter.start(self._plan(existing, request, settings))
            return ProposalResult(SlotDecision(planner.SCHEDULED, existing.scheduled_for, planner.NONE), existing, created=False)
        locked_digest, channel_ready = await self._facts_for(request)
        slot_request = SlotRequest(
            artifact_digest=request.artifact_digest,
            channel=request.channel,
            preferred_at=request.preferred_at,
            latest_acceptable_at=request.latest_acceptable_at,
            locked_digest=locked_digest,
            channel_ready=channel_ready,
        )
        slot_planner = SlotPlanner(settings, self._clock)
        booked = await asyncio.to_thread(self._store.list_channel, request.tenant_id, request.relationship_id, request.channel)
        decision = slot_planner.plan(slot_request, _slots(booked))
        if decision.decision == planner.REFUSED or decision.scheduled_for is None:
            return ProposalResult(decision, None, created=False)
        slot = decision.scheduled_for
        booking_id = str(
            uuid5(NAMESPACE_URL, f"waooaw:booking:{request.relationship_id}:{request.artifact_digest}:{request.channel}")
        )
        # BP writes the slot as a proposal and refuses an item that is not approved: no booking is kept for a refused slot.
        await self._proposer.propose_slot(
            request.tenant_id,
            request.relationship_id,
            request.item_id,
            request.item_version,
            request.platform_id,
            slot.date(),
            None if decision.reason == planner.NONE else decision.reason,
            booking_id,
        )
        now = self._clock()

        def decide(current: list[Booking]) -> Booking | None:
            fresh = slot_planner.plan(slot_request, _slots(current))
            if fresh.scheduled_for != slot:
                return None
            return Booking(
                booking_id=booking_id,
                tenant_id=request.tenant_id,
                relationship_id=request.relationship_id,
                item_id=request.item_id,
                item_version=request.item_version,
                artifact_id=request.artifact_id,
                artifact_digest=request.artifact_digest,
                channel=request.channel,
                scheduled_for=slot,
                state=SCHEDULED,
                attempts=0,
                reason=decision.reason,
                created_at=now,
                updated_at=now,
            )

        booking, created = await asyncio.to_thread(
            self._store.book, request.tenant_id, request.relationship_id, request.artifact_digest, request.channel, decide
        )
        if booking is None:
            raise ScheduleConflictError
        await self._starter.start(self._plan(booking, request, settings))
        return ProposalResult(decision, booking, created)

    async def _facts_for(self, request: ProposalRequest) -> tuple[str | None, bool]:
        if self._facts is None:
            return request.locked_digest, request.channel_ready
        facts = await read_item_facts(
            self._facts, request.tenant_id, request.relationship_id, request.item_id, request.channel, request.item_version
        )
        if facts is None:
            raise ScheduleFactsUnavailableError
        if facts.withdrawn or facts.item_version != request.item_version:
            return None, facts.channel_ready
        return facts.locked_digest, facts.channel_ready

    @staticmethod
    def _plan(booking: Booking, request: ProposalRequest, settings: ScheduleSettings) -> ScheduleInput:
        retry = not request.spends_money
        return ScheduleInput(
            booking_id=booking.booking_id,
            tenant_id=booking.tenant_id,
            relationship_id=booking.relationship_id,
            item_id=booking.item_id,
            item_version=booking.item_version,
            artifact_id=booking.artifact_id,
            artifact_digest=booking.artifact_digest,
            channel=booking.channel,
            scheduled_for=booking.scheduled_for.isoformat(),
            retry_once=retry,
            retry_delay_seconds=int(timedelta(minutes=settings.retry_delay_minutes).total_seconds()),
            latest_acceptable_at=request.latest_acceptable_at.isoformat() if request.latest_acceptable_at else None,
            spends_money=request.spends_money,
            policy=request.policy,
        )


def _slots(bookings: list[Booking]) -> list[BookedSlot]:
    return [BookedSlot(row.artifact_digest, row.channel, row.scheduled_for, row.state) for row in bookings]


class TemporalWorkflowStarter:
    """Starts `SchedulerWorkflow` on `scheduler-queue` with the explicit run timeout; the booking id is the workflow id, so a repeat is a no-op."""

    def __init__(self, client_provider: Callable[[], Any]) -> None:
        self._client_provider = client_provider

    async def start(self, plan: ScheduleInput) -> None:
        from temporalio.common import WorkflowIDReusePolicy
        from temporalio.exceptions import WorkflowAlreadyStartedError

        from workflows.scheduler_workflow import SchedulerWorkflow

        client = self._client_provider()
        if client is None:
            raise ScheduleFactsUnavailableError("temporal is not connected")
        try:
            await client.start_workflow(
                SchedulerWorkflow.run,
                plan,
                id=schedule_workflow_id(plan.booking_id),
                task_queue=SCHEDULER_TASK_QUEUE,
                run_timeout=timedelta(days=SCHEDULE_RUN_TIMEOUT_DAYS),
                id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
            )
        except WorkflowAlreadyStartedError:
            return


def schedule_workflow_id(booking_id: str) -> str:
    return f"schedule-{booking_id}"

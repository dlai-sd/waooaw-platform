# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R029 to WC216-R048 (shared fakes and builders of the scheduler tests)
# constitutional_basis: C-059, C-063
"""Fakes for the scheduler's ports: a clock, the stop fence, the item facts, publish-due, the policy gateway, the provider, the timeline."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from activities.scheduler_dispatch import SchedulerActivities, SchedulerPorts
from execution_timeline import BarrierDecision
from scheduler.booking_store import SCHEDULED, Booking, InMemoryScheduleBookingStore
from scheduler.contracts import DispatchRequest, ScheduleInput
from scheduler.ports import ItemFacts, ProviderState, PublishDueResult, ScheduleEvent, SlotProposalRefusedError
from scheduler.settings import QuietWindow, ScheduleSettings

IST = ZoneInfo("Asia/Kolkata")
TENANT = "11111111-1111-4111-8111-111111111111"
OTHER_TENANT = "99999999-9999-4999-8999-999999999999"
RELATIONSHIP = "22222222-2222-4222-8222-222222222222"
ITEM = "33333333-3333-4333-8333-333333333333"
ARTIFACT = "44444444-4444-4444-8444-444444444444"
DIGEST = "ab" * 32
BOOKING = "55555555-5555-4555-8555-555555555555"


def ist(day: int, hour: int, minute: int = 0, month: int = 12) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=IST)


def schedule_settings(
    cap: int = 2, gap: int = 30, delay: int = 5, window: tuple[str, str, str] = ("22:00", "08:00", "Asia/Kolkata")
) -> ScheduleSettings:
    start, end, zone = window
    return ScheduleSettings(
        QuietWindow(time.fromisoformat(start), time.fromisoformat(end), zone),
        gap,
        delay,
        {"instagram": cap, "facebook": cap, "google": cap},
    )


class FakeClock:
    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


class FakeBarrier:
    def __init__(self, decision: BarrierDecision = BarrierDecision.CLEAR) -> None:
        self.decision = decision
        self.fail = False
        self.calls = 0

    async def decide(self, tenant_id: Any, relationship_id: Any) -> BarrierDecision:
        self.calls += 1
        if self.fail:
            raise RuntimeError("barrier down")
        return self.decision


class FakeFacts:
    def __init__(self, facts: ItemFacts | None = None) -> None:
        self.facts = facts or ready_facts()

    async def read(self, tenant_id: str, relationship_id: str, item_id: str, channel: str) -> ItemFacts | None:
        return self.facts


def ready_facts(**overrides: Any) -> ItemFacts:
    values: dict[str, Any] = {
        "item_version": 1,
        "locked_digest": DIGEST,
        "channel_ready": True,
        "approval_expires_at": None,
        "scheduled_for": None,
    }
    values.update(overrides)
    return ItemFacts(**values)


class FakePublisher:
    def __init__(self, *results: PublishDueResult | Exception) -> None:
        self.results = list(results)
        self.calls: list[tuple[str, str, str, int, str]] = []

    async def publish_due(
        self, tenant_id: str, relationship_id: str, item_id: str, version: int, request_id: str
    ) -> PublishDueResult:
        self.calls.append((tenant_id, relationship_id, item_id, version, request_id))
        result = self.results.pop(0) if self.results else PublishDueResult("PUBLISHED", None, "receipt-1")
        if isinstance(result, Exception):
            raise result
        return result


class FakePolicy:
    def __init__(self, *verdicts: str | Exception) -> None:
        self.verdicts = list(verdicts)
        self.rechecks: list[dict[str, Any]] = []
        self.checks: list[dict[str, Any]] = []

    async def recheck(self, body: Any) -> dict[str, Any]:
        self.rechecks.append(dict(body))
        verdict = self.verdicts.pop(0) if self.verdicts else "ALLOW"
        if isinstance(verdict, Exception):
            raise verdict
        return {"verdict": verdict}

    async def check(self, body: Any) -> dict[str, Any]:
        self.checks.append(dict(body))
        return {"verdict": "ALLOW"}


class FakeReconciler:
    def __init__(self, state: ProviderState | None = None) -> None:
        self.state = state
        self.calls = 0

    async def provider_state(self, tenant_id: str, relationship_id: str, item_id: str, version: int) -> ProviderState | None:
        self.calls += 1
        return self.state


class FakeTimeline:
    def __init__(self) -> None:
        self.events: list[ScheduleEvent] = []

    async def record(self, event: ScheduleEvent) -> None:
        self.events.append(event)


class FakeNotifier:
    def __init__(self) -> None:
        self.slipped: list[Any] = []

    async def execution_slipped(self, **kwargs: Any) -> None:
        self.slipped.append(kwargs)


class FakeProposer:
    """Business Platform's slot-proposal call: records what reached the calendar, or refuses with a code."""

    def __init__(self, refuse: str | None = None) -> None:
        self.refuse = refuse
        self.calls: list[tuple[str, str, int, str, date, str | None, str]] = []

    async def propose_slot(
        self,
        tenant_id: str,
        relationship_id: str,
        content_id: str,
        version: int,
        platform_id: str,
        slot_date: date,
        reason: str | None,
        request_id: str,
    ) -> None:
        if self.refuse is not None:
            raise SlotProposalRefusedError(self.refuse)
        self.calls.append((tenant_id, content_id, version, platform_id, slot_date, reason, request_id))


class FakeStarter:
    def __init__(self) -> None:
        self.plans: list[ScheduleInput] = []

    async def start(self, plan: ScheduleInput) -> None:
        self.plans.append(plan)


def booking(**overrides: Any) -> Booking:
    values: dict[str, Any] = {
        "booking_id": BOOKING,
        "tenant_id": TENANT,
        "relationship_id": RELATIONSHIP,
        "item_id": ITEM,
        "item_version": 1,
        "artifact_id": ARTIFACT,
        "artifact_digest": DIGEST,
        "channel": "instagram",
        "scheduled_for": ist(10, 12),
        "state": SCHEDULED,
        "attempts": 0,
        "reason": "NONE",
        "created_at": ist(9, 9),
        "updated_at": ist(9, 9),
    }
    values.update(overrides)
    return Booking(**values)


def dispatch_request(**overrides: Any) -> DispatchRequest:
    values: dict[str, Any] = {
        "booking_id": BOOKING,
        "tenant_id": TENANT,
        "relationship_id": RELATIONSHIP,
        "item_id": ITEM,
        "item_version": 1,
        "artifact_id": ARTIFACT,
        "artifact_digest": DIGEST,
        "channel": "instagram",
        "scheduled_for": ist(10, 12).isoformat(),
        "attempt": 0,
    }
    values.update(overrides)
    return DispatchRequest(**values)


class Rig:
    """The activities with every port faked, so each check of the dispatch can be driven and read."""

    def __init__(
        self,
        *,
        now: datetime,
        settings: ScheduleSettings | None = None,
        facts: ItemFacts | None = None,
        use_facts: bool = True,
        policy_enabled: bool = False,
        policy: FakePolicy | None = None,
        publisher: FakePublisher | None = None,
        reconciler: FakeReconciler | None = None,
    ) -> None:
        self.clock = FakeClock(now)
        self.settings = settings if settings is not None else schedule_settings()
        self.store = InMemoryScheduleBookingStore(self.clock)
        self.barrier = FakeBarrier()
        self.facts = FakeFacts(facts)
        self.publisher = publisher or FakePublisher()
        self.policy = policy or FakePolicy()
        self.reconciler = reconciler
        self.timeline = FakeTimeline()
        self.notifier = FakeNotifier()
        self.enabled = True
        ports = SchedulerPorts(
            store=self.store,
            publisher=self.publisher,
            barrier=self.barrier,
            item_facts=self.facts if use_facts else None,
            policy=self.policy,
            reconciler=reconciler,
            timeline=self.timeline,
            notifier=self.notifier,  # type: ignore[arg-type]
        )
        self.activities = SchedulerActivities(
            ports,
            lambda _tenant, _relationship: self.settings if self.enabled else None,
            policy_enabled=policy_enabled,
            clock=self.clock,
        )

    def add_booking(self, **overrides: Any) -> Booking:
        return self.store.add(booking(**overrides))

# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §4 K5, §5.1, §5.2, §7, §12 GK-R004, GK-R005, GK-R014
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R036, WC216-R037, WC216-R046 (the runtime half)
# constitutional_basis: C-023, C-059, C-063
"""Proposing a slot: one booking per digest and channel, the slot placed on the owner's calendar as a proposal, the workflow started once."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pytest

import wc216_support as support
from scheduler.booking_store import InMemoryScheduleBookingStore
from scheduler.ports import SlotProposalRefusedError
from scheduler.service import (
    ProposalRequest,
    ScheduleConflictError,
    ScheduleFactsUnavailableError,
    ScheduleProposalService,
    SchedulerNotEnabledError,
)

NOW = support.ist(9, 9)
FakeProposer = support.FakeProposer
FakeStarter = support.FakeStarter


def request(preferred: datetime = support.ist(9, 15), digest: str = support.DIGEST, **overrides: Any) -> ProposalRequest:
    values: dict[str, Any] = {
        "tenant_id": support.TENANT,
        "relationship_id": support.RELATIONSHIP,
        "item_id": support.ITEM,
        "item_version": 1,
        "artifact_id": support.ARTIFACT,
        "artifact_digest": digest,
        "channel": "instagram",
        "platform_id": "INSTAGRAM",
        "preferred_at": preferred,
        "locked_digest": digest,
        "channel_ready": True,
    }
    values.update(overrides)
    return ProposalRequest(**values)


def build(
    settings: Any = None, proposer: FakeProposer | None = None, facts: Any = None
) -> tuple[ScheduleProposalService, FakeProposer, FakeStarter, InMemoryScheduleBookingStore]:
    store, starter, proposer = InMemoryScheduleBookingStore(), FakeStarter(), proposer or FakeProposer()
    chosen = settings if settings is not None else support.schedule_settings()
    return (
        ScheduleProposalService(store, lambda _t, _r: chosen, proposer, starter, item_facts=facts, clock=lambda: NOW),
        proposer,
        starter,
        store,
    )


async def test_an_approved_item_is_planned_booked_proposed_on_the_calendar_and_started() -> None:
    service, proposer, starter, store = build()
    result = await service.propose(request())
    assert (result.decision.decision, result.created) == ("SCHEDULED", True)
    assert (
        result.booking is not None and result.booking.scheduled_for == support.ist(9, 15) and result.booking.state == "SCHEDULED"
    )
    assert store.get(support.TENANT, result.booking.booking_id) == result.booking
    (call,) = proposer.calls
    assert (call[0], call[1], call[2], call[3], call[4], call[5]) == (
        support.TENANT,
        support.ITEM,
        1,
        "INSTAGRAM",
        date(2026, 12, 9),
        None,
    )
    assert call[6] == result.booking.booking_id  # the booking id is BP's idempotency key too
    (plan,) = starter.plans
    assert (plan.booking_id, plan.scheduled_for, plan.retry_once, plan.retry_delay_seconds) == (
        result.booking.booking_id,
        support.ist(9, 15).isoformat(),
        True,
        300,
    )
    assert result.to_wire()["bookingId"] == result.booking.booking_id


async def test_a_post_proposed_for_2330_is_booked_for_the_next_morning_with_the_reason_on_the_calendar() -> None:
    service, proposer, _, _ = build()
    result = await service.propose(request(support.ist(9, 23, 30)))
    assert (result.decision.decision, result.decision.reason, result.booking.scheduled_for) == (
        "MOVED",
        "QUIET_WINDOW",
        support.ist(10, 8),
    )  # type: ignore[union-attr]
    assert proposer.calls[0][4:6] == (date(2026, 12, 10), "QUIET_WINDOW")


async def test_the_same_proposal_twice_is_the_same_booking_and_the_calendar_is_asked_once() -> None:
    """WC216-R037 (GK-R005)."""
    service, proposer, starter, store = build()
    first = await service.propose(request())
    again = await service.propose(request())
    assert (first.created, again.created) == (True, False)
    assert again.booking == first.booking and len(proposer.calls) == 1
    assert len(starter.plans) == 2 and starter.plans[0] == starter.plans[1]  # starting is idempotent, so a lost start is repaired
    assert len(store.list_channel(support.TENANT, support.RELATIONSHIP, "instagram")) == 1


async def test_an_unlocked_artifact_or_a_changed_digest_is_refused_and_books_nothing() -> None:
    """WC216-R036 (GK-R004)."""
    service, proposer, starter, store = build()
    for overrides in ({"locked_digest": None}, {"locked_digest": "ff" * 32}, {"channel_ready": False}):
        result = await service.propose(request(**overrides))
        assert result.decision.decision == "REFUSED" and result.booking is None
    assert (proposer.calls, starter.plans, store.list_channel(support.TENANT, support.RELATIONSHIP, "instagram")) == ([], [], [])


async def test_a_slot_the_calendar_refuses_is_not_booked() -> None:
    service, _, starter, store = build(proposer=FakeProposer(refuse="OPERATION_NOT_APPROVED"))
    with pytest.raises(SlotProposalRefusedError) as refused:
        await service.propose(request())
    assert refused.value.code == "OPERATION_NOT_APPROVED"
    assert (starter.plans, store.find(support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram")) == ([], None)


async def test_the_second_post_of_a_day_at_the_cap_moves_to_the_next_morning() -> None:
    service, _, _, _ = build(support.schedule_settings(cap=1))
    await service.propose(request(support.ist(9, 10), digest="aa" * 32))
    second = await service.propose(request(support.ist(9, 15), digest="bb" * 32))
    assert (second.decision.reason, second.booking.scheduled_for) == ("CAP_REACHED", support.ist(10, 8))  # type: ignore[union-attr]


async def test_the_scheduler_off_plans_books_and_starts_nothing() -> None:
    store, proposer, starter = InMemoryScheduleBookingStore(), FakeProposer(), FakeStarter()
    service = ScheduleProposalService(store, lambda _t, _r: None, proposer, starter, clock=lambda: NOW)
    with pytest.raises(SchedulerNotEnabledError):
        await service.propose(request())
    assert (proposer.calls, starter.plans) == ([], [])


async def test_facts_the_runtime_reads_itself_override_the_callers_and_an_unreadable_item_is_never_planned_on() -> None:
    class Facts:
        def __init__(self, facts: Any) -> None:
            self.facts = facts

        async def read(self, *_: Any) -> Any:
            return self.facts

    service, *_ = build(facts=Facts(support.ready_facts(item_version=2)))
    assert (await service.propose(request())).decision.reason == "ARTIFACT_NOT_LOCKED"  # the owner edited it since
    service, *_ = build(facts=Facts(support.ready_facts(channel_ready=False)))
    assert (await service.propose(request())).decision.reason == "CHANNEL_NOT_READY"
    service, *_ = build(facts=Facts(None))
    with pytest.raises(ScheduleFactsUnavailableError):
        await service.propose(request())


async def test_a_slot_taken_between_planning_and_booking_is_a_conflict_the_caller_can_repeat() -> None:
    service, _, starter, store = build(support.schedule_settings(cap=1))
    original = store.book

    def racing(tenant: str, relationship: str, digest: str, channel: str, decide: Any) -> Any:
        store.add(
            support.booking(
                booking_id="88888888-8888-4888-8888-888888888888", artifact_digest="cc" * 32, scheduled_for=support.ist(9, 11)
            )
        )
        return original(tenant, relationship, digest, channel, decide)

    store.book = racing  # type: ignore[method-assign]
    with pytest.raises(ScheduleConflictError):
        await service.propose(request(support.ist(9, 15)))
    assert starter.plans == []


async def test_the_route_answers_as_if_it_did_not_exist_until_the_scheduler_is_composed(client: Any) -> None:
    from professional_runtime_main import app

    body = {"tenantId": support.TENANT}
    response = await client.post("/internal/v1/schedule/proposals", json=body)
    assert (response.status_code, response.json()) == (404, {"code": "not_enabled"})
    service, *_ = build()
    app.state.schedule_proposals = service
    try:
        assert (await client.post("/internal/v1/schedule/proposals", json=body)).status_code == 400
        valid = {
            "tenantId": support.TENANT,
            "relationshipId": support.RELATIONSHIP,
            "itemId": support.ITEM,
            "itemVersion": 1,
            "artifactId": support.ARTIFACT,
            "digest": support.DIGEST,
            "channel": "instagram",
            "platformId": "INSTAGRAM",
            "preferredAt": support.ist(9, 15).isoformat(),
            "lockedDigest": support.DIGEST,
            "channelReady": True,
        }
        unsigned = await client.post("/internal/v1/schedule/proposals", json=valid)
        assert unsigned.status_code == 401  # a signed workload call only: no certificate, no plan
    finally:
        app.state.schedule_proposals = None

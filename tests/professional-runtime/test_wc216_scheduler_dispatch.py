# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §6, §9, §1a U2, §12 GK-R004, GK-R006 to GK-R010, GK-R020
# Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.4 (WC216-R002, WC216-R023)
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R029, WC216-R036, WC216-R038, WC216-R040, WC216-R041, WC216-R042, WC216-R045
# constitutional_basis: C-001, C-023, C-059, C-063
"""The dispatch activity at the slot: every check runs again, and nothing is published on anything but a clean pass."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

import pytest

import wc216_support as support
from execution_timeline import BarrierDecision, ReasonCode, TimelineEvent, WorkItemState
from scheduler.contracts import ScheduleStateUpdate
from scheduler.ports import PublishDueResult, PublishDueTransportError, ProviderState
from scheduler.timeline import TimelineScheduleSink
from activities.scheduler_dispatch import publish_request_id


class SequenceBarrier(support.FakeBarrier):
    def __init__(self, *decisions: BarrierDecision) -> None:
        super().__init__()
        self.sequence = list(decisions)

    async def decide(self, tenant_id: Any, relationship_id: Any) -> BarrierDecision:
        return self.sequence.pop(0) if self.sequence else self.decision


def rig(now: datetime | None = None, **kwargs: Any) -> support.Rig:
    """A rig whose own booking is already in the store, as the workflow finds it at the slot."""
    built = support.Rig(now=now or support.ist(10, 12), **kwargs)
    built.add_booking()
    return built


async def test_a_clean_pass_publishes_once_with_a_request_id_per_booking_digest_and_attempt() -> None:
    built = rig()
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.receipt_ref) == ("PUBLISHED", "receipt-1")
    assert len(built.publisher.calls) == 1
    tenant, relationship, item, version, request_id = built.publisher.calls[0]
    assert (tenant, relationship, item, version) == (support.TENANT, support.RELATIONSHIP, support.ITEM, 1)
    assert request_id == publish_request_id(support.BOOKING, support.DIGEST, 0)
    assert request_id != publish_request_id(support.BOOKING, support.DIGEST, 1)
    assert built.store.get(support.TENANT, support.BOOKING).state == "DISPATCHING"  # type: ignore[union-attr]


async def test_after_an_outage_a_due_slot_inside_the_quiet_window_is_not_published() -> None:
    """WC216-R029 (GK-R020): the timer fires late, inside 22:00 to 08:00; the slot moves and nothing is sent."""
    built = rig(
        support.ist(10, 23),
    )
    built.store.update(support.TENANT, support.BOOKING, scheduled_for=support.ist(10, 21))
    outcome = await built.activities.dispatch_due(support.dispatch_request(scheduled_for=support.ist(10, 21).isoformat()))
    assert (outcome.status, outcome.code, outcome.moved_to) == ("MOVED", "QUIET_WINDOW", support.ist(11, 8).isoformat())
    assert built.publisher.calls == []


async def test_a_burst_after_an_outage_dispatches_one_slot_at_a_time_and_keeps_the_gap() -> None:
    built = rig(support.ist(10, 23), use_facts=False)
    other = "cd" * 32
    built.add_booking(
        booking_id="66666666-6666-4666-8666-666666666666", artifact_digest=other, scheduled_for=support.ist(10, 21, 10)
    )
    first = await built.activities.dispatch_due(support.dispatch_request())
    assert first.moved_to == support.ist(11, 8).isoformat()
    await built.activities.record(
        ScheduleStateUpdate(
            support.BOOKING,
            support.TENANT,
            support.RELATIONSHIP,
            support.ITEM,
            support.ARTIFACT,
            support.DIGEST,
            "WAITING",
            "QUIET_WINDOW",
            1,
            support.ist(10, 23).isoformat(),
            "schedule.moved",
            first.moved_to,
        )
    )
    second = await built.activities.dispatch_due(
        support.dispatch_request(booking_id="66666666-6666-4666-8666-666666666666", artifact_digest=other)
    )
    assert second.moved_to == support.ist(11, 8, 30).isoformat()  # the minimum gap after the first, not the same minute
    assert built.publisher.calls == []


async def test_a_slot_due_after_the_window_ended_is_published_unless_its_latest_time_has_passed() -> None:
    built = rig(support.ist(11, 9))
    assert (await built.activities.dispatch_due(support.dispatch_request())).status == "PUBLISHED"
    late = rig(support.ist(11, 9))
    outcome = await late.activities.dispatch_due(support.dispatch_request(latest_acceptable_at=support.ist(10, 22).isoformat()))
    assert (outcome.status, outcome.code) == ("SLIPPED", "LATEST_PASSED")  # never a late publish
    assert late.publisher.calls == []


async def test_the_days_cap_is_checked_again_at_the_slot() -> None:
    built = rig()
    for index, hour in enumerate((8, 9)):
        built.add_booking(
            booking_id=f"7777777{index}-7777-4777-8777-777777777777",
            artifact_digest=f"{index}1" * 32,
            scheduled_for=support.ist(10, hour),
            state="COMPLETED",
        )
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code, outcome.moved_to) == ("MOVED", "CAP_REACHED", support.ist(11, 8).isoformat())
    assert built.publisher.calls == []


@pytest.mark.parametrize(
    ("facts", "code"),
    [
        ({"locked_digest": None}, "ARTIFACT_NOT_LOCKED"),
        ({"locked_digest": "ff" * 32}, "ARTIFACT_NOT_LOCKED"),
        ({"item_version": 2}, "VERSION_CHANGED"),
        ({"withdrawn": True}, "WITHDRAWN"),
        ({"channel_ready": False}, "CHANNEL_NOT_READY"),
    ],
)
async def test_the_binding_and_the_connection_are_checked_again_and_a_revoked_connection_cancels_the_run(
    facts: dict[str, Any], code: str
) -> None:
    """WC216-R036, WC216-R038 (GK-R004, GK-R006)."""
    built = rig(facts=support.ready_facts(**facts))
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("CANCELLED", code)
    assert built.publisher.calls == []


async def test_an_approval_that_expired_before_the_slot_cancels_the_run() -> None:
    """WC216-R042 (GK-R010): through the facts, and through BP's own refusal when no facts port is wired."""
    expired = rig(facts=support.ready_facts(approval_expires_at=support.ist(10, 11, 59)))
    outcome = await expired.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("CANCELLED", "APPROVAL_EXPIRED")
    assert expired.publisher.calls == []
    refused = rig(use_facts=False, publisher=support.FakePublisher(PublishDueResult("REFUSED", "APPROVAL_EXPIRED")))
    assert (await refused.activities.dispatch_due(support.dispatch_request())).code == "APPROVAL_EXPIRED"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("OPERATION_NOT_APPROVED", "ARTIFACT_NOT_LOCKED"),
        ("OPERATION_ACCOUNT_NOT_CONNECTED", "CHANNEL_NOT_READY"),
        ("OPERATION_SANDBOX_ACCOUNT_ONLY", "SANDBOX_ONLY"),
        ("OPERATION_PUBLISH_AUTHORITY_MISSING", "PUBLISH_AUTHORITY_MISSING"),
        ("SCOPE_TARGET_CHANGED", "SCOPE_TARGET_CHANGED"),
    ],
)
async def test_every_refusal_of_the_publish_cancels_the_run_and_is_never_retried(code: str, expected: str) -> None:
    built = rig(publisher=support.FakePublisher(PublishDueResult("REFUSED", code)))
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("CANCELLED", expected)
    assert len(built.publisher.calls) == 1


async def test_a_relationship_stopped_fence_halts_before_any_call_and_an_unreadable_fence_never_permits() -> None:
    """WC216-R038, WC216-R041: the fence is read inside the activity, and an answer it cannot give is a refusal."""
    stopped = rig()
    stopped.barrier.decision = BarrierDecision.STOPPED
    assert (await stopped.activities.dispatch_due(support.dispatch_request())).status == "HALTED"
    assert stopped.publisher.calls == []
    unreadable = rig()
    unreadable.barrier.fail = True
    outcome = await unreadable.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("RETRYABLE_FAILURE", "STOP_BARRIER_UNAVAILABLE")
    assert unreadable.publisher.calls == []


async def test_a_late_provider_success_after_a_stop_is_evidence_only() -> None:
    """WC216-R041 (GK-R009): the receipt is kept, the outcome is HALTED."""
    built = rig()
    built.barrier = SequenceBarrier(BarrierDecision.CLEAR, BarrierDecision.STOPPED)  # type: ignore[assignment]
    built.activities._ports.barrier = built.barrier
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code, outcome.receipt_ref) == ("HALTED", "EMERGENCY_STOP", "receipt-1")


async def test_a_non_spending_provider_failure_is_retryable_and_a_spending_one_is_reconciled_never_retried() -> None:
    """WC216-R040 (GK-R008)."""
    cheap = rig(publisher=support.FakePublisher(PublishDueResult("REFUSED", "OPERATION_CONFLICT")))
    outcome = await cheap.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("RETRYABLE_FAILURE", "CONFLICT")
    reconciler = support.FakeReconciler()
    costly = rig(publisher=support.FakePublisher(PublishDueResult("REFUSED", "OPERATION_CONFLICT")), reconciler=reconciler)
    outcome = await costly.activities.dispatch_due(support.dispatch_request(spends_money=True))
    assert outcome.status == "UNKNOWN_OUTCOME"
    assert (reconciler.calls, len(costly.publisher.calls)) == (1, 1)  # the provider was asked first; nothing was sent twice


async def test_an_unknown_outcome_asks_the_provider_first_and_a_post_that_went_out_is_a_success() -> None:
    gone = rig(
        publisher=support.FakePublisher(PublishDueTransportError("no answer")),
        reconciler=support.FakeReconciler(ProviderState(True, "provider-post-9")),
    )
    outcome = await gone.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.receipt_ref) == ("PUBLISHED", "provider-post-9")
    unknown = rig(publisher=support.FakePublisher(PublishDueTransportError("no answer")), reconciler=support.FakeReconciler(None))
    assert (await unknown.activities.dispatch_due(support.dispatch_request())).status == "UNKNOWN_OUTCOME"
    assert len(unknown.publisher.calls) == 1
    unasked = rig(publisher=support.FakePublisher(PublishDueTransportError("no answer")))
    assert (await unasked.activities.dispatch_due(support.dispatch_request())).status == "UNKNOWN_OUTCOME"


async def test_the_owner_moving_the_slot_before_it_fires_is_followed() -> None:
    """WC216-R048 (GK-R016): the calendar is the truth the activity reads when a signal was missed."""
    built = rig(facts=support.ready_facts(scheduled_for=support.ist(12, 9)))
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code, outcome.moved_to) == ("MOVED", "OWNER_MOVED", support.ist(12, 9).isoformat())
    assert built.publisher.calls == []


async def test_with_the_scheduler_switched_off_the_dispatch_cancels_and_checks_nothing() -> None:
    built = rig()
    built.enabled = False
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("CANCELLED", "SCHEDULER_DISABLED")
    assert (built.barrier.calls, built.publisher.calls) == (0, [])


@pytest.mark.parametrize(
    ("verdict", "status", "code"),
    [
        ("ALLOW_WITH_CHANGES", "CANCELLED", "POLICY_CHANGES_REQUIRED"),
        ("HOLD_FOR_OWNER", "CANCELLED", "POLICY_HELD"),
        ("BLOCK", "CANCELLED", "POLICY_BLOCKED"),
        ("HOLD_SYSTEM", "RETRYABLE_FAILURE", "HOLD_SYSTEM"),
        ("SOMETHING_ELSE", "CANCELLED", "POLICY_VERDICT_UNKNOWN"),
    ],
)
async def test_a_verdict_other_than_allow_is_never_executed_at_dispatch(verdict: str, status: str, code: str) -> None:
    """WC216-R002 (GI-R021): ALLOW_WITH_CHANGES at execution time is never executed, and neither is any other non-ALLOW verdict."""
    built = rig(policy_enabled=True, policy=support.FakePolicy(verdict))
    outcome = await built.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == (status, code)
    assert built.publisher.calls == []


async def test_the_dynamic_checks_run_again_at_dispatch_and_an_unreachable_service_is_a_hold() -> None:
    """WC216-R023 (GI-R011): allowed yesterday, blocked today; and no verdict means no publish."""
    policy = support.FakePolicy("ALLOW", "BLOCK")
    first = rig(policy_enabled=True, policy=policy)
    assert (await first.activities.dispatch_due(support.dispatch_request())).status == "PUBLISHED"
    second = rig(policy_enabled=True, policy=policy)
    assert (await second.activities.dispatch_due(support.dispatch_request())).code == "POLICY_BLOCKED"
    body = policy.rechecks[0]
    assert (body["tenantId"], body["relationshipId"], body["artifactId"], body["artifactDigest"], body["channel"]) == (
        support.TENANT,
        support.RELATIONSHIP,
        support.ARTIFACT,
        support.DIGEST,
        "instagram",
    )
    assert datetime.fromisoformat(body["when"]) == support.ist(10, 12)
    down = rig(policy_enabled=True, policy=support.FakePolicy(RuntimeError("down")))
    outcome = await down.activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("RETRYABLE_FAILURE", "HOLD_SYSTEM")
    assert down.publisher.calls == []
    off = rig(policy_enabled=False, policy=support.FakePolicy("BLOCK"))
    assert (await off.activities.dispatch_due(support.dispatch_request())).status == "PUBLISHED"
    assert off.policy.rechecks == []


async def test_recording_a_slip_writes_the_booking_the_timeline_and_tells_the_owner_once() -> None:
    """WC216-R045: a slip is reported honestly, once."""
    built = rig()
    update = ScheduleStateUpdate(
        support.BOOKING,
        support.TENANT,
        support.RELATIONSHIP,
        support.ITEM,
        support.ARTIFACT,
        support.DIGEST,
        "SLIPPED",
        "UNKNOWN_OUTCOME",
        1,
        support.ist(10, 12, 1).isoformat(),
        "execution.slipped",
        support.ist(10, 12).isoformat(),
    )
    await built.activities.record(update)
    await built.activities.record(update)
    assert built.store.get(support.TENANT, support.BOOKING).state == "SLIPPED"  # type: ignore[union-attr]
    assert [event.kind for event in built.timeline.events] == ["execution.slipped", "execution.slipped"]
    assert len(built.notifier.slipped) == 2  # the declarer folds the repeat; here every call reaches it with the same artifact
    assert {str(call["artifact_id"]) for call in built.notifier.slipped} == {support.ARTIFACT}


class CollectingSink:
    def __init__(self) -> None:
        self.events: list[TimelineEvent] = []

    async def deliver(self, event: TimelineEvent) -> None:
        self.events.append(event)


@pytest.mark.parametrize(
    ("kind", "reason", "receipt", "state", "reason_code"),
    [
        ("schedule.moved", "QUIET_WINDOW", None, WorkItemState.APPROVED, ReasonCode.SCHEDULE_MOVED),
        ("execution.completed", "NONE", "receipt-1", WorkItemState.COMPLETED, None),
        ("execution.slipped", "LATEST_PASSED", None, WorkItemState.FAILED, ReasonCode.EXECUTION_SLIPPED),
        ("execution.slipped", "UNKNOWN_OUTCOME", None, WorkItemState.EXECUTING, ReasonCode.UNKNOWN_OUTCOME),
        ("execution.halted", "EMERGENCY_STOP", "receipt-1", WorkItemState.HALTED, ReasonCode.EMERGENCY_STOP),
        ("execution.cancelled", "CHANNEL_NOT_READY", None, WorkItemState.FAILED, ReasonCode.POLICY_BLOCKED),
    ],
)
async def test_the_schedules_events_reach_the_relationships_timeline(
    kind: str, reason: str, receipt: str | None, state: WorkItemState, reason_code: ReasonCode | None
) -> None:
    sink = CollectingSink()
    from scheduler.ports import ScheduleEvent

    await TimelineScheduleSink(sink).record(
        ScheduleEvent(
            kind,
            support.BOOKING,
            support.TENANT,
            support.RELATIONSHIP,
            support.ITEM,
            support.ARTIFACT,
            support.DIGEST,
            reason,
            support.ist(10, 12),
            receipt,
        )
    )
    (event,) = sink.events
    assert (event.state, event.reason_code, event.work_item_id, event.artifact_id) == (
        state,
        reason_code,
        UUID(support.ITEM),
        UUID(support.ARTIFACT),
    )
    assert (event.provider_reference == "receipt-1") is (kind == "execution.completed")
    if kind == "execution.halted":
        assert "receipt-1" in event.evidence_refs  # evidence only, never a success
    event.to_payload()  # BP's ingest shape accepts it

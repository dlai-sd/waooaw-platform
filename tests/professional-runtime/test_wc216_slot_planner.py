# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §7, §12 GK-R001 to GK-R004, GK-R023
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R032, WC216-R033, WC216-R034, WC216-R035, WC216-R036
# constitutional_basis: C-059, C-063
"""SlotPlanner: a pure function, tested with a fixed clock and no Temporal."""

from __future__ import annotations

from datetime import datetime, timedelta

import wc216_support as support
from scheduler.slot_planner import BookedSlot, SlotPlanner, SlotRequest
from scheduler.settings import ScheduleSettings

NOW = support.ist(9, 9)


def plan(
    preferred: datetime,
    existing: list[BookedSlot] | None = None,
    settings: ScheduleSettings | None = None,
    channel: str = "instagram",
    latest: datetime | None = None,
    locked: str | None = support.DIGEST,
    ready: bool = True,
    now: datetime = NOW,
):
    planner = SlotPlanner(settings or support.schedule_settings(), lambda: now)
    return planner.plan(SlotRequest(support.DIGEST, channel, preferred, latest, locked, ready), existing or [])


def slot(when: datetime, channel: str = "instagram", digest: str = "cd" * 32, state: str = "SCHEDULED") -> BookedSlot:
    return BookedSlot(digest, channel, when, state)


def test_a_post_proposed_for_2330_inside_the_quiet_window_moves_to_the_windows_end() -> None:
    """WC216-R033 (GK-R001, level 3 case 11): moved to the window's end with reason QUIET_WINDOW, never earlier than asked."""
    decision = plan(support.ist(9, 23, 30))
    assert (decision.decision, decision.reason) == ("MOVED", "QUIET_WINDOW")
    assert decision.scheduled_for == support.ist(10, 8)
    assert decision.scheduled_for >= support.ist(9, 23, 30)
    early = plan(support.ist(10, 3))
    assert (early.decision, early.scheduled_for) == ("MOVED", support.ist(10, 8))


def test_a_free_slot_outside_the_window_is_scheduled_exactly_as_asked() -> None:
    decision = plan(support.ist(9, 15))
    assert (decision.decision, decision.reason, decision.scheduled_for) == ("SCHEDULED", "NONE", support.ist(9, 15))
    assert decision.to_wire()["capCheck"] == {"channel": "instagram", "bookedToday": 0, "cap": 2}


def test_the_cap_moves_the_booking_to_the_next_days_first_slot_and_reports_booked_today() -> None:
    """WC216-R034 (GK-R002)."""
    full = [slot(support.ist(9, 10)), slot(support.ist(9, 12), digest="ef" * 32)]
    decision = plan(support.ist(9, 15), full)
    assert (decision.decision, decision.reason) == ("MOVED", "CAP_REACHED")
    assert decision.scheduled_for == support.ist(10, 8)
    assert decision.cap_check is not None and decision.cap_check.cap == 2
    one = plan(support.ist(9, 15), full[:1])
    assert (one.decision, one.cap_check.booked_today) == ("SCHEDULED", 1)  # type: ignore[union-attr]


def test_a_cancelled_or_slipped_booking_frees_its_place_under_the_cap() -> None:
    freed = [slot(support.ist(9, 10), state="CANCELLED"), slot(support.ist(9, 12), state="SLIPPED")]
    assert plan(support.ist(9, 15), freed).decision == "SCHEDULED"


def test_the_minimum_gap_between_two_bookings_is_enforced() -> None:
    """WC216-R035 (GK-R003)."""
    booked = [slot(support.ist(9, 10))]
    after = plan(support.ist(9, 10, 10), booked)
    assert (after.decision, after.reason, after.scheduled_for) == ("MOVED", "CONFLICT", support.ist(9, 10, 30))
    before = plan(support.ist(9, 9, 45), booked)
    assert (before.reason, before.scheduled_for) == ("CONFLICT", support.ist(9, 10, 30))
    assert plan(support.ist(9, 10, 30), booked).decision == "SCHEDULED"
    assert plan(support.ist(9, 10, 10), booked, support.schedule_settings(gap=0)).decision == "SCHEDULED"


def test_another_channels_bookings_do_not_count() -> None:
    other = [slot(support.ist(9, 10), channel="facebook"), slot(support.ist(9, 12), channel="facebook")]
    assert plan(support.ist(9, 10, 5), other).decision == "SCHEDULED"


def test_an_unlocked_artifact_or_a_changed_digest_is_refused() -> None:
    """WC216-R036 (GK-R004): the planner never plans on its own belief about the lock."""
    unlocked = plan(support.ist(9, 15), locked=None)
    assert (unlocked.decision, unlocked.reason, unlocked.scheduled_for) == ("REFUSED", "ARTIFACT_NOT_LOCKED", None)
    changed = plan(support.ist(9, 15), locked="ff" * 32)
    assert (changed.decision, changed.reason) == ("REFUSED", "ARTIFACT_NOT_LOCKED")
    not_ready = plan(support.ist(9, 15), ready=False)
    assert (not_ready.decision, not_ready.reason) == ("REFUSED", "CHANNEL_NOT_READY")


def test_a_slot_after_the_latest_acceptable_time_or_the_horizon_is_refused() -> None:
    late = plan(support.ist(9, 23, 30), latest=support.ist(10, 7))
    assert (late.decision, late.reason) == ("REFUSED", "LATEST_PASSED")
    beyond = plan(NOW + timedelta(days=20))
    assert (beyond.decision, beyond.reason) == ("REFUSED", "LATEST_PASSED")


def test_a_cap_of_zero_refuses_instead_of_searching_forever() -> None:
    assert plan(support.ist(9, 15), settings=support.schedule_settings(cap=0)).reason == "CAP_REACHED"


def test_a_google_profile_post_follows_the_plans_own_cap_and_window_never_code() -> None:
    """WC216-R032 (GK-R023): cap one and 22:00 to 08:00 in the business's zone, both from the plan's settings."""
    google = support.schedule_settings(cap=3).with_plan(channel_caps={"google": 1})
    first = [slot(support.ist(9, 10), channel="google")]
    second = plan(support.ist(9, 15), first, google, channel="google")
    assert (second.decision, second.reason, second.scheduled_for) == ("MOVED", "CAP_REACHED", support.ist(10, 8))
    # The same booking under a plan that allows three a day is simply scheduled: the number is data.
    assert plan(support.ist(9, 15), first, support.schedule_settings(cap=3), channel="google").decision == "SCHEDULED"
    # The window is the plan's too: in Tokyo 23:30 India time is 03:00, inside a 22:00 to 08:00 window that ends 08:00 Tokyo time.
    tokyo = support.schedule_settings(window=("22:00", "08:00", "Asia/Tokyo"))
    moved = plan(support.ist(9, 23, 30), settings=tokyo, channel="google")
    assert moved.scheduled_for == datetime(2026, 12, 10, 8, 0, tzinfo=tokyo.quiet_window.zone)


def test_the_same_artifact_is_not_counted_against_itself() -> None:
    """Planning again for a booked digest sees its own booking as nothing, so a re-plan at fire time is not blocked by itself."""
    own = [slot(support.ist(9, 15), digest=support.DIGEST)]
    assert plan(support.ist(9, 15), own, support.schedule_settings(cap=1)).decision == "SCHEDULED"

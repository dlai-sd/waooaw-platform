# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §7 idempotency, §8 (ScheduleBookingStore), §12 GK-R005, GK-R012
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R037, WC216-R044
# constitutional_basis: C-059, C-063
"""The booking record, in memory: the same contract the PostgreSQL store keeps (its own file runs it against the real database)."""

from __future__ import annotations

import pytest

import wc216_support as support
from scheduler.booking_store import (
    BookingNotFoundError,
    DuplicateBookingError,
    InMemoryScheduleBookingStore,
)


def test_the_same_proposal_twice_returns_the_same_booking_and_a_duplicate_is_refused() -> None:
    store = InMemoryScheduleBookingStore()
    first, created = store.book(
        support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram", lambda _bookings: support.booking()
    )
    again, created_again = store.book(
        support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram", lambda _bookings: support.booking(booking_id="x")
    )
    assert (created, created_again) == (True, False)
    assert again == first
    with pytest.raises(DuplicateBookingError):
        store.add(support.booking(booking_id="66666666-6666-4666-8666-666666666666"))
    # Another channel for the same digest is another booking.
    assert store.add(support.booking(booking_id="66666666-6666-4666-8666-666666666666", channel="facebook")).channel == "facebook"


def test_a_decision_that_refuses_stores_nothing() -> None:
    store = InMemoryScheduleBookingStore()
    assert store.book(support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram", lambda _bookings: None) == (None, False)
    assert store.find(support.TENANT, support.RELATIONSHIP, support.DIGEST, "instagram") is None


def test_schedule_rows_are_invisible_across_tenants() -> None:
    store = InMemoryScheduleBookingStore()
    row = store.add(support.booking())
    assert store.get(support.TENANT, row.booking_id) == row
    assert store.get(support.OTHER_TENANT, row.booking_id) is None
    assert store.find(support.OTHER_TENANT, support.RELATIONSHIP, support.DIGEST, "instagram") is None
    assert store.list_channel(support.OTHER_TENANT, support.RELATIONSHIP, "instagram") == []
    with pytest.raises(BookingNotFoundError):
        store.update(support.OTHER_TENANT, row.booking_id, state="CANCELLED")


def test_a_finished_booking_is_never_moved_again() -> None:
    store = InMemoryScheduleBookingStore()
    row = store.add(support.booking())
    done = store.update(support.TENANT, row.booking_id, state="COMPLETED", attempts=1)
    assert (done.state, done.attempts) == ("COMPLETED", 1)
    unchanged = store.update(support.TENANT, row.booking_id, state="WAITING", scheduled_for=support.ist(20, 9))
    assert (unchanged.state, unchanged.scheduled_for) == ("COMPLETED", row.scheduled_for)


def test_the_channel_list_is_ordered_by_slot() -> None:
    store = InMemoryScheduleBookingStore()
    store.add(
        support.booking(
            booking_id="66666666-6666-4666-8666-666666666666", artifact_digest="cd" * 32, scheduled_for=support.ist(10, 9)
        )
    )
    store.add(support.booking())
    assert [row.scheduled_for for row in store.list_channel(support.TENANT, support.RELATIONSHIP, "instagram")] == [
        support.ist(10, 9),
        support.ist(10, 12),
    ]

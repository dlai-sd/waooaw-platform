# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (reporting a platform suspension)
"""Authored with the implementation; executed in the consolidated verification phase."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from payment.platform_suspension import credit_due_paise, windows_from_events
from platform_suspension_routes import PURPOSE, authorised_role
from workload_identity import ServiceAuthError

START = datetime(2027, 1, 1, tzinfo=timezone.utc)
END = START + timedelta(days=30)


def context(role: str, purpose: str = PURPOSE):
    return SimpleNamespace(effective_role=role, purpose=purpose)


def test_only_a_system_identity_bound_to_the_purpose_may_report_and_no_human_role_is_given_the_authority() -> None:
    assert authorised_role(context("SYSTEM"), "STARTED") == "SYSTEM"
    assert authorised_role(context("system"), "ENDED") == "SYSTEM"
    for role in ("PRICING_ADMIN", "FOUNDER", "EMPLOYER", "PROFESSIONAL", ""):
        with pytest.raises(ServiceAuthError):
            authorised_role(context(role), "STARTED")
    with pytest.raises(ServiceAuthError):
        authorised_role(context("SYSTEM", "someOtherPurpose"), "STARTED")


def test_a_correction_is_gated_for_every_caller_including_system() -> None:
    for role in ("SYSTEM", "FOUNDER", "PRICING_ADMIN"):
        with pytest.raises(ServiceAuthError):
            authorised_role(context(role), "VOIDED")


def _events(sid, hours: int, *extra):
    return [
        {"suspension_id": sid, "event": "STARTED", "occurred_at": START + timedelta(days=2)},
        {"suspension_id": sid, "event": "ENDED", "occurred_at": START + timedelta(days=2, hours=hours)},
        *extra,
    ]


def test_a_voided_suspension_earns_no_credit_and_is_not_reported_as_unmatched() -> None:
    sid = uuid4()
    voiding = [{"suspension_id": sid, "event": "VOIDED", "occurred_at": START + timedelta(days=3)}]
    due, unmatched = credit_due_paise(_events(sid, 40, *voiding), 30_000, 0, START, END, START + timedelta(days=5))
    assert due == 0 and unmatched == []
    assert windows_from_events(_events(sid, 40, *voiding)) == ([], [])


def test_the_same_period_reported_twice_by_different_ids_never_credits_overlap_twice() -> None:
    first, second = uuid4(), uuid4()
    events = _events(first, 40) + _events(second, 40)  # the same 40 hours reported under two ids
    once, _ = credit_due_paise(_events(first, 40), 30_000, 0, START, END, START + timedelta(days=5))
    twice, _ = credit_due_paise(events, 30_000, 0, START, END, START + timedelta(days=5))
    assert once == twice > 0  # the cumulative rule counts overlapping time once

# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (proactive engagement)
# Constitutional basis: C-059, C-101
"""Proactive engagement: a wake alone never starts a conversation; a meaningful reason tied to an active goal does, inside the customer's controls."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from intelligence.engagement_cadence import decide_engagement, signature

NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)
ON = {"enabled": True}


def goal(**extra: Any) -> dict[str, Any]:
    return {"id": "g1", "confirmedAt": "2026-12-01T00:00:00+00:00", **extra}


def reading(**extra: Any) -> dict[str, Any]:
    return {"goalId": "g1", "state": "IN_PROGRESS", "next": {"kind": "ADVISE_NEXT_STEP", "skill": "S1"}, **extra}


def decide(readings: list[dict[str, Any]], goals: list[dict[str, Any]], **kw: Any) -> dict[str, Any]:
    kw.setdefault("preferences", ON)
    return decide_engagement(readings, goals, now=NOW, **kw)


def test_a_bare_wake_with_no_reason_engages_nobody() -> None:
    result = decide([reading()], [goal()])

    assert result == {"engage": False, "suppressed": "NO_MEANINGFUL_REASON"}


def test_each_meaningful_reason_engages_with_in_app_authority_only() -> None:
    cases = {
        "DEADLINE_APPROACHING": decide([reading(deadlineInDays=3)], [goal()]),
        "SCHEDULED_REVIEW": decide([reading()], [goal(cadence="WEEKLY")]),
        "WORK_AVAILABLE": decide([reading(next={"kind": "PROPOSE_SKILL", "skill": "S2"})], [goal()]),
        "BLOCKER_RESOLVED": decide(
            [reading()], [goal()], record=[{"goalId": "g1", "key": "old", "at": "2026-12-20T00:00:00+00:00", "state": "BLOCKED"}]
        ),
        "EVIDENCE_CHANGED": decide(
            [reading(evidence={"metric": "m", "value": 31})],
            [goal()],
            record=[
                {"goalId": "g1", "key": "old", "at": "2026-12-20T00:00:00+00:00", "state": "IN_PROGRESS", "evidenceValue": 22}
            ],
        ),
    }
    for trigger, result in cases.items():
        assert result["engage"] is True and result["trigger"] == trigger, trigger
        assert (result["authority"], result["mayExecute"], result["maySpend"]) == ("IN_APP_MESSAGE", False, False)


# covers J07-05: the customer's controls (off, paused, cancelled, quiet hours) win over any reason
def test_the_customers_controls_win_over_any_reason() -> None:
    urgent = [reading(deadlineInDays=1)]
    expected = {
        "NOT_ENABLED": {},
        "PAUSED": {"enabled": True, "paused": True},
        "CANCELLED": {"enabled": True, "cancelled": True},
        "QUIET_HOURS": {"enabled": True, "quietFrom": 8, "quietTo": 12},
    }
    for why, prefs in expected.items():
        assert decide(urgent, [goal()], preferences=prefs)["suppressed"] == why


# covers P04-A01-03, M05-A03-02: a repeated event is suppressed as a duplicate, so one notification
def test_frequency_limits_and_duplicates_are_suppressed_and_a_retried_wake_is_idempotent() -> None:
    first = decide([reading(deadlineInDays=2)], [goal()])
    sent = {"goalId": "g1", "key": first["key"], "at": (NOW - timedelta(days=2)).isoformat()}

    assert decide([reading(deadlineInDays=2)], [goal()], record=[sent])["suppressed"] == "DUPLICATE"
    recent = {**sent, "at": (NOW - timedelta(hours=2)).isoformat()}
    assert decide([reading(deadlineInDays=2)], [goal()], record=[recent])["suppressed"] == "TOO_SOON"
    many = [{"goalId": "g9", "key": f"k{n}", "at": (NOW - timedelta(days=n + 1)).isoformat()} for n in range(3)]
    assert decide([reading(deadlineInDays=2)], [goal()], record=many)["suppressed"] == "WEEKLY_LIMIT"


def test_a_goal_waiting_on_an_approval_is_not_chased() -> None:
    waiting = [reading(deadlineInDays=2, next={"kind": "WAIT_FOR_APPROVAL", "skill": "S1"})]

    assert decide(waiting, [goal()])["suppressed"] == "PENDING_APPROVAL"
    assert (
        decide([reading(deadlineInDays=2)], [goal()], pending=[{"goalRef": "g1", "skill": "S1"}])["suppressed"]
        == "PENDING_APPROVAL"
    )


# covers M05-A13-02: a review cadence alone is not a meaningful reason, so it engages nobody and spends no inference
def test_a_met_target_is_raised_once_and_not_for_a_review_cadence() -> None:
    met = reading(state="TARGET_MET", next={"kind": "REVIEW_WITH_OWNER"}, evidence={"metric": "m", "value": 31})
    record = [{"goalId": "g1", "key": "x", "at": "2026-12-10T00:00:00+00:00", "state": "IN_PROGRESS"}]

    assert decide([met], [goal(cadence="WEEKLY")], record=record)["trigger"] == "EVIDENCE_CHANGED"
    seen = [{"goalId": "g1", "key": "x", "at": "2026-12-10T00:00:00+00:00", "state": "TARGET_MET", "evidenceValue": 31}]
    assert decide([met], [goal(cadence="WEEKLY")], record=seen)["suppressed"] == "NO_MEANINGFUL_REASON"


def test_the_most_pressing_goal_is_chosen_and_another_goal_is_not_touched() -> None:
    readings = [reading(goalId="g1", deadlineInDays=20), reading(goalId="g2", deadlineInDays=2)]
    goals = [goal(id="g1", cadence="WEEKLY"), goal(id="g2")]

    result = decide(readings, goals)

    assert result["goalId"] == "g2" and result["trigger"] == "DEADLINE_APPROACHING"
    assert signature(readings[1]) == result["signature"]

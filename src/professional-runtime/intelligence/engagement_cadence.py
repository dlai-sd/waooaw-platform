# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (proactive engagement; Amendment 2 scope S2)
# Constitutional basis: C-059, C-101
"""Whether the professional may start a conversation on its own initiative, and about which goal.

A scheduled wake is only an occasion. The professional engages only when the goal readings (`goal_progress.goal_focus`) show a meaningful reason tied to an
active objective: a review that is due, a deadline that is near, new accepted evidence, a blocker that cleared, or authorised work that has become available.
Without one the answer is `NO_MEANINGFUL_REASON` and nothing is sent.

Even with a reason, the customer's controls and the record of earlier engagements decide: engagement switched off, paused or cancelled, the frequency limits,
a quiet period, the same reason already used for the same goal state (duplicate suppression, which also makes a retried wake idempotent), and a proposal
already waiting on the owner (pending-approval suppression).

The result grants one thing only: the authority to send an in-app professional message. It grants no authority to execute work, to commit the customer
or to incur spend; those stay with the governed paths. It names no channel other than the in-app one. Business Platform records the engagement and the
customer's preferences; this module only decides from what it is given and holds nothing.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from intelligence.goal_progress import BLOCKED, TARGET_MET

SCHEDULED_REVIEW = "SCHEDULED_REVIEW"
DEADLINE_APPROACHING = "DEADLINE_APPROACHING"
EVIDENCE_CHANGED = "EVIDENCE_CHANGED"
BLOCKER_RESOLVED = "BLOCKER_RESOLVED"
WORK_AVAILABLE = "WORK_AVAILABLE"
REVIEW_DAYS = {"DAILY": 1, "WEEKLY": 7, "MONTHLY": 30, "QUARTERLY": 90}
DEADLINE_WINDOW_DAYS = 7
DEFAULT_MINIMUM_HOURS = 24
DEFAULT_MAXIMUM_PER_WEEK = 3
IN_APP_MESSAGE = "IN_APP_MESSAGE"


def _moment(value: object) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def signature(reading: Mapping[str, Any]) -> str:
    """The part of a goal's reading that, when it changes, is news: its state, its next move and the evidence."""
    evidence = reading.get("evidence") or {}
    return "|".join(
        str(part)
        for part in (
            reading.get("state"),
            (reading.get("next") or {}).get("kind"),
            (reading.get("next") or {}).get("skill"),
            evidence.get("value") if isinstance(evidence, Mapping) else None,
        )
    )


def idempotency_key(goal_id: str, trigger: str, reading: Mapping[str, Any]) -> str:
    return hashlib.sha256(f"{goal_id}:{trigger}:{signature(reading)}".encode()).hexdigest()[:24]


def _trigger(reading: Mapping[str, Any], last: Mapping[str, Any] | None, now: datetime, goal: Mapping[str, Any]) -> str | None:
    """The meaningful reason, if any, in order of how much it matters to the customer. The reasons are facts in records, never a count of wakes."""
    state = str(reading.get("state"))
    days = reading.get("deadlineInDays")
    if isinstance(days, int) and 0 <= days <= DEADLINE_WINDOW_DAYS and state != TARGET_MET:
        return DEADLINE_APPROACHING
    if last is not None:
        if last.get("state") == BLOCKED and state != BLOCKED:
            return BLOCKER_RESOLVED
        if state == TARGET_MET and last.get("state") != TARGET_MET:
            return EVIDENCE_CHANGED
        previous = last.get("evidenceValue")
        current = (reading.get("evidence") or {}).get("value") if isinstance(reading.get("evidence"), Mapping) else None
        if current is not None and str(current) != str(previous):
            return EVIDENCE_CHANGED
    if (reading.get("next") or {}).get("kind") == "PROPOSE_SKILL" and state not in (TARGET_MET,):
        if (
            last is None
            or last.get("nextKind") != "PROPOSE_SKILL"
            or last.get("nextSkill") != (reading.get("next") or {}).get("skill")
        ):
            return WORK_AVAILABLE
    days_between = REVIEW_DAYS.get(str(goal.get("cadence") or "").upper())
    if days_between and state != TARGET_MET:
        since = _moment(last.get("at")) if last else None
        confirmed = _moment(goal.get("confirmedAt"))
        anchor = since or confirmed
        if anchor is not None and now - anchor >= timedelta(days=days_between):
            return SCHEDULED_REVIEW
    return None


def decide_engagement(
    readings: Sequence[Mapping[str, Any]],
    goals: Sequence[Mapping[str, Any]],
    *,
    now: datetime,
    preferences: Mapping[str, Any] | None,
    record: Sequence[Mapping[str, Any]] = (),
    pending: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """The decision for one wake. `readings` and `goals` are the goal reading and the confirmed goals; `preferences` is the customer's engagement setting
    (`enabled`, `paused`, `cancelled`, `minimumHours`, `maximumPerWeek`, `quietFrom`/`quietTo` as hours); `record` is Business Platform's list of earlier
    engagements (`goalId`, `key`, `at`, `state`, `nextKind`, `nextSkill`, `evidenceValue`); `pending` lists proposals waiting on the owner.

    Returns `{"engage": True, ...}` with the goal, the reason and the key, or `{"engage": False, "suppressed": <why>}`. Engagement defaults to off: a
    customer who has not enabled it is not contacted."""
    prefs = dict(preferences or {})
    if prefs.get("cancelled"):
        return _no("CANCELLED")
    if not prefs.get("enabled"):
        return _no("NOT_ENABLED")
    if prefs.get("paused"):
        return _no("PAUSED")
    minimum = timedelta(hours=float(prefs.get("minimumHours", DEFAULT_MINIMUM_HOURS)))
    recent = sorted((at for at in (_moment(item.get("at")) for item in record) if at is not None), reverse=True)
    if recent and now - recent[0] < minimum:
        return _no("TOO_SOON")
    if sum(1 for at in recent if now - at < timedelta(days=7)) >= int(prefs.get("maximumPerWeek", DEFAULT_MAXIMUM_PER_WEEK)):
        return _no("WEEKLY_LIMIT")
    quiet_from, quiet_to = prefs.get("quietFrom"), prefs.get("quietTo")
    if isinstance(quiet_from, int) and isinstance(quiet_to, int):
        hour = now.hour
        inside = quiet_from <= hour < quiet_to if quiet_from <= quiet_to else hour >= quiet_from or hour < quiet_to
        if inside:
            return _no("QUIET_HOURS")
    by_goal = {str(goal["id"]): goal for goal in goals if goal.get("id")}
    used = {str(item.get("key")) for item in record if item.get("key")}
    reasons: list[str] = []
    candidates: list[tuple[str, str, str, str]] = []
    for reading in readings:
        goal_id = str(reading.get("goalId") or "")
        if reading.get("summary") or goal_id not in by_goal:
            continue
        waiting = (
            any(
                str(item.get("goalRef")) == goal_id
                or (by_goal[goal_id].get("workstreamRef") and item.get("workstreamRef") == by_goal[goal_id]["workstreamRef"])
                for item in pending
            )
            or (reading.get("next") or {}).get("kind") == "WAIT_FOR_APPROVAL"
        )
        if waiting:
            reasons.append("PENDING_APPROVAL")
            continue
        last = next(
            (item for item in sorted(record, key=lambda row: str(row.get("at")), reverse=True) if item.get("goalId") == goal_id),
            None,
        )
        trigger = _trigger(reading, last, now, by_goal[goal_id])
        if trigger is None:
            reasons.append("NO_MEANINGFUL_REASON")
            continue
        key = idempotency_key(goal_id, trigger, reading)
        if key in used:
            reasons.append("DUPLICATE")
            continue
        candidates.append((trigger, goal_id, key, signature(reading)))
    if not candidates:
        return _no(_most_specific(reasons))
    order = [DEADLINE_APPROACHING, BLOCKER_RESOLVED, EVIDENCE_CHANGED, WORK_AVAILABLE, SCHEDULED_REVIEW]
    trigger, goal_id, key, sign = min(candidates, key=lambda item: (order.index(item[0]), item[1]))
    reading = next(item for item in readings if item.get("goalId") == goal_id)
    return {
        "engage": True,
        "goalId": goal_id,
        "trigger": trigger,
        "key": key,
        "authority": IN_APP_MESSAGE,
        "mayExecute": False,
        "maySpend": False,
        "reading": reading,
        "signature": sign,
    }


def _most_specific(reasons: Sequence[str]) -> str:
    for reason in ("DUPLICATE", "PENDING_APPROVAL", "NO_MEANINGFUL_REASON"):
        if reason in reasons:
            return reason
    return "NO_GOAL"


def _no(why: str) -> dict[str, Any]:
    return {"engage": False, "suppressed": why}


__all__ = [
    "BLOCKER_RESOLVED",
    "DEADLINE_APPROACHING",
    "EVIDENCE_CHANGED",
    "IN_APP_MESSAGE",
    "SCHEDULED_REVIEW",
    "WORK_AVAILABLE",
    "decide_engagement",
    "idempotency_key",
    "signature",
]

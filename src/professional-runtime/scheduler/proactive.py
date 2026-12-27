# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (proactive engagement through the existing scheduler; Amendment 2 scope S2)
# Constitutional basis: C-023, C-059, C-063; ADR-015
"""The proactive review of one relationship: the scheduler's activity that runs the professional cycle and, only for a meaningful reason, declares one in-app nudge.

It lives on the scheduler's own task queue beside the publish workflow, so it inherits the same worker limits, the same durable emergency-stop fence and the
same switch discipline. Every wake: scheduler enabled and proactive engagement enabled, stop fence clear, the engagement context read from Business Platform
(its snapshot, the owner's preferences and the record of earlier engagements), the professional cycle run, and, when it decides to engage, one in-app
declaration whose dedup key is the engagement key (a retried wake folds into the first).

The authority is the in-app nudge and nothing else: no work is executed, nothing is spent, nothing is published, no WhatsApp. Business Platform decides the
channel, honours the owner's mute and records the alert; this module never chooses either."""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID

from temporalio import activity

from execution_timeline import BarrierDecision, StopBarrier
from intelligence.professional_cycle import run_cycle
from intelligence.skill_readiness import SkillInfo
from intelligence.wiring import pending_from_snapshot, scoped_verified_from_snapshot, skill_readiness_from_snapshot

logger = logging.getLogger(__name__)

ACTIVITY_PROACTIVE_WAKE = "ProactiveWake"
ENGAGED = "ENGAGED"
SUPPRESSED = "SUPPRESSED"
HALTED = "HALTED"
UNAVAILABLE = "UNAVAILABLE"
DISABLED = "DISABLED"


@dataclass(frozen=True)
class ProactiveWakeRequest:
    tenant_id: str
    relationship_id: str


@dataclass(frozen=True)
class ProactiveWakeOutcome:
    state: str
    reason: str = "NONE"
    goal_id: str | None = None
    key: str | None = None


class EngagementContextPort(Protocol):
    async def read(self, tenant_id: str, relationship_id: str) -> Mapping[str, Any] | None:
        """`snapshot`, `preferences`, `record` (and `outcomes`), or None when Business Platform cannot answer."""


class EngagementNotifier(Protocol):
    async def deliver(self, tenant_id: str, relationship_id: str, engagement: Mapping[str, Any]) -> bool:
        """One in-app declaration for the engagement, deduplicated by its key; whether Business Platform took it."""


class ProactiveActivities:
    """The wake activity. Everything it needs is a port; nothing is kept between wakes."""

    def __init__(
        self,
        *,
        context: EngagementContextPort,
        notifier: EngagementNotifier,
        barrier: StopBarrier | None,
        catalogue: Mapping[str, SkillInfo],
        enabled: Callable[[], bool],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        knowledge: Callable[[str, str], Any] | None = None,
        complete_json: Callable[[str, str], Callable[[str], str | None] | None] | None = None,
        business: Callable[[Mapping[str, Any]], Mapping[str, str]] = lambda snapshot: {},
        availability: Callable[[Mapping[str, Any]], Mapping[str, str]],
        language: Callable[[Mapping[str, Any]], str] = lambda snapshot: "en-IN",
    ) -> None:
        self._availability, self._language = availability, language
        self._context, self._notifier, self._barrier = context, notifier, barrier
        self._catalogue, self._enabled, self._clock = catalogue, enabled, clock
        self._knowledge, self._complete_json, self._business = knowledge, complete_json, business

    @activity.defn(name=ACTIVITY_PROACTIVE_WAKE)
    async def proactive_wake(self, request: ProactiveWakeRequest) -> ProactiveWakeOutcome:
        return await self.wake(request)

    async def wake(self, request: ProactiveWakeRequest) -> ProactiveWakeOutcome:
        """Callable directly so every check is testable without Temporal."""
        if not self._enabled():
            return ProactiveWakeOutcome(DISABLED, "PROACTIVE_ENGAGEMENT_OFF")
        if self._barrier is None:
            return ProactiveWakeOutcome(UNAVAILABLE, "STOP_BARRIER_UNAVAILABLE")
        try:
            decision = await self._barrier.decide(UUID(request.tenant_id), UUID(request.relationship_id))
        except Exception:
            logger.warning("stop barrier unavailable at proactive wake", exc_info=True)
            return ProactiveWakeOutcome(UNAVAILABLE, "STOP_BARRIER_UNAVAILABLE")
        if decision is BarrierDecision.STOPPED:
            return ProactiveWakeOutcome(HALTED, "EMERGENCY_STOP")
        if decision is not BarrierDecision.CLEAR:
            return ProactiveWakeOutcome(UNAVAILABLE, "STOP_BARRIER_UNAVAILABLE")
        served = await self._context.read(request.tenant_id, request.relationship_id)
        if not served or not isinstance(served.get("snapshot"), Mapping):
            return ProactiveWakeOutcome(UNAVAILABLE, "ENGAGEMENT_CONTEXT_UNAVAILABLE")
        snapshot: Mapping[str, Any] = served["snapshot"]
        now = self._clock()
        goals = _goals(snapshot)
        verified, _approved = skill_readiness_from_snapshot(snapshot, now)
        pending = pending_from_snapshot(snapshot, now)
        outcomes = [row for row in served.get("outcomes", ()) if isinstance(row, Mapping)]
        knowledge = self._knowledge(request.tenant_id, request.relationship_id) if self._knowledge else None
        complete = self._complete_json(request.tenant_id, request.relationship_id) if self._complete_json else None
        result = run_cycle(
            goals=goals,
            catalogue=self._catalogue,
            availability=self._availability(snapshot),
            verified=[*verified, *scoped_verified_from_snapshot(snapshot, now)],
            outcomes=outcomes,
            pending=pending,
            now=now,
            preferences=served.get("preferences") if isinstance(served.get("preferences"), Mapping) else None,
            record=[row for row in served.get("record", ()) if isinstance(row, Mapping)],
            business=self._business(snapshot),
            knowledge=knowledge,
            complete_json=complete,
            relationship_ref=request.relationship_id,
        )
        if not result.should_engage:
            return ProactiveWakeOutcome(SUPPRESSED, str(result.engagement.get("suppressed", "NO_MEANINGFUL_REASON")))
        engagement = {
            **result.engagement,
            "goalLine": _goal_line(goals, result.engagement["goalId"]),
            "language": self._language(snapshot),
        }
        if not await self._notifier.deliver(request.tenant_id, request.relationship_id, engagement):
            return ProactiveWakeOutcome(UNAVAILABLE, "ALERT_NOT_TAKEN", str(engagement["goalId"]), str(engagement["key"]))
        return ProactiveWakeOutcome(ENGAGED, str(engagement["trigger"]), str(engagement["goalId"]), str(engagement["key"]))


def _goals(snapshot: Mapping[str, Any]) -> list[dict[str, Any]]:
    from intelligence.continuity import read_continuity

    raw_kinds = snapshot.get("kinds")
    kinds: Any = raw_kinds if isinstance(raw_kinds, Mapping) else {}
    continuity = read_continuity(kinds, now=datetime.now(UTC))
    return [dict(goal) for goal in continuity.goals if goal.get("id")]


def _goal_line(goals: list[dict[str, Any]], goal_id: str) -> str:
    return str(next((goal.get("line") for goal in goals if goal.get("id") == goal_id), "") or "")


class ProactiveReviewStarter:
    """Starts `ProactiveReviewWorkflow` for a relationship on `scheduler-queue`; the relationship is the workflow id, so a repeat is a no-op."""

    def __init__(self, client_provider: Callable[[], Any], interval_seconds: int) -> None:
        self._client_provider, self._interval = client_provider, interval_seconds

    async def ensure_started(self, tenant_id: str, relationship_id: str) -> bool:
        from temporalio.exceptions import WorkflowAlreadyStartedError

        from workflows.proactive_review_workflow import ProactiveReviewInput, ProactiveReviewWorkflow, review_workflow_id

        client = self._client_provider()
        if client is None:
            return False
        try:
            await client.start_workflow(
                ProactiveReviewWorkflow.run,
                ProactiveReviewInput(tenant_id, relationship_id, self._interval),
                id=review_workflow_id(relationship_id),
                task_queue="scheduler-queue",
            )
        except WorkflowAlreadyStartedError:
            return True
        return True


__all__ = [
    "ACTIVITY_PROACTIVE_WAKE",
    "DISABLED",
    "ENGAGED",
    "HALTED",
    "SUPPRESSED",
    "UNAVAILABLE",
    "EngagementContextPort",
    "EngagementNotifier",
    "ProactiveActivities",
    "ProactiveReviewStarter",
    "ProactiveWakeOutcome",
    "ProactiveWakeRequest",
]

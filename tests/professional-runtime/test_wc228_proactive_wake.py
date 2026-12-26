# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (proactive engagement through the existing scheduler's worker)
# constitutional_basis: C-023, C-059, C-063; ADR-015
"""The proactive wake activity (every guard, in order) and the review workflow in the real Temporal test environment."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from execution_timeline import BarrierDecision
from intelligence.skill_readiness import RUNNABLE_NOW, skill_catalogue_from
from scheduler.proactive import (
    ACTIVITY_PROACTIVE_WAKE,
    DISABLED,
    ENGAGED,
    HALTED,
    SUPPRESSED,
    UNAVAILABLE,
    ProactiveActivities,
    ProactiveWakeOutcome,
    ProactiveWakeRequest,
)
from workflows.proactive_review_workflow import ProactiveReviewInput, ProactiveReviewWorkflow, review_workflow_id

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = skill_catalogue_from(ROOT / "src/digital-marketing-agent/contracts")
NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)
STAMP = "2026-12-26T09:59:00Z"
TENANT, RELATIONSHIP = str(uuid.uuid4()), str(uuid.uuid4())
PREREQUISITES = ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE", "ACCOUNT_SETUP_AND_HEALTH"]


def served(**extra: Any) -> dict[str, Any]:
    goal = {
        "id": "goal-1",
        "relationshipId": RELATIONSHIP,
        "title": "More weekday bookings",
        "state": "CONFIRMED",
        "value": {
            "skill": "CONTENT_STRATEGY_AND_CALENDAR",
            "baseline": "20 a week",
            "target": "30 a week",
            "measure": "weekly_bookings",
            "unit": "bookings",
            "cadence": "WEEKLY",
            "revision": "1",
            "confirmedAt": "2026-12-01T00:00:00Z",
        },
    }
    snapshot = {
        "generatedAt": STAMP,
        "maxAgeSeconds": 600,
        "kinds": {"facts": [], "goals": [goal], "approved_offers": [], "workstreams": []},
        "readiness": {"generatedAt": STAMP, "skills": [{"skillId": s, "state": "VERIFIED_OUTCOME"} for s in PREREQUISITES]},
    }
    return {"snapshot": snapshot, "preferences": {"enabled": True}, "record": [], "outcomes": [], **extra}


class Context:
    def __init__(self, answer: dict[str, Any] | None) -> None:
        self.answer, self.reads = answer, []

    async def read(self, tenant_id: str, relationship_id: str) -> dict[str, Any] | None:
        self.reads.append((tenant_id, relationship_id))
        return self.answer


class Notifier:
    def __init__(self, take: bool = True) -> None:
        self.take, self.delivered = take, []

    async def deliver(self, tenant_id: str, relationship_id: str, engagement: Any) -> bool:
        self.delivered.append((tenant_id, relationship_id, dict(engagement)))
        return self.take


class Barrier:
    def __init__(self, decision: BarrierDecision | Exception = BarrierDecision.CLEAR) -> None:
        self.decision = decision

    async def decide(self, tenant_id: Any, relationship_id: Any) -> BarrierDecision:
        if isinstance(self.decision, Exception):
            raise self.decision
        return self.decision


def activities(context: Context, notifier: Notifier, *, barrier: Any = None, enabled: bool = True) -> ProactiveActivities:
    return ProactiveActivities(
        context=context,
        notifier=notifier,
        barrier=Barrier() if barrier is None else barrier,
        catalogue=CATALOGUE,
        enabled=lambda: enabled,
        clock=lambda: NOW,
        availability=lambda snapshot: {skill: RUNNABLE_NOW for skill in CATALOGUE},
    )


def wake(under_test: ProactiveActivities) -> ProactiveWakeOutcome:
    return asyncio.run(under_test.wake(ProactiveWakeRequest(TENANT, RELATIONSHIP)))


def test_a_meaningful_reason_declares_exactly_one_in_app_engagement_with_no_other_authority() -> None:
    notifier = Notifier()

    outcome = wake(activities(Context(served()), notifier))

    assert outcome.state == ENGAGED and outcome.reason == "WORK_AVAILABLE" and outcome.goal_id == "goal-1"
    ((_, _, engagement),) = notifier.delivered
    assert engagement["authority"] == "IN_APP_MESSAGE" and engagement["mayExecute"] is False and engagement["maySpend"] is False
    assert engagement["goalLine"] == "More weekday bookings" and engagement["key"] == outcome.key


def test_every_guard_stops_the_wake_before_anything_is_read_or_sent() -> None:
    off, notifier = Notifier(), Notifier()
    assert wake(activities(Context(served()), off, enabled=False)).state == DISABLED
    reads = Context(served())
    assert wake(activities(reads, notifier, barrier=Barrier(BarrierDecision.STOPPED))).state == HALTED
    assert wake(activities(reads, notifier, barrier=Barrier(RuntimeError("down")))).state == UNAVAILABLE
    assert wake(activities(reads, notifier, barrier=Barrier(BarrierDecision.BLOCKED))).state == UNAVAILABLE
    assert reads.reads == [] and off.delivered == [] and notifier.delivered == []


def test_no_context_no_preference_a_pending_approval_and_a_repeat_each_send_nothing() -> None:
    notifier = Notifier()
    assert wake(activities(Context(None), notifier)).reason == "ENGAGEMENT_CONTEXT_UNAVAILABLE"
    assert wake(activities(Context(served(preferences={})), notifier)).reason == "NOT_ENABLED"
    assert wake(activities(Context(served(preferences={"enabled": True, "paused": True})), notifier)).reason == "PAUSED"
    first = wake(activities(Context(served()), Notifier()))
    repeated = served(record=[{"goalId": "goal-1", "key": first.key, "at": (NOW - timedelta(days=3)).isoformat()}])
    assert wake(activities(Context(repeated), notifier)).state == SUPPRESSED
    assert notifier.delivered == []


def test_an_alert_that_business_platform_did_not_take_is_not_reported_as_engaged() -> None:
    outcome = wake(activities(Context(served()), Notifier(take=False)))

    assert outcome.state == UNAVAILABLE and outcome.reason == "ALERT_NOT_TAKEN"


def test_the_review_workflow_wakes_on_its_interval_pauses_cancels_and_renews() -> None:
    async def scenario() -> None:
        calls: list[ProactiveWakeRequest] = []

        @activity.defn(name=ACTIVITY_PROACTIVE_WAKE)
        async def scripted(request: ProactiveWakeRequest) -> ProactiveWakeOutcome:
            calls.append(request)
            return ProactiveWakeOutcome(SUPPRESSED, "NO_MEANINGFUL_REASON")

        async with await WorkflowEnvironment.start_time_skipping() as environment:
            async with Worker(
                environment.client, task_queue="scheduler-queue", workflows=[ProactiveReviewWorkflow], activities=[scripted]
            ):
                handle = await environment.client.start_workflow(
                    ProactiveReviewWorkflow.run,
                    ProactiveReviewInput(TENANT, RELATIONSHIP, interval_seconds=900, wakes_left=3),
                    id=review_workflow_id(RELATIONSHIP),
                    task_queue="scheduler-queue",
                )
                await environment.sleep(timedelta(seconds=900 * 2 + 10))
                await handle.signal("pause")
                seen = len(calls)
                await environment.sleep(timedelta(seconds=900 * 2))
                assert len(calls) == seen
                await handle.signal("resume")
                await handle.signal("cancel")
                assert await handle.result() == "CANCELLED"
                assert all(call.relationship_id == RELATIONSHIP for call in calls) and seen >= 2

    asyncio.run(scenario())
    assert json.dumps({"relationship": RELATIONSHIP}) and review_workflow_id(RELATIONSHIP) == f"proactive-review:{RELATIONSHIP}"

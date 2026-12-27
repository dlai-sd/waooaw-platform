# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (proactive engagement through the existing scheduler)
# Constitutional basis: C-001, C-023, C-059; ADR-015, ADR-018
"""ProactiveReviewWorkflow: one long-lived workflow per relationship that wakes on an interval and runs the proactive review activity.

Deterministic by construction: only timers and `workflow.now()`; every effect is the activity. The workflow id is the relationship, so starting it twice is a
no-op. A wake does nothing by itself: the activity decides, from the platform's records and the owner's preferences, whether there is a meaningful reason to
engage. Pause and cancel are signals; the authoritative emergency stop is read inside the activity. The workflow renews itself so its history stays small.
Any change to this file while workflows sleep needs `workflow.patched` and the replay gate."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from scheduler.proactive import ACTIVITY_PROACTIVE_WAKE, ProactiveWakeOutcome, ProactiveWakeRequest

WAKE_START_TO_CLOSE = timedelta(seconds=90)
# The wake is idempotent (its in-app declaration folds by the engagement key), so a few retries are safe.
WAKE_RETRY_POLICY = RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=2), maximum_interval=timedelta(seconds=30))
WAKES_PER_RUN = 50
DEFAULT_INTERVAL_SECONDS = 6 * 3600
MINIMUM_INTERVAL_SECONDS = 900


@dataclass
class ProactiveReviewInput:
    tenant_id: str
    relationship_id: str
    interval_seconds: int = DEFAULT_INTERVAL_SECONDS
    wakes_left: int = WAKES_PER_RUN
    paused: bool = False


def review_workflow_id(relationship_id: str) -> str:
    return f"proactive-review:{relationship_id}"


@workflow.defn(name="ProactiveReviewWorkflow")
class ProactiveReviewWorkflow:
    def __init__(self) -> None:
        self._paused = False
        self._cancelled = False
        self._stopped = False
        self._last: ProactiveWakeOutcome | None = None
        self._wakes = 0

    @workflow.signal(name="pause")
    async def pause(self) -> None:
        self._paused = True

    @workflow.signal(name="resume")
    async def resume(self) -> None:
        self._paused = False

    @workflow.signal(name="cancel")
    async def cancel(self) -> None:
        self._cancelled = True

    @workflow.signal(name="stop")
    async def stop(self) -> None:
        """Emergency stop: an optimisation only; the activity reads the durable fence."""
        self._stopped = True

    @workflow.query(name="state")
    def state(self) -> dict[str, Any]:
        return {
            "paused": self._paused,
            "cancelled": self._cancelled,
            "stopped": self._stopped,
            "wakes": self._wakes,
            "last": None if self._last is None else {"state": self._last.state, "reason": self._last.reason},
        }

    @workflow.run
    async def run(self, plan: ProactiveReviewInput) -> str:
        self._paused = self._paused or plan.paused
        interval = timedelta(seconds=max(MINIMUM_INTERVAL_SECONDS, plan.interval_seconds))
        wakes_left = plan.wakes_left
        while wakes_left > 0:
            try:
                await workflow.wait_condition(lambda: self._cancelled or self._stopped, timeout=interval)
            except TimeoutError:
                pass
            if self._cancelled:
                return "CANCELLED"
            if self._stopped:
                return "STOPPED"
            wakes_left -= 1
            if self._paused:
                continue
            self._last = await workflow.execute_activity(
                ACTIVITY_PROACTIVE_WAKE,
                ProactiveWakeRequest(plan.tenant_id, plan.relationship_id),
                start_to_close_timeout=WAKE_START_TO_CLOSE,
                retry_policy=WAKE_RETRY_POLICY,
                result_type=ProactiveWakeOutcome,
            )
            self._wakes += 1
        workflow.continue_as_new(
            ProactiveReviewInput(plan.tenant_id, plan.relationship_id, plan.interval_seconds, WAKES_PER_RUN, self._paused)
        )
        return "RENEWED"


__all__ = ["ProactiveReviewInput", "ProactiveReviewWorkflow", "review_workflow_id"]

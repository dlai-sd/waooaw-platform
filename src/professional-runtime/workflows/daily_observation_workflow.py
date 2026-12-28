# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1 (WC229-R017: daily collection through the existing scheduler pattern)
# Constitutional basis: C-023, C-059; ADR-015, ADR-018
"""DailyObservationWorkflow: one long-lived workflow per relationship that wakes once a day and runs the daily observation activity.

Deterministic by construction: only timers and `workflow.now()`; every effect is the activity. The workflow id is the relationship, so starting it twice is a no-op. Pause and
cancel are signals; the authoritative emergency stop is read inside the activity. It renews itself so its history stays small. Any change to this file while workflows
sleep needs `workflow.patched` and the replay gate."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from scheduler.observation_daily import ACTIVITY_OBSERVATION_DAILY, ObservationDailyOutcome, ObservationDailyRequest

WAKE_START_TO_CLOSE = timedelta(minutes=5)
# Collecting a day is idempotent (the platform keeps one result per event id), so a few retries are safe.
WAKE_RETRY_POLICY = RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=30), maximum_interval=timedelta(minutes=5))
WAKES_PER_RUN = 30
INTERVAL_SECONDS = 24 * 3600


@dataclass
class DailyObservationInput:
    tenant_id: str
    relationship_id: str
    wakes_left: int = WAKES_PER_RUN
    paused: bool = False


def observation_workflow_id(relationship_id: str) -> str:
    return f"daily-observation:{relationship_id}"


@workflow.defn(name="DailyObservationWorkflow")
class DailyObservationWorkflow:
    def __init__(self) -> None:
        self._paused = False
        self._cancelled = False
        self._wakes = 0
        self._last: ObservationDailyOutcome | None = None

    @workflow.signal(name="pause")
    async def pause(self) -> None:
        self._paused = True

    @workflow.signal(name="resume")
    async def resume(self) -> None:
        self._paused = False

    @workflow.signal(name="cancel")
    async def cancel(self) -> None:
        self._cancelled = True

    @workflow.query(name="state")
    def state(self) -> dict[str, Any]:
        return {
            "paused": self._paused,
            "cancelled": self._cancelled,
            "wakes": self._wakes,
            "last": None if self._last is None else {"state": self._last.state, "reason": self._last.reason},
        }

    @workflow.run
    async def run(self, plan: DailyObservationInput) -> str:
        self._paused = self._paused or plan.paused
        wakes_left = plan.wakes_left
        while wakes_left > 0:
            try:
                await workflow.wait_condition(lambda: self._cancelled, timeout=timedelta(seconds=INTERVAL_SECONDS))
            except TimeoutError:
                pass
            if self._cancelled:
                return "CANCELLED"
            wakes_left -= 1
            if self._paused:
                continue
            self._last = await workflow.execute_activity(
                ACTIVITY_OBSERVATION_DAILY,
                ObservationDailyRequest(plan.tenant_id, plan.relationship_id),
                start_to_close_timeout=WAKE_START_TO_CLOSE,
                retry_policy=WAKE_RETRY_POLICY,
                result_type=ObservationDailyOutcome,
            )
            self._wakes += 1
        workflow.continue_as_new(DailyObservationInput(plan.tenant_id, plan.relationship_id, WAKES_PER_RUN, self._paused))
        return "RENEWED"


__all__ = ["DailyObservationInput", "DailyObservationWorkflow", "observation_workflow_id"]

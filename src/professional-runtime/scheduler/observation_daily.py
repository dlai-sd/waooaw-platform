# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1 (WC229-R017: supported incremental metrics are collected daily, receipts reconciled and anomalies flagged without a mandatory model call or owner message)
# Constitutional basis: C-023, C-059, C-063; ADR-015
"""The daily observation wake of one relationship: the scheduler's activity that collects the previous day's incremental metrics and records them through the platform.

It lives on the scheduler's own task queue beside the publish and proactive workflows, so it inherits the same limits, the same durable emergency-stop fence and the same
switch discipline. Every wake: its own switch on, the stop fence clear, the relationship's registered targets read, and the previous whole UTC day collected once (the collector
is idempotent and the platform records one result per event id, so a retried wake folds into the first). There is no model port and no owner-message port in this module:
collecting, recording and flagging an unusual value are deterministic acts, and a flagged anomaly is counted in the outcome, never messaged.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from temporalio import activity

from execution_timeline import BarrierDecision, StopBarrier
from observation.cadence import Collected, DailyCollector, Target

logger = logging.getLogger(__name__)

ACTIVITY_OBSERVATION_DAILY = "ObservationDaily"
COLLECTED = "COLLECTED"
SUPPRESSED = "SUPPRESSED"
HALTED = "HALTED"
UNAVAILABLE = "UNAVAILABLE"
DISABLED = "DISABLED"


@dataclass(frozen=True)
class ObservationDailyRequest:
    tenant_id: str
    relationship_id: str


@dataclass(frozen=True)
class ObservationDailyOutcome:
    state: str
    reason: str = "NONE"
    recorded: int = 0
    pending: int = 0
    anomalies: int = 0


class TargetsPort(Protocol):
    def targets(self, tenant_id: str, relationship_id: str) -> Sequence[Target]:
        """The relationship's registered incremental metrics to collect; empty when none are registered."""


class ObservationDailyActivities:
    def __init__(
        self,
        *,
        targets: TargetsPort,
        collector_for: Callable[[str], DailyCollector],
        barrier: StopBarrier | None,
        enabled: Callable[[], bool],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._targets, self._collector_for, self._barrier = targets, collector_for, barrier
        self._enabled, self._clock = enabled, clock

    @activity.defn(name=ACTIVITY_OBSERVATION_DAILY)
    async def observation_daily(self, request: ObservationDailyRequest) -> ObservationDailyOutcome:
        return await self.wake(request)

    async def wake(self, request: ObservationDailyRequest) -> ObservationDailyOutcome:
        """Callable directly so every check is testable without Temporal."""
        if not self._enabled():
            return ObservationDailyOutcome(DISABLED, "DAILY_OBSERVATION_OFF")
        if self._barrier is None:
            return ObservationDailyOutcome(UNAVAILABLE, "STOP_BARRIER_UNAVAILABLE")
        try:
            decision = await self._barrier.decide(UUID(request.tenant_id), UUID(request.relationship_id))
        except Exception:
            logger.warning("stop barrier unavailable at daily observation", exc_info=True)
            return ObservationDailyOutcome(UNAVAILABLE, "STOP_BARRIER_UNAVAILABLE")
        if decision is BarrierDecision.STOPPED:
            return ObservationDailyOutcome(HALTED, "EMERGENCY_STOP")
        if decision is not BarrierDecision.CLEAR:
            return ObservationDailyOutcome(UNAVAILABLE, "STOP_BARRIER_UNAVAILABLE")
        try:
            targets = list(self._targets.targets(request.tenant_id, request.relationship_id))
        except Exception:
            logger.warning("observation targets unavailable", exc_info=True)
            return ObservationDailyOutcome(UNAVAILABLE, "TARGETS_UNAVAILABLE")
        if not targets:
            return ObservationDailyOutcome(SUPPRESSED, "NO_TARGETS")
        day = (self._clock() - timedelta(days=1)).date()
        collected: Collected = await asyncio.to_thread(self._collector_for(request.tenant_id).collect, targets, day)
        return ObservationDailyOutcome(
            COLLECTED, "NONE", len(collected.recorded), len(collected.pending), len(collected.anomalies)
        )


class ObservationDailyStarter:
    """Starts `DailyObservationWorkflow` for a relationship on `scheduler-queue`; the relationship is the workflow id, so a repeat is a no-op."""

    def __init__(self, client_provider: Callable[[], Any]) -> None:
        self._client_provider = client_provider

    async def ensure_started(self, tenant_id: str, relationship_id: str) -> bool:
        from temporalio.exceptions import WorkflowAlreadyStartedError

        from workflows.daily_observation_workflow import DailyObservationInput, DailyObservationWorkflow, observation_workflow_id

        client = self._client_provider()
        if client is None:
            return False
        try:
            await client.start_workflow(
                DailyObservationWorkflow.run,
                DailyObservationInput(tenant_id, relationship_id),
                id=observation_workflow_id(relationship_id),
                task_queue="scheduler-queue",
            )
        except WorkflowAlreadyStartedError:
            return True
        return True


__all__ = [
    "ACTIVITY_OBSERVATION_DAILY",
    "ObservationDailyActivities",
    "ObservationDailyOutcome",
    "ObservationDailyRequest",
    "ObservationDailyStarter",
    "TargetsPort",
]

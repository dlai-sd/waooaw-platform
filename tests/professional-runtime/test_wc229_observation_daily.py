# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1 (WC229-R017)
# Constitutional basis: C-059
"""The daily observation wake: off by default, halted by the emergency stop, nothing collected without targets, the previous whole UTC day collected once, and no model or owner-message
path anywhere in it."""

import asyncio
import inspect
from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID

from execution_timeline import BarrierDecision
from observation.cadence import DailyCollector, Target
from scheduler import observation_daily
from scheduler.observation_daily import (
    COLLECTED,
    DISABLED,
    HALTED,
    SUPPRESSED,
    UNAVAILABLE,
    ObservationDailyActivities,
    ObservationDailyRequest,
)
from workflows.daily_observation_workflow import INTERVAL_SECONDS, DailyObservationWorkflow, observation_workflow_id

TENANT, REL = "a1f0c9a2-0000-4000-8000-000000000009", "b1f0c9a2-0000-4000-8000-000000000001"
TARGET = Target(REL, "google.place_public", "calls", "calls", "all callers")
NOW = datetime(2026, 12, 28, 2, 0, tzinfo=timezone.utc)


class Barrier:
    def __init__(self, decision: BarrierDecision | Exception) -> None:
        self.decision = decision

    async def decide(self, tenant: UUID, relationship: UUID) -> BarrierDecision:
        if isinstance(self.decision, Exception):
            raise self.decision
        return self.decision


class Targets:
    def __init__(self, found: list[Target]) -> None:
        self.found = found

    def targets(self, tenant_id: str, relationship_id: str) -> list[Target]:
        return self.found


class Source:
    def __init__(self) -> None:
        self.days: list[date] = []

    def read(self, target: Target, day: date) -> dict[str, Any]:
        self.days.append(day)
        return {"value": 12, "receipt": f"rcpt-{day}"}


class Ledger:
    def history(self, target: Target, days: int) -> list[float]:
        return []

    def record(self, target: Target, day: date, value: float | None, receipt: str) -> bool:
        return True


def activities(
    found: list[Target], barrier: Any, enabled: bool = True, source: Source | None = None
) -> ObservationDailyActivities:
    source = source or Source()
    return ObservationDailyActivities(
        targets=Targets(found),
        collector_for=lambda tenant: DailyCollector(source, Ledger()),
        barrier=barrier,
        enabled=lambda: enabled,
        clock=lambda: NOW,
    )


def wake(a: ObservationDailyActivities) -> Any:
    return asyncio.run(a.wake(ObservationDailyRequest(TENANT, REL)))


def test_the_wake_is_off_by_default_halted_by_the_stop_fence_and_unavailable_without_a_barrier() -> None:
    assert wake(activities([TARGET], Barrier(BarrierDecision.CLEAR), enabled=False)).state == DISABLED
    assert wake(activities([TARGET], Barrier(BarrierDecision.STOPPED))).state == HALTED
    assert wake(activities([TARGET], None)).state == UNAVAILABLE
    assert wake(activities([TARGET], Barrier(RuntimeError("down")))).state == UNAVAILABLE


def test_with_no_targets_nothing_is_collected_and_with_targets_the_previous_whole_utc_day_is_collected_once() -> None:
    assert wake(activities([], Barrier(BarrierDecision.CLEAR))).state == SUPPRESSED
    source = Source()
    outcome = wake(activities([TARGET], Barrier(BarrierDecision.CLEAR), source=source))
    assert outcome.state == COLLECTED and outcome.recorded == 1 and source.days == [date(2026, 12, 27)]


def test_there_is_no_model_or_owner_message_path_and_the_workflow_wakes_once_a_day_on_the_relationship_id() -> None:
    text = inspect.getsource(observation_daily).lower()
    assert not any(word in text for word in ("model_port", "complete_json", "notifier", "deliver(", "send_message"))
    assert INTERVAL_SECONDS == 86400 and observation_workflow_id(REL) == f"daily-observation:{REL}"
    assert hasattr(DailyObservationWorkflow, "run")


def test_the_starter_starts_one_workflow_per_relationship_and_a_repeat_or_a_missing_client_is_safe() -> None:
    from temporalio.exceptions import WorkflowAlreadyStartedError

    from scheduler.observation_daily import ObservationDailyStarter

    class Client:
        def __init__(self, error: Exception | None = None) -> None:
            self.error, self.started = error, []  # type: ignore[var-annotated]

        async def start_workflow(self, run: Any, plan: Any, *, id: str, task_queue: str) -> None:
            self.started.append((id, task_queue))
            if self.error:
                raise self.error

    client = Client()
    assert asyncio.run(ObservationDailyStarter(lambda: client).ensure_started(TENANT, REL)) is True
    assert client.started == [(f"daily-observation:{REL}", "scheduler-queue")]
    again = Client(WorkflowAlreadyStartedError("w", "r"))
    assert asyncio.run(ObservationDailyStarter(lambda: again).ensure_started(TENANT, REL)) is True
    assert asyncio.run(ObservationDailyStarter(lambda: None).ensure_started(TENANT, REL)) is False

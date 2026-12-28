# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §8, §14; dma-mesh-platform-architect-2026-12-10.md request 1, items 1.1, 1.3, 1.4 (WC216-R028, WC216-R030, WC216-R043)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md package I (the run-context remote read attached to the registry)
# Constitutional basis: C-023, C-059, C-063, ADR-015
"""Composition of the scheduler: its settings (checked at start-up), its ports and its second Worker on `scheduler-queue`. All of it is off by default."""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from temporalio.client import Client
from temporalio.worker import Worker

from activities.scheduler_dispatch import SchedulerActivities, SchedulerPorts
from execution_timeline import StopBarrier, TimelineSink
from scheduler import SCHEDULER_TASK_QUEUE
from scheduler.booking_store import (
    InMemoryScheduleBookingStore,
    PostgresScheduleBookingStore,
    ScheduleBookingStore,
)
from scheduler.gateway import (
    ITEM_FACTS_OPERATION,
    ITEM_FACTS_PURPOSE,
    ITEM_FACTS_ROUTE,
    POLICY_CHECK_OPERATION,
    POLICY_CHECK_PURPOSE,
    POLICY_CHECK_ROUTE,
    POLICY_RECHECK_OPERATION,
    POLICY_RECHECK_PURPOSE,
    POLICY_RECHECK_ROUTE,
    PUBLISH_DUE_OPERATION,
    PUBLISH_DUE_PURPOSE,
    PUBLISH_DUE_ROUTE,
    RUN_CONTEXT_OPERATION,
    RUN_CONTEXT_PURPOSE,
    RUN_CONTEXT_ROUTE,
    SLOT_PROPOSAL_OPERATION,
    SLOT_PROPOSAL_PURPOSE,
    SLOT_PROPOSAL_ROUTE,
    BusinessPlatformItemFactsGateway,
    BusinessPlatformPolicyGateway,
    BusinessPlatformPublishDueGateway,
    BusinessPlatformRunContextGateway,
    BusinessPlatformSlotProposer,
    ScopedSignedPost,
)
from scheduler.observation_daily import ObservationDailyActivities, ObservationDailyStarter
from scheduler.ports import ItemFactsPort, ProviderReconciler
from scheduler.proactive import ProactiveActivities, ProactiveReviewStarter
from scheduler.service import ScheduleProposalService, TemporalWorkflowStarter
from scheduler.settings import ScheduleSettings, load_scheduler_settings
from scheduler.stop_barrier import RunContextRegistry
from scheduler.timeline import TimelineScheduleSink
from workflows.daily_observation_workflow import DailyObservationWorkflow
from workflows.proactive_review_workflow import ProactiveReviewWorkflow
from workflows.scheduler_workflow import SchedulerWorkflow

logger = logging.getLogger(__name__)

POLICY_CHECKS_ENABLED_KEY = "DMA_POLICY_CHECKS_ENABLED"
PROACTIVE_ENABLED_KEY = "ProactiveEngagement__Enabled"
OBSERVATION_DAILY_ENABLED_KEY = "ObservationDaily__Enabled"
# Platform architect request 1, item 1.1: the scheduler's own concurrency, so it cannot starve the conversation worker.
MAX_CONCURRENT_WORKFLOW_TASKS = 20
MAX_CONCURRENT_ACTIVITIES = 10


@dataclass
class SchedulerRuntime:
    settings: ScheduleSettings
    ports: SchedulerPorts
    proposals: ScheduleProposalService
    activities: SchedulerActivities
    proactive: ProactiveActivities | None = None
    review_starter: ProactiveReviewStarter | None = None
    observation: ObservationDailyActivities | None = None
    observation_starter: ObservationDailyStarter | None = None


def policy_checks_enabled(environment: Mapping[str, str]) -> bool:
    return environment.get(POLICY_CHECKS_ENABLED_KEY, "").strip().lower() == "true"


def compose_scheduler(
    environment: Mapping[str, str],
    *,
    credentials: Path | None,
    business_platform_url: str | None,
    store: ScheduleBookingStore,
    temporal_client: Callable[[], Client | None],
    timeline_sink: TimelineSink | None = None,
    barrier: StopBarrier | None = None,
    item_facts: ItemFactsPort | None = None,
    reconciler: ProviderReconciler | None = None,
    notifier: Any = None,
    run_contexts: RunContextRegistry | None = None,
    proactive_build: Callable[[Callable[[str, str, str], ScopedSignedPost]], tuple[ProactiveActivities, ProactiveReviewStarter]]
    | None = None,
    observation_build: Callable[
        [Callable[[str, str, str], ScopedSignedPost]], tuple[ObservationDailyActivities, ObservationDailyStarter]
    ]
    | None = None,
) -> SchedulerRuntime | None:
    """None while the scheduler is off. While it is on, a missing or malformed setting raises here and start-up stops (GK-R011)."""
    settings = load_scheduler_settings(environment)
    if settings is None:
        return None
    if credentials is None or not business_platform_url:
        raise RuntimeError("the scheduler is on but the Business Platform address or the workload credentials are not configured")
    credential_path, base_url = credentials, business_platform_url

    def transport(route: str, operation: str, purpose: str) -> ScopedSignedPost:
        return ScopedSignedPost.from_credentials(base_url, credential_path, route=route, operation=operation, purpose=purpose)

    publisher = BusinessPlatformPublishDueGateway(transport(PUBLISH_DUE_ROUTE, PUBLISH_DUE_OPERATION, PUBLISH_DUE_PURPOSE))
    proposer = BusinessPlatformSlotProposer(transport(SLOT_PROPOSAL_ROUTE, SLOT_PROPOSAL_OPERATION, SLOT_PROPOSAL_PURPOSE))
    policy = BusinessPlatformPolicyGateway(
        transport(POLICY_CHECK_ROUTE, POLICY_CHECK_OPERATION, POLICY_CHECK_PURPOSE),
        transport(POLICY_RECHECK_ROUTE, POLICY_RECHECK_OPERATION, POLICY_RECHECK_PURPOSE),
    )
    # No facts port given: the calendar's own read, so a caller's digest or readiness flag is never what a slot is planned or run on.
    if item_facts is None:
        item_facts = BusinessPlatformItemFactsGateway(transport(ITEM_FACTS_ROUTE, ITEM_FACTS_OPERATION, ITEM_FACTS_PURPOSE))
    # After a restart the registry's memory is empty: it asks Business Platform for the context, so the stop barrier still asks the engine.
    if run_contexts is not None:
        run_contexts.attach_remote(
            BusinessPlatformRunContextGateway(transport(RUN_CONTEXT_ROUTE, RUN_CONTEXT_OPERATION, RUN_CONTEXT_PURPOSE))
        )
    ports = SchedulerPorts(
        store=store,
        publisher=publisher,
        barrier=barrier,
        item_facts=item_facts,
        policy=policy,
        reconciler=reconciler,
        timeline=TimelineScheduleSink(timeline_sink) if timeline_sink is not None else None,
        notifier=notifier,
    )

    def settings_for(_tenant_id: str, _relationship_id: str) -> ScheduleSettings | None:
        # Read again at every dispatch: the rollback switch is the setting itself (platform architect request 1).
        return load_scheduler_settings(environment)

    activities = SchedulerActivities(ports, settings_for, policy_enabled=lambda: policy_checks_enabled(environment))
    proposals = ScheduleProposalService(
        store, settings_for, proposer, TemporalWorkflowStarter(temporal_client), item_facts=item_facts
    )
    proactive: ProactiveActivities | None = None
    starter: ProactiveReviewStarter | None = None
    if proactive_build is not None and environment.get(PROACTIVE_ENABLED_KEY, "").strip().lower() == "true":
        # Off unless its own switch is exactly true; the scheduler switch above is already required to get here.
        proactive, starter = proactive_build(transport)
    observation: ObservationDailyActivities | None = None
    observation_starter: ObservationDailyStarter | None = None
    if observation_build is not None and environment.get(OBSERVATION_DAILY_ENABLED_KEY, "").strip().lower() == "true":
        # Off unless its own switch is exactly true; the scheduler switch above is already required to get here.
        observation, observation_starter = observation_build(transport)
    return SchedulerRuntime(settings, ports, proposals, activities, proactive, starter, observation, observation_starter)


def build_scheduler_worker(client: Client, runtime: SchedulerRuntime) -> Worker:
    """The second Worker: its own queue, its own limits. The dispatch activity's Temporal retries are off in the workflow's call policy. The proactive
    review shares the queue and the limits when it is composed; absent, the worker is exactly what it was."""
    workflows: list[Any] = [SchedulerWorkflow]
    activities: list[Any] = [runtime.activities.dispatch, runtime.activities.record]
    proactive = getattr(runtime, "proactive", None)
    if proactive is not None:
        workflows.append(ProactiveReviewWorkflow)
        activities.append(proactive.proactive_wake)
    observation = getattr(runtime, "observation", None)
    if observation is not None:
        # The daily observation shares the queue and the limits when it is composed; absent, the worker is exactly what it was.
        workflows.append(DailyObservationWorkflow)
        activities.append(observation.observation_daily)
    return Worker(
        client,
        task_queue=SCHEDULER_TASK_QUEUE,
        workflows=workflows,
        activities=activities,
        max_concurrent_workflow_tasks=MAX_CONCURRENT_WORKFLOW_TASKS,
        max_concurrent_activities=MAX_CONCURRENT_ACTIVITIES,
    )


def build_booking_store(database_url: str | None) -> ScheduleBookingStore:
    """Durable PostgreSQL when the runtime has a database URL; process memory otherwise (lost on restart, so logged)."""
    if database_url:
        from execution_state_persistence import AsyncpgSqlExecutor

        return PostgresScheduleBookingStore(AsyncpgSqlExecutor(database_url))
    logger.warning("volatile schedule bookings: no database URL is set, so bookings are lost on restart or scale-out")
    return InMemoryScheduleBookingStore()

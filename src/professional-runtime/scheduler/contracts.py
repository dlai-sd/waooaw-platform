# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §6 (states), §8 (SchedulerWorkflow, DispatchApprovedArtifact) (WC216-R028)
# Constitutional basis: C-001, C-023, C-059, ADR-015
"""The payloads of the scheduler workflow, its signals and its activities. Plain dataclasses: the workflow imports nothing else of the scheduler."""

from __future__ import annotations

from dataclasses import dataclass

# What the dispatch activity returns to the workflow.
PUBLISHED = "PUBLISHED"
MOVED = "MOVED"  # the slot no longer holds at fire time (quiet window, cap, gap or the owner's move): wait for the new one
CANCELLED = "CANCELLED"  # the run must not happen; `code` says why
HALTED = "HALTED"  # an emergency stop is recorded; a late provider success is evidence only
SLIPPED = "SLIPPED"  # the slot cannot be kept without a late publish
RETRYABLE_FAILURE = "RETRYABLE_FAILURE"  # nothing was sent and nothing was spent: the one retry of pack K section 6 applies
UNKNOWN_OUTCOME = "UNKNOWN_OUTCOME"  # the provider may have acted and could not be asked: never retried

ACTIVITY_DISPATCH = "DispatchApprovedArtifact"
ACTIVITY_RECORD = "RecordScheduleState"


@dataclass(frozen=True)
class ScheduleInput:
    """One scheduled artifact. Settings that decide behaviour are carried here so the workflow never reads the environment."""

    booking_id: str
    tenant_id: str
    relationship_id: str
    item_id: str
    item_version: int
    artifact_id: str
    artifact_digest: str
    channel: str
    scheduled_for: str
    retry_once: bool
    retry_delay_seconds: int
    latest_acceptable_at: str | None = None
    spends_money: bool = False
    policy: dict[str, str] | None = None
    schema_version: str = "1.0"


@dataclass(frozen=True)
class DispatchRequest:
    booking_id: str
    tenant_id: str
    relationship_id: str
    item_id: str
    item_version: int
    artifact_id: str
    artifact_digest: str
    channel: str
    scheduled_for: str
    attempt: int
    latest_acceptable_at: str | None = None
    spends_money: bool = False
    policy: dict[str, str] | None = None


@dataclass(frozen=True)
class DispatchOutcome:
    status: str
    code: str | None = None
    receipt_ref: str | None = None
    moved_to: str | None = None


@dataclass(frozen=True)
class ScheduleStateUpdate:
    """One recorded step of the booking: its new state, the timeline event it carries and whether the owner is told."""

    booking_id: str
    tenant_id: str
    relationship_id: str
    item_id: str
    artifact_id: str
    artifact_digest: str
    state: str
    reason: str
    attempts: int
    occurred_at: str
    event: str | None = None
    scheduled_for: str | None = None
    receipt_ref: str | None = None
    item_version: int | None = None


@dataclass(frozen=True)
class SlotMovedSignal:
    """The owner moved the slot on her calendar: the workflow follows it."""

    scheduled_for: str
    item_version: int | None = None


@dataclass(frozen=True)
class VersionChangedSignal:
    """The owner edited the item: the version this workflow was scheduled for is no longer the approved one."""

    item_version: int

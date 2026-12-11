# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §8, §9 (ports of the dispatch activity; WC216-R029, WC216-R038, WC216-R040)
# Constitutional basis: C-001, C-023, C-059, C-063
"""What the scheduler needs from outside itself, as narrow ports: Business Platform's facts and publish-due, the policy gateway, the stop fence."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

PUBLISHED = "PUBLISHED"
REFUSED = "REFUSED"


class PublishDueTransportError(Exception):
    """The publish-due call did not come back with an answer. BP may or may not have published: the outcome is unknown."""


class SlotProposalRefusedError(Exception):
    """Business Platform refused to put the slot on the calendar (for example the item is not approved). Nothing was booked."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class SlotProposer(Protocol):  # pragma: no cover
    """Business Platform's slot-proposal call: the planner's slot appears on the owner's calendar as a proposal, not publishable until confirmed."""

    async def propose_slot(
        self,
        tenant_id: str,
        relationship_id: str,
        content_id: str,
        version: int,
        platform_id: str,
        slot_date: date,
        reason: str | None,
        request_id: str,
    ) -> None: ...


@dataclass(frozen=True)
class ItemFacts:
    """What Business Platform holds about the calendar item at this moment. Read-only: the scheduler never writes the calendar."""

    item_version: int
    locked_digest: (
        str | None
    )  # the digest of the version that has both its APPROVAL and its SCOPE_CONFIRMATION; None when it has not
    channel_ready: bool
    approval_expires_at: datetime | None
    scheduled_for: datetime | None  # the slot the owner's calendar shows now; the owner may have moved it
    withdrawn: bool = False


class ItemFactsPort(Protocol):  # pragma: no cover
    async def read(self, tenant_id: str, relationship_id: str, item_id: str, channel: str) -> ItemFacts | None:
        """None means the facts could not be read; the caller does not publish on a guess."""


class VersionedItemFactsPort(ItemFactsPort, Protocol):  # pragma: no cover
    """A facts port that asks Business Platform about one exact version (WC217-R200); a port without it is read by `read`."""

    async def read_version(
        self, tenant_id: str, relationship_id: str, item_id: str, channel: str, item_version: int
    ) -> ItemFacts | None: ...


async def read_item_facts(
    port: ItemFactsPort, tenant_id: str, relationship_id: str, item_id: str, channel: str, item_version: int
) -> ItemFacts | None:
    versioned = getattr(port, "read_version", None)
    if versioned is not None:
        result: ItemFacts | None = await versioned(tenant_id, relationship_id, item_id, channel, item_version)
        return result
    return await port.read(tenant_id, relationship_id, item_id, channel)


@dataclass(frozen=True)
class PublishDueResult:
    state: str  # PUBLISHED or REFUSED
    code: str | None = None
    receipt_ref: str | None = None


class PublishDueGateway(Protocol):  # pragma: no cover
    async def publish_due(
        self, tenant_id: str, relationship_id: str, item_id: str, version: int, request_id: str
    ) -> PublishDueResult:
        """Raises PublishDueTransportError when no answer came back."""


@dataclass(frozen=True)
class ProviderState:
    published: bool
    receipt_ref: str | None = None


class ProviderReconciler(Protocol):  # pragma: no cover
    async def provider_state(self, tenant_id: str, relationship_id: str, item_id: str, version: int) -> ProviderState | None:
        """What the provider itself says; None when it cannot be asked or does not know."""


class PolicyGateway(Protocol):  # pragma: no cover
    """The only way the scheduler and the policy tool reach Business Platform's policy service (signed workload calls)."""

    async def check(self, body: Mapping[str, object]) -> Mapping[str, object]: ...

    async def recheck(self, body: Mapping[str, object]) -> Mapping[str, object]: ...


@dataclass(frozen=True)
class ScheduleEvent:
    """One timeline event of the schedule (pack K K6): moved, slipped, halted, cancelled, completed or unknown outcome."""

    kind: str  # schedule.moved, execution.slipped, execution.halted, execution.cancelled, execution.completed, execution.unknown_outcome
    booking_id: str
    tenant_id: str
    relationship_id: str
    item_id: str
    artifact_id: str
    artifact_digest: str
    reason: str
    occurred_at: datetime
    receipt_ref: str | None = None
    scheduled_for: datetime | None = None


class ScheduleTimeline(Protocol):  # pragma: no cover
    async def record(self, event: ScheduleEvent) -> None: ...

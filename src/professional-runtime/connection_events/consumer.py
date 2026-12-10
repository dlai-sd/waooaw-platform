"""ConnectionEventConsumer: applies each connection event once, stops queued work for a lost connection, tells the owner."""

# Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H5, H6 (GH-R005, GH-R007, GH-R008)
# Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §6 (GN-R011, CONNECTION_ACTION)
# Constitutional basis: C-023, C-059, C-063
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from connection_events.events import (
    NEEDS_REPAIR,
    REVOKED,
    SCOPE_UPGRADE_NEEDED,
    ConnectionEvent,
    parse_event,
)

CONNECTION_ACTION = "CONNECTION_ACTION"
UPGRADE = "UPGRADE"
REPAIR = "REPAIR"


class AppliedEvents(Protocol):
    """Remembers which event ids were applied. `claim` is True only the first time an id is seen."""

    def claim(self, event_id: str) -> bool: ...

    def release(self, event_id: str) -> None: ...


class QueuedExecutions(Protocol):
    """Group K's queue as this consumer needs it: cancel what is queued for one provider and say how many were cancelled."""

    def cancel_for_provider(self, tenant_id: str, relationship_id: str, connector: str, reason_code: str) -> int: ...


class Timeline(Protocol):
    def append(self, tenant_id: str, relationship_id: str, kind: str, text: str, key: str) -> None: ...


class OwnerDeclarer(Protocol):
    """Pack N's declaration (`AGENT_DECLARED`); the platform classifies it and chooses the channels, never this consumer."""

    def declare(self, declaration: Mapping[str, Any]) -> None: ...


class InMemoryAppliedEvents:
    def __init__(self) -> None:
        self._seen: set[str] = set()

    def claim(self, event_id: str) -> bool:
        if event_id in self._seen:
            return False
        self._seen.add(event_id)
        return True

    def release(self, event_id: str) -> None:
        self._seen.discard(event_id)


@dataclass(frozen=True)
class ApplyResult:
    applied: bool
    cancelled: int = 0
    declared: int = 0


def _name(connector: str) -> str:
    return connector.replace("_", " ").title()


def connection_action_declaration(event: ConnectionEvent, relationship_id: str, action: str) -> dict[str, Any]:
    """The one plain prompt that opens the provider's own allow screen (H6). Ids and scope names only, never a credential."""
    return {
        "schemaVersion": "1.0.0",
        "tenantId": event.tenant_id,
        "relationshipId": relationship_id,
        "source": "AGENT_DECLARED",
        "signal": CONNECTION_ACTION,
        "severity": "HIGH",
        "period": event.occurred_at[:10],
        "category": "CONNECTION",
        "destinationSurface": "ALERTS",
        "destinationSubjectId": event.connection_id,
        "context": {
            "action": action,
            "connector": event.connector,
            "reasonCode": event.reason_code,
            "scopes": list(event.scopes_now),
        },
    }


class ConnectionEventConsumer:
    """`relationships` lists a tenant's live relationships; it is asked only for an event that names no relationship."""

    def __init__(
        self,
        applied: AppliedEvents,
        executions: QueuedExecutions,
        timeline: Timeline,
        declarer: OwnerDeclarer,
        relationships: Callable[[str], Sequence[str]],
    ) -> None:
        self._applied = applied
        self._executions = executions
        self._timeline = timeline
        self._declarer = declarer
        self._relationships = relationships

    def apply(self, payload: Mapping[str, Any] | ConnectionEvent) -> ApplyResult:
        """Apply one delivered event. A duplicate event id is ignored; a failure releases the id so the redelivery is applied."""
        event = payload if isinstance(payload, ConnectionEvent) else parse_event(payload)
        if not self._applied.claim(event.event_id):
            return ApplyResult(applied=False)
        try:
            return self._effects(event)
        except Exception:
            self._applied.release(event.event_id)
            raise

    def _effects(self, event: ConnectionEvent) -> ApplyResult:
        if event.change not in (REVOKED, NEEDS_REPAIR, SCOPE_UPGRADE_NEEDED):
            return ApplyResult(applied=True)
        targets = [event.relationship_id] if event.relationship_id else list(self._relationships(event.tenant_id))
        cancelled = declared = 0
        for relationship_id in targets:
            if event.change == SCOPE_UPGRADE_NEEDED:
                # What already works keeps working: nothing is cancelled and the owner is asked, never silently changed.
                self._declarer.declare(connection_action_declaration(event, relationship_id, UPGRADE))
                declared += 1
                continue
            cancelled += self._executions.cancel_for_provider(
                event.tenant_id, relationship_id, event.connector, event.reason_code
            )
            name = _name(event.connector)
            if event.change == REVOKED:
                text = f"{name} was disconnected. Queued posts for it were cancelled and nothing more will be sent to it."
                kind = "connection.revoked"
            else:
                text = f"{name} needs to be reconnected. Queued posts for it were cancelled and the approved ones are waiting."
                kind = "connection.needs_repair"
                self._declarer.declare(connection_action_declaration(event, relationship_id, REPAIR))
                declared += 1
            self._timeline.append(event.tenant_id, relationship_id, kind, text, event.event_id)
        return ApplyResult(applied=True, cancelled=cancelled, declared=declared)

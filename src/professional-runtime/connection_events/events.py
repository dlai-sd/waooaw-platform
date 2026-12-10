"""The `connection.changed` event as Professional Runtime receives it from the Business Platform outbox."""

# Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §5.2 (GH-R005)
# Constitutional basis: C-023, C-059, C-063
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

SCHEMA_VERSION = "1.0.0"
EVENT_TYPE = "connection.changed"
GRANTED = "GRANTED"
SCOPE_UPGRADE_NEEDED = "SCOPE_UPGRADE_NEEDED"
NEEDS_REPAIR = "NEEDS_REPAIR"
REVOKED = "REVOKED"
CHANGES = (GRANTED, SCOPE_UPGRADE_NEEDED, NEEDS_REPAIR, REVOKED)
REASON_CODES = (
    "OWNER_REVOKED",
    "PROVIDER_REVOKED",
    "TOKEN_EXPIRED",
    "PROVIDER_REFUSED",
    "SCOPE_REDUCED",
    "GRANTED",
    "SCOPE_GRANTED",
)
_REQUIRED = frozenset(
    {
        "schemaVersion",
        "eventId",
        "eventType",
        "tenantId",
        "connectionId",
        "connector",
        "change",
        "scopesNow",
        "occurredAt",
        "reasonCode",
    }
)
_ALLOWED = _REQUIRED | {"relationshipId"}
_CONNECTOR = re.compile(r"[a-z][a-z0-9_]{1,39}")
_SCOPE = re.compile(r"[A-Za-z0-9_.:/-]{1,100}")


class ConnectionEventError(ValueError):
    """The event is not a well-formed `connection.changed` event; it is refused and never applied."""


@dataclass(frozen=True)
class ConnectionEvent:
    """Ids, a closed change and reason, and scope names. A connection belongs to the tenant, so the relationship is optional."""

    event_id: str
    tenant_id: str
    relationship_id: str | None
    connection_id: str
    connector: str
    change: str
    scopes_now: tuple[str, ...]
    occurred_at: str
    reason_code: str


def _uuid(payload: Mapping[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str):
        raise ConnectionEventError(f"{key} must be a UUID")
    try:
        return str(UUID(value))
    except ValueError as error:
        raise ConnectionEventError(f"{key} must be a UUID") from error


def parse_event(payload: Mapping[str, Any]) -> ConnectionEvent:
    """Validate one delivered event strictly: unknown fields, an open change or reason, or a malformed id is refused."""
    keys = set(payload)
    if not _REQUIRED <= keys or keys - _ALLOWED:
        raise ConnectionEventError("the event fields are closed: " + ", ".join(sorted(_ALLOWED)))
    if payload["schemaVersion"] != SCHEMA_VERSION or payload["eventType"] != EVENT_TYPE:
        raise ConnectionEventError("the event is not a connection.changed 1.0.0 event")
    connector, change, reason = payload["connector"], payload["change"], payload["reasonCode"]
    if not isinstance(connector, str) or _CONNECTOR.fullmatch(connector) is None:
        raise ConnectionEventError("connector must be a provider id")
    if change not in CHANGES:
        raise ConnectionEventError("change must be one of " + ", ".join(CHANGES))
    if reason not in REASON_CODES:
        raise ConnectionEventError("reasonCode must be one of " + ", ".join(REASON_CODES))
    scopes = payload["scopesNow"]
    if not isinstance(scopes, list) or not all(isinstance(item, str) and _SCOPE.fullmatch(item) for item in scopes):
        raise ConnectionEventError("scopesNow must be a list of scope names")
    occurred = payload["occurredAt"]
    try:
        if not isinstance(occurred, str):
            raise ValueError
        datetime.fromisoformat(occurred.replace("Z", "+00:00"))
    except ValueError as error:
        raise ConnectionEventError("occurredAt must be a timestamp") from error
    relationship = payload.get("relationshipId")
    return ConnectionEvent(
        event_id=_uuid(payload, "eventId"),
        tenant_id=_uuid(payload, "tenantId"),
        relationship_id=None if relationship is None else _uuid(payload, "relationshipId"),
        connection_id=_uuid(payload, "connectionId"),
        connector=connector,
        change=change,
        scopes_now=tuple(scopes),
        occurred_at=occurred,
        reason_code=reason,
    )

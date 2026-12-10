"""ScopeReadiness: whether a connected channel can serve an operation, decided from data and never by a model."""

# Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H3, §6 (GH-R006, GH-R026)
# Constitutional basis: C-023, C-059, C-063
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

READY = "READY"
NEEDS_CONNECTION = "NEEDS_CONNECTION"
SCOPE_UPGRADE_NEEDED = "SCOPE_UPGRADE_NEEDED"
NEEDS_REPAIR = "NEEDS_REPAIR"
RESULTS = (READY, NEEDS_CONNECTION, SCOPE_UPGRADE_NEEDED, NEEDS_REPAIR)
_OK = "OK"
_DEGRADED = "DEGRADED"
_REVOKED = "REVOKED"
# When a channel has several connections the most useful result wins: ready, then fixable by an upgrade, then needing repair.
_PRECEDENCE = {READY: 0, SCOPE_UPGRADE_NEEDED: 1, NEEDS_REPAIR: 2}


@dataclass(frozen=True)
class Readiness:
    status: str
    missing_scopes: tuple[str, ...] = ()
    connection_id: str | None = None


def channel_matches(channel: str, connector: str) -> bool:
    """A manifest channel (`instagram`) matches a connector by name or last word (`META_INSTAGRAM`); every family is data."""
    wanted, actual = channel.lower(), connector.lower()
    return actual == wanted or actual.endswith("_" + wanted)


def _names(value: Any) -> tuple[str, ...]:
    return tuple(item for item in value if isinstance(item, str)) if isinstance(value, list | tuple) else ()


def _judge(connection: Mapping[str, Any], needed: tuple[str, ...], for_publish: bool) -> Readiness:
    identifier = connection.get("connectionId")
    connection_id = identifier if isinstance(identifier, str) else None
    health = connection.get("health")
    if health not in (_OK, _DEGRADED):
        return Readiness(NEEDS_REPAIR, (), connection_id)
    granted = set(_names(connection.get("scopes")))
    missing = tuple(scope for scope in needed if scope not in granted)
    if missing:
        return Readiness(SCOPE_UPGRADE_NEEDED, missing, connection_id)
    # Publishing needs a verified connection; reading can go on with one that is overdue for verification.
    if for_publish and health != _OK:
        return Readiness(NEEDS_REPAIR, (), connection_id)
    return Readiness(READY, (), connection_id)


def scope_readiness(
    channel: str,
    scope_map: Mapping[str, Any],
    connections: Sequence[Mapping[str, Any]],
    *,
    for_publish: bool = False,
) -> Readiness:
    """`scope_map` is the manifest entry of one channel (`required`, `forPublish`); `connections` are the relationship's facts.

    Pure: no I/O, no model, no provider-specific branch. Publishing is never READY without the `forPublish` scopes; a channel that
    declares none cannot be proved ready for publishing and answers SCOPE_UPGRADE_NEEDED.
    """
    required = _names(scope_map.get("required"))
    publish = _names(scope_map.get("forPublish")) if for_publish else ()
    if for_publish and not publish:
        return Readiness(SCOPE_UPGRADE_NEEDED)
    needed = required + tuple(scope for scope in publish if scope not in required)
    candidates = [
        connection
        for connection in connections
        if isinstance(connection.get("connector"), str)
        and channel_matches(channel, connection["connector"])
        and connection.get("health") != _REVOKED
        and connection.get("status") != _REVOKED
    ]
    if not candidates:
        return Readiness(NEEDS_CONNECTION)
    judged = (_judge(connection, needed, for_publish) for connection in candidates)
    return min(judged, key=lambda result: _PRECEDENCE[result.status])


def invocation_connections(connections: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """The facts an invocation is given: a revoked connection is absent, so the agent answers from public data for that channel."""
    return [
        connection for connection in connections if connection.get("health") != _REVOKED and connection.get("status") != _REVOKED
    ]

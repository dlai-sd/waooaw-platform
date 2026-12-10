"""WC213 pack H, Professional Runtime: connection events, scope readiness and the revoke, repair and upgrade loop."""

# Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R013, WC213-R018, WC213-R019, WC213-R020, WC213-R021, WC213-R058
# Constitutional basis: C-023, C-059, C-063
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from connection_events import readiness as readiness_module
from connection_events.consumer import (
    CONNECTION_ACTION,
    ConnectionEventConsumer,
    InMemoryAppliedEvents,
)
from connection_events.events import ConnectionEventError, parse_event
from connection_events.readiness import (
    NEEDS_CONNECTION,
    NEEDS_REPAIR,
    READY,
    RESULTS,
    SCOPE_UPGRADE_NEEDED,
    invocation_connections,
    scope_readiness,
)

TENANT, RELATIONSHIP, OTHER_RELATIONSHIP, CONNECTION = (str(uuid4()) for _ in range(4))


def event(change: str = "REVOKED", reason: str = "OWNER_REVOKED", **fields: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schemaVersion": "1.0.0",
        "eventId": str(uuid4()),
        "eventType": "connection.changed",
        "tenantId": TENANT,
        "relationshipId": RELATIONSHIP,
        "connectionId": CONNECTION,
        "connector": "meta",
        "change": change,
        "scopesNow": [] if change == "REVOKED" else ["pages_show_list"],
        "occurredAt": "2026-12-10T03:00:00Z",
        "reasonCode": reason,
    }
    payload.update(fields)
    return payload


class Queue:
    """Group K's queue as a fake: queued executions per relationship, each for one provider."""

    def __init__(self, **queued: list[str]) -> None:
        self.items = {RELATIONSHIP: list(queued.get("mine", [])), OTHER_RELATIONSHIP: list(queued.get("other", []))}
        self.calls: list[tuple[str, str, str, str]] = []

    def cancel_for_provider(self, tenant_id: str, relationship_id: str, connector: str, reason_code: str) -> int:
        self.calls.append((tenant_id, relationship_id, connector, reason_code))
        before = self.items.get(relationship_id, [])
        self.items[relationship_id] = [provider for provider in before if provider != connector]
        return len(before) - len(self.items[relationship_id])


class Timeline:
    def __init__(self) -> None:
        self.entries: list[tuple[str, str, str, str]] = []

    def append(self, tenant_id: str, relationship_id: str, kind: str, text: str, key: str) -> None:
        self.entries.append((relationship_id, kind, text, key))


class Declarer:
    def __init__(self) -> None:
        self.declarations: list[dict[str, Any]] = []

    def declare(self, declaration: Any) -> None:
        self.declarations.append(dict(declaration))


def consumer(queue: Queue, timeline: Timeline, declarer: Declarer, applied: Any = None) -> ConnectionEventConsumer:
    return ConnectionEventConsumer(
        applied or InMemoryAppliedEvents(), queue, timeline, declarer, lambda tenant: [RELATIONSHIP, OTHER_RELATIONSHIP]
    )


def test_a_duplicate_event_id_is_applied_once_and_queued_work_for_that_provider_is_cancelled() -> None:
    """GH-R005 (WC213-R018)."""
    queue, timeline, declarer = Queue(mine=["meta", "meta", "youtube"]), Timeline(), Declarer()
    sut = consumer(queue, timeline, declarer)
    delivered = event("REVOKED")

    first = sut.apply(delivered)
    again = sut.apply(dict(delivered))

    assert first.applied and first.cancelled == 2
    assert not again.applied and again.cancelled == 0
    assert queue.items[RELATIONSHIP] == ["youtube"]
    assert len(queue.calls) == 1 and len(timeline.entries) == 1
    assert declarer.declarations == []
    assert "disconnected" in timeline.entries[0][2] and timeline.entries[0][3] == delivered["eventId"]


def test_a_failed_application_releases_the_event_so_the_redelivery_is_applied() -> None:
    """At-least-once delivery: an event that failed half way is applied by its redelivery (WC213-R018)."""

    class Flaky(Queue):
        failures = 1

        def cancel_for_provider(self, tenant_id: str, relationship_id: str, connector: str, reason_code: str) -> int:
            if self.failures:
                self.failures -= 1
                raise RuntimeError("queue unavailable")
            return super().cancel_for_provider(tenant_id, relationship_id, connector, reason_code)

    queue, timeline = Flaky(mine=["meta"]), Timeline()
    sut = consumer(queue, timeline, Declarer())
    delivered = event("REVOKED")

    with pytest.raises(RuntimeError):
        sut.apply(delivered)
    assert timeline.entries == []
    result = sut.apply(delivered)

    assert result.applied and result.cancelled == 1 and len(timeline.entries) == 1


def test_an_event_without_a_relationship_applies_to_every_live_relationship_of_the_tenant() -> None:
    queue, timeline, declarer = Queue(mine=["meta"], other=["meta"]), Timeline(), Declarer()
    delivered = event("NEEDS_REPAIR", "PROVIDER_REFUSED")
    del delivered["relationshipId"]

    result = consumer(queue, timeline, declarer).apply(delivered)

    assert result.cancelled == 2 and result.declared == 2
    assert {entry[0] for entry in timeline.entries} == {RELATIONSHIP, OTHER_RELATIONSHIP}
    assert {declaration["relationshipId"] for declaration in declarer.declarations} == {RELATIONSHIP, OTHER_RELATIONSHIP}


def test_a_scope_upgrade_produces_one_prompt_and_the_existing_capability_keeps_working() -> None:
    """GH-R007, level 3 case 10 (WC213-R020): never silent, one prompt, nothing cancelled."""
    queue, timeline, declarer = Queue(mine=["meta"]), Timeline(), Declarer()
    sut = consumer(queue, timeline, declarer)
    delivered = event("SCOPE_UPGRADE_NEEDED", "SCOPE_REDUCED")

    sut.apply(delivered)
    sut.apply(dict(delivered))

    assert len(declarer.declarations) == 1
    declaration = declarer.declarations[0]
    assert declaration["signal"] == CONNECTION_ACTION and declaration["context"]["action"] == "UPGRADE"
    assert queue.items[RELATIONSHIP] == ["meta"] and queue.calls == [] and timeline.entries == []
    # What the connection already allows is still ready; only the new scope is asked for.
    scope_map = {"required": ["pages_show_list"], "forPublish": ["instagram_content_publish"]}
    connections = [{"connector": "META_INSTAGRAM", "health": "OK", "scopes": ["pages_show_list"]}]
    assert scope_readiness("instagram", scope_map, connections).status == READY
    publish = scope_readiness("instagram", scope_map, connections, for_publish=True)
    assert publish.status == SCOPE_UPGRADE_NEEDED and publish.missing_scopes == ("instagram_content_publish",)


def test_connection_action_is_declared_once_for_a_repair_and_carries_no_credential() -> None:
    """GN-R011, the CONNECTION_ACTION half (WC213-R058)."""
    queue, timeline, declarer = Queue(mine=["meta"]), Timeline(), Declarer()
    sut = consumer(queue, timeline, declarer)
    delivered = event("NEEDS_REPAIR", "PROVIDER_REFUSED")

    sut.apply(delivered)
    sut.apply(dict(delivered))

    assert len(declarer.declarations) == 1
    declaration = declarer.declarations[0]
    assert declaration["source"] == "AGENT_DECLARED" and declaration["signal"] == CONNECTION_ACTION
    assert declaration["destinationSubjectId"] == CONNECTION and declaration["context"]["action"] == "REPAIR"
    assert set(declaration) == {
        "schemaVersion",
        "tenantId",
        "relationshipId",
        "source",
        "signal",
        "severity",
        "period",
        "category",
        "destinationSurface",
        "destinationSubjectId",
        "context",
    }
    assert not re.search(r"token|secret|password|bearer|vault", json.dumps(declaration), re.IGNORECASE)
    assert queue.items[RELATIONSHIP] == [] and "reconnected" in timeline.entries[0][2]


def test_after_a_revoke_the_channel_is_absent_and_no_queued_post_for_it_remains() -> None:
    """GH-R008, level 3 case 9 (WC213-R021), the Professional Runtime half."""
    queue, timeline = Queue(mine=["meta", "meta", "youtube"]), Timeline()
    facts = [
        {"connector": "META_INSTAGRAM", "status": "CONNECTED", "health": "OK", "scopes": ["instagram_basic"]},
        {"connector": "YOUTUBE", "status": "CONNECTED", "health": "OK", "scopes": ["youtube.readonly"]},
    ]
    scope_map = {"required": ["instagram_basic"]}
    assert scope_readiness("instagram", scope_map, facts).status == READY

    consumer(queue, timeline, Declarer()).apply(event("REVOKED"))
    after_revoke = [dict(facts[0], status="REVOKED", health="REVOKED"), facts[1]]

    assert queue.items[RELATIONSHIP] == ["youtube"]
    assert [fact["connector"] for fact in invocation_connections(after_revoke)] == ["YOUTUBE"]
    assert scope_readiness("instagram", scope_map, after_revoke).status == NEEDS_CONNECTION


@pytest.mark.parametrize(
    ("change", "reason", "fields"),
    [
        ("REVOKED", "OWNER_REVOKED", {"extra": "x"}),
        ("REVOKED", "OWNER_REVOKED", {"accessToken": "x"}),
        ("DELETED", "OWNER_REVOKED", {}),
        ("REVOKED", "BECAUSE", {}),
        ("REVOKED", "OWNER_REVOKED", {"eventId": "not-a-uuid"}),
        ("REVOKED", "OWNER_REVOKED", {"connector": "Meta Page"}),
        ("REVOKED", "OWNER_REVOKED", {"scopesNow": ["a b"]}),
        ("REVOKED", "OWNER_REVOKED", {"occurredAt": "yesterday"}),
        ("REVOKED", "OWNER_REVOKED", {"schemaVersion": "2.0.0"}),
    ],
)
def test_a_malformed_or_open_event_is_refused_and_never_applied(change: str, reason: str, fields: dict[str, Any]) -> None:
    queue = Queue(mine=["meta"])
    with pytest.raises(ConnectionEventError):
        consumer(queue, Timeline(), Declarer()).apply(event(change, reason, **fields))
    assert queue.calls == []


def test_a_valid_event_parses_to_closed_values() -> None:
    parsed = parse_event(event("GRANTED", "SCOPE_GRANTED"))
    assert (parsed.change, parsed.reason_code) == ("GRANTED", "SCOPE_GRANTED")
    assert (parsed.connector, parsed.relationship_id) == ("meta", RELATIONSHIP)
    assert consumer(Queue(), Timeline(), Declarer()).apply(parsed).cancelled == 0


FAMILIES = {
    # The same machinery serves every family: a Meta row and a Google row are data (WC213-R013), with no live token.
    "META": ("instagram", "META_INSTAGRAM", ["instagram_basic"], ["instagram_content_publish"]),
    "GOOGLE": ("google_business_profile", "GOOGLE_BUSINESS_PROFILE", ["business.read"], ["business.manage"]),
}


def fixture_matrix(family: str) -> list[tuple[list[dict[str, Any]], bool, str]]:
    _channel, connector, required, publish = FAMILIES[family]

    def connection(health: str = "OK", scopes: list[str] | None = None, name: str = connector) -> dict[str, Any]:
        return {"connectionId": str(uuid4()), "connector": name, "status": "CONNECTED", "health": health, "scopes": scopes}

    both = required + publish
    return [
        ([], False, NEEDS_CONNECTION),
        ([connection(scopes=required, name="UNRELATED_CHANNEL")], False, NEEDS_CONNECTION),
        ([connection(health="REVOKED", scopes=both)], False, NEEDS_CONNECTION),
        ([connection(scopes=required)], False, READY),
        ([connection(health="DEGRADED", scopes=required)], False, READY),
        ([connection(scopes=[])], False, SCOPE_UPGRADE_NEEDED),
        ([connection(scopes=required)], True, SCOPE_UPGRADE_NEEDED),
        ([connection(scopes=both)], True, READY),
        ([connection(health="DEGRADED", scopes=both)], True, NEEDS_REPAIR),
        ([connection(health="NEEDS_REPAIR", scopes=both)], False, NEEDS_REPAIR),
        ([connection(health="NEEDS_REPAIR", scopes=both), connection(scopes=both)], True, READY),
        ([connection(health="NEEDS_REPAIR", scopes=both), connection(scopes=required)], True, SCOPE_UPGRADE_NEEDED),
    ]


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_scope_readiness_returns_the_four_results_for_the_fixture_matrix_of_every_family(family: str) -> None:
    """GH-R006 (WC213-R019) and, with the GOOGLE rows, GH-R026 (WC213-R013): the same pure function, no provider branch."""
    channel, _, required, publish = FAMILIES[family]
    scope_map = {"required": required, "forPublish": publish}
    seen: set[str] = set()

    for connections, for_publish, expected in fixture_matrix(family):
        result = scope_readiness(channel, scope_map, connections, for_publish=for_publish)
        assert result.status == expected, (connections, for_publish)
        seen.add(result.status)
        if for_publish and result.status == READY:
            granted = {scope for connection in connections for scope in connection["scopes"] or []}
            assert set(publish) <= granted
    assert seen == set(RESULTS)


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_publishing_is_never_ready_without_for_publish_scopes(family: str) -> None:
    channel, connector, required, publish = FAMILIES[family]
    facts = [{"connector": connector, "health": "OK", "scopes": required + publish}]

    assert scope_readiness(channel, {"required": required}, facts, for_publish=True).status != READY
    assert scope_readiness(channel, {"required": required, "forPublish": []}, facts, for_publish=True).status != READY
    assert scope_readiness(channel, {"required": required, "forPublish": publish}, facts, for_publish=True).status == READY


def test_the_readiness_comparison_has_no_provider_specific_code_path() -> None:
    source = (Path(readiness_module.__file__)).read_text(encoding="utf-8").lower()
    for family in ("google", "meta", "facebook", "instagram", "youtube", "linkedin"):
        assert family not in source.replace("`instagram`", "").replace("`meta_instagram`", ""), family

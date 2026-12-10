# Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R058
# Constitutional basis: C-023, C-049, C-059, C-063, ADR-046
"""EXECUTION_SLIPPED and CONNECTION_ACTION declarations: sent once each, with no class and no channel."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from owner_notifications import (
    AlertDeclarationError,
    BusinessPlatformCallError,
    NotificationDeclarer,
    OwnerNotificationClient,
    alert_transport,
)

TENANT = uuid4()
RELATIONSHIP = uuid4()


class FakeBusinessPlatform:
    """A fake BP client: records what was declared and answers as the policy would."""

    def __init__(self, *, fail_first: bool = False, refuse_with: str | None = None) -> None:
        self.posts: list[tuple[dict[str, Any], str]] = []
        self._fail_first = fail_first
        self._refuse_with = refuse_with

    async def post(self, payload: dict[str, Any], key: str) -> dict[str, Any]:
        self.posts.append((payload, key))
        if self._refuse_with is not None:
            raise BusinessPlatformCallError(self._refuse_with)
        if self._fail_first and len(self.posts) == 1:
            raise BusinessPlatformCallError("business_platform_unreachable")
        known = any(
            earlier[0]["signal"] == payload["signal"] and earlier[0]["period"] == payload["period"] for earlier in self.posts[:-1]
        )
        alert_class = "AT_RISK" if payload["signal"] == "EXECUTION_SLIPPED" else "ACTION_REQUIRED"
        return {
            "alertId": str(uuid4()),
            "class": alert_class,
            "channels": ["portal"],
            "whatsappDecision": "PORTAL_ONLY_GATE_CLOSED",
            "deduplicated": known,
        }


async def test_a_slip_is_declared_once_per_artifact_with_the_signal_and_no_class_or_channel() -> None:
    bp = FakeBusinessPlatform()
    declarer = NotificationDeclarer(OwnerNotificationClient(bp))
    artifact = uuid4()

    first = await declarer.execution_slipped(
        tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=artifact, title="Spring offer post"
    )
    second = await declarer.execution_slipped(tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=artifact)

    assert first is not None
    assert first.alert_class == "AT_RISK"
    assert second is None
    assert len(bp.posts) == 1
    payload, _ = bp.posts[0]
    assert payload["source"] == "AGENT_DECLARED"
    assert payload["signal"] == "EXECUTION_SLIPPED"
    assert payload["severity"] == "MEDIUM"
    assert payload["category"] == "EXECUTION"
    assert payload["period"] == str(artifact)
    assert payload["context"] == {"title": "Spring offer post"}
    forbidden = {"class", "alertClass", "channel", "channels", "whatsappDecision"}
    assert forbidden.isdisjoint(payload)


async def test_a_connection_action_is_declared_once_per_connection() -> None:
    bp = FakeBusinessPlatform()
    declarer = NotificationDeclarer(OwnerNotificationClient(bp))
    connection, other = uuid4(), uuid4()

    first = await declarer.connection_action(tenant_id=TENANT, relationship_id=RELATIONSHIP, connection_id=connection)
    repeat = await declarer.connection_action(tenant_id=TENANT, relationship_id=RELATIONSHIP, connection_id=connection)
    another = await declarer.connection_action(tenant_id=TENANT, relationship_id=RELATIONSHIP, connection_id=other)

    assert first is not None and another is not None
    assert repeat is None
    assert [post[0]["period"] for post in bp.posts] == [str(connection), str(other)]
    assert {post[0]["signal"] for post in bp.posts} == {"CONNECTION_ACTION"}
    assert {post[0]["severity"] for post in bp.posts} == {"HIGH"}


async def test_a_slip_and_a_connection_event_are_each_declared_once() -> None:
    bp = FakeBusinessPlatform()
    declarer = NotificationDeclarer(OwnerNotificationClient(bp))
    artifact, connection = uuid4(), uuid4()

    for _ in range(3):
        await declarer.execution_slipped(tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=artifact)
        await declarer.connection_action(tenant_id=TENANT, relationship_id=RELATIONSHIP, connection_id=connection)

    assert sorted(post[0]["signal"] for post in bp.posts) == ["CONNECTION_ACTION", "EXECUTION_SLIPPED"]


async def test_a_declaration_business_platform_could_not_take_is_tried_again() -> None:
    bp = FakeBusinessPlatform(fail_first=True)
    declarer = NotificationDeclarer(OwnerNotificationClient(bp))
    artifact = uuid4()

    assert await declarer.execution_slipped(tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=artifact) is None
    retried = await declarer.execution_slipped(tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=artifact)

    assert retried is not None
    assert len(bp.posts) == 2
    assert bp.posts[0][1] == bp.posts[1][1]  # the retry carries the same idempotency key


async def test_a_refusal_from_business_platform_is_not_remembered_as_declared() -> None:
    bp = FakeBusinessPlatform(refuse_with="ALERT_DECLARATIONS_DISABLED")
    declarer = NotificationDeclarer(OwnerNotificationClient(bp))

    result = await declarer.connection_action(tenant_id=TENANT, relationship_id=RELATIONSHIP, connection_id=uuid4())

    assert result is None


async def test_an_unknown_signal_or_severity_is_refused_before_any_call() -> None:
    bp = FakeBusinessPlatform()
    client = OwnerNotificationClient(bp)

    with pytest.raises(AlertDeclarationError) as unknown:
        await client.declare(tenant_id=TENANT, relationship_id=RELATIONSHIP, signal="MADE_UP", severity="HIGH", period="p")
    with pytest.raises(AlertDeclarationError) as severity:
        await client.declare(tenant_id=TENANT, relationship_id=RELATIONSHIP, signal="NUDGE", severity="EMERGENCY", period="p")

    assert unknown.value.code == "ALERT_SOURCE_UNKNOWN"
    assert severity.value.code == "ALERT_REQUEST_INVALID"
    assert bp.posts == []


async def test_a_response_that_is_not_the_policys_answer_is_refused() -> None:
    class Odd:
        async def post(self, payload: dict[str, Any], key: str) -> dict[str, Any]:
            return {"class": "AT_RISK"}

    with pytest.raises(AlertDeclarationError) as refused:
        await OwnerNotificationClient(Odd()).declare(
            tenant_id=TENANT, relationship_id=RELATIONSHIP, signal="NUDGE", severity="MEDIUM", period="topic:2026-W50"
        )

    assert refused.value.code == "ALERT_RESPONSE_INVALID"


async def test_the_signed_transport_sends_the_declaration_to_the_alert_route() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "alertId": str(uuid4()),
                "class": "AT_RISK",
                "channels": ["portal"],
                "whatsappDecision": "PORTAL_ONLY_NO_CONSENT",
                "deduplicated": False,
            },
        )

    transport = alert_transport(
        base_url="http://bp/",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        issuer_uri="spiffe://demo/workload/professional-runtime",
        key_id="key-1",
        audience="urn:bp",
        private_key=ec.generate_private_key(ec.SECP256R1()),
    )

    result = await OwnerNotificationClient(transport).declare(
        tenant_id=TENANT, relationship_id=RELATIONSHIP, signal="EXECUTION_SLIPPED", severity="MEDIUM", period="artifact-1"
    )

    assert result.alert_class == "AT_RISK"
    assert result.deduplicated is False
    request = seen[0]
    assert str(request.url) == "http://bp/internal/v1/alerts/declare"
    assert request.headers["Authorization"].startswith("Bearer ")
    body = json.loads(request.content)
    assert body["tenantId"] == str(TENANT)
    assert "class" not in body and "channels" not in body


async def test_a_refusal_from_the_route_surfaces_its_closed_code() -> None:
    refusing = httpx.MockTransport(lambda request: httpx.Response(400, json={"code": "ALERT_CLASS_NOT_ALLOWED"}))
    transport = alert_transport(
        base_url="http://bp",
        client=httpx.AsyncClient(transport=refusing),
        issuer_uri="spiffe://demo/workload/professional-runtime",
        key_id="key-1",
        audience="urn:bp",
        private_key=ec.generate_private_key(ec.SECP256R1()),
    )

    with pytest.raises(BusinessPlatformCallError) as refused:
        await OwnerNotificationClient(transport).declare(
            tenant_id=TENANT, relationship_id=RELATIONSHIP, signal="NUDGE", severity="MEDIUM", period="p"
        )

    assert refused.value.code == "ALERT_CLASS_NOT_ALLOWED"

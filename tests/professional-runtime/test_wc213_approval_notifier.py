# Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R063, WC213-R064
# Constitutional basis: C-001, C-023, C-059, C-063, ADR-046
"""approval.decided: the push, the polling fallback that dispatches once, and the signed withdraw call."""

from __future__ import annotations

import asyncio
import json
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from approval_notifier import (
    ApprovalDecided,
    ApprovalDecidedDispatcher,
    ApprovalDecidedError,
    ArtifactWithdrawClient,
    DispatchLedger,
    withdraw_transport,
)
from cryptography.hazmat.primitives.asymmetric import ec
from owner_notifications import BusinessPlatformCallError

TENANT = uuid4()
RELATIONSHIP = uuid4()
ARTIFACT = uuid4()
DIGEST = "a" * 64


def _payload(decision: str = "APPROVAL", artifact: UUID = ARTIFACT, **changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "event": "approval.decided",
        "tenantId": str(TENANT),
        "relationshipId": str(RELATIONSHIP),
        "artifactId": str(artifact),
        "artifactDigest": DIGEST,
        "decision": decision,
        "evidenceId": str(uuid4()),
    }
    body.update(changes)
    return body


class Source:
    def __init__(self) -> None:
        self.decided: list[ApprovalDecided] = []
        self.reads = 0

    async def list_decided(self) -> list[ApprovalDecided]:
        self.reads += 1
        return list(self.decided)


class Recorder:
    def __init__(self, *, fail_first: bool = False) -> None:
        self.dispatched: list[ApprovalDecided] = []
        self.attempts = 0
        self._fail_first = fail_first

    async def dispatch(self, event: ApprovalDecided) -> None:
        self.attempts += 1
        if self._fail_first and self.attempts == 1:
            raise RuntimeError("the executor was not reachable")
        self.dispatched.append(event)


async def test_when_the_push_never_arrives_polling_dispatches_within_one_interval_and_once() -> None:
    source, recorder = Source(), Recorder()
    dispatcher = ApprovalDecidedDispatcher(source, recorder, poll_interval_seconds=30)
    stop = asyncio.Event()
    sleeps: list[float] = []

    async def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        if len(sleeps) == 1:
            # The owner decides during the first interval, and the push to the dispatcher fails.
            source.decided.append(ApprovalDecided.from_payload(_payload()))
        if len(sleeps) == 3:
            stop.set()

    await dispatcher.run_polling(stop, sleep)

    assert sleeps == [30, 30, 30]
    assert len(recorder.dispatched) == 1
    assert source.reads == 3


async def test_a_push_then_a_poll_dispatches_once() -> None:
    source, recorder = Source(), Recorder()
    dispatcher = ApprovalDecidedDispatcher(source, recorder)
    source.decided.append(ApprovalDecided.from_payload(_payload()))

    assert await dispatcher.on_push(_payload()) is True
    assert await dispatcher.poll_once() == 0
    assert await dispatcher.on_push(_payload()) is False

    assert len(recorder.dispatched) == 1


async def test_a_poll_then_a_late_push_dispatches_once() -> None:
    source, recorder = Source(), Recorder()
    dispatcher = ApprovalDecidedDispatcher(source, recorder)
    event = ApprovalDecided.from_payload(_payload())
    source.decided.append(event)

    assert await dispatcher.poll_once() == 1
    assert await dispatcher.on_push(_payload(evidenceId=str(event.evidence_id))) is False

    assert len(recorder.dispatched) == 1


async def test_two_pushes_at_once_dispatch_once() -> None:
    recorder = Recorder()
    dispatcher = ApprovalDecidedDispatcher(Source(), recorder)

    results = await asyncio.gather(dispatcher.on_push(_payload()), dispatcher.on_push(_payload()))

    assert sorted(results) == [False, True]
    assert len(recorder.dispatched) == 1


async def test_a_dispatch_that_failed_is_retried_by_the_next_poll_and_then_dispatched_once() -> None:
    source, recorder = Source(), Recorder(fail_first=True)
    dispatcher = ApprovalDecidedDispatcher(source, recorder)
    source.decided.append(ApprovalDecided.from_payload(_payload()))

    with pytest.raises(RuntimeError):
        await dispatcher.poll_once()
    assert await dispatcher.poll_once() == 1
    assert await dispatcher.poll_once() == 0

    assert recorder.attempts == 2
    assert len(recorder.dispatched) == 1


async def test_polling_survives_a_failed_dispatch_and_the_next_interval_dispatches() -> None:
    recorder = Recorder(fail_first=True)
    source = Source()
    source.decided.append(ApprovalDecided.from_payload(_payload()))
    dispatcher = ApprovalDecidedDispatcher(source, recorder, poll_interval_seconds=5)
    stop = asyncio.Event()
    waits = 0

    async def sleep(seconds: float) -> None:
        nonlocal waits
        waits += 1
        if waits == 2:
            stop.set()

    await dispatcher.run_polling(stop, sleep)

    assert recorder.attempts == 2
    assert len(recorder.dispatched) == 1


async def test_each_decision_of_an_artifact_is_its_own_dispatch() -> None:
    recorder = Recorder()
    dispatcher = ApprovalDecidedDispatcher(Source(), recorder, DispatchLedger())

    assert await dispatcher.on_push(_payload("APPROVAL")) is True
    assert await dispatcher.on_push(_payload("SCOPE_CONFIRMATION")) is True
    assert await dispatcher.on_push(_payload("SCOPE_CONFIRMATION")) is False

    assert [event.decision for event in recorder.dispatched] == ["APPROVAL", "SCOPE_CONFIRMATION"]


@pytest.mark.parametrize(
    "changes",
    [
        {"event": "approval.expired"},
        {"decision": "AUTO_APPROVAL"},
        {"artifactDigest": "sha256:" + "a" * 64},
        {"artifactDigest": "A" * 64},
        {"tenantId": "not-a-uuid"},
        {"evidenceId": None},
    ],
)
async def test_a_notice_that_is_not_a_well_formed_decision_is_refused(changes: dict[str, Any]) -> None:
    recorder = Recorder()
    dispatcher = ApprovalDecidedDispatcher(Source(), recorder)

    with pytest.raises(ApprovalDecidedError):
        await dispatcher.on_push(_payload(**changes))

    assert recorder.dispatched == []


def test_a_notice_missing_a_field_is_refused() -> None:
    body = _payload()
    del body["artifactId"]

    with pytest.raises(ApprovalDecidedError):
        ApprovalDecided.from_payload(body)


def test_the_polling_interval_must_be_positive() -> None:
    with pytest.raises(ValueError, match="positive"):
        ApprovalDecidedDispatcher(Source(), Recorder(), poll_interval_seconds=0)


def _withdraw(handler: Any) -> ArtifactWithdrawClient:
    return ArtifactWithdrawClient(
        withdraw_transport(
            base_url="http://bp/",
            client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
            issuer_uri="spiffe://demo/workload/professional-runtime",
            key_id="key-1",
            audience="urn:bp",
            private_key=ec.generate_private_key(ec.SECP256R1()),
        )
    )


async def test_withdraw_posts_the_artifact_to_the_signed_route_and_returns_the_status() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"artifactId": str(ARTIFACT), "status": "SUPERSEDED"})

    status = await _withdraw(handler).withdraw(tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=ARTIFACT)

    assert status == "SUPERSEDED"
    request = seen[0]
    assert str(request.url) == "http://bp/internal/v1/real-work/artifacts/withdraw"
    assert request.headers["Authorization"].startswith("Bearer ")
    assert json.loads(request.content) == {
        "artifactId": str(ARTIFACT),
        "relationshipId": str(RELATIONSHIP),
        "tenantId": str(TENANT),
    }


async def test_a_locked_artifact_refusal_surfaces_the_closed_code() -> None:
    client = _withdraw(lambda request: httpx.Response(409, json={"code": "REAL_WORK_ARTIFACT_STATE_CONFLICT"}))

    with pytest.raises(BusinessPlatformCallError) as refused:
        await client.withdraw(tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=ARTIFACT)

    assert refused.value.code == "REAL_WORK_ARTIFACT_STATE_CONFLICT"


async def test_an_unreachable_business_platform_is_reported_not_assumed() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(BusinessPlatformCallError) as refused:
        await _withdraw(handler).withdraw(tenant_id=TENANT, relationship_id=RELATIONSHIP, artifact_id=ARTIFACT)

    assert refused.value.code == "business_platform_unreachable"

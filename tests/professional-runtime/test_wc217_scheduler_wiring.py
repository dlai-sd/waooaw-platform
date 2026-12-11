# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R200 (the scheduler wired: stop barrier, item facts read, owner-notice declarer)
# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9, §12 GK-R004, GK-R006, GK-R009
# constitutional_basis: C-001, C-023, C-059, C-063
"""The three pieces WC-216 left unwired: the engine's stop fence at dispatch, the calendar's own facts, and the owner-notice declarer."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

import wc216_support as support
from activities.scheduler_dispatch import SchedulerActivities, SchedulerPorts
from execution_timeline import BarrierDecision
from real_work_runtime import RunContext
from routers.conversation_execution import ConstitutionalDecision
from routers.schedule import ScheduleProposalBody
from scheduler.booking_store import InMemoryScheduleBookingStore
from scheduler.gateway import (
    ITEM_FACTS_OPERATION,
    ITEM_FACTS_PURPOSE,
    ITEM_FACTS_ROUTE,
    BusinessPlatformItemFactsGateway,
    BusinessPlatformUnreachableError,
    ScopedSignedPost,
)
from scheduler.ports import ItemFacts, read_item_facts
from scheduler.runtime import compose_scheduler
from scheduler.service import ScheduleProposalService
from scheduler.stop_barrier import RunContextRegistry, ScheduledStopBarrier

TENANT_ID, RELATIONSHIP_ID = UUID(support.TENANT), UUID(support.RELATIONSHIP)
CONTRACT = "66666666-6666-4666-8666-666666666666"
ENVIRONMENT = {
    "Scheduler__Enabled": "true",
    "DMA_DAILY_CAP_INSTAGRAM": "2",
    "DMA_DAILY_CAP_FACEBOOK": "1",
    "DMA_DAILY_CAP_GOOGLE": "1",
    "DMA_PUBLISH_QUIET_WINDOW": "22:00-08:00",
    "Scheduler__TimeZone": "Asia/Kolkata",
    "DMA_POST_GAP_MINUTES": "30",
    "DMA_RETRY_DELAY_MINUTES": "5",
}


class FakeValidator:
    def __init__(self, decision: ConstitutionalDecision = ConstitutionalDecision.ALLOW) -> None:
        self.decision = decision
        self.fail = False
        self.calls: list[dict[str, Any]] = []

    async def validate_action(
        self,
        *,
        contract_id: str,
        tenant_id: str,
        action_type: str,
        parameters: dict[str, str],
        decision_space_version: int,
    ) -> ConstitutionalDecision:
        self.calls.append({"contract_id": contract_id, "tenant_id": tenant_id, "parameters": parameters})
        if self.fail:
            raise RuntimeError("engine down")
        return self.decision


def run_context(tenant: UUID = TENANT_ID) -> RunContext:
    return RunContext(CONTRACT, tenant, 3, "actor-1")


def barrier_for(validator: FakeValidator, *, recorded: bool = True) -> ScheduledStopBarrier:
    registry = RunContextRegistry()
    if recorded:
        registry.record(RELATIONSHIP_ID, run_context())
    return ScheduledStopBarrier(validator, registry)


def dispatcher(barrier: ScheduledStopBarrier) -> tuple[SchedulerActivities, support.FakePublisher]:
    built = support.Rig(now=support.ist(10, 12))
    built.add_booking()
    ports = SchedulerPorts(
        store=built.store, publisher=built.publisher, barrier=barrier, item_facts=built.facts, timeline=built.timeline
    )
    activities = SchedulerActivities(ports, lambda _t, _r: built.settings, policy_enabled=False, clock=built.clock)
    return activities, built.publisher


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (ConstitutionalDecision.ALLOW, BarrierDecision.CLEAR),
        (ConstitutionalDecision.STOPPED, BarrierDecision.STOPPED),
        (ConstitutionalDecision.DENY, BarrierDecision.BLOCKED),
        (ConstitutionalDecision.STALE, BarrierDecision.BLOCKED),
    ],
)
async def test_the_barrier_asks_the_engine_for_the_recorded_contract_every_time(
    answer: ConstitutionalDecision, expected: BarrierDecision
) -> None:
    validator = FakeValidator(answer)
    barrier = barrier_for(validator)
    assert await barrier.decide(TENANT_ID, RELATIONSHIP_ID) == expected
    assert await barrier.decide(TENANT_ID, RELATIONSHIP_ID) == expected
    assert [call["contract_id"] for call in validator.calls] == [CONTRACT, CONTRACT]
    assert validator.calls[0]["parameters"]["relationship_id"] == support.RELATIONSHIP


async def test_without_a_recorded_contract_or_for_another_tenant_the_barrier_never_clears() -> None:
    validator = FakeValidator()
    assert await barrier_for(validator, recorded=False).decide(TENANT_ID, RELATIONSHIP_ID) is BarrierDecision.BLOCKED
    other = RunContextRegistry()
    other.record(RELATIONSHIP_ID, run_context(UUID(support.OTHER_TENANT)))
    assert await ScheduledStopBarrier(validator, other).decide(TENANT_ID, RELATIONSHIP_ID) is BarrierDecision.BLOCKED
    assert validator.calls == []


async def test_a_stopped_contract_halts_the_dispatch_before_any_call() -> None:
    activities, publisher = dispatcher(barrier_for(FakeValidator(ConstitutionalDecision.STOPPED)))
    outcome = await activities.dispatch_due(support.dispatch_request())
    assert (outcome.status, outcome.code) == ("HALTED", "EMERGENCY_STOP")
    assert publisher.calls == []


async def test_an_engine_that_cannot_answer_or_an_unknown_contract_runs_nothing() -> None:
    down = FakeValidator()
    down.fail = True
    for barrier in (barrier_for(down), barrier_for(FakeValidator(), recorded=False)):
        activities, publisher = dispatcher(barrier)
        outcome = await activities.dispatch_due(support.dispatch_request())
        assert (outcome.status, outcome.code) == ("RETRYABLE_FAILURE", "STOP_BARRIER_UNAVAILABLE")
        assert publisher.calls == []


async def test_a_clear_barrier_lets_the_publish_through_once() -> None:
    activities, publisher = dispatcher(barrier_for(FakeValidator()))
    outcome = await activities.dispatch_due(support.dispatch_request())
    assert outcome.status == "PUBLISHED" and len(publisher.calls) == 1


class FakeTransport:
    def __init__(self, status: int = 200, answer: dict[str, Any] | None = None, unreachable: bool = False) -> None:
        self.status, self.unreachable = status, unreachable
        self.answer = (
            answer
            if answer is not None
            else {
                "itemId": support.ITEM,
                "itemVersion": 2,
                "lockedDigest": support.DIGEST,
                "channel": "instagram",
                "platformId": "INSTAGRAM",
                "channelReady": True,
                "approvedVersionNo": 2,
                "state": "APPROVED",
            }
        )
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def post(self, tenant_id: str, relationship_id: str, body: Any, key: str) -> tuple[int, dict[str, Any]]:
        self.calls.append((tenant_id, relationship_id, dict(body)))
        if self.unreachable:
            raise BusinessPlatformUnreachableError("down")
        return self.status, self.answer


async def read(transport: FakeTransport) -> ItemFacts | None:
    gateway = BusinessPlatformItemFactsGateway(transport)  # type: ignore[arg-type]
    return await gateway.read_version(support.TENANT, support.RELATIONSHIP, support.ITEM, "instagram", 2)


async def test_the_facts_gateway_asks_for_the_exact_version_and_maps_the_calendars_answer() -> None:
    transport = FakeTransport()
    facts = await read(transport)
    tenant, relationship, body = transport.calls[0]
    assert (tenant, relationship) == (support.TENANT, support.RELATIONSHIP)
    assert set(body) == {"itemId", "version", "requestId"} and body["version"] == 2 and body["itemId"] == support.ITEM
    assert facts == ItemFacts(2, support.DIGEST, True, None, None, False)


@pytest.mark.parametrize(
    "answer",
    [
        {"itemVersion": "2", "channelReady": True, "state": "APPROVED"},
        {"itemVersion": 2, "channelReady": "yes", "state": "APPROVED"},
        {"itemVersion": 2, "channelReady": True},
        {},
    ],
)
async def test_an_answer_that_is_not_the_agreed_shape_is_no_facts(answer: dict[str, Any]) -> None:
    assert await read(FakeTransport(answer=answer)) is None


async def test_no_answer_or_a_refusal_is_no_facts_and_a_stranger_digest_or_channel_locks_nothing() -> None:
    assert await read(FakeTransport(unreachable=True)) is None
    assert await read(FakeTransport(status=403, answer={"code": "SCHEDULER_AUTHORITY_DENIED"})) is None
    good = FakeTransport().answer
    bad_digest = await read(FakeTransport(answer={**good, "lockedDigest": "NOT-A-DIGEST"}))
    other_channel = await read(FakeTransport(answer={**good, "channel": "facebook"}))
    withdrawn = await read(FakeTransport(answer={**good, "state": "HIDDEN"}))
    unlocked = await read(FakeTransport(answer={**good, "lockedDigest": None}))
    assert bad_digest is not None and bad_digest.locked_digest is None
    assert other_channel is not None and other_channel.channel_ready is False
    assert withdrawn is not None and withdrawn.withdrawn is True
    assert unlocked is not None and unlocked.locked_digest is None
    # Without a version the gateway cannot ask, so the plain read is never a guess.
    assert (
        await BusinessPlatformItemFactsGateway(FakeTransport()).read(  # type: ignore[arg-type]
            support.TENANT, support.RELATIONSHIP, support.ITEM, "instagram"
        )
        is None
    )


async def test_a_port_that_reads_by_version_is_asked_by_version_and_any_other_by_the_plain_read() -> None:
    versioned = BusinessPlatformItemFactsGateway(FakeTransport())  # type: ignore[arg-type]
    assert await read_item_facts(versioned, support.TENANT, support.RELATIONSHIP, support.ITEM, "instagram", 2) is not None
    plain = support.FakeFacts()
    assert await read_item_facts(plain, support.TENANT, support.RELATIONSHIP, support.ITEM, "instagram", 1) == plain.facts


def valid_body(**extra: Any) -> dict[str, Any]:
    return {
        "tenantId": support.TENANT,
        "relationshipId": support.RELATIONSHIP,
        "itemId": support.ITEM,
        "itemVersion": 1,
        "artifactId": support.ARTIFACT,
        "digest": support.DIGEST,
        "channel": "instagram",
        "platformId": "INSTAGRAM",
        "preferredAt": support.ist(9, 15).isoformat(),
        **extra,
    }


def test_the_proposal_never_carries_the_callers_digest_or_readiness_and_keeps_only_a_whole_run_context() -> None:
    body = ScheduleProposalBody.model_validate(valid_body(lockedDigest=support.DIGEST, channelReady=True))
    request = body.to_request()
    assert (request.locked_digest, request.channel_ready) == (None, False)
    assert body.run_context() is None
    partial = ScheduleProposalBody.model_validate(valid_body(contractId=CONTRACT, decisionSpaceVersion=3))
    assert partial.run_context() is None
    whole = ScheduleProposalBody.model_validate(
        valid_body(contractId=CONTRACT, decisionSpaceVersion=3, delegatedActorId="actor-1")
    )
    assert whole.run_context() == run_context()


async def test_the_route_plans_on_the_calendars_facts_and_records_the_run_context(client: Any, monkeypatch: Any) -> None:
    import routers.schedule as schedule_router
    from professional_runtime_main import app

    async def authorized(*_args: Any, **_kwargs: Any) -> None:
        return None

    monkeypatch.setattr(schedule_router, "authorize_service_request", authorized)
    registry = RunContextRegistry()
    clock = support.FakeClock(support.ist(9, 9))
    unlocked = support.FakeFacts(support.ready_facts(locked_digest=None))
    service = ScheduleProposalService(
        InMemoryScheduleBookingStore(clock),
        lambda _t, _r: support.schedule_settings(),
        support.FakeProposer(),
        support.FakeStarter(),
        item_facts=unlocked,
        clock=clock,
    )
    app.state.schedule_proposals, app.state.scheduler_run_contexts = service, registry
    try:
        body = valid_body(
            lockedDigest=support.DIGEST,
            channelReady=True,
            contractId=CONTRACT,
            decisionSpaceVersion=3,
            delegatedActorId="actor-1",
        )
        response = await client.post("/internal/v1/schedule/proposals", json=body)
    finally:
        app.state.schedule_proposals = None
        app.state.scheduler_run_contexts = None
    assert response.status_code == 200
    assert response.json()["decision"] == "REFUSED"
    assert await registry.context_for(TENANT_ID, RELATIONSHIP_ID) == run_context()


def fake_post_factory(routes: list[str]) -> Any:
    def from_credentials(
        _base_url: str, _credentials: Path, *, route: str, operation: str, purpose: str, client: Any = None
    ) -> FakeTransport:
        routes.append(f"{route}|{operation}|{purpose}")
        return FakeTransport()

    return from_credentials


def test_composing_the_scheduler_reads_the_calendars_facts_unless_a_port_is_given(monkeypatch: Any) -> None:
    routes: list[str] = []
    monkeypatch.setattr(ScopedSignedPost, "from_credentials", staticmethod(fake_post_factory(routes)))
    barrier = ScheduledStopBarrier(FakeValidator(), RunContextRegistry())

    def compose(**kwargs: Any) -> Any:
        return compose_scheduler(
            ENVIRONMENT,
            credentials=Path("/credentials"),
            business_platform_url="https://bp.internal",
            store=InMemoryScheduleBookingStore(),
            temporal_client=lambda: None,
            barrier=barrier,
            **kwargs,
        )

    runtime = compose()
    assert isinstance(runtime.ports.item_facts, BusinessPlatformItemFactsGateway)
    assert f"{ITEM_FACTS_ROUTE}|{ITEM_FACTS_OPERATION}|{ITEM_FACTS_PURPOSE}" in routes
    assert runtime.ports.barrier is barrier
    given = support.FakeFacts()
    assert compose(item_facts=given).ports.item_facts is given


def test_the_runtime_registry_grants_the_item_facts_route_to_the_workload() -> None:
    registry = (Path(__file__).resolve().parents[2] / "infrastructure/workload-identity/registry.yaml").read_text(
        encoding="utf-8"
    )
    assert (
        f'caller: professional-runtime, target: business-platform, method: POST, route: "{ITEM_FACTS_ROUTE}", '
        f"operation: {ITEM_FACTS_OPERATION}, contract_major: 1"
    ) in registry

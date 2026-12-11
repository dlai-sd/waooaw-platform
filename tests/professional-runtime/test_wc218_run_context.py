# Implements: work-contracts/WC-218-pictures-ads-and-skills.md package I (the scheduled run's context survives a Professional Runtime restart)
# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §12 GK-R009
# constitutional_basis: C-001, C-023, C-059, C-063
"""A restarted runtime has no run contexts in memory: it reads them from Business Platform, and anything unclear leaves the barrier closed."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import UUID

import wc216_support as support
from execution_timeline import BarrierDecision
from real_work_runtime import RunContext
from routers.conversation_execution import ConstitutionalDecision
from scheduler.booking_store import InMemoryScheduleBookingStore
from scheduler.gateway import (
    RUN_CONTEXT_OPERATION,
    RUN_CONTEXT_PURPOSE,
    RUN_CONTEXT_ROUTE,
    BusinessPlatformRunContextGateway,
    BusinessPlatformUnreachableError,
    ScopedSignedPost,
)
from scheduler.runtime import compose_scheduler
from scheduler.stop_barrier import RunContextRegistry, ScheduledStopBarrier

TENANT_ID, RELATIONSHIP_ID = UUID(support.TENANT), UUID(support.RELATIONSHIP)
OTHER_TENANT = UUID(support.OTHER_TENANT)
CONTRACT = "66666666-6666-4666-8666-666666666666"
ANSWER = {"contractId": CONTRACT, "decisionSpaceVersion": 4, "delegatedActorId": "SCHEDULER"}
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


class FakeTransport:
    def __init__(self, status: int = 200, answer: dict[str, Any] | None = None, unreachable: bool = False) -> None:
        self.status, self.unreachable = status, unreachable
        self.answer = dict(ANSWER) if answer is None else answer
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def post(self, tenant_id: str, relationship_id: str, body: Any, key: str) -> tuple[int, dict[str, Any]]:
        self.calls.append((tenant_id, relationship_id, dict(body)))
        if self.unreachable:
            raise BusinessPlatformUnreachableError("down")
        return self.status, self.answer


class FakeValidator:
    def __init__(self, decision: ConstitutionalDecision = ConstitutionalDecision.ALLOW) -> None:
        self.decision, self.calls = decision, []

    async def validate_action(
        self, *, contract_id: str, tenant_id: str, action_type: str, parameters: dict[str, str], decision_space_version: int
    ) -> ConstitutionalDecision:
        self.calls.append((contract_id, decision_space_version, parameters["delegated_actor_id"]))
        return self.decision


class RaisingRemote:
    async def read(self, tenant_id: str, relationship_id: str) -> RunContext | None:
        raise RuntimeError("remote broke")


def gateway(transport: FakeTransport) -> BusinessPlatformRunContextGateway:
    return BusinessPlatformRunContextGateway(transport)  # type: ignore[arg-type]


async def test_a_restarted_runtime_asks_the_engine_with_the_context_business_platform_holds() -> None:
    transport = FakeTransport()
    registry = RunContextRegistry(gateway(transport))
    validator = FakeValidator(ConstitutionalDecision.STOPPED)
    barrier = ScheduledStopBarrier(validator, registry)
    assert await barrier.decide(TENANT_ID, RELATIONSHIP_ID) is BarrierDecision.STOPPED
    assert validator.calls == [(CONTRACT, 4, "SCHEDULER")]
    tenant, relationship, body = transport.calls[0]
    assert (tenant, relationship) == (support.TENANT, support.RELATIONSHIP) and set(body) == {"requestId"}


async def test_a_context_in_memory_is_used_without_asking_and_a_remote_answer_is_never_kept() -> None:
    transport = FakeTransport()
    registry = RunContextRegistry()
    registry.attach_remote(gateway(transport))
    recorded = RunContext(CONTRACT, TENANT_ID, 3, "actor-1")
    registry.record(RELATIONSHIP_ID, recorded)
    assert await registry.context_for(TENANT_ID, RELATIONSHIP_ID) == recorded
    assert transport.calls == []
    fresh = RunContextRegistry(gateway(transport))
    first = await fresh.context_for(TENANT_ID, RELATIONSHIP_ID)
    await fresh.context_for(TENANT_ID, RELATIONSHIP_ID)
    assert first == RunContext(CONTRACT, TENANT_ID, 4, "SCHEDULER") and len(transport.calls) == 2


async def test_with_no_remote_and_nothing_recorded_the_barrier_stays_closed() -> None:
    validator = FakeValidator()
    registry = RunContextRegistry()
    assert await ScheduledStopBarrier(validator, registry).decide(TENANT_ID, RELATIONSHIP_ID) is BarrierDecision.BLOCKED
    assert validator.calls == []


async def test_a_remote_that_fails_or_names_another_tenant_leaves_the_barrier_closed() -> None:
    validator = FakeValidator()
    assert (
        await ScheduledStopBarrier(validator, RunContextRegistry(RaisingRemote())).decide(TENANT_ID, RELATIONSHIP_ID)
        is BarrierDecision.BLOCKED
    )
    other_tenant = RunContextRegistry(gateway(FakeTransport()))
    assert await other_tenant.context_for(OTHER_TENANT, RELATIONSHIP_ID) == RunContext(CONTRACT, OTHER_TENANT, 4, "SCHEDULER")

    class Mismatched:
        async def read(self, tenant_id: str, relationship_id: str) -> RunContext | None:
            return RunContext(CONTRACT, OTHER_TENANT, 4, "SCHEDULER")

    assert await RunContextRegistry(Mismatched()).context_for(TENANT_ID, RELATIONSHIP_ID) is None
    assert validator.calls == []


async def test_an_answer_that_is_not_the_agreed_shape_or_no_answer_is_no_context() -> None:
    assert await gateway(FakeTransport(unreachable=True)).read(support.TENANT, support.RELATIONSHIP) is None
    assert (
        await gateway(FakeTransport(status=404, answer={"code": "run_context_unavailable"})).read(
            support.TENANT, support.RELATIONSHIP
        )
        is None
    )
    for answer in (
        {},
        {**ANSWER, "contractId": ""},
        {**ANSWER, "contractId": 7},
        {**ANSWER, "decisionSpaceVersion": "4"},
        {**ANSWER, "decisionSpaceVersion": True},
        {**ANSWER, "decisionSpaceVersion": 0},
        {**ANSWER, "delegatedActorId": ""},
        {**ANSWER, "delegatedActorId": "x" * 129},
    ):
        assert await gateway(FakeTransport(answer=answer)).read(support.TENANT, support.RELATIONSHIP) is None
    assert await gateway(FakeTransport()).read("not-a-tenant", support.RELATIONSHIP) is None


def test_composing_the_scheduler_attaches_the_run_context_read_to_the_registry(monkeypatch: Any) -> None:
    routes: list[str] = []

    def from_credentials(
        _base_url: str, _credentials: Path, *, route: str, operation: str, purpose: str, client: Any = None
    ) -> FakeTransport:
        routes.append(f"{route}|{operation}|{purpose}")
        return FakeTransport()

    monkeypatch.setattr(ScopedSignedPost, "from_credentials", staticmethod(from_credentials))
    registry = RunContextRegistry()
    compose_scheduler(
        ENVIRONMENT,
        credentials=Path("/credentials"),
        business_platform_url="https://bp.internal",
        store=InMemoryScheduleBookingStore(),
        temporal_client=lambda: None,
        run_contexts=registry,
    )
    assert f"{RUN_CONTEXT_ROUTE}|{RUN_CONTEXT_OPERATION}|{RUN_CONTEXT_PURPOSE}" in routes


def test_the_workload_registry_grants_the_run_context_route() -> None:
    registry = (Path(__file__).resolve().parents[2] / "infrastructure/workload-identity/registry.yaml").read_text(
        encoding="utf-8"
    )
    assert (
        f'caller: professional-runtime, target: business-platform, method: POST, route: "{RUN_CONTEXT_ROUTE}", '
        f"operation: {RUN_CONTEXT_OPERATION}, contract_major: 1"
    ) in registry

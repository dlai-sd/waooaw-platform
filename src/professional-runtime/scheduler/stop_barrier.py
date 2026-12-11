# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §12 GK-R009 (the emergency stop fence before any dispatch call; WC217-R200)
# Constitutional basis: C-001, C-005, C-023, C-059, C-063
"""The scheduler's stop barrier: the Constitutional Engine's durable fence, built per run context at the moment of dispatch.

The engine answers STOP for one employment contract. A scheduled run knows only its tenant and relationship, so the contract it runs
under is recorded when the signed proposal arrives; with none recorded, or an engine that cannot answer, the barrier does not clear.
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from execution_timeline import BarrierDecision
from real_work_runtime import ActionValidator, CeStopBarrier, RunContext


class RunContextSource(Protocol):  # pragma: no cover
    async def context_for(self, tenant_id: UUID, relationship_id: UUID) -> RunContext | None: ...


class RunContextRegistry:
    """The run contexts the runtime has been told of by authorized proposals, one per relationship. Process memory: a restart forgets them."""

    def __init__(self) -> None:
        self._contexts: dict[tuple[UUID, UUID], RunContext] = {}

    def record(self, relationship_id: UUID, run: RunContext) -> None:
        self._contexts[(run.tenant_id, relationship_id)] = run

    async def context_for(self, tenant_id: UUID, relationship_id: UUID) -> RunContext | None:
        return self._contexts.get((tenant_id, relationship_id))


class ScheduledStopBarrier:
    """`StopBarrier` for the scheduler: asks the engine through the run context of this tenant and relationship, every time."""

    def __init__(self, validator: ActionValidator, source: RunContextSource) -> None:
        self._validator = validator
        self._source = source

    async def decide(self, tenant_id: UUID, relationship_id: UUID) -> BarrierDecision:
        run = await self._source.context_for(tenant_id, relationship_id)
        if run is None:
            return BarrierDecision.BLOCKED
        return await CeStopBarrier(self._validator, run).decide(tenant_id, relationship_id)

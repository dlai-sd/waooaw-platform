# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §12 GK-R009 (the emergency stop fence before any dispatch call; WC217-R200)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md package I (the run context read back from Business Platform after a restart)
# Constitutional basis: C-001, C-005, C-023, C-059, C-063
"""The scheduler's stop barrier: the Constitutional Engine's durable fence, built per run context at the moment of dispatch.

The engine answers STOP for one employment contract. A scheduled run knows only its tenant and relationship, so the contract it runs
under is recorded when the signed proposal arrives. After a restart that memory is gone, so the registry asks Business Platform for
the context it holds; with none recorded and none returned, or an engine that cannot answer, the barrier does not clear.
"""

from __future__ import annotations

import logging
from typing import Protocol
from uuid import UUID

from execution_timeline import BarrierDecision
from real_work_runtime import ActionValidator, CeStopBarrier, RunContext

logger = logging.getLogger(__name__)


class RunContextSource(Protocol):  # pragma: no cover
    async def context_for(self, tenant_id: UUID, relationship_id: UUID) -> RunContext | None: ...


class RemoteRunContext(Protocol):  # pragma: no cover
    """Business Platform's own answer; None when it has none or cannot be reached."""

    async def read(self, tenant_id: str, relationship_id: str) -> RunContext | None: ...


class RunContextRegistry:
    """The run contexts the runtime has been told of by authorized proposals, one per relationship, with Business Platform behind it.

    Process memory is only the first place looked at: a restart forgets it, and the remote read then supplies the context. A remote answer
    is not kept, so a Decision Space version that moved is read fresh. Any failure of the remote read is no context, never a guess.
    """

    def __init__(self, remote: RemoteRunContext | None = None) -> None:
        self._contexts: dict[tuple[UUID, UUID], RunContext] = {}
        self._remote = remote

    def attach_remote(self, remote: RemoteRunContext) -> None:
        self._remote = remote

    def record(self, relationship_id: UUID, run: RunContext) -> None:
        self._contexts[(run.tenant_id, relationship_id)] = run

    async def context_for(self, tenant_id: UUID, relationship_id: UUID) -> RunContext | None:
        known = self._contexts.get((tenant_id, relationship_id))
        if known is not None or self._remote is None:
            return known
        try:
            fetched = await self._remote.read(str(tenant_id), str(relationship_id))
        except Exception:  # an unreadable remote must leave the barrier closed, whatever it raised
            logger.warning("run_context_remote_failed relationship=%s", relationship_id)
            return None
        # A context for another tenant is never used for this one.
        return fetched if fetched is not None and fetched.tenant_id == tenant_id else None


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

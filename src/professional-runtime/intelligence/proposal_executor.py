"""The employed turn's executor port: it runs a declared capability through the adapter and hands the proposals it returns to the approval path."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-22
# Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §4.1 (WC215-R016, WC215-R017)
# Constitutional basis: C-059 (Implementation Traceability)
#
# The existing path and nothing else: the capability's operation is run through the adapter gateway (stop barrier and admitted binding first), the
# proposals its result carries are registered with Business Platform through the delivered ProposalApplier as artifacts for the owner to decide on
# (WC-215 approval), and only an approved artifact is ever executed, by the delivered real-work path (the Constitutional Engine's
# REAL_WORK_EXECUTE_STEP, then the sandbox executor). This port never executes an approved step, never lifts PublishSandboxOnly, never writes an
# approval or a digest and holds no connector. Registering a proposal is not completion: the verifying capability reads the outcome back later.

from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence
from typing import Any, Protocol
from uuid import UUID

from intelligence.adapter_call import AdapterCall
from planner_declaration import PlannerDeclaration
from trial_planner import StepResult

logger = logging.getLogger(__name__)

REGISTERED = "REGISTERED"
REFUSED = "REFUSED"
NO_PROPOSAL = "NO_PROPOSAL"
CAPABILITY_REFUSED = "CAPABILITY_REFUSED"
PROPOSAL_TOOL = "proposal.register"


class Applier(Protocol):  # pragma: no cover
    async def apply(self, tenant_id: UUID, relationship_id: UUID, invocation_id: str, proposals: Sequence[Any]) -> list[Any]: ...


class ProposalExecutor:
    """CapabilityExecutor over the adapter call and the proposal applier. One instance serves one turn."""

    def __init__(self, declaration: PlannerDeclaration, call: AdapterCall, applier: Applier, tenant_id: str) -> None:
        self._declaration, self._call, self._applier, self._tenant = declaration, call, applier, tenant_id
        self.calls = 0

    async def execute(self, step: Any, wake: Any, context: Any, facts: Sequence[Any]) -> StepResult:
        capability = self._declaration.capabilities.get(str(step.capability_id))
        if capability is None or step.action not in capability.actions or step.action != "PROPOSE":
            return StepResult(status=CAPABILITY_REFUSED)
        self.calls += 1
        reference = f"{wake.ref}:{step.capability_id}"
        answer = await asyncio.to_thread(self._call.run, capability, {"purpose": step.purpose, "target": step.target}, reference)
        proposals = [item for item in (answer or {}).get("proposals", ()) if isinstance(item, dict)]
        if not proposals:
            return StepResult(status=NO_PROPOSAL)
        applied = await self._applier.apply(UUID(self._tenant), UUID(wake.relationship_id), reference, proposals)
        registered = [item for item in applied if getattr(item, "artifact_id", None)]
        tools = [
            {"tool": PROPOSAL_TOOL, "outcome": REGISTERED if getattr(item, "artifact_id", None) else REFUSED} for item in applied
        ]
        if not registered:
            return StepResult(status=REFUSED, tools_called=tools)
        return StepResult(tools_called=tools, notes=[f"{len(registered)} proposal(s) registered for the owner's decision"])


__all__ = ["CAPABILITY_REFUSED", "NO_PROPOSAL", "PROPOSAL_TOOL", "REFUSED", "REGISTERED", "Applier", "ProposalExecutor"]

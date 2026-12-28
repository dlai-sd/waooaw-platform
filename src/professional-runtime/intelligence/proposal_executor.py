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
import hashlib
from collections.abc import Mapping, Callable, Sequence
from typing import Any, Protocol
from uuid import UUID

from intelligence.adapter_call import AdapterCall
from planner_declaration import PlannerDeclaration
from trial_planner import StepResult

REGISTERED = "REGISTERED"
REFUSED = "REFUSED"
NO_PROPOSAL = "NO_PROPOSAL"
CAPABILITY_REFUSED = "CAPABILITY_REFUSED"
PROPOSAL_TOOL = "proposal.register"


class Applier(Protocol):  # pragma: no cover
    async def apply(
        self, tenant_id: UUID, relationship_id: UUID, invocation_id: str, proposals: Sequence[Any], **keys: Any
    ) -> list[Any]: ...


class ProposalExecutor:
    """CapabilityExecutor over the adapter call and the proposal applier. One instance serves one turn."""

    def __init__(self, declaration: PlannerDeclaration, call: AdapterCall, applier: Applier, tenant_id: str) -> None:
        self._declaration, self._call, self._applier, self._tenant = declaration, call, applier, tenant_id
        self.calls = 0
        self._checks: Callable[[dict[str, Any]], tuple[dict[str, Any] | None, list[str]]] | None = None
        self._inputs: Callable[[], Mapping[str, Any]] | None = None
        self._provenance: Callable[[Mapping[str, Any]], Mapping[str, str] | None] | None = None
        self._work_ref: str | None = None

    def use_work_ref(self, work_ref: str | None) -> None:
        """The work (turn run and step) the proposals of the next execution belong to. It travels beside each proposal so the platform can tie the executed work back to the lessons applied to it."""
        self._work_ref = work_ref

    def use_provenance(self, source: Callable[[Mapping[str, Any]], Mapping[str, str] | None] | None) -> None:
        """What each proposal was produced under, from the professional's own manifest and the version this run was bound to; the platform stamps it beside the content."""
        self._provenance = source

    def use_checks(self, checks: Callable[[dict[str, Any]], tuple[dict[str, Any] | None, list[str]]] | None) -> None:
        """Checks run on each proposal before it is registered (see work_product_checks): a refused one is never registered, a held or noted one is registered
        as the checked copy. They only restrict; none can register what the capability did not return."""
        self._checks = checks

    def use_inputs(self, inputs: Callable[[], Mapping[str, Any]] | None) -> None:
        """Platform-served facts the capability may read beside the step's own purpose and target (for example the platform's observation record). They add to the call; they never
        replace the purpose or target, and nothing is added when the platform served nothing."""
        self._inputs = inputs

    async def execute(self, step: Any, wake: Any, context: Any, facts: Sequence[Any]) -> StepResult:
        capability = self._declaration.capabilities.get(str(step.capability_id))
        if capability is None or step.action not in capability.actions or step.action != "PROPOSE":
            return StepResult(status=CAPABILITY_REFUSED)
        self.calls += 1
        reference = f"{wake.ref}:{step.capability_id}"
        served_inputs = dict(self._inputs()) if self._inputs is not None else {}
        answer = await asyncio.to_thread(
            self._call.run, capability, {**served_inputs, "purpose": step.purpose, "target": step.target}, reference
        )
        proposals = [item for item in (answer or {}).get("proposals", ()) if isinstance(item, dict)]
        if not proposals:
            return StepResult(status=NO_PROPOSAL)
        check_notes: list[str] = []
        extra: dict[str, Any] = {}
        if self._checks is not None:
            reviewed: list[dict[str, Any]] = []
            indexes: list[int] = []
            variants: list[str] = []
            for index, item in enumerate(proposals):
                kept, notes = self._checks(item)
                check_notes.extend(notes)
                if kept is not None:
                    reviewed.append(kept)
                    indexes.append(index)
                    # the verdict is part of the request's identity: the same proposal under a different verdict is a different request, never a replay
                    variants.append(":" + hashlib.sha256("|".join(sorted(notes)).encode()).hexdigest()[:8] if notes else "")
            if not reviewed:
                return StepResult(status=REFUSED, tools_called=[{"tool": PROPOSAL_TOOL, "outcome": REFUSED}], notes=check_notes)
            proposals = reviewed
            extra = {"indexes": indexes, "variants": variants}
        if self._provenance is not None:
            extra["provenance"] = [self._provenance(item) for item in proposals]
        if self._work_ref is not None:
            extra["work_ref"] = self._work_ref
        applied = await self._applier.apply(UUID(self._tenant), UUID(wake.relationship_id), reference, proposals, **extra)
        registered = [item for item in applied if getattr(item, "artifact_id", None)]
        tools = [
            {"tool": PROPOSAL_TOOL, "outcome": REGISTERED if getattr(item, "artifact_id", None) else REFUSED} for item in applied
        ]
        if not registered:
            return StepResult(status=REFUSED, tools_called=tools, notes=check_notes)
        return StepResult(
            tools_called=tools, notes=[f"{len(registered)} proposal(s) registered for the owner's decision", *check_notes]
        )


__all__ = ["CAPABILITY_REFUSED", "NO_PROPOSAL", "PROPOSAL_TOOL", "REFUSED", "REGISTERED", "Applier", "ProposalExecutor"]

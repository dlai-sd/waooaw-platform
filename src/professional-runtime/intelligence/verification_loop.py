"""After an execution record of a loop turn, the declared verifying capability is proposed and only its verdict result is read."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052)
# Constitutional basis: C-059 (Implementation Traceability)
#
# The verifying capability is an ordinary skill operation run through the adapter (`verify` below is that call, supplied by the caller): it reads the
# outcome back and answers `waooaw.verdict/v1`. This module never calls an executor, never lets the model's words complete a step, and a step is
# complete only on VERIFIED. The platform, not the loop, writes the verdict into the turn record's verdict slot. A verifier that is not offered, or
# that fails, gives INDETERMINATE: nothing is completed on a guess, and nothing raises into the customer turn.

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from intelligence.verification_gate import (
    complete_on_result,
    verdict_slot,
    verifying_capabilities,
)
from planner_declaration import PlannerDeclaration

EXECUTING_ACTIONS = frozenset({"PROPOSE", "OBSERVE"})
Verify = Callable[[Mapping[str, str]], Any]


@dataclass(frozen=True)
class StepVerification:
    step_index: int
    capability_id: str
    verifier_ids: tuple[str, ...]
    completed: bool
    verdict: str
    line: str
    slot: Mapping[str, Any]


def executed_capability(record: Mapping[str, Any]) -> str | None:
    """The capability a step really executed: it ran a tool through the executor and was not stopped."""
    capability = record.get("capability")
    if record.get("action") not in EXECUTING_ACTIONS or record.get("stop") is not None or not record.get("toolsCalled"):
        return None
    return str(capability["capabilityId"]) if isinstance(capability, Mapping) and capability.get("capabilityId") else None


def _ask(verify: Verify, verifier: str, run_id: str, record: Mapping[str, Any], capability_id: str) -> Any:
    index = int(record["stepIndex"])
    request = {
        "executionRef": f"{run_id}:{index}",
        "capabilityId": verifier,
        "target": capability_id,
        "claimRef": f"{run_id}:{index}:{capability_id}",
    }
    try:
        return verify(request)
    except Exception:
        return None


def verify_executions(
    declaration: PlannerDeclaration,
    records: Sequence[Mapping[str, Any]],
    verify: Verify | None,
    *,
    offered: Collection[str] | None = None,
) -> dict[int, StepVerification]:
    """One verification per executed step that has a declared verifier, by step index. `offered` limits the verifiers to the discovered, eligible
    ones; a verifier that is not offered, or no `verify` at all, is INDETERMINATE and completes nothing."""
    found: dict[int, StepVerification] = {}
    for record in records:
        capability_id = executed_capability(record)
        verifiers = () if capability_id is None else tuple(verifying_capabilities(declaration, capability_id))
        if capability_id is None or not verifiers:
            continue
        results = [
            _ask(verify, verifier, str(record["runId"]), record, capability_id)
            if verify is not None and (offered is None or verifier in offered)
            else None
            for verifier in verifiers
        ]
        completions = [complete_on_result(result) for result in results]
        pending = next((index for index, item in enumerate(completions) if not item.completed), None)
        shown = completions[0] if pending is None else completions[pending]
        slot = verdict_slot(results[0] if pending is None else results[pending])
        found[int(record["stepIndex"])] = StepVerification(
            int(record["stepIndex"]), capability_id, verifiers, pending is None, shown.verdict, shown.line, slot
        )
    return found


__all__ = ["EXECUTING_ACTIONS", "StepVerification", "executed_capability", "verify_executions"]

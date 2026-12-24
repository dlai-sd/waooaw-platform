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
    INDETERMINATE,
    BoundVerdict,
    MEANINGS,
    complete_on_result,
    verdict_slot,
    verifying_capabilities,
)
from planner_declaration import PlannerDeclaration

EXECUTING_ACTIONS = frozenset({"PROPOSE", "OBSERVE"})
Verify = Callable[[Mapping[str, str]], Any]
FALLBACK_LANGUAGE = "en-IN"
VERDICT_LINE_KEYS = {
    "VERIFIED": "verdict.verified.line",
    "NOT_VERIFIED": "verdict.not_verified.line",
    "INDETERMINATE": "verdict.indeterminate.line",
    "CONFLICTING": "verdict.conflicting.line",
    "NO_CHANGE": "verdict.no_change.line",
}


def verdict_line(declaration: PlannerDeclaration, verdict: str, language: str = FALLBACK_LANGUAGE, script: str = "native") -> str:
    """The plain line of a verdict in the owner's language and script, from the declaration's own texts (the romanised line from its guards, as the
    guard lines are). A declaration that holds no such text, or a language it has no line for, falls back to English; never to a guess."""
    verdict = verdict if verdict in VERDICT_LINE_KEYS else INDETERMINATE
    key = VERDICT_LINE_KEYS[verdict]
    if script == "romanised" and language != FALLBACK_LANGUAGE:
        romanised = (declaration.guards.get("romanisedLines") or {}).get(key, {}).get(language)
        if romanised:
            return str(romanised)
    by_language = declaration.texts.get(key) or {}
    return str(by_language.get(language) or by_language.get(FALLBACK_LANGUAGE) or MEANINGS[verdict])


@dataclass(frozen=True)
class StepVerification:
    step_index: int
    capability_id: str
    verifier_ids: tuple[str, ...]
    completed: bool
    verdict: str
    line: str
    slot: Mapping[str, Any]


REGISTRATION_TOOL = "proposal.register"


def _ran(tools: Any) -> bool:
    """A tool really ran. Registering a proposal, or a refused call, is not an execution: only the approved real-work path executes."""
    return any(
        isinstance(item, Mapping)
        and item.get("tool") != REGISTRATION_TOOL
        and not str(item.get("outcome", "")).startswith(("REFUSED", "REGISTERED"))
        for item in (tools if isinstance(tools, (list, tuple)) else ())
    )


def executed_capability(record: Mapping[str, Any]) -> str | None:
    """The capability a step really executed: a non-registration tool ran and the step was not stopped."""
    capability = record.get("capability")
    if record.get("action") not in EXECUTING_ACTIONS or record.get("stop") is not None or not _ran(record.get("toolsCalled")):
        return None
    return str(capability["capabilityId"]) if isinstance(capability, Mapping) and capability.get("capabilityId") else None


def _refs(run_id: str, index: int, capability_id: str) -> tuple[str, str]:
    return f"{run_id}:{index}", f"{run_id}:{index}:{capability_id}"


def _ask(verify: Verify, verifier: str, run_id: str, record: Mapping[str, Any], capability_id: str, used: list[Any]) -> Any:
    """The verdict result for the request just made, or None. A result is accepted only when it is a `BoundVerdict` whose references equal this
    request's, and only once: a bare result, a result for another claim or execution, and a result already used for another request are refused."""
    index = int(record["stepIndex"])
    execution_ref, claim_ref = _refs(run_id, index, capability_id)
    request = {"executionRef": execution_ref, "capabilityId": verifier, "target": capability_id, "claimRef": claim_ref}
    try:
        answer = verify(request)
    except Exception:
        return None
    if not isinstance(answer, BoundVerdict) or answer.claim_ref != claim_ref or answer.execution_ref != execution_ref:
        return None
    if any(answer.result is earlier for earlier in used):
        return None
    used.append(answer.result)
    return answer.result


def verify_executions(
    declaration: PlannerDeclaration,
    records: Sequence[Mapping[str, Any]],
    verify: Verify | None,
    *,
    offered: Collection[str] | None = None,
    language: str = FALLBACK_LANGUAGE,
    script: str = "native",
) -> dict[int, StepVerification]:
    """One verification per executed step that has a declared verifier, by step index. `offered` limits the verifiers to the discovered, eligible
    ones; a verifier that is not offered, or no `verify` at all, is INDETERMINATE and completes nothing. The verdict line is in the owner's language."""
    found: dict[int, StepVerification] = {}
    used: list[Any] = []
    for record in records:
        capability_id = executed_capability(record)
        verifiers = () if capability_id is None else tuple(verifying_capabilities(declaration, capability_id))
        if capability_id is None or not verifiers:
            continue
        results = [
            _ask(verify, verifier, str(record["runId"]), record, capability_id, used)
            if verify is not None and (offered is None or verifier in offered)
            else None
            for verifier in verifiers
        ]
        completions = [complete_on_result(result) for result in results]
        pending = next((index for index, item in enumerate(completions) if not item.completed), None)
        shown = completions[0] if pending is None else completions[pending]
        execution_ref, claim_ref = _refs(str(record["runId"]), int(record["stepIndex"]), capability_id)
        slot = {
            **verdict_slot(results[0] if pending is None else results[pending]),
            "claimRef": claim_ref,
            "executionRef": execution_ref,
        }
        found[int(record["stepIndex"])] = StepVerification(
            int(record["stepIndex"]),
            capability_id,
            verifiers,
            pending is None,
            shown.verdict,
            verdict_line(declaration, shown.verdict, language, script),
            slot,
        )
    return found


__all__ = [
    "EXECUTING_ACTIONS",
    "VERDICT_LINE_KEYS",
    "StepVerification",
    "executed_capability",
    "verdict_line",
    "verify_executions",
]

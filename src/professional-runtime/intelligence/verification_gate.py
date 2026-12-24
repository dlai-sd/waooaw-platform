"""The verification gate of the loop: it reads only a verdict result, and a step is complete only on VERIFIED."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052)
# Constitutional basis: C-059 (Implementation Traceability)
#
# The Professional Runtime image carries no adapter contract, so the five verdict values and the schema id are duplicated here and an equality test
# keeps them equal to `runtime_contract.verification`. The model's own words never complete a step; the platform records the verdict, not this
# module. A result that is not of the schema, or a verdict outside the five, is INDETERMINATE and completes nothing.

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from intelligence.reasoning_contract import canonical_digest
from planner_declaration import PlannerDeclaration

VERDICT_SCHEMA = "waooaw.verdict/v1"
VERIFIED = "VERIFIED"
NOT_VERIFIED = "NOT_VERIFIED"
INDETERMINATE = "INDETERMINATE"
CONFLICTING = "CONFLICTING"
NO_CHANGE = "NO_CHANGE"
VERDICTS = (VERIFIED, NOT_VERIFIED, INDETERMINATE, CONFLICTING, NO_CHANGE)
MEANINGS = {
    VERIFIED: "I checked and it is done: what I did can be seen as intended.",
    NOT_VERIFIED: "I checked and it is not done: what I did cannot be seen.",
    INDETERMINATE: "I could not tell whether it is done, so I am not calling it done.",
    CONFLICTING: "I checked and what is there differs from what was meant, so I am not calling it done.",
    NO_CHANGE: "I checked and nothing changed, so there was nothing to do.",
}
_RESULT_KEYS = frozenset({"schema", "verdict", "observedAt", "evidenceRefs", "note"})


@dataclass(frozen=True)
class Completion:
    completed: bool
    verdict: str
    line: str
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class BoundVerdict:
    """A verdict result together with the references of the request it answers. The closed `waooaw.verdict/v1` document carries no reference, so
    the runtime binds correspondence at the call: this wrapper is the runtime's own type, never part of the contract."""

    claim_ref: str
    execution_ref: str
    result: Any


def _valid_observation(value: Any) -> bool:
    """A VERIFIED verdict is a real observation: a timezone-aware instant that is not in the future."""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        at = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return at.tzinfo is not None and at <= datetime.now(timezone.utc) + timedelta(minutes=5)


def read_verdict(raw: Any) -> tuple[str, tuple[str, ...]]:
    """The verdict and evidence ids of a result; anything that is not a well-formed `waooaw.verdict/v1`, or a VERIFIED
    without evidence ids and a valid `observedAt`, is INDETERMINATE."""
    if not isinstance(raw, Mapping) or set(raw) != _RESULT_KEYS or raw.get("schema") != VERDICT_SCHEMA:
        return INDETERMINATE, ()
    refs = raw.get("evidenceRefs")
    if raw.get("verdict") not in VERDICTS or not isinstance(refs, list) or not all(isinstance(ref, str) for ref in refs):
        return INDETERMINATE, ()
    verdict = str(raw["verdict"])
    if verdict == VERIFIED and not (refs and all(ref.strip() for ref in refs) and _valid_observation(raw.get("observedAt"))):
        return INDETERMINATE, ()
    return verdict, tuple(refs)


def complete_on_result(result: Any) -> Completion:
    """Completion only on VERIFIED. Nothing but a verdict result is read: not a claim, not the model's words."""
    verdict, refs = read_verdict(result)
    return Completion(verdict == VERIFIED, verdict, MEANINGS[verdict], refs)


def verdict_slot(result: Any) -> dict[str, Any]:
    """The turn record's verdict slot: the verdict, the evidence ids and the digest of the note, never the note."""
    verdict, refs = read_verdict(result)
    note = result.get("note") if isinstance(result, Mapping) else None
    return {
        "schema": VERDICT_SCHEMA,
        "verdict": verdict,
        "evidenceRefs": list(refs),
        "noteDigest": canonical_digest(note) if isinstance(note, str) and note else None,
    }


def verifying_capabilities(declaration: PlannerDeclaration, capability_id: str) -> list[str]:
    """The capabilities the declaration marks `verifies: <capability_id>`: what the loop proposes after an execution of that capability."""
    return sorted(item.capability_id for item in declaration.capabilities.values() if item.verifies == capability_id)


def to_verify(declaration: PlannerDeclaration, executed: Sequence[str]) -> list[str]:
    """Verifying capabilities to propose after the executions of a run, once each, in order."""
    found: list[str] = []
    for capability_id in executed:
        for verifier in verifying_capabilities(declaration, capability_id):
            if verifier not in found:
                found.append(verifier)
    return found


__all__ = [
    "MEANINGS",
    "VERDICTS",
    "VERDICT_SCHEMA",
    "BoundVerdict",
    "Completion",
    "complete_on_result",
    "read_verdict",
    "to_verify",
    "verdict_slot",
    "verifying_capabilities",
]

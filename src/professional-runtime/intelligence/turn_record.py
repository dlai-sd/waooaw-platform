"""The turn record `waooaw.turn-record/v1`: one immutable, replayable line per step, with digests and identifiers only."""

# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §5.3 (R031)
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §3 V7
# Constitutional basis: C-059 (Implementation Traceability)
#
# The binding carries the full eleven-element shape of the version-binding record now, with every element the admission cannot supply set to null
# and `bindingCompleteness` ADMISSION_ONLY, so completing it later changes values and never the schema. The learning slots (lessons, corrections,
# learnedFrom) and the verdict slot are empty-capable. No owner text, no prompt, no completion and no PII is ever kept: only digests and ids.

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from intelligence.reasoning_contract import canonical_digest
from trial_planner import GateVerdict, ProposedStep, assert_no_text_keys, parse_proposal

SCHEMA = "waooaw.turn-record/v1"
ADMISSION_ONLY = "ADMISSION_ONLY"
FULL = "FULL"
BINDING_ELEMENTS = (
    "professionalTypeId",
    "professionalVersion",
    "admissionContentDigest",
    "artifactDigest",
    "policyVersion",
    "promptLayerPins",
    "domainBlockPins",
    "contextSchemaVersion",
    "toolRegistryDigest",
    "modelProfile",
    "costPolicyVersion",
)
RECORD_KEYS = frozenset(
    {
        "schema",
        "runId",
        "stepIndex",
        "typeId",
        "version",
        "adapterDigest",
        "manifestDigest",
        "skillVersions",
        "promptLayerPins",
        "modelRoute",
        "requestDigest",
        "proposalDigest",
        "action",
        "gate",
        "ceVerdict",
        "reservation",
        "toolsCalled",
        "saw",
        "concluded",
        "verification",
        "latencyMs",
        "outcome",
        "binding",
        "lessons",
        "corrections",
        "learnedFrom",
        "verdict",
        "discovery",
    }
)


def build_binding(**known: Any) -> dict[str, Any]:
    """All eleven elements; one the admission cannot supply is null. `bindingCompleteness` stays ADMISSION_ONLY until the full record exists."""
    unknown = set(known) - set(BINDING_ELEMENTS) - {"bindingCompleteness"}
    if unknown:
        raise ValueError("TURN_RECORD_BINDING_ELEMENT_UNKNOWN")
    binding: dict[str, Any] = {name: known.get(name) for name in BINDING_ELEMENTS}
    binding["bindingCompleteness"] = known.get("bindingCompleteness", ADMISSION_ONLY)
    return binding


def build_turn_record(
    planner_record: Mapping[str, Any],
    *,
    binding: Mapping[str, Any],
    model_route: Mapping[str, str] | None = None,
    skill_versions: Sequence[str] = (),
    prompt_layer_pins: Sequence[Mapping[str, str]] = (),
    request_digest: str | None = None,
    proposal_digest: str | None = None,
    reservation_id: str | None = None,
    ce_verdict: str | None = None,
    verification: str | None = None,
    latency_ms: int = 0,
    lessons: Sequence[Mapping[str, Any]] = (),
    corrections: Sequence[Mapping[str, Any]] = (),
    learned_from: Sequence[str] = (),
    verdict: Mapping[str, Any] | None = None,
    discovery: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """The turn record of one planner step. The planner record already holds ids and enumerations only; this adds the binding, the digests of the
    request and the proposal, and the model route."""
    spend = planner_record.get("spend") or {}
    gate = planner_record.get("gate") or {}
    stop = planner_record.get("stop")
    stop_reason = stop.get("reason") if isinstance(stop, Mapping) else None
    record: dict[str, Any] = {
        "schema": SCHEMA,
        "runId": planner_record["runId"],
        "stepIndex": planner_record["stepIndex"],
        "typeId": binding.get("professionalTypeId"),
        "version": binding.get("professionalVersion"),
        "adapterDigest": binding.get("artifactDigest"),
        "manifestDigest": binding.get("admissionContentDigest"),
        "skillVersions": list(skill_versions),
        "promptLayerPins": [dict(pin) for pin in prompt_layer_pins],
        "modelRoute": dict(model_route) if model_route else {"provider": None, "model": None},
        "requestDigest": request_digest,
        "proposalDigest": proposal_digest,
        "action": planner_record["action"],
        "gate": {"accepted": stop_reason in (None, "GATE_MET"), "refusals": list(gate.get("refusals", ()))},
        "ceVerdict": ce_verdict,
        "reservation": {
            "id": reservation_id,
            "estimatePaise": int(spend.get("estimatePaise", 0)),
            "settledPaise": int(spend.get("settledPaise", 0)),
        },
        "toolsCalled": list(planner_record.get("toolsCalled", ())),
        "saw": list(planner_record.get("saw", ())),
        "concluded": list(planner_record.get("concluded", ())),
        "verification": verification,
        "latencyMs": int(latency_ms),
        "outcome": stop_reason or "EXECUTED",
        "binding": dict(binding),
        "lessons": [dict(item) for item in lessons],
        "corrections": [dict(item) for item in corrections],
        "learnedFrom": list(learned_from),
        "verdict": dict(verdict) if verdict is not None else None,
        "discovery": [dict(item) for item in discovery],
    }
    assert set(record) == RECORD_KEYS
    assert_no_text_keys(record)
    return record


def proposal_digest(raw: Mapping[str, Any] | None) -> str | None:
    return None if raw is None else canonical_digest(raw)


def replay_decision(
    record: Mapping[str, Any],
    request: Mapping[str, Any],
    proposal: Mapping[str, Any],
    gate_check: Callable[[ProposedStep], GateVerdict] | None = None,
) -> dict[str, Any]:
    """Rebuild the decision from the record and the stored fixtures: the request and proposal must be the ones whose digests the record holds,
    the proposal must parse under schema 2, and, when a gate is given, its verdict must agree with the recorded one."""
    mismatches: list[str] = []
    if canonical_digest(request) != record.get("requestDigest"):
        mismatches.append("REQUEST_DIGEST")
    if canonical_digest(proposal) != record.get("proposalDigest"):
        mismatches.append("PROPOSAL_DIGEST")
    step, shape = parse_proposal(proposal, schema=2)
    if step is None:
        mismatches.extend(shape)
    elif gate_check is not None and gate_check(step).accepted != record["gate"]["accepted"]:
        mismatches.append("GATE_VERDICT")
    return {"matches": not mismatches, "mismatches": mismatches, "action": step.action if step is not None else None}


__all__ = [
    "ADMISSION_ONLY",
    "BINDING_ELEMENTS",
    "FULL",
    "RECORD_KEYS",
    "SCHEMA",
    "build_binding",
    "build_turn_record",
    "proposal_digest",
    "replay_decision",
]

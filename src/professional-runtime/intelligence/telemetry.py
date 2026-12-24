# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-26
# Constitutional basis: C-059 (Implementation Traceability)
"""Telemetry of the employed loop: per-professional, per-version metrics and the ten operator answers of one turn, as ids and digests only.

Every value that leaves this module passes `safe_id`: a short identifier of letters, digits and `_ . : - /`. Anything else (an address, a phone
number, a sentence, a secret with other characters) is dropped, so personal text cannot reach a log line, a metric label or the trace by being
carried in a field. Nothing here reads an owner's words, a prompt or a completion.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from typing import Any

from tool_catalogue import CREDENTIAL_LOOKING

logger = logging.getLogger(__name__)

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}(@[0-9]+(\.[0-9]+){0,2})?$")
_SECRET_WORDS = re.compile(r"(?i)(^(sk|pk|rk)-|^AKIA[0-9A-Z]{8,}|secret|token|passw|api[_-]?key|bearer|private|credential)")
_LONG_TOKEN = re.compile(r"[A-Za-z0-9+/=_-]{40,}")
_HEX = re.compile(r"(sha256:)?[0-9a-f]{40,}")
UNKNOWN = "UNKNOWN"
STOPPED_REASONS = frozenset({"EMERGENCY_STOP", "KILL_SWITCH", "PLANNER_SWITCH_OFF", "STOP_UNKNOWN"})
FAILED_REASONS = frozenset({"TIMEOUT", "TOOL_FAILED", "ESTIMATE_UNAVAILABLE"})
EXECUTED_REASONS = frozenset({"EXECUTED", "GATE_MET"})
_TOOL_KEYS = ("tool", "toolId", "name", "capabilityId", "status")


def _credential_like(value: str) -> bool:
    """Anything that looks like a credential is never an identifier here: the runtime's own pattern, secret-looking words and long tokens."""
    if CREDENTIAL_LOOKING.search(value) or _SECRET_WORDS.search(value):
        return True
    return _LONG_TOKEN.search(value) is not None and _HEX.fullmatch(value) is None


def safe_id(value: Any) -> str | None:
    """The value when it is a plain identifier or digest and does not look like a credential, else None."""
    return value if isinstance(value, str) and _ID.fullmatch(value) and not _credential_like(value) else None


def label(value: Any) -> str:
    return safe_id(value) or UNKNOWN


def outcome_kind(outcome: Any) -> str:
    """EXECUTED, STOPPED (a stop or switch), FAILED (a timeout or tool failure) or WAITED (anything else the loop paused for)."""
    if outcome in EXECUTED_REASONS:
        return "EXECUTED"
    if outcome in STOPPED_REASONS:
        return "STOPPED"
    if outcome in FAILED_REASONS:
        return "FAILED"
    return "WAITED"


@dataclass(frozen=True)
class OperatorAnswers:
    """The ten answers of SD-26 about one turn step."""

    tenant_id: str | None
    relationship_id: str | None
    turn_ref: str | None
    professional_version: dict[str, Any]
    adapter_and_skill_versions: dict[str, Any]
    model_route: dict[str, Any]
    context_references: list[str]
    proposed_decision: dict[str, Any]
    ce_verdict: str | None
    reservation_and_metering: dict[str, Any]
    executed: list[dict[str, str]]
    verification: str | None
    reason: dict[str, Any]
    step_index: int | None = None
    prompt_layers: list[dict[str, str]] = field(default_factory=list)
    stop_boundary_index: int | None = None
    verifier_verdict: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _layers(binding: Mapping[str, Any]) -> list[dict[str, str]]:
    """Name, version and digest of each pinned prompt layer; a pin without all three identifiers is left out."""
    layers: list[dict[str, str]] = []
    for pin in binding.get("promptLayerPins") or ():
        if isinstance(pin, Mapping):
            found = {key: safe_id(pin.get(key)) for key in ("name", "version", "digest")}
            if all(found.values()):
                layers.append({key: str(value) for key, value in found.items()})
    return layers[:16]


def _verdict(record: Mapping[str, Any]) -> dict[str, Any] | None:
    """The verdict slot as the verdict, the evidence ids and the note digest; never the note."""
    slot = record.get("verdict")
    if not isinstance(slot, Mapping):
        return None
    return {
        "verdict": safe_id(slot.get("verdict")),
        "evidenceRefs": _ids(slot.get("evidenceRefs")),
        "noteDigest": safe_id(slot.get("noteDigest")),
    }


def _ids(items: Any) -> list[str]:
    return [found for found in (safe_id(item) for item in (items if isinstance(items, (list, tuple)) else ())) if found]


def _references(record: Mapping[str, Any]) -> list[str]:
    found: list[str] = []
    for entry in record.get("saw", ()) or ():
        if isinstance(entry, Mapping):
            found.extend(ref for ref in (safe_id(entry.get(key)) for key in ("evidenceRef", "evidence_ref", "ref")) if ref)
    for entry in record.get("concluded", ()) or ():
        if isinstance(entry, Mapping):
            found.extend(ref for ref in (safe_id(entry.get(key)) for key in ("evidenceRef", "evidence_ref", "ref")) if ref)
    return list(dict.fromkeys(found))


def _executed(record: Mapping[str, Any]) -> list[dict[str, str]]:
    tools: list[dict[str, str]] = []
    for entry in record.get("toolsCalled", ()) or ():
        if isinstance(entry, Mapping):
            tools.append({key: value for key in _TOOL_KEYS if (value := safe_id(entry.get(key))) is not None})
    return tools


def operator_answers(
    record: Mapping[str, Any],
    *,
    tenant_id: str | None = None,
    relationship_id: str | None = None,
    turn_ref: str | None = None,
) -> OperatorAnswers:
    """The ten answers from one turn record (`waooaw.turn-record/v1`) and the scope the Founder asked about. Ids and digests only."""
    binding: Mapping[str, Any] = record["binding"] if isinstance(record.get("binding"), Mapping) else {}
    reservation: Mapping[str, Any] = record["reservation"] if isinstance(record.get("reservation"), Mapping) else {}
    route: Mapping[str, Any] = record["modelRoute"] if isinstance(record.get("modelRoute"), Mapping) else {}
    decision = record.get("action")
    outcome = record.get("outcome")
    return OperatorAnswers(
        tenant_id=safe_id(tenant_id),
        relationship_id=safe_id(relationship_id),
        turn_ref=safe_id(turn_ref),
        professional_version={
            "typeId": safe_id(record.get("typeId")),
            "version": safe_id(record.get("version")),
            "admissionContentDigest": safe_id(record.get("manifestDigest")),
            "bindingCompleteness": safe_id(binding.get("bindingCompleteness")),
        },
        adapter_and_skill_versions={
            "adapterDigest": safe_id(record.get("adapterDigest")),
            "skillVersions": _ids(record.get("skillVersions")),
        },
        model_route={"provider": safe_id(route.get("provider")), "model": safe_id(route.get("model"))},
        context_references=_references(record),
        proposed_decision={
            "action": safe_id(decision),
            "requestDigest": safe_id(record.get("requestDigest")),
            "proposalDigest": safe_id(record.get("proposalDigest")),
        },
        ce_verdict=safe_id(record.get("ceVerdict")),
        reservation_and_metering={
            "reservationId": safe_id(reservation.get("id")),
            "estimatePaise": _whole(reservation.get("estimatePaise")),
            "settledPaise": _whole(reservation.get("settledPaise")),
        },
        executed=_executed(record),
        verification=safe_id(record.get("verification")),
        reason={"outcome": safe_id(outcome), "kind": outcome_kind(outcome)},
        step_index=_whole(record.get("stepIndex")) if type(record.get("stepIndex")) is int else None,
        prompt_layers=_layers(binding),
        stop_boundary_index=(
            _whole(record.get("stepIndex")) if outcome in STOPPED_REASONS and type(record.get("stepIndex")) is int else None
        ),
        verifier_verdict=_verdict(record),
    )


def _whole(value: Any) -> int:
    return value if type(value) is int and value >= 0 else 0


class ProfessionalMetrics:
    """Counters per professional type and version. Labels are identifiers only; a label that is not one reads UNKNOWN."""

    def __init__(self) -> None:
        self._turns: Counter[tuple[str, str, str]] = Counter()
        self._paise: Counter[tuple[str, str]] = Counter()

    def observe(self, record: Mapping[str, Any]) -> None:
        type_id, version = label(record.get("typeId")), label(record.get("version"))
        self._turns[(type_id, version, outcome_kind(record.get("outcome")))] += 1
        reservation = record.get("reservation")
        settled = reservation.get("settledPaise") if isinstance(reservation, Mapping) else 0
        self._paise[(type_id, version)] += _whole(settled)

    def snapshot(self) -> dict[str, Any]:
        return {
            "turns": [{"typeId": t, "version": v, "outcome": o, "count": n} for (t, v, o), n in sorted(self._turns.items())],
            "settledPaise": [{"typeId": t, "version": v, "paise": n} for (t, v), n in sorted(self._paise.items())],
        }


_LOGGED_ACTIONS = {name: name for name in ("OBSERVE", "ASK", "PROPOSE", "WAIT", "CELEBRATE", "ESCALATE", "PLAN")}


def log_turn(record: Mapping[str, Any], metrics: ProfessionalMetrics | None = None) -> None:
    """One log line per turn step: the decision kind and the outcome kind, both from closed sets. The professional type and version are
    counted in the metrics and shown by the operator trace, never written from the record into a log line."""
    if metrics is not None:
        metrics.observe(record)
    logger.info(
        "professional turn action=%s outcome=%s",
        _LOGGED_ACTIONS.get(str(record.get("action")), UNKNOWN),
        outcome_kind(record.get("outcome")),
    )


__all__ = [
    "OperatorAnswers",
    "ProfessionalMetrics",
    "label",
    "log_turn",
    "operator_answers",
    "outcome_kind",
    "safe_id",
]

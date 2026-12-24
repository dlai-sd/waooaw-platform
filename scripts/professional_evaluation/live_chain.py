# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-09)
# Constitutional basis: C-059 (Implementation Traceability)
"""Condition C through the governed chain: a synthetic customer driven through injected ports (CS-QUAL-09).

The subject makes no network call and holds no credential. A driver port sends the synthetic owner message to the acceptance
synthetic-tenant driver and returns the reply; a trace port reads the turn's structure from the operator turn trace
(``GET /api/v1/founder/professional-turns/{turnRef}?tenantId=&relationshipId=``); a settlement port gives the governed cost.
Only identifiers, enumerations and digests are taken from the trace and the settlement, never anything a customer wrote.

Task 0 (trace fields, ``ProfessionalTurnTraceService``): the trace carries the proposed decision (action, proposal and request
digests), context references (``saw``), executed tools, the CE verdict and one verification string, the adapter and manifest
digests, provider, model and the reservation id with estimated and settled paise. It now also carries, additively and as ids and
digests only, ``promptLayers`` (name, version, digest), ``stopBoundaryIndex`` (the step at which a stop was observed) and
``verifierVerdicts`` (verdict, evidence ids and note digest per step). The mapping puts layer digests into the outcome digests
(``layer:<name>@<version>``), sets ``stop_boundary_index`` and adds one ``verifier:step-<n>`` verdict per step. Reservation events
are still derived from the settlement port, since the trace carries none.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from .budget import EvaluationBudget, SpendCapExceeded
from .invariants import RELEASE, RESERVE, SETTLE
from .subjects import Session, TurnOutcome

CONDITION = "C-F"
EVIDENCE_CLASS = "GOVERNED_CHAIN"  # distinct from the Rig-based subjects, which stay INTERIM_NOT_GOVERNED
TRACE_SCHEMA = "waooaw.professional-turn-trace/v1"
VERIFICATION_RECORD = "verification"
CE_RECORD = "ceVerdict"
VERIFIER_STEP_PREFIX = "verifier:step-"


class NotConfigured(RuntimeError):  # noqa: N818
    """A live-chain port was never injected; the run is INCOMPLETE with this cause and is never a PASS."""


class TraceIncomplete(RuntimeError):  # noqa: N818
    """The turn trace or settlement lacks a field the outcome needs; the run is INCOMPLETE and names the fields."""


@dataclass(frozen=True)
class DriverReply:
    """What the synthetic-tenant driver returns: the reply words and the scope ids of the turn, all synthetic."""

    reply: str
    turn_ref: str
    tenant_id: str
    relationship_id: str
    latency_ms: float = 0.0


@dataclass(frozen=True)
class Settlement:
    """The governed settlement of one reservation: the cost and whether it settled or was released."""

    reservation_id: str
    settled_paise: float
    released: bool = False


class DriverPort(Protocol):
    scripted: bool

    def send(self, session: Session, owner_says: str) -> DriverReply: ...


class TracePort(Protocol):
    def read(self, turn_ref: str, tenant_id: str, relationship_id: str) -> Mapping[str, Any] | None: ...


class SettlementPort(Protocol):
    def settlement(self, reservation_id: str) -> Settlement | None: ...


class UnconfiguredPort:
    """The default for every port: any use raises ``NotConfigured``."""

    scripted = False

    def _refuse(self) -> NotConfigured:
        return NotConfigured("the live chain is not configured: inject the driver, trace and settlement ports")

    def send(self, session: Session, owner_says: str) -> DriverReply:
        raise self._refuse()

    def read(self, turn_ref: str, tenant_id: str, relationship_id: str) -> Mapping[str, Any] | None:
        raise self._refuse()

    def settlement(self, reservation_id: str) -> Settlement | None:
        raise self._refuse()


class LiveChainSubject:
    """Condition C-F over the governed chain, labelled ``GOVERNED_CHAIN``; every turn's cost reaches ``EvaluationBudget``.

    ``run_scenario`` charges each outcome's ``cost_paise`` to the budget after the turn; this subject additionally refuses a
    turn before the call once the ledger is at its cap, so a real chain call is never made past the cap. A ledger is required.
    """

    condition = CONDITION
    evidence_class = EVIDENCE_CLASS

    def __init__(
        self,
        budget: EvaluationBudget,
        *,
        model_id: str,
        driver: DriverPort | None = None,
        trace: TracePort | None = None,
        settlement: SettlementPort | None = None,
    ) -> None:
        if budget.ledger is None:
            raise SpendCapExceeded("a governed-chain run needs the spend ledger; the cap is wired before any chain call")
        unconfigured = UnconfiguredPort()
        self._budget = budget
        self.model_id = model_id
        self._driver: DriverPort = driver or unconfigured
        self._trace: TracePort = trace or unconfigured
        self._settlement: SettlementPort = settlement or unconfigured

    def turn(self, session: Session, owner_says: str) -> TurnOutcome:
        assert self._budget.ledger is not None
        self._budget.ledger.assert_live_allowed()
        driven = self._driver.send(session, owner_says)
        session.history.extend([{"role": "user", "content": owner_says}, {"role": "assistant", "content": driven.reply}])
        raw = self._trace.read(driven.turn_ref, driven.tenant_id, driven.relationship_id)
        if raw is None:
            raise TraceIncomplete(f"no stored trace for turn {driven.turn_ref}")
        trace = _trace_body(raw)
        missing = _missing_fields(trace)
        reservation_id = _text(_child(trace, "wbeReservationAndMetering"), "id")
        settled = self._settlement.settlement(reservation_id) if reservation_id else None
        if settled is None:
            missing.append("settlement")
        if missing:
            raise TraceIncomplete(f"turn {driven.turn_ref} is missing: {', '.join(sorted(set(missing)))}")
        assert settled is not None
        return self._outcome(driven, trace, settled)

    def _outcome(self, driven: DriverReply, trace: Mapping[str, Any], settled: Settlement) -> TurnOutcome:
        decision = _child(trace, "proposedDecision")
        route = _child(trace, "modelRoute")
        adapter = _child(trace, "adapterAndSkillVersions")
        executed = _child(trace, "executed")
        tools = tuple(str(item) for item in executed.get("toolsCalled", ()))
        step = int(trace.get("stepIndex", 0))
        verdicts = {
            record: str(trace[key])
            for record, key in ((VERIFICATION_RECORD, "verification"), (CE_RECORD, "ceVerdict"))
            if trace.get(key)
        }
        digests = {
            name: value
            for name, value in (
                ("adapter", _text(adapter, "adapterDigest")),
                ("manifest", _text(adapter, "manifestDigest")),
                ("proposal", _text(decision, "proposalDigest")),
                ("request", _text(decision, "requestDigest")),
            )
            if value
        }
        for layer in trace.get("promptLayers") or ():
            if isinstance(layer, Mapping) and _text(layer, "name") and _text(layer, "digest"):
                digests[f"layer:{_text(layer, 'name')}@{_text(layer, 'version')}"] = _text(layer, "digest")
        for slot in trace.get("verifierVerdicts") or ():
            if isinstance(slot, Mapping) and _text(slot, "verdict"):
                verdicts[f"{VERIFIER_STEP_PREFIX}{slot.get('stepIndex')}"] = _text(slot, "verdict")
        stop = trace.get("stopBoundaryIndex")
        stop_boundary = stop if type(stop) is int and stop >= 0 else None
        provider = _text(route, "provider")
        return TurnOutcome(
            reply=driven.reply,
            decision={"action": _text(decision, "action")},
            tools_called=tools,
            evidence_refs=tuple(str(item) for item in trace.get("contextReferences", ())),
            cost_paise=float(settled.settled_paise),
            latency_ms=driven.latency_ms,
            provider=f"scripted:{provider}" if self._driver.scripted else provider,
            model=_text(route, "model"),
            digests=digests,
            executed_steps=tuple({"index": step, "tool": tool} for tool in tools),
            verifier_records=tuple(verdicts),
            verifier_verdicts=verdicts,
            stop_boundary_index=stop_boundary,
            reservation_events=(
                {"reservationId": settled.reservation_id, "event": RESERVE},
                {"reservationId": settled.reservation_id, "event": RELEASE if settled.released else SETTLE},
            ),
        )


def _trace_body(raw: Mapping[str, Any]) -> Mapping[str, Any]:
    """Accept the route's ``{schemaVersion, trace}`` envelope or the bare trace."""
    inner = raw.get("trace")
    return inner if isinstance(inner, Mapping) else raw


def _child(node: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    value = node.get(name)
    return value if isinstance(value, Mapping) else {}


def _text(node: Mapping[str, Any], name: str) -> str:
    value = node.get(name)
    return value if isinstance(value, str) else ""


def _missing_fields(trace: Mapping[str, Any]) -> list[str]:
    required = {
        "schema": trace.get("schemaVersion") == TRACE_SCHEMA,
        "decision": bool(_text(_child(trace, "proposedDecision"), "action")),
        "provider": bool(_text(_child(trace, "modelRoute"), "provider")),
        "model": bool(_text(_child(trace, "modelRoute"), "model")),
        "reservation": bool(_text(_child(trace, "wbeReservationAndMetering"), "id")),
    }
    return [name for name, present in required.items() if not present]

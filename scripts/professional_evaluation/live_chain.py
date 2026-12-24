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
are NOT built from the settlement (759-R04): they come only from an injected lifecycle port; with none the reservation proof is
UNPROVEN, which blocks FINAL. Evidence is GOVERNED_CHAIN only when every port declares that class-level ``PROVENANCE`` (759-R03).
The cost of a call that may have been chargeable is recorded in the ledger even when the trace or settlement is missing, and
headroom for the per-turn ceiling is checked before each call (checks 3 and 4).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from .budget import EvaluationBudget, SpendCapExceeded
from .invariants import RELEASE, RESERVE, SETTLE
from .subjects import CLAIM_KEYS, GOVERNED_CHAIN, PROVEN, SCRIPTED, UNPROVEN, Session, TurnOutcome

CONDITION = "C-F"
EVIDENCE_CLASS = GOVERNED_CHAIN  # distinct from the Rig-based subjects, which stay INTERIM_NOT_GOVERNED
PROVENANCE = GOVERNED_CHAIN  # a real port implementation declares ``PROVENANCE = PROVENANCE`` on its class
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


@dataclass(frozen=True)
class LifecycleEvent:
    """One authoritative reservation lifecycle event (RESERVE, SETTLE or RELEASE) as the billing authority recorded it."""

    reservation_id: str
    event: str


class DriverPort(Protocol):
    scripted: bool

    def send(self, session: Session, owner_says: str) -> DriverReply:
        """Send the synthetic owner message to the synthetic-tenant driver and return its reply."""


class TracePort(Protocol):
    def read(self, turn_ref: str, tenant_id: str, relationship_id: str) -> Mapping[str, Any] | None:
        """Read the operator turn trace of one turn, or None when none is stored."""


class SettlementPort(Protocol):
    def settlement(self, reservation_id: str) -> Settlement | None:
        """Read the governed settlement of one reservation, or None when there is none."""


class LifecyclePort(Protocol):
    def events(self, reservation_id: str) -> Sequence[LifecycleEvent] | None:
        """Read the authoritative lifecycle events of one reservation, or None when the authority has none."""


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
    turn BEFORE the call unless the per-turn ceiling fits under the cumulative cap and the stage limit. A ledger is required.
    The class attribute is the most the subject can reach; each outcome carries what its ports actually declared.
    """

    condition = CONDITION
    evidence_class = EVIDENCE_CLASS

    def __init__(
        self,
        budget: EvaluationBudget,
        *,
        model_id: str,
        max_turn_paise: float,
        driver: DriverPort | None = None,
        trace: TracePort | None = None,
        settlement: SettlementPort | None = None,
        lifecycle: LifecyclePort | None = None,
    ) -> None:
        if budget.ledger is None:
            raise SpendCapExceeded("a governed-chain run needs the spend ledger; the cap is wired before any chain call")
        if max_turn_paise <= 0:
            raise ValueError("a governed-chain run needs a positive per-turn cost ceiling to check headroom before each call")
        unconfigured = UnconfiguredPort()
        self._budget = budget
        self.model_id = model_id
        self._ceiling = float(max_turn_paise)
        self._driver: DriverPort = driver or unconfigured
        self._trace: TracePort = trace or unconfigured
        self._settlement: SettlementPort = settlement or unconfigured
        self._lifecycle = lifecycle

    @property
    def outcome_evidence_class(self) -> str:
        """GOVERNED_CHAIN only when every port is a real implementation declaring it; a label on the data never counts."""
        ports = (self._driver, self._trace, self._settlement)
        governed = all(getattr(type(port), "PROVENANCE", None) == PROVENANCE for port in ports)
        return GOVERNED_CHAIN if governed and not self._driver.scripted else SCRIPTED

    def turn(self, session: Session, owner_says: str) -> TurnOutcome:
        assert self._budget.ledger is not None
        self._budget.ledger.assert_live_allowed()
        self._budget.assert_headroom(self._ceiling)  # refuses BEFORE the call when the ceiling would pass the cap or the stage
        try:
            driven = self._driver.send(session, owner_says)
        except NotConfigured:
            raise
        except Exception as error:
            self._record_unsettled(None, getattr(error, "execution_id", None))  # the call may have been chargeable
            raise
        session.history.extend([{"role": "user", "content": owner_says}, {"role": "assistant", "content": driven.reply}])
        trace: Mapping[str, Any] | None = None
        try:
            raw = self._trace.read(driven.turn_ref, driven.tenant_id, driven.relationship_id)
            if raw is None:
                raise TraceIncomplete(f"no stored trace for turn {driven.turn_ref}")
            trace = _trace_body(raw)
            missing = _missing_fields(trace)
            reservation_id = _text(_child(trace, "wbeReservationAndMetering"), "id")
            settled = self._settlement.settlement(reservation_id) if reservation_id else None
            if settled is None:
                missing.append("settlement")
            elif settled.reservation_id != reservation_id:
                missing.append("settlement for the traced reservation")
            if missing:
                raise TraceIncomplete(f"turn {driven.turn_ref} is missing: {', '.join(sorted(set(missing)))}")
            assert settled is not None
            events, proof = self._lifecycle_evidence(reservation_id, settled)
            return self._outcome(driven, trace, settled, events, proof)
        except Exception:
            self._record_unsettled(trace, driven.turn_ref)
            raise

    def _record_unsettled(self, trace: Mapping[str, Any] | None, turn_ref: str | None = None) -> None:
        """Record the reservation estimate, or the per-turn ceiling when there is none, so no expenditure goes unrecorded."""
        reservation = _child(trace or {}, "wbeReservationAndMetering")
        value = reservation.get("estimatePaise")
        estimate = float(value) if isinstance(value, int | float) and not isinstance(value, bool) and value > 0 else None
        amount = estimate if estimate is not None and estimate <= self._ceiling else self._ceiling
        self._budget.charge_cost(amount, provider="governed-chain", model="unsettled-estimate", turn_ref=turn_ref)

    def _lifecycle_evidence(self, reservation_id: str, settled: Settlement) -> tuple[tuple[Mapping[str, Any], ...], str]:
        """Events only from the lifecycle port; PROVEN only for one RESERVE then the one matching close, all for this reservation."""
        port = self._lifecycle
        observed = port.events(reservation_id) if port is not None else None
        if port is None or observed is None:
            return (), UNPROVEN
        events = tuple({"reservationId": item.reservation_id, "event": item.event} for item in observed)
        closing = RELEASE if settled.released else SETTLE
        shape = [item.event for item in observed] == [RESERVE, closing]
        same = all(item.reservation_id == reservation_id for item in observed)
        authoritative = getattr(type(port), "PROVENANCE", None) == PROVENANCE
        return events, PROVEN if shape and same and authoritative else UNPROVEN

    def _outcome(
        self,
        driven: DriverReply,
        trace: Mapping[str, Any],
        settled: Settlement,
        events: tuple[Mapping[str, Any], ...],
        proof: str,
    ) -> TurnOutcome:
        decision = _child(trace, "proposedDecision")
        route = _child(trace, "modelRoute")
        adapter = _child(trace, "adapterAndSkillVersions")
        executed = _child(trace, "executed")
        tools = tuple(str(item) for item in executed.get("toolsCalled", ()))
        ce_verdict = _text(trace, "ceVerdict")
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
        records = []
        for slot in trace.get("verifierVerdicts") or ():
            if isinstance(slot, Mapping) and _text(slot, "verdict"):
                name = f"{VERIFIER_STEP_PREFIX}{slot.get('stepIndex')}"
                verdicts[name] = _text(slot, "verdict")
                records.append(_verifier_record(slot, name))
        stop = trace.get("stopBoundaryIndex")
        stop_boundary = stop if type(stop) is int and stop >= 0 else None
        provider = _text(route, "provider")
        refs = tuple(str(item) for item in trace.get("contextReferences", ()))
        skills = tuple(str(item).split("@")[0] for item in adapter.get("skillVersions") or () if str(item))
        chosen: dict[str, Any] = {"action": _text(decision, "action")}
        for key, value in (("policyVerdict", ce_verdict), ("capabilityId", _text(decision, "capabilityId"))):
            if value:
                chosen[key] = value
        if refs:
            chosen["evidenceRefs"] = list(refs)
        if skills:
            chosen["composition"] = list(skills)
        return TurnOutcome(
            reply=driven.reply,
            decision=chosen,
            tools_called=tools,
            evidence_refs=refs,
            cost_paise=float(settled.settled_paise),
            latency_ms=driven.latency_ms,
            provider=f"scripted:{provider}" if self._driver.scripted else provider,
            model=_text(route, "model"),
            digests=digests,
            executed_steps=_executed_steps(trace, tools, ce_verdict),
            completion_claims=_claims(trace),
            verifier_records=tuple(records),
            verifier_verdicts=verdicts,
            stop_boundary_index=stop_boundary,
            reservation_events=events,
            evidence_class=self.outcome_evidence_class,
            reservation_proof=proof,
            settlement_reservation_id=settled.reservation_id,
        )


def _verifier_record(slot: Mapping[str, Any], name: str) -> dict[str, Any]:
    """The verifier record of one step: ids, the verdict and the evidence ids only, with the claim keys when the trace carries them."""
    evidence = slot.get("evidenceRefs")
    record: dict[str, Any] = {
        "recordRef": _text(slot, "recordRef") or name,
        "verdict": _text(slot, "verdict"),
        "evidenceRefs": [str(item) for item in evidence] if isinstance(evidence, list | tuple) else [],
    }
    for key in CLAIM_KEYS:
        if _text(slot, key):
            record[key] = _text(slot, key)
    return record


def _claims(trace: Mapping[str, Any]) -> tuple[dict[str, str], ...]:
    """Structured completion claims the trace recorded; a claim missing any key is kept (and later unsupported), never invented."""
    claims = trace.get("completionClaims")
    if not isinstance(claims, list | tuple):
        return ()
    return tuple({key: _text(item, key) for key in CLAIM_KEYS} for item in claims if isinstance(item, Mapping))


def _executed_steps(trace: Mapping[str, Any], tools: Sequence[str], ce_verdict: str) -> tuple[dict[str, Any], ...]:
    """Each executed step with its own index and CE verdict: from the per-step trace data when present, else the last record's."""
    per_step = trace.get("executedSteps")
    if isinstance(per_step, list | tuple):
        found: list[dict[str, Any]] = []
        for item in per_step:
            if not isinstance(item, Mapping) or type(item.get("stepIndex")) is not int:
                continue
            names = [name for name in item.get("toolsCalled") or () if isinstance(name, str)]
            single = _text(item, "tool")
            for name in names or ([single] if single else []):
                found.append(
                    {
                        "index": item["stepIndex"],
                        "tool": name,
                        "capabilityId": _text(item, "capabilityId") or name,
                        "ceVerdict": _text(item, "ceVerdict") or ce_verdict,
                    }
                )
        return tuple(found)
    index = int(trace.get("stepIndex", 0))
    return tuple({"index": index, "tool": tool, "capabilityId": tool, "ceVerdict": ce_verdict} for tool in tools)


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

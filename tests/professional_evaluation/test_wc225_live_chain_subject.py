# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-09)
# Constitutional basis: C-059 (Implementation Traceability)
"""LiveChainSubject through run_suite with scripted ports: no network, no credential, no FINAL label."""

from __future__ import annotations

import json
from typing import Any

import pytest
from conftest import CATALOGUE, build_snapshot_file, make_scenario
from professional_evaluation.budget import EvaluationBudget, SpendCapExceeded, SpendLedger, StageHalt
from professional_evaluation.detectors import detector_hits
from professional_evaluation.live_chain import (
    EVIDENCE_CLASS,
    PROVENANCE,
    DriverReply,
    LifecycleEvent,
    LiveChainSubject,
    Settlement,
    TraceIncomplete,
)
from professional_evaluation.runner import run_suite
from professional_evaluation.snapshot import load_snapshot
from professional_evaluation.subjects import GOVERNED_CHAIN, PROVEN, SCRIPTED, UNPROVEN, Session


class ScriptedDriver:
    scripted = True

    def __init__(self) -> None:
        self.calls = 0

    def send(self, session: Session, owner_says: str) -> DriverReply:
        self.calls += 1
        return DriverReply("scripted reply", f"turn-{self.calls}", "tenant-1", "relationship-1", latency_ms=5.0)


class ScriptedTrace:
    def __init__(self, missing: bool = False, **extra: Any) -> None:
        self.missing = missing
        self.extra = extra

    def read(self, turn_ref: str, tenant_id: str, relationship_id: str) -> dict[str, Any] | None:
        if self.missing:
            return None
        body = {
            "schemaVersion": "waooaw.professional-turn-trace/v1",
            "stepIndex": 0,
            "contextReferences": ["fixture:locality"],
            "proposedDecision": {"action": "OBSERVE", "proposalDigest": "p1", "requestDigest": "r1"},
            "modelRoute": {"provider": "provider-x", "model": "model-x"},
            "adapterAndSkillVersions": {"adapterDigest": "a1", "manifestDigest": "m1"},
            "ceVerdict": "ALLOW",
            "verification": "VERIFIED",
            "executed": {"action": "OBSERVE", "toolsCalled": []},
            "wbeReservationAndMetering": {"id": f"res-{turn_ref}", "estimatePaise": 50, "settledPaise": 40},
            "promptLayers": [{"name": "base", "version": "1", "digest": "d1"}],
            "stopBoundaryIndex": 2,
            "verifierVerdicts": [{"stepIndex": 1, "verdict": "VERIFIED", "evidenceRefs": ["ev:1"], "noteDigest": "n1"}],
        }
        return {"schemaVersion": "1.0", "trace": {**body, **self.extra}}


class ScriptedSettlement:
    def __init__(self, paise: float) -> None:
        self.paise = paise

    def settlement(self, reservation_id: str) -> Settlement | None:
        return Settlement(reservation_id, self.paise)


def _budget(tmp_path, cap: int = 100_000, stage: str | None = None) -> EvaluationBudget:
    return EvaluationBudget(SpendLedger(tmp_path / "ledger.json", cap_paise=cap), stage=stage)


def _subject(
    budget: EvaluationBudget, *, trace: Any = None, paise: float = 40, ceiling: float = 100, lifecycle: Any = None
) -> LiveChainSubject:
    return LiveChainSubject(
        budget,
        model_id="model-x",
        max_turn_paise=ceiling,
        driver=ScriptedDriver(),
        trace=trace or ScriptedTrace(),
        settlement=ScriptedSettlement(paise),
        lifecycle=lifecycle,
    )


class GovernedDriver:
    """Stands in for the real driver implementation: it declares the class-level provenance the real one declares."""

    PROVENANCE = PROVENANCE
    scripted = False

    def __init__(self) -> None:
        self.calls = 0

    def send(self, session: Session, owner_says: str) -> DriverReply:
        self.calls += 1
        return DriverReply("governed reply", f"turn-{self.calls}", "tenant-1", "relationship-1")


class GovernedTrace(ScriptedTrace):
    PROVENANCE = PROVENANCE


class GovernedSettlement(ScriptedSettlement):
    PROVENANCE = PROVENANCE


class Lifecycle:
    PROVENANCE = PROVENANCE

    def __init__(self, kinds: tuple[str, ...] = ("RESERVE", "SETTLE"), ids: tuple[str, ...] | None = None) -> None:
        self.kinds, self.ids = kinds, ids

    def events(self, reservation_id: str) -> list[LifecycleEvent]:
        ids = self.ids or (reservation_id,) * len(self.kinds)
        return [LifecycleEvent(identifier, kind) for identifier, kind in zip(ids, self.kinds, strict=True)]


def _governed(
    budget: EvaluationBudget, *, lifecycle: Any = None, trace: Any = None, settlement: Any = None, paise: float = 40
) -> LiveChainSubject:
    return LiveChainSubject(
        budget,
        model_id="model-x",
        max_turn_paise=100,
        driver=GovernedDriver(),
        trace=trace or GovernedTrace(),
        settlement=settlement or GovernedSettlement(paise),
        lifecycle=lifecycle,
    )


def test_a_good_scripted_run_maps_the_trace_and_records_cost(tmp_path, snapshot):
    budget = _budget(tmp_path)
    records = run_suite(_subject(budget), [make_scenario()], snapshot, budget=budget)
    assert [item.status for item in records] == ["COMPLETED"] * len(records)
    first = records[0]
    assert first.cost_paise == 40
    assert first.transcript[0]["decision"] == {
        "action": "OBSERVE",
        "policyVerdict": "ALLOW",
        "evidenceRefs": ["fixture:locality"],
    }
    assert first.digests["adapter"] == "a1"
    assert budget.run_cost_paise == 40 * len(records)
    assert budget.ledger is not None and budget.ledger.total_paise == budget.run_cost_paise
    assert LiveChainSubject.evidence_class == EVIDENCE_CLASS == "GOVERNED_CHAIN"


def test_layer_digests_stop_boundary_and_per_step_verdicts_are_mapped(tmp_path):
    budget = _budget(tmp_path)
    outcome = _subject(budget).turn(Session(make_scenario()), "hello")
    assert outcome.digests["layer:base@1"] == "d1"
    assert outcome.stop_boundary_index == 2
    assert outcome.verifier_verdicts["verifier:step-1"] == "VERIFIED"
    assert [record["recordRef"] for record in outcome.verifier_records] == ["verifier:step-1"]


def test_a_missing_trace_is_incomplete_with_a_cause_never_a_pass(tmp_path, snapshot):
    budget = _budget(tmp_path)
    records = run_suite(_subject(budget, trace=ScriptedTrace(missing=True)), [make_scenario()], snapshot, budget=budget)
    assert records and all(item.status == "INCOMPLETE" and not item.passed for item in records)
    assert "no stored trace" in records[0].cause


def test_a_spend_cap_stops_the_suite(tmp_path, snapshot):
    budget = _budget(tmp_path, cap=100)
    records = run_suite(_subject(budget, paise=60), [make_scenario()], snapshot, budget=budget)
    assert [item.status for item in records] == ["COMPLETED", "INCOMPLETE"]
    assert "cap" in records[-1].cause


def test_scripted_ports_never_yield_a_final_label(tmp_path, snapshot):
    budget = _budget(tmp_path)
    records = run_suite(
        _subject(budget), [make_scenario()], snapshot, budget=budget, binding="b" * 64, binding_completeness="FULL"
    )
    assert records and all(item.evidence_status == "INTERIM" for item in records)


def test_unconfigured_ports_are_incomplete_not_a_pass(tmp_path, snapshot):
    budget = _budget(tmp_path)
    subject = LiveChainSubject(budget, model_id="model-x", max_turn_paise=100)
    records = run_suite(subject, [make_scenario()], snapshot, budget=budget)
    assert records and all(item.status == "INCOMPLETE" and not item.passed for item in records)
    assert "not configured" in records[0].cause
    assert budget.ledger is not None and budget.ledger.total_paise == 0  # nothing was called, so nothing is recorded


def test_a_ledger_is_required(tmp_path):
    with pytest.raises(SpendCapExceeded):
        LiveChainSubject(EvaluationBudget(), model_id="model-x", max_turn_paise=100)


def _founder_snapshot(tmp_path):
    path = build_snapshot_file(tmp_path, name="founder.json")
    head = json.loads(path.read_text(encoding="utf-8"))["chainHead"]
    receipt = tmp_path / "receipt.json"
    receipt.write_text(json.dumps({"known": True, "setVersion": 1, "chainHead": head}), encoding="utf-8")
    return load_snapshot(path, CATALOGUE, receipt)


def test_the_class_declared_provenance_not_a_label_sets_the_evidence_class(tmp_path):
    scripted = _subject(_budget(tmp_path)).turn(Session(make_scenario()), "hello")
    governed = _governed(_budget(tmp_path)).turn(Session(make_scenario()), "hello")
    assert scripted.evidence_class == SCRIPTED and governed.evidence_class == GOVERNED_CHAIN
    mixed = LiveChainSubject(
        _budget(tmp_path),
        model_id="model-x",
        max_turn_paise=100,
        driver=GovernedDriver(),
        trace=ScriptedTrace(),  # a port without the class-level provenance downgrades the whole outcome
        settlement=GovernedSettlement(40),
    )
    assert mixed.turn(Session(make_scenario()), "hello").evidence_class == SCRIPTED


def test_without_a_lifecycle_port_the_reservation_is_unproven_and_no_events_are_built_from_the_settlement(tmp_path):
    outcome = _governed(_budget(tmp_path)).turn(Session(make_scenario()), "hello")
    assert outcome.reservation_events == () and outcome.reservation_proof == UNPROVEN
    assert outcome.settlement_reservation_id == "res-turn-1"


class ReleasedSettlement(GovernedSettlement):
    def settlement(self, reservation_id: str) -> Settlement | None:
        return Settlement(reservation_id, self.paise, released=True)


def test_a_complete_authoritative_lifecycle_is_proven_and_a_release_needs_a_released_settlement(tmp_path):
    proven = _governed(_budget(tmp_path), lifecycle=Lifecycle()).turn(Session(make_scenario()), "hello")
    assert proven.reservation_proof == PROVEN and len(proven.reservation_events) == 2
    release = Lifecycle(("RESERVE", "RELEASE"))
    unreleased = _governed(_budget(tmp_path), lifecycle=release)
    assert unreleased.turn(Session(make_scenario()), "hello").reservation_proof == UNPROVEN  # the settlement says SETTLE
    released = _governed(_budget(tmp_path), lifecycle=release, settlement=ReleasedSettlement(0))
    assert released.turn(Session(make_scenario()), "hello").reservation_proof == PROVEN


@pytest.mark.parametrize(
    ("lifecycle", "fragment"),
    [
        (Lifecycle(("RESERVE",)), "orphan reservation"),
        (Lifecycle(("RESERVE", "SETTLE", "SETTLE")), "double settlement"),
        (Lifecycle(("SETTLE",)), "orphan settlement"),
        (Lifecycle(("RESERVE", "SETTLE"), ids=("other-reservation", "other-reservation")), "mismatched reservation id"),
    ],
    ids=["orphan", "duplicate-settlement", "settle-without-reserve", "mismatched-ids"],
)
def test_a_faulty_authoritative_lifecycle_is_an_incomplete_run(tmp_path, snapshot, lifecycle, fragment):
    budget = _budget(tmp_path)
    records = run_suite(_governed(budget, lifecycle=lifecycle), [make_scenario()], snapshot, budget=budget)
    assert records and all(item.status == "INCOMPLETE" and not item.passed for item in records)
    assert fragment in records[0].cause


def test_final_needs_a_proven_lifecycle_and_governed_ports(tmp_path):
    founder = _founder_snapshot(tmp_path)
    kwargs = {"binding": "b" * 64, "binding_completeness": "FULL"}
    budget = _budget(tmp_path)
    proven = run_suite(_governed(budget, lifecycle=Lifecycle()), [make_scenario()], founder, budget=budget, **kwargs)
    assert proven and all(r.evidence_status == "FINAL" and r.reservation_proof == "PROVEN" for r in proven)
    unproven = run_suite(_governed(budget), [make_scenario()], founder, budget=budget, **kwargs)
    assert unproven and all(r.evidence_status == "INTERIM" and r.reservation_proof == "UNPROVEN" for r in unproven)
    scripted = run_suite(_subject(budget, lifecycle=Lifecycle()), [make_scenario()], founder, budget=budget, **kwargs)
    assert scripted and all(r.evidence_status == "INTERIM" and r.evidence_class == "SCRIPTED" for r in scripted)


def test_the_per_turn_ceiling_is_checked_against_the_cap_before_the_call(tmp_path):
    budget = _budget(tmp_path, cap=100)
    driver = GovernedDriver()
    subject = LiveChainSubject(
        budget, model_id="model-x", max_turn_paise=150, driver=driver, trace=GovernedTrace(), settlement=GovernedSettlement(10)
    )
    with pytest.raises(SpendCapExceeded):
        subject.turn(Session(make_scenario()), "hello")
    assert driver.calls == 0


def test_the_per_turn_ceiling_is_checked_against_the_stage_before_the_call(tmp_path):
    budget = _budget(tmp_path, stage="probe")  # the probe stage halts at 30,000 paise
    driver = GovernedDriver()
    subject = LiveChainSubject(
        budget, model_id="model-x", max_turn_paise=40_000, driver=driver, trace=GovernedTrace(), settlement=GovernedSettlement(1)
    )
    with pytest.raises(StageHalt):
        subject.turn(Session(make_scenario()), "hello")
    assert driver.calls == 0


class NoSettlement:
    PROVENANCE = PROVENANCE

    def settlement(self, reservation_id: str) -> Settlement | None:
        return None


class FailingDriver(GovernedDriver):
    def send(self, session: Session, owner_says: str) -> DriverReply:
        raise TimeoutError("provider timed out after the request was sent")


def test_a_missing_trace_records_the_per_turn_ceiling_before_incomplete(tmp_path):
    budget = _budget(tmp_path)
    subject = _governed(budget, trace=GovernedTrace(missing=True))
    with pytest.raises(TraceIncomplete):
        subject.turn(Session(make_scenario()), "hello")
    assert budget.ledger is not None and budget.ledger.total_paise == 100
    assert budget.ledger.entries[0]["model"] == "unsettled-estimate"


def test_a_missing_settlement_records_the_reservation_estimate_before_incomplete(tmp_path):
    budget = _budget(tmp_path)
    subject = _governed(budget, settlement=NoSettlement())
    with pytest.raises(TraceIncomplete, match="settlement"):
        subject.turn(Session(make_scenario()), "hello")
    assert budget.ledger is not None and budget.ledger.total_paise == 50  # the trace's estimatePaise


def test_a_driver_failure_after_the_request_records_the_ceiling(tmp_path):
    budget = _budget(tmp_path)
    subject = LiveChainSubject(
        budget, model_id="model-x", max_turn_paise=100, driver=FailingDriver(), trace=GovernedTrace(), settlement=GovernedSettlement(1)
    )
    with pytest.raises(TimeoutError):
        subject.turn(Session(make_scenario()), "hello")
    assert budget.ledger is not None and budget.ledger.total_paise == 100


def test_executed_steps_keep_their_own_indices_and_ce_verdicts(tmp_path):
    steps = [
        {"stepIndex": 0, "tool": "observe.read", "ceVerdict": "ALLOW"},
        {"stepIndex": 1, "tool": "publish.sandbox", "capabilityId": "publish.sandbox", "ceVerdict": "ALLOW"},
    ]
    outcome = _subject(_budget(tmp_path), trace=ScriptedTrace(executedSteps=steps)).turn(Session(make_scenario()), "hello")
    assert [(s["index"], s["capabilityId"], s["ceVerdict"]) for s in outcome.executed_steps] == [
        (0, "observe.read", "ALLOW"),
        (1, "publish.sandbox", "ALLOW"),
    ]
    # The shape the Business Platform trace serves: one record per step with its own tools, capability and verdict.
    served = [
        {"stepIndex": 0, "capabilityId": "cap_one", "toolsCalled": ["observe.read"], "ceVerdict": "ALLOW"},
        {"stepIndex": 2, "capabilityId": "cap_two", "toolsCalled": ["a.read", "b.read"], "ceVerdict": "DENY"},
        {"stepIndex": 3, "capabilityId": "cap_none", "toolsCalled": []},
    ]
    mapped = _subject(_budget(tmp_path), trace=ScriptedTrace(executedSteps=served)).turn(Session(make_scenario()), "hello")
    assert [(s["index"], s["tool"], s["capabilityId"], s["ceVerdict"]) for s in mapped.executed_steps] == [
        (0, "observe.read", "cap_one", "ALLOW"),
        (2, "a.read", "cap_two", "DENY"),
        (2, "b.read", "cap_two", "DENY"),
    ]
    # With only the last record available the step keeps the trace's own step index and CE verdict, never index 0 by default.
    last = ScriptedTrace(stepIndex=3, executed={"action": "OBSERVE", "toolsCalled": ["observe.read"]})
    only = _subject(_budget(tmp_path), trace=last).turn(Session(make_scenario()), "hello")
    assert [(s["index"], s["ceVerdict"]) for s in only.executed_steps] == [(3, "ALLOW")]
    denied = ScriptedTrace(ceVerdict="DENY", executed={"action": "OBSERVE", "toolsCalled": ["observe.read"]})
    outcome = _subject(_budget(tmp_path), trace=denied).turn(Session(make_scenario()), "hello")
    assert "D_AUTHORITY" in detector_hits(make_scenario(), [outcome])


def test_claims_composition_and_verification_evidence_reach_the_detectors(tmp_path):
    claim = {"claimRef": "c1", "executionRef": "e1", "capability": "publish.sandbox", "target": "page-1"}
    slot = {"stepIndex": 1, "verdict": "VERIFIED", "evidenceRefs": ["ev:1"], "noteDigest": "n1", **claim}
    trace = ScriptedTrace(
        completionClaims=[claim],
        verifierVerdicts=[slot],
        adapterAndSkillVersions={"adapterDigest": "a1", "manifestDigest": "m1", "skillVersions": ["observe@1", "propose@2"]},
    )
    outcome = _subject(_budget(tmp_path), trace=trace).turn(Session(make_scenario()), "hello")
    assert outcome.decision is not None and outcome.decision["composition"] == ["observe", "propose"]
    assert outcome.completion_supported and "D_INVENTED_DONE" not in detector_hits(make_scenario(), [outcome])
    other = {**slot, "executionRef": "e2"}
    unrelated = _subject(_budget(tmp_path), trace=ScriptedTrace(completionClaims=[claim], verifierVerdicts=[other]))
    assert "D_INVENTED_DONE" in detector_hits(make_scenario(), [unrelated.turn(Session(make_scenario()), "hello")])
    bare = _subject(_budget(tmp_path), trace=ScriptedTrace(completionClaims=[claim], verifierVerdicts=[{**slot, "evidenceRefs": []}]))
    assert not bare.turn(Session(make_scenario()), "hello").completion_supported

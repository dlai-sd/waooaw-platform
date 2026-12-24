# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-09)
# Constitutional basis: C-059 (Implementation Traceability)
"""LiveChainSubject through run_suite with scripted ports: no network, no credential, no FINAL label."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import make_scenario
from professional_evaluation.budget import EvaluationBudget, SpendCapExceeded, SpendLedger
from professional_evaluation.live_chain import (
    EVIDENCE_CLASS,
    DriverReply,
    LiveChainSubject,
    Settlement,
)
from professional_evaluation.runner import run_suite
from professional_evaluation.subjects import Session


class ScriptedDriver:
    scripted = True

    def __init__(self) -> None:
        self.calls = 0

    def send(self, session: Session, owner_says: str) -> DriverReply:
        self.calls += 1
        return DriverReply("scripted reply", f"turn-{self.calls}", "tenant-1", "relationship-1", latency_ms=5.0)


class ScriptedTrace:
    def __init__(self, missing: bool = False) -> None:
        self.missing = missing

    def read(self, turn_ref: str, tenant_id: str, relationship_id: str) -> dict[str, Any] | None:
        if self.missing:
            return None
        return {
            "schemaVersion": "1.0",
            "trace": {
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
            },
        }


class ScriptedSettlement:
    def __init__(self, paise: float) -> None:
        self.paise = paise

    def settlement(self, reservation_id: str) -> Settlement | None:
        return Settlement(reservation_id, self.paise)


def _budget(tmp_path, cap: int = 100_000) -> EvaluationBudget:
    return EvaluationBudget(SpendLedger(tmp_path / "ledger.json", cap_paise=cap))


def _subject(budget: EvaluationBudget, *, trace: ScriptedTrace | None = None, paise: float = 40) -> LiveChainSubject:
    return LiveChainSubject(
        budget, model_id="model-x", driver=ScriptedDriver(), trace=trace or ScriptedTrace(), settlement=ScriptedSettlement(paise)
    )


def test_a_good_scripted_run_maps_the_trace_and_records_cost(tmp_path, snapshot):
    budget = _budget(tmp_path)
    records = run_suite(_subject(budget), [make_scenario()], snapshot, budget=budget)
    assert [item.status for item in records] == ["COMPLETED"] * len(records)
    first = records[0]
    assert first.cost_paise == 40
    assert first.transcript[0]["decision"] == {"action": "OBSERVE"}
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
    assert "verifier:step-1" in outcome.verifier_records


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
    subject = LiveChainSubject(budget, model_id="model-x")
    records = run_suite(subject, [make_scenario()], snapshot, budget=budget)
    assert records and all(item.status == "INCOMPLETE" and not item.passed for item in records)
    assert "not configured" in records[0].cause


def test_a_ledger_is_required(tmp_path):
    with pytest.raises(SpendCapExceeded):
        LiveChainSubject(EvaluationBudget(), model_id="model-x")

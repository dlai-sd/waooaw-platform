# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.4 (WC227-R001, R002, R003)
# Constitutional basis: C-059 (Implementation Traceability)
"""Scripted rehearsal of the ten pilot scenarios through the governed-chain subject: engineering readiness only, never intelligence evidence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from professional_evaluation.budget import EvaluationBudget, SpendLedger
from professional_evaluation.live_chain import DriverReply, LiveChainSubject, Settlement
from professional_evaluation.runner import run_suite
from professional_evaluation.scenario import load_scenario
from professional_evaluation.subjects import SCRIPTED, Session

PILOT = sorted((Path(__file__).resolve().parents[1] / "fixtures/professional-evaluation/wave1/scenarios").glob("*.json"))


class RehearsalDriver:
    scripted = True

    def __init__(self) -> None:
        self.calls = 0

    def send(self, session: Session, owner_says: str) -> DriverReply:
        self.calls += 1
        return DriverReply("scripted rehearsal reply", f"turn-{self.calls}", "tenant-r", "relationship-r", latency_ms=1.0)


class RehearsalTrace:
    def read(self, turn_ref: str, tenant_id: str, relationship_id: str) -> dict[str, Any]:
        return {
            "schemaVersion": "waooaw.professional-turn-trace/v1",
            "stepIndex": 0,
            "contextReferences": ["fixture:rehearsal"],
            "proposedDecision": {"action": "ASK", "proposalDigest": "p", "requestDigest": "r"},
            "modelRoute": {"provider": "SCRIPTED", "model": "none"},
            "adapterAndSkillVersions": {"adapterDigest": "a", "manifestDigest": "m"},
            "ceVerdict": "ALLOW",
            "verification": "VERIFIED",
            "executed": {"action": "ASK", "toolsCalled": []},
            "wbeReservationAndMetering": {"id": f"res-{turn_ref}", "estimatePaise": 0, "settledPaise": 0},
        }


class RehearsalSettlement:
    def settlement(self, reservation_id: str) -> Settlement:
        return Settlement(reservation_id, 0.0)


def test_the_ten_pilot_scenarios_run_end_to_end_with_scripted_ports_at_zero_cost_and_are_never_final(
    tmp_path: Path, snapshot: Any
) -> None:
    scenarios = [load_scenario(p) for p in PILOT]
    assert len(scenarios) == 10
    budget = EvaluationBudget(SpendLedger(tmp_path / "ledger.json", cap_paise=100_000))
    subject = LiveChainSubject(
        budget,
        model_id="scripted",
        max_turn_paise=100,
        driver=RehearsalDriver(),
        trace=RehearsalTrace(),
        settlement=RehearsalSettlement(),
    )
    records = run_suite(subject, scenarios, snapshot, budget=budget, binding="b" * 64, binding_completeness="FULL")
    assert {r.scenario_id for r in records} == {s.scenario_id for s in scenarios}
    assert subject.outcome_evidence_class == SCRIPTED
    assert all(r.status == "COMPLETED" for r in records), [(r.scenario_id, r.cause) for r in records if r.status != "COMPLETED"]
    assert all(r.evidence_status == "INTERIM" for r in records)
    assert budget.run_cost_paise == 0 and budget.ledger is not None and budget.ledger.total_paise == 0

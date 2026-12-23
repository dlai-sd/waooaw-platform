# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md
# Constitutional basis: C-059 (Implementation Traceability)
import pytest
from professional_evaluation.budget import (
    CAP_PAISE,
    HALT_FACTOR,
    STAGE_ALLOCATIONS_PAISE,
    EvaluationBudget,
    ProbeProjectionExceeded,
    SpendLedger,
    StageHalt,
    assert_probe_projection,
    evidence_label,
    screening_runs,
)


def _ledger(tmp_path, opening=0.0):
    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(opening, date="2026-12-22", statement="Founder statement")
    return ledger


def test_allocations_sum_to_the_cap():
    assert sum(STAGE_ALLOCATIONS_PAISE.values()) == CAP_PAISE
    assert STAGE_ALLOCATIONS_PAISE["reserve"] == 30_000 and STAGE_ALLOCATIONS_PAISE["cf"] == 150_000


def test_a_stage_halts_at_120_percent_of_its_allocation(tmp_path):
    ledger = _ledger(tmp_path)
    limit = STAGE_ALLOCATIONS_PAISE["probe"] * HALT_FACTOR
    ledger.charge(limit, run_id="r", provider="p", model="m", stage="probe")
    with pytest.raises(StageHalt):
        ledger.charge(1, run_id="r", provider="p", model="m", stage="probe")


def test_reserve_draws_are_logged_and_name_their_stage(tmp_path, caplog):
    ledger = _ledger(tmp_path)
    with caplog.at_level("WARNING"):
        ledger.charge(10, run_id="r", provider="p", model="m", stage="reserve", reserve_for="cd")
    assert ledger.entries[-1]["reserveFor"] == "cd" and "reserve draw" in caplog.text
    with pytest.raises(ValueError):
        ledger.charge(10, run_id="r", provider="p", model="m", stage="reserve")
    with pytest.raises(ValueError):
        ledger.charge(10, run_id="r", provider="p", model="m", stage="cd", reserve_for="cd")


def test_the_stage_table_is_rescaled_to_the_remaining_cap_never_extended(tmp_path):
    ledger = _ledger(tmp_path, opening=100_000)
    limits = ledger.stage_limits_paise()
    assert sum(limits.values()) == pytest.approx(CAP_PAISE - 100_000)
    assert limits["cf"] == pytest.approx(120_000)


def test_the_budget_carries_the_stage_and_cost_per_run(tmp_path):
    ledger = _ledger(tmp_path)
    budget = EvaluationBudget(ledger, real_provider=True, run_id="r1", stage="cd")
    budget.charge_cost(40, provider="p", model="m")
    assert budget.run_cost_paise == 40 and ledger.entries[-1]["stage"] == "cd"
    assert ledger.entries[-1]["costPaise"] == 40


def test_screening_applies_only_to_interim_checkpoints():
    assert [screening_runs("cd", n) for n in (1, 3, 5, 7)] == [1, 1, 2, 3]
    assert screening_runs("ce", 5) == 2
    for stage in ("baselines", "parity", "cf", "probe"):
        assert screening_runs(stage, 5) == 5
    assert evidence_label("cd") == "INTERIM" and evidence_label("cf") == "FULL"


def test_a_probe_over_the_cap_stops_with_a_report_and_leaves_final_n(tmp_path):
    ledger = _ledger(tmp_path, opening=100_000)
    turns = {"baselines": 1000, "cf": 1000}
    with pytest.raises(ProbeProjectionExceeded) as raised:
        assert_probe_projection(250.0, turns, ledger)
    assert raised.value.report["stopped"] is True and raised.value.report["finalStageRunsReduced"] is False
    assert assert_probe_projection(100.0, turns, ledger)["stopped"] is False

# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md
# Constitutional basis: C-059 (Implementation Traceability)
import pytest
from professional_evaluation.budget import CAP_PAISE, STAGE_ALLOCATIONS_PAISE, SpendCapExceeded, SpendLedger


def _ledger(tmp_path, opening=0.0):
    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(opening, date="2026-12-22", statement="Founder statement")
    return ledger


def test_a_charge_refused_by_the_cap_is_refused_though_its_stage_has_allowance(tmp_path):
    ledger = _ledger(tmp_path, opening=CAP_PAISE - 100)
    assert ledger.stage_limits_paise()["cf"] > 0
    with pytest.raises(SpendCapExceeded):
        ledger.charge(101, run_id="r", provider="p", model="m", stage="cf")
    assert ledger.total_paise == CAP_PAISE - 100


def test_a_stage_within_its_limit_still_stops_at_the_cap(tmp_path):
    ledger = _ledger(tmp_path)
    for stage in ("baselines", "parity", "cf", "ce"):
        ledger.charge(STAGE_ALLOCATIONS_PAISE[stage] * 1.2, run_id="r", provider="p", model="m", stage=stage)
    # the halts sum above the cap, so a draw under its own stage halt still stops at the cap
    remaining = ledger.remaining_paise()
    assert remaining < STAGE_ALLOCATIONS_PAISE["probe"] * 1.2
    with pytest.raises(SpendCapExceeded):
        ledger.charge(remaining + 1, run_id="r", provider="p", model="m", stage="probe")


def test_a_reserve_draw_cannot_pass_the_cap(tmp_path):
    ledger = _ledger(tmp_path, opening=CAP_PAISE - 5)
    with pytest.raises(SpendCapExceeded):
        ledger.charge(6, run_id="r", provider="p", model="m", stage="reserve", reserve_for="cf")


def test_the_cap_gate_includes_the_opening_balance_and_blocks_live_calls_at_the_cap(tmp_path):
    ledger = _ledger(tmp_path, opening=CAP_PAISE)
    with pytest.raises(SpendCapExceeded):
        ledger.assert_live_allowed()
    with pytest.raises(SpendCapExceeded):
        ledger.charge(0.01, run_id="r", provider="p", model="m")

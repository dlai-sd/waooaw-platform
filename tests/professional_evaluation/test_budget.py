# Implements: work-contracts/WC-225-common-professional-intelligence-engine.md Founder decision D5 (INR 5,000 cumulative cap), entry check 8
# Constitutional basis: C-049, C-059
import pytest
from professional_evaluation.budget import CAP_PAISE, EvaluationBudget, SpendCapExceeded, SpendLedger


def test_the_cap_is_five_thousand_rupees_in_paise():
    assert CAP_PAISE == 500_000


def test_a_real_provider_run_needs_the_ledger():
    with pytest.raises(SpendCapExceeded):
        EvaluationBudget(real_provider=True)
    EvaluationBudget(real_provider=False)  # scripted and deterministic work needs no ledger and costs nothing


def test_spend_accumulates_across_runs_and_stops_before_the_cap(tmp_path):
    path = tmp_path / "ledger.json"
    first = SpendLedger(path)
    budget = EvaluationBudget(first, real_provider=True, run_id="r1")
    budget.charge_cost(499_000, provider="p", model="m")
    first.save()
    second = EvaluationBudget(SpendLedger(path), real_provider=True, run_id="r2")
    second.charge_cost(1_000, provider="p", model="m")
    with pytest.raises(SpendCapExceeded):
        second.charge_cost(0.01, provider="p", model="m")
    assert second.ledger.remaining_paise() == 0


def test_a_charge_that_would_pass_the_cap_is_not_recorded(tmp_path):
    ledger = SpendLedger(tmp_path / "l.json")
    with pytest.raises(SpendCapExceeded):
        ledger.charge(CAP_PAISE + 1, run_id="r", provider="p", model="m")
    assert ledger.spent_paise == 0 and ledger.entries == []


def test_a_malformed_ledger_or_another_cap_is_refused(tmp_path):
    path = tmp_path / "l.json"
    path.write_text('{"schema": "x", "capPaise": 1}', encoding="utf-8")
    with pytest.raises(SpendCapExceeded):
        SpendLedger(path)


def test_negative_charges_are_refused(tmp_path):
    with pytest.raises(ValueError):
        SpendLedger(tmp_path / "l.json").charge(-1, run_id="r", provider="p", model="m")

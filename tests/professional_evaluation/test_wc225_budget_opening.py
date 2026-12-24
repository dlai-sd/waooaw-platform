# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md
# Constitutional basis: C-059 (Implementation Traceability)
import json
from pathlib import Path

import pytest
from professional_evaluation.budget import EvaluationBudget, OpeningBalanceUnconfirmed, SpendCapExceeded, SpendLedger

COMMITTED = Path(__file__).resolve().parents[2] / "scripts/professional_evaluation/spend_ledger.v1.json"


def test_the_committed_ledger_carries_the_founder_confirmed_opening_entry_and_the_full_guard():
    data = json.loads(COMMITTED.read_text(encoding="utf-8"))
    assert data["openingBalance"] == 0 and data["entries"][0]["date"] == "2026-12-24"
    ledger = SpendLedger(COMMITTED, require_opening=True)
    assert ledger.opening_confirmed and ledger.opening_paise == 0 and ledger.remaining_paise() <= ledger.cap_paise
    EvaluationBudget(ledger, real_provider=True)


def test_an_unconfirmed_ledger_refuses_live_runs(tmp_path):
    ledger = SpendLedger(tmp_path / "empty.json", require_opening=True)
    assert not ledger.opening_confirmed
    with pytest.raises(OpeningBalanceUnconfirmed):
        EvaluationBudget(ledger, real_provider=True)
    with pytest.raises(OpeningBalanceUnconfirmed):
        ledger.charge(1, run_id="r", provider="p", model="m")


def test_deterministic_work_needs_no_opening_balance():
    EvaluationBudget(None, real_provider=False).charge_turn()


def test_confirming_the_opening_balance_is_a_dated_first_entry_and_counts_toward_the_cap(tmp_path):
    path = tmp_path / "l.json"
    ledger = SpendLedger(path, require_opening=True)
    ledger.confirm_opening(120_000, date="2026-12-22", statement="Founder: INR 1,200 spent")
    ledger.save()
    reloaded = SpendLedger(path, require_opening=True)
    assert reloaded.opening_confirmed and reloaded.opening_paise == 120_000
    assert reloaded.total_paise == 120_000 and reloaded.remaining_paise() == 380_000
    assert json.loads(path.read_text(encoding="utf-8"))["openingBalance"] == 120_000
    with pytest.raises(ValueError):
        reloaded.confirm_opening(1, date="2026-12-23", statement="again")


def test_an_opening_balance_must_be_dated_and_the_first_entry(tmp_path):
    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    with pytest.raises(ValueError):
        ledger.confirm_opening(0, date="", statement="s")
    ledger.entries.append({"runId": "r", "provider": "p", "model": "m", "costPaise": 1})
    with pytest.raises(ValueError):
        ledger.confirm_opening(0, date="2026-12-22", statement="s")


def test_a_ledger_stating_a_balance_without_its_entry_is_refused(tmp_path):
    path = tmp_path / "l.json"
    path.write_text(
        json.dumps({"schema": "waooaw.evaluation-spend-ledger/v1", "capPaise": 500_000, "openingBalance": 5, "entries": []}),
        encoding="utf-8",
    )
    with pytest.raises(SpendCapExceeded):
        SpendLedger(path)

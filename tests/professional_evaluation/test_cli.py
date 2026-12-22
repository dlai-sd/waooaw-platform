# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §4.7 (WC225-R016)
# Constitutional basis: C-049, C-059
import json

from conftest import CATALOGUE
from professional_evaluation import cli
from professional_evaluation.snapshot import initial_snapshot, load_snapshot


def test_the_initial_snapshot_is_the_catalogue_and_is_labelled_provisional():
    snapshot = initial_snapshot(CATALOGUE)
    assert snapshot.set_version == 0 and snapshot.chain_head == ""
    assert (
        float(snapshot.value("any_type", "scenario_pass_share")) == 90
        and float(snapshot.value("any_type", "ordinary_pass_fraction")) == 0.8
    )
    assert cli.PROVISIONAL.startswith("PROVISIONAL")


def test_baseline_a_is_refused_without_a_ledger_and_not_run_without_a_configured_endpoint(tmp_path, monkeypatch, capsys):
    assert cli.main(["baseline-a", "--output", str(tmp_path)]) == 2
    monkeypatch.delenv("VISITOR_SIM_MODEL_ENDPOINT", raising=False)
    monkeypatch.delenv("VISITOR_SIM_MODEL_API_KEY", raising=False)
    ledger = tmp_path / "ledger.json"
    assert cli.main(["baseline-a", "--ledger", str(ledger), "--cost-paise-per-turn", "10", "--output", str(tmp_path)]) == 2
    assert "not run" in capsys.readouterr().err and not ledger.exists()


def test_a_founder_snapshot_is_replayed_before_a_run(tmp_path):
    from conftest import build_snapshot_file

    assert load_snapshot(build_snapshot_file(tmp_path), CATALOGUE).set_version == 1
    assert json.loads(CATALOGUE.read_text(encoding="utf-8"))["version"] == 1

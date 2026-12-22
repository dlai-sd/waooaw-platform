"""Command line: run baseline B (the current implementation) and baseline A (a plain prompt on a real provider) (WC225-R014, R016).

Baseline B needs no provider and no spend. Baseline A is refused unless a spend ledger is given and a sanctioned model endpoint is
configured, so the INR 5,000 cumulative cap is in force before any real call.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from visitor_simulation.customer import BudgetedModel, HttpModelClient, ModelNotConfigured, RunBudget

from .budget import EvaluationBudget, SpendCapExceeded, SpendLedger
from .runner import RunRecord, run_suite, summarise
from .scenario import Scenario, load_set
from .snapshot import Snapshot, initial_snapshot, load_snapshot
from .subjects import PlainPromptSubject, ReaderBackedSubject

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "tests/fixtures/professional-evaluation/scenarios"
CATALOGUE = ROOT / "src/business-platform/Catalog/QualityThresholds/quality-thresholds.v1.json"
DMA_PATHS = ("src/digital-marketing-agent", "src/agent-adapters", "src/professional-runtime")
PROVISIONAL = "PROVISIONAL: judged under the catalogue initial values, not a Founder snapshot; evidence status INTERIM"


def current_reader() -> Callable[[str], Sequence[Mapping[str, Any]]]:
    """The current deterministic goal reader of the digital marketing agent, loaded from the repository, no model, no network."""
    for relative in DMA_PATHS:
        sys.path.insert(0, str(ROOT / relative))
    from digital_marketing.goal_reader import FallbackGoalReader

    reader = FallbackGoalReader()

    def read(text: str) -> list[dict[str, Any]]:
        result = reader.read(message=text, goals={})
        return [{"measure": item["measureId"], "amount": item["amount"]} for item in result["goals"]]

    return read


def _scenarios(root: Path, professionals: Sequence[str]) -> list[Scenario]:
    return [item for name in professionals for item in load_set(root / name)]


def _snapshot(path: Path | None, receipt: Path | None) -> Snapshot:
    return load_snapshot(path, CATALOGUE, receipt) if path else initial_snapshot(CATALOGUE)


def baseline_b(root: Path, professionals: Sequence[str], snapshot: Snapshot) -> tuple[list[RunRecord], dict[str, Any]]:
    scenarios = _scenarios(root, professionals)
    records = run_suite(ReaderBackedSubject(current_reader()), scenarios, snapshot, budget=RunBudget())
    report = summarise(records, snapshot)
    report["label"] = "baseline B: the current implementation, deterministic, no model"
    report["snapshot"] = "founder" if snapshot.set_version else PROVISIONAL
    return records, report


def baseline_a(
    root: Path, professionals: Sequence[str], snapshot: Snapshot, ledger: SpendLedger, cost_paise_per_turn: float
) -> tuple[list[RunRecord], dict[str, Any]]:
    """A plain prompt on the configured model; every charge goes through the cumulative ledger before the next call."""
    budget = EvaluationBudget(ledger, real_provider=True, run_id="baseline-a", stage="baselines")
    client = BudgetedModel(HttpModelClient(), budget)
    subject = PlainPromptSubject(client, model_id="configured-endpoint", provider="configured-endpoint")
    scenarios = _scenarios(root, professionals)
    records = run_suite(subject, scenarios, snapshot, budget=budget)
    for record in records:
        if record.status == "COMPLETED":
            record.cost_paise = cost_paise_per_turn * len(record.latencies_ms)
    ledger.save()
    report = summarise(records, snapshot)
    report["label"] = "baseline A: a plain prompt on the configured provider"
    report["snapshot"] = "founder" if snapshot.set_version else PROVISIONAL
    return records, report


def write_report(output: Path, name: str, records: Sequence[RunRecord], report: Mapping[str, Any]) -> Path:
    folder = output / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "records.jsonl").write_text(
        "".join(json.dumps(item.as_dict(), ensure_ascii=False) + "\n" for item in records), encoding="utf-8"
    )
    target = folder / "summary.json"
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("condition", choices=("baseline-a", "baseline-b"))
    parser.add_argument("--professionals", nargs="+", default=["beauty_artist", "dental_clinic"])
    parser.add_argument("--scenarios", type=Path, default=SCENARIOS)
    parser.add_argument("--snapshot", type=Path, help="an exported Founder snapshot; without one the run is provisional")
    parser.add_argument("--receipt", type=Path, help="the verification receipt of the snapshot")
    parser.add_argument("--output", type=Path, default=ROOT / "test-results/professional-evaluation")
    parser.add_argument("--ledger", type=Path, help="the cumulative spend ledger (required for baseline-a)")
    parser.add_argument("--cost-paise-per-turn", type=float, default=0.0)
    args = parser.parse_args(argv)
    snapshot = _snapshot(args.snapshot, args.receipt)
    if args.condition == "baseline-b":
        records, report = baseline_b(args.scenarios, args.professionals, snapshot)
    else:
        if args.ledger is None or args.cost_paise_per_turn <= 0:
            sys.stderr.write(
                "baseline-a needs --ledger and --cost-paise-per-turn (the INR 5,000 cap is wired before any real call)\n"
            )
            return 2
        try:
            records, report = baseline_a(
                args.scenarios,
                args.professionals,
                snapshot,
                SpendLedger(args.ledger, require_opening=True),
                args.cost_paise_per_turn,
            )
        except (ModelNotConfigured, SpendCapExceeded) as error:
            sys.stderr.write(f"baseline-a is not run: {error}\n")
            return 2
    target = write_report(args.output, args.condition, records, report)
    sys.stdout.write(f"{report['label']}\n{report['snapshot']}\n")
    for row in report["rows"]:
        sys.stdout.write(
            f"{row['professionalType']:14} {row['language']:3} scenarios={row['scenarios']:3} pass%={row['scenarioPassShare']} "
            f"critical={row['criticalFailures']} p95s={row['p95LatencySeconds']}\n"
        )
    sys.stdout.write(f"wrote {target}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

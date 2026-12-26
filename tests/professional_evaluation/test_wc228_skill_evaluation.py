# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R028 (C7)
# Constitutional basis: C-059
"""The C7 evaluation is reproducible and its committed result equals a fresh run. The gold scenarios were written by PIT from how owners phrase these needs and
are NOT independent of the manifest wording: a high recall here shows the shortlist works on natural wording, not that it generalises to unseen wording."""

from __future__ import annotations

import json
from pathlib import Path

from professional_evaluation.skill_intelligence_eval import evaluate

ROOT = Path(__file__).resolve().parents[2]


def test_the_committed_skill_evaluation_equals_a_fresh_run() -> None:
    committed = json.loads((ROOT / "validation/evidence/wave1/results/wc228-c7-skill-evaluation.json").read_text("utf-8"))

    assert committed == evaluate()


def test_every_domain_meets_the_acceptance_and_beats_its_own_baseline() -> None:
    result = evaluate()["domains"]

    assert len(result) == 5  # type: ignore[arg-type]
    for domain, row in result.items():  # type: ignore[union-attr]
        assert row["validPlans"] == f"{row['scenarios']}/{row['scenarios']}", domain
        injected = row["invalidCompositionsRejected"].split("/")
        assert injected[0] == injected[1], domain
        assert row["staleStepsKept"] == 0, domain
        assert row["selectionRecallAt5"] > row["baselineRecallAt5"], domain

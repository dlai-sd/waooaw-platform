# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R021 (B8)
# Constitutional basis: C-059
"""The B8 deterministic corpus result is reproducible, every claim lands where the corpus says, and the mechanism and policy are the same for every business."""

from __future__ import annotations

import json
from pathlib import Path

from professional_evaluation.domain_knowledge_eval import evaluate

ROOT = Path(__file__).resolve().parents[2]


def test_the_committed_domain_knowledge_evaluation_equals_a_fresh_run() -> None:
    committed = json.loads((ROOT / "validation/evidence/wave1/results/wc228-b8-domain-knowledge.json").read_text("utf-8"))

    assert committed == evaluate()


def test_every_claim_of_every_business_lands_at_its_expected_level_and_use_and_the_levels_are_not_merged() -> None:
    result = evaluate()["businesses"]

    assert set(result) == {"dental", "restaurant", "salon", "manufacturer", "tuition"}  # type: ignore[arg-type]
    for name, row in result.items():  # type: ignore[union-attr]
        assert row["matchesExpectation"] == row["claims"], name
        assert set(row["byLevel"]) == {"failed", "level1", "level2"}, name
        assert sum(row["byLevel"].values()) == row["claims"], name


def test_the_fifth_business_is_reported_as_not_sealed() -> None:
    assert evaluate()["sealedUnseenBusiness"] is False

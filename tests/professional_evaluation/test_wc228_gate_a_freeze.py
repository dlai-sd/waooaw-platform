# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R009, R012, R013 (the candidates of Gate A are frozen and unpublished)
# Constitutional basis: C-059
"""The Increment A candidates are frozen before they are evaluated, and nothing about them is published."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FREEZE = json.loads((ROOT / "validation/evidence/wave1/wc228-candidate-freeze.json").read_text("utf-8"))


def test_the_frozen_gate_a_candidates_are_unchanged() -> None:
    for path, digest in FREEZE["candidates"].items():
        assert "sha256:" + hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, f"{path} changed after the freeze"


def test_the_gate_a_candidates_are_unpublished_and_no_publication_sql_names_them() -> None:
    assert FREEZE["published"] is False
    sql = " ".join(
        path.read_text("utf-8")
        for path in (ROOT / "infrastructure/postgres").rglob("*.sql")
        if "professional_reasoner" in path.read_text("utf-8")
    )
    assert "professional_reasoner@8" not in sql and "professional_reasoner', 8" not in sql


def test_the_frozen_baselines_the_candidates_are_compared_with_still_exist() -> None:
    for path in FREEZE["frozenBaselines"]:
        assert (ROOT / path).is_file()

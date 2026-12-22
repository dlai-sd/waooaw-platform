# Implements: work-contracts/WC-225-common-professional-intelligence-engine.md §Stop Conditions (WC225-R010)
# Constitutional basis: C-059 (Implementation Traceability)
from __future__ import annotations

from pathlib import Path

import pytest

CONTRACT = Path(__file__).resolve().parents[2] / "work-contracts/WC-225-common-professional-intelligence-engine.md"

INHERITED_CONSTRAINTS = [
    "the generalised intelligence loop proceeds before WC-224 Milestones B and C",
    "Story 3 onward would start before the loop decision record is accepted",
    "The removal operations of WC-213 (WC213-R035, R036, R044, R045) and WC174-R011",
    "any removal operation of WC-213 would be extended or tested",
]


@pytest.mark.parametrize("sentence", INHERITED_CONSTRAINTS)
def test_the_contract_keeps_the_inherited_constraint(sentence: str) -> None:
    assert sentence in CONTRACT.read_text(encoding="utf-8")

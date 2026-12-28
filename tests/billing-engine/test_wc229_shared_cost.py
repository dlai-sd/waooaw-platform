# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R028 (P6.1: a shared cost counts once)
"""Authored with the implementation; executed in the consolidated verification phase."""

from __future__ import annotations

import random
from uuid import UUID, uuid4

import pytest

from meter.shared_cost import SharedCostError, apportion


def test_shares_add_up_to_the_total_exactly_and_are_deterministic() -> None:
    rng = random.Random(229)
    for _ in range(200):
        weights = {UUID(int=i + 1): rng.randint(1, 50) for i in range(rng.randint(1, 8))}
        total = rng.randint(0, 1_000_000)
        shares = apportion(total, weights)
        assert sum(shares.values()) == total
        assert shares == apportion(total, dict(reversed(list(weights.items()))))  # the order of the weights never matters


def test_unusable_inputs_are_refused_never_guessed() -> None:
    with pytest.raises(SharedCostError):
        apportion(-1, {uuid4(): 1})
    with pytest.raises(SharedCostError):
        apportion(10, {})
    with pytest.raises(SharedCostError):
        apportion(10, {uuid4(): 0})

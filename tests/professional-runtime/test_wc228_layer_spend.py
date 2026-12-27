# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R007 (A7: one turn allowance bounds the spend of both layers)
# Constitutional basis: C-001, C-059, C-063
"""The turn's one reasoning allowance is shared by the reasoner and the guard, whatever model each is bound to. These tests drive the real model port with
two layers of different cost: the allowance, not either model's price, is what stops the turn."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import pytest
from wc225_e_support import RELATIONSHIP, ERig

from intelligence.employed_model_port import ModelStopped


class TwoModels:
    """The reasoner's model costs less than the guard's, as a cheaper reasoner with a dearer guard would; costs are what each call reports."""

    def __init__(self, reasoner: int, guard: int) -> None:
        self.cost = {"reason": reasoner, "guard": guard}
        self.seen: list[str] = []

    def generate(self, grant: Any, text: str, language: str) -> Mapping[str, Any]:
        layer = self.seen[-1] if self.seen else "reason"
        return {"text": json.dumps({"ok": True}), "costPaise": self.cost[layer]}


def _rig(reasoner: int, guard: int) -> tuple[ERig, TwoModels]:
    rig = ERig(lambda _request: {})
    models = TwoModels(reasoner, guard)
    rig.port._generation = models
    return rig, models


def _call(rig: ERig, models: TwoModels, layer: str, step: int) -> None:
    models.seen.append("guard" if layer == "professional_guard" else "reason")
    rig.port.complete(
        "{}", "en-IN", RELATIONSHIP, "run-1", step, 0, layer=layer, prefix="guard" if layer == "professional_guard" else "reason"
    )


def test_each_call_is_charged_what_its_own_model_reported_when_that_is_within_the_estimate() -> None:
    rig, models = _rig(reasoner=20, guard=35)

    _call(rig, models, "professional_reasoner", 0)
    _call(rig, models, "professional_guard", 0)

    assert rig.port.spent_paise == 55


def test_a_dearer_guard_is_charged_no_more_than_the_estimate_so_the_allowance_stays_the_bound() -> None:
    # the estimator is 50 for a call; a guard that reports 80 is charged 50, never more (the recorded gap: the turn account cannot exceed the estimate)
    rig, models = _rig(reasoner=20, guard=80)

    _call(rig, models, "professional_guard", 0)

    assert rig.port.spent_paise == 50


def test_the_allowance_of_both_layers_together_stops_the_turn_and_spend_never_exceeds_it() -> None:
    rig, models = _rig(reasoner=40, guard=45)
    made: list[int] = []
    with pytest.raises(ModelStopped):
        for step in range(40):
            _call(rig, models, "professional_reasoner" if step % 2 == 0 else "professional_guard", step)
            made.append(step)

    assert rig.port.spent_paise <= 500
    assert rig.port.remaining_paise < 50
    assert 8 <= len(made) <= 12

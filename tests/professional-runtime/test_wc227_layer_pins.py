# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (prompt-pin allow-list for owner-memory-enabled and disabled engagements)
# Constitutional basis: C-059 (Implementation Traceability)
"""The runtime names its prompt layers by published pin. With no setting it names the delivered pins; the reasoner text that carries the owner points is named
only when Business Platform's context says it records what the owner states; a setting that is not a pin is ignored; the pass names the chosen pins."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import pytest
from test_wc225_dispatch_loop import NOW, reservation, runtime, runtime_body
from wc225_support import v2

from intelligence.employed_model_port import LAYER
from intelligence.employed_runtime import LayerPins
from intelligence.semantic_classifier import GUARD_LAYER


def test_with_no_setting_the_delivered_pins_are_named_and_the_owner_flag_changes_nothing() -> None:
    pins = LayerPins.from_environment({})
    assert (pins.reasoner, pins.reasoner_owner_points, pins.guard) == (LAYER, None, GUARD_LAYER)
    assert pins.reasoner_for({"ownerMemory": True}) == LAYER and pins.reasoner_for(None) == LAYER


def test_the_owner_points_text_is_named_only_when_the_platform_says_it_records_the_owner() -> None:
    pins = LayerPins.from_environment(
        {
            "EMPLOYED_REASONER_PIN": "professional_reasoner@6",
            "EMPLOYED_REASONER_OWNER_POINTS_PIN": "professional_reasoner@7",
            "EMPLOYED_GUARD_PIN": "professional_guard@5",
        }
    )
    assert pins.reasoner_for({"ownerMemory": True}) == "professional_reasoner@7"
    for served in (None, {}, {"ownerMemory": False}, {"ownerMemory": None}, {"ownerMemory": "true"}, {"ownerMemory": 1}):
        assert pins.reasoner_for(served) == "professional_reasoner@6"
    assert pins.guard == "professional_guard@5"


@pytest.mark.parametrize(
    "value", ["", "professional_reasoner", "professional_reasoner@0", "../x@1", "Professional@1", "a@b", "x@1 ; drop"]
)
def test_a_setting_that_is_not_a_pin_is_ignored(value: str) -> None:
    pins = LayerPins.from_environment({"EMPLOYED_REASONER_PIN": value, "EMPLOYED_GUARD_PIN": value})
    assert (pins.reasoner, pins.guard) == (LAYER, GUARD_LAYER)


def test_the_turn_asks_the_pass_for_the_chosen_pins_and_for_the_delivered_ones_by_default() -> None:
    built, _generation, mint, _policy = runtime(proposals=[v2("WAIT")])
    built.run(runtime_body("hello"), reservation(), uuid.uuid4(), NOW)
    assert {body["layer"] for body in mint.bodies} == {LAYER, GUARD_LAYER}

    chosen = LayerPins("professional_reasoner@6", "professional_reasoner@7", "professional_guard@5")
    for served, expected in ((None, "professional_reasoner@6"), ({"ownerMemory": True}, "professional_reasoner@7")):
        built, _generation, mint, _policy = runtime(proposals=[v2("WAIT")])
        built._layer_pins = chosen
        body = runtime_body("hello")
        body.context_snapshot = (
            None
            if served is None
            else {"generatedAt": "2026-12-22T09:00:00Z", "maxAgeSeconds": 300, "kinds": {"facts": []}, **served}
        )
        built.run(body, reservation(), uuid.uuid4(), NOW)
        assert {item["layer"] for item in mint.bodies} == {expected, "professional_guard@5"}

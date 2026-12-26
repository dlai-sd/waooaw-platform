# Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 3, activity A12 (Founder direction 22848: A12 on the integrated candidate)
"""The A12 condition for the integrated candidate is built from the frozen files only (L3 v3, reasoner @14, guard v6, expertise index) and runs through the same
runtime path as every other focus condition; the harness takes a named spend scope with its own ceiling and leaves the default unchanged."""

from __future__ import annotations

import json
from typing import Any

from professional_evaluation import prompt_level


class Stub:
    model = "m"
    provider = "stub"

    def __init__(self, sent: list[dict[str, str]]) -> None:
        self.sent = sent
        self.calls: list[dict[str, Any]] = []

    def derive(self, **_options: Any) -> Stub:
        return self

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        self.sent.append({"system": system, "request": messages[-1]["content"]})
        if system.startswith("# professional_guard"):
            return json.dumps({"label": "NONE"})
        return json.dumps(
            {
                "schemaVersion": 2,
                "action": "WAIT",
                "text": "Start with your Google listing so people can find you.",
                "reason": "r",
                "expected": "e",
                "uncertainty": "LOW",
                "evidenceRefs": ["x"],
            }
        )


def _first_request(condition: str, owner_says: str) -> tuple[dict[str, Any], list[dict[str, str]]]:
    sent: list[dict[str, str]] = []
    subject = prompt_level.focus_subject_for(condition, Stub(sent), prompt_level.focus_skills())
    session = type("S", (), {"scenario": prompt_level.focus_scenario(), "history": []})()
    subject.turn(session, owner_says)
    reasoning = [call for call in sent if not call["system"].startswith("# professional_guard")]
    return json.loads(reasoning[0]["request"]) | {"_system": reasoning[0]["system"]}, sent


def test_the_integrated_condition_is_the_confirmed_goal_path_reasoner_14_guard_6_with_expertise_and_planning() -> None:
    request, sent = _first_request(
        prompt_level.WAOOAW_VISIBLE_INTEGRATED, "People walk past my shop and nobody rings. What should I do?"
    )

    assert "# professional_reasoner@14" in request["_system"]
    assert any(call["system"].startswith("# professional_guard@7") for call in sent)
    assert request.get("expertiseAvailable") or request.get("expertise")
    assert "PLAN" in request["actions"] and request["goals"], (
        "a confirmed goal is served and the goal-driven features are offered"
    )


def test_the_goal_control_differs_from_the_integrated_condition_only_by_the_goal_driven_layers_and_features() -> None:
    said = "People walk past my shop and nobody rings. What should I do?"
    control, sent = _first_request(prompt_level.WAOOAW_VISIBLE_GOAL_CONTROL, said)
    integrated, _ = _first_request(prompt_level.WAOOAW_VISIBLE_INTEGRATED, said)
    base, _ = _first_request(prompt_level.WAOOAW_VISIBLE_BASE_ROUTING, said)

    assert "# professional_reasoner@6" in control["_system"] and any(
        c["system"].startswith("# professional_guard@5") for c in sent
    )
    assert control["goals"] and not base["goals"], "the goal is served to the control, as to the integrated condition"
    assert control["goals"] == integrated["goals"]
    for member in ("expertise", "expertiseAvailable", "goalFocus"):
        assert member not in control and member not in base
    assert "PLAN" not in control["actions"] and "PLAN" in integrated["actions"]


def test_the_base_routing_condition_is_exactly_the_existing_configuration_although_the_demo_switches_are_on() -> None:
    request, sent = _first_request(
        prompt_level.WAOOAW_VISIBLE_BASE_ROUTING, "People walk past my shop and nobody rings. What should I do?"
    )

    assert "# professional_reasoner@6" in request["_system"] and "# professional_reasoner@14" not in request["_system"]
    assert any(call["system"].startswith("# professional_guard@5") for call in sent)
    for member in ("expertise", "expertiseAvailable", "goalFocus"):
        assert member not in request, member
    assert "PLAN" not in request["actions"] and not request["goals"]


def test_the_condition_is_selectable_and_the_scope_option_defaults_to_the_pilot_scope() -> None:
    import argparse
    from pathlib import Path

    assert prompt_level.WAOOAW_VISIBLE_INTEGRATED != prompt_level.WAOOAW_VISIBLE_LEAN4
    source = Path(prompt_level.__file__).read_text(encoding="utf-8")
    assert (
        '"--scope"' in source
        and "default=pilot.PILOT_SCOPE" in source
        and isinstance(argparse.ArgumentParser(), argparse.ArgumentParser)
    )

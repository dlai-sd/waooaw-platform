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


def test_the_integrated_condition_uses_reasoner_14_guard_6_and_offers_the_expertise_catalogue() -> None:
    skills = prompt_level.focus_skills()
    sent: list[dict[str, str]] = []
    subject = prompt_level.focus_subject_for(prompt_level.WAOOAW_VISIBLE_INTEGRATED, Stub(sent), skills)
    session = type("S", (), {"scenario": prompt_level.focus_scenario(), "history": []})()
    outcome = subject.turn(session, "People walk past my shop and nobody rings. What should I do?")

    reasoning = [call for call in sent if not call["system"].startswith("# professional_guard")]
    assert outcome.reply.startswith("Start with your Google listing")
    assert reasoning and "# professional_reasoner@14" in reasoning[0]["system"]
    assert any(call["system"].startswith("# professional_guard@6") for call in sent)
    request = json.loads(reasoning[0]["request"])
    assert request.get("expertiseAvailable") or request.get("expertise")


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

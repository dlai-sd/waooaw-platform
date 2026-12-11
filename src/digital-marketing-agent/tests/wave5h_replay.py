"""Replay harness of the skills 11B, 11C and CMP: the shared Wave4F runner with these three skills wired in, before and after the lead merges the fragments."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §4 (replay harness) and §9 of skills 11b and 11c
# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §9 of Skill CMP
# Constitutional basis: C-041, C-059, C-062

from __future__ import annotations

import json
from typing import Any

import pytest
from wave4f_replay import FIXTURES, Wave4F, block_with_digests, codes, kinds, load_fragment, schema_path, walk

from digital_marketing import skill_audience_match as audience
from digital_marketing import skill_campaign_manager as campaign
from digital_marketing import skill_creative_optimisation as creative
from digital_marketing import tool_loop
from digital_marketing.skill_manifest import build_registry
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolDeclarations

SKILLS = (audience, creative, campaign)
SKILL_IDS = tuple(module.SKILL_ID for module in SKILLS)

__all__ = ["SKILL_IDS", "Wave4F", "build_wave5h", "codes", "kinds", "load", "load_fragment", "schema_path", "walk"]


def load(name: str) -> dict[str, Any]:
    """A hand-authored replay fixture; one with `base` takes the base fixture and replaces its operation, payload keys and tool results."""
    fixture: dict[str, Any] = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    base = fixture.pop("base", None)
    if base is None:
        return fixture
    merged = load(base)
    merged["scenario"] = fixture["scenario"]
    merged["operation"] = fixture.get("operation", merged["operation"])
    merged["payload"] = {**merged["payload"], **fixture.get("payload", {})}
    merged["toolResults"] = {**merged["toolResults"], **fixture.get("toolResults", {})}
    return merged


def build_wave5h(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    """The three skills wired into the router as the adapter wires them after the lead merges the fragments; each test module
    exposes it as its own fixture. The fragment files are read until they are merged, the merged manifests afterwards."""
    operations: dict[tuple[str, str], Any] = {}
    for module in SKILLS:
        operations.update(module.OPERATIONS)
        for key, steps in module.STEPPED_OPERATIONS.items():
            monkeypatch.setitem(tool_loop.STEPPED_OPERATIONS, key, steps)
        for key, types in module.PAYLOAD_TYPES.items():
            monkeypatch.setitem(tool_loop.PAYLOAD_TYPES, key, types)
    declarations = ToolDeclarations(
        {"declarations": [entry for skill_id in SKILL_IDS for entry in load_fragment(skill_id)["declarations"]]}
    )
    registry = build_registry([{"skills": [block_with_digests(skill_id) for skill_id in SKILL_IDS]}])
    return Wave4F(SkillOperationRouter(registry, declarations, operations), OutputGuard(registry), declarations, operations)

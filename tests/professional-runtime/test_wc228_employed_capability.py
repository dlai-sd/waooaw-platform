# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R046 (a governed deliverable capability for local integration; Demo activation separately gated)
# Constitutional basis: C-059, C-101
"""The content-calendar capability joins the declaration only when the declaration switches it on; otherwise the declaration and the frozen baselines are untouched."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from intelligence.discovery import discover
from intelligence.skill_readiness import RUNNABLE_NOW, skill_views
from trial_planner_runtime import load_agent_data

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"


def test_the_committed_declaration_does_not_carry_the_employed_capability() -> None:
    declaration, _ = load_agent_data(CONTRACTS)

    assert "CONTENT_CALENDAR" not in declaration.capabilities
    assert "intelligence" not in json.loads((CONTRACTS / "planner-declaration.v1.json").read_text("utf-8")) or (
        json.loads((CONTRACTS / "planner-declaration.v1.json").read_text("utf-8"))["intelligence"].get("employedCapabilities")
        != "on"
    )


def test_switched_on_the_capability_is_declared_not_trial_safe_and_proposal_only(tmp_path: Path) -> None:
    shutil.copytree(CONTRACTS, tmp_path / "c")
    path = tmp_path / "c/planner-declaration.v1.json"
    document = json.loads(path.read_text("utf-8"))
    document["intelligence"] = {**document.get("intelligence", {}), "employedCapabilities": "on"}
    path.write_text(json.dumps(document), "utf-8")

    declaration, _tools = load_agent_data(tmp_path / "c")

    capability = declaration.capabilities["CONTENT_CALENDAR"]
    assert capability.trial_safe is False and capability.actions == ("PROPOSE",)
    assert capability.skill_id == "CONTENT_STRATEGY_AND_CALENDAR" and capability.tools
    assert "CONTENT_CALENDAR" not in {name for name, item in declaration.capabilities.items() if item.trial_safe}


def test_the_skill_becomes_runnable_only_with_the_capability_declared(tmp_path: Path) -> None:
    from intelligence.skill_readiness import skill_catalogue_from

    catalogue = skill_catalogue_from(CONTRACTS)
    plain, _ = load_agent_data(CONTRACTS)
    shutil.copytree(CONTRACTS, tmp_path / "c")
    path = tmp_path / "c/planner-declaration.v1.json"
    document = json.loads(path.read_text("utf-8"))
    document["intelligence"] = {"employedCapabilities": "on"}
    path.write_text(json.dumps(document), "utf-8")
    switched, _ = load_agent_data(tmp_path / "c")

    def execution(declaration) -> str:
        found = discover(declaration, admitted={"CONTENT_STRATEGY_AND_CALENDAR": "1.0.0"})
        views = skill_views(catalogue, {"CONTENT_STRATEGY_AND_CALENDAR"}, declaration.capabilities, found, set(), set(), set())
        return str(views[0]["execution"])

    assert execution(plain) != RUNNABLE_NOW and execution(switched) == RUNNABLE_NOW

# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder review finding R05
# Constitutional basis: C-059 (Implementation Traceability)
"""D-003: does the employed reasoning call actually consume the DMA L3 domain layer? What the code does today, and the requirement it fails."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from wc225_e_support import ERig
from wc225_support import v2

ROOT = Path(__file__).resolve().parents[2]
PASS_SERVICE = ROOT / "src/business-platform/Services/TrialPass/TrialModelPassService.cs"
NEUTRAL_PINS = {"professional_reasoner@1", "professional_guard@1"}


def _mint_bodies() -> list[dict[str, object]]:
    rig = ERig(lambda request: v2("WAIT"))
    rig.run()
    return list(rig.port._mint.bodies)


def test_the_employed_pass_names_only_the_two_profession_neutral_layers() -> None:
    """Characterisation (passes today): every model call mints a pass for the reasoner or the guard layer, never an L3 layer."""
    bodies = _mint_bodies()
    assert bodies, "the turn made no governed model call"
    assert {body["layer"] for body in bodies} <= NEUTRAL_PINS


def test_the_business_platform_accepts_only_those_two_layers_for_an_employed_pass() -> None:
    source = PASS_SERVICE.read_text(encoding="utf-8")
    block = re.search(r"EmployedLayers\s*=.*?\};", source, re.DOTALL)
    assert block is not None
    assert set(re.findall(r"\[(\w+Pin)\]", block.group(0))) == {"ReasonerLayerPin", "GuardLayerPin"}


@pytest.mark.xfail(
    strict=True,
    reason="D-003: the DMA L3 layer is declared and pinned at hire but no employed reasoning call carries it; consumption needs a "
    "decision on the pass contract (Founder and Chief Enterprise Architect), see the pilot approval package",
)
def test_the_employed_reasoning_call_carries_the_relationships_pinned_domain_layer() -> None:
    """The requirement (fails today): the pass request names the relationship's L3 pin so the provider prompt includes its text."""
    bodies = _mint_bodies()
    assert bodies and all("domainLayer" in body for body in bodies)

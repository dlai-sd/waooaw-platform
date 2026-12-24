# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder review finding R05
# Constitutional basis: C-059 (Implementation Traceability)
"""D-003: does the employed reasoning call actually consume the DMA L3 domain layer? What the code does today, and the requirement it fails."""

from __future__ import annotations

import re
from pathlib import Path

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


def test_the_business_platform_composes_the_pinned_l3_before_the_l4_for_the_employed_reasoner() -> None:
    """D-003 retest (E-2): the pass service builds the prompt text from the relationship's pinned L3 then the L4, once, for mint and authorize.

    The behaviour (text, digest, guard, no-L3, retired, tamper, length) is proven by Wc225EmployedPassTests; the Python side needs no change
    because the mint body stays profession-neutral.
    """
    source = PASS_SERVICE.read_text(encoding="utf-8")
    assert 'domain.Text + "\\n\\n" + layer.Text' in source
    assert source.count("await PromptTextAsync(") == 2
    assert "ArtifactDigest(layer.Text)" not in source
    owner = (ROOT / "src/business-platform/Services/TrialPass/TrialPassInferenceOwner.cs").read_text(encoding="utf-8")
    assert "systemPrompt = grant.PromptText" in owner
    assert "grant.Layer.Text" not in owner

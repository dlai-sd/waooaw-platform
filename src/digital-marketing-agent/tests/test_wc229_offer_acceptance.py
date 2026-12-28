# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (cross-core offer chain, DMA half)
# Constitutional basis: C-059
"""WC-229 cross-core acceptance, DMA half: the proposals the real OFFER skill produces (recorded model reply) become the exact artifact proposal Business
Platform receives (tests/fixtures/wc229/offer-artifact-proposal.json, read by Business Platform's Wc229OfferAcceptanceTests and by the runtime's
tests/professional_evaluation/test_wc229_offer_chain.py). The DMA imports nothing of the runtime's internals, so the conversion is the shared contract's
`proposal_applier` only through the committed fixture's comparison below."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from wave3_replay import Wave3, load

from digital_marketing.skill_offer_pricing import SKILL_ID
from digital_marketing.tool_loop import to_v1_1_output

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "tests/fixtures/wc229/offer-artifact-proposal.json"


def first_offer(wave3: Wave3) -> dict[str, Any]:
    output = wave3.run(load("skill-ofr-three-offers.json"))
    first: dict[str, Any] = to_v1_1_output((SKILL_ID, "PROPOSE_OFFERS"), output)["proposals"][0]
    return first


def test_the_committed_fixture_carries_what_the_real_skill_produces_now(wave3: Wave3) -> None:
    produced = first_offer(wave3)
    committed = json.loads(FIXTURE.read_text(encoding="utf-8"))["artifactProposal"]
    assert {key: value for key, value in committed["content"].items() if key != "payloadType"} == produced["payload"]
    assert committed["plainLanguageSummary"] == produced["title"][:300]

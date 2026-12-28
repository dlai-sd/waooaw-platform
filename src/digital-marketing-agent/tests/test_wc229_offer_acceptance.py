"""WC-229 cross-core acceptance, Python half: the proposals the real OFFER skill produces (recorded model reply) become the exact artifact proposal Business
Platform receives (tests/fixtures/wc229/offer-artifact-proposal.json, read by Business Platform's Wc229OfferAcceptanceTests), and the runtime's checks read the
same fields the platform's restriction check reads."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from wave3_replay import Wave3, load

from digital_marketing.skill_offer_pricing import SKILL_ID
from digital_marketing.tool_loop import to_v1_1_output
from intelligence.continuity import read_continuity
from intelligence.work_product_checks import WorkProductChecks
from proposal_applier import to_artifact_proposal

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "tests/fixtures/wc229/offer-artifact-proposal.json"
CHECKS = WorkProductChecks.from_file(ROOT / "src/digital-marketing-agent/contracts/work-product-checks.v1.json")
NOW = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)


def artifact_proposals(wave3: Wave3) -> list[dict[str, Any]]:
    output = wave3.run(load("skill-ofr-three-offers.json"))
    converted = to_v1_1_output((SKILL_ID, "PROPOSE_OFFERS"), output)
    return [to_artifact_proposal(proposal) for proposal in converted["proposals"]]


def cost(amount: float) -> list[Any]:
    entry = {
        "kind": "facts", "title": "figure.variable_cost", "value": {"value": amount, "unit": "INR", "quote": "q"}, "provenance": "SAID",
        "state": "RECORDED", "id": "e1", "observedAt": "2026-12-27T10:00:00Z", "relationshipId": "rel-1",
    }  # fmt: skip
    return list(read_continuity({"facts": [entry], "goals": [], "approved_offers": []}, now=NOW, relationship_id="rel-1").facts)


def as_proposal(artifact: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "OFFER", "payloadType": artifact["content"]["type"], "summary": artifact["plainLanguageSummary"], "content": artifact["content"]}


def test_the_committed_fixture_is_the_artifact_proposal_the_real_skill_produces_now(wave3: Wave3) -> None:
    first = artifact_proposals(wave3)[0]
    committed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert committed["artifactProposal"] == first
    assert committed["price"] == first["content"]["priceRef"]["value"]


def test_the_real_offer_is_held_when_the_owners_stated_cost_exceeds_its_price_and_not_when_it_does_not(wave3: Wave3) -> None:
    assert CHECKS is not None
    offer = as_proposal(artifact_proposals(wave3)[0])
    price = offer["content"]["priceRef"]["value"]
    _, loss = CHECKS.review(offer, cost(price + 500))
    assert any("contribution_not_positive" in item for item in loss)
    _, profit = CHECKS.review(offer, cost(price - 500))
    assert not any("contribution_not_positive" in item for item in profit)
    committed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert committed["lossMakingCost"] > price > committed["profitableCost"]

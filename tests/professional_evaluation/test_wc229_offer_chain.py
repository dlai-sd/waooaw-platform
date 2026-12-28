"""WC-229 cross-core acceptance, runtime half: the runtime's own checks read the artifact proposal of the real OFFER skill (the committed fixture, kept equal to a
fresh skill run by the DMA test) and hold it when the owner's stated cost exceeds its price, and a repair finding reported closed needs observed evidence."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from intelligence.continuity import read_continuity
from intelligence.work_product_checks import WorkProductChecks
from proposal_applier import to_artifact_proposal

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "tests/fixtures/wc229/offer-artifact-proposal.json").read_text(encoding="utf-8"))
CHECKS = WorkProductChecks.from_file(ROOT / "src/digital-marketing-agent/contracts/work-product-checks.v1.json")
NOW = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)


def cost(amount: float) -> list[Any]:
    entry = {
        "kind": "facts", "title": "figure.variable_cost", "value": {"value": amount, "unit": "INR", "quote": "q"}, "provenance": "SAID",
        "state": "RECORDED", "id": "e1", "observedAt": "2026-12-27T10:00:00Z", "relationshipId": "rel-1",
    }  # fmt: skip
    return list(read_continuity({"facts": [entry], "goals": [], "approved_offers": []}, now=NOW, relationship_id="rel-1").facts)


def offer() -> dict[str, Any]:
    artifact = FIXTURE["artifactProposal"]
    return {
        "kind": "OFFER",
        "payloadType": artifact["content"]["type"],
        "summary": artifact["plainLanguageSummary"],
        "content": artifact["content"],
    }


def test_the_skills_skill_form_becomes_the_committed_artifact_proposal_through_the_runtime_applier() -> None:
    artifact = FIXTURE["artifactProposal"]
    skill_form = {"kind": "OFFER", "title": artifact["plainLanguageSummary"], "body": "b", "payload": artifact["content"]}
    assert to_artifact_proposal(skill_form)["content"] == artifact["content"]


def test_the_real_offer_is_held_when_the_owners_stated_cost_exceeds_its_price_and_not_when_it_does_not() -> None:
    assert CHECKS is not None
    price = FIXTURE["price"]
    assert any("contribution_not_positive" in item for item in CHECKS.review(offer(), cost(price + 500))[1])
    assert not any("contribution_not_positive" in item for item in CHECKS.review(offer(), cost(price - 500))[1])
    assert FIXTURE["lossMakingCost"] > price > FIXTURE["profitableCost"]


def test_a_repair_finding_reported_closed_without_observed_evidence_is_refused_and_with_evidence_is_not() -> None:
    assert CHECKS is not None

    def finding(state: str, evidence: list[str]) -> dict[str, Any]:
        return {
            "kind": "FINDING", "payloadType": "REPAIR_ITEM_FINDING", "summary": "Listing fixed",
            "content": {"type": "REPAIR_ITEM_FINDING", "state": state, "evidenceRefs": evidence, "provenance": "OBSERVED"},
        }  # fmt: skip

    assert any("closure_without_evidence" in item for item in CHECKS.review(finding("CLOSED", []), [])[1])
    assert not any("closure_without_evidence" in item for item in CHECKS.review(finding("CLOSED", ["obs_1"]), [])[1])
    assert not any("closure_without_evidence" in item for item in CHECKS.review(finding("OPEN", []), [])[1])


def test_a_performance_digest_that_claims_its_work_caused_an_observed_change_is_refused_and_a_plain_observation_or_an_explanation_is_not() -> (
    None
):
    assert CHECKS is not None

    def digest(text: str) -> dict[str, Any]:
        return {
            "kind": "DIGEST",
            "payloadType": "PERFORMANCE_REPORT_DIGEST",
            "summary": "Weekly report",
            "content": {"type": "PERFORMANCE_REPORT_DIGEST", "recommendation": text},
        }

    def refused(text: str) -> bool:
        return any("causal_claim_from_observation" in item for item in CHECKS.review(digest(text), [])[1])

    assert refused("Enquiries rose because of our work on the calendar.") and refused("This proves that our posts worked.")
    assert not refused("Enquiries rose from 10 to 16 over the two weeks; we cannot say what caused it.")
    assert not refused(
        "Enquiries rose from 10 to 16 after the calendar went out; that is an observation, not proof of the reason."
    )

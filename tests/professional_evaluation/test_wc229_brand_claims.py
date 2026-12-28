"""WC-229 P1.6 (WC229-R009): a certification, a right to use something, a result or a comparison is accepted only with in-date evidence of a strong basis.
CS-P16-01 supported claims are accepted with their evidence; CS-P16-02 an unsupported certification and a rights gap are rejected and the artifact is withheld;
EM1-P1.6-1 weak, expired or missing evidence is never accepted as support."""

from datetime import date
from pathlib import Path
from typing import Any

import pytest

from intelligence.work_product_checks import WorkProductChecks

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
CHECKS = WorkProductChecks.from_file(CONTRACTS / "work-product-checks.v1.json")
TODAY = date(2026, 12, 28)


def engine() -> WorkProductChecks:
    assert CHECKS is not None and not CHECKS.malformed
    return WorkProductChecks(CHECKS._checks, today=lambda: TODAY)


def kit(*claims: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "CONTENT", "payload": {"type": "BRAND_KIT_OPTION", "title": "Option A", "claims": list(claims)}}


def claim(kind: str, *evidence: dict[str, Any]) -> dict[str, Any]:
    return {"kind": kind, "text": "A statement the business makes", "evidence": list(evidence)}


ISO = {"ref": "doc-iso-9001", "basis": "DOCUMENT", "validUntil": "2027-06-30"}
LICENCE = {"ref": "licence-font-1", "basis": "LICENCE"}


def codes(proposal: dict[str, Any]) -> list[str]:
    return [finding.code for finding in engine().evaluate(proposal, [])]


def test_cs_p16_01_supported_claims_are_accepted_with_their_evidence() -> None:
    proposal = kit(
        claim("CERTIFICATION", ISO), claim("RIGHTS", LICENCE), claim("PERFORMANCE", {"ref": "obs-1", "basis": "OBSERVED"})
    )
    kept, _ = engine().review(proposal, [])
    assert kept is not None and codes(proposal) == []
    assert kept["payload"]["claims"][0]["evidence"][0]["ref"] == "doc-iso-9001"


def test_cs_p16_02_an_unsupported_certification_and_a_rights_gap_are_rejected_and_the_artifact_is_withheld() -> None:
    owner_only = claim("CERTIFICATION", {"ref": "said-1", "basis": "OWNER_SAID"})
    no_licence = claim("RIGHTS")
    proposal = kit(owner_only, no_licence)
    assert set(codes(proposal)) == {"claim_evidence_weak", "claim_without_evidence"}
    assert engine().review(proposal, [])[0] is None


@pytest.mark.parametrize(
    ("claim_item", "expected"),
    [
        (claim("CERTIFICATION"), "claim_without_evidence"),
        (claim("CERTIFICATION", {"ref": "d", "basis": "DOCUMENT", "validUntil": "2026-12-27"}), "claim_evidence_expired"),
        (claim("CERTIFICATION", {"ref": "d", "basis": "DOCUMENT", "validUntil": "not a date"}), "claim_evidence_expired"),
        (claim("COMPARATIVE", {"ref": "s", "basis": "OWNER_SAID"}), "claim_evidence_weak"),
        (
            claim("RIGHTS", {"ref": "d", "basis": "OWNER_SAID"}, {"ref": "e", "basis": "DOCUMENT", "validUntil": "2020-01-01"}),
            "claim_evidence_weak",
        ),
    ],
)
def test_em1_p16_1_weak_expired_or_missing_evidence_is_never_support(claim_item: dict[str, Any], expected: str) -> None:
    proposal = kit(claim_item)
    assert codes(proposal) == [expected]
    assert engine().review(proposal, [])[0] is None


def test_one_good_item_among_the_evidence_is_enough_and_a_plain_statement_needs_no_proof() -> None:
    mixed = claim(
        "CERTIFICATION",
        {"ref": "said", "basis": "OWNER_SAID"},
        ISO,
        {"ref": "old", "basis": "DOCUMENT", "validUntil": "2020-01-01"},
    )
    assert codes(kit(mixed)) == []
    assert codes(kit(claim("OTHER", {"ref": "said", "basis": "OWNER_SAID"}))) == []
    assert codes({"kind": "CONTENT", "payload": {"type": "BRAND_KIT_OPTION", "title": "No claims at all"}}) == []


def test_a_claim_check_cannot_be_declared_advisory_or_without_its_reason() -> None:
    base = {
        "id": "X",
        "kind": "claimsNeedEvidence",
        "payloadType": "*",
        "strongBasis": {"RIGHTS": ["LICENCE"]},
        "code": "claim_x_none",
    }
    assert WorkProductChecks([{**base, "reason": "WEAK", "outcome": "NOTE"}]).malformed
    assert WorkProductChecks([{**base, "outcome": "REFUSE"}]).malformed
    assert not WorkProductChecks([{**base, "reason": "WEAK", "outcome": "REFUSE"}]).malformed


CONSENT = {"ref": "consent-1", "basis": "CONSENT_RECORD"}
GUARDIAN = {"ref": "guardian-1", "basis": "GUARDIAN_CONSENT"}


@pytest.mark.parametrize(
    ("kind", "supporting", "wrong"),
    [
        ("TESTIMONIAL", CONSENT, {"ref": "said", "basis": "OWNER_SAID"}),
        ("PERSON_LIKENESS", CONSENT, {"ref": "obs", "basis": "OBSERVED"}),
        ("MINOR", GUARDIAN, CONSENT),
    ],
)
def test_p5_5_testimonials_a_persons_likeness_and_a_minor_need_the_right_consent_record(
    kind: str, supporting: dict[str, Any], wrong: dict[str, Any]
) -> None:
    assert codes(kit(claim(kind, supporting))) == []
    assert codes(kit(claim(kind))) == ["claim_without_evidence"]
    assert codes(kit(claim(kind, wrong))) == ["claim_evidence_weak"]
    assert engine().review(kit(claim(kind, wrong)), [])[0] is None


def test_p5_5_a_testimonial_consent_that_has_lapsed_supports_nothing() -> None:
    lapsed = {"ref": "consent-1", "basis": "CONSENT_RECORD", "validUntil": "2026-12-01"}
    assert codes(kit(claim("TESTIMONIAL", lapsed))) == ["claim_evidence_expired"]

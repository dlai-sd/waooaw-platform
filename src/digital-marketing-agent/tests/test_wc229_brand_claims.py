"""WC-229 P1.6: the payloads that may carry claims declare them in one closed shape, and the shape is the one the runtime's claim check reads (the check itself
is proved in tests/professional_evaluation/test_wc229_brand_claims.py; the DMA never imports the runtime)."""

import hashlib
import json
from pathlib import Path

import pytest

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
CARRIERS = ("BRAND_KIT_OPTION", "AD_TEXT_DRAFT")


def load(name: str) -> dict:
    return json.loads((CONTRACTS / "proposal-payloads" / f"{name}.schema.json").read_text())


@pytest.mark.parametrize("name", CARRIERS)
def test_a_carrier_declares_the_closed_claim_shape(name: str) -> None:
    claims = load(name)["properties"]["claims"]
    item = claims["items"]
    assert item["additionalProperties"] is False and item["required"] == ["kind", "text", "evidence"]
    assert set(item["properties"]["kind"]["enum"]) == {"CERTIFICATION", "RIGHTS", "PERFORMANCE", "COMPARATIVE", "TESTIMONIAL", "PERSON_LIKENESS", "MINOR", "OTHER"}
    evidence = item["properties"]["evidence"]["items"]
    assert evidence["additionalProperties"] is False and set(evidence["properties"]["basis"]["enum"]) == {
        "DOCUMENT",
        "REGISTRY",
        "LICENCE",
        "OBSERVED",
        "CONSENT_RECORD",
        "GUARDIAN_CONSENT",
        "OWNER_SAID",
    }
    assert "claims" not in load(name)["required"]


@pytest.mark.parametrize("name", CARRIERS)
def test_the_skill_block_pins_the_current_schema_bytes(name: str) -> None:
    digest = "sha256:" + hashlib.sha256((CONTRACTS / "proposal-payloads" / f"{name}.schema.json").read_bytes()).hexdigest()
    blocks = (CONTRACTS / "skill-blocks.v1.json").read_text()
    assert f'"payloadType": "{name}",\n          "schemaDigest": "{digest}"' in blocks


def test_every_claim_check_names_the_bases_that_can_support_each_kind() -> None:
    checks = json.loads((CONTRACTS / "work-product-checks.v1.json").read_text())["checks"]
    claim_checks = [check for check in checks if check["kind"] == "claimsNeedEvidence"]
    assert {check["reason"] for check in claim_checks} == {"MISSING", "EXPIRED", "WEAK"}
    for check in claim_checks:
        assert check["outcome"] == "REFUSE" and check["strongBasis"]["CERTIFICATION"] == ["DOCUMENT", "REGISTRY"]

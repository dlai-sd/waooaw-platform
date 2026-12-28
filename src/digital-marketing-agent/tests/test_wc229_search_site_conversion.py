# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.1 (WC229-R023; CS-P51-02 structural binding)
# Constitutional basis: C-049, C-059
"""STRUCTURAL checks only. They show that the search, website, conversion and lifecycle payloads state that execution is the owner's (no write path, no receipt) and
must cite the business's own evidence. They do NOT show that drafts are differentiated between businesses or good: that is a judged question (obligation
P5.1-DIFFERENTIATION in validation/evidence/wc229/registers/outstanding-acceptance-obligations.csv)."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts" / "proposal-payloads"
PLAN_ONLY = ("WEBSITE_PAGE_TEXT", "LOCAL_SEO_CONTENT", "CONVERSION_CONTENT")


def load(name: str) -> dict:
    return json.loads((CONTRACTS / f"{name}.schema.json").read_text())


@pytest.mark.parametrize("name", PLAN_ONLY)
def test_a_page_change_states_it_is_a_plan_the_owner_applies_and_carries_no_receipt(name):
    properties = load(name)["properties"]
    assert properties["planOnly"] == {"const": True} and properties["applyBy"] == {"const": "OWNER_BY_HAND"}
    assert not any("receipt" in key.lower() or key in ("executed", "published", "applied") for key in properties)
    assert {"planOnly", "applyBy"} <= set(load(name)["required"])


@pytest.mark.parametrize("name", PLAN_ONLY)
def test_a_draft_that_says_it_was_applied_or_is_not_a_plan_does_not_validate(name):
    schema = load(name)
    validator = Draft202012Validator(schema)
    base = {"planOnly": False, "applyBy": "OWNER_BY_HAND"}
    assert any("planOnly" in "/".join(str(p) for p in e.path) for e in validator.iter_errors(base))
    assert any(
        "applyBy" in "/".join(str(p) for p in e.path)
        for e in Draft202012Validator(schema).iter_errors({"planOnly": True, "applyBy": "PLATFORM"})
    )
    assert any(
        e.validator == "additionalProperties"
        for e in validator.iter_errors({"planOnly": True, "applyBy": "OWNER_BY_HAND", "receiptRef": "r-1"})
    )


def test_a_lifecycle_message_is_never_automatic_and_needs_the_owner_batch_approval():
    properties = load("LIFECYCLE_MESSAGE_DRAFT")["properties"]
    assert properties["automatic"] == {"const": False} and properties["approvalMode"] == {"const": "OWNER_APPROVES_BATCH"}
    assert not any("receipt" in key.lower() for key in properties)


@pytest.mark.parametrize("name", [*PLAN_ONLY, "LIFECYCLE_MESSAGE_DRAFT"])
def test_the_payload_must_cite_the_business_own_evidence_or_facts(name):
    required = set(load(name)["required"])
    assert "evidence" in required or "factsUsed" in required

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.5 (WC229-R027; CS-P55-01 binding)
# Constitutional basis: C-049, C-059
"""STRUCTURAL checks only; they do not verify accessibility or localisation competency. They show that an asset for use carries a non-empty alt text field and that a
model-declared language which differs from the asked one is refused. A declared language says nothing about the language of the content, and a non-empty alt text says
nothing about whether it describes the picture. Actual language detection, meaning preservation, untranslated-content detection, alt-text quality and layout readability
are open obligations (validation/evidence/wc229/registers/outstanding-acceptance-obligations.csv)."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from digital_marketing.skill_wave4f_common import screen_text

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
SCHEMA = json.loads((CONTRACTS / "proposal-payloads" / "MEDIA_ASSET_FOR_USE.schema.json").read_text())
RULES = {"banned": [], "approved": []}


def test_structure_alt_text_field_is_required_and_non_empty_on_an_asset_for_use():
    required = set(SCHEMA["required"])
    assert "altText" in required
    validator = Draft202012Validator(SCHEMA)
    for value in ("", None):
        errors = list(validator.iter_errors({"altText": value}))
        assert any("altText" in "/".join(str(p) for p in error.path) for error in errors)
    assert any(error.validator == "required" and "altText" in error.message for error in validator.iter_errors({}))


@pytest.mark.parametrize("asked,declared", [("hi-IN", "en-IN"), ("mr-IN", "hi-IN")])
def test_structure_a_declared_language_that_differs_from_the_asked_one_is_refused(asked, declared):
    assert screen_text(["text"], language=asked, raw_language=declared, rules=RULES, owned=set()) == "language_mismatch"
    assert screen_text(["text"], language=asked, raw_language=asked, rules=RULES, owned=set()) == ""

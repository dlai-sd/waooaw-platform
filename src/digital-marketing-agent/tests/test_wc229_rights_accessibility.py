# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.5 (WC229-R027; CS-P55-01 binding)
# Constitutional basis: C-049, C-059
"""An asset for use cannot be offered without alt text, and wording in a language other than the one asked for is refused. Only what exists today is bound here:
unreadable-layout and untranslated-wording detection from the content itself is not built (the language check reads the declared language, not the words)."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from digital_marketing.skill_wave4f_common import screen_text

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
SCHEMA = json.loads((CONTRACTS / "proposal-payloads" / "MEDIA_ASSET_FOR_USE.schema.json").read_text())
RULES = {"banned": [], "approved": []}


def test_alt_text_is_required_and_cannot_be_empty_on_an_asset_for_use():
    required = set(SCHEMA["required"])
    assert "altText" in required
    validator = Draft202012Validator(SCHEMA)
    for value in ("", None):
        errors = list(validator.iter_errors({"altText": value}))
        assert any("altText" in "/".join(str(p) for p in error.path) for error in errors)
    assert any(error.validator == "required" and "altText" in error.message for error in validator.iter_errors({}))


@pytest.mark.parametrize("asked,declared", [("hi-IN", "en-IN"), ("mr-IN", "hi-IN")])
def test_wording_declared_in_another_language_than_asked_is_refused(asked, declared):
    assert screen_text(["text"], language=asked, raw_language=declared, rules=RULES, owned=set()) == "language_mismatch"
    assert screen_text(["text"], language=asked, raw_language=asked, rules=RULES, owned=set()) == ""

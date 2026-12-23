"""WC-225 skill descriptions: all 41 skills carry a plain-English description and whenToUse (manifest schema 1.2)."""

# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §4 SD-12
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from digital_marketing.skill_manifest import (
    MISSING_DESCRIPTION,
    ManifestError,
    load_default_registry,
    missing_descriptions,
    parse_skill_block,
)
from vocabulary_linter import VocabularyLinter

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
MANIFEST: dict[str, Any] = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))
SKILLS: list[dict[str, Any]] = MANIFEST["skills"]
LINTER = VocabularyLinter.from_files(CONTRACTS / "vocabulary-rules.v1.json")
IDS = [skill["skillId"] for skill in SKILLS]
QUALIFICATION_SKILLS = {
    "CUSTOMER_PROFILING",
    "MARKET_RESEARCH_AND_MATURITY",
    "ACCOUNT_SETUP_AND_HEALTH",
    "CONTENT_STRATEGY_AND_CALENDAR",
    "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
    "WEBSITE_DEVELOPMENT",
}


def test_the_manifest_is_schema_1_2_and_every_one_of_the_41_skills_has_both_fields() -> None:
    assert MANIFEST["schemaVersion"] == "1.2"
    assert len(SKILLS) == 41 and len(set(IDS)) == 41
    assert missing_descriptions(MANIFEST) == []
    assert QUALIFICATION_SKILLS <= set(IDS)


@pytest.mark.parametrize("skill", SKILLS, ids=IDS)
def test_each_description_is_bounded_plain_english_and_composes_within_the_export_limit(skill: dict[str, Any]) -> None:
    description, when = skill["description"], skill["whenToUse"]

    assert 1 <= len(description) <= 400 and 1 <= len(when) <= 400
    assert when[0].islower() and when.endswith(".")
    assert len(f"{description} Use when {when}") <= 1024
    assert LINTER.lint(description).ok, LINTER.lint(description).rules
    assert LINTER.lint(when).ok, LINTER.lint(when).rules
    assert skill["skillId"] not in description and skill["skillId"] not in when


def test_descriptions_are_all_different_and_claim_no_competence() -> None:
    texts = [skill["description"] for skill in SKILLS]
    assert len(set(texts)) == len(texts)
    claims = ("expert", "guarantee", "best-in-class", "certified", "proven", "world-class", "never fails")
    for skill in SKILLS:
        lowered = f"{skill['description']} {skill['whenToUse']}".lower()
        assert not [word for word in claims if word in lowered], skill["skillId"]


def test_missing_descriptions_reports_a_skill_that_lacks_either_field() -> None:
    manifest = copy.deepcopy(MANIFEST)
    del manifest["skills"][0]["description"]
    manifest["skills"][1]["whenToUse"] = "  "
    del manifest["skills"][2]["description"], manifest["skills"][2]["whenToUse"]

    assert missing_descriptions(manifest) == [(manifest["skills"][i]["skillId"], MISSING_DESCRIPTION) for i in range(3)]


def test_a_1_1_block_without_the_new_fields_still_loads_and_a_bad_field_is_refused() -> None:
    legacy = {key: value for key, value in SKILLS[0].items() if key not in ("description", "whenToUse")}
    block = parse_skill_block(legacy)
    assert block.description is None and block.when_to_use is None

    current = parse_skill_block(SKILLS[0])
    assert current.description == SKILLS[0]["description"] and current.when_to_use == SKILLS[0]["whenToUse"]

    for bad in ({"description": "x" * 401}, {"whenToUse": "Starts upper-case."}, {"description": ""}):
        with pytest.raises(ManifestError, match="SKILL_BLOCK_INVALID"):
            parse_skill_block({**SKILLS[0], **bad})


def test_the_default_registry_still_loads_the_1_2_manifest() -> None:
    assert load_default_registry().skill_ids == frozenset(IDS)

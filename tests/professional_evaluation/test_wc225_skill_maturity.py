# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-30
# Constitutional basis: C-059 (Implementation Traceability)
"""Skill maturity inventory: drift, the 41 skills, the level order, the qualification-six gate and the honest report."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import skill_maturity_inventory as inventory  # noqa: E402

LEVELS = ["REGISTERED", "INSTRUCTION_COMPLETE", "EXECUTABLE", "PORTABLE", "BEHAVIOURALLY_QUALIFIED"]
SIX = (
    "CUSTOMER_PROFILING",
    "MARKET_RESEARCH_AND_MATURITY",
    "ACCOUNT_SETUP_AND_HEALTH",
    "CONTENT_STRATEGY_AND_CALENDAR",
    "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
    "WEBSITE_DEVELOPMENT",
)


@pytest.fixture(scope="module")
def fresh() -> dict[str, Any]:
    return inventory.build_inventory()


@pytest.fixture(scope="module")
def committed() -> dict[str, Any]:
    return json.loads(inventory.INVENTORY.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def test_the_committed_inventory_matches_a_fresh_run(fresh: dict[str, Any]) -> None:
    assert inventory.INVENTORY.read_text(encoding="utf-8") == inventory.render(fresh), (
        "run scripts/skill_maturity_inventory.py --write"
    )


def test_all_41_skills_are_present_and_the_schema_and_order_are_fixed(committed: dict[str, Any]) -> None:
    blocks = json.loads((inventory.CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    assert committed["schema"] == "waooaw.skill-maturity-inventory/v1"
    assert committed["levelOrder"] == LEVELS
    assert len(committed["skills"]) == 41
    assert sorted(item["skillId"] for item in committed["skills"]) == sorted(block["skillId"] for block in blocks)
    assert sum(committed["counts"]["levels"].values()) == 41
    assert committed["baseline"]["levels"]["REGISTERED"] == 41


def test_a_level_needs_every_lower_level(committed: dict[str, Any]) -> None:
    for skill in committed["skills"]:
        checks = skill["checks"]
        reached = LEVELS.index(skill["level"])
        assert checks["registered"] is True
        assert (reached >= 1) == checks["instruction"]["complete"]
        if reached >= 2:
            assert checks["instruction"]["complete"] and checks["executable"]["complete"]
        if reached >= 3:
            assert checks["portable"]["status"] == "VALID"


def test_the_six_qualification_skills_are_executable_at_least(committed: dict[str, Any]) -> None:
    by_id = {item["skillId"]: item for item in committed["skills"]}
    below = [skill_id for skill_id in SIX if LEVELS.index(by_id[skill_id]["level"]) < LEVELS.index("EXECUTABLE")]
    assert not below, f"E gate failed, below EXECUTABLE: {below}"
    for skill_id in SIX:
        assert by_id[skill_id]["checks"]["instruction"]["complete"]
        assert by_id[skill_id]["checks"]["executable"]["complete"]


def test_no_skill_is_behaviourally_qualified(committed: dict[str, Any]) -> None:
    assert committed["counts"]["levels"]["BEHAVIOURALLY_QUALIFIED"] == 0
    assert all(item["level"] != "BEHAVIOURALLY_QUALIFIED" for item in committed["skills"])
    assert all(item["checks"]["behaviourallyQualified"] is False for item in committed["skills"])


def test_the_report_keeps_exports_and_levels_on_separate_lines_and_never_calls_structure_qualified(
    committed: dict[str, Any],
) -> None:
    lines = inventory.report(committed)
    exports = [line for line in lines if line.startswith("exports valid: ")]
    assert exports == [f"exports valid: {committed['counts']['exportsValid']}/41"]
    level_lines = [line for line in lines if line.startswith("level ")]
    assert [line.split(":")[0] for line in level_lines] == [f"level {level}" for level in LEVELS]
    assert not set(exports) & set(level_lines)
    for line in lines:
        if "INSTRUCTION_COMPLETE" in line or "EXECUTABLE" in line:
            assert "qualified" not in line.casefold()


def test_the_vocabulary_check_ignores_machine_format_but_not_owner_copy() -> None:
    text = '## ROLE\nx\n## OUTPUT CONTRACT\n`{"a": 1}` Return JSON only\n## EXAMPLES\nA `code` b\n'
    assert "JSON" not in inventory.lint_text(text)
    assert "code" not in inventory.lint_text(text)

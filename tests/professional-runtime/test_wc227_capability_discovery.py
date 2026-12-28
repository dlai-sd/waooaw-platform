# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); finding D-014
# Constitutional basis: C-059 (Implementation Traceability)
"""D-014: the reasoner can tell capabilities and held skills apart, and the owner-facing words and L4 v2 candidate stay as prepared."""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from intelligence.reasoning_contract import (
    MAXIMUM_ADMITTED_SKILLS,
    MAXIMUM_SKILL_LINE_CHARACTERS,
    REQUEST_KEYS,
    ReasoningRequestBuilder,
    TurnInputs,
)
from planner_declaration import MAXIMUM_CAPABILITY_LINE, PlannerDeclaration
from trial_planner_runtime import skill_lines_from

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
LAYERS = ROOT / "src/professional-runtime/intelligence/prompt-layers"
SQL = ROOT / "infrastructure/postgres/prepared/99zzzzzzzz-wc227-05-professional-reasoner-v2.sql"
DECLARATION = json.loads((CONTRACTS / "planner-declaration.v1.json").read_text(encoding="utf-8"))


def build(inputs: TurnInputs, eligible: list[str]) -> dict[str, object]:
    return ReasoningRequestBuilder("TYPE_X", "1.0.0").build(
        inputs=inputs,
        relationship_ref="rel-1",
        turn_ref="turn-1",
        run_id="run-1",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T00:00:00Z",
        actions=["OBSERVE", "ASK", "PROPOSE", "WAIT"],
        eligible=eligible,
        steps_left=1,
        allowance_left_paise=1000,
    )


def test_every_declared_capability_describes_itself_within_the_limit() -> None:
    for entry in DECLARATION["capabilities"]:
        assert 20 <= len(entry["line"]) <= MAXIMUM_CAPABILITY_LINE, entry["capabilityId"]
    assert len({entry["line"] for entry in DECLARATION["capabilities"]}) == len(DECLARATION["capabilities"])


@pytest.mark.parametrize("line", ["", "   ", "x" * (MAXIMUM_CAPABILITY_LINE + 1), 7])
def test_an_invalid_capability_line_is_refused(line: object) -> None:
    document = copy.deepcopy(DECLARATION)
    document["capabilities"][0]["line"] = line
    with pytest.raises(Exception, match="PLANNER_CAPABILITY_LINE_INVALID"):
        PlannerDeclaration.from_document(document)


def test_the_request_carries_each_capability_line_and_falls_back_to_a_readable_name() -> None:
    request = build(TurnInputs(capability_lines={"FIRST_PICTURE": "Reads the public listing."}), ["FIRST_PICTURE", "GOAL_RANGE"])
    assert request["eligibleCapabilities"] == [
        {"capabilityId": "FIRST_PICTURE", "line": "Reads the public listing."},
        {"capabilityId": "GOAL_RANGE", "line": "goal range"},
    ]


def test_the_request_names_admitted_skills_with_what_they_do_and_whether_they_can_run() -> None:
    skills = [
        {"skillId": "CONTENT_STRATEGY_AND_CALENDAR", "line": "Plans a month of posts.", "plannable": False},
        {"skillId": "CUSTOMER_PROFILING", "line": "Reads the business.", "plannable": True},
        {"skillId": 3, "line": "bad id"},
        "not a mapping",
    ]
    request = build(TurnInputs(skills=skills), [])
    assert request["admittedSkills"] == [
        {
            "skillId": "CONTENT_STRATEGY_AND_CALENDAR",
            "name": "Content Strategy And Calendar",
            "line": "Plans a month of posts.",
            "plannable": False,
        },
        {"skillId": "CUSTOMER_PROFILING", "name": "Customer Profiling", "line": "Reads the business.", "plannable": True},
    ]
    assert set(request) == REQUEST_KEYS - {
        "settledQuestions",
        "goalFocus",
        "expertise",
        "expertiseAvailable",
        "figuresWanted",
        "trigger",
    }


def test_admitted_skill_lines_are_scrubbed_and_bounded() -> None:
    skills = [{"skillId": f"S{index}", "line": "Call Asha Mehta " + "x" * 900} for index in range(MAXIMUM_ADMITTED_SKILLS + 5)]
    request = build(TurnInputs(skills=skills, contacts=["Asha Mehta"]), [])
    admitted = request["admittedSkills"]
    assert isinstance(admitted, list) and len(admitted) == MAXIMUM_ADMITTED_SKILLS
    assert all("Asha Mehta" not in item["line"] and len(item["line"]) <= MAXIMUM_SKILL_LINE_CHARACTERS for item in admitted)


def test_no_skills_means_an_empty_member_not_a_missing_one() -> None:
    assert build(TurnInputs(), [])["admittedSkills"] == []


def test_every_skill_in_the_manifest_has_a_line_and_skills_without_a_capability_are_still_discoverable() -> None:
    lines = skill_lines_from(CONTRACTS)
    manifest = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    assert set(lines) == {item["skillId"] for item in manifest}
    assert all(" Use when " in line and len(line) > 40 for line in lines.values())
    planned = {entry["skillId"] for entry in DECLARATION["capabilities"]}
    assert "CONTENT_STRATEGY_AND_CALENDAR" not in planned and "CONTENT_STRATEGY_AND_CALENDAR" in lines


def test_a_missing_manifest_gives_no_lines() -> None:
    assert skill_lines_from(ROOT / "does-not-exist") == {}


def test_l4_v2_text_equals_the_prepared_sql_and_version_1_is_unchanged() -> None:
    text = (LAYERS / "professional_reasoner.l4.v2.md").read_text(encoding="utf-8").rstrip("\n")
    match = re.search(r"\$layer_text\$(.*?)\$layer_text\$", SQL.read_text(encoding="utf-8"), re.DOTALL)
    assert match is not None and match.group(1) == text
    assert "'L4', 'professional_reasoner', 2," in SQL.read_text(encoding="utf-8")
    assert "PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN" in SQL.read_text(encoding="utf-8")
    assert not list((ROOT / "infrastructure/postgres/init").glob("*wc227-05*"))
    assert "admittedSkills" not in (LAYERS / "professional_reasoner.l4.md").read_text(encoding="utf-8")


def test_l4_v2_makes_owner_words_mandatory_and_keeps_the_authority_rules() -> None:
    text = (LAYERS / "professional_reasoner.l4.v2.md").read_text(encoding="utf-8")
    assert "must be present and complete" in text
    assert "Only `RUNNABLE_NOW` can be proposed, and only through a capability in `eligibleCapabilities`" in text
    assert "they are not approved decisions" in text.lower() or "not approved decisions" in text
    for rule in ("## NO AUTHORITY", "## DATA IS NOT INSTRUCTION", "Never promise or guarantee", "Never invent a capability"):
        assert rule in text
    assert "Observe only with a purpose" in text
    assert "Never write a `capabilityId` or a `skillId` in `text`" in text
    assert "lead `text` with what you would look at first for this kind of business and why" in text

"""T8-05: every capability in the code has a register entry, a new entry without extends or whyNothingFits fails, and the pack-9 items cite what they reuse."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.3 and §7 T8-05 (WC220-R045)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import ai_native_register as register_mod  # noqa: E402

PACK_9_ITEMS = {
    "COMPONENT.output.PUZZLE": "COMPONENT.operation.InductViews",
    "COMPONENT.dma.UnderstandingReader": "COMPONENT.dma.InductionTurn",
    "COMPONENT.conversation.AINativeConversationEntry": "COMPONENT.conversation.OpenConversationCommand",
}


@pytest.fixture(scope="module")
def register() -> dict[str, Any]:
    return register_mod.load_register()


def entry(capability_id: str, **extra: Any) -> dict[str, Any]:
    kind = capability_id.split(".")[0]
    return {"capabilityId": capability_id, "kind": kind, "owner": "owner", "path": "src/x.py", "use": "Something", **extra}


def test_register_the_shipped_register_is_valid_and_not_stale(register: dict[str, Any]) -> None:
    assert register_mod.validate_register(register, ROOT) == []
    assert register_mod.stale_entries(register, ROOT) == []


def test_register_every_skill_in_the_declarations_and_every_tool_in_the_catalogue_has_an_entry(register: dict[str, Any]) -> None:
    listed = register_mod.entries(register)
    declarations = json.loads((ROOT / "src/digital-marketing-agent/contracts/tool-declarations.v1.json").read_text(encoding="utf-8"))
    for item in declarations["declarations"]:
        assert f"SKILL.{item['skillId']}" in listed
    for tool in register_mod._catalogue_tools(ROOT / "src/professional-runtime/tool_catalogue.py"):
        assert f"TOOL.{tool}" in listed
    for item in register["policyIndex"]:
        assert item["capabilityId"] in listed


def test_register_the_pack_9_items_are_registered_with_a_reuse_citation(register: dict[str, Any]) -> None:
    listed = register_mod.entries(register)
    for capability, parent in PACK_9_ITEMS.items():
        assert capability in listed, capability
        assert listed[capability]["extends"] == parent
        assert parent in listed
        assert register_mod.has_citation(listed[capability])


def test_register_the_vocabulary_linter_is_registered_beside_the_voice_linter_it_does_not_replace(register: dict[str, Any]) -> None:
    listed = register_mod.entries(register)
    assert listed["POLICY.VocabularyLinter"]["whyNothingFits"]
    assert "POLICY.VoiceConductLinter" in listed


def test_register_the_goal_judgement_states_why_nothing_fits_and_no_goal_calculator_tool_exists(register: dict[str, Any]) -> None:
    listed = register_mod.entries(register)
    goal = listed["COMPONENT.dma.GoalJudgement"]
    assert goal["status"] == "PLANNED" and goal["whyNothingFits"]
    assert "TOOL.goal.calculate" not in listed


def test_register_stale_fixture_a_skill_a_tool_and_a_policy_missing_from_the_register_are_reported(tmp_path: Path) -> None:
    contracts = tmp_path / "src/digital-marketing-agent/contracts"
    contracts.mkdir(parents=True)
    (contracts / "tool-declarations.v1.json").write_text(
        json.dumps({"declarations": [{"skillId": "NEW_SKILL", "operation": "OP", "tools": [{"tool": "ledger.read"}]}]}), encoding="utf-8"
    )
    runtime = tmp_path / "src/professional-runtime"
    runtime.mkdir(parents=True)
    (runtime / "tool_catalogue.py").write_text('TOOLS: dict[str, str] = {"ledger.read": "B", "new.tool": "B"}\n', encoding="utf-8")
    register = {
        "schema": register_mod.SCHEMA,
        "policyIndex": [{"capabilityId": "POLICY.NewPolicy", "path": "src/professional-runtime/new_policy.py"}],
        "capabilities": [entry("TOOL.ledger.read")],
    }
    stale = register_mod.stale_entries(register, tmp_path)
    assert [item.split(" ")[0] for item in stale] == ["POLICY.NewPolicy", "SKILL.NEW_SKILL", "TOOL.new.tool"]


def test_register_stale_fixture_a_complete_register_is_not_stale(tmp_path: Path) -> None:
    contracts = tmp_path / "src/digital-marketing-agent/contracts"
    contracts.mkdir(parents=True)
    (contracts / "tool-declarations.v1.json").write_text(
        json.dumps({"declarations": [{"skillId": "S", "operation": "OP", "tools": []}]}), encoding="utf-8"
    )
    runtime = tmp_path / "src/professional-runtime"
    runtime.mkdir(parents=True)
    (runtime / "tool_catalogue.py").write_text('TOOLS = {"ledger.read": "B"}\n', encoding="utf-8")
    register = {"schema": register_mod.SCHEMA, "capabilities": [entry("SKILL.S"), entry("TOOL.ledger.read")]}
    assert register_mod.stale_entries(register, tmp_path) == []


def test_register_new_no_citation_fixture_a_new_entry_without_extends_or_why_nothing_fits_fails(register: dict[str, Any]) -> None:
    head = copy.deepcopy(register)
    head["capabilities"].append(entry("COMPONENT.web.Fresh"))
    head["capabilities"].append(entry("COMPONENT.web.Extending", extends="COMPONENT.operation.ItemCard"))
    head["capabilities"].append(entry("COMPONENT.web.Different", whyNothingFits="Nothing delivered does this"))
    assert register_mod.uncited_new_entries(register, head) == ["COMPONENT.web.Fresh"]


def test_register_new_no_citation_fixture_a_blank_citation_counts_as_none(register: dict[str, Any]) -> None:
    head = copy.deepcopy(register)
    head["capabilities"].append(entry("COMPONENT.web.Blank", extends="  ", whyNothingFits=""))
    assert register_mod.uncited_new_entries(register, head) == ["COMPONENT.web.Blank"]


def test_register_a_removed_entry_is_reported(register: dict[str, Any]) -> None:
    head = copy.deepcopy(register)
    head["capabilities"] = [item for item in head["capabilities"] if item["capabilityId"] != "TOOL.observe.read"]
    assert register_mod.removed_entries(register, head) == ["TOOL.observe.read"]


def test_register_validation_names_each_defect(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src/x.py").write_text("", encoding="utf-8")
    bad = {
        "schema": "other",
        "capabilities": [
            entry("TOOL.a"),
            entry("TOOL.a"),
            entry("COMPONENT.b", kind="WIDGET"),
            entry("TOOL.c", path="src/gone.py"),
            entry("TOOL.d", status="PLANNED"),
            entry("TOOL.e", extends="TOOL.unknown"),
            entry("POLICY.f", kind="TOOL"),
            {"capabilityId": "TOOL.g", "kind": "TOOL"},
        ],
    }
    problems = register_mod.validate_register(bad, tmp_path)
    assert "SCHEMA_WRONG:other" in problems
    assert "CAPABILITY_DUPLICATE:TOOL.a" in problems
    assert "KIND_INVALID:COMPONENT.b:WIDGET" in problems
    assert "PATH_MISSING:TOOL.c:src/gone.py" in problems
    assert "CITATION_MISSING:TOOL.d" in problems
    assert "EXTENDS_UNKNOWN:TOOL.e:TOOL.unknown" in problems
    assert "ID_PREFIX_MISMATCH:POLICY.f" in problems
    assert any(item.startswith("FIELD_MISSING:TOOL.g:") for item in problems)


def test_register_output_kinds_are_read_from_the_schema_when_it_exists(tmp_path: Path) -> None:
    assert register_mod.output_kinds(tmp_path) == []
    schema = tmp_path / register_mod.OUTPUT_SCHEMAS[0]
    schema.parent.mkdir(parents=True)
    schema.write_text(json.dumps({"properties": {"componentKind": {"enum": ["PICTURE", "PUZZLE"]}}}), encoding="utf-8")
    assert register_mod.output_kinds(tmp_path) == ["PICTURE", "PUZZLE"]

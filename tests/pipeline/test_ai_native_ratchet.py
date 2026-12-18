"""T8-02: each of the five AI-native ratchet conditions has a failing and a passing fixture, and a missing exemption is never granted."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.2 and §7 T8-02 (WC220-R042)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import copy
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import ai_native_coverage as coverage  # noqa: E402
import run_ai_native_ratchet as ratchet  # noqa: E402
from vocabulary_linter import VocabularyLinter, VocabularyRules  # noqa: E402

RULES = ROOT / "src/digital-marketing-agent/contracts/vocabulary-rules.v1.json"
ALLOWED = frozenset({"context.read", "ledger.read", "observe.read", "llm.complete", "policy.check"})


def declaration(skill: str, tools: list[str], operation: str = "OP") -> dict[str, Any]:
    return {"skillId": skill, "skillVersion": "1.0.0", "operation": operation, "tools": [{"tool": tool, "required": False} for tool in tools]}


FULL = ["observe.read", "llm.complete", "ledger.read", "policy.check"]


def baseline_for(declarations: list[dict[str, Any]]) -> dict[str, Any]:
    measured = coverage.measure_proxy(declarations)
    return {**measured, "measuredOn": "2026-12-17", "schema": "waooaw.ai-native-coverage-baseline/v1"}


def exemption(rule: int, scope: str, reason: str = "A recorded reason in plain words") -> dict[str, Any]:
    return {"exemptionId": f"EX-{rule}", "rule": rule, "scope": scope, "reason": reason, "recordedBy": "Founder", "date": "2026-12-18"}


def make_inputs(**changes: Any) -> ratchet.Inputs:
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", FULL)]
    rules = replace(VocabularyRules.from_path(RULES), reject_unresolved_tokens=False)
    linter = VocabularyLinter(rules)
    inputs = ratchet.Inputs(
        declarations=declarations,
        base_declarations=copy.deepcopy(declarations),
        allowed_tools=ALLOWED,
        baseline=baseline_for(declarations),
        base_baseline=baseline_for(declarations),
        exemptions=[],
        linter_for=lambda path: linter,
        allowed_kinds=frozenset({"PICTURE", "PLAN_WITH_RANGE"}),
        schema_kinds=frozenset({"PICTURE", "PLAN_WITH_RANGE"}),
        base_schema_kinds=frozenset({"PICTURE", "PLAN_WITH_RANGE"}),
        registered_kinds=frozenset({"PICTURE", "PLAN_WITH_RANGE"}),
    )
    return replace(inputs, **changes)


def failed(inputs: ratchet.Inputs) -> dict[int, list[str]]:
    conditions, _, _ = ratchet.evaluate(inputs)
    return {item.number: item.findings for item in conditions if not item.ok}


def test_ratchet_pass_every_condition_passes_on_a_clean_head() -> None:
    assert failed(make_inputs()) == {}


def test_ratchet_1_fail_an_operation_that_declares_a_tool_outside_the_allowed_set() -> None:
    declarations = [declaration("SKILL_A", [*FULL, "email.send"]), declaration("SKILL_B", FULL)]
    found = failed(make_inputs(declarations=declarations, base_declarations=declarations, baseline=baseline_for(declarations)))
    assert list(found) == [1]
    assert "email.send" in found[1][0]


def test_ratchet_1_fail_a_planned_tool_is_refused_until_its_handler_exists() -> None:
    assert ratchet.PLANNED_TOOL_HANDLERS["goal.calculate"] == "src/professional-runtime/tool_handlers/goal.py"
    declarations = [declaration("SKILL_A", [*FULL, "goal.calculate"]), declaration("SKILL_B", FULL)]
    assert 1 in failed(make_inputs(declarations=declarations, base_declarations=declarations))


def test_ratchet_2_fail_a_share_below_the_recorded_baseline() -> None:
    lowered = [declaration("SKILL_A", FULL), declaration("SKILL_B", ["llm.complete", "ledger.read", "policy.check"])]
    found = failed(make_inputs(declarations=lowered, base_declarations=lowered))
    assert list(found) == [2]
    assert "observe" in found[2][0]


def test_ratchet_2_fail_a_new_skill_without_the_declaration_lowers_the_share() -> None:
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", FULL), declaration("SKILL_C", ["llm.complete", "ledger.read", "policy.check"])]
    base = declarations[:2]
    found = failed(make_inputs(declarations=declarations, base_declarations=base))
    assert 2 in found and "observe" in found[2][0]


def test_ratchet_2_fail_a_baseline_file_lowered_against_the_base_without_an_exemption() -> None:
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", ["llm.complete", "ledger.read", "policy.check"])]
    higher = baseline_for([declaration("SKILL_A", FULL), declaration("SKILL_B", FULL)])
    found = failed(make_inputs(declarations=declarations, base_declarations=declarations, baseline=baseline_for(declarations), base_baseline=higher))
    assert any("baseline file lowers observe" in item for item in found[2])


def test_ratchet_2_pass_a_recorded_exemption_for_the_proxy_key_lets_it_through() -> None:
    lowered = [declaration("SKILL_A", FULL), declaration("SKILL_B", ["llm.complete", "ledger.read", "policy.check"])]
    inputs = make_inputs(declarations=lowered, base_declarations=lowered, exemptions=[exemption(2, "observe")])
    assert failed(inputs) == {}


def test_ratchet_3_fail_an_added_customer_string_with_a_banned_term() -> None:
    added = [ratchet.AddedLine("web/locales/en/outputs.json", '  "message": "Our CTR went up this week",')]
    found = failed(make_inputs(added_lines=added))
    assert list(found) == [3]
    assert "CTR" in found[3][0]


def test_ratchet_3_fail_an_added_hindi_string_with_a_likelihood_number() -> None:
    added = [ratchet.AddedLine("web/locales/hi/outputs.json", '  "message": "इसकी संभावना 80 प्रतिशत है",')]
    assert 3 in failed(make_inputs(added_lines=added))


def test_ratchet_3_pass_plain_words_ids_and_authoring_notes() -> None:
    added = [
        ratchet.AddedLine("web/locales/en/outputs.json", '  "message": "How many people tapped on us",'),
        ratchet.AddedLine("web/locales/en/outputs.json", '  "hintKey": "vocab.hint.CTR",'),
        ratchet.AddedLine("web/locales/en/outputs.json", '  "description": "SWOT is only named here for authors",'),
    ]
    assert failed(make_inputs(added_lines=added)) == {}


def test_ratchet_3_fail_when_no_rules_exist_to_lint_with_it_does_not_pass_silently() -> None:
    added = [ratchet.AddedLine("web/locales/en/outputs.json", '  "message": "Hello",')]
    assert 3 in failed(make_inputs(added_lines=added, linter_for=lambda path: None))


def test_ratchet_4_fail_an_output_kind_outside_the_catalogue() -> None:
    kinds = {"src/digital-marketing-agent/contracts/output-catalogue.v1.json": ["PICTURE", "WEB_PAGE"]}
    found = failed(make_inputs(catalogue_kinds=kinds))
    assert list(found) == [4]
    assert "WEB_PAGE" in found[4][0]


def test_ratchet_4_fail_a_new_schema_kind_with_no_register_entry() -> None:
    found = failed(make_inputs(schema_kinds=frozenset({"PICTURE", "PLAN_WITH_RANGE", "GAME"})))
    assert any("GAME" in item for item in found[4])


@pytest.mark.parametrize(
    "source",
    [
        "<button onClick={save}>Save</button>",
        '<form action="/post"><input name="x" /></form>',
        '<a href="https://example.com">Open</a>',
        "<div onClick={() => go()}>Tap</div>",
    ],
)
def test_ratchet_4_fail_an_output_component_with_a_command_element(source: str) -> None:
    found = failed(make_inputs(component_sources={"web/components/outputs/Evil.tsx": f"export const X = () => ({source});"}))
    assert 4 in found


def test_ratchet_4_pass_a_catalogue_kind_and_a_pointing_target_or_direct_move() -> None:
    kinds = {"src/digital-marketing-agent/contracts/output-catalogue.v1.json": ["PICTURE"]}
    source = (
        "export const X = () => (<section><button data-point-target=\"a\" onClick={point}>This</button>"
        "<input type=\"range\" data-direct-move=\"b\" onChange={move} /><a href=\"workbench:goals\">Goals</a></section>);"
    )
    assert failed(make_inputs(catalogue_kinds=kinds, component_sources={"web/components/outputs/Ok.tsx": source})) == {}


def test_ratchet_5_fail_a_new_skill_without_observe_ledger_and_policy() -> None:
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", FULL), declaration("SKILL_NEW", ["llm.complete"])]
    found = failed(make_inputs(declarations=declarations, baseline=baseline_for(declarations[:2])))
    assert 5 in found
    assert "observe.read, ledger.read, policy.check" in found[5][0]


def test_ratchet_5_pass_a_new_skill_with_the_three_declarations() -> None:
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", FULL), declaration("SKILL_NEW", FULL)]
    assert failed(make_inputs(declarations=declarations, baseline=baseline_for(declarations[:2]))) == {}


def test_ratchet_5_pass_an_existing_skill_is_not_a_new_skill() -> None:
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", ["llm.complete"])]
    base = declarations
    assert 5 not in failed(make_inputs(declarations=declarations, base_declarations=base, baseline=baseline_for(declarations)))


def test_ratchet_5_pass_a_recorded_exemption_for_the_new_skill() -> None:
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", FULL), declaration("SKILL_NEW", ["llm.complete"])]
    inputs = make_inputs(declarations=declarations, baseline=baseline_for(declarations[:2]), exemptions=[exemption(5, "SKILL_NEW")])
    assert 5 not in failed(inputs)


@pytest.mark.parametrize("blank", ["reason", "recordedBy", "date", "scope"])
def test_an_exemption_with_an_empty_field_is_never_honoured(blank: str) -> None:
    row = exemption(5, "SKILL_NEW")
    row[blank] = "  "
    declarations = [declaration("SKILL_A", FULL), declaration("SKILL_B", FULL), declaration("SKILL_NEW", ["llm.complete"])]
    inputs = make_inputs(declarations=declarations, baseline=baseline_for(declarations[:2]), exemptions=[row])
    conditions, honoured, ignored = ratchet.evaluate(inputs)
    assert honoured == []
    assert len(ignored) == 1 and blank in ignored[0]
    assert not conditions[4].ok


def test_an_exemption_for_a_rule_that_is_not_a_condition_is_ignored() -> None:
    _, honoured, ignored = ratchet.evaluate(make_inputs(exemptions=[exemption(9, "anything")]))
    assert honoured == [] and "not a ratchet condition" in ignored[0]


def test_the_shipped_exemption_file_holds_no_exemption_the_gate_granted_itself() -> None:
    import yaml

    document = yaml.safe_load(ratchet.EXEMPTIONS.read_text(encoding="utf-8"))
    for row in document["exemptions"]:
        assert all(str(row.get(name) or "").strip() for name in ratchet.EXEMPTION_FIELDS)


def test_the_result_document_carries_the_head_and_the_five_outcomes() -> None:
    conditions, honoured, ignored = ratchet.evaluate(make_inputs())
    head = "a" * 40
    document = ratchet.result_document(conditions, honoured, ignored, head, "b" * 40, "origin/main", False)
    assert document["head"] == head and document["ok"] is True
    assert [item["number"] for item in document["conditions"]] == [1, 2, 3, 4, 5]
    json.dumps(document)


def test_an_unknown_base_fails_closed_and_never_passes(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    with pytest.raises(ratchet.RatchetUnavailable, match="BASE_UNRESOLVED"):
        ratchet.build_inputs(tmp_path, "origin/does-not-exist")


def test_the_real_declarations_are_inside_the_allowed_tool_set() -> None:
    allowed = ratchet.tools_in_catalogue()
    for item in coverage.load_declarations():
        assert {entry["tool"] for entry in item["tools"]} <= allowed


def test_glob_matching_spans_folders_only_with_double_star() -> None:
    pattern = ratchet.glob_regex("web/**/locales/**/*.json")
    assert pattern.match("web/app/locales/hi/outputs.json")
    assert pattern.match("web/locales/en/outputs.json")
    assert not pattern.match("web/app/other/outputs.json")

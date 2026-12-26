# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R040 (architectural separation: dependency boundary, contract consumption, behaviour)
# Constitutional basis: C-059, C-101
"""Architectural separation as behaviour, not only as a scan of the diff. The scanner (scripts/check_architectural_separation.py) is one control; these are the
others: the reusable mechanisms import nothing of the DMA implementation, carry none of its identifiers, and do what a *supplied* definition tells them to,
so a different definition changes the behaviour with no change of code. The synthetic definitions here are test inputs, not a second professional. The numeric
figure roles are shown to be supplied data in test_wc228_numeric_support.py (test_the_core_reads_which_clauses_are_targets_and_budgets_...)."""

from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from intelligence import ask_ledger
from intelligence.text_gate import REPEATED_QUESTION, UNSUPPORTED_CLAIM, TextGate, load_domain_guards, merge_guards

ROOT = Path(__file__).resolve().parents[2]
CONFIG = yaml.safe_load((ROOT / "validation/architectural-separation.v1.yaml").read_text("utf-8"))
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))
MECHANISMS = ROOT / "src/professional-runtime/intelligence"
BP_CONTEXT = ROOT / "src/business-platform/Services/Context"
DOMAIN_GUARDS = ROOT / "src/digital-marketing-agent/contracts/domain-guards"
BP_PASS = ROOT / "src/business-platform/Services/TrialPass"
# The reusable mechanisms of increment A; each is driven by supplied data.
CHANGED = (
    "numeric_support",
    "ask_ledger",
    "text_gate",
    "engagement_policy",
    "employed_model_port",
    "domain_knowledge",
    "skill_planning",
    "goal_progress",
)
CHANGED_CS = ("OwnerMemoryService", "ConversationHistoryReader", "ContextSnapshotBuilder", "ContextReadService")
DMA_WORDS = [word.lower() for word in CONFIG["dma_identifiers"]]


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text("utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_no_module_of_the_professional_runtime_core_imports_the_dma_implementation() -> None:
    offenders = {
        str(path.relative_to(ROOT)): sorted(
            name for name in _imports(path) if "digital_marketing" in name or "digital-marketing" in name
        )
        for path in MECHANISMS.glob("*.py")
    }

    assert {key: value for key, value in offenders.items() if value} == {}


@pytest.mark.parametrize("name", CHANGED)
def test_a_reusable_mechanism_of_increment_a_names_no_dma_identifier(name: str) -> None:
    text = (MECHANISMS / f"{name}.py").read_text("utf-8").lower()

    assert [word for word in DMA_WORDS if word in text] == []


@pytest.mark.parametrize("name", CHANGED_CS)
def test_a_reusable_business_platform_service_of_increment_a_names_no_dma_identifier(name: str) -> None:
    text = (BP_CONTEXT / f"{name}.cs").read_text("utf-8").lower()

    assert [word for word in DMA_WORDS if word in text] == []


def test_the_per_layer_binding_names_only_the_platforms_own_layers() -> None:
    text = (BP_PASS / "TrialPassInferenceOwner.cs").read_text("utf-8").lower()

    assert [word for word in DMA_WORDS if word in text] == []
    assert "professional_reasoner" in text and "professional_guard" in text


def test_the_dma_implementation_does_not_import_the_runtime_core_internals() -> None:
    # the professional supplies data (declaration, guards, skills) through contracts; it does not reach into the mechanisms
    offenders = {
        str(path.relative_to(ROOT)): sorted(name for name in _imports(path) if name.startswith("intelligence"))
        for path in (ROOT / "src/digital-marketing-agent").rglob("*.py")
    }

    assert {key: value for key, value in offenders.items() if value} == {}


class _Clear:
    def check(self, text: str, language: str) -> list[str]:
        return []


class _NoLabel:
    def classify(self, text: str, language: str, script: str) -> str:
        return "NONE"


def _gate(texts: dict[str, Any]) -> TextGate:
    return TextGate(
        merge_guards(DECLARATION["guards"], load_domain_guards(DOMAIN_GUARDS, None)), texts, _Clear(), _NoLabel(), None
    )


def test_the_refusal_wording_is_whatever_the_supplied_definition_says() -> None:
    other = copy.deepcopy(DECLARATION["texts"])
    other["guard.unsupported.line"] = {"en-IN": "SENTINEL-UNSUPPORTED"}
    dma, supplied = _gate(DECLARATION["texts"]), _gate(other)

    assert supplied.refusal_line([UNSUPPORTED_CLAIM], "en-IN", "native") == "SENTINEL-UNSUPPORTED"
    assert dma.refusal_line([UNSUPPORTED_CLAIM], "en-IN", "native") != "SENTINEL-UNSUPPORTED"
    # a reason the supplied definition did not change keeps its own line
    assert supplied.refusal_line([REPEATED_QUESTION], "en-IN", "native") == dma.refusal_line(
        [REPEATED_QUESTION], "en-IN", "native"
    )


def test_a_definition_without_a_line_for_a_reason_has_no_borrowed_dma_wording() -> None:
    bare = {key: value for key, value in DECLARATION["texts"].items() if key != "guard.unsupported.line"}

    assert _gate(bare).refusal_line([UNSUPPORTED_CLAIM], "en-IN", "native") is None


def test_the_ask_ledger_is_subject_agnostic_and_works_on_any_professions_words() -> None:
    asked = [ask_ledger.Asked("Which mill line runs the night shift at your plant?", True, 2.0)]

    repeated = ask_ledger.repeated_questions(
        "Could you tell me which mill line runs the night shift at your plant?", asked, "Let us plan the week."
    )
    fresh = ask_ledger.repeated_questions("What is your quarterly output target for the plant?", asked, "Let us plan the week.")

    assert repeated and not fresh


def test_the_guard_vocabulary_lives_in_the_declaration_and_not_in_the_mechanisms() -> None:
    runtime_text = " ".join(
        (MECHANISMS / f"{name}.py").read_text("utf-8") for name in ("text_gate", "numeric_support", "ask_ledger")
    )
    english = [value["en-IN"] for key, value in DECLARATION["texts"].items() if key.startswith("guard.") and "en-IN" in value]

    assert english and all(line not in runtime_text for line in english)

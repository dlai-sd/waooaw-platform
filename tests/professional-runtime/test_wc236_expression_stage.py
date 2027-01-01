"""WC-236 R015: one expression stage for the layer's composer and the trial reply composer, and work-product integrity."""

# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md §WC236-R015 (one expression stage)
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conversation_layer.composer import VoiceComposer
from conversation_layer.expression import ExpressionStage, checked_model_reply, violates_guards
from conversation_layer.language import LanguageService
from trial_planner_runtime import checked_composed_reply, violates_declared_guards

ROOT = Path(__file__).resolve().parents[2]
GUARDS = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text(encoding="utf-8"))[
    "guards"
]
DRAFT = "Thank you. Who are your customers?"
ANSWERS = [
    {"reply": "Slow afternoons are common for bakeries. Who are your customers?"},
    {"reply": "A suggestion: try a lunch-hour offer."},
    {"reply": "See https://example.com. Who are your customers?"},
    {"reply": "We guarantee the result for your bakery. Who are your customers?"},
    {"reply": ""},
    None,
]


@pytest.mark.parametrize("answer", ANSWERS)
def test_r015_the_trial_composer_is_accepted_or_refused_exactly_as_the_one_expression_stage_decides(answer) -> None:
    assert checked_composed_reply(answer, DRAFT) == checked_model_reply(answer, DRAFT)
    reply = checked_model_reply(answer, DRAFT)
    if reply is not None:
        assert violates_declared_guards(reply, GUARDS) == violates_guards(reply, GUARDS)
    assert ExpressionStage().accept_model_reply(answer, DRAFT, GUARDS) == (
        None if reply is None or violates_guards(reply, GUARDS) else reply
    )


def test_r015_the_layer_composer_uses_the_same_expression_stage_and_linter() -> None:
    composer = VoiceComposer(None, LanguageService(("en-IN",)), model_enabled=False)
    stage = composer.__dict__["_expression"]
    assert isinstance(stage, ExpressionStage) and stage.linter is composer.__dict__["_linter"]


@pytest.mark.parametrize(
    ("kind", "text"),
    [
        ("AD_COPY", "Tired of dry bread? Want fresh sourdough? Order today and get ₹99 off your first box."),
        ("SCREENPLAY", "INT. BAKERY - DAWN\n\nMEERA lifts a tray.\n\nMEERA\nThe first loaf is for the neighbours.\n\nFADE OUT."),
        ("CONTENT_DRAFT", "**Slow dough, better taste.** Visit us this Sunday.\n\n#sourdough"),
    ],
)
def test_r015_a_work_product_keeps_its_meaning_and_integrity_through_the_layer(kind: str, text: str) -> None:
    composer = VoiceComposer(None, LanguageService(("en-IN",)), model_enabled=False)
    expressed = composer.work_product(kind, text)
    assert (expressed.kind, expressed.text, expressed.lint_rules) == (kind, text, ())


def test_r015_a_customer_message_keeps_its_advisory_check_and_a_non_draft_is_refused() -> None:
    composer = VoiceComposer(None, LanguageService(("en-IN",)), model_enabled=False)
    assert composer.work_product("MESSAGE_OUTBOUND", "What? Why?").lint_rules == ("MORE_THAN_ONE_QUESTION",)
    with pytest.raises(ValueError):
        composer.work_product("FINDING", "x")

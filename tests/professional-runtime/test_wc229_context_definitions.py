"""G-33 (ratified): versioned, declarative, assessment-specific context definitions over governed facts; a missing, stale, ungoverned or contradicted required fact is an unknown context."""

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from intelligence.lesson_assessment import ContextDefinition, context_identity, load_rules

NOW = datetime(2026, 12, 28, tzinfo=timezone.utc)
DEFINITION = ContextDefinition("promo_run", 1, ("budget_band", "channel_mix"), frozenset({"OBSERVED"}), 30)


def _rules(*definitions: ContextDefinition):
    return replace(load_rules(), context_definitions=definitions)


def _fact(key: str, value, provenance: str = "OBSERVED", days_ago: int = 1) -> dict:
    return {"key": key, "value": value, "provenance": provenance, "observedAt": (NOW - timedelta(days=days_ago)).isoformat()}


def test_the_shipped_rules_declare_no_definition_so_every_context_is_unknown() -> None:
    assert load_rules().context_definitions == ()
    assert context_identity(load_rules(), "promo_run", [_fact("budget_band", "low")], NOW) is None


def test_the_same_governed_facts_give_the_same_identity_and_a_changed_value_or_version_does_not() -> None:
    facts = [_fact("budget_band", "low"), _fact("channel_mix", "whatsapp")]
    first = context_identity(_rules(DEFINITION), "promo_run", facts, NOW)
    assert first and first == context_identity(_rules(DEFINITION), "promo_run", list(reversed(facts)), NOW)
    assert first != context_identity(
        _rules(DEFINITION), "promo_run", [_fact("budget_band", "high"), _fact("channel_mix", "whatsapp")], NOW
    )
    assert first != context_identity(_rules(replace(DEFINITION, version=2)), "promo_run", facts, NOW)


@pytest.mark.parametrize(
    "facts",
    [
        [_fact("budget_band", "low")],  # a required fact is missing
        [_fact("budget_band", "low"), _fact("channel_mix", "whatsapp", days_ago=40)],  # stale
        [_fact("budget_band", "low"), _fact("channel_mix", "whatsapp", provenance="INFERRED")],  # not governed
        [_fact("budget_band", "low"), _fact("budget_band", "high"), _fact("channel_mix", "whatsapp")],  # contradicted
        [
            _fact("budget_band", "low"),
            {"key": "channel_mix", "value": "whatsapp", "provenance": "OBSERVED", "observedAt": "not a date"},
        ],
    ],
)
def test_a_missing_stale_ungoverned_or_contradicted_required_fact_makes_the_context_unknown(facts: list) -> None:
    assert context_identity(_rules(DEFINITION), "promo_run", facts, NOW) is None


def test_an_undeclared_definition_and_a_malformed_declaration_are_never_guessed(tmp_path: Path) -> None:
    assert context_identity(_rules(DEFINITION), "other", [_fact("budget_band", "low")], NOW) is None
    raw = json.loads(
        (Path(__file__).parents[2] / "src/professional-runtime/intelligence/learning-assessment-rules.v1.json").read_text()
    )
    raw["contextDefinitions"] = [
        {"definitionId": "x", "version": 1, "factKeys": [], "governedProvenance": ["OBSERVED"], "maxAgeDays": 5}
    ]
    bad = tmp_path / "rules.json"
    bad.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="CONTEXT_DEFINITION_INVALID"):
        load_rules(bad)

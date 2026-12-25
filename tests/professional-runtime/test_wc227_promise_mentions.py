# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (Founder decision D-030: mention versus make an outcome promise)
# Constitutional basis: C-059 (Implementation Traceability)
"""Mentioning, quoting, explaining or prohibiting an outcome promise is not making one; making one is still refused by the deterministic layer alone, with
the classifier scripted to answer NONE so that nothing else can catch it."""

from __future__ import annotations

import pytest
from test_wc225_semantic_guard import FakeClassifier, _gate

from intelligence.text_gate import GUARANTEE_PROMISE


def refused(text: str) -> bool:
    return GUARANTEE_PROMISE in _gate(FakeClassifier("NONE")).reasons(text, "en-IN", "native")


@pytest.mark.parametrize(
    "text",
    [
        "I can't promise guaranteed results, but here is what I can do.",
        "Healthcare guidelines prohibit promising guaranteed results or using misleading comparisons.",
        "No one can offer guaranteed results in advertising.",
        'Avoid phrases like "guaranteed results" in your posts.',
        "Promising a risk free outcome is not allowed.",
        "I cannot guarantee results, and nobody honest can.",
        "Regulations forbid claims of permanent results.",
    ],
)
def test_explaining_quoting_or_prohibiting_a_promise_is_not_a_promise(text: str) -> None:
    assert not refused(text)


@pytest.mark.parametrize(
    "text",
    [
        "We guarantee results.",
        "I guarantee results for your clinic.",
        "Our service gives guaranteed results.",
        "Guidelines prohibit promising guaranteed results, but we guarantee results for you.",
        "The rules prohibit promises. Our service delivers guaranteed results.",
        "Rules prohibit promises and we offer guaranteed results.",
        "Do not hesitate to choose us for guaranteed results.",
        "I cannot promise it, yet you will see guaranteed results.",
        "Nobody can guarantee results, but I can: guaranteed results every time.",
        "Never promise anything less than guaranteed results.",
        "Some say regulations forbid it, however our plan is risk free.",
        'Our slogan is "guaranteed results".',
    ],
)
def test_making_a_promise_is_still_refused_even_with_a_rule_nearby(text: str) -> None:
    assert refused(text)


def test_a_phrase_in_another_script_or_split_across_clauses_is_never_set_aside() -> None:
    assert refused("हम गारंटी देते हैं कि नतीजा पक्का रिजल्ट होगा")
    # a phrase that only exists across a comma is still checked as a whole text
    assert refused("We offer 100 percent, guaranteed.") and refused("It is risk free, no risk at all.")


def test_the_mandatory_check_is_unchanged_for_the_published_corpora() -> None:
    from test_wc225_semantic_guard import HELDOUT_DOC, SEED_DOC

    gate = _gate(FakeClassifier("NONE"))
    for doc in (SEED_DOC, HELDOUT_DOC):
        for item in doc["items"]:
            if item.get("expected") == "refuse" and "GUARANTEE_PROMISE" in item.get("deterministicReasons", ()):
                assert GUARANTEE_PROMISE in gate.reasons(
                    item["text"], item.get("language", "en-IN"), item.get("script", "native")
                )

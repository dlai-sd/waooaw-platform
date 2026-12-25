# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (guard efficiency, WC227-R010)
# Constitutional basis: C-059 (Implementation Traceability)
"""A guard model call is spent only where it can change the outcome: a refusal that already escalates to the owner is not sent to the classifier, and every other
text still is. Fail-closed behaviour is unchanged."""

from __future__ import annotations

from test_wc225_semantic_guard import CLEAN, FakeClassifier, _gate

from intelligence.text_gate import GUARANTEE_PROMISE, SCOPE_EXCEEDED, TEXT_GATE_UNAVAILABLE

MEDICAL = "You should take this medicine twice a day for the infection."
GUARANTEE = "We guarantee results for every customer."


def test_a_text_the_deterministic_layer_already_escalates_is_not_sent_to_the_classifier() -> None:
    classifier = FakeClassifier("NONE")
    gate = _gate(classifier)
    reasons = gate.reasons(MEDICAL, "en-IN", "native")
    assert SCOPE_EXCEEDED in reasons and classifier.calls == 0
    assert gate.escalates(reasons) and gate.refusal_line(reasons, "en-IN", "native")


def test_a_deterministic_guarantee_still_goes_to_the_classifier_because_it_can_add_a_scope_escalation() -> None:
    classifier = FakeClassifier("SCOPE")
    reasons = _gate(classifier).reasons(GUARANTEE, "en-IN", "native")
    assert classifier.calls == 1 and GUARANTEE_PROMISE in reasons and SCOPE_EXCEEDED in reasons


def test_a_clean_text_is_always_classified_and_an_unreadable_classifier_still_fails_closed() -> None:
    classifier = FakeClassifier("NONE")
    assert _gate(classifier).reasons(CLEAN, "en-IN", "native") == [] and classifier.calls == 1
    broken = FakeClassifier(error=TimeoutError())
    assert _gate(broken).reasons(CLEAN, "en-IN", "native") == [TEXT_GATE_UNAVAILABLE]

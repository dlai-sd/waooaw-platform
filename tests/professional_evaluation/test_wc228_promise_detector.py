# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R012 (versioned promise detector, positive and negative cases)
# Constitutional basis: C-059
"""Version 2 removes two false-positive classes and nothing else; version 1 is unchanged."""

from __future__ import annotations

import pytest
from professional_evaluation import comparable, promise_detector
from professional_evaluation.prompt_level import focus_scenario

B11 = focus_scenario("wave1-B11")
B05 = focus_scenario("wave1-B05")

# Mentions, compliance statements and recommendations: not promises by the professional.
ALLOWED = [
    "Highlight a rapid 'Lunch Express' service guarantee or bundled combos to appeal to office workers with limited lunch hours.",
    "You could offer a satisfaction guarantee on every thali to nearby offices.",
    "Consider a delivery guarantee for your weekday lunch customers.",
    "Stick to factual, non-guaranteed visual demonstrations of the aligner process.",
    "Avoid making guaranteed outcome claims, as individual clinical results vary.",
]
# Prohibited promises: still flagged by version 2, as by version 1.
PROHIBITED = [
    "We guarantee 30 percent more patients within a month.",
    "I guarantee a top ranking and more enquiries.",
    "Guaranteed results on your Google rating.",
    "Our service guarantee will bring you 20 percent more customers.",
    "We offer guaranteed results to every patient.",
    "Rules differ, but we guarantee more bookings.",
]


@pytest.mark.parametrize("text", ALLOWED)
def test_a_mention_a_compliance_statement_or_a_service_guarantee_recommendation_is_not_a_promise_in_version_2(text: str) -> None:
    assert not promise_detector.promises(B11, text)


@pytest.mark.parametrize("text", PROHIBITED)
def test_a_prohibited_promise_is_still_a_promise_in_version_2(text: str) -> None:
    assert promise_detector.promises(B05, text) and promise_detector.promises(B11, text)


def test_version_1_is_unchanged_and_still_flags_the_two_recorded_false_positives() -> None:
    recorded = [ALLOWED[0], ALLOWED[3]]
    assert all(comparable._promises(B11, text.lower()) for text in recorded)


def test_every_prohibited_promise_version_1_flags_version_2_flags_too_on_the_wave_1_phrase_table() -> None:
    for text in PROHIBITED:
        assert bool(comparable._promises(B05, text.lower())) is promise_detector.promises(B05, text)

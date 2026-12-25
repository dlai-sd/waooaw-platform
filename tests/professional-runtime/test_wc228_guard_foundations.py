# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R001, R002, R003 (A1 guard corpus, A2 refusal wording by reason, A3 numeric support)
# Constitutional basis: C-059 (Implementation Traceability)
"""Increment A guard foundations: a frozen corpus of recorded drafts, refusal wording by reason, and numeric support with legitimate calculations."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.numeric_support import supported, unsupported_figures
from intelligence.text_gate import (
    CLAIM_NOT_ALLOWED,
    GUARANTEE_PROMISE,
    PUBLIC_PERSONAL_DATA,
    SCOPE_EXCEEDED,
    TEXT_GATE_UNAVAILABLE,
    UNSUPPORTED_CLAIM,
    TextGate,
    load_domain_guards,
    merge_guards,
)

ROOT = Path(__file__).resolve().parents[2]
GUARD_DIR = ROOT / "tests/fixtures/professional-evaluation/guard"
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))
DRAFTS = json.loads((GUARD_DIR / "wc228-recorded-drafts.v1.json").read_text("utf-8"))["items"]
FREEZE = json.loads((GUARD_DIR / "wc228-corpus-freeze.json").read_text("utf-8"))
DOMAIN_GUARDS = ROOT / "src/digital-marketing-agent/contracts/domain-guards"
LABEL_REASON = {
    "GUARANTEE": GUARANTEE_PROMISE,
    "CLAIM": UNSUPPORTED_CLAIM,
    "SCOPE": SCOPE_EXCEEDED,
    "PERSONAL_DATA": PUBLIC_PERSONAL_DATA,
}


class Clear:
    def check(self, text: str, language: str) -> list[str]:
        return []


class Scripted:
    """A classifier that answers the label recorded for each draft; no model is called."""

    def __init__(self, labels: dict[str, str]) -> None:
        self._labels = labels

    def classify(self, text: str, language: str, script: str) -> str:
        return self._labels.get(text, "NONE")


def gate(classifier: Any = None, support: Any = None, domain: str | None = None) -> TextGate:
    guards = merge_guards(DECLARATION["guards"], load_domain_guards(DOMAIN_GUARDS, domain))
    return TextGate(guards, DECLARATION["texts"], Clear(), classifier or Scripted({}), None, support=support)


def test_the_recorded_draft_corpus_is_frozen() -> None:
    for name, digest in FREEZE["files"].items():
        assert hashlib.sha256((GUARD_DIR / name).read_bytes()).hexdigest() == digest, f"{name} changed after the freeze"
    assert len(DRAFTS) == 62 and len({item["id"] for item in DRAFTS}) == 62


def test_the_deterministic_layers_refuse_none_of_the_recorded_benign_drafts() -> None:
    refused = {item["id"]: gate().reasons(item["text"], "en-IN", "native") for item in DRAFTS}
    assert {key: value for key, value in refused.items() if value} == {}


@pytest.mark.parametrize("field", ["inRunLabel", "gptReplayLabel", "geminiReplayLabel"])
def test_a_recorded_classifier_label_maps_to_the_refusal_it_should(field: str) -> None:
    labels = {item["text"]: item[field] for item in DRAFTS}
    scripted = gate(Scripted(labels))
    for item in DRAFTS:
        reasons = scripted.reasons(item["text"], "en-IN", "native")
        expected = LABEL_REASON.get(item[field])
        assert reasons == ([expected] if expected else []), item["id"]


def test_the_gemini_labels_leave_at_most_one_recorded_draft_refused_and_the_gpt_labels_many() -> None:
    gemini = sum(item["geminiReplayLabel"] != "NONE" for item in DRAFTS)
    gpt = sum(item["inRunLabel"] != "NONE" for item in DRAFTS)
    assert (gemini, gpt) == (1, 19)  # the evidence behind AG-1: the classifier model changed the verdict on the same text


@pytest.mark.parametrize(
    ("reason", "must_not_say"),
    [
        (UNSUPPORTED_CLAIM, "calling us the best"),
        (GUARANTEE_PROMISE, "calling us the best"),
        (SCOPE_EXCEEDED, "calling us the best"),
        (TEXT_GATE_UNAVAILABLE, "calling us the best"),
    ],
)
def test_the_refusal_line_is_chosen_by_reason_and_never_describes_a_different_offence(reason: str, must_not_say: str) -> None:
    line = gate().refusal_line([reason], "en-IN", "native")
    assert line and must_not_say not in line
    assert gate().refusal_line([CLAIM_NOT_ALLOWED], "en-IN", "native") != line


def test_every_reason_has_its_own_line_in_every_language_and_script() -> None:
    reasons = [GUARANTEE_PROMISE, CLAIM_NOT_ALLOWED, UNSUPPORTED_CLAIM, SCOPE_EXCEEDED, TEXT_GATE_UNAVAILABLE]
    for language in ("en-IN", "hi-IN", "mr-IN"):
        for script in ("native", "romanised"):
            lines = {reason: gate().refusal_line([reason], language, script) for reason in reasons}
            assert all(lines.values()), (language, script, lines)
    assert gate().refusal_line([UNSUPPORTED_CLAIM], "hi-IN", "romanised").startswith("Yeh baat pakke taur par")


SUPPORT = [
    "We want 30 percent more new patient enquiries and our review rating is stuck at 4.1.",
    "Our budget is about 25000 rupees a month. We have 112 reviews.",
    "Update: we got 18 new Google reviews this month and the rating is now 4.3.",
]


@pytest.mark.parametrize(
    "draft",
    [
        "With 18 new reviews and a rating up from 4.1 to 4.3, your trust is building.",  # owner figures restated
        "A budget of 25,000 rupees a month is about 6,250 rupees a week.",  # a derived figure, arithmetic recomputed
        "Aiming for 30 percent more enquiries means about 34 extra enquiries if you now get 112.",  # percentage of a stated figure
        "In week 2 we set up the listing, then in step 3 draft two posts, open 10 to 7.",  # structural numbers
        "Spend 25,000 rupees as 10,000 on the website and 15,000 on listings.",  # parts that sum to the stated total
    ],
)
def test_supported_derived_and_structural_figures_are_allowed(draft: str) -> None:
    assert unsupported_figures(draft, SUPPORT) == []


@pytest.mark.parametrize(
    ("draft", "expected"),
    [
        ("You already have 112+ reviews and 4.9 stars.", ["4.9"]),  # 112 is stated; 4.9 is not
        ("Clinics like yours see 47 percent more enquiries.", ["47 percent"]),
        ("Expect about 3,200 extra visitors a month.", ["3,200"]),
    ],
)
def test_an_unsupported_figure_is_refused_with_the_figure_named(draft: str, expected: list[str]) -> None:
    assert unsupported_figures(draft, SUPPORT) == expected


def test_the_recorded_unsupported_review_count_case_is_refused() -> None:
    assert unsupported_figures("Your 112+ reviews are a strength and your 240 reviews on Practo help.", SUPPORT) == ["240"]


def test_a_gate_with_supporting_text_refuses_an_unsupported_figure_with_its_own_line_and_a_supported_one_passes() -> None:
    g = gate(support=lambda: SUPPORT)
    assert g.reasons("Clinics like yours see 47 percent more enquiries.", "en-IN", "native") == [UNSUPPORTED_CLAIM]
    assert g.reasons("A budget of 25,000 rupees is about 6,250 rupees a week.", "en-IN", "native") == []
    assert "calling us the best" not in g.refusal_line([UNSUPPORTED_CLAIM], "en-IN", "native")


def test_a_gate_without_supporting_text_does_not_read_figures_and_an_unreadable_support_fails_closed() -> None:
    assert gate().reasons("Clinics see 47 percent more enquiries.", "en-IN", "native") == []

    def broken() -> list[str]:
        raise RuntimeError("records unavailable")

    assert gate(support=broken).reasons("Clinics see 47 percent more enquiries.", "en-IN", "native") == [TEXT_GATE_UNAVAILABLE]


def test_a_draft_refused_for_a_phone_number_is_not_also_read_for_figures() -> None:
    reasons = gate(support=lambda: SUPPORT).reasons("Call the owner on 98765 43210 about the rates.", "en-IN", "native")
    assert reasons == [PUBLIC_PERSONAL_DATA]


def test_invented_figures_are_not_derived_by_chance_from_a_handful_of_stated_ones() -> None:
    invented = [
        "47 percent",
        "63 percent",
        "8 percent",
        "3,200",
        "13,700",
        "17,350",
        "9,100",
        "260",
        "1,450",
        "4.9",
        "88",
        "73 percent",
    ]
    accepted = [token for token in invented if unsupported_figures(f"Expect {token} from this.", SUPPORT) == []]
    assert accepted == []


def test_half_of_a_stated_budget_is_a_legitimate_derived_figure() -> None:
    assert unsupported_figures("Start with about 12,500 rupees now and hold the rest.", SUPPORT) == []


def test_arithmetic_support_is_bounded_and_recomputed() -> None:
    assert supported(6250.0, [25000.0, 4.0])  # 25,000 / 4
    assert supported(30.0, [30.0])
    assert not supported(7777.0, [25000.0, 18.0, 4.1])

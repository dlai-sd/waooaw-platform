# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R001, R002, R003 (A1 guard corpus, A2 refusal wording by reason, A3 at the gate)
# Constitutional basis: C-059 (Implementation Traceability)
"""Increment A guard foundations: a frozen corpus of recorded drafts, refusal wording by reason, and the numeric check as the gate applies it.
These are offline component tests: no model is called. They are not, by themselves, the acceptance of A1 or A3 (see the story register)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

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
    guards = merge_guards(DECLARATION["guards"], load_domain_guards(DOMAIN_GUARDS, domain), {"numericSupport": "enforce"})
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


@pytest.mark.parametrize("reason", [UNSUPPORTED_CLAIM, GUARANTEE_PROMISE, SCOPE_EXCEEDED, TEXT_GATE_UNAVAILABLE])
def test_the_refusal_line_is_chosen_by_reason_and_never_describes_a_different_offence(reason: str) -> None:
    line = gate().refusal_line([reason], "en-IN", "native")
    assert line and "calling us the best" not in line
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

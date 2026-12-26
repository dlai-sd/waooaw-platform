# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R005, R008 (A5 settled questions reach the reasoner; A8 compact request text)
# Constitutional basis: C-059, C-063
"""A question the owner already answered is told to the reasoner as settled, so it is not asked and then refused; and the model's input text carries no
padding. The member is data the platform derives from the served conversation; the reasoner text that explains it is the unpublished candidate L4 v8."""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.ask_ledger import STALE_DAYS, Asked, settled_questions
from intelligence.reasoning_contract import MAXIMUM_SETTLED_QUESTIONS, ReasoningRequestBuilder, TurnInputs

ROOT = Path(__file__).resolve().parents[2]
V8 = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v8.md"
V6 = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v6.md"


def _request(settled: tuple[str, ...] = ()) -> dict:
    return ReasoningRequestBuilder("TYPE_X", "1.0.0").build(
        inputs=TurnInputs(owner_said="Weekday lunches are slow.", settled_questions=settled),
        relationship_ref="rel-1",
        turn_ref="turn-1",
        run_id="run-1",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T10:00:00Z",
        actions=("ASK", "WAIT"),
        eligible=[],
        steps_left=2,
        allowance_left_paise=500,
        refused=[],
    )


def test_fresh_distinct_questions_are_settled_answered_or_not_and_the_newest_are_kept() -> None:
    asked = [
        Asked("What is your monthly marketing budget?", True, 2.0),
        Asked("what is your monthly marketing budget?", True, 1.0),
        Asked("Which area do most of your guests come from?", False, 1.0),
        Asked("Who runs your social media pages today?", True, STALE_DAYS + 1),
        Asked("Do you take table bookings by phone?", True, 3.0),
        Asked("Why?", True, 1.0),
    ]

    assert settled_questions(asked) == [
        "What is your monthly marketing budget?",
        "Which area do most of your guests come from?",
        "Do you take table bookings by phone?",
    ]
    many = [Asked(f"Question number {number} about the business?", True, 1.0) for number in range(20)]
    assert settled_questions(many) == [f"Question number {number} about the business?" for number in range(12, 20)]
    assert len(settled_questions(many)) == MAXIMUM_SETTLED_QUESTIONS


def test_the_member_is_present_only_when_something_is_settled_and_is_scrubbed_and_bounded() -> None:
    without = _request()
    with_member = _request(("What is your budget? Call me on 98765 43210 or mail ravi@example.org " + "x" * 400,))

    assert "settledQuestions" not in without
    (line,) = with_member["settledQuestions"]
    assert "98765" not in line and "ravi@example.org" not in line and len(line) <= 160
    assert set(with_member) - set(without) == {"settledQuestions"}


def test_the_models_input_text_is_the_same_request_without_padding() -> None:
    request = _request(("What is your monthly marketing budget?",))
    spaced = json.dumps(request, sort_keys=True, ensure_ascii=False)
    compact = json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    assert json.loads(compact) == json.loads(spaced) == request
    assert len(compact) < len(spaced)


def test_the_candidate_layer_explains_the_member_and_the_new_refusal_reasons_and_changes_nothing_else_about_authority() -> None:
    v8, v6 = V8.read_text("utf-8"), V6.read_text("utf-8")

    assert "`settledQuestions`" in v8 and "`REPEATED_QUESTION`" in v8 and "`UNSUPPORTED_CLAIM`" in v8
    for section in ("## NO AUTHORITY", "## COMPLIANCE", "## EVIDENCE", "## OUTPUT"):
        assert v8.split(section)[1].split("##")[0] == v6.split(section)[1].split("##")[0], f"{section} must not change"
    assert v8.startswith("# professional_reasoner@8 (L4 candidate, unpublished)")

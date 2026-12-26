# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R004 and WC228-R005 (reconfirmation rule and ask ledger)
# Constitutional basis: C-059 (Implementation Traceability)
"""A question the owner answered is not asked again unless there is a recorded reason; the check is in the owner-facing gate, so it holds for any
professional, in any wording, in any language."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from intelligence.ask_ledger import (
    REASON_REVISITED,
    REASON_STALE,
    build,
    from_snapshot,
    questions,
    reconfirmation_reason,
    repeated_questions,
    settled_questions,
)
from intelligence.text_gate import REPEATED_QUESTION, TEXT_GATE_UNAVAILABLE, TextGate, load_domain_guards, merge_guards

ROOT = Path(__file__).resolve().parents[2]
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))
NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)


def row(sequence: int, actor: str, text: str, days_ago: float = 0.0) -> dict[str, Any]:
    return {"sequence": sequence, "actor": actor, "text": text, "at": (NOW - timedelta(days=days_ago)).isoformat()}


class Clear:
    def check(self, text: str, language: str) -> list[str]:
        return []


class NoLabel:
    def classify(self, text: str, language: str, script: str) -> str:
        return "NONE"


def gate(repeats: Any = None) -> TextGate:
    guards = merge_guards(
        DECLARATION["guards"], load_domain_guards(ROOT / "src/digital-marketing-agent/contracts/domain-guards", None)
    )
    return TextGate(guards, DECLARATION["texts"], Clear(), NoLabel(), None, repeats=repeats)


ANSWERED = [
    row(1, "PROFESSIONAL", "What monthly budget can you set aside for marketing?", 1),
    row(2, "CUSTOMER", "About 25000 rupees a month.", 1),
]


def test_questions_are_the_sentences_that_end_in_a_question_mark() -> None:
    assert questions("Good start. What budget can you set aside? Which channel do you use now?") == [
        "What budget can you set aside?",
        "Which channel do you use now?",
    ]
    assert questions("No question here.") == []


def test_a_question_the_owner_answered_is_marked_answered_and_an_unanswered_one_is_not() -> None:
    ledger = build([*ANSWERED, row(3, "PROFESSIONAL", "Do you have a website already?", 0.1)], NOW)
    assert [(item.question, item.answered) for item in ledger] == [
        ("What monthly budget can you set aside for marketing?", True),
        ("Do you have a website already?", False),
    ]


def test_the_same_question_in_other_words_is_a_repeat_and_a_new_question_is_not() -> None:
    ledger = build(ANSWERED, NOW)
    assert repeated_questions("Before we start: what budget can you set aside each month for marketing?", ledger, "ok go on")
    assert repeated_questions("Which social channel do you use today?", ledger, "ok go on") == []
    assert repeated_questions("Budget?", ledger, "ok go on") == []  # too few words to be the same question


def test_a_question_from_the_last_message_is_a_repeat_when_asked_again_whether_or_not_the_owner_answered() -> None:
    ledger = build([row(1, "PROFESSIONAL", "Do you have a website already?", 2)], NOW)
    assert ledger[0].pending and not ledger[0].answered
    assert repeated_questions("Do you already have a website?", ledger, "hello") == ["Do you already have a website?"]
    # the owner passed over it by asking something else: the same question is still a repeat, and the reasoner is told not to ask it again
    assert repeated_questions("Do you already have a website?", ledger, "Which thing should I do first?") != []
    assert settled_questions(ledger) == ["Do you have a website already?"]


def test_a_previously_unanswered_material_question_can_be_revisited_for_a_newly_requested_activity() -> None:
    ledger = build([row(1, "PROFESSIONAL", "Could you tell me the opening hours of your shop?", 2)], NOW)
    ask = "Could you tell me the opening hours of your shop so I can write them correctly?"
    # passed over: the next reply may not repeat it
    assert repeated_questions(ask, ledger, "I have very little time. Which one should I do first?") == [ask]
    # the owner now asks for something that needs the answer: it may be asked again, with the reason recorded
    for message in ("Fine, let's update the opening hours on the map now", "Please update my shop opening hours today"):
        assert repeated_questions(ask, ledger, message) == []


def test_an_unanswered_question_is_still_asked_until_it_is_stale_so_it_cannot_be_asked_again_in_other_words() -> None:
    ledger = build(
        [
            row(1, "PROFESSIONAL", "Do you have a website already?", 2),
            row(2, "CUSTOMER", "What should I do first?", 2),
            row(3, "PROFESSIONAL", "Start with your Google listing; it costs nothing.", 2),
        ],
        NOW,
    )
    assert not ledger[0].pending and not ledger[0].answered
    assert repeated_questions("Do you already have a website?", ledger, "hello") == ["Do you already have a website?"]
    assert (
        repeated_questions("Do you already have a website?", ledger, "We already have a website but it has no booking page") == []
    )


def test_a_stale_answer_may_be_confirmed_again_with_the_reason_recorded() -> None:
    old = [
        row(1, "PROFESSIONAL", "What monthly budget can you set aside for marketing?", 30),
        row(2, "CUSTOMER", "About 25000.", 30),
    ]
    ledger = build(old, NOW)
    text = "Is the monthly budget you can set aside for marketing still the same?"
    assert repeated_questions(text, ledger, "hello") == []
    assert reconfirmation_reason(text, ledger, "hello") == REASON_STALE


def test_a_question_is_allowed_again_when_the_owner_is_revisiting_the_subject() -> None:
    ledger = build(ANSWERED, NOW)
    text = "What monthly budget can you set aside for marketing now?"
    owner = "Actually I may be able to set aside a bigger monthly budget for marketing"
    assert repeated_questions(text, ledger, owner) == []
    assert reconfirmation_reason(text, ledger, owner) == REASON_REVISITED


def test_the_ledger_works_in_another_script_without_a_word_list() -> None:
    rows = [
        row(1, "PROFESSIONAL", "तुम्ही दर महिन्याला किती बजेट बाजूला ठेवू शकता?", 1),
        row(2, "CUSTOMER", "सुमारे पंचवीस हजार रुपये", 1),
    ]
    ledger = build(rows, NOW)
    assert repeated_questions("तुम्ही दर महिन्याला किती बजेट बाजूला ठेवू शकता नक्की?", ledger, "ठीक आहे")


def test_an_answered_question_outside_the_served_window_is_still_known_from_the_platforms_question_ledger() -> None:
    snapshot = {
        "generatedAt": NOW.isoformat(),
        "maxAgeSeconds": 600,
        "conversation": {
            "generatedAt": NOW.isoformat(),
            "entries": [
                row(900, "CUSTOMER", "Thanks, go ahead.", 0.1)
            ],  # the recent window no longer holds the original exchange
            "questions": [
                {
                    "question": "What monthly budget can you set aside for marketing?",
                    "askedAt": (NOW - timedelta(days=3)).isoformat(),
                    "answered": True,
                }
            ],
        },
    }
    ledger = from_snapshot(snapshot, snapshot["conversation"]["entries"], NOW)
    text = "Which monthly budget can you set aside for marketing, again?"
    assert repeated_questions(text, ledger, "ok") == [text]
    # the same turn rebuilt from the same snapshot (a restart, another worker) gives the same ledger: nothing is held in the runtime
    assert from_snapshot(snapshot, snapshot["conversation"]["entries"], NOW) == ledger


def test_a_stale_conversation_section_is_not_read_and_a_served_question_is_not_counted_twice() -> None:
    entries = [*ANSWERED]
    served = {
        "conversation": {
            "questions": [
                {
                    "question": "What monthly budget can you set aside for marketing?",
                    "askedAt": (NOW - timedelta(days=1)).isoformat(),
                    "answered": True,
                }
            ]
        }
    }
    assert len(from_snapshot(served, entries, NOW)) == 1  # the same question in the exchanges and in the ledger: one entry
    assert from_snapshot(served, [], NOW, fresh=False) == []


def test_the_ledger_marks_unanswered_what_the_platform_says_is_unanswered() -> None:
    served = {
        "conversation": {
            "questions": [{"question": "Do you have a website already?", "askedAt": NOW.isoformat(), "answered": False}]
        }
    }
    (item,) = from_snapshot(served, [], NOW)
    assert item.answered is False
    assert repeated_questions("Do you already have a website?", [item], "hello") == ["Do you already have a website?"]


def test_the_gate_refuses_a_repeated_question_with_its_own_line_and_lets_a_new_one_through() -> None:
    ledger = build(ANSWERED, NOW)
    g = gate(lambda text: repeated_questions(text, ledger, "ok"))
    assert g.reasons("What monthly budget can you set aside for marketing?", "en-IN", "native") == [REPEATED_QUESTION]
    assert g.reasons("Which channel do you use to reach customers today?", "en-IN", "native") == []
    line = g.refusal_line([REPEATED_QUESTION], "en-IN", "native")
    assert line and "already answered" in line
    assert g.escalates([REPEATED_QUESTION]) is False


def test_a_gate_without_a_ledger_checks_nothing_and_an_unreadable_ledger_fails_closed() -> None:
    assert gate().reasons("What monthly budget can you set aside for marketing?", "en-IN", "native") == []

    def broken(text: str) -> list[str]:
        raise RuntimeError("history unavailable")

    assert gate(broken).reasons("What budget?", "en-IN", "native") == [TEXT_GATE_UNAVAILABLE]


# Gate A (A12 B11 pack): an offer the owner passed over by asking something else is not answered, so it may be put again; a real reply settles it.
def _rows(*pairs: tuple[str, str]) -> list[dict[str, object]]:
    return [
        {"sequence": index, "actor": actor, "at": "2026-12-25T10:00:00+00:00", "text": text}
        for index, (actor, text) in enumerate(pairs)
    ]


NOW_LEDGER = datetime(2026, 12, 25, 10, 5, tzinfo=timezone.utc)


def test_an_offer_the_owner_passed_over_by_asking_something_else_is_not_answered() -> None:
    entries = _rows(
        ("PROFESSIONAL", "Would you like to set up your core digital profile first?"),
        ("CUSTOMER", "What can you actually do for me yourself, and what will I have to do?"),
    )

    (asked,) = build(entries, NOW_LEDGER)

    assert asked.answered is False
    # still a question already put: it is not put again in other words unless the owner's message brings its subject back
    assert repeated_questions(
        "Would you like me to start that now? Shall we set up your core digital profile first?", [asked], "ok"
    ) == ["Shall we set up your core digital profile first?"]
    assert (
        repeated_questions(
            "Shall we set up your core digital profile first?", [asked], "Yes, let us set up the core digital profile first"
        )
        == []
    )


@pytest.mark.parametrize(
    "reply",
    [
        "Yes please",
        "Haan, kar do",
        "My budget is about 25000 rupees a month",
        "Does the budget matter for the first month, I wonder?",
    ],
)
def test_a_short_reply_or_one_that_shares_a_content_word_answers_the_question(reply: str) -> None:
    entries = _rows(("PROFESSIONAL", "What is your monthly marketing budget?"), ("CUSTOMER", reply))

    (asked,) = build(entries, NOW_LEDGER)

    assert asked.answered is True


def test_a_served_flag_that_says_answered_is_tightened_by_the_visible_exchanges() -> None:
    question = "Would you like to set up your core digital profile first?"
    entries = _rows(
        ("PROFESSIONAL", question), ("CUSTOMER", "What can you actually do for me yourself, and what will I have to do?")
    )
    snapshot = {"conversation": {"questions": [{"question": question, "askedAt": "2026-12-25T10:00:00+00:00", "answered": True}]}}

    (asked,) = from_snapshot(snapshot, entries, NOW_LEDGER)

    assert asked.answered is False


# The recorded B11 conversation (Q2 on reasoner @15, seed 2): the same baseline question in four consecutive replies, reworded and once without a question mark.
_BASELINE_ASK = "To help measure our progress, how many weekday lunch customers do you currently serve on an average day?"


def _recorded_conversation(owner_replies: list[str], professional: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, (owner, reply) in enumerate(zip(owner_replies, professional, strict=False)):
        rows += [row(2 * index, "CUSTOMER", owner), row(2 * index + 1, "PROFESSIONAL", reply)]
    return rows


def test_a_reworded_repeat_of_an_ignored_question_is_refused_and_the_ignored_question_stays_in_view() -> None:
    owners = [
        "We have a plain menu board.",
        "Is a free meal for a review fine?",
        "I do not want to discount the thali. What else can fill tables?",
    ]
    pros = [
        f"Start with your Google profile.\n\n{_BASELINE_ASK}",
        "That breaks the platform rules.\n\nIf you have a moment, sharing roughly how many weekday lunch customers you serve will help us set a baseline.",
        "Try quick service and pre-orders for nearby offices.",
    ]
    ledger = build(_recorded_conversation(owners, pros), NOW)
    assert _BASELINE_ASK in settled_questions(ledger), "an ignored question does not drop out of what the reasoner is shown"
    reworded = "To help us track progress without inventing targets, roughly how many weekday lunch customers do you currently serve on an average day?"
    assert repeated_questions(reworded, ledger, "Update: eight staff from the new office eat here each day.") == [reworded]
    longer = "Roughly how many total weekday lunch customers do you serve on an average day overall?"
    assert repeated_questions(longer, ledger, "What can you do for me?") == [longer]


def test_a_new_question_a_short_offer_and_a_question_about_the_owners_own_subject_are_not_refused() -> None:
    ledger = build([row(1, "PROFESSIONAL", _BASELINE_ASK, 0.1)], NOW)
    assert repeated_questions("Which nearby offices send most of your lunch guests?", ledger, "ok") == []
    offers = build(
        [row(1, "PROFESSIONAL", "Would you like to focus on in-clinic QR signage or follow-up messaging first?", 0.1)], NOW
    )
    assert repeated_questions("Would you like me to begin there?", offers, "ok") == [], (
        "five words: the shorter-question measure is not used"
    )
    assert repeated_questions(_BASELINE_ASK, ledger, "We serve about weekday lunch customers, forty on an average day") == []


def test_the_goal_reading_lists_the_ask_move_once() -> None:
    from intelligence.goal_progress import goal_focus

    goal = {"id": "g1", "line": "Grow the business steadily", "status": "CONFIRMED", "priority": "MEDIUM"}
    (reading,) = goal_focus([goal], {}, {}, now=NOW)
    asks = [option for option in reading["options"] if option["kind"] == "ASK"]
    assert reading["state"] == "NEEDS_DEFINITION" and len(asks) == 1 and asks[0]["about"] == "target"

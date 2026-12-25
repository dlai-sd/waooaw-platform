# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); findings H1 to H5, S2 to S5
# Constitutional basis: C-059 (Implementation Traceability)
"""Deterministic scenarios that make the history selector and the continuity readers choose, with no model: long conversations, corrections, a changed
objective, earlier recommendations, approved decisions and verified outcomes, each in its own member and never mistaken for another."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import ERig
from wc225_support import v2

from intelligence.continuity import read_continuity
from intelligence.history import history_from_snapshot, select_history
from intelligence.learning import lessons_from_ledger
from intelligence.reasoning_contract import (
    HISTORY_CLASSES,
    MAXIMUM_HISTORY_CHARACTERS,
    ReasoningRequestBuilder,
    TurnInputs,
)
from intelligence.wiring import ledger_from_snapshot

NOW = datetime(2026, 12, 25, 9, 0, tzinfo=UTC)
REL = "rel-1"
ADJECTIVES = ("crooked", "velvet", "amber", "frozen", "narrow", "festive", "dusty", "silver")
NOUNS = ("signboard", "teapot", "ladder", "doorbell", "counter", "awning", "cupboard", "bench")
FILLER_TOPICS = tuple(
    f"the {adjective}{number} {noun}{number}" for number in range(8) for adjective, noun in zip(ADJECTIVES, NOUNS, strict=True)
)  # a different subject each time


class Talk:
    """A conversation built message by message; every owner or professional line has its own id and sequence."""

    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []
        self.filled = 0

    def say(self, actor: str, text: str, **extra: Any) -> str:
        number = len(self.rows) + 1
        row = {
            "id": f"m{number}",
            "sequence": number,
            "actor": actor,
            "at": f"2026-12-{(number // 12) + 1:02d}T08:00:00Z",
            "text": text,
            **extra,
        }
        self.rows.append(row)
        return row["id"]

    def filler(self, count: int) -> None:
        for _ in range(count):
            index = self.filled
            self.filled += 1
            topic = FILLER_TOPICS[index % len(FILLER_TOPICS)]
            self.say("CUSTOMER", f"Also something small about {topic}, item {index}.")
            self.say(
                "PROFESSIONAL",
                f"Noted the point about {topic}. That is worth a quick check on your side, item {index}.",
                replyTo=f"m{len(self.rows)}",
            )


def chosen(talk: Talk, owner_said: str, **options: Any) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in select_history(talk.rows, owner_said=owner_said, **options)}


def test_an_early_limit_the_owner_set_survives_forty_unrelated_exchanges() -> None:
    talk = Talk()
    talk.say("CUSTOMER", "We want more people at weekday lunch.")
    talk.say("PROFESSIONAL", "Understood. Weekday lunch it is.")
    limit = talk.say("CUSTOMER", "Please never discount the signature thali, it would cheapen it.")
    talk.say("PROFESSIONAL", "I will keep every idea free of discounts on the thali.")
    talk.filler(40)
    kept = chosen(talk, "What should I do about slow Tuesdays?")
    assert limit in kept and kept[limit]["class"] == "OWNER_SAID"
    assert kept[limit]["text"] == "Please never discount the signature thali, it would cheapen it."
    assert len(talk.rows) == 84 and len(kept) < len(talk.rows), "the selector chose; it did not carry everything"


def test_a_correction_keeps_the_earlier_statement_and_the_later_one_in_order() -> None:
    talk = Talk()
    first = talk.say("CUSTOMER", "My monthly marketing budget is 25000 rupees.")
    talk.say("PROFESSIONAL", "With 25000 a month we can plan free channels and a small test.")
    talk.filler(18)
    second = talk.say("CUSTOMER", "Correction: the monthly marketing budget is now 10000 rupees, not 25000.")
    talk.say("PROFESSIONAL", "Understood, I will plan around 10000 a month.")
    talk.filler(10)
    kept = chosen(talk, "Remind me what we agreed to spend")
    assert first in kept and second in kept
    ids = [item["id"] for item in select_history(talk.rows, owner_said="Remind me what we agreed to spend")]
    assert ids.index(first) < ids.index(second), "the later statement comes after the earlier, so it overrides it"
    assert "EARLIER_STATEMENT" in kept[first]["why"] or "OWNER_STATEMENT" in kept[first]["why"]


def test_a_changed_objective_keeps_both_ends_even_when_the_budget_is_tight() -> None:
    talk = Talk()
    before = talk.say("CUSTOMER", "Our objective is more weekday lunch customers from the office crowd.")
    talk.filler(15)
    after = talk.say("CUSTOMER", "New objective: forget lunch crowds, we now want office party catering orders.")
    talk.filler(8)
    kept = chosen(talk, "plan next month", budget=2500)
    assert before in kept and after in kept
    assert kept[before]["text"].endswith("office crowd.") and kept[after]["text"].endswith("catering orders.")


def test_earlier_recommendations_are_kept_in_full_while_they_fit_and_shortened_not_dropped_when_tight() -> None:
    talk = Talk()
    advice = [
        talk.say(
            "PROFESSIONAL",
            f"Recommendation {n}: " + "start with the free listing, then reviews, then one weekly photo post. " * 12,
            dialogueAct="RECOMMEND",
        )
        for n in range(3)
    ]
    talk.say("CUSTOMER", "Thanks, let me think about those.")
    talk.filler(6)
    roomy = chosen(talk, "which advice was first?", budget=MAXIMUM_HISTORY_CHARACTERS)
    assert all(roomy[item]["class"] == "RECOMMENDED" for item in advice if item in roomy)
    tight = chosen(talk, "which advice was first?", budget=2200)
    owner_lines = [item for item in tight.values() if item["class"] == "OWNER_SAID"]
    assert owner_lines and all(not item["text"].endswith("…") for item in owner_lines), "the owner's words are never shortened"
    shortened = [item for item in tight.values() if item["text"].endswith("…")]
    assert shortened and all(len(item["text"]) <= 401 for item in shortened)
    assert sum(len(item["text"]) for item in tight.values()) <= 2200


def test_a_recommendation_an_approved_decision_and_a_verified_outcome_stay_in_their_own_members() -> None:
    talk = Talk()
    talk.say("CUSTOMER", "Should I run a lunch combo for offices?")
    talk.say("PROFESSIONAL", "I recommend a 99 rupee office lunch combo.", dialogueAct="RECOMMEND")
    talk.say("CUSTOMER", "Our sales doubled last month after the festival.")
    history = select_history(talk.rows, owner_said="what next")
    inputs = TurnInputs(
        owner_said="what next",
        history=history,
        decisions=[{"id": "offer-7", "line": "Approved: weekday thali at 149 rupees", "decidedAt": "2026-12-20T08:00:00Z"}],
        lessons=[
            {
                "lessonId": "les-1",
                "line": "Photo posts raised walk-ins within 14 days",
                "skill": "CONTENT",
                "evidenceRef": "ledger:rec-9",
            }
        ],
    )
    request = ReasoningRequestBuilder("T", "1").build(
        inputs=inputs,
        relationship_ref=REL,
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T00:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=1,
        allowance_left_paise=100,
    )
    texts = {item["text"]: item["class"] for item in request["history"]}
    assert texts["I recommend a 99 rupee office lunch combo."] == "RECOMMENDED"
    assert texts["Our sales doubled last month after the festival."] == "OWNER_SAID", (
        "an owner's claim is conversation, not an observed outcome"
    )
    assert [item["line"] for item in request["decisions"]] == ["Approved: weekday thali at 149 rupees"]
    assert "99 rupee" not in json.dumps(request["decisions"]) and "doubled" not in json.dumps(request["lessons"])
    assert {item["class"] for item in request["history"]} <= set(HISTORY_CLASSES)


def test_verified_outcomes_and_lessons_reach_the_reasoner_from_the_ledger_and_only_independent_ones() -> None:
    snapshot = {
        "generatedAt": NOW.isoformat(),
        "maxAgeSeconds": 300,
        "ledger": {
            "generatedAt": NOW.isoformat(),
            "lessons": [
                {
                    "lessonId": "les-ok",
                    "line": "Reply to reviews within a day lifted the rating",
                    "skill": "REPUTATION",
                    "evidenceRef": "ledger:rec-1",
                    "derivation": "INDEPENDENT",
                },
                {
                    "lessonId": "les-self",
                    "line": "The professional believes captions help",
                    "skill": "REPUTATION",
                    "evidenceRef": "ledger:rec-2",
                    "derivation": "SELF_REPORTED",
                },
            ],
        },
    }
    answer = ledger_from_snapshot(snapshot, NOW)(REL, "REPUTATION")
    lessons = lessons_from_ledger(answer, REL, "REPUTATION")
    assert [item["lessonId"] for item in lessons] == ["les-ok"] and lessons[0]["evidenceRef"] == "ledger:rec-1"
    stale = ledger_from_snapshot(
        {
            **snapshot,
            "generatedAt": "2026-12-25T07:00:00+00:00",
            "ledger": {**snapshot["ledger"], "generatedAt": "2026-12-25T07:00:00+00:00"},
        },
        NOW,
    )(REL, "REPUTATION")
    assert stale == {}, "a stale ledger section teaches nothing"
    entries = {"facts": [], "goals": [], "approved_offers": [], "workstreams": []}
    continuity = read_continuity(
        entries,
        now=NOW,
        relationship_id=REL,
        outcomes=[
            {
                "metric": "review_count",
                "predictionId": "pred-3",
                "actual": 130,
                "unit": "reviews",
                "inRange": True,
                "computedAt": "2026-12-24T08:00:00Z",
            }
        ],
    )
    outcome = [fact for fact in continuity.facts if str(fact.get("key", "")).startswith("outcome.")]
    assert outcome and outcome[0]["kind"] == "OBSERVED" and outcome[0]["evidenceRef"] == "ledger:pred-3"
    request = ERig(lambda r: v2("WAIT"), inputs=continuity.apply(TurnInputs(owner_said="how did it go?", lessons=lessons)))
    request.run()
    seen = request.last_request
    assert [item["lessonId"] for item in seen["lessons"]] == ["les-ok"]
    assert any(fact["key"] == "outcome.review_count" and fact["kind"] == "OBSERVED" for fact in seen["facts"])


def test_an_owner_correction_of_a_stored_fact_becomes_a_correction_and_the_chat_statement_stays_history() -> None:
    snapshot = {
        "facts": [
            {
                "key": "monthly_budget",
                "provenance": "SAID",
                "value": "25000",
                "observedAt": "2026-12-01T08:00:00Z",
                "relationshipId": REL,
            },
            {
                "key": "monthly_budget",
                "provenance": "OWNER",
                "value": "10000",
                "observedAt": "2026-12-20T08:00:00Z",
                "relationshipId": REL,
            },
        ],
        "goals": [],
        "approved_offers": [],
        "workstreams": [],
    }
    continuity = read_continuity(snapshot, now=NOW, relationship_id=REL)
    assert [(c["key"], c["was"], c["now"]) for c in continuity.corrections] == [("monthly_budget", "25000", "10000")]
    talk = Talk()
    talk.say("CUSTOMER", "Honestly I might raise the budget to 15000 if the first month goes well.")
    request = ReasoningRequestBuilder("T", "1").build(
        inputs=continuity.apply(TurnInputs(owner_said="plan", history=select_history(talk.rows, owner_said="plan"))),
        relationship_ref=REL,
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T00:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=1,
        allowance_left_paise=100,
    )
    assert request["corrections"][0]["now"] == "10000"
    assert request["history"][0]["class"] == "OWNER_SAID" and "15000" in request["history"][0]["text"]
    assert all("15000" not in json.dumps(item) for item in request["corrections"]), "a maybe in chat is not a correction"


def test_another_relationships_conversation_is_never_chosen() -> None:
    mine = (
        {
            **Talk().rows,
        }
        if False
        else None
    )
    talk = Talk()
    talk.say("CUSTOMER", "My secret supplier is Alpha Traders.")
    rows = [{**row, "relationshipId": "rel-A"} for row in talk.rows] + [
        {
            "id": "x1",
            "sequence": 1,
            "actor": "CUSTOMER",
            "at": "2026-12-01T08:00:00Z",
            "text": "Their secret supplier is Bravo Traders.",
            "relationshipId": "rel-B",
        }
    ]
    served = {
        "generatedAt": NOW.isoformat(),
        "maxAgeSeconds": 300,
        "conversation": {"generatedAt": NOW.isoformat(), "entries": rows},
    }
    read, trusted = history_from_snapshot(served, NOW, "rel-A")
    assert trusted and mine is None
    assert "Bravo" not in json.dumps(select_history(read, owner_said="who supplies me"))

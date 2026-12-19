"""WC-220 forward fix (D6, D7): with no model, free words are read by the pack's own vocabulary as guesses, and a turn that read nothing asks one question."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.3 (WC220-R062)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any

import pytest

from digital_marketing import puzzle as puzzle_module
from digital_marketing.operation import induction_turn

FIXTURES = Path(__file__).resolve().parent / "fixtures/domain-packs"
READINESS = "I have what I need"


def turn(domain: str, text: str, number: int = 0, states: dict[str, Any] | None = None, goal: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = {"engagementMode": "TRIAL", "answeredTurns": number, "customerText": text, "domain": domain, "pieceStates": states or {}}
    return induction_turn({**payload, "goalState": goal} if goal else payload)


def inferred(out: dict[str, Any]) -> dict[str, str]:
    return {fact["pieceId"]: fact["value"] for fact in out["understanding"]["facts"] if fact["status"] == "INFERRED"}


@pytest.fixture
def third_domain(monkeypatch: pytest.MonkeyPatch) -> None:
    original = puzzle_module._load_json

    def load(name: str) -> dict[str, Any]:
        if name.startswith("domain-packs/chartered_accountant."):
            return json.loads((FIXTURES / name.split("/", 1)[1]).read_text(encoding="utf-8"))
        return original(name)

    monkeypatch.setattr(puzzle_module, "_load_json", load)
    puzzle_module._pack_text.cache_clear()
    yield
    puzzle_module._pack_text.cache_clear()


def test_the_three_live_sentences_give_a_kind_a_place_and_an_enquiry_goal_as_guesses_to_confirm() -> None:
    first = turn("beauty_artist", "i am beauty artist in viman nagar pune")
    second = turn("beauty_artist", "i am beauty artist in viman nagar, pune", 1, first["pieceStates"])
    third = turn("beauty_artist", "40 business enquiries in month", 2, second["pieceStates"])

    assert inferred(first) == {"kind": "Beauty artist", "where": "Viman Nagar Pune"}
    assert {name: first["pieceStates"][name]["state"] for name in ("kind", "where")} == {"kind": "SEEN", "where": "SEEN"}
    assert first["pieceStates"]["kind"]["basis"] == "INFERRED" and first["confirmedRequirementRefs"] == []
    assert "where" in inferred(second) and second["pieceStates"]["kind"]["state"] == "SEEN"
    # A period is not a place, and the count becomes a proposed goal the owner still has to confirm.
    assert inferred(third) == {} and third["pieceStates"]["where"]["value"].startswith("Viman Nagar")
    goal = third["goalState"]["goals"]["g_enquiries"]
    assert goal["amount"] == 40 and goal["status"] == "PROPOSED" and third["goalState"]["awaiting"] == "CONFIRMATION"
    assert "40 enquiries a month" in third["nextQuestion"]["text"] and "guesses" in third["nextQuestion"]["text"]


def test_a_reply_is_a_reflection_then_one_question_and_never_the_same_sentence_on_consecutive_turns() -> None:
    texts = ["i am beauty artist in viman nagar pune", "i am beauty artist in viman nagar, pune", "i am beauty artist in viman nagar, pune"]
    states: dict[str, Any] = {}
    replies = []
    for number, text in enumerate(texts):
        out = turn("beauty_artist", text, number, states)
        states = out["pieceStates"]
        replies.append(out["nextQuestion"]["text"])
        assert out["nextQuestion"]["text"].count("?") == 1 and out["nextQuestion"]["text"].endswith("?") and READINESS not in out["nextQuestion"]["text"]

    assert replies[0].startswith("From your words I picked up: kind of business: Beauty artist; where we are: Viman Nagar Pune.")
    assert replies[1].startswith("That matches what I already have")
    assert all(first != second for first, second in itertools.pairwise(replies))


@pytest.mark.parametrize(
    ("domain", "sentence", "expected"),
    [
        ("restaurant", "We run a cafe in Aundh, Pune and want 30 more enquiries a month", {"kind": "Cafe", "where": "Aundh, Pune"}),
        ("dental_clinic", "I am a dentist near Baner Road", {"kind": "Dentist", "where": "Baner Road"}),
    ],
)
def test_each_shipped_pack_reads_its_own_kind_words(domain: str, sentence: str, expected: dict[str, str]) -> None:
    out = turn(domain, sentence)

    assert inferred(out) == expected and out["confirmedRequirementRefs"] == []


def test_a_new_trade_is_read_from_its_pack_data_alone(third_domain: None) -> None:
    out = turn("chartered_accountant", "We are a chartered accountant firm in Shivajinagar, Pune.")

    assert inferred(out) == {"kind": "Chartered accountant", "where": "Shivajinagar, Pune"}
    assert out["understanding"]["facts"][0]["confidence"] < 0.5


def test_a_pack_without_the_words_degrades_to_asking_and_still_reads_the_place() -> None:
    out = turn("general_local_business", "I teach yoga in Kothrud, Pune")

    assert inferred(out) == {"where": "Kothrud, Pune"} and out["pieceStates"]["kind"]["state"] != "SEEN"
    assert out["nextQuestion"]["text"].endswith("?") and out["nextQuestion"]["pieceId"] == "name"


@pytest.mark.parametrize("text", ["grow my business please", "ok", "I teach yoga in a month", "in the morning we are busy"])
def test_a_turn_that_read_nothing_asks_one_warm_question_and_claims_nothing(text: str) -> None:
    out = turn("general_local_business", text)
    reply = out["nextQuestion"]["text"]

    assert out["nextQuestion"]["kind"] == "ASK_PIECE" and reply.startswith("I could not read anything I can be sure of from that yet. ")
    assert reply.endswith("?") and READINESS not in reply and out["confirmedRequirementRefs"] == [] and "goalState" not in out
    assert all(state["state"] in ("WAIT", "ASKING", "MISSING") for state in out["pieceStates"].values())
    assert turn("general_local_business", text, 1)["nextQuestion"]["text"] != reply


def test_a_stated_number_is_still_only_proposed_and_a_model_result_stops_the_fallback_goal_reading() -> None:
    out = turn("beauty_artist", "We get 40 business enquiries in month")
    modelled = induction_turn(
        {"engagementMode": "TRIAL", "answeredTurns": 1, "customerText": "40 business enquiries in month", "domain": "beauty_artist", "pieceStates": {},
         "readerResult": {"schemaVersion": "1.0", "turnId": "t", "pointedPieceId": None, "facts": [], "unrouted": [], "refused": [], "nextQuestion": None}}
    )

    assert all(goal["status"] == "PROPOSED" for goal in out.get("goalState", {"goals": {}})["goals"].values())
    assert "goalState" not in modelled

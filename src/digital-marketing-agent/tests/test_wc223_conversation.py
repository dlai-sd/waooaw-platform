"""WC-223: a plain reply to the question just asked is the answer; a concern becomes one exception question; a differing name is asked once."""

# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R002 (a plain reply fills the asked tile without a model)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R003 (one exception question; a name that differs is asked once)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R004 (an answered question is not asked again)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

from typing import Any

import pytest

from digital_marketing.conversation_read import specifics, summarise
from digital_marketing.operation import _clip_words, induction_turn
from digital_marketing.understanding import UnderstandingInvalid, validate_understanding_result

REGISTERED = {"name": "My Beauty Studio", "type": "Beauty artist"}
MUMBAI = "Viman Nagar, Mumbai"
PUNE = "Viman Nagar, Pune"


def turn(text: str, states: dict[str, Any], *, number: int = 1, asked: str | None = None, language: str | None = None, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "engagementMode": "TRIAL",
        "answeredTurns": number,
        "customerText": text,
        "pieceStates": states,
        "registeredBusiness": REGISTERED,
        **extra,
    }
    if asked is not None:
        payload["askedPieceId"] = asked
    if language is not None:
        payload["language"] = language
    return induction_turn(payload)


def reply(out: dict[str, Any]) -> str:
    return out["nextQuestion"]["text"]


def read(facts: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    """What the model reader returns for one message: the closed UnderstandingResult with its `answeredPieceId` and `concerns`."""
    return {"schemaVersion": "1.0", "turnId": "t", "pointedPieceId": None, "facts": facts, "unrouted": [], "refused": [], "nextQuestion": None, **extra}


def said(piece_id: str, value: str) -> dict[str, Any]:
    return {
        "pieceId": piece_id,
        "status": "STATED",
        "value": value,
        "confidence": 0.9,
        "evidence": {"quote": value, "span": None, "sourceRef": None},
        "checks": [],
        "conflictsWith": None,
    }


def concern(kind: str, reason: str, suggestion: str | None = None, piece_id: str = "where") -> dict[str, Any]:
    return {"pieceId": piece_id, "kind": kind, "reason": reason, **({"suggestion": suggestion} if suggestion else {})}


@pytest.fixture
def asking_where() -> dict[str, Any]:
    out = turn("hello", {}, number=0)
    assert out["nextQuestion"]["pieceId"] == "where"
    return out


def test_bare_replies_to_each_question_just_asked_fill_that_tile_and_are_not_asked_again(asking_where: dict[str, Any]) -> None:
    script = [
        ("where", "viman nagar, pune", "TOLD", PUNE),
        ("serv", "bridal makeup, nail art, hair style and saree draping", "TOLD", "Bridal makeup, nail art, hair style, saree draping"),
        ("who", "customers are 20+ year old ladies, mostly working professionals", "CONFIRMED", "20+ year old ladies, mostly working professionals"),
        ("why", "my customer choose me for high grade products that i use, hygine i maintain", "CONFIRMED", "High grade products that i use, hygine i maintain"),
    ]
    states = asking_where["pieceStates"]
    for number, (piece_id, text, state, value) in enumerate(script, start=1):
        out = turn(text, states, number=number, asked=piece_id)
        states = out["pieceStates"]

        assert (states[piece_id]["state"], states[piece_id]["value"]) == (state, value)
        assert states[piece_id]["basis"] == "STATED"
        assert out["nextQuestion"]["pieceId"] != piece_id
        assert "nothing new" not in reply(out) and "nothing changed" not in reply(out) and reply(out).startswith("You told me:")
        assert reply(out).count("?") == 1


def test_the_question_just_asked_is_found_from_the_piece_states_when_the_runtime_does_not_say(asking_where: dict[str, Any]) -> None:
    out = turn("viman nagar, pune", asking_where["pieceStates"])

    assert out["pieceStates"]["where"]["state"] == "TOLD" and out["pieceStates"]["where"]["value"] == PUNE
    assert "where we are: Viman Nagar, Pune" in reply(out) and out["nextQuestion"]["pieceId"] != "where"


def test_a_reply_that_is_not_an_answer_is_not_placed_and_the_question_is_not_repeated_word_for_word(asking_where: dict[str, Any]) -> None:
    unreadable = turn("12345", asking_where["pieceStates"], asked="where")

    assert unreadable["pieceStates"]["where"]["state"] == "ASKING" and unreadable["pieceStates"]["where"]["value"] is None
    assert unreadable["nextQuestion"]["pieceId"] == "where"
    assert reply(unreadable) != reply(asking_where) and "For example: Viman Nagar, Pune" in reply(unreadable)
    assert "where we are" in reply(unreadable)

    sentence = turn("we are open every day", asking_where["pieceStates"], asked="where")
    assert sentence["pieceStates"]["where"]["value"] is None


@pytest.mark.parametrize("text", ["hello", "yes", "what do you mean?", "thanks"])
def test_a_greeting_a_yes_or_a_question_is_never_the_answer_to_the_asked_tile(text: str, asking_where: dict[str, Any]) -> None:
    out = turn(text, asking_where["pieceStates"], asked="where")

    assert out["pieceStates"]["where"]["value"] is None


def test_the_model_saying_which_piece_was_answered_fills_that_tile_when_it_gave_no_fact(asking_where: dict[str, Any]) -> None:
    out = turn("bridal makeup, nail art", asking_where["pieceStates"], readerResult=read([], answeredPieceId="serv"))

    assert out["pieceStates"]["serv"]["state"] == "TOLD" and out["pieceStates"]["serv"]["value"] == "Bridal makeup, nail art"


def test_a_verified_detail_is_marked_and_nothing_is_asked_about_it(asking_where: dict[str, Any]) -> None:
    out = turn(PUNE, asking_where["pieceStates"], readerResult=read([said("where", PUNE)], answeredPieceId="where", concerns=[]))

    assert out["pieceStates"]["where"]["state"] == "TOLD" and out["pieceStates"]["where"]["value"] == PUNE
    assert out["nextQuestion"]["pieceId"] != "where" and "Did you mean" not in reply(out)


def test_a_concern_is_one_exception_question_naming_the_reason_and_the_suggestion(asking_where: dict[str, Any]) -> None:
    raised = read(
        [said("where", MUMBAI)],
        answeredPieceId="where",
        concerns=[concern("CONFLICT", "Viman Nagar is in Pune", PUNE)],
    )
    out = turn(MUMBAI, asking_where["pieceStates"], readerResult=raised)
    state = out["pieceStates"]["where"]

    assert (state["state"], state["value"], state["pending"]["value"]) == ("CHECK", MUMBAI, PUNE)
    assert out["nextQuestion"]["pieceId"] == "where"
    assert "Viman Nagar is in Pune" in reply(out) and f"Did you mean {PUNE}?" in reply(out) and reply(out).count("?") == 1

    kept = turn("yes", out["pieceStates"], number=2)
    assert (kept["pieceStates"]["where"]["state"], kept["pieceStates"]["where"]["value"]) == ("CONFIRMED", PUNE)
    assert PUNE in reply(kept)


def test_a_concern_the_customer_settled_is_never_raised_again(asking_where: dict[str, Any]) -> None:
    raised = read([said("where", MUMBAI)], answeredPieceId="where", concerns=[concern("CONFLICT", "Viman Nagar is in Pune", PUNE)])
    asked = turn(MUMBAI, asking_where["pieceStates"], readerResult=raised)
    insisted = turn("no", asked["pieceStates"], number=2)

    assert (insisted["pieceStates"]["where"]["state"], insisted["pieceStates"]["where"]["value"]) == ("CONFIRMED", MUMBAI)
    again = turn("ok", insisted["pieceStates"], number=3, readerResult=read([], concerns=[concern("CONFLICT", "Viman Nagar is in Pune", PUNE)]))
    assert again["pieceStates"]["where"]["state"] == "CONFIRMED" and "Did you mean" not in reply(again)


@pytest.mark.parametrize(
    ("language", "kind", "reason", "marker"),
    [
        ("en", "UNVERIFIABLE", "I found no such place", "I could not check"),
        ("hi", "UNVERIFIABLE", "मुझे ऐसी कोई जगह नहीं मिली", "जाँच नहीं सका"),
        ("mr", "AMBIGUOUS", "अशी दोन ठिकाणे आहेत", "एकापेक्षा जास्त अर्थ"),
    ],
)
def test_a_concern_without_a_suggestion_is_asked_in_the_customers_language(language: str, kind: str, reason: str, marker: str, asking_where: dict[str, Any]) -> None:
    raised = read([said("where", MUMBAI)], answeredPieceId="where", concerns=[concern(kind, reason)])
    out = turn(MUMBAI, asking_where["pieceStates"], language=language, readerResult=raised)

    assert reason in reply(out) and marker in reply(out) and f"“{MUMBAI}”" in reply(out)
    assert out["pieceStates"]["where"]["state"] == "CHECK" and out["pieceStates"]["where"]["pending"] is None


def test_a_no_to_a_concern_with_no_suggestion_removes_the_detail_and_asks_for_it_again(asking_where: dict[str, Any]) -> None:
    raised = read([said("where", MUMBAI)], answeredPieceId="where", concerns=[concern("UNVERIFIABLE", "I found no such place")])
    asked = turn(MUMBAI, asking_where["pieceStates"], readerResult=raised)
    out = turn("no", asked["pieceStates"], number=2)

    assert out["pieceStates"]["where"]["state"] == "ASKING" and out["pieceStates"]["where"]["value"] is None
    assert out["nextQuestion"]["pieceId"] == "where"


def test_the_readers_concerns_are_a_closed_list() -> None:
    assert validate_understanding_result(read([], answeredPieceId="where", concerns=[concern("CONFLICT", "r", "s")]))["concerns"][0]["kind"] == "CONFLICT"
    for bad in ({"pieceId": "where", "kind": "WRONG", "reason": "r"}, {"pieceId": "where", "kind": "CONFLICT"}, {"pieceId": "where", "kind": "CONFLICT", "reason": "r", "x": 1}):
        with pytest.raises(UnderstandingInvalid):
            validate_understanding_result(read([], concerns=[bad]))


def test_a_name_that_differs_from_the_registered_one_is_asked_once_then_recorded(asking_where: dict[str, Any]) -> None:
    typed = turn("our business name is RoopStudio", asking_where["pieceStates"])

    assert typed["pieceStates"]["name"]["state"] == "CHECK" and typed["pieceStates"]["name"]["value"] == "My Beauty Studio"
    assert typed["nextQuestion"]["pieceId"] == "name" and "nothing changed" not in reply(typed)
    assert "My Beauty Studio" in reply(typed) and "RoopStudio" in reply(typed) and "Which name should I use?" in reply(typed)
    assert reply(typed).count("?") == 1

    chosen = turn("2", typed["pieceStates"], number=2)
    assert (chosen["pieceStates"]["name"]["state"], chosen["pieceStates"]["name"]["value"]) == ("CONFIRMED", "RoopStudio")
    assert chosen["nextQuestion"]["pieceId"] != "name"

    again = turn("our business name is My Beauty Studio", chosen["pieceStates"], number=3)
    assert again["pieceStates"]["name"]["value"] == "RoopStudio" and again["pieceStates"]["name"]["state"] == "CONFIRMED"
    assert "Which name" not in reply(again)


@pytest.mark.parametrize(("answer", "expected"), [("1", "My Beauty Studio"), ("registered", "My Beauty Studio"), ("RoopStudio", "RoopStudio"), ("typed", "RoopStudio")])
def test_the_customer_can_answer_the_name_question_by_number_or_by_name(answer: str, expected: str, asking_where: dict[str, Any]) -> None:
    typed = turn("our business name is RoopStudio", asking_where["pieceStates"])
    out = turn(answer, typed["pieceStates"], number=2)

    assert (out["pieceStates"]["name"]["state"], out["pieceStates"]["name"]["value"]) == ("CONFIRMED", expected)
    assert out["pieceStates"]["name"]["pending"] is None

    later = turn("our business name is RoopStudio", out["pieceStates"], number=3)
    assert later["pieceStates"]["name"]["state"] == "CONFIRMED" and "Which name" not in reply(later)


def test_a_services_list_is_kept_item_by_item_and_never_cut_in_the_middle_of_a_word() -> None:
    assert summarise("serv", "We offer bridal makeup, nail art, hair style and saree draping.") == "Bridal makeup, nail art, hair style, saree draping"
    assert specifics("Bridal makeup, nail art, hair style, saree draping", "en") == "Bridal makeup, nail art, hair style and 1 more"

    long = ", ".join(f"service number {number}" for number in range(40))
    value = summarise("serv", long)
    assert len(value) <= 240 and not value.endswith("…") and f"{value[0].lower()}{value[1:]}, " in long

    assert _clip_words("alpha beta gamma delta", 12) == "alpha beta…"


def planner_turn(text: str = "hi", **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "operation": "INDUCTION_TURN",
        "domain": "beauty_artist",
        "engagementMode": "TRIAL",
        "answeredTurns": 2,
        "customerText": text,
        "pieceStates": {},
        "registeredBusiness": REGISTERED,
        "planner": {"enabled": True},
        **extra,
    }
    return induction_turn(payload)


def test_the_agent_asks_the_piece_the_model_prefers_only_when_that_piece_is_still_askable() -> None:
    assert planner_turn()["nextQuestion"]["pieceId"] == "who"
    # Askable pieces: the model's pick is followed.
    assert planner_turn(preferredPieceId="fee")["nextQuestion"]["pieceId"] == "fee"
    assert planner_turn(preferredPieceId="rival")["nextQuestion"]["pieceId"] == "rival"
    # A piece the agent can read from public information, one that does not exist, or a malformed pick never becomes the question.
    for unaskable in ("ig", "site", "zzz", "x" * 40, 7, None, ""):
        assert planner_turn(preferredPieceId=unaskable)["nextQuestion"]["pieceId"] == "who", unaskable


def test_the_models_preference_never_replaces_a_question_the_customer_has_not_answered_and_a_declined_piece_stays_declined() -> None:
    pending = planner_turn(askedPieceId="who", preferredPieceId="fee")
    assert pending["nextQuestion"]["pieceId"] == "who"
    fee = planner_turn(preferredPieceId="fee")["nextQuestion"]["askId"]
    declined = planner_turn(preferredPieceId="fee", planner={"enabled": True, "declinedAsks": [fee]})
    assert declined["nextQuestion"]["pieceId"] != "fee"
    # With the planner off the preference is ignored altogether.
    off = planner_turn(planner={"enabled": False})["nextQuestion"]["pieceId"]
    assert planner_turn(preferredPieceId="fee", planner={"enabled": False})["nextQuestion"]["pieceId"] == off


def test_wc235_a_bare_choice_answers_the_name_question_even_when_the_model_reader_returned_a_reading(asking_where: dict[str, Any]) -> None:
    typed = turn("our business name is RoopStudio", asking_where["pieceStates"])
    stray = read([{"pieceId": "offer", "status": "STATED", "value": "2", "evidence": {"quote": "2"}}], answeredPieceId="offer")

    chosen = turn("2", typed["pieceStates"], number=2, readerResult=stray)

    assert (chosen["pieceStates"]["name"]["state"], chosen["pieceStates"]["name"]["value"]) == ("CONFIRMED", "RoopStudio")
    assert chosen["pieceStates"]["name"]["pending"] is None

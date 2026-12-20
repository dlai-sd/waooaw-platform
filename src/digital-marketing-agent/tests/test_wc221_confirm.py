"""WC-221 (G-02, G-25, G-05, G-18, J-06 server side): a customer confirms, clears or edits a pointed tile; replies vary; generic words are not places."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.3 (WC220-R062)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

from typing import Any

import pytest

from digital_marketing.operation import induction_turn
from digital_marketing.puzzle import validate_puzzle_declaration
from digital_marketing.understanding import reply_word, run_check

PLACE = "Viman Nagar, Pune"
COMPETITION = "Our competition is apps like Hello Madam, Urban Clap etc and unisex saloons in neighbourhood."


def place_state(state: str = "SEEN", basis: str | None = "INFERRED") -> dict[str, Any]:
    return {"state": state, "value": PLACE, "basis": basis, "evidenceRef": "turn_1:0", "sourceKey": basis, "pending": None, "asked": False}


def turn(text: str, states: dict[str, Any], *, pointed: str | None = None, number: int = 2) -> dict[str, Any]:
    payload: dict[str, Any] = {"engagementMode": "TRIAL", "answeredTurns": number, "customerText": text, "pieceStates": states}
    if pointed is not None:
        payload["pointedPieceId"] = pointed
    return induction_turn(payload)


def declared(out: dict[str, Any], piece_id: str) -> dict[str, Any]:
    return next(piece for piece in out["outputs"][0]["data"]["pieces"] if piece["pieceId"] == piece_id)


def reply(out: dict[str, Any]) -> str:
    return out["nextQuestion"]["text"]


def test_the_demo_case_a_yes_on_the_pointed_seen_tile_confirms_it_and_keeps_the_value() -> None:
    out = turn("yes, that is right", {"where": place_state()}, pointed="where")
    state = out["pieceStates"]["where"]

    assert state["state"] == "CONFIRMED" and state["value"] == PLACE and state["basis"] == "STATED" and state["evidenceRef"] == "turn_1:0"
    assert declared(out, "where")["state"] == "CONFIRMED" and declared(out, "where")["value"] == PLACE
    assert declared(out, "where")["sourceLine"] == "We confirmed this"
    assert out["outputs"][0]["data"]["recent"]["landed"] == ["where"]
    assert "DMA-IND-006" in out["confirmedRequirementRefs"]
    assert all(entry["signal"] != "CORRECTION" for entry in out["learning"])
    assert f"Where we are: {PLACE}." in reply(out) and reply(out).count("?") == 1 and reply(out).endswith("?")
    assert out["nextQuestion"]["pieceId"] != "where" and out["understanding"]["facts"][0]["value"] == PLACE
    assert validate_puzzle_declaration(out["outputs"][0])["data"]["progress"]["inPlace"] == 1


@pytest.mark.parametrize("text", ["हाँ, सही है", "हो, बरोबर आहे", "haan", "ho", "सही है", "बरोबर", "Yeah", "ok"])
def test_english_hindi_and_marathi_affirmatives_confirm_the_pointed_tile(text: str) -> None:
    out = turn(text, {"where": place_state()}, pointed="where")

    assert out["pieceStates"]["where"]["state"] == "CONFIRMED" and out["pieceStates"]["where"]["value"] == PLACE


@pytest.mark.parametrize("text", ["no", "not ours", "nahi", "नहीं", "नाही", "No, that is wrong"])
def test_a_no_on_the_pointed_tile_clears_the_guess_and_asks_again(text: str) -> None:
    out = turn(text, {"where": place_state()}, pointed="where")
    state = out["pieceStates"]["where"]

    assert state["state"] == "ASKING" and state["value"] is None and state["basis"] is None and state["evidenceRef"] is None
    assert out["nextQuestion"]["pieceId"] == "where" and "Now waiting: where we are." in reply(out)
    assert reply(out).endswith("Which area and city is your business in?") and reply(out).count("?") == 1
    assert [entry["pieceId"] for entry in out["learning"] if entry["signal"] == "CORRECTION"] == ["where"]
    assert "DMA-IND-006" not in out["confirmedRequirementRefs"] and declared(out, "where")["value"] is None


def test_a_real_new_value_on_the_pointed_tile_is_stored_as_told_and_the_old_guess_is_a_correction() -> None:
    out = turn("Koregaon Park Pune", {"where": place_state()}, pointed="where")
    state = out["pieceStates"]["where"]

    assert state["state"] == "TOLD" and state["value"] == "Koregaon Park Pune" and state["basis"] == "STATED"
    assert [entry["pieceId"] for entry in out["learning"] if entry["signal"] == "CORRECTION"] == ["where"]


def test_a_yes_or_no_never_becomes_a_value_even_when_the_tile_is_empty() -> None:
    for text in ("yes", "no", "yes, that is right"):
        out = turn(text, {}, pointed="where")
        state = out["pieceStates"]["where"]

        assert state["state"] == "ASKING" and state["value"] is None
        assert out["nextQuestion"]["pieceId"] == "where" and "yes or a no" in reply(out)
        assert all(piece["value"] is None for piece in out["outputs"][0]["data"]["pieces"])


def test_a_yes_on_a_tile_already_told_changes_nothing() -> None:
    out = turn("yes", {"where": place_state("TOLD", "STATED")}, pointed="where")

    assert out["pieceStates"]["where"] == place_state("TOLD", "STATED") and "already" in reply(out)


def test_a_message_that_says_both_yes_and_no_changes_nothing_and_asks_again() -> None:
    out = turn("yes no", {"where": place_state()}, pointed="where")

    assert out["pieceStates"]["where"]["state"] == "SEEN" and out["pieceStates"]["where"]["value"] == PLACE
    assert out["nextQuestion"]["pieceId"] == "where" and "for where we are" in reply(out)


def test_an_optional_tile_can_still_be_left_out_with_the_delivered_skip_words() -> None:
    out = turn("no thanks", {}, pointed="rep")

    assert out["pieceStates"]["rep"]["state"] == "MISSING" and out["pieceStates"]["rep"]["value"] is None


def test_without_a_pointed_tile_a_yes_is_not_a_value_and_confirms_nothing() -> None:
    out = turn("yes, that is right", {"where": place_state()})

    assert out["pieceStates"]["where"]["state"] == "SEEN" and out["pieceStates"]["where"]["value"] == PLACE
    assert all("yes" not in (state["value"] or "").lower() for state in out["pieceStates"].values())
    assert reply(out).endswith("?") and out["confirmedRequirementRefs"] == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("yes, that is right", "YES"),
        ("That's right, thank you", "YES"),
        ("Yeah", "YES"),
        ("haan", "YES"),
        ("हो", "YES"),
        ("no", "NO"),
        ("not ours", "NO"),
        ("नहीं, यह हमारी जगह नहीं है", "NO"),
        ("nahi", "NO"),
        ("yes no", "UNSURE"),
        ("no, that is right", "UNSURE"),
        ("Yes, we have three branches in Baner", None),
        ("Koregaon Park, Pune", None),
        ("", None),
    ],
)
def test_the_answer_words_come_from_data_and_a_message_with_words_of_its_own_is_a_value(text: str, expected: str | None) -> None:
    assert reply_word(text) == expected


@pytest.mark.parametrize("held", [place_state("SEEN", "INFERRED"), place_state("TOLD", "STATED"), place_state("CONFIRMED", "STATED")])
def test_the_neighbourhood_sentence_never_replaces_the_place_the_board_holds(held: dict[str, Any]) -> None:
    out = turn(COMPETITION, {"where": held})

    assert out["pieceStates"]["where"]["value"] == PLACE and out["pieceStates"]["where"]["state"] == held["state"]
    assert not [fact for fact in out["understanding"]["facts"] if fact["pieceId"] == "where"]
    assert "eighbourhood" not in declared(out, "where")["value"]


def test_the_neighbourhood_sentence_gives_no_place_when_none_is_known() -> None:
    out = turn(COMPETITION, {}, number=0)

    assert out["pieceStates"]["where"]["value"] is None and out["pieceStates"]["where"]["state"] != "SEEN"


@pytest.mark.parametrize("value", ["neighbourhood", "the city", "nearby area", "इलाका", "जवळपास"])
def test_general_words_alone_are_not_a_place(value: str) -> None:
    assert run_check("place.shape", value)["ok"] is False
    assert run_check("place.shape", PLACE)["ok"] is True


def test_the_most_specific_place_in_a_message_is_the_one_guessed() -> None:
    out = turn("We run a bridal studio in Baner, Pune and we also serve people in Aundh.", {}, number=0)

    assert out["pieceStates"]["where"]["state"] == "SEEN" and out["pieceStates"]["where"]["value"] == "Baner, Pune"


def test_a_skill_after_the_word_in_is_not_taken_for_a_place() -> None:
    # Found on Demo (WC-221 run s1220bb83): the services list after "expertise is in" became the tile "Where we are".
    out = turn(
        "i am beauty artist from viman nagar, pune. my expertise is in bridal makeup, hair style and nail art. "
        "Our customer are 20+ age ladies.",
        {},
        number=0,
    )

    where = out["pieceStates"].get("where", {})
    assert "makeup" not in (where.get("value") or "").lower()
    assert where.get("state") != "SEEN"


def test_two_messages_do_not_get_the_same_reply_and_a_repeated_question_says_why() -> None:
    first = turn("We run a bridal studio in Viman Nagar, Pune.", {}, number=0)
    second = turn("thank you very much", first["pieceStates"], number=1)
    third = turn("thank you very much", second["pieceStates"], number=2)

    assert first["nextQuestion"]["pieceId"] == second["nextQuestion"]["pieceId"] == third["nextQuestion"]["pieceId"]
    assert len({reply(first), reply(second), reply(third)}) == 3
    assert not any(marker in reply(first) for marker in ("asking again", "still need"))
    assert all(any(marker in reply(out) for marker in ("asking again", "still need")) for out in (second, third))
    assert all(reply(out).count("?") == 1 and reply(out).endswith("?") and len(reply(out)) <= 390 for out in (first, second, third))


def test_a_repeated_match_is_reflected_with_the_tile_it_matched_and_never_says_the_profile_is_ready() -> None:
    first = turn("We run a bridal studio in Viman Nagar, Pune.", {}, number=0)
    second = turn("We are in Viman Nagar, Pune.", first["pieceStates"], number=1)
    third = turn("Yes we are at Viman Nagar, Pune.", second["pieceStates"], number=2)

    assert "where we are" in reply(second) and "where we are" in reply(third) and reply(second) != reply(third)
    assert all("I have what I need" not in reply(out) for out in (first, second, third))
    assert first["confirmedRequirementRefs"] == second["confirmedRequirementRefs"] == []


def test_the_three_tile_states_are_emitted_distinctly_and_no_review_flag_is_added_to_the_closed_piece_shape() -> None:
    found = turn("We run a bridal studio in Viman Nagar, Pune.", {}, number=0)
    confirmed = turn("yes, that is right", found["pieceStates"], pointed="where", number=1)

    assert {"SEEN", "ASKING"} <= {piece["state"] for piece in found["outputs"][0]["data"]["pieces"]}
    assert declared(found, "where")["state"] == "SEEN" and declared(found, "where")["basis"] == "INFERRED"
    assert {"CONFIRMED", "ASKING"} <= {piece["state"] for piece in confirmed["outputs"][0]["data"]["pieces"]}
    assert declared(confirmed, "where")["state"] == "CONFIRMED" and declared(confirmed, "where")["value"] == PLACE
    assert all("reviewMe" not in piece for out in (found, confirmed) for piece in out["outputs"][0]["data"]["pieces"])
    assert validate_puzzle_declaration(confirmed["outputs"][0])

"""WC-222 (R007): a tile or suggestion the customer turned down is remembered and not proposed again from the same source."""

# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R007
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

from typing import Any

from digital_marketing.operation import induction_turn
from digital_marketing.puzzle import validate_puzzle_output

PLACE = "Viman Nagar, Pune"


def turn(text: str, states: dict[str, Any], *, pointed: str | None = None, number: int = 2, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"engagementMode": "TRIAL", "answeredTurns": number, "customerText": text, "pieceStates": states, **extra}
    if pointed is not None:
        payload["pointedPieceId"] = pointed
    return induction_turn(payload)


def seen(value: str, source: str) -> dict[str, Any]:
    return {"state": "SEEN", "value": value, "basis": source, "evidenceRef": "obs_0", "sourceKey": source, "pending": None, "asked": False}


def observation(value: str) -> dict[str, Any]:
    return {"observationId": "obs_9", "text": f"The page says we are located in {value}.", "pieceId": "where", "value": value, "quote": value}


def test_the_registered_name_the_customer_said_no_to_is_not_proposed_again() -> None:
    registered = {"name": "Sharma Sweets"}
    first = turn("hello", {}, number=0, registeredBusiness=registered)
    assert first["pieceStates"]["name"]["state"] == "TOLD" and first["nextQuestion"]["text"].startswith("From when you registered")

    declined = turn("no", first["pieceStates"], pointed="name", registeredBusiness=registered)
    assert declined["pieceStates"]["name"]["state"] == "ASKING" and declined["pieceStates"]["name"]["value"] is None

    later = turn("we are open every day", declined["pieceStates"], registeredBusiness=registered)
    state = later["pieceStates"]["name"]
    assert state["state"] == "ASKING" and state["value"] is None
    assert not later["nextQuestion"]["text"].startswith("From when you registered") and "Sharma Sweets" not in later["nextQuestion"]["text"]
    assert later["nextQuestion"]["pieceId"] == "name"

    # What is stored is the closed piece state the Business Platform accepts: the memory uses an existing key only.
    assert validate_puzzle_output({"outputs": later["outputs"], "pieceStates": later["pieceStates"]})
    assert set(state) == {"state", "value", "basis", "evidenceRef", "sourceKey", "pending", "asked"}


def test_the_customer_can_bring_a_declined_name_back_in_their_own_words() -> None:
    registered = {"name": "Sharma Sweets"}
    told = {"state": "TOLD", "value": "Sharma Sweets", "basis": "STATED", "evidenceRef": "registration", "sourceKey": "REGISTRATION", "pending": None, "asked": False}
    declined = turn("no", {"name": told}, pointed="name", registeredBusiness=registered)

    again = turn("our business name is Sharma Sweets", declined["pieceStates"], registeredBusiness=registered)

    assert again["pieceStates"]["name"]["state"] == "TOLD" and again["pieceStates"]["name"]["value"] == "Sharma Sweets"
    assert again["pieceStates"]["name"]["basis"] == "STATED"


def test_a_value_a_page_showed_and_the_customer_declined_is_not_shown_again_but_another_one_is() -> None:
    declined = turn("no", {"where": seen(PLACE, "OBSERVED")}, pointed="where")
    assert declined["pieceStates"]["where"]["state"] == "ASKING" and declined["pieceStates"]["where"]["value"] is None

    same = turn("", declined["pieceStates"], observations=[observation(PLACE)])
    assert same["pieceStates"]["where"]["value"] is None and same["pieceStates"]["where"]["state"] == "ASKING"
    assert same["understanding"]["facts"] == []

    other = turn("", declined["pieceStates"], observations=[observation("Kothrud, Pune")])
    assert other["pieceStates"]["where"]["state"] == "SEEN" and other["pieceStates"]["where"]["value"] == "Kothrud, Pune"

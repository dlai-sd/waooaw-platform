"""WC-222 (R008, R004 agent part): the top-three choice between pages that match the business, and an address that cannot be read."""

# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R008
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

from typing import Any

import pytest

from digital_marketing.operation import induction_turn
from digital_marketing.puzzle import validate_puzzle_output

PAGE = "https://www.facebook.com/"
CANDIDATES = {
    "fb": [
        {"label": "Sharma Sweets Pune", "url": PAGE + "sharmasweetspune", "source": "Facebook", "evidence": ["NAME_MATCH", "PLACE_MATCH", "ACTIVE"]},
        {"label": "Sharma Sweets Fan Page", "url": PAGE + "sharmasweetsfans", "source": "Facebook", "evidence": ["NAME_MATCH"]},
        {"label": "Sharma Sweet Mart", "url": PAGE + "sharmasweetmart", "source": "Facebook", "evidence": []},
        {"label": "Sharma Cafe", "url": PAGE + "sharmacafe", "source": "Facebook", "evidence": [{"kind": "KIND_MATCH"}, "VERIFIED"]},
    ]
}
CAFE = PAGE + "sharmacafe"
FANS = PAGE + "sharmasweetsfans"


def turn(text: str, states: dict[str, Any] | None = None, *, number: int = 2, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"engagementMode": "TRIAL", "answeredTurns": number, "customerText": text, "pieceStates": states or {}, **extra}
    return induction_turn(payload)


def asked(text: str = "hello", **extra: Any) -> dict[str, Any]:
    return turn(text, candidates=CANDIDATES, **extra)


def reply(out: dict[str, Any]) -> str:
    return out["nextQuestion"]["text"]


def test_more_than_one_match_asks_one_question_with_the_best_three_and_a_reason_each() -> None:
    out = asked()
    text = reply(out)

    assert text.index("1) Sharma Sweets Pune") < text.index("2) Sharma Cafe") < text.index("3) Sharma Sweets Fan Page")
    assert "Sweet Mart" not in text and "the name matches and it is in your area" in text and "it is verified" in text
    assert text.endswith("Say the number, or say none of these.") and text.count("?") == 1 and len(text) <= 390
    assert out["nextQuestion"]["pieceId"] == "fb" and out["pieceStates"]["fb"]["state"] == "WAIT"  # never picked silently


@pytest.mark.parametrize("answer", ["2", "second", "number 2", "दो", "दुसरा", "Sharma Cafe"])
def test_a_short_answer_confirms_that_page_with_the_chosen_address(answer: str) -> None:
    out = turn(answer, candidates=CANDIDATES)
    state = out["pieceStates"]["fb"]

    assert (state["state"], state["value"], state["basis"]) == ("CONFIRMED", CAFE, "STATED")
    assert reply(out).startswith(f"Thank you, I have put {CAFE} on our board for Facebook.")
    assert out["understanding"]["facts"][0]["value"] == CAFE
    assert validate_puzzle_output({"outputs": out["outputs"], "pieceStates": out["pieceStates"]})


@pytest.mark.parametrize("answer", ["none", "none of these", "no", "नहीं", "कोई नहीं", "नाही"])
def test_none_of_these_declines_all_three_and_asks_for_a_link(answer: str) -> None:
    out = turn(answer, candidates=CANDIDATES)
    state = out["pieceStates"]["fb"]

    assert state["state"] == "ASKING" and state["value"] is None and state["sourceKey"].startswith("DEC:CAND.")
    assert "link to your Facebook page" in reply(out) and reply(out).count("?") == 1

    later = turn("hello", out["pieceStates"], candidates=CANDIDATES)
    assert "1)" not in reply(later) and later["pieceStates"]["fb"]["state"] == "ASKING"


@pytest.mark.parametrize("answer", ["yes", "1 and 2", "Sharma Sweets"])
def test_an_unclear_answer_changes_nothing_and_asks_again(answer: str) -> None:
    out = asked(answer)

    assert out["pieceStates"]["fb"]["state"] == "WAIT" and out["pieceStates"]["fb"]["value"] is None
    assert reply(out).startswith("I could not tell which one you meant. I found more than one Facebook page")
    assert reply(out).count("?") == 1


def test_the_model_reading_of_the_answer_goes_first_and_the_rules_are_the_fallback() -> None:
    said = {"schemaVersion": "1.0", "facts": [], "choice": {"pieceId": "fb", "pick": 3}}
    out = asked("the third one please", readerResult=said)
    assert out["pieceStates"]["fb"]["state"] == "CONFIRMED" and out["pieceStates"]["fb"]["value"] == FANS

    refused = asked("2", readerResult={**said, "choice": {"pieceId": "fb", "pick": 9}})
    assert refused["pieceStates"]["fb"]["value"] == CAFE

    declined = asked("none of these", readerResult={**said, "choice": {"pieceId": "fb", "pick": "none"}})
    assert declined["pieceStates"]["fb"]["state"] == "ASKING" and "link to your Facebook page" in reply(declined)


def test_the_choice_is_asked_in_hindi_and_marathi() -> None:
    hindi, marathi = asked(language="hi"), asked(language="mr")

    assert "इनमें से आपका कौन सा है?" in reply(hindi) and "1) Sharma Sweets Pune (Facebook): नाम मिलता है और यह आपके इलाके में है।" in reply(hindi)
    assert "यापैकी तुमचे कोणते?" in reply(marathi) and "नाव जुळते आणि ते तुमच्या परिसरात आहे" in reply(marathi)


def fact(address: str) -> dict[str, Any]:
    return {"pieceId": "site", "status": "STATED", "value": address, "evidence": {"quote": address}}


def read(address: str, **extra: Any) -> dict[str, Any]:
    said = {"schemaVersion": "1.0", "facts": [fact(address)]}
    return turn(f"our website is {address}", readerResult=said, **extra)


UNREADABLE = [{"pieceId": "site", "address": "www.nosuchshop.in", "status": "NOT_FOUND"}]


def test_an_address_that_cannot_be_found_is_said_so_and_never_placed() -> None:
    out = read("www.nosuchshop.in", addressChecks=UNREADABLE)
    state = out["pieceStates"]["site"]

    assert reply(out) == "I could not find www.nosuchshop.in, so I cannot use it. Could you send the correct one?"
    assert state["state"] == "ASKING" and state["value"] is None and state["sourceKey"].startswith("DEC:")
    assert out["understanding"]["facts"] == [] and "DMA-IND-009" not in out["confirmedRequirementRefs"]
    assert out["nextQuestion"]["pieceId"] == "site"
    assert validate_puzzle_output({"outputs": out["outputs"], "pieceStates": out["pieceStates"]})


def test_a_tile_holding_an_address_now_reported_unreadable_is_emptied() -> None:
    held = {"state": "TOLD", "value": "www.nosuchshop.in", "basis": "STATED", "evidenceRef": "t:0", "sourceKey": "STATED", "pending": None, "asked": False}
    out = turn("ok", {"site": held}, addressChecks=[{**UNREADABLE[0], "status": "UNREACHABLE"}], language="hi")

    assert out["pieceStates"]["site"]["value"] is None and out["pieceStates"]["site"]["state"] == "ASKING"
    assert reply(out) == "मुझे www.nosuchshop.in नहीं मिला, इसलिए इसका उपयोग नहीं किया जा सकता। क्या आप सही पता भेज सकते हैं?"


def test_a_slow_read_is_not_a_wrong_address_and_a_syntax_failure_keeps_its_own_handling() -> None:
    slow = read("www.nosuchshop.in", addressChecks=[{**UNREADABLE[0], "status": "TIMEOUT"}])
    assert slow["pieceStates"]["site"]["value"] == "www.nosuchshop.in" and "could not find" not in reply(slow)

    bad = read("notawebsite")
    assert bad["pieceStates"]["site"]["value"] is None and "could not find" not in reply(bad)

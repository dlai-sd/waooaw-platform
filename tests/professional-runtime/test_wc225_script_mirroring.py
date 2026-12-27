# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §5.1 (finding S-C1)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 S-C1: the owner's script is detected deterministically, recorded as an owner_script fact, and replies mirror it unless the owner asks otherwise."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import NOW, RELATIONSHIP, Rig, v2

from intelligence.loop import employed_wake
from intelligence.reasoning_contract import (
    OWNER_SCRIPT_KEY,
    ReasoningRequestBuilder,
    TurnInputs,
    detect_script,
    owner_script_fact,
    reply_script,
)
from trial_planner import Wake
from trial_ports import PlannerContext


@pytest.mark.parametrize(
    ("text", "language", "script"),
    [
        ("मुझे कल का ऑफर बताइए", "hi-IN", "native"),
        ("mujhe kal ka offer bataiye", "hi-IN", "romanised"),
        ("मला उद्याची ऑफर सांगा", "mr-IN", "native"),
        ("mala udyachi offer sanga", "mr-IN", "romanised"),
        ("Please tell me about tomorrow's offer", "en-IN", "native"),
        ("", "hi-IN", "native"),
        ("12345 !!!", "mr-IN", "native"),
        ("आज का ऑफर batao", "hi-IN", "native"),
        ("kal ka सुबह", "hi-IN", "romanised"),
    ],
)
def test_the_script_is_the_share_of_devanagari_letters_and_english_is_always_native(
    text: str, language: str, script: str
) -> None:
    assert detect_script(text, language) == script


def test_the_detection_is_deterministic_and_does_not_depend_on_case_or_digits() -> None:
    assert {detect_script("MUJHE 2 OFFER 3 CHAHIYE", "hi-IN") for _ in range(5)} == {"romanised"}


def test_replies_mirror_the_owners_script_unless_the_owner_asks_otherwise() -> None:
    assert reply_script("romanised") == "romanised" and reply_script("native") == "native"
    assert reply_script("romanised", "native") == "native" and reply_script("native", "romanised") == "romanised"
    assert reply_script("romanised", "klingon") == "romanised" and reply_script("bogus") == "native"


def test_the_wake_of_an_owner_turn_carries_the_mirrored_script_and_the_words_key() -> None:
    romanised = employed_wake("t1", RELATIONSHIP, NOW, "mujhe kal ka offer bataiye", "hi-IN")
    assert romanised.script == "romanised" and romanised.text_language == "hi-IN-Latn" and romanised.mode == "ACTIVE_BOUNDED"
    native = employed_wake("t1", RELATIONSHIP, NOW, "मुझे कल का ऑफर बताइए", "hi-IN")
    assert native.script == "native" and native.text_language == "hi-IN"
    asked = employed_wake("t1", RELATIONSHIP, NOW, "mujhe kal ka offer bataiye", "hi-IN", requested_script="native")
    assert asked.script == "native" and asked.text_language == "hi-IN"
    english = employed_wake("t1", RELATIONSHIP, NOW, "tell me", "en-IN")
    assert english.script == "native" and english.text_language == "en-IN"
    assert Wake("K", "r", RELATIONSHIP, NOW, language="en-IN", script="romanised").text_language == "en-IN"


def test_the_detected_script_is_recorded_as_an_owner_said_fact_in_the_request() -> None:
    fact = owner_script_fact("romanised", "turn-1", "2026-12-22T09:00:00Z")
    assert fact == {
        "kind": "OWNER_SAID",
        "key": OWNER_SCRIPT_KEY,
        "value": "romanised",
        "evidenceRef": "turn:turn-1",
        "observedAt": "2026-12-22T09:00:00Z",
        "freshness": "CURRENT",
    }
    request = ReasoningRequestBuilder("T", "1").build(
        inputs=TurnInputs(owner_said="mujhe kal ka offer bataiye"),
        relationship_ref=RELATIONSHIP,
        turn_ref="turn-1",
        run_id="run-1",
        step_index=0,
        language="hi-IN",
        script="romanised",
        observed_at="2026-12-22T09:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=3,
        allowance_left_paise=100,
    )
    assert request["script"] == "romanised" and request["facts"][0] == fact


def test_the_owner_script_fact_follows_the_message_not_the_reply_choice() -> None:
    request = ReasoningRequestBuilder("T", "1").build(
        inputs=TurnInputs(owner_said="mujhe kal ka offer bataiye"),
        relationship_ref=RELATIONSHIP,
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="hi-IN",
        script="native",
        observed_at="2026-12-22T09:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=1,
        allowance_left_paise=1,
    )
    assert request["script"] == "native" and request["facts"][0]["value"] == "romanised"


def test_a_romanised_owner_gets_the_romanised_plain_line_and_a_native_owner_the_native_one() -> None:
    class Failing:
        def snapshot(self, relationship_id: str, now: object) -> PlannerContext:
            raise RuntimeError("context unavailable")

    rig = Rig(contexts=Failing(), owner_said="mujhe kal ka offer bataiye")
    romanised = rig.run(rig.wake(language="hi-IN"))
    assert romanised.owner_lines[0]["text"].startswith("Main ise poora nahin")
    native = Rig(contexts=Failing(), owner_said="मुझे कल का ऑफर बताइए")
    assert native.run(native.wake(language="hi-IN")).owner_lines[0]["text"].startswith("मैं इसे")
    marathi = Rig(contexts=Failing(), owner_said="mala udyachi offer sanga")
    assert marathi.run(marathi.wake(language="mr-IN")).owner_lines[0]["text"].startswith("I could not finish")


def test_the_model_is_told_the_reply_script_and_the_text_gate_is_asked_in_that_script() -> None:
    rig = Rig(owner_said="mujhe kal ka offer bataiye", answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT")])
    rig.run(rig.wake(language="hi-IN"))
    request = json.loads(rig.generation.texts[0])
    assert request["script"] == "romanised" and request["language"] == "hi-IN"
    assert rig.gate.calls and rig.gate.calls[0][1:] == ("hi-IN", "romanised")

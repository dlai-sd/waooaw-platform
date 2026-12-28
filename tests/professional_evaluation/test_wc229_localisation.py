"""WC-229 P5.5 (WC229-R027): localisation is judged by the reasoner in the same turn as the draft and cross-checked against the script signal by the work-product
check; no extra inference is asked for. These tests prove the MECHANISM (what the platform does with an assessment and without one). They do not prove that any model's
assessment is correct: that needs judged runs, which are not authorised (obligation P5.5-JUDGED-QUALIFICATION)."""

from pathlib import Path
from typing import Any

import pytest

from intelligence.work_product_checks import WorkProductChecks

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
CHECKS = WorkProductChecks.from_file(CONTRACTS / "work-product-checks.v1.json")

HINDI = "आपकी अपॉइंटमेंट कल शाम पांच बजे तय है, कृपया समय पर आइए"
ENGLISH = "Your appointment is tomorrow at five in the evening, please arrive on time"
ASSESSED = {
    "detectedLanguage": "hi-IN",
    "script": "native",
    "meaningPreserved": True,
    "untranslated": [],
    "basis": "SELF_ASSESSED",
}


def engine() -> WorkProductChecks:
    assert CHECKS is not None and not CHECKS.malformed
    return CHECKS


def draft(text: str = HINDI, language: str = "hi-IN", **extra: Any) -> dict[str, Any]:
    payload = {"type": "LEAD_REPLY_DRAFT", "language": language, "text": text, "limitations": [], "heldForOwner": False, **extra}
    return {"kind": "MESSAGE_REPLY", "payload": payload}


def notes(proposal: dict[str, Any]) -> list[str]:
    return [f"{f.outcome}:{f.code}" for f in engine().evaluate(proposal, [])]


def test_a_draft_whose_own_assessment_matches_the_asked_language_and_script_passes_clean():
    assert notes(draft(localisation=ASSESSED)) == []


def test_a_draft_in_an_asked_language_with_no_assessment_is_disclosed_unassessed_never_verified():
    assert notes(draft()) == ["NOTE:localisation_unassessed"]
    reviewed, review_notes = engine().review(draft(), [])
    assert reviewed is not None and "localisation_unassessed" in reviewed["payload"]["limitations"]


def test_english_asked_needs_no_assessment_and_no_extra_inference():
    assert notes(draft(ENGLISH, "en-IN")) == []


def test_an_assessment_naming_another_language_is_refused_even_when_the_declared_language_matches():
    assessed = {**ASSESSED, "detectedLanguage": "en-IN"}
    assert notes(draft(localisation=assessed)) == ["REFUSE:language_content_mismatch"]
    assert engine().review(draft(localisation=assessed), [])[0] is None


def test_a_meaning_not_preserved_assessment_is_refused():
    assert notes(draft(localisation={**ASSESSED, "meaningPreserved": False})) == ["REFUSE:language_content_mismatch"]


def test_a_script_the_assessment_claims_but_the_text_does_not_have_is_caught_by_the_deterministic_signal():
    # the model says native script, the text is entirely Latin: the signal contradicts it
    claims_native = draft(ENGLISH, "hi-IN", localisation={**ASSESSED, "script": "native"})
    assert "REFUSE:language_content_mismatch" in notes(claims_native)
    honest_romanised = draft(
        "Aapki appointment kal shaam paanch baje hai", "hi-IN", localisation={**ASSESSED, "script": "romanised"}
    )
    assert "REFUSE:language_content_mismatch" not in notes(honest_romanised)


def test_untranslated_segments_named_by_the_assessment_or_mixed_wording_hold_the_draft():
    held, held_notes = engine().review(draft(localisation={**ASSESSED, "untranslated": ["appointment"]}), [])
    assert (
        held is not None
        and held["payload"]["heldForOwner"] is True
        and "hold:LOCALISATION_UNTRANSLATED_CONTENT:untranslated_content" in held_notes
    )
    assert "HOLD:untranslated_content" in notes(draft(localisation={**ASSESSED, "detectedLanguage": "mixed"}))


def test_native_script_wording_with_mostly_latin_words_is_held_as_a_structural_hint():
    mostly_english = "आपकी अपॉइंटमेंट कल शाम confirmed please arrive sharp thanks regards"
    assert "HOLD:untranslated_content" in notes(draft(mostly_english, localisation=ASSESSED))
    assert "HOLD:untranslated_content" not in notes(draft(HINDI, localisation=ASSESSED))


def test_the_script_signal_cannot_tell_hindi_from_marathi_so_language_rests_on_the_assessment():
    marathi_asked = draft(HINDI, "mr-IN", localisation={**ASSESSED, "detectedLanguage": "mr-IN"})
    assert (
        notes(marathi_asked) == []
    )  # same script; only the model's assessment separates the languages, which is a judgement to be qualified, not a fact
    assert notes(draft(HINDI, "mr-IN", localisation=ASSESSED)) == ["REFUSE:language_content_mismatch"]


@pytest.mark.parametrize(
    "bad", [{"reason": "SOMETHING"}, {"reason": "UNASSESSED", "outcome": "REFUSE"}, {"reason": "CONTRADICTS", "outcome": "NOTE"}]
)
def test_a_malformed_localisation_check_is_dropped_and_the_file_is_flagged_not_weakened(bad):
    base = {
        "id": "X",
        "kind": "localisation",
        "payloadType": "*",
        "reason": "CONTRADICTS",
        "outcome": "REFUSE",
        "code": "xx_code",
    }
    assert WorkProductChecks([{**base, **bad}]).malformed is True

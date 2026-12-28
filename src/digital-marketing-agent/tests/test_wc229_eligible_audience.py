"""P1.2 (R1): the message and campaign skills read the platform's eligible-audience count, and only a platform-observed whole count. Authored with the implementation."""

from digital_marketing.skill_s3_common import eligible_audience, eligible_audiences


def _context(*facts):
    return {"status": "OK", "data": {"facts": list(facts)}}


def _fact(identifier, value, provenance="OBSERVED"):
    return {"id": identifier, "key": "audience_eligibility", "value": value, "provenance": provenance, "observedAt": "2026-12-28"}


def test_a_platform_counted_audience_is_read_per_channel_and_zero_is_a_count() -> None:
    context = _context(
        _fact("f1", {"channel": "email", "purpose": "marketing", "eligibleCount": 12}),
        _fact("f2", {"channel": "whatsapp", "purpose": "marketing", "eligibleCount": 0}),
    )
    assert [(a["channel"], a["count"]) for a in eligible_audiences(context)] == [("email", 12), ("whatsapp", 0)]
    assert eligible_audience(context, "email")["evidence"]["id"] == "f1"


def test_the_owners_word_another_purpose_a_malformed_count_or_a_boolean_is_never_a_count() -> None:
    context = _context(
        _fact("f1", {"channel": "email", "purpose": "marketing", "eligibleCount": 40}, provenance="OWNER_SAID"),
        _fact("f2", {"channel": "email", "purpose": "reminder", "eligibleCount": 7}),
        _fact("f3", {"channel": "email", "purpose": "marketing", "eligibleCount": "9"}),
        _fact("f4", {"channel": "email", "purpose": "marketing", "eligibleCount": True}),
        _fact("f5", {"channel": "email", "purpose": "marketing", "eligibleCount": -1}),
    )
    assert eligible_audience(context, "email") is None
    assert eligible_audience(None, "email") is None

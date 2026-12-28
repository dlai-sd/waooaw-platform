# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.2 (WC229-R024; AC031, AC032, CS-P52-01 to CS-P52-03)
# Constitutional basis: C-001, C-041, C-049, C-059
"""A score never qualifies an incomplete enquiry; raw counts are never a baseline; replies keep minimal data; signals escalate; no slot or receipt is invented."""

import json
from dataclasses import replace

import pytest

from contracts.cde.foundation import CdeDenied
from digital_marketing import lead_qualification as lq

COMPLETE = {
    "buyingNeed": "teeth cleaning",
    "phone": "98765 43210",
    "preferredTime": "evening",
    "source": "instagram",
    "score": 80,
    "address": "12 Park Road",
}


def test_a_high_score_with_a_missing_mandatory_field_or_contact_cannot_qualify():
    no_need = lq.qualify({**COMPLETE, "buyingNeed": "  "})
    assert no_need["state"] == "NEEDS_INPUT" and no_need["missing"] == ["buyingNeed"]
    no_contact = lq.qualify({"buyingNeed": "x", "score": 99})
    assert (
        no_contact["state"] == "NEEDS_INPUT"
        and no_contact["missing"] == ["contact"]
        and lq.CONTACT_MISSING in no_contact["reasons"]
    )


def test_a_complete_enquiry_is_qualified_or_not_by_its_score_and_never_guessed_without_one():
    assert lq.qualify(COMPLETE)["state"] == "QUALIFIED"
    assert lq.qualify({**COMPLETE, "score": 10})["state"] == "UNQUALIFIED"
    no_score = lq.qualify({k: v for k, v in COMPLETE.items() if k != "score"})
    assert no_score["state"] == "QUALIFICATION_PENDING" and no_score["reasons"] == [lq.NO_SCORE]
    assert lq.qualify({**COMPLETE, "score": True})["state"] == "QUALIFICATION_PENDING"


def test_a_raw_enquiry_count_never_substitutes_for_a_qualified_baseline():
    none_qualified = lq.qualified_baseline([{"buyingNeed": "x"}, {"phone": "1"}, {**COMPLETE, "score": 5}])
    assert none_qualified == {
        "state": "NOT_ESTABLISHED",
        "reasons": [lq.NO_QUALIFIED],
        "qualified": 0,
        "rawEnquiries": 3,
        "notYetAssessed": 2,
    }
    some = lq.qualified_baseline([COMPLETE, {"buyingNeed": "x"}, {**COMPLETE, "score": 5}])
    assert some["state"] == "ESTABLISHED" and some["qualified"] == 1 and some["rawEnquiries"] == 3 and some["notYetAssessed"] == 1


def test_a_reply_keeps_only_what_it_needs_and_contact_only_while_consent_is_current():
    with_consent = lq.reply_inputs(COMPLETE, consent_current=True, suppressed=False)
    assert with_consent["fields"] == {
        "buyingNeed": "teeth cleaning",
        "preferredTime": "evening",
        "source": "instagram",
        "phone": "98765 43210",
    }
    assert (
        with_consent["contactRetained"] is True
        and "address" in with_consent["dropped"]
        and "98765" not in str(with_consent["dropped"])
    )
    without = lq.reply_inputs(COMPLETE, consent_current=False, suppressed=False)
    assert "phone" not in without["fields"] and without["contactRetained"] is False


def test_a_suppressed_person_yields_nothing():
    with pytest.raises(CdeDenied):
        lq.reply_inputs(COMPLETE, consent_current=True, suppressed=True)


@pytest.mark.parametrize(
    "signal,takeover",
    [
        ("complaint", "COMPLAINT"),
        ("apparentMinor", "APPARENT_MINOR"),
        ("highValue", "HIGH_VALUE"),
        ("outsideAuthority", "OUTSIDE_AUTHORITY"),
    ],
)
def test_a_signal_in_an_escalation_class_hands_the_enquiry_to_the_owner_with_the_reason(signal, takeover):
    result = lq.qualify({**COMPLETE, "signals": [signal]})
    assert result["state"] == "HUMAN_TAKEOVER" and result["escalation"] == {"class": takeover, "reason": signal}


def test_an_unknown_signal_escalates_nothing_and_an_unknown_class_in_the_rules_is_refused(tmp_path):
    assert lq.escalation({"signals": ["weather"]}) is None
    raw = json.loads(lq.RULES_PATH.read_text())
    raw["escalationSignals"]["x"] = "NOT_A_CLASS"
    bad = tmp_path / "rules.json"
    bad.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="ESCALATION_CLASS_UNKNOWN"):
        lq.load_rules(bad)


def test_no_slot_receipt_or_reply_is_invented():
    assert lq.slot_reply("10:00", ["10:00", "11:00"]) == {
        "state": "OFFER_REQUESTED_SLOT",
        "slots": ["10:00"],
        "receipt": None,
        "handoff": False,
    }
    alternatives = lq.slot_reply("09:00", ["10:00", "11:00", "12:00", "13:00"])
    assert alternatives["state"] == "OFFER_ALTERNATIVES" and alternatives["slots"] == ["10:00", "11:00", "12:00"]
    none = lq.slot_reply("09:00", [])
    assert none == {"state": "NO_SLOT_AVAILABLE", "slots": [], "receipt": None, "handoff": True}


def test_the_rules_are_data_and_marked_unapproved():
    raw = json.loads(lq.RULES_PATH.read_text())
    assert raw["status"] == "UNAPPROVED_ASSUMPTION_PENDING_QUALIFICATION"
    stricter = replace(lq.load_rules(), qualifying_score=90)
    assert lq.qualify(COMPLETE, stricter)["state"] == "UNQUALIFIED"

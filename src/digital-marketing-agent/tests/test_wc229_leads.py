# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.2 (WC229-R024; AC031, AC032, CS-P52-01 to CS-P52-03; Founder decision 2026-12-28)
# Constitutional basis: C-001, C-041, C-049, C-059
"""Qualification is a professional judgement under deterministic governance: governance cannot be overridden by a judgement or a score, a judgement counts only when it cites
evidence the enquiry has, no universal score exists, and missing evidence stays unknown."""

import json
from dataclasses import replace

import pytest

from contracts.cde.foundation import CdeDenied
from digital_marketing import lead_qualification as lq

BUSINESS = {"mandatoryFields": ["buyingNeed"]}
COMPLETE = {
    "buyingNeed": "teeth cleaning",
    "phone": "98765 43210",
    "preferredTime": "evening",
    "source": "instagram",
    "address": "12 Park Road",
    "evidenceIds": ["ev1", "ev2"],
}
GOOD = {
    "state": "QUALIFIED",
    "criteria": [
        {"name": "wants_a_service_we_offer", "evidenceIds": ["ev1"]},
        {"name": "within_service_area", "evidenceIds": ["ev2"]},
    ],
}


def rules():
    return lq.load_rules(business=BUSINESS)


def test_a_judgement_with_evidence_qualifies_and_there_is_no_universal_score():
    assert json.loads(lq.RULES_PATH.read_text())["scoreMethods"] == {}
    result = lq.qualify(COMPLETE, rules(), GOOD)
    assert (
        result["state"] == "QUALIFIED" and result["basis"] == "PROFESSIONAL_JUDGEMENT" and result["evidenceIds"] == ["ev1", "ev2"]
    )
    assert lq.qualify(COMPLETE, rules(), {**GOOD, "state": "UNQUALIFIED"})["state"] == "UNQUALIFIED"


def test_with_no_judgement_and_no_score_method_the_enquiry_is_pending_never_guessed():
    result = lq.qualify(COMPLETE, rules())
    assert result["state"] == "QUALIFICATION_PENDING" and result["reasons"] == [lq.NO_JUDGEMENT] and result["basis"] == "NONE"
    assert lq.qualify({**COMPLETE, "score": 99}, rules())["reasons"] == [
        lq.SCORE_METHOD_UNKNOWN,
        lq.NO_JUDGEMENT,
    ]  # a score with no declared method counts for nothing


@pytest.mark.parametrize(
    "judgement",
    [
        {**GOOD, "criteria": [{"name": "fit", "evidenceIds": ["not-in-the-enquiry"]}]},
        {**GOOD, "criteria": [{"name": "fit", "evidenceIds": []}]},
        {
            **GOOD,
            "criteria": [{"name": "fit", "evidenceIds": ["ev1"]}, {"name": "area", "evidenceIds": ["made-up"]}],
        },  # every criterion must rest on held evidence
        {**GOOD, "criteria": []},
        {**GOOD, "criteria": ["fit"]},
        {**GOOD, "state": "MAYBE"},
    ],
)
def test_a_judgement_whose_criteria_do_not_each_cite_evidence_the_enquiry_has_is_not_accepted(judgement):
    result = lq.qualify(COMPLETE, rules(), judgement)
    assert result["state"] == "QUALIFICATION_PENDING" and lq.JUDGEMENT_NOT_EVIDENCED in result["reasons"]


def test_a_reasoner_may_judge_undetermined_and_the_enquiry_stays_pending_with_that_said():
    result = lq.qualify(
        COMPLETE, rules(), {"state": "UNDETERMINED", "criteria": [{"name": "budget_unclear", "evidenceIds": ["ev1"]}]}
    )
    assert result["state"] == "QUALIFICATION_PENDING" and result["reasons"][0] == lq.JUDGED_UNDETERMINED


def test_criteria_names_are_the_reasoners_own_no_fixed_list_exists():
    for name in ("pays_on_time", "speaks_our_language", "wants_a_weekend_slot", "refers_other_customers"):
        assert (
            lq.qualify(COMPLETE, rules(), {"state": "QUALIFIED", "criteria": [{"name": name, "evidenceIds": ["ev1"]}]})["state"]
            == "QUALIFIED"
        )


def test_governance_cannot_be_overridden_by_a_judgement_or_a_score_missing_mandatory_or_contact_keeps_it_at_needs_input():
    no_need = lq.qualify({**COMPLETE, "buyingNeed": "  "}, rules(), GOOD)
    assert no_need["state"] == "NEEDS_INPUT" and no_need["missing"] == ["buyingNeed"] and no_need["basis"] == "GOVERNANCE"
    no_contact = lq.qualify({"buyingNeed": "x", "evidenceIds": ["ev1", "ev2"]}, rules(), GOOD)
    assert (
        no_contact["state"] == "NEEDS_INPUT"
        and no_contact["missing"] == ["contact"]
        and lq.CONTACT_MISSING in no_contact["reasons"]
    )


def test_a_business_declares_its_own_mandatory_fields_and_none_are_assumed_by_default():
    assert lq.load_rules().mandatory == ()
    assert lq.qualify({"phone": "1", "evidenceIds": ["ev1", "ev2"]}, lq.load_rules(), GOOD)["state"] == "QUALIFIED"
    assert lq.load_rules(business={"mandatoryFields": ["budget"]}).mandatory == ("budget",)


def test_a_business_specific_score_method_may_decide_but_is_never_required():
    own = lq.load_rules(business={"scoreMethods": {"clinic_fit": {"qualifiesAt": 7}}})
    high = lq.qualify({**COMPLETE, "score": 8, "scoreMethod": "clinic_fit"}, own)
    assert high["state"] == "QUALIFIED" and high["basis"] == "BUSINESS_SCORE_METHOD:clinic_fit"
    assert lq.qualify({**COMPLETE, "score": 3, "scoreMethod": "clinic_fit"}, own)["state"] == "UNQUALIFIED"
    assert lq.qualify(COMPLETE, own, GOOD)["basis"] == "PROFESSIONAL_JUDGEMENT"  # a judgement needs no score
    assert lq.qualify(COMPLETE, own)["state"] == "QUALIFICATION_PENDING"  # and with neither, nothing is invented
    with pytest.raises(ValueError, match="SCORE_METHOD_INVALID"):
        lq.load_rules(business={"scoreMethods": {"x": {}}})


def test_a_raw_enquiry_count_never_substitutes_for_a_qualified_baseline():
    judged = {**COMPLETE, "judgement": GOOD}
    none = lq.qualified_baseline([{"buyingNeed": "x"}, {"phone": "1"}, COMPLETE], rules())
    assert none == {
        "state": "NOT_ESTABLISHED",
        "reasons": [lq.NO_QUALIFIED],
        "qualified": 0,
        "rawEnquiries": 3,
        "notYetAssessed": 3,
    }
    some = lq.qualified_baseline([judged, {"buyingNeed": "x"}, COMPLETE], rules())
    assert some["state"] == "ESTABLISHED" and some["qualified"] == 1 and some["rawEnquiries"] == 3 and some["notYetAssessed"] == 2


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
def test_a_signal_in_an_escalation_class_hands_the_enquiry_to_the_owner_even_over_a_judgement(signal, takeover):
    result = lq.qualify({**COMPLETE, "signals": [signal]}, rules(), GOOD)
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
    assert lq.slot_reply("09:00", []) == {"state": "NO_SLOT_AVAILABLE", "slots": [], "receipt": None, "handoff": True}


def test_the_default_rules_are_data_marked_unapproved():
    assert json.loads(lq.RULES_PATH.read_text())["status"] == "UNAPPROVED_ASSUMPTION_PENDING_QUALIFICATION"
    assert replace(lq.load_rules(), contact_required=False).contact_required is False


def test_unresolved_business_criteria_hold_the_enquiry_and_no_judgement_or_score_overrides_them():
    result = lq.qualify(COMPLETE, rules(), GOOD, unresolved=["conflicting:lead.mandatory_fields"])
    assert result["state"] == "NEEDS_INPUT" and result["reasons"] == [lq.CRITERIA_UNRESOLVED] and result["basis"] == "GOVERNANCE"
    assert result["missing"] == ["conflicting:lead.mandatory_fields"]
    assert lq.qualify(COMPLETE, rules(), GOOD)["state"] == "QUALIFIED"


def test_consent_facts_from_the_contact_card_are_stated_per_channel_and_never_a_verdict() -> None:
    """Authored with the implementation; executed in the consolidated verification phase (WC229-R037)."""
    from digital_marketing.skill_lead_management import _consent_facts

    live = {"consent": [{"channel": "WHATSAPP", "revoked": False}, {"channel": "EMAIL", "revoked": True}]}
    assert _consent_facts(live, "whatsapp") == ["consent_record_live"]
    assert _consent_facts(live, "email") == ["consent_record_revoked"]
    assert _consent_facts(live, "sms") == ["consent_none_recorded"]
    assert _consent_facts({}, "whatsapp") == [] and _consent_facts(None, "whatsapp") == []  # not served: unknown, no fact

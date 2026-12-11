# Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §1a U6 (WC219-R008 to WC219-R010)
# Constitutional basis: C-001, C-041, C-059, C-063

from __future__ import annotations

import pytest

from contracts.cde.foundation import CdeDenied
from digital_marketing.lead_management import (
    LEGAL_TRANSITIONS,
    TAKEOVER_CLASSES,
    LeadCaseVersion,
    LeadState,
)

# Section 7.5 of the lead contract, written out independently of the code under test.
CONTRACT_STATES = (
    "CAPTURED ACKNOWLEDGEMENT_PENDING SPAM INVALID DUPLICATE SUPPRESSED ACKNOWLEDGED ESCALATED EXPIRED "
    "QUALIFICATION_PENDING QUALIFIED UNQUALIFIED NEEDS_INPUT HUMAN_TAKEOVER ROUTING_PENDING NURTURE_PENDING "
    "ROUTED BOOKING_PENDING FAILED OUTCOME_UNKNOWN BOOKED HANDED_OFF NURTURING WON LOST NO_RESPONSE UNKNOWN_OUTCOME"
).split()
CONTRACT_EXITS = {
    "CAPTURED": "ACKNOWLEDGEMENT_PENDING SPAM INVALID DUPLICATE SUPPRESSED",
    "ACKNOWLEDGEMENT_PENDING": "ACKNOWLEDGED ESCALATED EXPIRED",
    "ACKNOWLEDGED": "QUALIFICATION_PENDING HUMAN_TAKEOVER SUPPRESSED",
    "QUALIFICATION_PENDING": "QUALIFIED UNQUALIFIED NEEDS_INPUT HUMAN_TAKEOVER",
    "QUALIFIED": "ROUTING_PENDING NURTURE_PENDING HUMAN_TAKEOVER",
    "ROUTING_PENDING": "ROUTED BOOKING_PENDING FAILED OUTCOME_UNKNOWN",
    "BOOKING_PENDING": "BOOKED HANDED_OFF FAILED OUTCOME_UNKNOWN",
    "NURTURE_PENDING": "NURTURING SUPPRESSED EXPIRED",
    "ROUTED": "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
    "BOOKED": "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
    "HANDED_OFF": "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
    "NURTURING": "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
}
NO_EXIT_STATES = ("ESCALATED", "EXPIRED", "FAILED", "HUMAN_TAKEOVER", "NEEDS_INPUT", "UNQUALIFIED", "OUTCOME_UNKNOWN")


def _lead(state: LeadState, classification: str | None = None) -> LeadCaseVersion:
    return LeadCaseVersion(
        "lead:1",
        1,
        state,
        "tenant:1",
        "relationship:1",
        "source:1",
        "campaign:1",
        "LEAD_CAPTURE",
        "consent:1",
        "suppression:1",
        "rules:1",
        classification,
    )


def test_lead_state_has_the_27_contract_names() -> None:
    assert sorted(s.value for s in LeadState) == sorted(CONTRACT_STATES)
    assert len(LeadState) == 27
    assert "EXISTING_CUSTOMER" not in {s.value for s in LeadState}
    # Both outcome names exist and are not merged (U6).
    assert {LeadState.OUTCOME_UNKNOWN.value, LeadState.UNKNOWN_OUTCOME.value} == {"OUTCOME_UNKNOWN", "UNKNOWN_OUTCOME"}


def test_takeover_class_machine_value_is_unsupported_domain() -> None:
    assert "UNSUPPORTED_DOMAIN" in TAKEOVER_CLASSES
    assert "UNSUPPORTED" not in TAKEOVER_CLASSES
    assert len(TAKEOVER_CLASSES) == 7


def test_transition_table_equals_contract_exactly() -> None:
    expected = {LeadState(k): frozenset(LeadState(v) for v in vs.split()) for k, vs in CONTRACT_EXITS.items()}
    assert LEGAL_TRANSITIONS == expected


@pytest.mark.parametrize(
    ("source", "target"),
    [
        (LeadState.CAPTURED, LeadState.ACKNOWLEDGED),
        (LeadState.QUALIFIED, LeadState.BOOKING_PENDING),
        (LeadState.QUALIFIED, LeadState.NURTURING),
        (LeadState.QUALIFIED, LeadState.BOOKED),
        (LeadState.NURTURING, LeadState.HUMAN_TAKEOVER),
        (LeadState.ROUTING_PENDING, LeadState.UNKNOWN_OUTCOME),
        (LeadState.BOOKING_PENDING, LeadState.UNKNOWN_OUTCOME),
    ],
)
def test_unlisted_transition_is_refused(source: LeadState, target: LeadState) -> None:
    with pytest.raises(CdeDenied, match="VERSION_CONFLICT"):
        _lead(source).transition(target)


def test_every_listed_transition_is_applied_and_versioned() -> None:
    for source, targets in LEGAL_TRANSITIONS.items():
        for target in targets:
            lead = _lead(source).transition(target)
            assert lead.state is target
            assert lead.version == 2


@pytest.mark.parametrize("state", [LeadState(name) for name in NO_EXIT_STATES])
def test_state_without_contract_exit_allows_no_transition(state: LeadState) -> None:
    assert state not in LEGAL_TRANSITIONS
    for target in LeadState:
        with pytest.raises(CdeDenied, match="VERSION_CONFLICT"):
            _lead(state).transition(target)


def test_suppression_needs_a_suppression_reference() -> None:
    lead = LeadCaseVersion("lead:2", 1, LeadState.CAPTURED, "t", "r", "s", None, "p", "c", "", "v")
    with pytest.raises(CdeDenied, match="SUPPRESSED"):
        lead.transition(LeadState.SUPPRESSED)


def test_takeover_class_only_allows_acknowledgement_or_takeover() -> None:
    lead = _lead(LeadState.CAPTURED, "UNSUPPORTED_DOMAIN").transition(LeadState.ACKNOWLEDGEMENT_PENDING)
    lead = lead.transition(LeadState.ACKNOWLEDGED)
    with pytest.raises(CdeDenied, match="AUTHORITY_DENIED"):
        lead.transition(LeadState.QUALIFICATION_PENDING)
    assert lead.transition(LeadState.HUMAN_TAKEOVER).state is LeadState.HUMAN_TAKEOVER

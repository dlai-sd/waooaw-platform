# Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (WC231-T13, T20)
# Constitutional basis: C-002, C-049, C-059
"""A corrected figure the owner was shown is disclosed with its reason; a figure never shown is not mentioned."""

from __future__ import annotations

from intelligence.correction_disclosure import Correction, corrections_from_chain, disclosures


def _correction(successor: str = "rc_2", reason: str = "the measurement window was wrong") -> Correction:
    return Correction("pr_1", "rc_1", successor, reason, "weekly_enquiries", "enquiries", 25.0, 15.0)


def test_a_figure_the_owner_was_shown_is_disclosed_with_the_old_and_new_value_and_the_reason() -> None:
    told = disclosures([_correction()], shown={"rc_1"})
    assert told == [
        {
            "metric": "weekly_enquiries",
            "unit": "enquiries",
            "was": 25.0,
            "now": 15.0,
            "reason": "the measurement window was wrong",
            "supersedes": "rc_1",
            "reconciliationId": "rc_2",
        }
    ]


def test_a_figure_never_shown_is_not_disclosed() -> None:
    assert disclosures([_correction()], shown=set()) == []
    assert disclosures([_correction()], shown={"rc_other"}) == []


def test_a_correction_is_disclosed_once_and_never_with_an_invented_reason() -> None:
    assert disclosures([_correction()], shown={"rc_1"}, already_disclosed={"rc_2"}) == []
    assert disclosures([_correction(reason="  ")], shown={"rc_1"}) == []


def test_corrections_are_read_only_from_a_complete_chain_record() -> None:
    reconciliations = {
        "rc_1": {"predictionId": "pr_1", "metric": "weekly_enquiries", "unit": "enquiries", "actual": 25},
        "rc_2": {"predictionId": "pr_1", "metric": "weekly_enquiries", "unit": "enquiries", "actual": 15},
    }
    links = [
        {"reconciliationId": "rc_2", "supersedesReconciliationId": "rc_1", "reason": "window was wrong"},
        {"reconciliationId": "rc_9", "supersedesReconciliationId": "rc_1", "reason": "unknown successor"},
    ]
    found = corrections_from_chain(links, reconciliations)
    assert [c.successor_reconciliation_id for c in found] == ["rc_2"]
    assert (found[0].original_value, found[0].corrected_value) == (25.0, 15.0)

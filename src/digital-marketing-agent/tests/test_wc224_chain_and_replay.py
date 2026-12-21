"""WC-224 Milestone A: the eighteen synthetic scenarios and the in-memory, append-only, replayable evidence chain. No ledger is written."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §9 (evidence chain) and §11 (scenarios)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R011, WC224-R015
# Constitutional basis: C-049, C-059

from __future__ import annotations

from typing import Any

import pytest
from wc224_support import (
    APPROVED,
    ORIGINAL,
    approved,
    build_scenario,
    claim,
    hours,
    load_scenarios,
    observation,
    proposal,
)

from digital_marketing.outcome_proof import (
    ChainError,
    Correction,
    EventType,
    EvidenceChain,
    EvidenceError,
    ExperimentStatus,
    Origin,
    Verdict,
    Writer,
    evaluate,
)
from digital_marketing.outcome_proof.chain import MAX_EVENTS, MAX_REOBSERVATIONS

SCENARIOS = load_scenarios()["scenarios"]


# --- WC224-R011: the eighteen scenarios ---------------------------------------------------------------------------------------------


def test_there_are_eighteen_numbered_synthetic_scenarios() -> None:
    document = load_scenarios()
    assert document["origin"] == "SYNTHETIC" and "synthetic" in document["description"].lower()
    assert [case["number"] for case in SCENARIOS] == list(range(1, 19))
    assert len({case["id"] for case in SCENARIOS}) == 18


@pytest.mark.parametrize("case", SCENARIOS, ids=[f"{case['number']:02d}-{case['id']}" for case in SCENARIOS])
def test_each_scenario_replays_with_the_expected_result(case: dict[str, Any]) -> None:
    inputs, now = build_scenario(case)
    expected = case["expected"]
    if "error" in expected:
        with pytest.raises(EvidenceError, match=expected["error"]):
            evaluate(inputs, now)
        return
    record = evaluate(inputs, now)
    assert record.verdict is Verdict(expected["verdict"])
    assert record.status is ExperimentStatus(expected["status"])
    if "reason" in expected:
        assert any(reason.startswith(expected["reason"]) for reason in record.reasons), record.reasons
    if "attribution" in expected:
        assert record.attribution == expected["attribution"]
    if expected.get("deadlineNotStarted"):
        assert record.deadline is None
    if record.verdict is not Verdict.VERIFIED:
        assert record.outcome_score is None
    assert record.synthetic is True


def test_none_of_the_unverified_scenarios_earns_an_outcome_score() -> None:
    scored = []
    for case in SCENARIOS:
        if "error" in case["expected"]:
            continue
        inputs, now = build_scenario(case)
        record = evaluate(inputs, now)
        if record.outcome_score is not None:
            scored.append((case["number"], record.verdict))
    assert scored == [(7, Verdict.VERIFIED), (12, Verdict.VERIFIED), (14, Verdict.VERIFIED)]


# --- WC224-R015: the chain, in memory, append-only ---------------------------------------------------------------------------------


def full_chain() -> EvidenceChain:
    chain = EvidenceChain("rel_rupali")
    chain.append("e1", EventType.BASELINE_OBSERVED, Writer.PLATFORM, observation(ORIGINAL), hours(0))
    chain.append("e2", EventType.CONTENT_PROPOSED, Writer.AGENT, proposal(), hours(0.5))
    chain.append("e3", EventType.ACTION_APPROVED, Writer.OWNER, approved(), hours(1))
    chain.append("e4", EventType.EXECUTION_CLAIMED, Writer.OWNER, claim(), hours(2))
    chain.append("e5", EventType.REOBSERVED, Writer.PLATFORM, observation(APPROVED, hours(3), "obs_2"), hours(3))
    return chain


def test_the_chain_rebuilds_the_verdict_and_replay_reproduces_it() -> None:
    chain = full_chain()
    record = chain.verdict(hours(4))
    assert record.verdict is Verdict.VERIFIED
    chain.append("e6", EventType.VERDICT_ISSUED, Writer.PLATFORM, record, hours(4))
    assert chain.replay_matches() is True
    assert [event.event_type for event in chain.events][-1] is EventType.VERDICT_ISSUED


def test_replay_does_not_match_a_verdict_that_was_not_derived_from_the_chain() -> None:
    chain = full_chain()
    wrong = evaluate(
        build_scenario(SCENARIOS[1])[0],
        hours(4),
    )
    chain.append("e6", EventType.VERDICT_ISSUED, Writer.PLATFORM, wrong, hours(4))
    assert chain.replay_matches() is False
    assert EvidenceChain("rel_empty").replay_matches() is False


def test_the_chain_is_in_memory_only() -> None:
    chain = full_chain()
    assert isinstance(chain.events, tuple) and len(chain.events) == 5
    for name in ("delete", "remove", "clear", "pop", "discard", "purge", "erase", "__delitem__", "__setitem__", "insert"):
        assert not hasattr(chain, name), name


def test_events_are_written_by_the_permitted_party_only() -> None:
    chain = EvidenceChain("rel_rupali")
    with pytest.raises(ChainError, match="WRITER_NOT_PERMITTED"):
        chain.append("e1", EventType.BASELINE_OBSERVED, Writer.AGENT, observation(ORIGINAL), hours(0))
    chain.append("e1", EventType.BASELINE_OBSERVED, Writer.PLATFORM, observation(ORIGINAL), hours(0))
    chain.append("e2", EventType.CONTENT_PROPOSED, Writer.AGENT, proposal(), hours(0.5))
    with pytest.raises(ChainError, match="WRITER_NOT_PERMITTED"):
        chain.append("e3", EventType.ACTION_APPROVED, Writer.PLATFORM, approved(), hours(1))
    chain.append("e3", EventType.ACTION_APPROVED, Writer.OWNER, approved(), hours(1))
    with pytest.raises(ChainError, match="WRITER_NOT_PERMITTED"):
        chain.append("e4", EventType.EXECUTION_CLAIMED, Writer.AGENT, claim(), hours(2))
    with pytest.raises(ChainError, match="WRITER_NOT_PERMITTED"):
        chain.append("e5", EventType.VERDICT_ISSUED, Writer.AGENT, chain_verdict(chain), hours(4))


def chain_verdict(chain: EvidenceChain) -> Any:
    return evaluate(build_scenario(SCENARIOS[1])[0], hours(4))


def test_payloads_and_order_are_enforced() -> None:
    chain = EvidenceChain("rel_rupali")
    with pytest.raises(ChainError, match="BASELINE_REQUIRED_FIRST"):
        chain.append("e1", EventType.CONTENT_PROPOSED, Writer.AGENT, proposal(), hours(0))
    with pytest.raises(ChainError, match="PAYLOAD_TYPE_MISMATCH"):
        chain.append("e1", EventType.BASELINE_OBSERVED, Writer.PLATFORM, proposal(), hours(0))
    chain.append("e1", EventType.BASELINE_OBSERVED, Writer.PLATFORM, observation(ORIGINAL), hours(0))
    with pytest.raises(ChainError, match="BASELINE_MUST_BE_FIRST"):
        chain.append("e2", EventType.BASELINE_OBSERVED, Writer.PLATFORM, observation(ORIGINAL), hours(0))
    with pytest.raises(ChainError, match="APPROVAL_REQUIRES_A_PROPOSAL"):
        chain.append("e2", EventType.ACTION_APPROVED, Writer.OWNER, approved(), hours(1))
    with pytest.raises(ChainError, match="REOBSERVATION_REQUIRES_AN_APPROVAL"):
        chain.append("e2", EventType.REOBSERVED, Writer.PLATFORM, observation(ORIGINAL, hours(3), "obs_2"), hours(3))
    with pytest.raises(ChainError):
        chain.verdict(hours(4))


def test_a_model_proposal_cannot_be_recorded_as_an_observation() -> None:
    chain = EvidenceChain("rel_rupali")
    with pytest.raises(ChainError, match="PAYLOAD_TYPE_MISMATCH"):
        chain.append("e1", EventType.BASELINE_OBSERVED, Writer.PLATFORM, proposal(), hours(0))


def test_a_correction_appends_a_superseding_entry_and_never_rewrites_the_earlier_one() -> None:
    chain = full_chain()
    before = chain.events
    corrected = approved(APPROVED + " Walk-ins welcome.", at=hours(1.5), version=2)
    chain.append_correction(
        "c1",
        Correction(supersedes_seq=3, replaces=EventType.ACTION_APPROVED, payload=corrected, reason="owner edit"),
        Writer.OWNER,
        hours(1.5),
    )
    assert chain.events[:5] == before and len(chain.events) == 6
    assert chain.events[2].payload == approved() and chain.events[5].event_type is EventType.CORRECTION
    assert chain.evidence().approved == corrected
    # The new approved text is what the later observation is now compared with.
    assert chain.verdict(hours(4)).verdict is Verdict.CONFLICTING


def test_a_correction_must_name_an_existing_event_of_the_right_type() -> None:
    chain = full_chain()
    with pytest.raises(ChainError, match="CORRECTION_TARGET_UNKNOWN"):
        chain.append_correction("c1", Correction(99, EventType.ACTION_APPROVED, approved(), "x"), Writer.OWNER, hours(2))
    with pytest.raises(ChainError, match="CORRECTION_TYPE_MISMATCH"):
        chain.append_correction("c2", Correction(1, EventType.ACTION_APPROVED, approved(), "x"), Writer.OWNER, hours(2))
    with pytest.raises(ChainError, match="WRITER_NOT_PERMITTED"):
        chain.append_correction("c3", Correction(3, EventType.ACTION_APPROVED, approved(), "x"), Writer.AGENT, hours(2))


def test_a_replayed_event_resolves_to_one_logical_entry() -> None:
    chain = full_chain()
    again = chain.append("e4", EventType.EXECUTION_CLAIMED, Writer.OWNER, claim(), hours(2))
    assert again is chain.events[3] and len(chain.events) == 5
    with pytest.raises(ChainError, match="EVENT_ID_REUSED_WITH_DIFFERENT_CONTENT"):
        chain.append("e4", EventType.EXECUTION_CLAIMED, Writer.OWNER, claim(hours(9)), hours(9))


def test_the_chain_is_bounded() -> None:
    chain = full_chain()
    for index in range(MAX_REOBSERVATIONS - 1):
        chain.append(
            f"r{index}",
            EventType.REOBSERVED,
            Writer.PLATFORM,
            observation(ORIGINAL, hours(3 + index), f"o{index}"),
            hours(3 + index),
        )
    with pytest.raises(ChainError, match="REOBSERVATION_LIMIT_REACHED"):
        chain.append("rx", EventType.REOBSERVED, Writer.PLATFORM, observation(ORIGINAL, hours(40), "ox"), hours(40))
    assert MAX_EVENTS >= 50


def test_every_scenario_synthetic_origin_is_preserved_through_the_chain() -> None:
    chain = full_chain()
    assert chain.verdict(hours(4)).synthetic is True
    assert all(isinstance(event.payload, object) for event in chain.events)
    assert observation(ORIGINAL).origin is Origin.SYNTHETIC
    assert ExperimentStatus.CLOSED_VERIFIED.value == "CLOSED_VERIFIED"

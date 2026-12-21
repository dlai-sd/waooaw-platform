"""WC-224 Milestone A: the deterministic verdict logic, the deadline, the experiment status, the outcome score and attribution."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §8 (verdict logic)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R008, R009, R010, R012, R032
# Constitutional basis: C-049, C-059

from __future__ import annotations

from datetime import timedelta

import pytest
from wc224_support import (
    APPROVED,
    ORIGINAL,
    approved,
    claim,
    context,
    evidence,
    hours,
    observation,
    raw_observation,
    target,
)

from digital_marketing.outcome_proof import (
    UNATTRIBUTED,
    ActorEvidence,
    Diagnostic,
    EvidenceError,
    ExperimentStatus,
    NonExecutionEvidence,
    ProviderRejection,
    Verdict,
    VerdictRecord,
    evaluate,
)
from digital_marketing.outcome_proof.verdict import DIAGNOSTIC_LABEL, OBSERVATION_DEADLINE, OutcomeScore


def verdict(later: tuple = (), now: float = 4, **changes: object) -> VerdictRecord:
    return evaluate(evidence(later=later, **changes), hours(now))


def seen(text: str, at: float = 3, **changes: object):
    return observation(text, hours(at), "obs_2", **changes)


# --- WC224-R008: every row of the verdict table ------------------------------------------------------------------------------------


def test_approved_text_publicly_visible_is_verified() -> None:
    record = verdict((seen(APPROVED),))
    assert record.verdict is Verdict.VERIFIED and record.status is ExperimentStatus.CLOSED_VERIFIED
    assert record.outcome_score is not None and record.verified_at == hours(3)


def test_unchanged_original_is_never_conflicting() -> None:
    record = verdict((seen(ORIGINAL),))
    assert record.verdict is Verdict.INDETERMINATE and "STILL_SHOWS_ORIGINAL" in record.reasons
    assert record.attribution is None


def test_a_valid_comparable_observation_of_other_text_is_conflicting() -> None:
    record = verdict((seen("Makeup artist. Book now."),))
    assert record.verdict is Verdict.CONFLICTING and record.status is ExperimentStatus.CLOSED_CONFLICTING
    assert record.attribution == UNATTRIBUTED


def test_a_stale_cache_never_becomes_conflicting_or_not_verified_alone() -> None:
    stale = seen("Makeup artist. Book now.", context=context(retrieved_at=hours(3), cache_stale_suspected=True))
    record = verdict((stale,))
    assert record.verdict is Verdict.INDETERMINATE and "STALE_CACHE_SUSPECTED" in record.reasons
    assert record.outcome_score is None


def test_an_unrelated_condition_has_no_effect_on_the_verdict() -> None:
    plain = verdict((seen(APPROVED),))
    changed = verdict((seen(APPROVED, context=context(retrieved_at=hours(3), response_status=304, cache_conditions="HIT")),))
    assert (
        (plain.verdict, plain.status) == (changed.verdict, changed.status) == (Verdict.VERIFIED, ExperimentStatus.CLOSED_VERIFIED)
    )


def test_content_only_in_the_raw_server_response_is_not_verified() -> None:
    record = verdict((raw_observation(APPROVED, hours(3)),))
    assert record.verdict is Verdict.INDETERMINATE
    assert "NOT_ANONYMOUS_RENDERED_VIEW" in record.reasons and record.outcome_score is None


def test_a_forced_cache_bypass_is_not_an_ordinary_visitor() -> None:
    record = verdict((seen(APPROVED, context=context(retrieved_at=hours(3), cache_bypass=True)),))
    assert record.verdict is Verdict.INDETERMINATE and "CACHE_BYPASS_NOT_ORDINARY_VISITOR" in record.reasons


def test_non_comparable_context_is_indeterminate_even_when_the_text_matches() -> None:
    record = verdict((seen(APPROVED, context=context(retrieved_at=hours(3), viewport="390x844")),))
    assert record.verdict is Verdict.INDETERMINATE
    assert any(reason.startswith("CONTEXT_NOT_COMPARABLE") for reason in record.reasons)


def test_an_observation_before_the_approval_cannot_verify_it() -> None:
    record = verdict((seen(APPROVED, at=0.5),))
    assert record.verdict is Verdict.INDETERMINATE and "OBSERVATION_BEFORE_APPROVAL_IGNORED" in record.reasons


def test_the_latest_valid_observation_decides() -> None:
    earlier = seen(ORIGINAL, at=3)
    later = observation(APPROVED, hours(5), "obs_3")
    assert verdict((earlier, later), now=6).verdict is Verdict.VERIFIED
    assert (
        verdict((observation(APPROVED, hours(3), "obs_2"), observation(ORIGINAL, hours(5), "obs_3")), now=6).verdict
        is Verdict.INDETERMINATE
    )


def test_affirmative_non_execution_and_provider_rejection_are_not_verified() -> None:
    nothing = verdict((), with_claim=False, non_execution=NonExecutionEvidence(hours(3), "deployment_log"))
    rejected = verdict((seen(ORIGINAL),), provider_rejection=ProviderRejection(hours(3), "provider_review"))
    for record in (nothing, rejected):
        assert record.verdict is Verdict.NOT_VERIFIED and record.status is ExperimentStatus.CLOSED_NOT_VERIFIED
        assert record.outcome_score is None


def test_what_the_page_shows_beats_a_stale_claim_of_rejection_only_when_it_shows_the_approved_text() -> None:
    record = verdict((seen(APPROVED),), provider_rejection=ProviderRejection(hours(2), "provider_review"))
    assert record.verdict is Verdict.VERIFIED


def test_the_verdict_is_deterministic_and_does_not_mutate_its_inputs() -> None:
    inputs = evidence(later=(seen(APPROVED),))
    assert evaluate(inputs, hours(4)) == evaluate(inputs, hours(4))
    assert inputs == evidence(later=(seen(APPROVED),))


def test_too_many_verification_observations_are_refused() -> None:
    with pytest.raises(EvidenceError, match="too many"):
        verdict(tuple(seen(ORIGINAL, at=3 + index) for index in range(9)), now=20)


# --- WC224-R009: only VERIFIED earns an outcome score; diagnostics are labelled ------------------------------------------------


@pytest.mark.parametrize(
    "later",
    [(), (seen(ORIGINAL),), (seen("Other words."),), (raw_observation(APPROVED, hours(3)),)],
)
def test_only_verified_earns_an_outcome_score(later: tuple) -> None:
    record = verdict(later)
    assert record.verdict is not Verdict.VERIFIED and record.outcome_score is None


def test_a_record_cannot_carry_a_score_without_a_verified_verdict() -> None:
    with pytest.raises(EvidenceError, match="only VERIFIED"):
        VerdictRecord(
            verdict=Verdict.INDETERMINATE,
            status=ExperimentStatus.AWAITING_VERIFICATION,
            reasons=(),
            attribution=None,
            verified_at=None,
            deadline=None,
            outcome_score=OutcomeScore(verified_at=hours(3), basis="x", synthetic=True),
            observation_ids=(),
            synthetic=True,
        )


def test_diagnostics_are_labelled_and_never_the_outcome() -> None:
    health = Diagnostic("site_health", 72.0)
    assert health.label == DIAGNOSTIC_LABEL
    with pytest.raises(EvidenceError):
        Diagnostic("site_health", 72.0, label="outcome")
    record = verdict((seen(ORIGINAL),), diagnostics=(health,))
    assert record.diagnostics == (health,) and record.outcome_score is None
    with pytest.raises(EvidenceError):
        VerdictRecord(**{**record.__dict__, "diagnostics": ({"name": "x"},)})


# --- WC224-R010: the seven-day deadline and the experiment status ----------------------------------------------------------------


def test_the_deadline_is_seven_calendar_days_from_the_owner_claim() -> None:
    assert OBSERVATION_DEADLINE == timedelta(days=7)
    record = verdict((seen(ORIGINAL),))
    assert record.deadline == hours(2) + timedelta(days=7)


def test_no_claim_means_the_deadline_has_not_started() -> None:
    record = verdict((seen(ORIGINAL),), with_claim=False)
    assert record.deadline is None and record.status is ExperimentStatus.AWAITING_EXECUTION_CLAIM
    assert "NO_EXECUTION_CLAIM" in record.reasons


def test_expiry_leaves_the_verdict_unchanged_and_sets_the_status() -> None:
    deadline = claim().claimed_at + timedelta(days=7)
    on_the_day = evaluate(evidence(later=(seen(ORIGINAL),)), deadline)
    after = evaluate(evidence(later=(seen(ORIGINAL),)), deadline + timedelta(seconds=1))
    assert on_the_day.status is ExperimentStatus.AWAITING_VERIFICATION
    assert after.status is ExperimentStatus.DEADLINE_EXPIRED_UNRESOLVED and after.status.label == "deadline expired, unresolved"
    assert on_the_day.verdict is after.verdict is Verdict.INDETERMINATE
    assert after.outcome_score is None


def test_expiry_alone_never_yields_verified_but_a_later_observation_of_the_approved_text_still_does() -> None:
    late = evaluate(evidence(later=(observation(APPROVED, hours(200), "obs_9"),)), hours(201))
    assert late.verdict is Verdict.VERIFIED and late.status is ExperimentStatus.CLOSED_VERIFIED
    none = evaluate(evidence(later=()), hours(500))
    assert none.verdict is Verdict.INDETERMINATE and none.status is ExperimentStatus.DEADLINE_EXPIRED_UNRESOLVED


def test_the_experiment_status_is_separate_from_the_verdict() -> None:
    assert {status.name for status in ExperimentStatus} >= {"DEADLINE_EXPIRED_UNRESOLVED", "AWAITING_EXECUTION_CLAIM"}
    assert "INDETERMINATE" not in {status.name for status in ExperimentStatus}


# --- WC224-R012: VERIFIED is timestamped and never says the content stays true -----------------------------------------------------


def test_verified_carries_its_observation_time_and_makes_no_lasting_claim() -> None:
    record = verdict((seen(APPROVED, at=3.5),))
    statement = record.timestamped_statement()
    assert record.verified_at == hours(3.5) and hours(3.5).isoformat() in statement
    for word in ("remain", "still true", "permanent", "forever", "always", "guarantee"):
        assert word not in statement.lower()
    assert "VERIFIED" not in verdict((seen(ORIGINAL),)).timestamped_statement().replace("not verified", "")


# --- WC224-R032: mismatch and attribution are separate facts -------------------------------------------------------------------------


def test_a_mismatch_alone_never_attributes_a_change() -> None:
    record = verdict((seen("Makeup artist. Book now."),))
    assert record.verdict is Verdict.CONFLICTING and record.attribution == "UNATTRIBUTED"


def test_attribution_needs_evidence_that_identifies_the_actor() -> None:
    record = verdict((seen("Makeup artist. Book now."),), actor_evidence=ActorEvidence("web_agency_editor", "deployment_log"))
    assert record.attribution == "web_agency_editor"
    with pytest.raises(EvidenceError):
        ActorEvidence("web_agency_editor", "")


def test_attribution_is_only_ever_set_on_a_conflicting_verdict() -> None:
    evidence_with_actor = {"actor_evidence": ActorEvidence("someone", "log")}
    assert verdict((seen(APPROVED),), **evidence_with_actor).attribution is None
    assert verdict((seen(ORIGINAL),), **evidence_with_actor).attribution is None


def test_conditions_that_differ_are_reported_for_a_target_change_too() -> None:
    other = seen(APPROVED, target=target(extraction_method="innerText"))
    record = verdict((other,))
    assert record.verdict is Verdict.INDETERMINATE
    assert any("extraction_method" in reason for reason in record.reasons)
    assert approved().text == APPROVED


def test_an_observation_later_than_the_verdict_time_is_refused() -> None:
    with pytest.raises(EvidenceError, match="OBSERVATION_AFTER_NOW"):
        verdict((seen(APPROVED, at=9),), now=4)

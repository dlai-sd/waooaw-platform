"""WC-224 Milestone A: the observation record, source capability, target identity, evidence kinds and the approval digest."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §3 to §5 and §12
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R001 to R005, WC224-R007, WC224-R016, WC224-R031
# Constitutional basis: C-049, C-059, C-062

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from wc224_support import (
    APPROVED,
    ORIGINAL,
    ROOT,
    T0,
    approved,
    claim,
    context,
    evidence,
    hours,
    observation,
    proposal,
    raw_context,
    raw_observation,
    target,
)

from digital_marketing.outcome_proof import (
    ApprovedTarget,
    EvidenceError,
    EvidenceKind,
    ExperimentEvidence,
    Observation,
    ObservationKind,
    Origin,
    Session,
    SyntheticEvidenceError,
    TargetIdentity,
    UntrustedText,
    Verdict,
    claim_customer_outcome_proof,
    digest_of,
    evaluate,
)
from digital_marketing.outcome_proof.capability import (
    GOOGLE_PLACE_PUBLIC,
    UNVERIFIED_DECLARATION,
    CapabilityError,
    SourceClass,
    VisibilityClass,
    evaluate_replay_fixture,
)
from digital_marketing.outcome_proof.observation import (
    ObservationError,
    context_differences,
    ensure_observation_evidence,
    viewport_class,
)
from digital_marketing.outcome_proof.target import identity_mismatches


# --- WC224-R001: the observation record and its version rules --------------------------------------------------------------


def test_website_observation_needs_no_api_version_and_never_invents_one() -> None:
    record = observation(ORIGINAL)
    assert record.api_version is None and record.source_is_api is False
    with pytest.raises(ObservationError, match="API_VERSION_NOT_APPLICABLE"):
        observation(ORIGINAL, api_version="v1")


def api_observation(**changes: Any) -> Observation:
    values: dict[str, Any] = {
        "observation_id": "obs_api",
        "kind": ObservationKind.PUBLIC_API_RESULT,
        "provider": "google.place_public",
        "adapter_version": "synthetic-1",
        "renderer": None,
        "api_version": "v1",
        "source_is_api": True,
        "field": "name",
        "source_class": SourceClass.PUBLIC_PLACE_DATA,
        "visibility_class": VisibilityClass.ANONYMOUS_PUBLIC_VIEW,
        "observed_at": T0,
        "target": target(),
        "context": raw_context(rendering_method="API"),
        "content": UntrustedText("Rupali Bridal Studio"),
        "origin": Origin.SYNTHETIC,
    }
    values.update(changes)
    return Observation(**values)


def test_an_api_source_requires_its_api_version() -> None:
    assert api_observation().api_version == "v1"
    with pytest.raises(EvidenceError):
        api_observation(api_version=None)


@pytest.mark.parametrize("name", ["observation_id", "provider", "adapter_version", "field"])
def test_a_record_missing_an_applicable_field_is_refused(name: str) -> None:
    with pytest.raises(EvidenceError):
        observation(ORIGINAL, **{name: ""})


def test_a_rendered_observation_names_its_renderer() -> None:
    with pytest.raises(EvidenceError):
        observation(ORIGINAL, renderer=None)
    assert raw_observation(ORIGINAL, T0).renderer is None


def test_every_record_carries_target_context_time_and_origin() -> None:
    record = observation(ORIGINAL)
    assert record.target.locator and record.context.browser_family and record.observed_at == T0
    assert record.origin is Origin.SYNTHETIC
    with pytest.raises(TypeError):
        Observation(observation_id="x")  # type: ignore[call-arg]


def test_times_must_carry_a_zone() -> None:
    with pytest.raises(EvidenceError):
        observation(ORIGINAL, observed_at=T0.replace(tzinfo=None))


def test_an_anonymous_public_view_needs_an_anonymous_session() -> None:
    with pytest.raises(ObservationError, match="KIND_CONTEXT_MISMATCH"):
        observation(ORIGINAL, context=context(session=Session.AUTHENTICATED))


# --- WC224-R002: a result stays inside its declared source capability -------------------------------------------------------


def test_a_field_outside_the_declared_capability_is_refused() -> None:
    with pytest.raises(CapabilityError, match="FIELD_NOT_IN_CAPABILITY"):
        observation(ORIGINAL, field="description")
    with pytest.raises(CapabilityError, match="SOURCE_NOT_DECLARED"):
        observation(ORIGINAL, provider="site.undeclared")


def test_the_declaration_and_the_record_must_agree_on_classes() -> None:
    with pytest.raises(ObservationError, match="CLASS_MISMATCH"):
        observation(ORIGINAL, source_class=SourceClass.OWNER_STATED)


def test_the_existing_skill_1b_day_7_fixture_is_a_recorded_finding_and_is_never_edited() -> None:
    path = ROOT / "tests" / "fixtures" / "dma-mesh" / "skill-1b-day-7-recheck.json"
    before = path.read_bytes()
    finding = evaluate_replay_fixture(path, "google.place_public", GOOGLE_PLACE_PUBLIC)
    assert path.read_bytes() == before
    assert set(finding.unsupported) == {"description", "services", "photo_count", "cover_photo"}
    assert finding.declaration_status == UNVERIFIED_DECLARATION and finding.operative is False
    assert finding.fixture == "skill-1b-day-7-recheck.json"


# --- WC224-R003: four kinds of evidence that never interchange ---------------------------------------------------------------


def test_a_model_proposal_is_refused_as_observation_evidence() -> None:
    with pytest.raises(EvidenceError, match="NOT_OBSERVATION_EVIDENCE: MODEL_OUTPUT"):
        ensure_observation_evidence(proposal())
    with pytest.raises(EvidenceError, match="NOT_OBSERVATION_EVIDENCE: OWNER_CLAIM"):
        ensure_observation_evidence(claim())
    with pytest.raises(EvidenceError, match="NOT_OBSERVATION_EVIDENCE"):
        evaluate(evidence(later=(proposal(),)), hours(4))  # type: ignore[arg-type]


def test_the_evidence_kinds_map_to_the_experiment() -> None:
    assert proposal().evidence_kind is EvidenceKind.MODEL_OUTPUT
    assert claim().evidence_kind is EvidenceKind.OWNER_CLAIM
    assert raw_observation(ORIGINAL, T0).evidence_kind is EvidenceKind.PROVIDER_PUBLIC_RESULT
    assert observation(ORIGINAL).evidence_kind is EvidenceKind.CONSUMER_FACING_RECORD
    rendered = observation(
        ORIGINAL,
        kind=ObservationKind.RENDERED_DOM,
        provider="site.rendered_dom",
        visibility_class=VisibilityClass.OWNER_AUTHORISED_VIEW,
    )
    assert rendered.evidence_kind is EvidenceKind.PROVIDER_PUBLIC_RESULT


def test_a_verdict_is_never_derived_from_a_model_output_or_an_owner_claim_alone() -> None:
    record = evaluate(evidence(later=()), hours(4))
    assert record.verdict is Verdict.INDETERMINATE and record.outcome_score is None
    assert "NO_VERIFICATION_OBSERVATION" in record.reasons
    raw_only = evaluate(evidence(later=(raw_observation(APPROVED, hours(3)),)), hours(4))
    assert raw_only.verdict is not Verdict.VERIFIED


# --- WC224-R004 and R005: exact texts, the approval digest, no change ---------------------------------------------------------


def test_the_approved_text_is_fixed_by_digest_and_a_change_is_a_new_approval() -> None:
    first = approved(APPROVED, version=1)
    assert first.digest == digest_of(APPROVED) and first.digest.startswith("sha256:")
    second = approved(APPROVED + " Walk-ins welcome.", version=2)
    assert second.digest != first.digest and second.version == 2
    with pytest.raises(EvidenceError, match="new approval"):
        ApprovedTarget(text="a different text", digest=first.digest, approved_at=hours(1), version=1, approver_ref="owner")
    with pytest.raises(EvidenceError):
        replace(first, text="tampered")


def test_texts_are_stored_exactly_as_given() -> None:
    text = "  First line\r\nSecond line  \r\n"
    assert approved(text).text == text
    assert observation(text).content.as_data() == text
    assert observation(text).text == text


def test_original_equal_to_approved_is_no_change_and_no_outcome_is_eligible() -> None:
    record = evaluate(evidence(original=observation(APPROVED), later=()), hours(4))
    assert record.verdict is Verdict.NO_CHANGE and record.outcome_score is None
    assert "ORIGINAL_EQUALS_APPROVED" in record.reasons
    with pytest.raises(EvidenceError):
        claim_customer_outcome_proof(record)


# --- WC224-R007: the observation context and comparability ---------------------------------------------------------------------


def test_viewport_classes() -> None:
    assert (viewport_class("1280x800"), viewport_class("800x600"), viewport_class("390x844")) == ("DESKTOP", "TABLET", "MOBILE")
    with pytest.raises(ObservationError):
        viewport_class("wide")


def test_non_comparable_contexts_are_named() -> None:
    base = context()
    assert context_differences(base, context(retrieved_at=hours(5), response_status=304, cache_conditions="HIT")) == ()
    assert context_differences(base, context(viewport="390x844")) == ("viewport_class",)
    assert context_differences(base, context(browser_family="firefox")) == ("browser_family",)
    assert context_differences(base, context(rendering_method="RAW_HTTP")) == ("rendering_method",)
    assert context_differences(base, context(session=Session.AUTHENTICATED)) == ("session",)
    assert context_differences(base, context(cache_bypass=True)) == ("cache_bypass",)


def test_no_cache_bypass_is_ever_required_and_cache_conditions_are_recorded() -> None:
    with pytest.raises(EvidenceError):
        context(cache_conditions="")
    assert context().cache_bypass is False


# --- WC224-R031: the target field identity ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["page_url", "locator", "field_meaning", "extraction_method", "extraction_method_version"])
def test_every_element_of_the_target_identity_is_required(name: str) -> None:
    with pytest.raises(EvidenceError):
        target(**{name: ""})


def test_the_page_url_is_an_ordinary_public_url() -> None:
    with pytest.raises(EvidenceError):
        target(page_url="ftp://rupali.example/about")
    with pytest.raises(EvidenceError):
        target(page_url="https://owner:secret@rupali.example/about")


def test_identity_differences_are_reported_part_by_part() -> None:
    assert identity_mismatches(target(), target()) == ()
    assert identity_mismatches(target(), target(locator="footer p", extraction_method_version="2")) == (
        "locator",
        "extraction_method_version",
    )
    assert isinstance(target(), TargetIdentity)


def test_a_changed_target_identity_makes_the_comparison_indeterminate() -> None:
    changed = observation(APPROVED, hours(3), "obs_2", target=target(locator="footer p"))
    record = evaluate(evidence(later=(changed,)), hours(4))
    assert record.verdict is Verdict.INDETERMINATE and record.outcome_score is None
    assert any(reason.startswith("TARGET_IDENTITY_MISMATCH") for reason in record.reasons)


# --- WC224-R016: synthetic evidence is never customer outcome proof ---------------------------------------------------------------


def test_every_observation_must_say_whether_it_is_synthetic() -> None:
    values: dict[str, Any] = {}
    with pytest.raises(TypeError):
        Observation(**values)  # type: ignore[arg-type]
    assert observation(ORIGINAL).origin is Origin.SYNTHETIC


def test_a_synthetic_verified_result_cannot_be_claimed_as_customer_proof() -> None:
    verified = evaluate(evidence(later=(observation(APPROVED, hours(3), "obs_2"),)), hours(4))
    assert verified.verdict is Verdict.VERIFIED and verified.synthetic is True and verified.outcome_score is not None
    assert verified.outcome_score.synthetic is True
    with pytest.raises(SyntheticEvidenceError):
        claim_customer_outcome_proof(verified)


def test_a_live_verified_result_can_be_claimed() -> None:
    live = ExperimentEvidence(
        original=observation(ORIGINAL, origin=Origin.LIVE),
        approved=approved(),
        execution_claim=claim(),
        observations=(observation(APPROVED, hours(3), "obs_2", origin=Origin.LIVE),),
    )
    record = evaluate(live, hours(4))
    assert record.verdict is Verdict.VERIFIED and record.synthetic is False
    assert claim_customer_outcome_proof(record).verified_at == hours(3)

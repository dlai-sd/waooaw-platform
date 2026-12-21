"""The deterministic verdict logic: verdicts, attribution, the seven-day deadline, the experiment status and the outcome score."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §7 (comparison) and §8 (verdict logic)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R008, WC224-R009, WC224-R010, WC224-R012, WC224-R016, WC224-R032
# Constitutional basis: C-049, C-059, C-062

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from .compare import texts_equal
from .evidence import (
    ActorEvidence,
    ApprovedTarget,
    EvidenceError,
    NonExecutionEvidence,
    ObservationKind,
    OwnerExecutionClaim,
    ProviderPending,
    ProviderRejection,
    SyntheticEvidenceError,
    require_aware,
)
from .observation import Observation, Origin, Session, context_differences, ensure_observation_evidence
from .target import identity_mismatches

OBSERVATION_DEADLINE = timedelta(days=7)
MAX_VERIFICATION_OBSERVATIONS = 8
UNATTRIBUTED = "UNATTRIBUTED"
DIAGNOSTIC_LABEL = "WAOOAW-calculated diagnostic"


class Verdict(StrEnum):
    VERIFIED = "VERIFIED"
    NOT_VERIFIED = "NOT_VERIFIED"
    INDETERMINATE = "INDETERMINATE"
    CONFLICTING = "CONFLICTING"
    NO_CHANGE = "NO_CHANGE"


class ExperimentStatus(StrEnum):
    """The experiment's status is separate from the verdict. An expired deadline never changes the verdict."""

    AWAITING_EXECUTION_CLAIM = "AWAITING_EXECUTION_CLAIM"
    AWAITING_VERIFICATION = "AWAITING_VERIFICATION"
    DEADLINE_EXPIRED_UNRESOLVED = "DEADLINE_EXPIRED_UNRESOLVED"
    CLOSED_VERIFIED = "CLOSED_VERIFIED"
    CLOSED_NOT_VERIFIED = "CLOSED_NOT_VERIFIED"
    CLOSED_CONFLICTING = "CLOSED_CONFLICTING"
    CLOSED_NO_CHANGE = "CLOSED_NO_CHANGE"

    @property
    def label(self) -> str:
        return (
            "deadline expired, unresolved"
            if self is ExperimentStatus.DEADLINE_EXPIRED_UNRESOLVED
            else self.value.lower().replace("_", " ")
        )


@dataclass(frozen=True)
class Diagnostic:
    """A score WAOOAW calculated itself. It is labelled as such and can never be the outcome."""

    name: str
    value: float
    label: str = DIAGNOSTIC_LABEL

    def __post_init__(self) -> None:
        if self.label != DIAGNOSTIC_LABEL:
            raise EvidenceError("a diagnostic must carry the WAOOAW-calculated diagnostic label")


@dataclass(frozen=True)
class OutcomeScore:
    """The only outcome score: the approved text was publicly visible when WAOOAW looked. Binary, and only for VERIFIED."""

    verified_at: datetime
    basis: str
    synthetic: bool
    value: int = 1


@dataclass(frozen=True)
class ExperimentEvidence:
    """Everything the verdict is derived from. Nothing here is a model output."""

    original: Observation
    approved: ApprovedTarget
    execution_claim: OwnerExecutionClaim | None = None
    observations: tuple[Observation, ...] = ()
    provider_rejection: ProviderRejection | None = None
    provider_pending: ProviderPending | None = None
    non_execution: NonExecutionEvidence | None = None
    actor_evidence: ActorEvidence | None = None
    diagnostics: tuple[Diagnostic, ...] = ()


@dataclass(frozen=True)
class VerdictRecord:
    verdict: Verdict
    status: ExperimentStatus
    reasons: tuple[str, ...]
    attribution: str | None
    verified_at: datetime | None
    deadline: datetime | None
    outcome_score: OutcomeScore | None
    observation_ids: tuple[str, ...]
    synthetic: bool
    diagnostics: tuple[Diagnostic, ...] = ()

    def __post_init__(self) -> None:
        if self.outcome_score is not None and self.verdict is not Verdict.VERIFIED:
            raise EvidenceError("only VERIFIED earns an outcome score")
        if not all(isinstance(item, Diagnostic) for item in self.diagnostics):
            raise EvidenceError("diagnostics must be labelled Diagnostic records")

    def timestamped_statement(self) -> str:
        """What was true when WAOOAW looked. VERIFIED never claims the content stays true afterwards."""
        if self.verdict is Verdict.VERIFIED and self.verified_at is not None:
            return f"VERIFIED at {self.verified_at.isoformat()}: the approved text was publicly visible when observed"
        return f"{self.verdict.value}: not verified at the last observation"


def claim_customer_outcome_proof(record: VerdictRecord) -> OutcomeScore:
    """Customer outcome proof is never a synthetic result and never anything but VERIFIED."""
    if record.outcome_score is None:
        raise EvidenceError("no outcome score: the verdict is not VERIFIED")
    if record.synthetic:
        raise SyntheticEvidenceError("a synthetic result is not customer outcome proof")
    return record.outcome_score


def _invalid_reasons(original: Observation, latest: Observation) -> list[str]:
    """Why the latest observation cannot support VERIFIED or CONFLICTING (the definition of publicly visible)."""
    reasons: list[str] = []
    if latest.kind is not ObservationKind.ANONYMOUS_PUBLIC_VIEW:
        reasons.append("NOT_ANONYMOUS_RENDERED_VIEW")
    if latest.context.session is not Session.ANONYMOUS:
        reasons.append("NOT_ANONYMOUS_SESSION")
    if latest.context.cache_bypass:
        reasons.append("CACHE_BYPASS_NOT_ORDINARY_VISITOR")
    mismatched = identity_mismatches(original.target, latest.target)
    if mismatched:
        reasons.append("TARGET_IDENTITY_MISMATCH:" + ",".join(mismatched))
    differences = context_differences(original.context, latest.context)
    if differences:
        reasons.append("CONTEXT_NOT_COMPARABLE:" + ",".join(differences))
    return reasons


def _status_for(
    verdict: Verdict, claim: OwnerExecutionClaim | None, deadline: datetime | None, now: datetime
) -> ExperimentStatus:
    closed = {
        Verdict.VERIFIED: ExperimentStatus.CLOSED_VERIFIED,
        Verdict.NOT_VERIFIED: ExperimentStatus.CLOSED_NOT_VERIFIED,
        Verdict.CONFLICTING: ExperimentStatus.CLOSED_CONFLICTING,
        Verdict.NO_CHANGE: ExperimentStatus.CLOSED_NO_CHANGE,
    }
    if verdict in closed:
        return closed[verdict]
    if claim is None or deadline is None:
        return ExperimentStatus.AWAITING_EXECUTION_CLAIM
    return ExperimentStatus.DEADLINE_EXPIRED_UNRESOLVED if now > deadline else ExperimentStatus.AWAITING_VERIFICATION


def evaluate(evidence: ExperimentEvidence, now: datetime) -> VerdictRecord:
    """The verdict, derived only from observations, the approval, the owner's claim and independent evidence."""
    require_aware(now, "now")
    if len(evidence.observations) > MAX_VERIFICATION_OBSERVATIONS:
        raise EvidenceError("too many verification observations for one experiment")
    original = ensure_observation_evidence(evidence.original)
    observations = tuple(ensure_observation_evidence(item) for item in evidence.observations)
    if any(item.observed_at > now for item in (original, *observations)):
        raise EvidenceError("OBSERVATION_AFTER_NOW: an observation cannot be later than the time the verdict is made")
    approved = evidence.approved
    claim = evidence.execution_claim
    deadline = claim.claimed_at + OBSERVATION_DEADLINE if claim is not None else None
    reasons: list[str] = []
    synthetic = original.origin is Origin.SYNTHETIC

    def record(verdict: Verdict, *, latest: Observation | None = None, attribution: str | None = None) -> VerdictRecord:
        used = tuple(item.observation_id for item in (original, *([latest] if latest else [])))
        is_synthetic = synthetic or (latest is not None and latest.origin is Origin.SYNTHETIC)
        score = None
        if verdict is Verdict.VERIFIED and latest is not None:
            score = OutcomeScore(
                verified_at=latest.observed_at,
                basis="the approved text was publicly visible in an anonymous rendered view",
                synthetic=is_synthetic,
            )
        return VerdictRecord(
            verdict=verdict,
            status=_status_for(verdict, claim, deadline, now),
            reasons=tuple(reasons),
            attribution=attribution,
            verified_at=latest.observed_at if verdict is Verdict.VERIFIED and latest is not None else None,
            deadline=deadline,
            outcome_score=score,
            observation_ids=used,
            synthetic=is_synthetic,
            diagnostics=evidence.diagnostics,
        )

    if texts_equal(original.text, approved.text):
        reasons.append("ORIGINAL_EQUALS_APPROVED")
        return record(Verdict.NO_CHANGE)

    # Only observations made after the approval can verify it; earlier ones are ignored.
    verification = [item for item in observations if item.observed_at >= approved.approved_at]
    if len(verification) != len(observations):
        reasons.append("OBSERVATION_BEFORE_APPROVAL_IGNORED")
    latest = max(verification, key=lambda item: item.observed_at) if verification else None
    if claim is None:
        reasons.append("NO_EXECUTION_CLAIM")

    invalid = _invalid_reasons(original, latest) if latest is not None else ["NO_VERIFICATION_OBSERVATION"]

    if latest is not None and not invalid and texts_equal(latest.text, approved.text):
        return record(Verdict.VERIFIED, latest=latest)

    if evidence.non_execution is not None:
        reasons.append("AFFIRMATIVE_NON_EXECUTION")
        return record(Verdict.NOT_VERIFIED, latest=latest)
    if evidence.provider_rejection is not None:
        reasons.append("PROVIDER_REJECTED")
        return record(Verdict.NOT_VERIFIED, latest=latest)
    if evidence.provider_pending is not None:
        reasons.append("PUBLICATION_PENDING")
        reasons.extend(invalid)
        return record(Verdict.INDETERMINATE, latest=latest)

    if invalid:
        reasons.extend(invalid)
        return record(Verdict.INDETERMINATE, latest=latest)

    assert latest is not None
    if texts_equal(latest.text, original.text):
        reasons.append("STILL_SHOWS_ORIGINAL")
        return record(Verdict.INDETERMINATE, latest=latest)
    if latest.context.cache_stale_suspected:
        reasons.append("STALE_CACHE_SUSPECTED")
        return record(Verdict.INDETERMINATE, latest=latest)

    # A valid, comparable observation shows text equal to neither the original nor the approved text. The mismatch is a fact;
    # who caused it is a separate fact and is named only when evidence identifies the actor.
    actor = evidence.actor_evidence
    reasons.append("TARGET_FIELD_SHOWS_OTHER_TEXT")
    return record(Verdict.CONFLICTING, latest=latest, attribution=actor.actor_ref if actor is not None else UNATTRIBUTED)

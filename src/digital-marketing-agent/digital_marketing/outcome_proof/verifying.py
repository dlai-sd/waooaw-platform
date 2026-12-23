"""The first verifying capability: the outcome proof's own verdict logic, answered in the common `waooaw.verdict/v1` shape."""

# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052, AD-6, Founder decision D16)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Constitutional basis: C-049, C-059, C-062
#
# Nothing of the outcome proof is changed here: `evaluate` derives the verdict from the evidence the platform holds, and this module only renames
# its result into the contract. The evidence is looked up by the execution reference through a port the platform supplies; when it has none, or the
# evidence is refused, the answer is INDETERMINATE, never a guess. The capability writes nothing and completes nothing.

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from runtime_contract.verification import INDETERMINATE, VerificationRequest, VerificationResult

from .evidence import EvidenceError
from .verdict import ExperimentEvidence, evaluate

EvidenceSource = Callable[[VerificationRequest], ExperimentEvidence | None]
Clock = Callable[[], datetime]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class OutcomeProofVerifier:
    """VerifyingCapability over `outcome_proof.evaluate`."""

    def __init__(self, evidence: EvidenceSource, clock: Clock = _utc_now) -> None:
        self._evidence, self._clock = evidence, clock

    def verify(self, request: VerificationRequest) -> VerificationResult:
        now = self._clock()
        try:
            evidence = self._evidence(request)
        except EvidenceError:
            return VerificationResult(INDETERMINATE, _stamp(now), (), "EVIDENCE_REFUSED")
        if evidence is None:
            return VerificationResult(INDETERMINATE, _stamp(now), (), "NO_EVIDENCE_FOR_EXECUTION")
        try:
            record = evaluate(evidence, now)
        except EvidenceError:
            return VerificationResult(INDETERMINATE, _stamp(now), (), "EVIDENCE_REFUSED")
        observed = record.verified_at or now
        return VerificationResult(
            record.verdict.value, _stamp(observed), tuple(record.observation_ids), record.timestamped_statement()
        )


__all__ = ["OutcomeProofVerifier"]

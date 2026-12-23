"""The common verifying-capability contract: a request, a result and the five verdict values of `waooaw.verdict/v1`."""

# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052, AD-6)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Constitutional basis: C-059 (Implementation Traceability)
#
# A verifying capability is an ordinary skill operation: given a reference to an execution and the claim to check, it reads the outcome back and
# answers with one of exactly five verdicts. It never completes a step, never writes the verdict and never calls an executor; the platform records
# the verdict and the loop completes a step only on VERIFIED. This module imports nothing from any adapter package.

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

VERDICT_SCHEMA = "waooaw.verdict/v1"
VERIFIED = "VERIFIED"
NOT_VERIFIED = "NOT_VERIFIED"
INDETERMINATE = "INDETERMINATE"
CONFLICTING = "CONFLICTING"
NO_CHANGE = "NO_CHANGE"
VERDICTS = (VERIFIED, NOT_VERIFIED, INDETERMINATE, CONFLICTING, NO_CHANGE)


class VerificationInvalid(ValueError):  # noqa: N818 - a domain condition: a request or a result is not of the contract's shape
    """A verification request or result breaks the contract."""


@dataclass(frozen=True)
class VerificationRequest:
    execution_ref: str
    capability_id: str
    target: str
    claim_ref: str

    def to_document(self) -> dict[str, str]:
        return {
            "executionRef": self.execution_ref,
            "capabilityId": self.capability_id,
            "target": self.target,
            "claimRef": self.claim_ref,
        }

    @classmethod
    def from_document(cls, raw: Any) -> VerificationRequest:
        keys = ("executionRef", "capabilityId", "target", "claimRef")
        if (
            not isinstance(raw, Mapping)
            or set(raw) != set(keys)
            or not all(isinstance(raw[key], str) and raw[key] for key in keys)
        ):
            raise VerificationInvalid("VERIFICATION_REQUEST_SHAPE")
        return cls(raw["executionRef"], raw["capabilityId"], raw["target"], raw["claimRef"])


@dataclass(frozen=True)
class VerificationResult:
    verdict: str
    observed_at: str
    evidence_refs: tuple[str, ...] = ()
    note: str = ""

    def __post_init__(self) -> None:
        if self.verdict not in VERDICTS:
            raise VerificationInvalid("VERDICT_VALUE_UNKNOWN")

    def to_document(self) -> dict[str, Any]:
        return {
            "schema": VERDICT_SCHEMA,
            "verdict": self.verdict,
            "observedAt": self.observed_at,
            "evidenceRefs": list(self.evidence_refs),
            "note": self.note,
        }

    @classmethod
    def from_document(cls, raw: Any) -> VerificationResult:
        keys = {"schema", "verdict", "observedAt", "evidenceRefs", "note"}
        if not isinstance(raw, Mapping) or set(raw) != keys or raw["schema"] != VERDICT_SCHEMA:
            raise VerificationInvalid("VERDICT_SHAPE")
        refs, observed, note = raw["evidenceRefs"], raw["observedAt"], raw["note"]
        if not (isinstance(refs, list) and all(isinstance(ref, str) for ref in refs)):
            raise VerificationInvalid("VERDICT_SHAPE")
        if not isinstance(observed, str) or not isinstance(note, str):
            raise VerificationInvalid("VERDICT_SHAPE")
        return cls(str(raw["verdict"]), observed, tuple(refs), note)


@runtime_checkable
class VerifyingCapability(Protocol):
    def verify(self, request: VerificationRequest) -> VerificationResult:
        """Read the outcome of the execution back and answer with one of the five verdicts. Never complete a step and never write the verdict."""


__all__ = [
    "CONFLICTING",
    "INDETERMINATE",
    "NOT_VERIFIED",
    "NO_CHANGE",
    "VERDICTS",
    "VERDICT_SCHEMA",
    "VERIFIED",
    "VerificationInvalid",
    "VerificationRequest",
    "VerificationResult",
    "VerifyingCapability",
]

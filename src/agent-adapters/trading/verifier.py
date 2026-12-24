"""Trading's verifying capability: a paper readback only. It reads a recorded paper outcome and answers one of the five verdicts."""

# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052, AD-6)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Constitutional basis: C-059 (Implementation Traceability)
#
# Built on the common `runtime_contract.verification` contract. There is no order path here and none behind it: the readback port is a read of a paper
# record the platform holds, nothing in this module places, routes, sizes or cancels an order, and a record that is not paper is CONFLICTING, never
# accepted. A missing record or an unreadable one is INDETERMINATE: nothing is called done on a guess. It never completes a step and never writes the
# verdict; the platform records it.

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from runtime_contract.verification import (
    CONFLICTING,
    INDETERMINATE,
    NO_CHANGE,
    NOT_VERIFIED,
    VERIFIED,
    VerificationRequest,
    VerificationResult,
)

PAPER = "PAPER"
RECORDED = "RECORDED"
ABSENT = "ABSENT"
UNCHANGED = "UNCHANGED"


@dataclass(frozen=True)
class PaperReadback:
    """What the paper record holds for one execution: its mode, its state, the instrument reference it names and the evidence ids."""

    mode: str
    state: str
    claim_ref: str
    evidence_refs: tuple[str, ...] = ()


class PaperRecords(Protocol):  # pragma: no cover
    def read(self, execution_ref: str) -> PaperReadback | None:
        """The paper record of the execution, or None when the platform holds none. A read only."""


Clock = Callable[[], datetime]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class PaperReadbackVerifier:
    """VerifyingCapability over a paper-record readback."""

    def __init__(self, records: PaperRecords, clock: Clock = _utc_now) -> None:
        self._records, self._clock = records, clock

    def verify(self, request: VerificationRequest) -> VerificationResult:
        observed = _stamp(self._clock())
        try:
            record = self._records.read(request.execution_ref)
        except Exception:
            return VerificationResult(INDETERMINATE, observed, (), "PAPER_RECORD_UNREADABLE")
        if record is None:
            return VerificationResult(INDETERMINATE, observed, (), "NO_PAPER_RECORD")
        refs: Sequence[str] = record.evidence_refs
        if record.mode != PAPER:
            return VerificationResult(CONFLICTING, observed, tuple(refs), "RECORD_IS_NOT_PAPER")
        if record.state == ABSENT:
            return VerificationResult(NOT_VERIFIED, observed, tuple(refs), "PAPER_RECORD_ABSENT")
        if record.state == UNCHANGED:
            return VerificationResult(NO_CHANGE, observed, tuple(refs), "PAPER_RECORD_UNCHANGED")
        if record.state != RECORDED:
            return VerificationResult(INDETERMINATE, observed, tuple(refs), "PAPER_STATE_UNKNOWN")
        if record.claim_ref != request.claim_ref:
            return VerificationResult(CONFLICTING, observed, tuple(refs), "PAPER_RECORD_DIFFERS_FROM_CLAIM")
        return VerificationResult(VERIFIED, observed, tuple(refs), "PAPER_RECORD_MATCHES_CLAIM")


__all__ = ["ABSENT", "PAPER", "RECORDED", "UNCHANGED", "PaperReadback", "PaperReadbackVerifier", "PaperRecords"]

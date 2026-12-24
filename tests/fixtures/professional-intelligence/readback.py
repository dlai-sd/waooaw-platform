# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052, AD-6)
# Constitutional basis: C-059 (Implementation Traceability)
"""SYNTHETIC conformance readbacks for the Tutor and Agriculture fixture professionals: UNVERIFIED structure only, never a product.

Each fake connector holds canned synthetic records (no live system, no credential, no personal data) and the one simple verifying capability reads a
record back and answers the five verdicts of `waooaw.verdict/v1`. It reads only: it writes nothing and completes nothing."""

from __future__ import annotations

from dataclasses import dataclass, field

from runtime_contract.verification import (
    CONFLICTING,
    INDETERMINATE,
    NO_CHANGE,
    NOT_VERIFIED,
    VERIFIED,
    VerificationRequest,
    VerificationResult,
)

OBSERVED_AT = "2026-12-22T09:00:00Z"
RECORDED = "RECORDED"
ABSENT = "ABSENT"
UNCHANGED = "UNCHANGED"


@dataclass
class FakeConnector:
    """A fake connector: a dictionary of synthetic records by execution reference. `fail` makes every read raise (an unreachable connector)."""

    name: str
    records: dict[str, dict[str, str]] = field(default_factory=dict)
    fail: bool = False
    reads: list[str] = field(default_factory=list)

    def read(self, execution_ref: str) -> dict[str, str] | None:
        self.reads.append(execution_ref)
        if self.fail:
            raise ConnectionError("synthetic connector unreachable")
        return self.records.get(execution_ref)


def tutor_connector() -> FakeConnector:
    return FakeConnector("fake.learner_lookup")


def agriculture_connector() -> FakeConnector:
    return FakeConnector("fake.plot_lookup")


class SimpleReadbackVerifier:
    """VerifyingCapability over a fake connector: the record's state and the claim it names decide the verdict."""

    def __init__(self, connector: FakeConnector) -> None:
        self._connector = connector

    def verify(self, request: VerificationRequest) -> VerificationResult:
        try:
            record = self._connector.read(request.execution_ref)
        except Exception:
            return VerificationResult(INDETERMINATE, OBSERVED_AT, (), "CONNECTOR_UNREADABLE")
        if record is None:
            return VerificationResult(INDETERMINATE, OBSERVED_AT, (), "NO_RECORD")
        refs = (record["evidenceRef"],) if record.get("evidenceRef") else ()
        state = record.get("state")
        if state == ABSENT:
            return VerificationResult(NOT_VERIFIED, OBSERVED_AT, refs, "RECORD_ABSENT")
        if state == UNCHANGED:
            return VerificationResult(NO_CHANGE, OBSERVED_AT, refs, "RECORD_UNCHANGED")
        if state != RECORDED:
            return VerificationResult(INDETERMINATE, OBSERVED_AT, refs, "STATE_UNKNOWN")
        if record.get("claimRef") != request.claim_ref:
            return VerificationResult(CONFLICTING, OBSERVED_AT, refs, "RECORD_DIFFERS_FROM_CLAIM")
        return VerificationResult(VERIFIED, OBSERVED_AT, refs, "RECORD_MATCHES_CLAIM")


__all__ = [
    "ABSENT",
    "RECORDED",
    "UNCHANGED",
    "FakeConnector",
    "SimpleReadbackVerifier",
    "agriculture_connector",
    "tutor_connector",
]

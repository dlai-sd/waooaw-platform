"""The first target and its scope: one factual or business-description gap on the website, one correction, nothing wider."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §2 (first target)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R024, WC224-R025
# Constitutional basis: C-049, C-059

from __future__ import annotations

from enum import StrEnum

from .evidence import EvidenceError
from .target import TargetIdentity


class GapKind(StrEnum):
    FACTUAL = "FACTUAL"
    BUSINESS_DESCRIPTION = "BUSINESS_DESCRIPTION"
    OTHER = "OTHER"


class Disposition(StrEnum):
    """CORRECT is a gap of the first-target kind; FINDING_ONLY is recorded and never corrected in this proof."""

    CORRECT = "CORRECT"
    FINDING_ONLY = "FINDING_ONLY"


class ScopeError(EvidenceError):
    """The experiment would widen beyond one correction."""


IN_SCOPE_KINDS = frozenset({GapKind.FACTUAL, GapKind.BUSINESS_DESCRIPTION})


def disposition_for(kind: GapKind) -> Disposition:
    return Disposition.CORRECT if kind in IN_SCOPE_KINDS else Disposition.FINDING_ONLY


class ExperimentScope:
    """One experiment, one target, one correction. A second correction is refused, never queued."""

    def __init__(self) -> None:
        self._target: TargetIdentity | None = None
        self.findings: list[str] = []

    def accept_gap(self, kind: GapKind, target: TargetIdentity, description: str) -> Disposition:
        disposition = disposition_for(kind)
        if disposition is Disposition.FINDING_ONLY:
            self.findings.append(description)
            return disposition
        if self._target is not None:
            raise ScopeError("one experiment corrects one target; a second correction is outside the first proof")
        self._target = target
        return disposition

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.3 (WC229-R012; CT-M02, WC229-T-EARLY-08, AC018 to AC026 text half)
# Constitutional basis: C-023, C-058, C-063
"""Exact-text inspection of a rendered creative against the approved copy.

The approved copy is what the owner approved; a rendered image that says anything else is not what was approved. The inspection reads text that a separate
reader (OCR or a vision review, behind the ``TextReader`` port) found in the rendered asset and compares it with the approved lines. The comparison is exact: only
Unicode normalisation and runs of white space are ignored, never a letter, a digit, a price or a punctuation mark. A reader that is absent or failed makes the verdict
UNVERIFIED, never PASSED, and a human review is requested: no claim of a quality pass is made without a reader. A FAILED verdict withholds the asset and invalidates
the approval it was produced under, so the item needs a fresh approval before anything is published. The record holds ids, digests, counts and closed codes only:
no copy, no recovered text.
"""

from __future__ import annotations

import hashlib
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

PASSED = "PASSED"
FAILED = "FAILED"
UNVERIFIED = "UNVERIFIED"

RELEASE = "RELEASE_ALLOWED"
WITHHOLD = "WITHHELD"
HUMAN_REVIEW = "HUMAN_REVIEW_REQUIRED"

NO_READER = "NO_TEXT_READER"
READER_FAILED = "TEXT_READER_FAILED"
NOTHING_APPROVED = "NO_APPROVED_COPY"
TEXT_MISSING = "APPROVED_TEXT_MISSING"
TEXT_ADDED = "UNAPPROVED_TEXT_PRESENT"
TEXT_DIFFERS = "TEXT_DIFFERS_FROM_APPROVED"


class TextReader(Protocol):  # pragma: no cover
    """Reads the text visible in a rendered asset. Returns the lines it found, in any order; ``None`` when it could not read the asset."""

    def read(self, asset_digest: str) -> Sequence[str] | None: ...


@dataclass(frozen=True)
class Inspection:
    verdict: str
    artifact_decision: str
    invalidates_approval: bool
    reasons: tuple[str, ...]
    asset_digest: str
    approved_copy_digest: str
    approved_lines: int
    found_lines: int | None
    missing_lines: int
    unapproved_lines: int
    reader: str | None

    def record(self) -> dict[str, Any]:
        """The record that is kept: ids, digests, counts and closed words only."""
        return {
            "verdict": self.verdict,
            "artifactDecision": self.artifact_decision,
            "invalidatesApproval": self.invalidates_approval,
            "reasons": list(self.reasons),
            "assetDigest": self.asset_digest,
            "approvedCopyDigest": self.approved_copy_digest,
            "approvedLines": self.approved_lines,
            "foundLines": self.found_lines,
            "missingLines": self.missing_lines,
            "unapprovedLines": self.unapproved_lines,
            "reader": self.reader,
        }


def _normal(line: str) -> str:
    return " ".join(unicodedata.normalize("NFC", line).split())


def copy_digest(approved_lines: Sequence[str]) -> str:
    return "sha256:" + hashlib.sha256("\n".join(_normal(line) for line in approved_lines).encode()).hexdigest()


def inspect_text(
    approved_lines: Sequence[str],
    asset_digest: str,
    reader: TextReader | None,
    *,
    reader_name: str | None = None,
) -> Inspection:
    """The verdict on one rendered asset. PASSED needs a reader that read the asset and found every approved line and nothing else."""
    approved = [_normal(line) for line in approved_lines if _normal(line)]
    digest = copy_digest(approved)
    if not approved:
        return Inspection(FAILED, WITHHOLD, True, (NOTHING_APPROVED,), asset_digest, digest, 0, None, 0, 0, reader_name)
    if reader is None:
        return Inspection(UNVERIFIED, HUMAN_REVIEW, False, (NO_READER,), asset_digest, digest, len(approved), None, 0, 0, None)
    try:
        read = reader.read(asset_digest)
    except Exception:
        read = None
    if read is None:
        return Inspection(
            UNVERIFIED, HUMAN_REVIEW, False, (READER_FAILED,), asset_digest, digest, len(approved), None, 0, 0, reader_name
        )
    found = [_normal(line) for line in read if _normal(line)]
    remaining = list(found)
    missing = 0
    for line in approved:
        if line in remaining:
            remaining.remove(line)
        else:
            missing += 1
    reasons: list[str] = []
    if missing:
        reasons.append(TEXT_DIFFERS if remaining else TEXT_MISSING)
    if remaining:
        reasons.append(TEXT_ADDED)
    if reasons:
        return Inspection(
            FAILED,
            WITHHOLD,
            True,
            tuple(dict.fromkeys(reasons)),
            asset_digest,
            digest,
            len(approved),
            len(found),
            missing,
            len(remaining),
            reader_name,
        )
    return Inspection(PASSED, RELEASE, False, (), asset_digest, digest, len(approved), len(found), 0, 0, reader_name)


def applies_to_approval(inspection: Inspection, approved_digest: str, approvals: Mapping[str, str]) -> dict[str, Any]:
    """What a verdict does to the approval it was made under: a FAILED one names the approval as invalidated (so the item needs a fresh approval), an UNVERIFIED
    one leaves it standing but not released, a PASSED one releases it. The approval store is the platform's; this only states the consequence."""
    return {
        "approvedDigest": approved_digest,
        "approvalState": "INVALIDATED"
        if inspection.invalidates_approval
        else ("HELD" if inspection.verdict == UNVERIFIED else "STANDS"),
        "release": inspection.artifact_decision == RELEASE and approvals.get(approved_digest) == inspection.approved_copy_digest,
    }


__all__ = [
    "FAILED",
    "HUMAN_REVIEW",
    "NO_READER",
    "PASSED",
    "RELEASE",
    "TEXT_ADDED",
    "TEXT_DIFFERS",
    "TEXT_MISSING",
    "UNVERIFIED",
    "WITHHOLD",
    "Inspection",
    "TextReader",
    "applies_to_approval",
    "copy_digest",
    "inspect_text",
]

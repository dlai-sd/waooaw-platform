"""Owner-facing messages of the outcome proof: codes and values only, never prose; the human-executed instructions and each verdict."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §2 (human-executed mode) and §8
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R013, WC224-R029, WC224-R030
# Constitutional basis: C-049, C-059, C-062

from __future__ import annotations

from typing import Any

from digital_marketing.owner_message import item, owner_message

from .chain import EvidenceChain
from .evidence import ApprovedTarget, RelationshipStoppedError
from .target import TargetIdentity
from .verdict import ExperimentStatus, Verdict, VerdictRecord

APPLY_BY_HAND = "outcome.apply_by_hand"
VERIFIED = "outcome.verified"
NOT_SHOWING_YET = "outcome.not_showing_yet"
SHOWS_OTHER_TEXT = "outcome.shows_other_text"
NOT_VERIFIED = "outcome.not_verified"
NO_CHANGE_NEEDED = "outcome.no_change_needed"
CANNOT_CONFIRM_YET = "outcome.cannot_confirm_yet"
DEADLINE_PASSED = "outcome.deadline_passed_unconfirmed"

ALL_CODES = frozenset(
    {
        APPLY_BY_HAND,
        VERIFIED,
        NOT_SHOWING_YET,
        SHOWS_OTHER_TEXT,
        NOT_VERIFIED,
        NO_CHANGE_NEEDED,
        CANNOT_CONFIRM_YET,
        DEADLINE_PASSED,
    }
)

_VERDICT_CODE = {
    Verdict.VERIFIED: VERIFIED,
    Verdict.INDETERMINATE: NOT_SHOWING_YET,
    Verdict.CONFLICTING: SHOWS_OTHER_TEXT,
    Verdict.NOT_VERIFIED: NOT_VERIFIED,
    Verdict.NO_CHANGE: NO_CHANGE_NEEDED,
}


def apply_instructions(chain: EvidenceChain, target: TargetIdentity, approved: ApprovedTarget) -> dict[str, Any]:
    """Tell the owner exactly what to put where. The owner applies it; WAOOAW never does and never says it did."""
    if chain.stopped:
        raise RelationshipStoppedError("the relationship is stopped: no instruction is composed")
    return owner_message(
        next_step=item(
            APPLY_BY_HAND,
            {"pageUrl": target.page_url, "fieldMeaning": target.field_meaning, "approvedVersion": approved.version},
            [approved.digest],
        ),
        evidence_refs=[approved.digest],
    )


def verdict_message(chain: EvidenceChain, record: VerdictRecord) -> dict[str, Any]:
    """Say plainly what was verified and when. An unverified result is said to be unverified, never softened into success."""
    if chain.stopped:
        raise RelationshipStoppedError("the relationship is stopped: no message is composed")
    code = DEADLINE_PASSED if record.status is ExperimentStatus.DEADLINE_EXPIRED_UNRESOLVED else _VERDICT_CODE[record.verdict]
    params: dict[str, Any] = {"verdict": record.verdict.value}
    if record.verified_at is not None:
        params["verifiedAt"] = record.verified_at.isoformat()
    unknown = (
        []
        if record.verdict in {Verdict.VERIFIED, Verdict.NO_CHANGE}
        else [item(CANNOT_CONFIRM_YET, {"reason": reason[:120]}) for reason in record.reasons[:3]]
    )
    return owner_message(
        observed=[item(code, params, record.observation_ids)], unknown=unknown, evidence_refs=record.observation_ids
    )

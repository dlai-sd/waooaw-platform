# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §5 and §10 (WC218-R003 to R029)
# Constitutional basis: C-058, C-060, C-061, C-062
"""Codes, states and records of the media gateway. Nothing here holds image bytes, prompt text or a URL."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

# Section 10 errors, plus the ones the checks of section 6 need that the pack does not name.
LADDER_NOT_SATISFIED = "ladder_not_satisfied"
BRIEF_NOT_APPROVED = "brief_not_approved"
LIKENESS_CONSENT_MISSING = "likeness_consent_missing"
VENDOR_FAILED = "vendor_failed"
LABEL_FAILED = "label_failed"
QUARANTINED = "quarantined"
SAFETY_UNAVAILABLE = "safety_unavailable"
SCAN_BLOCKED = "scan_blocked"
ALLOWANCE_REACHED = "allowance_reached"
PRICE_UNKNOWN = "price_unknown"
VENDOR_NOT_ENABLED = "vendor_not_enabled"
PROMPT_REFUSED = "prompt_refused"
OUTPUT_REFUSED = "output_refused"
TEXT_MISMATCH = "text_mismatch"
RESERVATION_MISSING = "reservation_missing"
UPLOAD_NOT_ENABLED = "upload_not_enabled"
HASH_MATCHING_MISSING = "hash_matching_missing"
STORE_FAILED = "store_failed"
INVALID_REQUEST = "invalid_request"

NEEDS_OWNER_YES = "NEEDS_OWNER_YES"
FREE_RETRIES = 1

REQUESTED = "REQUESTED"
ESTIMATED = "ESTIMATED"
QUEUED = "QUEUED"
RENDERING = "RENDERING"
LABELLING = "LABELLING"
SAFETY_SCAN = "SAFETY_SCAN"
READY = "READY"
FAILED = "FAILED"
REFUSED = "REFUSED"
QUARANTINED_STATE = "QUARANTINED"
RELEASED = "RELEASED"
DISCARDED = "DISCARDED"

RUNGS = ("sketch", "preview", "final")
KINDS = ("image", "clip", "avatar", "voice", "upload")
RECEIPT_RESERVED = "RESERVED"


def _approved_text(raw: Any) -> tuple[str, ...]:
    """The approved picture text as lines: a bounded list of short strings, or nothing when the brief carries none."""
    if not isinstance(raw, list):
        return ()
    return tuple(item for item in raw[:20] if isinstance(item, str) and 0 < len(item) <= 300)


@dataclass(frozen=True)
class MediaRequest:
    """`media.render` args plus the identity the platform bound to the call. The brief is an id and a digest, never the brief's text."""

    tenant_id: str
    relationship_id: str
    invocation_id: str
    tool_request_id: str
    rung: str
    kind: str
    count: int
    brief_artifact_id: str
    brief_digest: str
    theme: str = ""
    style: str = "style_anchor_v2"
    aspect: str = "4:5"
    approved_sketch_artifact_id: str | None = None
    approved_preview_artifact_id: str | None = None
    uses_person_likeness: bool = False
    likeness_consent_id: str | None = None
    retry_number: int = 0
    owner_yes: bool = False
    # The exact lines the owner approved to appear in the picture; when present, the rendered text is inspected against them (WC229-R012).
    approved_text: tuple[str, ...] = ()

    @classmethod
    def from_tool_call(cls, identity: dict[str, str], args: dict[str, Any]) -> MediaRequest:
        brief = args.get("brief") or {}
        rights = args.get("rights") or {}
        return cls(
            tenant_id=identity["tenantId"],
            relationship_id=identity["relationshipId"],
            invocation_id=identity["invocationId"],
            tool_request_id=identity["toolRequestId"],
            rung=str(args.get("rung")),
            kind=str(args.get("kind")),
            count=int(args.get("count", 1)),
            brief_artifact_id=str(brief.get("artifactId", "")),
            brief_digest=str(brief.get("digest", "")),
            theme=str(brief.get("theme", "")),
            style=str(brief.get("style", "style_anchor_v2")),
            aspect=str(brief.get("aspect", "4:5")),
            approved_sketch_artifact_id=args.get("approvedSketchArtifactId"),
            approved_preview_artifact_id=args.get("approvedPreviewArtifactId"),
            uses_person_likeness=bool(rights.get("usesPersonLikeness", False)),
            likeness_consent_id=rights.get("likenessConsentId"),
            retry_number=int(args.get("retryNumber", 0)),
            owner_yes=bool(args.get("ownerYes", False)),
            approved_text=_approved_text(brief.get("approvedText")),
        )


@dataclass(frozen=True)
class Receipt:
    """What the offering authorizer returned for this call. Only `RESERVED` lets the render run (GE-R004)."""

    status: str
    reservation_id: str = ""


@dataclass
class MediaAsset:
    asset_id: str
    job_id: str
    tenant_id: str
    relationship_id: str
    digest: str
    kind: str
    width: int
    height: int
    label_visible: bool
    label_metadata: str
    scan_verdict: str
    scan_evidence_id: str
    stored_at: datetime
    state: str = READY
    discard_after: datetime | None = None

    def to_result(self) -> dict[str, Any]:
        return {
            "assetId": self.asset_id,
            "digest": f"sha256:{self.digest}",
            "kind": self.kind,
            "width": self.width,
            "height": self.height,
            "label": {"visible": self.label_visible, "metadata": self.label_metadata},
        }


@dataclass
class MediaJob:
    """The `media_jobs` row (pack E section 8): states, ids, digests and cost; no prompt text, no bytes, no URL."""

    job_id: str
    tenant_id: str
    relationship_id: str
    invocation_id: str
    tool_request_id: str
    rung: str
    kind: str
    brief_artifact_id: str
    brief_digest: str
    state: str = REQUESTED
    vendor: str | None = None
    cost_paise: int = 0
    retries_used: int = 0
    error_code: str | None = None
    decision: str | None = None
    processing_regions: dict[str, str] = field(default_factory=dict)
    assets: list[MediaAsset] = field(default_factory=list)
    charged: bool = False
    # The verdict of the exact-text inspection (PASSED or UNVERIFIED; a FAILED one withholds the asset); None when the brief carried no approved text.
    text_inspection: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def to_result(self) -> dict[str, Any]:
        """The `ToolResultV1.data` of a job. Handles only: asset id and digest; never a path or a URL (GE-R009)."""
        result: dict[str, Any] = {
            "jobId": self.job_id,
            "state": self.state,
            "assets": [asset.to_result() for asset in self.assets],
            "vendor": self.vendor,
            "costRupees": self.cost_paise / 100,
            "retriesUsed": self.retries_used,
            "processingRegions": dict(self.processing_regions),
        }
        if self.error_code is not None:
            result["errorCode"] = self.error_code
        if self.decision is not None:
            result["decision"] = self.decision
        if self.text_inspection is not None:
            result["textInspection"] = self.text_inspection
            if self.text_inspection != "PASSED":
                result["humanReviewRequired"] = True
        return result


@dataclass(frozen=True)
class QuarantineRecord:
    """`media_quarantine`: metadata only. No bytes, no prompt text and no category payload exist in this record (GE-R018, GE-R021)."""

    job_id: str
    tenant_id: str
    relationship_id: str
    direction: str
    verdict_class: str
    prompt_digest: str
    rule_set_version: str
    occurred_at: datetime
    verdict_to_halt_ms: float | None = None


@dataclass(frozen=True)
class DeletionRecord:
    """Written by retention and erasure: what was removed, never what it contained (GE-R011)."""

    tenant_id: str
    relationship_id: str
    reason: str
    count: int
    digests: tuple[str, ...]
    occurred_at: datetime
    request_ref: str | None = None

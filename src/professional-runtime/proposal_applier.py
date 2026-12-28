"""Maps an agent proposal onto Business Platform's ArtifactProposal; the platform computes the digest, never the agent."""

# Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §4.1, §5 F1, §8, §9 GF-R001, GF-R002, GF-R026 (WC215-R016, WC215-R017, WC215-R035)
# Constitutional basis: C-001, C-023, C-059, C-063, ADR-071

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

import httpx

from intelligence import standing_fence

# The closed list of 18 proposal kinds (ADR-071 A). A new kind is an addendum to that ADR, never a change made here.
PROPOSAL_KINDS = frozenset(
    {
        "EVENT", "PLAN_NODE", "CONTENT", "PROFILE_LABEL", "FINDING", "DIGEST", "GOAL",
        "PREDICTION", "LESSON",
        "MESSAGE_REPLY", "MESSAGE_OUTBOUND", "OFFER", "CAMPAIGN_BRIEF", "SPEND_PLAN", "BOOKING_REQUEST", "HANDOVER",
        "LEAD_TRANSITION", "CONTACT_FACT",
    }
)  # fmt: skip
# Dormant until their own flag and Founder decision (pack F section 4.3); a proposal of these kinds creates nothing.
DORMANT_KINDS = frozenset({"SPEND_PLAN", "BOOKING_REQUEST"})

UNKNOWN_KIND = "DMA_PROPOSAL_KIND_UNKNOWN"
KIND_NOT_ENABLED = "KIND_NOT_ENABLED"
INVALID_PROPOSAL = "DMA_PROPOSAL_INVALID"
DIGEST_FORBIDDEN = "DMA_PROPOSAL_DIGEST_FORBIDDEN"

_KIND_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_HEX_DIGEST = re.compile(r"^[0-9a-f]{64}$")
# Anything that claims a digest or a decision is the platform's to write; an agent that sends one is refused, not trimmed.
_FORBIDDEN_KEYS = frozenset({"digest", "artifactDigest", "artifactId", "approval", "approvalEvidenceId", "scopeEvidenceId"})


class ProposalRefusedError(ValueError):
    """A proposal could not become an artifact; ``code`` is the stable reason and nothing was created."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


def envelope_digest(bp_digest: str) -> str:
    """BP and the CE use bare lowercase hex; the adapter envelope uses ``sha256:<hex>``. This is the only place that converts."""
    if not _HEX_DIGEST.fullmatch(bp_digest):
        raise ProposalRefusedError(INVALID_PROPOSAL, "digest is not 64 lowercase hex characters")
    return f"sha256:{bp_digest}"


def idempotency_key(invocation_id: str, index: int) -> str:
    """One proposal, one key: asking twice returns the same artifact."""
    return f"proposal:{invocation_id}:{index}"


def canonical_proposal(proposal: Mapping[str, Any]) -> Mapping[str, Any]:
    """One meaning for a proposal on every path. The approval path takes `summary` and `content` (with `payloadType`); a skill states its work as `title`,
    `body` and `payload`. Both are accepted and the second is read as the first: the payload is the content, unchanged and unextended (so the digest covers
    exactly what the skill produced), its `type` is the payload type, and the title (else the body) is the plain-language summary the owner reads. A
    proposal already in the approval form is returned as it is, and the original mapping is never modified."""
    if isinstance(proposal.get("content"), Mapping) and isinstance(proposal.get("summary"), str):
        return proposal
    payload = proposal.get("payload")
    if not isinstance(payload, Mapping):
        return proposal
    title, body = proposal.get("title"), proposal.get("body")
    summary = title if isinstance(title, str) and title.strip() else body if isinstance(body, str) else None
    canonical: dict[str, Any] = {key: value for key, value in proposal.items() if key not in ("payload", "title", "body")}
    canonical["content"] = dict(payload)
    if summary is not None:
        canonical["summary"] = summary[:300]
    if isinstance(payload.get("type"), str) and "payloadType" not in canonical:
        canonical["payloadType"] = payload["type"]
    return canonical


def to_artifact_proposal(proposal: Mapping[str, Any]) -> dict[str, Any]:
    """Field by field per pack F 4.1. The payload type travels inside ``content``, so the digest BP computes covers it."""
    proposal = canonical_proposal(proposal)
    kind = proposal.get("kind")
    if not isinstance(kind, str) or kind not in PROPOSAL_KINDS or not _KIND_PATTERN.fullmatch(kind):
        raise ProposalRefusedError(UNKNOWN_KIND, f"{kind!r} is outside the closed list of kinds")
    if kind in DORMANT_KINDS:
        raise ProposalRefusedError(KIND_NOT_ENABLED, f"{kind} is dormant")
    claimed = _FORBIDDEN_KEYS.intersection(proposal)
    if claimed:
        raise ProposalRefusedError(DIGEST_FORBIDDEN, ", ".join(sorted(claimed)))
    raw_content = proposal.get("content")
    summary = proposal.get("summary")
    if not isinstance(raw_content, Mapping) or not isinstance(summary, str) or not summary.strip():
        raise ProposalRefusedError(INVALID_PROPOSAL, "content and summary are required")
    content = dict(raw_content)
    payload_type = proposal.get("payloadType")
    if payload_type is not None:
        if not isinstance(payload_type, str) or not _KIND_PATTERN.fullmatch(payload_type):
            raise ProposalRefusedError(INVALID_PROPOSAL, "payloadType is not upper snake case")
        if content.setdefault("payloadType", payload_type) != payload_type:
            raise ProposalRefusedError(INVALID_PROPOSAL, "payloadType differs from the one inside content")
    limitations = proposal.get("limitations") or []
    if not isinstance(limitations, Sequence) or isinstance(limitations, str) or not all(isinstance(x, str) for x in limitations):
        raise ProposalRefusedError(INVALID_PROPOSAL, "limitations must be a list of sentences")
    return {
        "artifactType": kind,
        "content": content,
        "plainLanguageSummary": summary.strip(),
        "limitations": list(limitations),
        "authorityBoundary": proposal.get("authorityBoundary"),
        "supersedesArtifactId": proposal.get("supersedes"),
    }


class ArtifactGateway(Protocol):
    async def propose_artifact(
        self,
        tenant_id: UUID,
        relationship_id: UUID,
        proposal: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> httpx.Response: ...


@dataclass(frozen=True)
class AppliedProposal:
    """What became of one proposal: the artifact BP versioned and digested, or the reason none was created."""

    index: int
    artifact_id: str | None
    digest: str | None
    refusal: str | None = None


class ProposalApplier:
    """Registers each proposal of a terminal result with BP in order. A refusal in one never stops or changes another."""

    def __init__(self, gateway: ArtifactGateway) -> None:
        self._gateway = gateway

    async def apply(
        self,
        tenant_id: UUID,
        relationship_id: UUID,
        invocation_id: str,
        proposals: Sequence[Mapping[str, Any]],
        *,
        indexes: Sequence[int] | None = None,
        variants: Sequence[str] | None = None,
        provenance: Sequence[Mapping[str, str] | None] | None = None,
        work_ref: str | None = None,
    ) -> list[AppliedProposal]:
        """`indexes` are the proposals' positions in what the capability returned (a proposal kept back by a check must not shift the others' keys, or a retry
        would hand one proposal another's artifact); `variants` add the verdict of the checks to a key, so a retry that is now restricted asks for its own
        artifact instead of being given the unrestricted one it was answered with before. `provenance` is, per proposal, what it was produced under (see
        proposal_provenance); it travels beside the content, outside the digest, and a proposal without one stays unpinned."""
        applied: list[AppliedProposal] = []
        for position, proposal in enumerate(proposals):
            index = indexes[position] if indexes is not None else position
            if standing_fence.revoked():
                # An autonomous turn whose standing authority was revoked creates no further effect.
                applied.append(AppliedProposal(index, None, None, standing_fence.STANDING_REVOKED))
                continue
            variant = variants[position] if variants is not None else ""
            try:
                mapped = to_artifact_proposal(proposal)
            except ProposalRefusedError as refused:
                applied.append(AppliedProposal(index, None, None, refused.code))
                continue
            if work_ref is not None:
                mapped["workRef"] = work_ref
            if provenance is not None and provenance[position]:
                mapped["provenance"] = dict(provenance[position] or {})
            try:
                response = await self._gateway.propose_artifact(
                    tenant_id, relationship_id, mapped, idempotency_key=idempotency_key(invocation_id, index) + variant
                )
            except standing_fence.StandingEffectRefused as refused:
                # The platform's own records say this autonomous turn may no longer register effects.
                applied.append(AppliedProposal(index, None, None, refused.code))
                continue
            body = response.json()
            applied.append(AppliedProposal(index, str(body["artifactId"]), str(body["digest"])))
        return applied

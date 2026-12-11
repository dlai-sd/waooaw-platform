"""WC-215 ProposalApplier: the proposal-to-artifact mapping of pack F section 4.1 and the closed kinds of ADR-071."""

# Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R016, WC215-R017, WC215-R035
# Constitutional basis: C-001, C-023, C-059, C-063, ADR-071

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import httpx
import pytest

from proposal_applier import (
    DORMANT_KINDS,
    PROPOSAL_KINDS,
    ProposalApplier,
    ProposalRefusedError,
    envelope_digest,
    idempotency_key,
    to_artifact_proposal,
)

TENANT, RELATIONSHIP = uuid4(), uuid4()
DIGEST = "ab" * 32


def _proposal(kind: str = "CONTENT", **overrides: Any) -> dict[str, Any]:
    proposal: dict[str, Any] = {
        "kind": kind,
        "payloadType": "POST",
        "content": {"text": "Spring offer", "platform": "FACEBOOK"},
        "summary": " A post for the spring offer. ",
        "limitations": ["Prices are the owner's own."],
        "authorityBoundary": "Only this page.",
        "supersedes": None,
    }
    proposal.update(overrides)
    return proposal


class _Gateway:
    def __init__(self) -> None:
        self.calls: list[tuple[dict[str, Any], str | None]] = []

    async def propose_artifact(
        self,
        tenant_id: Any,
        relationship_id: Any,
        proposal: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> httpx.Response:
        self.calls.append((proposal, idempotency_key))
        return httpx.Response(201, content=json.dumps({"artifactId": str(uuid4()), "digest": DIGEST}).encode())


def test_a_proposal_maps_field_by_field_and_carries_the_payload_type_inside_the_content() -> None:
    mapped = to_artifact_proposal(_proposal())

    assert mapped == {
        "artifactType": "CONTENT",
        "content": {"text": "Spring offer", "platform": "FACEBOOK", "payloadType": "POST"},
        "plainLanguageSummary": "A post for the spring offer.",
        "limitations": ["Prices are the owner's own."],
        "authorityBoundary": "Only this page.",
        "supersedesArtifactId": None,
    }
    assert "digest" not in mapped and "artifactDigest" not in mapped
    assert envelope_digest(DIGEST) == f"sha256:{DIGEST}"


def test_a_digest_is_converted_to_the_envelope_form_only_from_bare_lowercase_hex() -> None:
    for bad in ("sha256:" + DIGEST, DIGEST.upper(), "ab", ""):
        with pytest.raises(ProposalRefusedError):
            envelope_digest(bad)


@pytest.mark.parametrize("claim", ["digest", "artifactDigest", "artifactId", "approval", "approvalEvidenceId", "scopeEvidenceId"])
def test_a_proposal_that_claims_a_digest_or_an_approval_is_refused(claim: str) -> None:
    with pytest.raises(ProposalRefusedError) as refused:
        to_artifact_proposal(_proposal(**{claim: "x"}))

    assert refused.value.code == "DMA_PROPOSAL_DIGEST_FORBIDDEN"


@pytest.mark.parametrize("kind", sorted(PROPOSAL_KINDS - DORMANT_KINDS))
def test_every_closed_kind_maps_to_an_artifact_type_of_the_same_name(kind: str) -> None:
    assert to_artifact_proposal(_proposal(kind))["artifactType"] == kind


@pytest.mark.parametrize(
    ("kind", "code"),
    [
        ("BOGUS_KIND", "DMA_PROPOSAL_KIND_UNKNOWN"),
        ("content", "DMA_PROPOSAL_KIND_UNKNOWN"),
        (None, "DMA_PROPOSAL_KIND_UNKNOWN"),
        ("MESSAGE_FOLLOWUP", "DMA_PROPOSAL_KIND_UNKNOWN"),
        ("SPEND_PLAN", "KIND_NOT_ENABLED"),
        ("BOOKING_REQUEST", "KIND_NOT_ENABLED"),
    ],
)
@pytest.mark.asyncio
async def test_an_unknown_or_dormant_kind_is_refused_with_its_code_and_creates_no_artifact(kind: str | None, code: str) -> None:
    gateway = _Gateway()

    applied = await ProposalApplier(gateway).apply(TENANT, RELATIONSHIP, "inv-1", [_proposal(kind)])  # type: ignore[arg-type]

    assert [(item.refusal, item.artifact_id, item.digest) for item in applied] == [(code, None, None)]
    assert gateway.calls == []


@pytest.mark.asyncio
async def test_registering_the_same_proposal_twice_sends_one_stable_key_and_reads_the_artifact_bp_returns() -> None:
    gateway = _Gateway()
    applier = ProposalApplier(gateway)

    first = await applier.apply(TENANT, RELATIONSHIP, "inv-1", [_proposal(), _proposal("OFFER", payloadType=None)])
    second = await applier.apply(TENANT, RELATIONSHIP, "inv-1", [_proposal(), _proposal("OFFER", payloadType=None)])

    assert [key for _, key in gateway.calls] == [idempotency_key("inv-1", 0), idempotency_key("inv-1", 1)] * 2
    assert idempotency_key("inv-1", 0) == "proposal:inv-1:0"
    assert gateway.calls[0][0] == gateway.calls[2][0]
    assert all(item.digest == DIGEST and item.refusal is None for item in first + second)


@pytest.mark.asyncio
async def test_one_refused_proposal_never_stops_or_changes_the_next() -> None:
    gateway = _Gateway()

    applied = await ProposalApplier(gateway).apply(TENANT, RELATIONSHIP, "inv-2", [_proposal("SPEND_PLAN"), _proposal()])

    assert [item.refusal for item in applied] == ["KIND_NOT_ENABLED", None]
    assert [key for _, key in gateway.calls] == [idempotency_key("inv-2", 1)]

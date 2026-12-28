"""WC229-R031: what a skill proposal was produced under travels beside its content on the artifact path. Authored with the implementation; executed in consolidated verification."""

import json
from pathlib import Path
from uuid import uuid4

import pytest

from intelligence.proposal_provenance import ProposalProvenance
from proposal_applier import ProposalApplier

DIGEST_A = "sha256:" + "a" * 64
DIGEST_B = "sha256:" + "b" * 64


def _directory(tmp_path: Path, *blocks: dict) -> Path:
    (tmp_path / "skill-blocks.v1.json").write_text(json.dumps({"skills": list(blocks)}), encoding="utf-8")
    return tmp_path


def _block(skill: str, digest: str, kind: str = "CONTENT", payload_type: str = "POST") -> dict:
    return {"skillId": skill, "proposalTypes": [{"kind": kind, "payloadType": payload_type, "schemaDigest": digest}]}


def test_one_declaring_skill_gives_its_own_version_and_schema(tmp_path: Path) -> None:
    found = ProposalProvenance(_directory(tmp_path, _block("S_ONE", DIGEST_A)), "1.4.0").for_proposal(
        {"kind": "CONTENT", "payloadType": "POST"}
    )
    assert found == {"skillId": "S_ONE", "schemaDigest": DIGEST_A, "professionalVersion": "1.4.0"}


def test_ambiguous_missing_or_untyped_proposals_stay_unpinned(tmp_path: Path) -> None:
    source = ProposalProvenance(_directory(tmp_path, _block("S_ONE", DIGEST_A), _block("S_TWO", DIGEST_B)), "1.4.0")
    assert source.for_proposal({"kind": "CONTENT", "payloadType": "POST"}) is None
    assert source.for_proposal({"kind": "CONTENT"}) is None
    assert source.for_proposal({"kind": "EVENT", "payloadType": "POST"}) is None
    assert ProposalProvenance(None, "1.4.0").for_proposal({"kind": "CONTENT", "payloadType": "POST"}) is None


def test_no_version_is_never_invented(tmp_path: Path) -> None:
    found = ProposalProvenance(_directory(tmp_path, _block("S_ONE", DIGEST_A)), None).for_proposal(
        {"kind": "CONTENT", "payloadType": "POST"}
    )
    assert found is not None and "professionalVersion" not in found


class _Gateway:
    def __init__(self) -> None:
        self.sent: list[dict] = []

    async def propose_artifact(self, tenant_id, relationship_id, proposal, idempotency_key=None):
        self.sent.append(proposal)

        class _Response:
            @staticmethod
            def json() -> dict:
                return {"artifactId": str(uuid4()), "digest": "d" * 64}

        return _Response()


@pytest.mark.asyncio
async def test_provenance_rides_beside_content_and_never_inside_it() -> None:
    gateway = _Gateway()
    proposal = {"kind": "CONTENT", "summary": "A post", "content": {"text": "hello"}}
    pin = {"skillId": "S_ONE", "schemaDigest": DIGEST_A, "professionalVersion": "1.4.0"}
    await ProposalApplier(gateway).apply(
        uuid4(), uuid4(), "inv", [proposal, dict(proposal, summary="Another")], provenance=[pin, None]
    )
    assert gateway.sent[0]["provenance"] == pin
    assert "provenance" not in gateway.sent[0]["content"]
    assert "provenance" not in gateway.sent[1]


@pytest.mark.asyncio
async def test_the_work_reference_rides_beside_each_proposal_and_never_inside_its_content() -> None:
    gateway = _Gateway()
    proposal = {"kind": "CONTENT", "summary": "A post", "content": {"text": "hello"}}
    work_ref = "5f0c9a52-6f4c-4d52-8c5a-0f4f0d6c1d11:3"
    await ProposalApplier(gateway).apply(uuid4(), uuid4(), "inv", [proposal], work_ref=work_ref)
    assert gateway.sent[0]["workRef"] == work_ref
    assert "workRef" not in gateway.sent[0]["content"]


@pytest.mark.asyncio
async def test_without_a_work_reference_nothing_is_stamped() -> None:
    gateway = _Gateway()
    await ProposalApplier(gateway).apply(
        uuid4(), uuid4(), "inv", [{"kind": "CONTENT", "summary": "A post", "content": {"text": "hi"}}]
    )
    assert "workRef" not in gateway.sent[0]

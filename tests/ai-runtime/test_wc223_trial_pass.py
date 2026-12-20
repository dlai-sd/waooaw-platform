# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# Constitutional basis: C-001, C-059, C-063, C-078
"""WC-223 stream I: a trial model pass is one governed SKILL_COMPLETION on the WC-134 chain, with one prompt digest convention."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

sys.path.insert(0, str(Path(__file__).parent))
from test_conversation_generation import Store
from test_wc212_skill_inference import PERSONAL, RecordingProvider, build

from conversation_generation import GenerationRequest, GovernedGenerationService, canonical, prompt_artifact_digest
from conversation_generation_owner import BusinessPlatformGenerationOwner
from conversation_generation_provider import InstitutionalOllamaProvider
from employment_auth import DelegatedContext

# The same prompt and digest are asserted by tests/business-platform.Tests/TrialPass/Wc223InferencePassTests.cs (Business Platform computes the mint side).
LAYER_TEXT = 'Reader "layer"\nनमस्ते § 100% \\ end'
LAYER_ARTIFACT_DIGEST = "sha256:af1cbf6fa03a062aff7413ae1645e4398fb66ecca2140943c7acf28bfb88d21c"


@pytest.fixture(autouse=True)
def switches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DMA_SKILL_COMPLETION_ENABLED", "true")


def trial_pass(request: GenerationRequest, *, conversation: bool = False, **mandate_changes: object) -> GenerationRequest:
    """The skill-completion request the Professional Runtime builds from a minted pass: the pass lives inside the operational mandate."""
    payload = request.model_dump(by_alias=True, mode="json", exclude={"request_digest"})
    payload = {key: value for key, value in payload.items() if value is not None}
    if conversation:
        payload["conversationId"] = str(uuid4())
    mandate = payload["operationalMandate"]
    mandate.update(
        relationshipLifecycle="TRIAL_ACTIVE",
        engagementMode="TRIAL",
        permittedActions=["llm.complete"],
        exclusions=[],
        trialPass={
            "layer": "skill_trial_reader@1",
            "turnId": "model:r1:0:0",
            "reservationId": str(uuid4()),
            "ceilingPaise": 540,
            "issuedAt": "2026-12-20T17:00:00Z",
        },
    )
    mandate["conversationOperation"]["governedAction"] = "llm.complete"
    mandate.update(mandate_changes)
    payload["requestDigest"] = hashlib.sha256(canonical(payload)).hexdigest()
    return GenerationRequest.model_validate(payload)


def pass_scenario(**kwargs: object):
    request, context, key, owner, permit = build("SKILL_COMPLETION", conversation=False, text=PERSONAL)
    return trial_pass(request, **kwargs), context, key, owner, permit


def test_the_layer_digest_is_one_convention_for_the_pass_the_binding_and_the_provider() -> None:
    assert prompt_artifact_digest(LAYER_TEXT, "RAW_SYSTEM_DOUBLE_NEWLINE") == LAYER_ARTIFACT_DIGEST
    # What a layer stores as its own text digest is a different value and is never the one compared.
    assert "sha256:" + hashlib.sha256(LAYER_TEXT.encode()).hexdigest() != LAYER_ARTIFACT_DIGEST

    request, _, _, _, permit = pass_scenario()
    admitted = permit.binding.model_copy(
        update={
            "system_prompt": LAYER_TEXT,
            "prompt_digest": LAYER_ARTIFACT_DIGEST,
            "prompt_wrapper": "RAW_SYSTEM_DOUBLE_NEWLINE",
        }
    )
    assert InstitutionalOllamaProvider._prompt(admitted, request) == LAYER_TEXT + "\n\n" + request.input.text

    text_digest = "sha256:" + hashlib.sha256(LAYER_TEXT.encode()).hexdigest()
    with pytest.raises(ValueError, match="immutable policy artifact"):
        InstitutionalOllamaProvider._prompt(admitted.model_copy(update={"prompt_digest": text_digest}), request)


async def test_a_good_pass_request_generates_once_with_personal_data_masked_and_a_second_use_never_reaches_the_model() -> None:
    request, context, key, owner, _ = pass_scenario()
    store, provider = Store(), RecordingProvider()
    service = GovernedGenerationService(store, owner, provider)

    first = await service.execute(request, context, key, recovery=False)
    assert first.state == "COMPLETED" and provider.calls == 1 and owner.reserve.await_count == 1
    # C-078: the scrub stays on for a pass; a masked phone or email reaches the model as [PHONE] or [EMAIL].
    assert "[PHONE]" in provider.seen[0] and "[EMAIL]" in provider.seen[0]
    assert "98765 43210" not in provider.seen[0] and "meera.k@example.org" not in provider.seen[0]
    assert {"PHONE", "EMAIL"} <= set(first.scrubbed_classes or [])

    again = await service.execute(request, context, key, recovery=False)
    assert again.state == "COMPLETED" and again.text == first.text
    assert provider.calls == 1 and owner.reserve.await_count == 1


@pytest.mark.parametrize("refused", ["resolve", "reserve"])
async def test_a_refusal_by_the_owner_on_a_used_or_unproven_pass_never_reaches_the_model(refused: str) -> None:
    request, context, key, owner, _ = pass_scenario()
    denied = httpx.HTTPStatusError(
        "denied",
        request=httpx.Request("POST", "https://business.test"),
        response=httpx.Response(403, json={"code": "INFERENCE_AUTHORITY_DENIED"}),
    )
    getattr(owner, refused).side_effect = denied
    provider = RecordingProvider()

    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)

    assert result.state == "FAILED" and result.text is None
    assert provider.calls == 0 and owner.settle.await_count == 0


@pytest.mark.parametrize(
    "change",
    [
        {"relationshipLifecycle": "ACTIVE", "engagementMode": "LIVE"},
        {"permittedActions": ["llm.complete", "gbp.post.create"]},
        {"permittedActions": ["gbp.post.create"]},
        {"trialPass": {"ceilingPaise": 0}},
        {"trialPass": {"ceilingPaise": True}},
        {"trialPass": {"ceilingPaise": "540"}},
        {"trialPass": "yes"},
    ],
)
async def test_a_pass_that_is_not_one_trial_skill_completion_is_refused_before_anything_is_asked(change: dict) -> None:
    request, context, key, owner, _ = pass_scenario(**change)
    provider = RecordingProvider()

    with pytest.raises(ValueError):
        await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)

    assert provider.calls == 0 and owner.resolve.await_count == 0 and owner.reserve.await_count == 0


async def test_a_pass_with_a_conversation_is_refused_before_anything_is_asked() -> None:
    request, context, key, owner, _ = pass_scenario(conversation=True)
    with pytest.raises(ValueError):
        await GovernedGenerationService(Store(), owner, RecordingProvider()).execute(request, context, key, recovery=False)
    assert owner.resolve.await_count == 0


async def test_with_the_skill_completion_switch_off_a_pass_makes_no_call(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DMA_SKILL_COMPLETION_ENABLED", "false")
    request, context, key, owner, _ = pass_scenario()
    provider = RecordingProvider()
    with pytest.raises(ValueError):
        await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert provider.calls == 0 and owner.resolve.await_count == 0


async def test_the_owner_call_carries_the_pass_the_skill_block_and_no_conversation() -> None:
    request, context, key, _, _ = pass_scenario()
    delegated = DelegatedContext(
        schema_version="1.0",
        key_id="trial-model-pass",
        issuer_uri="",
        target_audience="",
        method="POST",
        route="",
        operation="generateConversation",
        contract_major=1,
        actor_subject=context.actor_subject,
        actor_source="BP_SESSION",
        effective_role=context.effective_role,
        tenant_id=context.tenant_id,
        relationship_id=str(request.relationship_ref),
        purpose="CONVERSATION_GENERATION",
        subject_reference=context.subject_reference,
        request_digest=request.request_digest,
        command_id=context.command_id,
        idempotency_key=str(key),
        expected_versions={},
        issued_at=0,
        not_before=0,
        expires_at=0,
        envelope_id=str(uuid4()),
        correlation_id=str(uuid4()),
    )
    owner = BusinessPlatformGenerationOwner.__new__(BusinessPlatformGenerationOwner)
    owner.endpoint = "https://business.test"
    owner.key = ec.generate_private_key(ec.SECP256R1())
    owner.issuer, owner.key_id, owner.audience, owner.expected_peer = "spiffe://air", "air-key", "urn:business", None
    owner.client = AsyncMock()
    owner.client.post.return_value = httpx.Response(200, json={}, request=httpx.Request("POST", "https://business.test"))

    await owner._post(request, delegated, key, "resolve")

    sent = owner.client.post.await_args
    body = json.loads(sent.kwargs["content"])
    assert sent.args[0].endswith("/internal/v1/conversation-inference/resolve")
    assert body["conversationId"] is None and "batch" not in body
    assert body["skillCompletion"]["toolRequestId"] == "tr_s2a"
    assert body["operationalMandate"]["trialPass"] == request.operational_mandate["trialPass"]
    assert body["inputDigest"] == hashlib.sha256(request.input.text.encode()).hexdigest()

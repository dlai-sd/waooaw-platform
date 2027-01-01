# Implements: architecture/reference/components/dma-group-d-inference-build-pack.md §10 (GD-R001, R005, R006, R008, R010, R011, R015, R018, R019)
# Constitutional basis: C-062, C-063, C-078
"""WC-212 governed inference for skills and for the conversation layer, on the WC-134 chain."""

from __future__ import annotations

import copy
import hashlib
import sys
from pathlib import Path
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_conversation_generation import Provider, Store, scenario

from conversation_generation import (
    GenerationRequest,
    GovernedGenerationService,
    canonical,
    conversation_service_key,
    skill_completion_key,
)
from pii.scrubber import ScrubFailedError, scrub

PERSONAL = "Reach Meera on meera.k@example.org or +91 98765 43210, PAN ABCDE1234F, card 4111 1111 1111 1111, from 10.1.2.3."


def build(kind: str, *, conversation: bool = True, extra: dict | None = None, text: str = PERSONAL):
    """The WC-134 scenario re-cut as one of the new operation kinds, with its derived idempotency key."""
    request, context, _, owner, permit = scenario()
    payload = request.model_dump(by_alias=True, mode="json", exclude={"request_digest"})
    payload = {key: value for key, value in payload.items() if value is not None}
    payload["input"]["text"] = text
    payload["operationalMandate"]["conversationOperation"]["kind"] = kind
    if kind == "SKILL_COMPLETION":
        block = {
            "invocationId": str(uuid4()),
            "stepNumber": 2,
            "toolRequestId": "tr_s2a",
            "skillId": "MARKET_RESEARCH_AND_MATURITY",
            "skillVersion": "1.0.0",
            "operation": "PUBLIC_ENRICHMENT",
        }
        payload["skillCompletion"] = block
        key = skill_completion_key(
            type("B", (), {"invocation_id": block["invocationId"], "step_number": 2, "tool_request_id": "tr_s2a"})()
        )
    elif kind == "CONVERSATION_SERVICE":
        block = {"purpose": "ROUTE", "turnId": str(uuid4())}
        payload["conversationService"] = block
        key = conversation_service_key(
            payload["conversationId"], type("B", (), {"turn_id": block["turnId"], "purpose": "ROUTE"})()
        )
    else:
        key = uuid4()
    if not conversation:
        payload.pop("conversationId")
    payload.update(extra or {})
    payload["operationalMandate"]["idempotencyIdentity"] = str(key)
    payload["requestDigest"] = hashlib.sha256(canonical({k: v for k, v in payload.items()})).hexdigest()
    return GenerationRequest.model_validate(payload), context, key, owner, permit


class RecordingProvider(Provider):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.seen: list[str] = []
        self.available_tiers: set[str] | None = None

    async def generate(self, binding, request, permit, authorize, settle):
        self.seen.append(request.input.text)
        return await super().generate(binding, request, permit, authorize, settle)

    async def available(self, binding) -> bool:
        return self.available_tiers is None or binding.tier in self.available_tiers


@pytest.fixture(autouse=True)
def switches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DMA_SKILL_COMPLETION_ENABLED", "true")
    monkeypatch.setenv("DMA_CONVERSATION_LAYER_ENABLED", "true")


@pytest.mark.parametrize("kind", ["SKILL_COMPLETION", "CONVERSATION_SERVICE"])
async def test_a_new_kind_resolves_reserves_generates_and_settles_in_that_order_with_the_input_scrubbed(kind: str) -> None:
    """GD-R001, GD-R008, GD-R019: the model never sees personal data and the result records which classes were replaced."""
    request, context, key, owner, _ = build(kind)
    order: list[str] = []
    owner.resolve.side_effect = lambda *a, **k: (order.append("resolve"), owner.resolve.return_value)[1]
    owner.reserve.side_effect = lambda *a, **k: (order.append("reserve"), owner.reserve.return_value)[1]
    provider = RecordingProvider()
    original_generate = provider.generate

    async def traced(*args, **kwargs):
        order.append("generate")
        return await original_generate(*args, **kwargs)

    provider.generate = traced
    owner.settle.side_effect = lambda *a, **k: order.append("settle")
    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    # The existing chain also re-resolves around settle; only the relative order of the four steps is the contract.
    assert result.state == "COMPLETED" and order.count("settle") == 1 and order.count("generate") == 1
    assert order.index("resolve") < order.index("reserve") < order.index("generate") < order.index("settle")
    sent = provider.seen[0]
    for raw in ("meera.k@example.org", "98765 43210", "ABCDE1234F", "4111 1111 1111 1111", "10.1.2.3"):
        assert raw not in sent
    assert set(result.scrubbed_classes or []) >= {"EMAIL", "PHONE", "PAN", "CARD", "IP_ADDRESS"}
    assert result.model_used == "synthetic-model" and result.fallback_from is None


@pytest.mark.parametrize("kind", ["SKILL_COMPLETION", "CONVERSATION_SERVICE"])
async def test_a_disabled_kind_calls_no_model_and_reserves_nothing(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """GD-R017, GO-R020: the kind stays off until its switch is on."""
    monkeypatch.setenv("DMA_SKILL_COMPLETION_ENABLED", "false")
    monkeypatch.setenv("DMA_CONVERSATION_LAYER_ENABLED", "false")
    request, context, key, owner, _ = build(kind)
    provider = RecordingProvider()
    with pytest.raises(ValueError):
        await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert provider.calls == 0 and owner.resolve.await_count == 0 and owner.reserve.await_count == 0


async def test_conversation_id_is_optional_only_for_a_skill_completion() -> None:
    """GD-R010, GD-R015, GO-R019."""
    request, context, key, owner, _ = build("SKILL_COMPLETION", conversation=False)
    assert request.conversation_id is None
    assert (
        await GovernedGenerationService(Store(), owner, RecordingProvider()).execute(request, context, key, recovery=False)
    ).state == "COMPLETED"
    for kind in ("PROFESSIONAL_RESPONSE", "CONVERSATION_SERVICE"):
        missing, context, key, owner, _ = build(kind, conversation=False)
        with pytest.raises(ValueError):
            await GovernedGenerationService(Store(), owner, RecordingProvider()).execute(missing, context, key, recovery=False)


@pytest.mark.parametrize(
    ("kind", "extra"),
    [
        (
            "CONVERSATION_SERVICE",
            {
                "skillCompletion": {
                    "invocationId": str(uuid4()),
                    "stepNumber": 1,
                    "toolRequestId": "tr_s1a",
                    "skillId": "SKILL_X",
                    "skillVersion": "1",
                    "operation": "OP",
                }
            },
        ),
        ("SKILL_COMPLETION", {"conversationService": {"purpose": "ROUTE", "turnId": str(uuid4())}}),
        ("PROFESSIONAL_RESPONSE", {"conversationService": {"purpose": "COMPOSE", "turnId": str(uuid4())}}),
    ],
)
async def test_a_block_that_belongs_to_another_kind_is_refused(kind: str, extra: dict) -> None:
    request, context, key, owner, _ = build(kind, extra=extra)
    provider = RecordingProvider()
    with pytest.raises(ValueError):
        await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert provider.calls == 0


def test_a_purpose_other_than_route_or_compose_does_not_validate() -> None:
    with pytest.raises(Exception, match="purpose"):
        build("CONVERSATION_SERVICE", extra={"conversationService": {"purpose": "CLASSIFY", "turnId": str(uuid4())}})


async def test_the_same_identity_returns_the_original_result_and_a_different_purpose_is_a_different_request() -> None:
    """GD-R006, GD-R018, GO-R025."""
    request, context, key, owner, _ = build("CONVERSATION_SERVICE")
    store, provider = Store(), RecordingProvider()
    service = GovernedGenerationService(store, owner, provider)
    first = await service.execute(request, context, key, recovery=False)
    again = await service.execute(request, context, key, recovery=False)
    assert first.state == again.state == "COMPLETED" and provider.calls == 1 and owner.reserve.await_count == 1
    assert conversation_service_key(request.conversation_id, request.conversation_service) != conversation_service_key(
        request.conversation_id, request.conversation_service.model_copy(update={"purpose": "COMPOSE"})
    )


async def test_an_unavailable_tier_falls_back_exactly_one_tier_down_and_says_so() -> None:
    """GD-R005, GD-R019."""
    request, context, key, owner, permit = build("SKILL_COMPLETION")
    top = owner.resolve.return_value.model_copy(update={"tier": "FRONTIER", "mandatory_tiers": ["LOCAL", "MID", "FRONTIER"]})
    mid = top.model_copy(update={"tier": "MID", "model": "mid-model"})
    owner.resolve.return_value = top
    owner.resolve_lower_tier = _async(mid)
    owner.reserve.return_value = permit.model_copy(update={"binding": mid})
    provider = RecordingProvider()
    provider.available_tiers = {"MID", "LOCAL"}
    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert (result.state, result.model_used, result.fallback_from) == ("COMPLETED", "mid-model", "FRONTIER")

    request, context, key, owner, permit = build("SKILL_COMPLETION")
    local = top.model_copy(update={"tier": "LOCAL"})
    owner.resolve.return_value = top
    owner.resolve_lower_tier = _async(local)
    provider = RecordingProvider()
    provider.available_tiers = {"LOCAL"}
    refused = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert refused.state == "FAILED" and refused.text is None
    assert provider.calls == 0 and owner.reserve.await_count == 0


def _async(value):
    async def resolve(*_args):
        return value

    return resolve


# --- the scrub step itself (GD-R008) -------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("mail a.b+c@x.co.in now", "EMAIL"),
        ("call 9876543210 or +91 98765 43210", "PHONE"),
        ("PAN ABCDE1234F", "PAN"),
        ("aadhaar 2345 6789 0123", "AADHAAR"),
        ("card 4111-1111-1111-1111", "CARD"),
        ("host 192.168.0.12", "IP_ADDRESS"),
        ("pay meera@okhdfcbank", "UPI_ID"),
    ],
)
def test_the_scrub_replaces_each_recognized_class_and_names_it(text: str, expected: str) -> None:
    result = scrub(text)
    assert expected in result.classes and f"[{expected}]" in result.text


def test_the_scrub_leaves_ordinary_numbers_alone_and_a_non_text_input_fails_closed() -> None:
    kept = "Order 4111 1111 1111 1112 is a failed Luhn number and 12 posts in 90 days stay."
    assert scrub(kept).text == kept and scrub(kept).classes == ()
    with pytest.raises(ScrubFailedError):
        scrub(None)  # type: ignore[arg-type]


async def test_a_failed_scrub_refuses_the_call_with_no_unscrubbed_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    import conversation_generation as module

    def broken(_text: str):
        raise ScrubFailedError("down")

    monkeypatch.setattr(module, "scrub", broken)
    request, context, key, owner, _ = build("SKILL_COMPLETION")
    provider = RecordingProvider()
    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert result.state == "FAILED" and result.text is None and provider.calls == 0 and owner.reserve.await_count == 0


async def test_r016_the_conversation_reply_path_is_scrubbed_before_any_model_sees_the_input() -> None:
    """WC236-R016 scrub leak test (closes GD-R011's scrub-free input): a PROFESSIONAL_RESPONSE input is scrubbed before any model sees it and its
    result keeps the original wire shape, which the Professional Runtime checks key by key."""
    request, context, key, owner, _ = build("PROFESSIONAL_RESPONSE")
    provider = RecordingProvider()
    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert result.state == "COMPLETED"
    for raw in ("meera.k@example.org", "98765 43210", "ABCDE1234F", "4111 1111 1111 1111", "10.1.2.3"):
        assert raw not in provider.seen[0]
    assert (result.model_used, result.fallback_from, result.scrubbed_classes) == (None, None, None)
    assert copy.deepcopy(request.skill_completion) is None and request.conversation_service is None


async def test_r016_the_replacement_route_reuses_the_governed_inference_mechanisms_of_the_retiring_kind() -> None:
    """WC236-R016 replacement qualification: every kind resolves, reserves (financial authority), records evidence, settles once and scrubs,
    so retiring PROFESSIONAL_RESPONSE as a declared operation loses no governed mechanism."""
    outcomes = {}
    for kind in ("PROFESSIONAL_RESPONSE", "SKILL_COMPLETION", "CONVERSATION_SERVICE"):
        request, context, key, owner, _ = build(kind)
        provider = RecordingProvider()
        result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
        outcomes[kind] = (
            result.state,
            bool(result.reservation_id),
            bool(result.commercial_reservation_id),
            bool(result.evidence_id),
            owner.reserve.await_count,
            owner.settle.await_count,
            "98765 43210" in provider.seen[0],
        )
    assert len(set(outcomes.values())) == 1, outcomes
    assert outcomes["SKILL_COMPLETION"][:4] == ("COMPLETED", True, True, True)
    assert outcomes["SKILL_COMPLETION"][-1] is False


async def test_r016_a_failed_scrub_refuses_the_conversation_reply_with_no_unscrubbed_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import conversation_generation as module

    def broken(_text: str):
        raise ScrubFailedError("down")

    monkeypatch.setattr(module, "scrub", broken)
    request, context, key, owner, _ = build("PROFESSIONAL_RESPONSE")
    provider = RecordingProvider()
    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)
    assert result.state == "FAILED" and result.text is None and provider.calls == 0 and owner.reserve.await_count == 0

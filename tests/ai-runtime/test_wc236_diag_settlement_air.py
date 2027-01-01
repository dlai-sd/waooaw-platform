# Architecture-Asset: as-implemented-reference-architecture.md#12.4 | finding F6 | story S5 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 2 (AI Runtime): the governed generation succeeded at the provider, then settlement through the Business Platform owner fails.
CHARACTERISATION tests. Each test asserts the ACTUAL behaviour of the UNCHANGED implementation and carries the PREDICTION (reference architecture
section 12.4 Path B) and the INVARIANT it relates to. Select with: pytest -k wc236_diag (the repository runs --strict-markers, so the selector is the file name).

Levels: the REAL GovernedGenerationService and the REAL HTTP handler `_execute`; the REAL `BusinessPlatformGenerationOwner.settle/_post` (signing, request
building, raise_for_status) over a scripted Business Platform transport; a fake provider and the hosted gateway over a mock HTTP provider; the in-memory
store of the AIR unit tests (its claim/begin_dispatch/save rules are the real store's: the real store is proven on Postgres in batch 1). No paid inference.
A Business Platform 503 is what ConversationInferenceController returns for an OfferingUsageOwnerUnavailableException (controller lines 205-212).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

import test_wc236_diag_stop_release_air as b1
from conversation_generation import GovernedGenerationService, InferenceReceipt
from conversation_generation_owner import BusinessPlatformGenerationOwner
from employment_auth import DelegatedContext
from test_conversation_generation import Provider, Store, content_read, hosted_gateway, hosted_scenario, openai_reply, scenario


class ScriptedBusinessPlatform:
    """The Business Platform's answer to the owner's settle. committed marks whether BP had already done its own work when the reply was lost."""

    def __init__(self, mode: str) -> None:
        self.mode, self.received, self.committed = mode, [], False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.received.append(request.url.path)
        if self.mode == "503":
            return httpx.Response(503, json={"code": "OFFERING_USAGE_OWNER_UNAVAILABLE"})
        if self.mode == "409":
            return httpx.Response(409, json={"code": "INFERENCE_BINDING_CONFLICT"})
        if self.mode == "lost":
            self.committed = True
            raise httpx.ReadTimeout("the reply was lost after Business Platform committed", request=request)
        if self.mode == "connect":
            raise httpx.ConnectError("Business Platform unreachable", request=request)
        return httpx.Response(200, json={})


def _real_owner(bp: ScriptedBusinessPlatform, *, credential: bool = True) -> BusinessPlatformGenerationOwner:
    owner = BusinessPlatformGenerationOwner.__new__(BusinessPlatformGenerationOwner)
    owner.endpoint, owner.issuer, owner.key_id, owner.audience = (
        "https://business.test",
        "spiffe://air",
        "air-key",
        "urn:business",
    )
    owner.key = ec.generate_private_key(ec.SECP256R1()) if credential else None
    owner.client = httpx.AsyncClient(transport=httpx.MockTransport(bp), follow_redirects=False, trust_env=False)
    return owner


def _delegated(request, values, key) -> DelegatedContext:
    now = int(datetime.now(timezone.utc).timestamp())
    return DelegatedContext(
        "1.0",
        "source-key",
        "spiffe://source",
        "source-audience",
        "POST",
        "/source",
        "sourceOperation",
        1,
        values.actor_subject,
        "BP_SESSION",
        values.effective_role,
        values.tenant_id,
        str(request.relationship_ref),
        "SOURCE",
        values.subject_reference,
        request.request_digest,
        values.command_id,
        str(key),
        {},
        now,
        now,
        now + 60,
        str(uuid4()),
        str(uuid4()),
    )


class SettleOwner:
    """resolve, reserve, release and reconcile are the scenario's recording doubles; settle is the real AIR owner over the scripted Business Platform."""

    def __init__(self, base, real) -> None:
        self.resolve, self.reserve, self.release, self.reconcile, self.authorize_content = (
            base.resolve,
            base.reserve,
            base.release,
            base.reconcile,
            base.authorize_content,
        )
        self.settle = real.settle
        self.base = base


@pytest.mark.parametrize("mode", ["503", "409", "lost", "connect"])
async def test_b1_a_failed_settle_after_the_provider_answered_withholds_the_text_and_stores_unresolved_without_releasing(
    mode: str,
) -> None:
    """B1. PREDICTION (12.4 Path B): when the settle fails or BP answers non-2xx, AIR withholds the content and saves UNRESOLVED / PROVIDER_OUTCOME_UNKNOWN without text; it does
    not release once the provider has started; the reservation stays RESERVED for BP.
    INVARIANT: no content without a settled cost (settle-before-release); a provider outcome is never reported as failed-and-free; a swallowed error is not a settlement.
    ACTUAL: CONFIRMED for a 503 (BP's OfferingUsageOwnerUnavailable mapping), a 409, a reply LOST after BP committed, and a connect error. In every case: the provider ran once, the
    provider's text is in no stored or returned field, the stored result is UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN carrying the permit's reservation and commercial ids, and
    owner.release was never called. For the lost reply, BP had received the settle (committed=True) and AIR stores exactly the same as for an outright failure: thrown
    exception versus uncertain outcome are indistinguishable to AIR; the text is withheld in both. Customer content: withheld. Reservation: left for BP (stuck until reconcile)."""
    request, context_values, key, base, permit = scenario()
    bp = ScriptedBusinessPlatform(mode)
    provider, store = Provider(), Store()
    service = GovernedGenerationService(store, SettleOwner(base, _real_owner(bp)), provider)
    result = await service.execute(request, _delegated(request, context_values, key), key, recovery=False)
    assert provider.calls == 1 and bp.received == ["/internal/v1/conversation-inference/settle"]
    assert (result.state, result.reason, result.text) == ("UNRESOLVED", "PROVIDER_OUTCOME_UNKNOWN", None)
    assert (result.reservation_id, result.commercial_reservation_id) == (permit.reservation_id, permit.commercial_reservation_id)
    assert store.result == result and store.writes == 1
    assert base.release.await_count == 0
    assert "Synthetic professional output" not in result.model_dump_json()
    assert bp.committed is (mode == "lost")


async def test_b1_the_hosted_gateway_path_withholds_the_text_the_provider_really_returned_when_the_settle_fails() -> None:
    """B1 (hosted adapter). PREDICTION: same result through the real hosted gateway: settle runs right after the HTTP provider reply and its failure withholds the text.
    ACTUAL: CONFIRMED: the mock provider was called once and answered with text; the response is HTTP 200 with state UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN and no text;
    the provider's reply text appears nowhere in the response; release not called. The customer paid the provider (real spend) for text nobody can read: unbilled at
    BP, unrecorded as spend, content lost; the hold stays RESERVED at the ceiling (8192 + 2048 tokens of the binding's rates)."""
    request, context, key, owner, _permit = hosted_scenario()
    owner.settle.side_effect = httpx.HTTPStatusError(
        "bp unavailable", request=httpx.Request("POST", "https://bp.invalid"), response=httpx.Response(503)
    )
    gateway, _hosted, seen = hosted_gateway(owner, openai_reply(10, 7))
    store = Store()
    service = GovernedGenerationService(store, owner, gateway)
    response = await b1._http(service, request, context, key)
    body = json.loads(response.body)
    assert response.status_code == 200 and len(seen) == 1
    assert (body["state"], body["reason"]) == ("UNRESOLVED", "PROVIDER_OUTCOME_UNKNOWN")
    assert body.get("text") is None
    assert b"Synthetic hosted output" not in response.body
    assert owner.settle.await_count == 1 and owner.release.await_count == 0 and store.result.state == "UNRESOLVED"


async def test_b2_a_non_listed_exception_from_the_settle_escapes_the_service_and_nothing_is_stored_or_released() -> None:
    """B2. PREDICTION: the except list is (ValueError, OSError, TimeoutError, httpx.HTTPError). The owner raises RuntimeError("Workload credential is not yet available")
    when its signing key is unset (the Key Vault form before the first snapshot or after a failed rotation). That is not caught.
    INVARIANT: every reserve reaches a recorded state; an uncertain provider outcome must be stored before the request ends.
    ACTUAL: CONFIRMED (a NEW finding, not in 12.4). After the provider answered, the RuntimeError escapes `execute` and the HTTP handler `_execute` (which has no generic handler): the
    exception reaches the ASGI layer (a 500). No result is saved (store.result None, writes 0), the claim stays (admission and dispatch both claimed), release is not called, and
    the reservation stays RESERVED. The content is withheld (never returned). A redelivery finds the claim taken and the result absent: ORIGINAL_OUTCOME_UNKNOWN, no second provider call."""
    request, context_values, key, base, _permit = scenario()
    bp = ScriptedBusinessPlatform("200")
    provider, store = Provider(), Store()
    service = GovernedGenerationService(store, SettleOwner(base, _real_owner(bp, credential=False)), provider)
    delegated = _delegated(request, context_values, key)
    with pytest.raises(RuntimeError, match="not yet available"):
        await service.execute(request, delegated, key, recovery=False)
    assert provider.calls == 1 and bp.received == []
    assert store.result is None and store.writes == 0 and store.admission_claimed and store.claimed
    assert base.release.await_count == 0
    replay = await service.execute(request, delegated, key, recovery=False)
    assert (replay.state, replay.reason, replay.text) == ("UNRESOLVED", "ORIGINAL_OUTCOME_UNKNOWN", None)
    assert provider.calls == 1 and base.reconcile.await_count == 1


async def test_b2_through_the_http_handler_the_same_escape_is_an_unhandled_exception_not_a_governed_answer() -> None:
    """B2 (HTTP layer). ACTUAL: CONFIRMED: `_execute` re-raises the RuntimeError (no catch-all), so the caller sees a transport-level 500 with no `code`. Compare B1, where the same
    fault of BP yields a governed 200 UNRESOLVED body. The PR/BP callers treat any non-200 as unresolved; the AIR record of the attempt is missing."""
    request, context, key, owner, _permit = scenario()
    owner.settle.side_effect = RuntimeError("Workload credential is not yet available")
    store = Store()
    with pytest.raises(RuntimeError, match="not yet available"):
        await b1._http(GovernedGenerationService(store, owner, Provider()), request, context, key)
    assert store.result is None and owner.release.await_count == 0


async def test_b3_a_replay_with_the_same_key_never_dispatches_again_and_even_a_healed_reservation_does_not_restore_the_text() -> (
    None
):
    """B3. PREDICTION: replay finds the stored UNRESOLVED result and calls owner.reconcile; it does not re-dispatch; if BP reports SETTLED the result stays UNRESOLVED and gains the
    financial evidence ("Financial knowledge does not restore output or authorize another attempt").
    INVARIANT: no second provider call; a settled cost must come with retrievable content, or with an explicit refusal of it.
    ACTUAL: CONFIRMED. (a) Reconcile answers UNRESOLVED: the stored result is returned unchanged, provider calls stay 1. (b) BP reconciles and reports SETTLED for the same reservation:
    the replay still returns UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN with no text and the receipt's evidence id; the generation endpoint for recovery (`recover-content`) returns the
    stored UNRESOLVED result with no text. The customer is charged (SETTLED) and has no content, now permanently: financial healing never heals the content."""
    request, context_values, key, base, permit = scenario()
    provider, store = Provider(), Store()
    service = GovernedGenerationService(store, SettleOwner(base, _real_owner(ScriptedBusinessPlatform("503"))), provider)
    delegated = _delegated(request, context_values, key)
    first = await service.execute(request, delegated, key, recovery=False)
    same = await service.execute(request, delegated, key, recovery=False)
    assert same == first and provider.calls == 1 and base.reconcile.await_count == 1
    base.reconcile.return_value = InferenceReceipt(
        state="SETTLED",
        reservationId=permit.reservation_id,
        commercialReservationId=permit.commercial_reservation_id,
        evidenceId=permit.evidence_id,
        maximumCostPaise=permit.maximum_cost_paise,
        expiresAt=permit.expires_at,
    )
    healed = await service.execute(request, delegated, key, recovery=False)
    assert (healed.state, healed.reason, healed.text) == ("UNRESOLVED", "PROVIDER_OUTCOME_UNKNOWN", None)
    assert healed.evidence_id == permit.evidence_id and provider.calls == 1
    by_reconcile = await service.execute(request, delegated, key, recovery=True)
    assert by_reconcile.state == "UNRESOLVED" and by_reconcile.text is None and provider.calls == 1
    body, reader, read_key = content_read(request)
    recovered = await service.recover_content(body, reader, read_key)
    assert recovered.result.state == "UNRESOLVED" and recovered.result.text is None

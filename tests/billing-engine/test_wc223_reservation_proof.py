# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# Constitutional basis: C-001, C-059, C-063
"""The reservation proof the Business Platform asks before it mints a trial model pass: a reservation is held only while it is RESERVED and
unexpired, only on the relationship's own TRIAL account, and the route answers 404 for anything else."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from trial import router as trial_router
from trial import spend_routes
from trial.reservation_proof import reservation_proof
from trial.spend_cap import TranchePolicy, TrialSpend, cap_grant
from wallet.ledger import WalletLedger
from wallet.platform_accounts import PlatformAccounts

TENANT = uuid.UUID("11111111-1111-4111-8111-111111111111")
OTHER_TENANT = uuid.UUID("22222222-2222-4222-8222-222222222222")
RELATIONSHIP = uuid.UUID("44444444-4444-4444-8444-444444444444")
OTHER_RELATIONSHIP = uuid.UUID("66666666-6666-4666-8666-666666666666")
EVIDENCE = uuid.UUID("55555555-5555-4555-8555-555555555555")
SHARES = {"T1": 40, "T2": 20, "T3": 20, "T4": 20}
ON = SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=True, TRIAL_SPEND_CAP_PAISE=20000, TRIAL_TRANCHE_SHARES=SHARES)


async def _reserved(session, paise: int = 300, turn: str = "turn-1"):
    now = datetime.now(timezone.utc)
    await PlatformAccounts(session).credit_trial_grant(
        TENANT,
        RELATIONSHIP,
        "DMA",
        "1.0.0",
        uuid.uuid4(),
        now - timedelta(hours=1),
        now + timedelta(days=14),
        grant=cap_grant(ON, None, "DMA", "1.0.0"),
    )
    receipt = await TrialSpend(session, TranchePolicy(SHARES)).reserve(
        TENANT, RELATIONSHIP, turn, "model.mid", paise, "T4", EVIDENCE
    )
    return receipt.reservation_id


async def test_a_live_reservation_is_held_with_its_paise(wallet_db):
    async with wallet_db() as session, session.begin():
        reservation = await _reserved(session, 300)
        proof = await reservation_proof(session, TENANT, RELATIONSHIP, reservation)

    assert proof is not None
    assert (proof["held"], proof["heldPaise"], proof["state"]) == (True, 300, "RESERVED")
    assert (proof["tenantId"], proof["relationshipId"], proof["reservationId"]) == (
        str(TENANT),
        str(RELATIONSHIP),
        str(reservation),
    )


async def test_a_settled_released_or_expired_reservation_holds_nothing(wallet_db):
    async with wallet_db() as session, session.begin():
        settled = await _reserved(session, 300, "turn-s")
        released = await TrialSpend(session, TranchePolicy(SHARES)).reserve(
            TENANT, RELATIONSHIP, "turn-r", "model.mid", 200, "T4", EVIDENCE
        )
        ledger = WalletLedger(session)
        await ledger.settle(TENANT, settled, 120, uuid.uuid4())
        await ledger.release(TENANT, released.reservation_id, uuid.uuid4())
        live = await TrialSpend(session, TranchePolicy(SHARES)).reserve(
            TENANT, RELATIONSHIP, "turn-e", "model.mid", 100, "T4", EVIDENCE
        )
        after_hold = datetime.now(timezone.utc) + timedelta(hours=2)
        proofs = [
            await reservation_proof(session, TENANT, RELATIONSHIP, settled),
            await reservation_proof(session, TENANT, RELATIONSHIP, released.reservation_id),
            await reservation_proof(session, TENANT, RELATIONSHIP, live.reservation_id, now=after_hold),
        ]

    assert [(proof["state"], proof["held"], proof["heldPaise"]) for proof in proofs] == [
        ("SETTLED", False, 0),
        ("RELEASED", False, 0),
        ("RESERVED", False, 0),
    ]


async def test_another_tenant_relationship_or_unknown_reservation_is_not_found(wallet_db):
    async with wallet_db() as session, session.begin():
        reservation = await _reserved(session)
        assert await reservation_proof(session, OTHER_TENANT, RELATIONSHIP, reservation) is None
        assert await reservation_proof(session, TENANT, OTHER_RELATIONSHIP, reservation) is None
        assert await reservation_proof(session, TENANT, RELATIONSHIP, uuid.uuid4()) is None


@pytest.fixture
def route(wallet_db, monkeypatch):
    """The signed private route with the mutual-TLS and signature check replaced by the context it would have verified."""
    state = SimpleNamespace(tenant=TENANT, relationship=RELATIONSHIP, key="", enabled=True, seen=[])

    def verified(request, route_name, operation, body, predicate):
        context = SimpleNamespace(
            tenant_id=str(state.tenant),
            relationship_id=str(state.relationship),
            actor_subject="business-platform",
            correlation_id="corr-1",
            idempotency_key=state.key,
        )
        state.seen.append((route_name, operation, body))
        assert predicate(context)
        return context

    monkeypatch.setattr(spend_routes, "_verify", verified)
    monkeypatch.setattr(spend_routes, "get_session_factory", lambda: wallet_db)
    monkeypatch.setattr(
        spend_routes, "Settings", lambda: ON if state.enabled else SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=False)
    )
    return state


def _request():
    return SimpleNamespace(headers={"X-Correlation-ID": "corr-1"}, method="POST", scope={}, app=SimpleNamespace(state=SimpleNamespace()))


async def _ask(route, relationship, reservation):
    route.key = str(uuid.uuid4())
    return await spend_routes.trial_spend_proof(
        relationship, spend_routes.TrialSpendProofRequest(reservationId=reservation), _request(), route.key
    )


async def test_the_signed_route_answers_the_proof_for_the_tenant_the_signature_names(wallet_db, route):
    async with wallet_db() as session, session.begin():
        reservation = await _reserved(session, 450)

    proof = await _ask(route, RELATIONSHIP, reservation)

    assert (proof["held"], proof["heldPaise"], proof["tenantId"]) == (True, 450, str(TENANT))
    assert route.seen[0][:2] == (spend_routes.PROOF_ROUTE, spend_routes.PROOF_OPERATION)


async def test_another_tenant_relationship_or_reservation_is_404_on_the_signed_route(wallet_db, route):
    async with wallet_db() as session, session.begin():
        reservation = await _reserved(session)

    route.relationship = OTHER_RELATIONSHIP
    with pytest.raises(HTTPException) as other_relationship:
        await _ask(route, OTHER_RELATIONSHIP, reservation)
    route.relationship, route.tenant = RELATIONSHIP, OTHER_TENANT
    with pytest.raises(HTTPException) as other_tenant:
        await _ask(route, RELATIONSHIP, reservation)
    route.tenant = TENANT
    with pytest.raises(HTTPException) as unknown:
        await _ask(route, RELATIONSHIP, uuid.uuid4())

    assert [error.value.status_code for error in (other_relationship, other_tenant, unknown)] == [404, 404, 404]


async def test_the_route_does_not_exist_until_the_spend_cap_is_on_and_refuses_an_unsigned_call(wallet_db, route, monkeypatch):
    route.enabled = False
    with pytest.raises(HTTPException) as off:
        await _ask(route, RELATIONSHIP, uuid.uuid4())
    assert off.value.status_code == 404

    route.enabled = True
    monkeypatch.undo()
    monkeypatch.setattr(spend_routes, "Settings", lambda: ON)
    with pytest.raises(HTTPException) as unsigned:
        await spend_routes.trial_spend_proof(
            RELATIONSHIP, spend_routes.TrialSpendProofRequest(reservationId=uuid.uuid4()), _request(), str(uuid.uuid4())
        )
    assert unsigned.value.status_code == 401


def test_no_shared_token_route_for_the_proof_remains():
    assert not hasattr(trial_router, "get_reservation_proof")
    assert all(getattr(route_, "path", "") != "/trial/reservation-proof" for route_ in trial_router.router.routes)


def test_the_proof_request_names_the_setup_grant_only_when_a_hire_pass_asks():
    """WC236-R002: a trial's body is unchanged (so its signed digest is); a hire's names the SETUP_GRANT account; no other account class is accepted."""
    reservation = str(uuid.uuid4())
    plain = spend_routes.TrialSpendProofRequest.model_validate({"reservationId": reservation})
    hire = spend_routes.TrialSpendProofRequest.model_validate({"reservationId": reservation, "accountClass": "SETUP_GRANT"})
    assert plain.model_dump(by_alias=True, mode="json", exclude_none=True) == {"reservationId": reservation}
    assert hire.model_dump(by_alias=True, mode="json", exclude_none=True) == {
        "accountClass": "SETUP_GRANT",
        "reservationId": reservation,
    }
    with pytest.raises(ValueError):
        spend_routes.TrialSpendProofRequest.model_validate({"reservationId": reservation, "accountClass": "ACQUISITION"})


async def test_a_trial_reservation_is_not_a_setup_grant_proof_and_an_unknown_account_class_finds_nothing(wallet_db):
    async with wallet_db() as session, session.begin():
        reservation = await _reserved(session)
        assert await reservation_proof(session, TENANT, RELATIONSHIP, reservation, account_class="SETUP_GRANT") is None
        assert await reservation_proof(session, TENANT, RELATIONSHIP, reservation, account_class="ACQUISITION") is None
        assert (await reservation_proof(session, TENANT, RELATIONSHIP, reservation))["held"] is True

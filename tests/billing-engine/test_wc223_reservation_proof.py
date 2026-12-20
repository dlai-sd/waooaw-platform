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


async def test_the_route_answers_the_proof_and_404_when_there_is_none(wallet_db, monkeypatch):
    monkeypatch.setattr("database.get_session_factory", lambda: wallet_db)
    async with wallet_db() as session, session.begin():
        reservation = await _reserved(session, 450)

    proof = await trial_router.get_reservation_proof(TENANT, RELATIONSHIP, reservation)
    with pytest.raises(HTTPException) as missing:
        await trial_router.get_reservation_proof(TENANT, OTHER_RELATIONSHIP, reservation)

    assert (proof["held"], proof["heldPaise"]) == (True, 450)
    assert missing.value.status_code == 404


async def test_the_route_requires_the_operations_token():
    with pytest.raises(HTTPException) as refused:
        await trial_router._require_ops_auth(None, SimpleNamespace(OPS_AUTH_TOKEN="secret"))
    with pytest.raises(HTTPException) as wrong:
        await trial_router._require_ops_auth("other", SimpleNamespace(OPS_AUTH_TOKEN="secret"))

    assert (refused.value.status_code, wrong.value.status_code) == (403, 403)
    assert await trial_router._require_ops_auth("secret", SimpleNamespace(OPS_AUTH_TOKEN="secret")) is None

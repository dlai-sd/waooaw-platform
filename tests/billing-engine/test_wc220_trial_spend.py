# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §7 T4-06 to T4-10 (WC220-R018, WC220-R036, WC220-R056)
# Constitutional basis: C-001, C-059, C-101
"""The 200-rupee trial cap: the grant lot, reservations before calls, tranches that follow engagement, the at-cap answer and the
acquisition-cost view. Everything is behind TRIAL_SPEND_CAP_ENABLED; with it off the delivered grant is unchanged and no route answers."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from trial import spend_routes
from trial.acquisition_cost import spend_by_trial
from trial.service import TrialService
from trial.spend_cap import (
    CAP_REACHED,
    NO_GRANT,
    STILL_LEARNING_KEY,
    TRANCHE_NOT_RELEASED,
    TranchePolicy,
    TrialSpend,
    cap_grant,
    cap_paise_from,
    spend_cap_enabled,
    turn_key,
)
from wallet.entity_models import WalletError
from wallet.ledger import WalletLedger
from wallet.platform_accounts import PlatformAccounts

TENANT = uuid.UUID("11111111-1111-4111-8111-111111111111")
RELATIONSHIP = uuid.UUID("44444444-4444-4444-8444-444444444444")
EVIDENCE = uuid.UUID("55555555-5555-4555-8555-555555555555")
SHARES = {"T1": 40, "T2": 20, "T3": 20, "T4": 20}
ON = SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=True, TRIAL_SPEND_CAP_PAISE=20000, TRIAL_TRANCHE_SHARES=SHARES)


def _window() -> tuple[datetime, datetime]:
    now = datetime.now(timezone.utc)
    return now - timedelta(hours=1), now + timedelta(days=14)


async def _grant(session, trial_id: uuid.UUID | None = None, relationship: uuid.UUID = RELATIONSHIP, settings=ON) -> uuid.UUID:
    trial_id = trial_id or uuid.uuid4()
    grant = cap_grant(settings, None, "DMA", "1.0.0")
    await PlatformAccounts(session).credit_trial_grant(
        TENANT, relationship, "DMA", "1.0.0", trial_id, *_window(), grant=grant
    )
    return trial_id


def _spend(session) -> TrialSpend:
    return TrialSpend(session, TranchePolicy(SHARES))


async def _reserve(spend: TrialSpend, run: str, step: int, paise: int, tranche: str = "T4", component: str = "model.mid"):
    return await spend.reserve(TENANT, RELATIONSHIP, f"{run}:{step}", component, paise, tranche, EVIDENCE)


# --- R056 the switch ------------------------------------------------------------------------------------------------------------


def test_r056_the_cap_reads_only_an_exact_true_and_off_leaves_the_delivered_grant():
    assert spend_cap_enabled(ON) and not spend_cap_enabled(SimpleNamespace()) and not spend_cap_enabled(SimpleNamespace(TRIAL_SPEND_CAP_ENABLED="true"))
    assert cap_grant(SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=False), None, "DMA", "1.0.0") is None
    assert cap_grant(SimpleNamespace(), None, "DMA", "1.0.0") is None
    assert cap_paise_from(SimpleNamespace(TRIAL_SPEND_CAP_PAISE=True)) == 20000


async def test_r018_the_lot_is_200_rupees_from_the_setting_and_a_founder_grant_version_wins(wallet_db):
    capped = cap_grant(ON, None, "DMA", "1.0.0")
    assert (capped.paise, capped.grant_kind, capped.disabled) == (20000, "TRIAL", False)
    founder = SimpleNamespace(version_id=uuid.uuid4(), paise=5000)
    assert cap_grant(ON, founder, "DMA", "1.0.0") is founder
    async with wallet_db() as session:
        service = TrialService(session_factory=wallet_db, settings=ON)
        assert (await service._lookup_trial_grant("DMA", "1.0.0")).paise == 20000
        off = TrialService(session_factory=wallet_db, settings=SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=False))
        assert await off._lookup_trial_grant("DMA", "1.0.0") is None


# --- T4-06 spend never exceeds the lot ----------------------------------------------------------------------------------------------


async def test_t4_06_spend_never_exceeds_the_20000_paise_lot_even_when_the_planner_asks_for_more(wallet_db):
    async with wallet_db() as session, session.begin():
        await _grant(session)
        spend = _spend(session)
        with pytest.raises(WalletError) as too_much:
            await _reserve(spend, "run-1", 0, 20001)
        first = await _reserve(spend, "run-1", 1, 15000)
        second = await _reserve(spend, "run-1", 2, 5000)
        with pytest.raises(WalletError) as at_cap:
            await _reserve(spend, "run-1", 3, 1)
        snapshot = await spend.snapshot(TENANT, RELATIONSHIP, "T4")

    assert too_much.value.code == CAP_REACHED and at_cap.value.code == CAP_REACHED
    assert (first.reserved_paise, second.reserved_paise) == (15000, 5000)
    assert snapshot.exposure_paise == 20000 and snapshot.remaining_to_cap_paise == 0


async def test_t4_06_a_hold_made_outside_the_policy_still_counts_and_the_lot_itself_refuses(wallet_db):
    async with wallet_db() as session, session.begin():
        await _grant(session)
        ledger = WalletLedger(session)
        account = await ledger.find_account(TENANT, "TRIAL", relationship_id=RELATIONSHIP)
        await ledger.reserve(account, "model.mid", 19990, datetime.now(timezone.utc) + timedelta(hours=1), _identity(), uuid.uuid4())
        with pytest.raises(WalletError) as refused:
            await _reserve(_spend(session), "run-2", 0, 100)
        with pytest.raises(WalletError) as lot:
            await ledger.reserve(account, "model.mid", 100, datetime.now(timezone.utc) + timedelta(hours=1), _identity(), uuid.uuid4())

    assert refused.value.code == CAP_REACHED
    assert lot.value.code == "WALLET_INSUFFICIENT"


def _identity():
    from wallet.entity_models import ReservationIdentity

    return ReservationIdentity()


async def test_t4_06_no_trial_account_or_grant_fails_closed(wallet_db):
    async with wallet_db() as session, session.begin():
        with pytest.raises(WalletError) as missing:
            await _reserve(_spend(session), "run-3", 0, 100, tranche="T1")
    assert missing.value.code == NO_GRANT


# --- T4-07 reserve before, settle after, replay once, release returns the hold ---------------------------------------------------


async def test_t4_07_a_replayed_turn_reserves_once_and_a_different_amount_for_the_same_turn_conflicts(wallet_db):
    async with wallet_db() as session, session.begin():
        await _grant(session)
        spend = _spend(session)
        first = await _reserve(spend, "run-4", 0, 3000)
        replay = await _reserve(spend, "run-4", 0, 3000)
        with pytest.raises(WalletError) as conflict:
            await _reserve(spend, "run-4", 0, 2000)
        snapshot = await spend.snapshot(TENANT, RELATIONSHIP, "T4")

    assert first.reservation_id == turn_key(RELATIONSHIP, "run-4:0") == replay.reservation_id
    assert (first.replayed, replay.replayed) == (False, True)
    assert conflict.value.code == "WALLET_IDEMPOTENCY_CONFLICT"
    assert snapshot.reserved_paise == 3000


async def test_t4_07_settlement_returns_the_unused_part_and_a_release_returns_the_whole_hold(wallet_db):
    async with wallet_db() as session, session.begin():
        await _grant(session)
        spend, ledger = _spend(session), WalletLedger(session)
        held = await _reserve(spend, "run-5", 0, 3000)
        unused = await _reserve(spend, "run-5", 1, 2000)
        assert (await spend.snapshot(TENANT, RELATIONSHIP, "T4")).exposure_paise == 5000
        await ledger.settle(TENANT, held.reservation_id, 1200, uuid.uuid4())
        await ledger.release(TENANT, unused.reservation_id, uuid.uuid4())
        snapshot = await spend.snapshot(TENANT, RELATIONSHIP, "T4")

    assert (snapshot.settled_paise, snapshot.reserved_paise, snapshot.remaining_to_cap_paise) == (1200, 0, 18800)


# --- T4-08 tranches ----------------------------------------------------------------------------------------------------------------


def test_t4_08_the_shares_must_name_the_four_tranches_and_sum_to_100():
    policy = TranchePolicy(SHARES)
    assert [policy.released_paise(20000, tranche) for tranche in ("T1", "T2", "T3", "T4")] == [8000, 12000, 16000, 20000]
    assert policy.released_paise(20001, "T1") == 8000 and policy.released_paise(333, "T4") == 333
    for bad in ({"T1": 50, "T2": 20, "T3": 20, "T4": 20}, {"T1": 100}, {"T1": 40, "T2": 20, "T3": 20, "T4": -20, "T5": 40}):
        with pytest.raises(WalletError):
            TranchePolicy(bad)
    with pytest.raises(WalletError):
        policy.released_paise(20000, "T9")


async def test_t4_08_a_silent_owner_opens_only_the_first_tranche_and_engagement_opens_more(wallet_db):
    async with wallet_db() as session, session.begin():
        await _grant(session)
        spend = _spend(session)
        await _reserve(spend, "run-6", 0, 8000, tranche="T1")
        with pytest.raises(WalletError) as silent:
            await _reserve(spend, "run-6", 1, 1, tranche="T1")
        await _reserve(spend, "run-6", 2, 4000, tranche="T2")
        with pytest.raises(WalletError) as second:
            await _reserve(spend, "run-6", 3, 1, tranche="T2")
        position = await spend.snapshot(TENANT, RELATIONSHIP, "T3")

    assert silent.value.code == TRANCHE_NOT_RELEASED and second.value.code == TRANCHE_NOT_RELEASED
    assert position.released_paise == 16000 and position.remaining_released_paise == 4000
    assert position.released_paise <= position.cap_paise


# --- T4-09 at the cap ----------------------------------------------------------------------------------------------------------------


async def test_t4_09_at_the_cap_the_answer_carries_the_still_learning_key_and_no_top_up(wallet_db):
    async with wallet_db() as session, session.begin():
        await _grant(session)
        spend = _spend(session)
        before = (await spend.snapshot(TENANT, RELATIONSHIP, "T4")).as_payload()
        await _reserve(spend, "run-7", 0, 20000)
        at_cap = (await spend.snapshot(TENANT, RELATIONSHIP, "T4")).as_payload()

    assert before["atCap"] is False and before["messageKey"] is None
    assert at_cap["atCap"] is True and at_cap["messageKey"] == STILL_LEARNING_KEY == "trial.spend.still_learning"
    assert not any("top" in key.lower() for key in at_cap)


# --- T4-10 the acquisition-cost view sees the reservation's tranche and settlement -----------------------------------------------------


async def test_t4_10_the_view_groups_settled_spend_by_the_tranche_the_reservation_pinned(wallet_db):
    async with wallet_db() as session, session.begin():
        trial_id = await _grant(session)
        spend, ledger = _spend(session), WalletLedger(session)
        one = await _reserve(spend, "run-8", 0, 3000, tranche="T1", component="model.mid")
        two = await _reserve(spend, "run-8", 1, 1000, tranche="T2", component="observe.read")
        await ledger.settle(TENANT, one.reservation_id, 2500, uuid.uuid4())
        await ledger.settle(TENANT, two.reservation_id, 900, uuid.uuid4())
        cost = (await spend_by_trial(session, [trial_id]))[trial_id]

    assert (cost.cap_paise, cost.settled_paise, cost.reserved_paise) == (20000, 3400, 0)
    assert dict(cost.by_tranche) == {"T1": 2500, "T2": 900}
    assert dict(cost.by_component) == {"model.mid": 2500, "observe.read": 900}


# --- the private routes ---------------------------------------------------------------------------------------------------------------


@pytest.fixture
def routes(wallet_db, monkeypatch):
    state = SimpleNamespace(on=True, key="")

    def verified(request, route, operation, body, predicate):
        context = SimpleNamespace(
            tenant_id=str(TENANT),
            relationship_id=str(RELATIONSHIP),
            actor_subject="professional-runtime",
            correlation_id="corr-1",
            idempotency_key=state.key,
        )
        assert predicate(context)
        return context

    monkeypatch.setattr(spend_routes, "_verify", verified)
    monkeypatch.setattr(spend_routes, "get_session_factory", lambda: wallet_db)
    monkeypatch.setattr(
        spend_routes, "Settings", lambda: ON if state.on else SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=False)
    )
    state.factory = wallet_db
    return state


def _request():
    return SimpleNamespace(headers={"X-Correlation-ID": "corr-1"}, method="POST", scope={}, app=SimpleNamespace(state=SimpleNamespace()))


def _body(run="run-9", step=0, paise=3000, tranche="T1"):
    return spend_routes.TrialSpendReserveRequest.model_validate(
        {"turnId": f"{run}:{step}", "componentId": "model.mid", "paise": paise, "tranche": tranche, "ownerEvidenceId": str(EVIDENCE)}
    )


async def _call_reserve(routes, body):
    key = str(turn_key(RELATIONSHIP, body.turn_id))
    routes.key = key
    return await spend_routes.reserve_trial_spend(RELATIONSHIP, body, _request(), key)


async def test_t4_07_the_reserve_route_replays_refuses_in_typed_results_and_binds_the_key_to_the_turn(routes):
    async with routes.factory() as session, session.begin():
        await _grant(session)

    first = await _call_reserve(routes, _body())
    replay = await _call_reserve(routes, _body())
    refused = await _call_reserve(routes, _body(step=1, paise=6000))  # 3000 + 6000 is beyond the first tranche (8000)
    assert (first["status"], first["reservedPaise"], first["replayed"]) == ("RESERVED", 3000, False)
    assert replay["replayed"] is True and replay["reservationId"] == first["reservationId"]
    assert refused["status"] == "REFUSED" and refused["code"] == TRANCHE_NOT_RELEASED and refused["reservedPaise"] == 0
    assert refused["spend"]["releasedPaise"] == 8000

    routes.key = str(uuid.uuid4())
    with pytest.raises(HTTPException) as mismatch:
        await spend_routes.reserve_trial_spend(RELATIONSHIP, _body(), _request(), routes.key)
    assert mismatch.value.status_code == 422

    capped = await _call_reserve(routes, _body(step=2, paise=20001, tranche="T4"))
    assert capped["status"] == "REFUSED" and capped["code"] == CAP_REACHED


async def test_t4_06_the_remaining_route_reads_the_position_and_an_absent_grant_is_404(routes):
    key = str(uuid.uuid4())
    routes.key = key
    body = spend_routes.TrialSpendRemainingRequest(tranche="T2")
    with pytest.raises(HTTPException) as absent:
        await spend_routes.trial_spend_remaining(RELATIONSHIP, body, _request(), key)
    assert absent.value.status_code == 404

    async with routes.factory() as session, session.begin():
        await _grant(session)
    position = await spend_routes.trial_spend_remaining(RELATIONSHIP, body, _request(), key)
    assert (position["capPaise"], position["releasedPaise"], position["remainingReleasedPaise"]) == (20000, 12000, 12000)


async def test_r056_with_the_switch_off_neither_route_answers_and_nothing_is_held(routes):
    async with routes.factory() as session, session.begin():
        await _grant(session)
    routes.on = False
    with pytest.raises(HTTPException) as reserve:
        await _call_reserve(routes, _body())
    with pytest.raises(HTTPException) as remaining:
        await spend_routes.trial_spend_remaining(
            RELATIONSHIP, spend_routes.TrialSpendRemainingRequest(tranche="T1"), _request(), str(uuid.uuid4())
        )
    assert reserve.value.status_code == remaining.value.status_code == 404
    async with routes.factory() as session:
        assert (await _spend(session).snapshot(TENANT, RELATIONSHIP, "T4")).reserved_paise == 0

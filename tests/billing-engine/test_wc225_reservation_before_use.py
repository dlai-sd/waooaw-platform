# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §Story 6 R051
# Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R051
# Constitutional basis: C-051, C-059, C-088, C-091
"""WC-225 R051: no spend without a reservation, and the settle semantics the Business Platform relies on.

The Business Platform settles actualUnits = min(units, held) and releases the remainder; these tests pin the billing side of that
contract (the service is read, not changed): a hold is needed before any use, a refused reserve holds nothing, a settle at or below
the hold frees the remainder in the same step, a settle above the hold is not clamped by billing (it fences the allocation), a replay
is idempotent and an expired hold cannot be settled.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from test_wc212_credit_guard_postgres import SETTINGS, identity, seed, world  # noqa: F401  (fixtures and helpers)

from meter.credit_guard import DENY, NEEDS_OWNER_YES, PROCEED, ComponentFacts, EstimateItem, decide


def _facts(*, granted: int | None = 10, reserved: int = 0, status: str | None = "ACTIVE", fenced: bool = False) -> dict:
    return {
        "unit.a": ComponentFacts("unit.a", status, True, 3, 2, "rate", granted, reserved, 0, fenced),
    }


def test_the_estimate_refuses_or_asks_the_owner_and_never_holds_anything() -> None:
    """Without a priced unit the call does not run; without allowance the owner must say yes first."""
    assert decide([EstimateItem("unit.a", 2)], _facts()).decision == PROCEED
    unknown = decide([EstimateItem("unit.a", 2)], _facts(status="PENDING_FOUNDER_AUTH"))
    assert (unknown.decision, unknown.reason) == (DENY, "PRICE_UNKNOWN")
    assert decide([EstimateItem("other", 1)], _facts()).decision == DENY
    reached = decide([EstimateItem("unit.a", 4)], _facts(granted=10, reserved=8))
    assert (reached.decision, reached.reason) == (NEEDS_OWNER_YES, "ALLOWANCE_REACHED")
    assert decide([EstimateItem("unit.a", 1)], _facts(fenced=True)).decision == NEEDS_OWNER_YES
    with pytest.raises(ValueError, match="ESTIMATE_REQUEST_INVALID"):
        decide([EstimateItem("unit.a", 0)], _facts())


async def _allocation(sessions, row: dict) -> tuple[int, int, bool]:
    from sqlalchemy import text

    async with sessions() as session:
        result = (
            await session.execute(
                text(
                    "SELECT reserved_units, settled_units, admission_fenced "
                    "FROM business.offering_component_allocations WHERE allocation_id = :a"
                ),
                {"a": row["allocation"]},
            )
        ).one()
    return int(result[0]), int(result[1]), bool(result[2])


@pytest.mark.integration
def test_no_reservation_means_no_settle_and_an_unavailable_allowance_refuses_the_hold(world) -> None:  # noqa: F811
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=3)
        service = OfferingAllowanceService(sessions, SETTINGS)
        who = identity(row)
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_RESERVATION_NOT_FOUND"):
            await service.settle(who, uuid4(), 1, uuid4())
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_RESERVATION_NOT_FOUND"):
            await service.release(who, uuid4(), uuid4())
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_EXHAUSTED"):
            await service.reserve(identity(row, units_digest="b" * 64), 4)
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_REQUEST_INVALID"):
            await service.reserve(identity(row, units_digest="c" * 64), 0)
        assert await _allocation(sessions, row) == (0, 0, False)
        unpriced = await seed(sessions, granted=3, price_known=False)
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_AUTHORITY_UNAVAILABLE"):
            await service.reserve(identity(unpriced), 1)
        assert await _allocation(sessions, unpriced) == (0, 0, False)
        await engine.dispose()

    asyncio.run(run())


@pytest.mark.integration
def test_a_settle_at_or_below_the_hold_frees_the_remainder_atomically_and_a_replay_changes_nothing(world) -> None:  # noqa: F811
    from meter.allowance_service import AllowanceConflict, OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=10)
        service = OfferingAllowanceService(sessions, SETTINGS)
        who = identity(row)
        held = await service.reserve(who, 6)
        assert (held.state, held.maximum_units) == ("RESERVED", 6)
        assert await _allocation(sessions, row) == (6, 0, False)

        evidence = uuid4()
        settled = await service.settle(who, held.reservation_id, 2, evidence)
        assert settled.state == "SETTLED"
        # The whole hold left reserved and only the actual units became settled: the remainder is free again.
        assert await _allocation(sessions, row) == (0, 2, False)

        replay = await service.settle(who, held.reservation_id, 2, evidence)
        assert replay.replayed is True
        assert await _allocation(sessions, row) == (0, 2, False)
        with pytest.raises(AllowanceConflict, match="ALLOWANCE_SETTLEMENT_CONFLICT"):
            await service.settle(who, held.reservation_id, 3, evidence)
        with pytest.raises(AllowanceConflict, match="ALLOWANCE_SETTLEMENT_CONFLICT"):
            await service.settle(who, held.reservation_id, 2, uuid4())
        assert await _allocation(sessions, row) == (0, 2, False)

        # A zero-use settle (the model was never called) frees the whole hold.
        second = identity(row, units_digest="d" * 64)
        none = await service.reserve(second, 4)
        await service.settle(second, none.reservation_id, 0, uuid4())
        assert await _allocation(sessions, row) == (0, 2, False)
        with pytest.raises(AllowanceConflict, match="ALLOWANCE_USAGE_INVALID"):
            await service.settle(second, none.reservation_id, -1, uuid4())
        await engine.dispose()

    asyncio.run(run())


@pytest.mark.integration
def test_a_settle_above_the_hold_is_not_clamped_by_billing_and_fences_the_allocation(world) -> None:  # noqa: F811
    """Why the Business Platform sends min(units, held): billing records what it is told and then stops new admissions."""
    from meter.allowance_service import OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=10)
        service = OfferingAllowanceService(sessions, SETTINGS)
        who = identity(row)
        held = await service.reserve(who, 2)
        await service.settle(who, held.reservation_id, 5, uuid4())
        assert await _allocation(sessions, row) == (0, 5, True)

        from meter.allowance_service import AllowanceDenied

        with pytest.raises(AllowanceDenied, match="ALLOWANCE_ADMISSION_FENCED"):
            await service.reserve(identity(row, units_digest="e" * 64), 1)
        await engine.dispose()

    asyncio.run(run())


@pytest.mark.integration
def test_a_released_or_expired_hold_cannot_be_settled(world) -> None:  # noqa: F811
    from meter.allowance_service import AllowanceConflict, AllowanceDenied, OfferingAllowanceService
    from meter.reservation_sweeper import ReservationSweeper

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=10)
        service = OfferingAllowanceService(sessions, SETTINGS)

        released_identity = identity(row)
        released = await service.reserve(released_identity, 3)
        non_dispatch = uuid4()
        await service.release(released_identity, released.reservation_id, non_dispatch)
        assert (await service.release(released_identity, released.reservation_id, non_dispatch)).replayed is True
        assert await _allocation(sessions, row) == (0, 0, False)
        with pytest.raises(AllowanceConflict, match="ALLOWANCE_SETTLEMENT_CONFLICT"):
            await service.settle(released_identity, released.reservation_id, 1, uuid4())

        expiring_identity = identity(row, units_digest="f" * 64)
        expiring = await service.reserve(expiring_identity, 3)
        later = datetime.now(timezone.utc) + timedelta(minutes=16)
        assert await ReservationSweeper(sessions, SETTINGS, now=lambda: later).run() >= 1
        assert await _allocation(sessions, row) == (0, 0, False)
        with pytest.raises(AllowanceDenied, match="ESTIMATE_EXPIRED"):
            await service.settle(expiring_identity, expiring.reservation_id, 1, uuid4())
        assert await _allocation(sessions, row) == (0, 0, False)
        await engine.dispose()

    asyncio.run(run())

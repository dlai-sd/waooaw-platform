# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §Story 6 R051
# Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R051
# Constitutional basis: C-051, C-059, C-088, C-091
"""WC-225 R051 as one chain: estimate -> reserve -> meter -> settle min(units, held) -> release remainder -> replay -> expiry -> refusal.

Evidence map (which file proves which sub-claim):

* Estimation (a costed step is priced from the rates; an unrated step has no estimate and runs no tool; no spend path means refused):
  tests/professional-runtime/test_wc225_pr_f_wiring.py, and the estimate decisions in this file.
* Reservation before use and a refusal that holds nothing: tests/billing-engine/test_wc225_reservation_before_use.py and this file.
* Metering (the terminal event reports reasoning spend as counts and a reference only):
  tests/professional-runtime/test_wc225_pr_f_wiring.py (test_the_terminal_event_reports_the_reasoning_spend_...).
* Business Platform settlement (settle min(units, held), release the remainder, idempotent, no report means close):
  tests/business-platform.Tests/Wc225F/Wc225SpendSettlementTests.cs.
* Billing semantics (remainder freed atomically, replay no-op, above-hold fenced, released or expired not settleable):
  tests/billing-engine/test_wc225_reservation_before_use.py and this file.

Postgres variants skip without WC134_METER_POSTGRES_ADMIN_URL.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from test_wc225_reservation_before_use import _allocation, _facts
from test_wc212_credit_guard_postgres import SETTINGS, identity, seed, world  # noqa: F401  (fixtures and helpers)

from meter.credit_guard import DENY, NEEDS_OWNER_YES, PROCEED, EstimateItem, decide


def settle_units(reported_units: int, held_units: int) -> int:
    """Mirrors the Business Platform rule: actualUnits = min(units, held), never below zero.

    See src/business-platform/Services/TrialPass/ProfessionalReasoningReservations.cs (settle min(units, held)) and
    src/business-platform/Services/ConversationRuntimeEventWorker.cs (the terminal event's reasoningSpend feeds it).
    """
    return max(0, min(reported_units, held_units))


def test_the_clamp_never_exceeds_the_hold_and_never_goes_negative() -> None:
    assert [settle_units(u, 1) for u in (0, 1, 3)] == [0, 1, 1]
    assert settle_units(-2, 4) == 0 and settle_units(2, 4) == 2


class Turn:
    """The turn gate: no model call unless the estimate proceeds and a hold exists."""

    def __init__(self) -> None:
        self.model_calls = 0

    def run(self, items: list[EstimateItem], facts: dict, reserve_ok: bool) -> str:
        decision = decide(items, facts).decision
        if decision != PROCEED or not reserve_ok:
            return "STOPPED"
        self.model_calls += 1
        return "RAN"


def test_a_turn_with_nothing_priced_or_available_or_reserved_stops_before_any_model_call() -> None:
    turn = Turn()
    item = [EstimateItem("unit.a", 1)]
    assert turn.run(item, _facts(status="PENDING_FOUNDER_AUTH"), True) == "STOPPED"
    assert turn.run(item, _facts(granted=1, reserved=1), True) == "STOPPED"
    assert turn.run(item, _facts(), False) == "STOPPED"
    assert turn.model_calls == 0
    assert decide(item, _facts(status=None)).decision == DENY
    assert decide([EstimateItem("unit.a", 2)], _facts(granted=1)).decision == NEEDS_OWNER_YES
    assert turn.run(item, _facts(), True) == "RAN" and turn.model_calls == 1


@pytest.mark.integration
def test_one_chain_estimate_reserve_meter_settle_release_replay_expiry_and_refusal(world) -> None:  # noqa: F811
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService
    from meter.credit_guard import CreditEstimateService
    from meter.reservation_sweeper import ReservationSweeper

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=4)
        tenant, relationship = UUID(row["tenant"]), UUID(row["relationship"])
        service = OfferingAllowanceService(sessions, SETTINGS)
        turn = Turn()

        estimate = await CreditEstimateService(sessions).estimate(tenant, relationship, [EstimateItem(row["component"], 1)])
        assert estimate["decision"] == PROCEED and await _allocation(sessions, row) == (0, 0, False)

        # Reserve 1; the metered reasoning reported 3 units; billing is told min(3, 1) = 1; nothing is lost or over-spent.
        who = identity(row)
        held = await service.reserve(who, 1)
        turn.model_calls += 1
        await service.settle(who, held.reservation_id, settle_units(3, held.maximum_units), uuid4())
        assert await _allocation(sessions, row) == (0, 1, False)

        # Reserve 3; the metered use was 1; the remaining 2 are released in the same settle.
        second = identity(row, units_digest="b" * 64)
        held = await service.reserve(second, 3)
        assert await _allocation(sessions, row) == (3, 1, False)
        evidence = uuid4()
        await service.settle(second, held.reservation_id, settle_units(1, 3), evidence)
        assert await _allocation(sessions, row) == (0, 2, False)
        assert (await service.settle(second, held.reservation_id, 1, evidence)).replayed is True
        assert await _allocation(sessions, row) == (0, 2, False)

        # Spend above the hold, if it were ever reported unclamped, is fenced rather than lost or silently accepted.
        third = identity(row, units_digest="c" * 64)
        held = await service.reserve(third, 1)
        await service.settle(third, held.reservation_id, 2, uuid4())
        assert await _allocation(sessions, row) == (0, 4, True)
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_ADMISSION_FENCED"):
            await service.reserve(identity(row, units_digest="d" * 64), 1)

        # An expired hold cannot be settled, and with nothing reserved the turn stops with no model call.
        fresh = await seed(sessions, granted=2)
        expiring = identity(fresh)
        held = await service.reserve(expiring, 1)
        later = datetime.now(timezone.utc) + timedelta(minutes=16)
        assert await ReservationSweeper(sessions, SETTINGS, now=lambda: later).run() >= 1
        with pytest.raises(AllowanceDenied, match="ESTIMATE_EXPIRED"):
            await service.settle(expiring, held.reservation_id, 1, uuid4())
        calls = turn.model_calls
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_EXHAUSTED"):
            await service.reserve(identity(fresh, units_digest="e" * 64), 3)
        assert turn.run([EstimateItem(fresh["component"], 3)], {}, False) == "STOPPED"
        assert turn.model_calls == calls
        await engine.dispose()

    asyncio.run(run())


BP_RESERVATIONS = (
    Path(__file__).resolve().parents[2] / "src/business-platform/Services/TrialPass/ProfessionalReasoningReservations.cs"
)


def test_the_python_clamp_mirror_is_the_rule_the_business_platform_code_applies() -> None:
    """The mirror above is only evidence while the C# rule is the same: settle min(units, hold), the hold never below one."""
    source = BP_RESERVATIONS.read_text(encoding="utf-8")
    assert "var heldUnits = Math.Max(1, held.MaximumUnits);" in source
    assert "actualUnits = Math.Min(spend.Units, heldUnits);" in source


@pytest.mark.integration
def test_reserved_equals_settled_plus_released_with_the_clamp_above_the_hold_and_a_replay_changing_nothing(world) -> None:  # noqa: F811
    """Runs in CI against Postgres (WC134_METER_POSTGRES_ADMIN_URL). Every unit held ends settled or released, never lost."""
    from sqlalchemy import text

    from meter.allowance_service import OfferingAllowanceService

    sessions, engine = world

    async def totals(tenant: str, relationship: str) -> tuple[int, int, int]:
        async with sessions() as session:
            row = (
                await session.execute(
                    text(
                        "SELECT COALESCE(SUM(maximum_units), 0), "
                        "COALESCE(SUM(actual_units) FILTER (WHERE state = 'SETTLED'), 0), "
                        "COALESCE(SUM(maximum_units) FILTER (WHERE state = 'RESERVED'), 0) "
                        "FROM business.offering_component_reservations "
                        "WHERE tenant_id = :t AND relationship_id = :r"
                    ),
                    {"t": tenant, "r": relationship},
                )
            ).one()
        return int(row[0]), int(row[1]), int(row[2])

    async def run() -> None:
        row = await seed(sessions, granted=10)
        service = OfferingAllowanceService(sessions, SETTINGS)
        holds = [(1, 3), (3, 1), (2, 0)]  # (held, reported by the metered use); the Business Platform settles min(reported, held)
        for index, (held_units, reported) in enumerate(holds):
            who = identity(row, units_digest=f"{index}" * 64)
            held = await service.reserve(who, held_units)
            actual = settle_units(reported, held.maximum_units)
            evidence = uuid4()
            await service.settle(who, held.reservation_id, actual, evidence)
            assert (await service.settle(who, held.reservation_id, actual, evidence)).replayed is True
        pending = await service.reserve(identity(row, units_digest="9" * 64), 2)
        assert pending.state == "RESERVED"

        held_total, settled, still_reserved = await totals(row["tenant"], row["relationship"])
        reserved, settled_units, fenced = await _allocation(sessions, row)
        released = held_total - settled - still_reserved
        assert (held_total, settled, released, still_reserved) == (8, 2, 4, 2)
        assert settled == settled_units and reserved == still_reserved and fenced is False
        await engine.dispose()

    asyncio.run(run())

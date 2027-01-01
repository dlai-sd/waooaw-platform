# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R002 (hire spend bounded by the per-hire setup grant), WC236-R001
# Constitutional basis: C-059 (Implementation Traceability)
"""A hire's advice-only profiling turn holds from the per-hire setup grant (and is refused beyond it); a trial's holds are unchanged (its tranche route)."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx

sys.path.insert(0, str(Path(__file__).parent))

from trial_ports import CapReached
from trial_spend import (
    RESERVE_ROUTE,
    SETTLE_ROUTE,
    SETUP_GRANT_EXHAUSTED,
    SETUP_GRANT_RESERVE_ROUTE,
    EngagementSpendPort,
    HireSetupGrantSpend,
    HireSpendPort,
    TrialSpend,
    TrialSpendPort,
)

TENANT, RELATIONSHIP = uuid4(), uuid4()
STEP = SimpleNamespace(action="PROPOSE", capability_id="FIRST_PICTURE", target=None)


class FakeBilling:
    """The Billing routes this module calls: the setup-grant reserve (refusing beyond the grant), the trial-spend reserve, and settle."""

    def __init__(self, grant_paise: int) -> None:
        self.grant = grant_paise
        self.calls: list[tuple[str, dict]] = []

    def post_json(self, route, path, operation, tenant, relationship, body, key, subject_reference=None):
        self.calls.append((route, body))
        if route == SETUP_GRANT_RESERVE_ROUTE:
            if body["maximumPaise"] > self.grant:
                return httpx.Response(200, json={"status": SETUP_GRANT_EXHAUSTED})
            self.grant -= body["maximumPaise"]
            return httpx.Response(
                200,
                json={
                    "status": "RESERVED",
                    "reservationId": str(uuid4()),
                    "reservedPaise": body["maximumPaise"],
                    "replayed": False,
                },
            )
        if route == RESERVE_ROUTE:
            return httpx.Response(
                200, json={"status": "RESERVED", "reservationId": str(uuid4()), "reservedPaise": body["paise"], "replayed": False}
            )
        return httpx.Response(200, json={})


def ports(grant: int, engagement: str) -> tuple[EngagementSpendPort, FakeBilling]:
    billing = FakeBilling(grant)
    rates = {"model.mid": 540}
    trial = TrialSpendPort(TrialSpend(billing, rates, enabled=True), lambda _r: TENANT, lambda _r: "T1")  # type: ignore[arg-type]
    hire = HireSpendPort(
        HireSetupGrantSpend(billing, rates, enabled=True),  # type: ignore[arg-type]
        lambda _r: TENANT,
        lambda _r: ("DIGITAL_MARKETING_LOCAL_SERVICE", "1.0.0"),
    )
    return EngagementSpendPort(trial, hire, lambda _r: engagement), billing


def hold(port: EngagementSpendPort, turn: str):
    paise = port.estimate(STEP)
    return port.reserve(str(RELATIONSHIP), turn, paise)


def test_wc236_r002_a_hire_holds_from_the_setup_grant_and_is_refused_beyond_it() -> None:
    port, billing = ports(grant=1000, engagement="HIRE")
    first, second, third = hold(port, "t1"), hold(port, "t2"), hold(port, "t3")
    assert not isinstance(first, CapReached) and first.paise == 540
    assert isinstance(second, CapReached) and second.reason == SETUP_GRANT_EXHAUSTED  # 540 + 540 does not fit in 1,000
    assert isinstance(third, CapReached) and billing.grant == 460
    routes = {route for route, _ in billing.calls}
    assert routes == {SETUP_GRANT_RESERVE_ROUTE}  # never the trial tranche route
    body = billing.calls[0][1]
    assert (
        body["agentType"] == "DIGITAL_MARKETING_LOCAL_SERVICE" and body["agentVersion"] == "1.0.0" and body["maximumPaise"] == 540
    )
    assert port.tranche_open(str(RELATIONSHIP)) is True and port.remaining(str(RELATIONSHIP)) > 0


def test_wc236_r002_a_hire_settles_through_the_same_wallet_route_as_every_hold() -> None:
    port, billing = ports(grant=1000, engagement="HIRE")
    held = hold(port, "t1")
    port.release(held, 7)
    assert billing.calls[-1][0] == SETTLE_ROUTE and billing.calls[-1][1]["actualPaise"] == 7
    assert billing.calls[-1][1]["reservationId"] == held.reservation_id


def test_wc236_r002_a_trial_still_holds_from_its_tranche_and_never_touches_the_setup_grant() -> None:
    port, billing = ports(grant=0, engagement="TRIAL")
    held = hold(port, "t1")
    assert not isinstance(held, CapReached) and held.paise == 540
    assert {route for route, _ in billing.calls} == {RESERVE_ROUTE}
    assert billing.calls[0][1]["tranche"] == "T1"


def test_wc236_r002_a_hire_with_no_professional_identity_in_its_mandate_holds_nothing() -> None:
    billing = FakeBilling(1000)
    hire = HireSpendPort(HireSetupGrantSpend(billing, {"model.mid": 540}, enabled=True), lambda _r: TENANT, lambda _r: ("", ""))  # type: ignore[arg-type]
    hire.estimate(STEP)
    refused = hire.reserve(str(RELATIONSHIP), "t1", 540)
    assert isinstance(refused, CapReached) and billing.calls == []
    assert isinstance(UUID(str(RELATIONSHIP)), UUID)

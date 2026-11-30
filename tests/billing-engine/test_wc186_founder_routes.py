# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R013, WC186-R015
# Constitutional basis: C-007, C-059, C-063, C-088
"""The Founder's Hire routes keep to their contract and grants, and the go-live checklist never claims a decision."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

import founder_sales_routes as routes
from pricing.models import EffectiveRole

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2027, 1, 15, 6, 0, tzinfo=timezone.utc)


def test_the_founder_routes_are_exactly_the_contract_and_the_grants_and_only_the_founder_reads_them() -> None:
    spec = yaml.safe_load((ROOT / "architecture/reference/api-specs/wbe-founder-sales.openapi.yaml").read_text("utf-8"))
    registry = yaml.safe_load((ROOT / "infrastructure/workload-identity/registry.yaml").read_text("utf-8"))
    declared = {
        (method.upper(), route, operation["operationId"])
        for route, item in spec["paths"].items()
        for method, operation in item.items()
        if method in {"get", "post", "put", "patch", "delete"}
    }
    implemented = {(item.method, item.route, item.operation) for item in routes.OPERATIONS.values()}
    granted = {
        (grant["method"], grant["route"], grant["operation"])
        for grant in registry["route_grants"]
        if grant["target"] == "billing-engine" and grant["route"].startswith("/internal/v1/founder/")
    }
    assert implemented == declared == granted
    assert all(item.roles == frozenset({EffectiveRole.FOUNDER}) and not item.writes for item in routes.OPERATIONS.values())


@pytest.mark.parametrize(
    ("status", "fee", "expected"),
    [("ACTIVATED", 59900, "PAID"), ("FAILED", 59900, "FAILED"), ("IN_PROGRESS", 59900, "PENDING"), (None, 0, "NO_CHARGE"), (None, 59900, "NOT_RECORDED")],
)
def test_the_payment_state_is_said_plainly(status: str | None, fee: int, expected: str) -> None:
    assert routes.payment_state(status, fee) == expected


def test_a_renewal_is_in_grace_awaiting_payment_or_due_soon_and_an_ended_hire_is_never_chased() -> None:
    end = NOW + timedelta(days=2)
    assert routes.renewal_state("ACTIVE", end, NOW + timedelta(days=7), None, NOW) == "IN_GRACE"
    assert routes.renewal_state("ACTIVE", end, None, "GRACE_STARTED", NOW) == "IN_GRACE"
    assert routes.renewal_state("ACTIVE", end, None, "ORDER_CREATED", NOW) == "AWAITING_PAYMENT"
    assert routes.renewal_state("ACTIVE", end, None, None, NOW) == "DUE_SOON"
    assert routes.renewal_state("ACTIVE", NOW + timedelta(days=20), None, None, NOW) == "PAID_UP"
    assert routes.renewal_state("TERMINATED", end, None, "ORDER_CREATED", NOW) == "ENDED"
    assert routes.renewal_state("SUSPENDED", end, None, None, NOW) == "SUSPENDED"


def _checklist(**changes: object) -> dict[str, dict]:
    values: dict[str, object] = {
        "environment": "demo", "mode": "TEST", "readiness": "READY_TEST", "live_key": False, "gst_configured": True,
        "open_discrepancies": 0, "recent_discrepancies": 0, "demo_hire_runs": 3,
    }
    values.update(changes)
    return {item["id"]: item for item in routes.go_live_checklist(**values)}  # type: ignore[arg-type]


def test_the_go_live_checklist_proves_facts_and_leaves_decisions_to_the_founder() -> None:
    demo = _checklist()
    assert demo["DEMO_HIRE_RUNS"]["state"] == "MET"
    assert demo["RAZORPAY_LIVE"]["state"] == "NOT_MET"
    assert demo["GST_IDENTITY"]["state"] == "FOUNDER_TO_CONFIRM"
    assert demo["FOUNDER_DECISION"]["state"] == "FOUNDER_TO_CONFIRM"
    assert demo["RECONCILIATION_CLEAN"]["state"] == "FOUNDER_TO_CONFIRM"
    assert _checklist(demo_hire_runs=2)["DEMO_HIRE_RUNS"]["state"] == "NOT_MET"
    assert _checklist(gst_configured=False)["GST_IDENTITY"]["state"] == "NOT_MET"
    assert _checklist(open_discrepancies=1)["RECONCILIATION_CLEAN"]["state"] == "NOT_MET"
    assert _checklist(recent_discrepancies=2)["RECONCILIATION_CLEAN"]["state"] == "NOT_MET"
    # A test key, a test mode or an account that is not ready each keep the live account item unmet.
    assert _checklist(mode="LIVE", readiness="READY_LIVE", live_key=False)["RAZORPAY_LIVE"]["state"] == "NOT_MET"
    assert _checklist(mode="LIVE", readiness="READY_TEST", live_key=True)["RAZORPAY_LIVE"]["state"] == "NOT_MET"
    assert _checklist(mode="LIVE", readiness="READY_LIVE", live_key=True)["RAZORPAY_LIVE"]["state"] == "MET"
    # Production cannot count Demo's runs: the Founder confirms them.
    assert _checklist(environment="production", demo_hire_runs=0)["DEMO_HIRE_RUNS"]["state"] == "FOUNDER_TO_CONFIRM"

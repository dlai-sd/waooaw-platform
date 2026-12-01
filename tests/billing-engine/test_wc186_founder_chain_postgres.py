# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012, WC186-R013, WC186-R014, WC186-R015
# constitutional_basis: C-007, C-023, C-059, C-088
"""The Founder's Sales and Money screens against a database built from the REAL init files, as the real billing role.

Two customers hire on the same published package; the Founder routes of the billing engine then read the hires, the
money overview, the alert feed and the effect of closing the package through the real `billing_runtime` login with row
security forced. Only the workload-identity check is replaced (its own tests live with ADR-046), so the role each route
demands is exercised: a customer or a pricing administrator is refused every route.

It skips unless WC179_TRIAL_CHAIN_DATABASE_URL is set; scripts/test-wc186-founder-postgres.sh sets it. The database
must be disposable: tax documents and the money gate audit are append-only.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest

import founder_sales_routes
from invoicing.hooks import service_for
from markup.package_engine import SqlPackageReferenceData
from payment.lifecycle import LifecycleService, PeriodStore, RelationshipPeriod
from payment.money_gate import ChargeRefused, MoneyGate, MoneyGateError
from payment.money_reconciliation import list_discrepancies, resolve_discrepancy
from pricing.models import ActorContext, EffectiveRole, PricingKind
from package_catalog import PackageCatalog
import test_wc179_trial_chain_postgres as _chain

# Fixtures are re-exported by name so pytest finds them in this module.
_admin, admin_url, billing_url, session_factory = (
    _chain._admin,
    _chain.admin_url,
    _chain.billing_url,
    _chain.session_factory,
)
from test_wc183_hire_publish_chain_postgres import (  # noqa: F401  (fixtures)
    AGENT_TYPE,
    AGENT_VERSION,
    FOUNDER,
    WHATSAPP_RATE,
    _publish,
    _service,
    ce,
    contracts_root,
    starter_live_body,
)
from workload_identity import ServiceAuthError

CORRELATION = "8f6c1d2e-3a4b-4c5d-8e6f-0a1b2c3d4e5f"
GSTIN = "27AAKCD8188R1ZH"
PRICE = 59900
NOW = datetime.now(timezone.utc)


class Identity:
    """What the delegated context carries; the route decides from it, never from the request."""

    def __init__(self) -> None:
        self.role = "FOUNDER"
        self.purpose = "PRICING_ADMIN"
        self.deny = False

    def verify(self, request: Any, route: str, operation: str, digest: str, predicate: Any) -> Any:
        if self.deny:
            raise ServiceAuthError("SERVICE_AUTHENTICATION_FAILED")
        context = SimpleNamespace(
            actor_subject="founder-subject-1",
            effective_role=self.role,
            purpose=self.purpose,
            correlation_id=request.headers.get("X-Correlation-ID", ""),
            idempotency_key=None,
        )
        if not predicate(context):
            raise ServiceAuthError("DELEGATED_CONTEXT_MISMATCH")
        return context


@pytest.fixture
def identity(monkeypatch: pytest.MonkeyPatch, session_factory: Any) -> Identity:  # noqa: F811
    state = Identity()
    monkeypatch.setattr(founder_sales_routes, "_verify", state.verify)
    monkeypatch.setattr(founder_sales_routes, "get_session_factory", lambda: session_factory)
    monkeypatch.setattr(
        founder_sales_routes,
        "Settings",
        lambda: SimpleNamespace(
            WAOOAW_ENVIRONMENT="demo",
            RAZORPAY_PAYMENT_MODE="TEST",
            RAZORPAY_READINESS_STATE="READY_TEST",
            RAZORPAY_KEY_ID="rzp_test_key",
            GST_LEGAL_NAME="Test Supplier Pvt Ltd",
            GST_GSTIN=GSTIN,
            GST_ADDRESS="Pune",
            GST_STATE_CODE="27",
            GST_SAC_CODE="9984",
            GST_RATE_PERCENT=18,
        ),
    )
    return state


def _request() -> Any:
    async def read() -> bytes:
        return b""

    return SimpleNamespace(
        headers={"X-Correlation-ID": CORRELATION}, method="GET", scope={}, query_params={}, body=read,
        app=SimpleNamespace(state=SimpleNamespace()),
    )


async def _get(handler: Any, *args: Any) -> tuple[int, dict[str, Any]]:
    response = await handler(*args, _request())
    return response.status_code, json.loads(response.body)


def _customer(admin: str, name: str, legal_name: str) -> SimpleNamespace:
    created = SimpleNamespace(
        customer_id=uuid4(), tenant_id=uuid4(), relationship_id=uuid4(), name=name, legal_name=legal_name
    )
    with _admin(admin) as cursor:
        cursor.execute(
            "INSERT INTO business.billing_profiles (customer_id, tenant_id, legal_name, state_code, address, updated_at) "
            "VALUES (%s, %s, %s, '27', 'Pune', now())",
            (str(created.customer_id), str(created.tenant_id), legal_name),
        )
        cursor.execute(
            """
            INSERT INTO business.payment_intents
            (razorpay_payment_id, razorpay_order_id, customer_id, status, created_at, activated_at, tenant_id,
             relationship_id, accepted_contract_id, contract_version, contract_hash, contract_acceptance_id,
             payment_consent_evidence_id, payment_evidence_id, agent_type, bundle_tier)
            VALUES (%s, %s, %s, 'ACTIVATED', now(), now(), %s, %s, %s, 1, %s, %s, %s, %s, %s, 'STARTER')
            """,
            (
                f"pay_{created.relationship_id.hex[:20]}", f"order_{created.relationship_id.hex[:20]}",
                str(created.customer_id), str(created.tenant_id), str(created.relationship_id), str(uuid4()),
                "a" * 64, str(uuid4()), str(uuid4()), str(uuid4()), AGENT_TYPE,
            ),
        )
    created.payment_reference = f"pay_{created.relationship_id.hex[:20]}"
    return created


@pytest.fixture
async def hired(admin_url: str, session_factory: Any, contracts_root: Any, ce: Any):  # noqa: F811
    """Two customers hire the same published package; each has a first period and a GST invoice for it."""
    validator, _ = ce
    suffix = uuid4().hex[:6].upper()
    async with session_factory() as session:
        service = _service(session, contracts_root, validator)
        await _publish(service, PricingKind.RATE, WHATSAPP_RATE)
        body = {**starter_live_body(), "packageCode": f"FS{suffix}", "displayName": f"Founder Starter {suffix}"}
        package = await _publish(service, PricingKind.PACKAGE, body)
        await service.activate_for_sale(FOUNDER, package.version_id)
    first = _customer(admin_url, f"Acme Bakery {suffix}", f"Acme Bakery Legal {suffix}")
    second = _customer(admin_url, f"Zen Studio {suffix}", f"Zen Studio Legal {suffix}")
    settings = SimpleNamespace(
        GST_LEGAL_NAME="Test Supplier Pvt Ltd", GST_GSTIN=GSTIN, GST_ADDRESS="Pune", GST_STATE_CODE="27",
        GST_SAC_CODE="9984", GST_RATE_PERCENT=18,
    )
    async with session_factory() as session:
        for customer in (first, second):
            await PeriodStore(session).insert(
                RelationshipPeriod(
                    tenant_id=customer.tenant_id, relationship_id=customer.relationship_id,
                    period_start=NOW - timedelta(days=5), period_end=NOW + timedelta(days=25),
                    package_version_id=package.version_id, fee_paid_paise=PRICE, status="ACTIVE",
                    paused_component_ids=(), refunded_fee_paise=0, scheduled_package_version_id=None,
                    grace_until=None, payment_reference=customer.payment_reference,
                ),
                NOW,
            )
            await service_for(session, settings).issue_for_payment(
                payment_reference=customer.payment_reference, amount_paise=PRICE,
                payer_customer_id=customer.customer_id, tenant_id=customer.tenant_id,
                relationship_id=customer.relationship_id,
            )
        await session.commit()
    return SimpleNamespace(first=first, second=second, package=package, suffix=suffix)


def _row(listing: dict[str, Any], customer: SimpleNamespace) -> dict[str, Any]:
    return next(item for item in listing["hires"] if item["relationshipId"] == str(customer.relationship_id))


@pytest.mark.asyncio
async def test_two_customers_each_appear_once_with_their_own_name_plan_price_and_states(identity: Identity, hired: Any) -> None:
    status, listing = await _get(founder_sales_routes.wbe_founder_list_hires)
    assert status == 200
    first, second = _row(listing, hired.first), _row(listing, hired.second)
    assert first["customer"]["name"] == hired.first.legal_name
    assert second["customer"]["name"] == hired.second.legal_name
    assert first["customer"]["customerId"] == str(hired.first.customer_id)
    for row in (first, second):
        assert row["plan"]["displayName"] == f"Founder Starter {hired.suffix}"
        assert row["plan"]["pricePaise"] == PRICE and row["feePaidPaise"] == PRICE
        assert (row["paymentState"], row["renewalState"], row["agentState"]) == ("PAID", "PAID_UP", "WORKING")
        assert row["invoices"] == 1 and row["invoicedPaise"] == PRICE
    assert [item["relationshipId"] for item in listing["hires"]].count(str(hired.first.relationship_id)) == 1


@pytest.mark.asyncio
async def test_opening_one_hire_shows_only_its_own_invoices_and_events(identity: Identity, hired: Any) -> None:
    status, detail = await _get(founder_sales_routes.wbe_founder_get_hire, str(hired.first.relationship_id))
    assert status == 200 and detail["hire"]["customer"]["name"] == hired.first.legal_name
    assert len(detail["invoices"]) == 1
    assert detail["invoices"][0]["billToName"] == hired.first.legal_name
    assert detail["invoices"][0]["totalPaise"] == PRICE
    other = await _get(founder_sales_routes.wbe_founder_get_hire, str(hired.second.relationship_id))
    assert other[1]["invoices"][0]["documentNumber"] != detail["invoices"][0]["documentNumber"]
    kinds = {event["kind"] for event in detail["events"]}
    assert {"PERIOD_STARTED", "PAYMENT", "DOCUMENT"} <= kinds
    assert hired.second.legal_name not in json.dumps(detail)
    assert (await _get(founder_sales_routes.wbe_founder_get_hire, str(uuid4())))[0] == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ["PRICING_ADMIN", "CUSTOMER", "ADMISSION_OPERATOR", ""])
async def test_only_the_founder_reads_the_sales_and_money_routes(identity: Identity, hired: Any, role: str) -> None:
    identity.role = role
    calls = (
        (founder_sales_routes.wbe_founder_list_hires,),
        (founder_sales_routes.wbe_founder_get_hire, str(hired.first.relationship_id)),
        (founder_sales_routes.wbe_founder_money_overview,),
        (founder_sales_routes.wbe_founder_alert_feed,),
        (founder_sales_routes.wbe_founder_package_hire_impact, str(hired.package.version_id)),
    )
    for call in calls:
        status, body = await _get(*call)
        # A pricing administrator is a known role without the Founder's authority; an unknown role has no authority at all.
        assert status == (403 if role == "PRICING_ADMIN" else 401) and body["code"] == "FOUNDER_FORBIDDEN"
    identity.deny = True
    assert (await _get(founder_sales_routes.wbe_founder_list_hires))[0] == 401


@pytest.mark.asyncio
async def test_a_seeded_discrepancy_blocks_the_next_charge_and_shows_on_the_money_page(
    identity: Identity, session_factory: Any, admin_url: str  # noqa: F811
) -> None:
    reference = f"pay_{uuid4().hex[:20]}"
    async with session_factory() as session:
        await MoneyGate(session, "demo", "TEST").require_charge_allowed()
    with _admin(admin_url) as cursor:
        cursor.execute(
            "INSERT INTO business.money_discrepancies (discrepancy_id, kind, reference, expected_paise, observed_paise, detected_at) "
            "VALUES (%s, 'PAYMENT_WITHOUT_INVOICE', %s, 59900, 0, now())",
            (str(uuid4()), reference),
        )
    async with session_factory() as session:
        with pytest.raises(ChargeRefused) as refused:
            await MoneyGate(session, "demo", "TEST").require_charge_allowed()
    assert refused.value.code == "MONEY_RECONCILIATION_BLOCKED"

    status, overview = await _get(founder_sales_routes.wbe_founder_money_overview)
    assert status == 200
    assert overview["chargeBlockedByDiscrepancy"] is True and overview["openDiscrepancies"] >= 1
    checklist = {item["id"]: item for item in overview["goLive"]["checklist"]}
    assert checklist["RECONCILIATION_CLEAN"]["state"] == "NOT_MET"
    async with session_factory() as session:
        found = next(item for item in await list_discrepancies(session) if item["reference"] == reference)
    status, feed = await _get(founder_sales_routes.wbe_founder_alert_feed)
    alert = next(item for item in feed["events"] if item["eventKey"] == f"DISCREPANCY_OPEN:{found['discrepancyId']}")
    assert alert["kind"] == "DISCREPANCY_OPEN" and alert["actionPath"] == "/admin/money"

    async with session_factory() as session:
        await resolve_discrepancy(session, UUID(found["discrepancyId"]), "founder-subject-1", uuid4(), datetime.now(timezone.utc))
        await session.commit()
    async with session_factory() as session:
        await MoneyGate(session, "demo", "TEST").require_charge_allowed()
    status, feed = await _get(founder_sales_routes.wbe_founder_alert_feed)
    assert all(item["eventKey"] != f"DISCREPANCY_OPEN:{found['discrepancyId']}" for item in feed["events"])


@pytest.mark.asyncio
async def test_the_switch_cannot_go_on_here_and_going_off_needs_no_step_up_and_is_recorded(
    identity: Identity, session_factory: Any  # noqa: F811
) -> None:
    reason = f"Founder check {uuid4().hex[:8]}"
    async with session_factory() as session:
        gate = MoneyGate(session, "demo", "TEST")
        with pytest.raises(MoneyGateError) as refused:
            await gate.set(True, "founder-subject-1", True, reason)
        assert refused.value.code == "MONEY_GATE_NOT_PRODUCTION"
        await gate.set(False, "founder-subject-1", False, reason)
        await session.commit()
    status, overview = await _get(founder_sales_routes.wbe_founder_money_overview)
    assert status == 200
    assert overview["gate"]["realMoneyEnabled"] is False and overview["gate"]["canTurnOn"] is False
    assert "Production" in overview["gate"]["turnOnBlockedReason"]
    latest = overview["gate"]["history"][0]
    assert (latest["realMoneyEnabled"], latest["stepUp"], latest["reason"]) == (False, False, reason)
    assert latest["changedBy"] == "founder-subject-1" and latest["changedAt"]


@pytest.mark.asyncio
async def test_a_failed_payment_a_grace_renewal_and_a_refund_request_each_give_one_alert_event(
    identity: Identity, hired: Any, admin_url: str
) -> None:
    failed_event, refund = f"evt_{uuid4().hex[:20]}", uuid4()
    with _admin(admin_url) as cursor:
        cursor.execute(
            "INSERT INTO business.razorpay_webhook_events (event_id, event_type, payment_id, payload_digest, received_at) "
            "VALUES (%s, 'payment.failed', 'pay_failed_1', %s, now())",
            (failed_event, "b" * 64),
        )
        cursor.execute(
            "UPDATE business.relationship_periods SET grace_until = now() + interval '7 days', updated_at = now() "
            "WHERE relationship_id = %s",
            (str(hired.second.relationship_id),),
        )
        cursor.execute(
            "INSERT INTO business.billing_adjustments (adjustment_id, tenant_id, relationship_id, command_id, adjustment_kind, "
            "amount_paise, status, created_at, updated_at) VALUES (%s, %s, %s, %s, 'FEE_REFUND', 5000, 'PENDING_PROVIDER', now(), now())",
            (str(refund), str(hired.first.tenant_id), str(hired.first.relationship_id), str(uuid4())),
        )
    status, feed = await _get(founder_sales_routes.wbe_founder_alert_feed)
    keys = [item["eventKey"] for item in feed["events"]]
    assert keys.count(f"PAYMENT_FAILED:{failed_event}") == 1
    assert keys.count(f"REFUND_REQUESTED:{refund}") == 1
    assert sum(key.startswith(f"RENEWAL_IN_GRACE:{hired.second.relationship_id}:") for key in keys) == 1
    again = [item["eventKey"] for item in (await _get(founder_sales_routes.wbe_founder_alert_feed))[1]["events"]]
    assert again == keys, "the same events keep the same keys, so the Business Platform can raise each once"

    _, listing = await _get(founder_sales_routes.wbe_founder_list_hires)
    assert _row(listing, hired.second)["renewalState"] == "IN_GRACE"
    _, overview = await _get(founder_sales_routes.wbe_founder_money_overview)
    asked = next(item for item in overview["refundRequests"] if item["reference"] == str(refund))
    assert (asked["amountPaise"], asked["open"], asked["relationshipId"]) == (5000, True, str(hired.first.relationship_id))


@pytest.mark.asyncio
async def test_closing_a_package_leaves_a_hired_customers_locked_price(
    identity: Identity, hired: Any, session_factory: Any, contracts_root: Any, ce: Any  # noqa: F811
) -> None:
    validator, _ = ce
    status, before = await _get(founder_sales_routes.wbe_founder_package_hire_impact, str(hired.package.version_id))
    assert status == 200 and before["hiresKeepingLockedPrice"] == 2 and before["lockedPricePaise"] == PRICE
    assert before["onSale"] is True

    async with session_factory() as session:
        closed = await _service(session, contracts_root, validator).close_package(
            ActorContext("founder-subject-1", EffectiveRole.FOUNDER, step_up=True), hired.package.version_id, "Founder test"
        )
        assert closed.version_id == hired.package.version_id

    async with session_factory() as session:
        page = await PackageCatalog(session).list_for_sale(AGENT_TYPE, AGENT_VERSION, after=None, limit=100)
        assert f"FS{hired.suffix}" not in {item.package_code for item in page.items}, "new customers no longer see it"
    async with session_factory() as session:
        quote = await LifecycleService(session, rates=SqlPackageReferenceData(session)).renewal_quote(
            hired.first.tenant_id, hired.first.relationship_id
        )
    assert quote.package_version_id == hired.package.version_id
    assert quote.price_paise == PRICE

    _, after = await _get(founder_sales_routes.wbe_founder_package_hire_impact, str(hired.package.version_id))
    assert after["hiresKeepingLockedPrice"] == 2 and after["lockedPricePaise"] == PRICE
    assert after["onSale"] is False
    _, listing = await _get(founder_sales_routes.wbe_founder_list_hires)
    assert _row(listing, hired.first)["plan"]["pricePaise"] == PRICE
    assert _row(listing, hired.first)["feePaidPaise"] == PRICE


async def _submit(service: Any, kind: PricingKind, body: dict[str, Any]) -> Any:
    draft = await service.create_draft(FOUNDER, kind, body)
    assert not draft.violations, [(item.code, item.field, item.message) for item in draft.violations]
    await service.simulate(FOUNDER, draft.version.version_id)
    return await service.submit(FOUNDER, draft.version.version_id)


def _waiting(feed: dict[str, Any]) -> list[dict[str, Any]]:
    return [item for item in feed["events"] if item["kind"] == "PRICING_AWAITING_AUTHORIZATION"]


@pytest.mark.asyncio
async def test_a_submitted_rate_and_package_wait_oldest_first_with_age_and_clear_when_authorized_or_discarded(
    identity: Identity, session_factory: Any, contracts_root: Any, ce: Any  # noqa: F811
) -> None:
    validator, _ = ce
    suffix = uuid4().hex[:6].upper()
    async with session_factory() as session:
        service = _service(session, contracts_root, validator)
        await _publish(service, PricingKind.RATE, WHATSAPP_RATE)
        rate = await _submit(service, PricingKind.RATE, {**WHATSAPP_RATE, "rawCostPaise": 52})
        package = await _submit(
            service, PricingKind.PACKAGE, {**starter_live_body(), "packageCode": f"WT{suffix}", "displayName": f"Waiting {suffix}"}
        )
    submitted = {str(rate.version_id), str(package.version_id)}
    now = datetime.now(timezone.utc)

    status, feed = await _get(founder_sales_routes.wbe_founder_alert_feed)
    mine = [item for item in _waiting(feed) if item["versionId"] in submitted]
    assert status == 200 and {item["versionId"] for item in mine} == submitted
    async with session_factory() as session:
        oldest_first = [
            item for item in await founder_sales_routes.waiting_pricing_events(session, now) if item["versionId"] in submitted
        ]
    assert [item["versionId"] for item in oldest_first] == [str(rate.version_id), str(package.version_id)]
    assert oldest_first[0]["occurredAt"] <= oldest_first[1]["occurredAt"]
    assert all(item["ageSeconds"] >= 0 for item in oldest_first)
    by_id = {item["versionId"]: item for item in mine}
    assert by_id[str(rate.version_id)]["actionPath"] == f"/admin/pricing/rates?authorize={rate.version_id}"
    assert (
        by_id[str(package.version_id)]["actionPath"]
        == f"/admin/pricing/packages/{package.version_id}?tab=review&authorize=1"
    )
    assert (by_id[str(package.version_id)]["pricingKind"], by_id[str(package.version_id)]["name"]) == (
        "PACKAGE",
        f"Waiting {suffix}",
    )
    assert f"Waiting {suffix}" in by_id[str(package.version_id)]["summary"]

    async with session_factory() as session:
        service = _service(session, contracts_root, validator)
        await service.authorize(FOUNDER, rate.version_id)
        await service.discard(FOUNDER, package.version_id, "Not needed")
    status, feed = await _get(founder_sales_routes.wbe_founder_alert_feed)
    assert all(item["versionId"] not in submitted for item in _waiting(feed))

# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, R005, R006, R007, R008, R014
# constitutional_basis: C-023, C-038, C-059, C-063, C-088, C-090
"""What a paying customer sees and does, on a database built from the REAL init files, as the real billing role.

Two customers live in the same tables (periods, adjustments, tax documents, payments); the billing role has an
unconditional row policy on the payment tables, so the tenant boundary is the code's own filter and only a real table
with two tenants proves it. Every scenario below runs the production lifecycle, renewal, invoicing and customer-billing
code with a controllable clock; only Razorpay is a stand-in.

It skips unless WC179_TRIAL_CHAIN_DATABASE_URL is set; scripts/test-wc186-customer-billing-postgres.sh sets it.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

import customer_billing_routes as routes
from commercial_projection import CommercialRepository
from invoicing.hooks import issue_pending_credit_notes
from invoicing.identity import supplier_from
from invoicing.render import render_html
from invoicing.service import TaxDocumentService
from markup.package_engine import SqlPackageReferenceData
from payment.lifecycle import (
    BillingAdjustments,
    LifecycleService,
    PackageResolver,
    PeriodCreditService,
    PeriodStore,
)
from payment.lifecycle_policy import EXPORT_WINDOW_DAYS, paused_fee_credit_paise
from payment.renewals import run_renewal_sweep
from relationship_workspace import CommercialCommandRequest, CommercialPayload, CommercialStore, _digest
import test_wc179_trial_chain_postgres as _chain

# Fixtures are re-exported by name so pytest finds them in this module.
_admin, admin_url, billing_url, session_factory = (
    _chain._admin,
    _chain.admin_url,
    _chain.billing_url,
    _chain.session_factory,
)
from wallet import mirror
from workload_identity import ServiceAuthError

AGENT_TYPE = "DIGITAL_MARKETING_LOCAL_SERVICE"
AGENT_VERSION = "186.0.0"
START = datetime(2027, 1, 1, tzinfo=timezone.utc)
SUPPLIER = supplier_from("DLAI Satellite Data (OPC) Pvt Ltd", "27AAKCD8188R1ZH", "Pune, Maharashtra", "27")
GST = SimpleNamespace(
    GST_LEGAL_NAME="DLAI Satellite Data (OPC) Pvt Ltd",
    GST_GSTIN="27AAKCD8188R1ZH",
    GST_ADDRESS="Pune, Maharashtra",
    GST_STATE_CODE="27",
    GST_SAC_CODE="9984",
    GST_RATE_PERCENT=18,
)
PRICES = {"STARTER_LIVE": 59_900, "GROWTH_LIVE": 119_900, "LITE_LIVE": 29_900}
SHARES = {"STARTER_LIVE": (40_000, 19_900), "GROWTH_LIVE": (80_000, 39_900), "LITE_LIVE": (20_000, 9_900)}


class Clock:
    def __init__(self, at: datetime) -> None:
        self.at = at

    def __call__(self) -> datetime:
        return self.at


class FakeProvider:
    """Razorpay's stand-in: opens orders and accepts refunds, and remembers what it was asked."""

    def __init__(self) -> None:
        self.orders: list[tuple[int, dict[str, str]]] = []
        self.refunds: list[tuple[str, int]] = []

    async def create_order(self, amount_paise: int, notes: dict[str, str]) -> dict[str, str]:
        self.orders.append((amount_paise, notes))
        return {"id": f"order_{uuid4().hex[:14]}"}

    async def create_refund(self, payment_id: str, amount_paise: int, notes: Any) -> str:
        self.refunds.append((payment_id, amount_paise))
        return f"rfnd_{uuid4().hex[:14]}"


def _package_body(code: str) -> dict[str, Any]:
    drafts, inbox = SHARES[code]
    return {
        "agentType": AGENT_TYPE,
        "agentVersion": AGENT_VERSION,
        "packageCode": code,
        "displayName": code.split("_", maxsplit=1)[0].capitalize(),
        "billingPeriodDays": 30,
        "priceInclGstPaise": PRICES[code],
        "gstRatePercent": 18,
        "infrastructureSharePaise": 0,
        "components": [
            {
                "componentId": "CONTENT_DRAFT", "kind": "COUNTED", "quantity": 8, "cadence": "SPREAD",
                "priceAllocationPaise": drafts, "recipe": [{"threadId": "llm_mid_gemini", "unitsPerUnit": 2}],
                "topupAllowed": False,
            },
            {
                "componentId": "INBOX", "kind": "TIME_ACCESS", "quantity": 1, "cadence": "UPFRONT",
                "priceAllocationPaise": inbox, "recipe": [], "topupAllowed": False,
            },
        ],
    }


@pytest.fixture(scope="module")
def packages(admin_url: str) -> SimpleNamespace:  # noqa: F811
    """The three packages as the Founder's publish chain leaves them: effective, and the Starter on sale."""
    ids: dict[str, UUID] = {}
    with _admin(admin_url) as cursor:
        for code in PRICES:
            body = _package_body(code)
            version_id = uuid4()
            cursor.execute(
                "INSERT INTO institutional.pricing_versions (version_id, kind, subject_key, version_no, state, body, "
                "body_digest, effective_from, created_by, authorized_by, authorized_at, evidence_id) "
                "VALUES (%s, 'PACKAGE', %s, 1, 'EFFECTIVE', %s::jsonb, institutional.pricing_body_digest(%s::jsonb), "
                "now() - interval '400 days', 'wc186-test', 'wc186-test', now() - interval '400 days', %s)",
                (str(version_id), f"package:{AGENT_TYPE}|{AGENT_VERSION}|{code}", json.dumps(body), json.dumps(body), str(uuid4())),
            )
            ids[code] = version_id
        cursor.execute(
            "SELECT institutional.project_package_profile(%s, '{}'::jsonb, 0, 0, 55, 'Starter')",
            (str(ids["STARTER_LIVE"]),),
        )
        cursor.execute(
            "SELECT institutional.set_package_sale_state(%s, true, 'NORMAL', 'wc186-test', 'on sale', now())",
            (str(ids["STARTER_LIVE"]),),
        )
    return SimpleNamespace(ids=ids)


async def _hire(
    admin_url: str, session_factory: Any, packages: SimpleNamespace, *, code: str = "STARTER_LIVE", at: datetime = START,
    fee: int | None = None,
) -> SimpleNamespace:
    """A paid hire as activation leaves it: a customer, a captured payment, a GST invoice and its first period."""
    hire = SimpleNamespace(
        customer_id=uuid4(), tenant_id=uuid4(), relationship_id=uuid4(), payment_id=f"pay_{uuid4().hex[:14]}",
        price=PRICES[code] if fee is None else fee,
    )
    with _admin(admin_url) as cursor:
        cursor.execute(
            "INSERT INTO business.organisations (id, tenant_id, name) VALUES (%s, %s, %s)",
            (str(hire.customer_id), str(hire.tenant_id), "WC186 throwaway tenant"),
        )
        cursor.execute(
            "INSERT INTO business.payment_intents (razorpay_payment_id, razorpay_order_id, customer_id, status, "
            "activated_at, tenant_id, relationship_id, accepted_contract_id, contract_version, contract_hash, "
            "contract_acceptance_id, payment_consent_evidence_id, payment_evidence_id, agent_type, bundle_tier) "
            "VALUES (%s, %s, %s, 'ACTIVATED', now(), %s, %s, %s, 1, %s, %s, %s, %s, %s, %s)",
            (
                hire.payment_id, f"order_{uuid4().hex[:14]}", str(hire.customer_id), str(hire.tenant_id),
                str(hire.relationship_id), str(uuid4()), "a" * 64, str(uuid4()), str(uuid4()), str(uuid4()),
                AGENT_TYPE, code,
            ),
        )
    clock = Clock(at)
    async with session_factory() as session:
        package = await PackageResolver(session).by_version(packages.ids[code])
        assert package is not None
        await PeriodCreditService(session, rates=SqlPackageReferenceData(session), now=clock).start_period(
            hire.tenant_id, hire.relationship_id, hire.customer_id, package, at, hire.price, uuid4(), hire.payment_id
        )
        await session.commit()
        await TaxDocumentService(session, SUPPLIER, now=clock).issue_for_payment(
            payment_reference=hire.payment_id, amount_paise=hire.price, payer_customer_id=hire.customer_id,
            tenant_id=hire.tenant_id, relationship_id=hire.relationship_id,
        )
        await session.commit()
    return hire


def _store(session_factory: Any, clock: Clock) -> CommercialStore:
    return CommercialStore(lambda: session_factory(), now=clock)


def _billing(session_factory: Any, clock: Clock) -> routes.CustomerBilling:
    return routes.CustomerBilling(lambda: session_factory(), now=clock, checkout_key=lambda: "rzp_test_public_key")


async def _command(store: CommercialStore, hire: SimpleNamespace, kind: str, key: UUID | None = None, **payload: Any):
    key = key or uuid4()
    context = SimpleNamespace(
        actor_subject=str(hire.customer_id), tenant_id=str(hire.tenant_id), relationship_id=str(hire.relationship_id)
    )
    projection = await store.projection(str(hire.tenant_id), hire.relationship_id)
    request = CommercialCommandRequest(
        schemaVersion="1.0", expectedProjectionVersion=projection.projection_version,
        payload=CommercialPayload(commandKind=kind, **payload),
    )
    receipt = await store.submit(context, request, str(key))
    return receipt, await store.outcome(context, receipt.command_id)


async def _rows(admin_url: str, query: str, *params: Any) -> list[tuple]:
    with _admin(admin_url) as cursor:
        cursor.execute(query, params)
        return cursor.fetchall()


def _consequence(kind: str, **fields: Any) -> routes.ConsequenceRequest:
    return routes.ConsequenceRequest.model_validate({"commandKind": kind, **fields})


async def test_a_customer_sees_only_their_own_hire_and_invoices(admin_url, session_factory, packages) -> None:  # noqa: F811
    a = await _hire(admin_url, session_factory, packages)
    b = await _hire(admin_url, session_factory, packages, code="GROWTH_LIVE")
    billing = _billing(session_factory, Clock(START + timedelta(days=5)))

    mine = await billing.summary(a.tenant_id, a.relationship_id)
    assert (mine["state"], mine["plan"]["packageCode"], mine["plan"]["priceInclGstPaise"]) == ("ACTIVE", "STARTER_LIVE", 59_900)
    assert mine["periodEnd"] == "2027-01-31T00:00:00Z"
    # B's relationship asked with A's tenant, and A's asked with B's: nothing of the other customer comes back.
    assert (await billing.summary(a.tenant_id, b.relationship_id))["state"] == "NOT_STARTED"
    assert (await billing.summary(b.tenant_id, a.relationship_id))["state"] == "NOT_STARTED"
    refused = await billing.consequence(a.tenant_id, b.relationship_id, _consequence("TERMINATE_RELATIONSHIP"))
    assert refused["status"] == "UNAVAILABLE" and "plan" not in refused

    async with session_factory() as session:
        service = TaxDocumentService(session, SUPPLIER)
        listed = await service.list_documents(tenant_id=a.tenant_id)
        assert [(item.total_paise, item.tenant_id) for item in listed] == [(59_900, a.tenant_id)]
        theirs = await service.list_documents(tenant_id=b.tenant_id)
        assert await service.get(theirs[0].document_id, tenant_id=a.tenant_id) is None
        readable = render_html(listed[0])
    assert "599.00" in readable and "inclusive of GST" in readable


async def test_a_terminate_mid_period_keeps_service_to_the_period_end_with_no_refund(
    admin_url, session_factory, packages  # noqa: F811
) -> None:
    hire = await _hire(admin_url, session_factory, packages)
    clock = Clock(START + timedelta(days=10))
    store, billing = _store(session_factory, clock), _billing(session_factory, clock)

    shown = await billing.consequence(hire.tenant_id, hire.relationship_id, _consequence("TERMINATE_RELATIONSHIP"))
    receipt, outcome = await _command(store, hire, "TERMINATE_RELATIONSHIP")

    end = START + timedelta(days=30)
    assert (shown["status"], shown["effectiveAt"], shown["refundFeePaise"]) == ("PENDING", "2027-01-31T00:00:00Z", 0)
    assert shown["exportAvailableUntil"] == (end + timedelta(days=EXPORT_WINDOW_DAYS)).isoformat().replace("+00:00", "Z")
    assert (receipt.status, outcome.refund_fee_paise, outcome.effective_at) == ("PENDING", 0, end)
    assert outcome.export_available_until == end + timedelta(days=EXPORT_WINDOW_DAYS)
    # What the customer was shown is what happened, and the card was not refunded for the days left.
    assert shown["effectiveAt"] == outcome.effective_at.isoformat().replace("+00:00", "Z")
    assert await _rows(admin_url, "SELECT count(*) FROM business.billing_adjustments WHERE tenant_id = %s", str(hire.tenant_id)) == [(0,)]

    summary = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert summary["state"] == "TERMINATING" and summary["renewal"]["state"] == "ENDING"
    assert summary["termination"]["endsAt"] == "2027-01-31T00:00:00Z"
    assert summary["nextRenewalAt"] is None
    async with session_factory() as session:
        period = await PeriodStore(session).current(hire.tenant_id, hire.relationship_id, clock())
    assert period is not None and period.status == "ACTIVE", "service continues to the paid period end"


async def test_a_double_click_on_terminate_is_idempotent(admin_url, session_factory, packages) -> None:  # noqa: F811
    hire = await _hire(admin_url, session_factory, packages)
    store = _store(session_factory, Clock(START + timedelta(days=3)))
    key = uuid4()

    first, _ = await _command(store, hire, "TERMINATE_RELATIONSHIP", key)
    second, _ = await _command(store, hire, "TERMINATE_RELATIONSHIP", key)
    third, outcome = await _command(store, hire, "TERMINATE_RELATIONSHIP")  # a second tab, a fresh key

    assert second.replayed and second.command_id == first.command_id
    assert third.command_id != first.command_id and outcome.status == "PENDING"
    assert outcome.effective_at == START + timedelta(days=30), "a second request never moves the end date"
    assert await _rows(
        admin_url,
        "SELECT count(*) FROM business.commercial_commands WHERE tenant_id = %s AND command_kind = 'TERMINATE_RELATIONSHIP'",
        str(hire.tenant_id),
    ) == [(2,)]
    assert await _rows(admin_url, "SELECT count(*) FROM business.billing_adjustments WHERE tenant_id = %s", str(hire.tenant_id)) == [(0,)]


async def test_export_is_open_after_the_hire_ends_and_refused_after_90_days(
    admin_url, session_factory, packages  # noqa: F811
) -> None:
    hire = await _hire(admin_url, session_factory, packages)
    clock = Clock(START + timedelta(days=10))
    store, billing = _store(session_factory, clock), _billing(session_factory, clock)
    assert (await billing.summary(hire.tenant_id, hire.relationship_id))["exportWindow"]["state"] == "NOT_APPLICABLE"
    await _command(store, hire, "TERMINATE_RELATIONSHIP")
    end = START + timedelta(days=30)

    clock.at = end + timedelta(hours=1)
    async with session_factory() as session:
        assert await LifecycleService(session, rates=SqlPackageReferenceData(session), now=clock).finalize_terminations() >= 1
        await session.commit()
    ended = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert ended["state"] == "TERMINATED" and ended["exportWindow"]["state"] == "OPEN"

    clock.at = end + timedelta(days=EXPORT_WINDOW_DAYS, seconds=-1)
    assert (await billing.summary(hire.tenant_id, hire.relationship_id))["exportWindow"]["state"] == "OPEN"
    clock.at = end + timedelta(days=EXPORT_WINDOW_DAYS, seconds=1)
    closed = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert closed["exportWindow"] == {"state": "CLOSED", "availableUntil": "2027-05-01T00:00:00Z"}


async def test_pause_credits_the_unused_days_to_the_next_invoice_and_never_the_card(
    admin_url, session_factory, packages  # noqa: F811
) -> None:
    hire = await _hire(admin_url, session_factory, packages)
    clock = Clock(START + timedelta(days=10))
    store, billing = _store(session_factory, clock), _billing(session_factory, clock)

    shown = await billing.consequence(hire.tenant_id, hire.relationship_id, _consequence("PAUSE_RELATIONSHIP"))
    receipt, outcome = await _command(store, hire, "PAUSE_RELATIONSHIP")

    async with session_factory() as session:
        package = await PackageResolver(session).by_version(packages.ids["STARTER_LIVE"])
    expected = paused_fee_credit_paise(package.body, 59_900, None, START, START + timedelta(days=30), clock())
    assert 39_000 < expected < 40_000
    assert (shown["status"], shown["creditFeePaise"]) == ("COMPLETED", expected)
    assert (receipt.status, outcome.credit_fee_paise, outcome.refund_fee_paise) == ("COMPLETED", expected, None)
    assert await _rows(
        admin_url,
        "SELECT adjustment_kind, amount_paise, status FROM business.billing_adjustments WHERE tenant_id = %s",
        str(hire.tenant_id),
    ) == [("FEE_CREDIT", expected, "AVAILABLE")], "a credit for the next invoice, no card refund"

    summary = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert summary["creditAvailablePaise"] == expected and summary["state"] == "PAUSED"
    assert summary["renewal"]["amountDuePaise"] == 59_900 - expected, "the next invoice is smaller by the credit"
    again = await billing.consequence(hire.tenant_id, hire.relationship_id, _consequence("PAUSE_RELATIONSHIP"))
    assert again["status"] == "REJECTED", "a second pause is not a second credit"


async def test_an_upgrade_is_charged_pro_rata_at_once_and_a_downgrade_waits_for_the_next_period(
    admin_url, session_factory, packages  # noqa: F811
) -> None:
    hire = await _hire(admin_url, session_factory, packages)
    clock = Clock(START + timedelta(days=10))
    store, billing = _store(session_factory, clock), _billing(session_factory, clock)

    shown = await billing.consequence(
        hire.tenant_id, hire.relationship_id, _consequence("UPGRADE_PACKAGE", targetPackageCode="GROWTH_LIVE")
    )
    receipt, outcome = await _command(store, hire, "UPGRADE_PACKAGE", targetPackageCode="GROWTH_LIVE")

    # 60,000 paise more per period, 20 of 30 days left: exactly 40,000 paise, and the same figure everywhere.
    assert (shown["status"], shown["proratedFeeDifferencePaise"], shown["effectiveAt"]) == ("COMPLETED", 40_000, "2027-01-11T00:00:00Z")
    assert (receipt.status, outcome.prorated_fee_difference_paise) == ("COMPLETED", 40_000)
    assert await _rows(
        admin_url, "SELECT adjustment_kind, amount_paise FROM business.billing_adjustments WHERE tenant_id = %s", str(hire.tenant_id)
    ) == [("UPGRADE_FEE", 40_000)]
    assert (await billing.summary(hire.tenant_id, hire.relationship_id))["plan"]["packageCode"] == "GROWTH_LIVE"

    other = await _hire(admin_url, session_factory, packages)
    downgrade = await billing.consequence(
        other.tenant_id, other.relationship_id, _consequence("DOWNGRADE_PACKAGE", targetPackageCode="LITE_LIVE")
    )
    receipt, outcome = await _command(store, other, "DOWNGRADE_PACKAGE", targetPackageCode="LITE_LIVE")
    assert (downgrade["status"], downgrade["effectiveAt"]) == ("PENDING", "2027-01-31T00:00:00Z")
    assert (receipt.status, outcome.effective_at) == ("PENDING", START + timedelta(days=30))
    kept = await billing.summary(other.tenant_id, other.relationship_id)
    assert kept["plan"]["packageCode"] == "STARTER_LIVE", "the current plan runs to the period end"
    assert kept["scheduledChange"]["packageCode"] == "LITE_LIVE" and kept["scheduledChange"]["effectiveAt"] == "2027-01-31T00:00:00Z"
    assert await _rows(admin_url, "SELECT count(*) FROM business.billing_adjustments WHERE tenant_id = %s", str(other.tenant_id)) == [(0,)]
    wrong = await billing.consequence(
        other.tenant_id, other.relationship_id, _consequence("UPGRADE_PACKAGE", targetPackageCode="LITE_LIVE")
    )
    assert (wrong["status"], wrong["blockedReason"]) == ("REJECTED", "TARGET_PACKAGE_NOT_DEARER")


async def test_a_renewal_paid_in_full_from_credit_needs_no_step(
    admin_url, session_factory, packages, monkeypatch  # noqa: F811
) -> None:
    monkeypatch.setattr(mirror, "wallet_authority", lambda settings=None: "WALLET")
    hire = await _hire(admin_url, session_factory, packages)
    async with session_factory() as session:
        await BillingAdjustments(session).record_fee_credit(hire.tenant_id, hire.relationship_id, uuid4(), 59_900)
        await session.commit()
    clock, provider = Clock(START + timedelta(days=28)), FakeProvider()
    billing = _billing(session_factory, clock)
    before = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert before["renewal"]["state"] == "FROM_CREDIT" and before["renewal"]["amountDuePaise"] == 0

    await run_renewal_sweep(lambda: session_factory(), provider, now=clock)

    after = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert after["renewal"]["state"] == "PAID_FROM_CREDIT" and after["renewal"]["feePaidPaise"] == 0
    assert after["creditAvailablePaise"] == 0
    assert not [notes for _, notes in provider.orders if notes["tenant_id"] == str(hire.tenant_id)], "no provider order"


async def test_an_unpaid_renewal_shows_the_order_then_the_grace_end_then_the_suspension(
    admin_url, session_factory, packages, monkeypatch  # noqa: F811
) -> None:
    monkeypatch.setattr(mirror, "wallet_authority", lambda settings=None: "WALLET")
    hire = await _hire(admin_url, session_factory, packages)
    clock, provider = Clock(START + timedelta(days=27)), FakeProvider()
    billing = _billing(session_factory, clock)
    assert (await billing.summary(hire.tenant_id, hire.relationship_id))["renewal"]["state"] == "UPCOMING"

    clock.at = START + timedelta(days=28)
    await run_renewal_sweep(lambda: session_factory(), provider, now=clock)
    due = (await billing.summary(hire.tenant_id, hire.relationship_id))["renewal"]
    mine = [(amount, notes) for amount, notes in provider.orders if notes["tenant_id"] == str(hire.tenant_id)]
    assert [amount for amount, _ in mine] == [59_900]
    assert due["state"] == "PAYMENT_DUE" and due["dueBy"] == "2027-01-31T00:00:00Z"
    assert due["order"]["amountPaise"] == 59_900 and due["order"]["checkoutKey"] == "rzp_test_public_key"
    assert due["graceDays"] == 7 and due["graceEndsAtIfUnpaid"] == "2027-02-07T00:00:00Z"

    clock.at = START + timedelta(days=31)
    await run_renewal_sweep(lambda: session_factory(), provider, now=clock)
    grace = (await billing.summary(hire.tenant_id, hire.relationship_id))["renewal"]
    # Grace runs from the day the sweep noticed the unpaid period (day 31), seven days by the POLICY.
    assert grace["state"] == "GRACE" and grace["graceEndsAt"] == "2027-02-08T00:00:00Z"
    assert grace["stopsOn"] == "SUSPENSION_AND_CREDIT_LAPSES" and grace["order"]["orderId"] == due["order"]["orderId"]

    clock.at = START + timedelta(days=39)
    async with session_factory() as session:
        assert await LifecycleService(session, rates=SqlPackageReferenceData(session), now=clock).suspend_expired_grace() >= 1
        await session.commit()
    suspended = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert suspended["state"] == "SUSPENDED" and suspended["renewal"]["state"] == "SUSPENDED"
    assert suspended["renewal"]["graceEndedAt"] == "2027-02-08T00:00:00Z"
    assert suspended["renewal"]["order"]["orderId"] == due["order"]["orderId"], "a suspended hire can still be paid"


async def test_paying_the_open_renewal_order_renews_once_and_issues_its_invoice(
    admin_url, session_factory, packages, monkeypatch  # noqa: F811
) -> None:
    monkeypatch.setattr(mirror, "wallet_authority", lambda settings=None: "WALLET")
    hire = await _hire(admin_url, session_factory, packages)
    clock, provider = Clock(START + timedelta(days=29)), FakeProvider()
    billing = _billing(session_factory, clock)
    await run_renewal_sweep(lambda: session_factory(), provider, now=clock)
    order = (await billing.summary(hire.tenant_id, hire.relationship_id))["renewal"]["order"]

    # The capture webhook's completion step: the same service call and invoice the router's renewal capture makes.
    paid = f"pay_{uuid4().hex[:14]}"
    for _ in range(2):
        async with session_factory() as session:
            period = await LifecycleService(session, rates=SqlPackageReferenceData(session), now=clock).renew_paid(
                hire.tenant_id, hire.relationship_id, hire.customer_id, payment_reference=paid,
                fee_paid_paise=order["amountPaise"], evidence_id=uuid4(), authority="WALLET",
            )
            await session.commit()
            await TaxDocumentService(session, SUPPLIER, now=clock).issue_for_payment(
                payment_reference=paid, amount_paise=order["amountPaise"], payer_customer_id=hire.customer_id,
                tenant_id=hire.tenant_id, relationship_id=hire.relationship_id,
            )
            await session.commit()
        assert period is not None and period.period_start == START + timedelta(days=30)

    summary = await billing.summary(hire.tenant_id, hire.relationship_id)
    assert summary["renewal"]["state"] == "PAID" and summary["renewal"]["nextPeriodStart"] == "2027-01-31T00:00:00Z"
    async with session_factory() as session:
        documents = await TaxDocumentService(session, SUPPLIER).list_documents(tenant_id=hire.tenant_id)
    assert sorted(item.total_paise for item in documents) == [59_900, 59_900], "one invoice per payment, none doubled"


async def test_a_service_failure_refund_shows_as_a_credit_note_in_the_customers_billing(
    admin_url, session_factory, packages  # noqa: F811
) -> None:
    # The customer-initiated request is not decided by the lifecycle policy; the outcome of the documented-failure
    # path (an operator cites the evidence id, policy D2) is what the customer then sees.
    hire = await _hire(admin_url, session_factory, packages)
    other = await _hire(admin_url, session_factory, packages)
    clock, provider = Clock(START + timedelta(days=10)), FakeProvider()
    async with session_factory() as session:
        outcome = await LifecycleService(session, rates=SqlPackageReferenceData(session), now=clock).execute(
            "TERMINATE_RELATIONSHIP", hire.tenant_id, hire.relationship_id, uuid4(), service_failure_evidence_id=uuid4()
        )
        await session.commit()
    assert outcome.status == "COMPLETED" and 39_000 < outcome.refund_fee_paise < 40_000
    async with session_factory() as session:
        assert await BillingAdjustments(session, now=clock).dispatch_pending(provider, 50) >= 1
        await session.commit()
    async with session_factory() as session:
        await issue_pending_credit_notes(session, GST, 50)

    assert provider.refunds == [(hire.payment_id, outcome.refund_fee_paise)]
    async with session_factory() as session:
        service = TaxDocumentService(session, SUPPLIER)
        mine = await service.list_documents(tenant_id=hire.tenant_id)
        theirs = await service.list_documents(tenant_id=other.tenant_id)
    kinds = {item.document_kind: item for item in mine}
    assert set(kinds) == {"TAX_INVOICE", "CREDIT_NOTE"}
    assert kinds["CREDIT_NOTE"].total_paise == outcome.refund_fee_paise
    assert kinds["CREDIT_NOTE"].original_document_id == kinds["TAX_INVOICE"].document_id
    assert [item.document_kind for item in theirs] == ["TAX_INVOICE"], "the other customer sees no credit note"
    ended = await _billing(session_factory, clock).summary(hire.tenant_id, hire.relationship_id)
    assert ended["state"] == "TERMINATED" and ended["exportWindow"]["state"] == "OPEN"


async def test_a_package_taken_off_sale_keeps_the_locked_price_on_renewal(
    admin_url, session_factory, packages, monkeypatch  # noqa: F811
) -> None:
    monkeypatch.setattr(mirror, "wallet_authority", lambda settings=None: "WALLET")
    hire = await _hire(admin_url, session_factory, packages)
    clock = Clock(START + timedelta(days=20))
    billing = _billing(session_factory, clock)
    assert (await billing.summary(hire.tenant_id, hire.relationship_id))["lockedPrice"]["packageOnSale"] is True

    with _admin(admin_url) as cursor:
        cursor.execute(
            "SELECT institutional.set_package_sale_state(%s, false, 'SAFETY', 'wc186-test', 'closed to new customers', now())",
            (str(packages.ids["STARTER_LIVE"]),),
        )
    try:
        locked = (await billing.summary(hire.tenant_id, hire.relationship_id))["lockedPrice"]
        assert locked["packageOnSale"] is False
        assert (locked["priceInclGstPaise"], locked["renewalPriceInclGstPaise"]) == (59_900, 59_900)
        provider = FakeProvider()
        clock.at = START + timedelta(days=28)
        await run_renewal_sweep(lambda: session_factory(), provider, now=clock)
        assert [amount for amount, notes in provider.orders if notes["tenant_id"] == str(hire.tenant_id)] == [59_900]
    finally:
        with _admin(admin_url) as cursor:
            cursor.execute(
                "SELECT institutional.set_package_sale_state(%s, true, 'NORMAL', 'wc186-test', 'on sale', now())",
                (str(packages.ids["STARTER_LIVE"]),),
            )


async def test_an_unacknowledged_price_change_notice_leaves_the_renewal_price_alone(
    admin_url, session_factory, packages  # noqa: F811
) -> None:
    hire = await _hire(admin_url, session_factory, packages)
    clock = Clock(START + timedelta(days=20))
    async with session_factory() as session:
        from payment.price_protection import PriceProtection

        await PriceProtection(session, now=clock).notify(
            hire.tenant_id, hire.relationship_id, packages.ids["STARTER_LIVE"], packages.ids["GROWTH_LIVE"], 59_900, 119_900, uuid4()
        )
        await session.commit()
    locked = (await _billing(session_factory, clock).summary(hire.tenant_id, hire.relationship_id))["lockedPrice"]
    assert locked["renewalPriceInclGstPaise"] == 59_900
    assert (locked["notice"]["status"], locked["notice"]["newPricePaise"]) == ("NOTIFIED", 119_900)
    assert locked["notice"]["effectiveFrom"] == "2027-02-20T00:00:00Z", "30 days after the notice"


async def test_consequence_computation_writes_nothing(admin_url, session_factory, packages) -> None:  # noqa: F811
    hire = await _hire(admin_url, session_factory, packages)
    billing = _billing(session_factory, Clock(START + timedelta(days=10)))
    tables = ("relationship_periods", "billing_adjustments", "relationship_period_marks", "commercial_commands")
    count = "SELECT " + " + ".join(f"(SELECT count(*) FROM business.{table} WHERE tenant_id = %s)" for table in tables)
    before = await _rows(admin_url, count, *([str(hire.tenant_id)] * len(tables)))
    for request in (
        _consequence("PAUSE_RELATIONSHIP"),
        _consequence("TERMINATE_RELATIONSHIP"),
        _consequence("UPGRADE_PACKAGE", targetPackageCode="GROWTH_LIVE"),
        _consequence("DOWNGRADE_PACKAGE", targetPackageCode="LITE_LIVE"),
        _consequence("RESUME_RELATIONSHIP"),
    ):
        assert (await billing.consequence(hire.tenant_id, hire.relationship_id, request))["status"] in {"COMPLETED", "PENDING"}
    assert await _rows(admin_url, count, *([str(hire.tenant_id)] * len(tables))) == before


def _route_request(context: SimpleNamespace, state: SimpleNamespace) -> SimpleNamespace:
    return SimpleNamespace(headers={"X-Correlation-ID": context.correlation_id}, method="GET", scope={}, app=SimpleNamespace(state=state))


def _verifier(context: SimpleNamespace, seen: list):
    def verified(request, route, operation, body, predicate):
        seen.append((route, operation, body))
        if not predicate(context):
            raise ServiceAuthError("SERVICE_AUTHORIZATION_DENIED")
        return context

    return verified


async def test_the_private_routes_refuse_a_context_for_another_relationship(
    admin_url, session_factory, packages, monkeypatch  # noqa: F811
) -> None:
    a = await _hire(admin_url, session_factory, packages)
    b = await _hire(admin_url, session_factory, packages)
    seen: list = []
    context = SimpleNamespace(
        tenant_id=str(a.tenant_id), relationship_id=str(a.relationship_id), actor_subject="actor-a", correlation_id="corr-1"
    )
    monkeypatch.setattr(routes._private, "_verify", _verifier(context, seen))
    state = SimpleNamespace(customer_billing=_billing(session_factory, Clock(START + timedelta(days=5))))
    request = _route_request(context, state)

    own = await routes.get_customer_billing_summary(a.relationship_id, request)
    assert own["state"] == "ACTIVE"
    with pytest.raises(HTTPException) as denied:
        await routes.get_customer_billing_summary(b.relationship_id, request)
    assert denied.value.status_code == 401
    with pytest.raises(HTTPException) as denied_post:
        await routes.preview_customer_lifecycle(b.relationship_id, _consequence("TERMINATE_RELATIONSHIP"), request)
    assert denied_post.value.status_code == 401
    assert seen[0][:2] == (routes.SUMMARY_ROUTE, routes.SUMMARY_OPERATION)


async def test_the_signed_body_of_a_preview_is_the_canonical_request_with_absent_fields_as_null(
    admin_url, session_factory, packages, monkeypatch  # noqa: F811
) -> None:
    hire = await _hire(admin_url, session_factory, packages)
    seen: list = []
    context = SimpleNamespace(
        tenant_id=str(hire.tenant_id), relationship_id=str(hire.relationship_id), actor_subject="actor", correlation_id="corr-1"
    )
    monkeypatch.setattr(routes._private, "_verify", _verifier(context, seen))
    state = SimpleNamespace(customer_billing=_billing(session_factory, Clock(START + timedelta(days=5))))
    await routes.preview_customer_lifecycle(hire.relationship_id, _consequence("TERMINATE_RELATIONSHIP"), _route_request(context, state))

    canonical = '{"commandKind":"TERMINATE_RELATIONSHIP","componentIds":null,"targetPackageCode":null}'
    assert _digest(seen[0][2]) == hashlib.sha256(canonical.encode()).hexdigest()
    assert seen[0][:2] == (routes.CONSEQUENCE_ROUTE, routes.CONSEQUENCE_OPERATION)


async def test_the_projection_the_customer_commands_against_is_stored_for_the_tenant_only(
    admin_url, session_factory, packages  # noqa: F811
) -> None:
    a = await _hire(admin_url, session_factory, packages)
    b = await _hire(admin_url, session_factory, packages)
    store = _store(session_factory, Clock(START + timedelta(days=2)))
    await store.projection(str(a.tenant_id), a.relationship_id)
    async with session_factory() as session:
        assert await CommercialRepository(session).latest_projection(b.tenant_id, a.relationship_id) is None
        assert await CommercialRepository(session).latest_projection(a.tenant_id, a.relationship_id) is not None

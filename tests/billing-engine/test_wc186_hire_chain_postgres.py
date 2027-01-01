# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R001, WC186-R002
# constitutional_basis: C-023, C-026, C-059, C-088
"""The paid Hire, Billing's half, on a database built from the REAL init files, as the real billing role.

Trial taught the lesson three times: every piece passed its own tests and nobody ran the whole journey. Here the
production payment router, the capture ledger, the invoicing service, the money reconciliation and the paid and
zero-price activations run on a connection of the real `billing_runtime` login (NOSUPERUSER NOBYPASSRLS, row security
forced) against the Starter package the Founder published with the WC-183 helper. Razorpay is the only stand-in: its HTTP
is a recording transport, while the order, the payment signature, the webhook signature and every check of them are the
production code. Customers are registered as identity provisioning leaves them: the organisation id is the tenant id and
is never the account id that pays.

The Business Platform's half of the same journey (quote, acquisition intent, continuation, contract acceptance, checkout
and activation) runs in tests/business-platform.Tests/HireEndToEndChainPostgresTests.cs on the same init files; both
halves pin the messages they exchange to tests/fixtures/wc186-hire-wire.json, so neither can drift from what the other
sends.

It skips unless WC179_TRIAL_CHAIN_DATABASE_URL is set; scripts/test-wc179-trial-chain-postgres.sh sets it.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import fakeredis
import httpx
import pytest
from fastapi import FastAPI

import config as billing_config
import payment.router as payment_router
from fastapi import HTTPException
from invoicing.identity import gstin_checksum
from package_catalog import PackageCatalog
from payment import paid_activation, razorpay_client
from payment.capture_reconciliation import reconcile_captures
from payment.models import PaidActivationRequest, PaidActivationResult, ZeroPriceActivationRequest
from payment.paid_activation import PaidActivationService
from payment.zero_price_activation import ZeroPriceActivationService
from pricing.models import PricingKind, VersionState
import test_wc179_trial_chain_postgres as _chain

# Fixtures are re-exported by name so pytest finds them in this module.
_admin, admin_url, billing_url, session_factory = (
    _chain._admin,
    _chain.admin_url,
    _chain.billing_url,
    _chain.session_factory,
)
from test_wc183_hire_publish_chain_postgres import (  # noqa: F401  (fixtures and helpers)
    AGENT_TYPE,
    AGENT_VERSION,
    FOUNDER,
    WHATSAPP_RATE,
    _publish,
    _real_module,
    _service,
    ce,
    contracts_root,
    starter_live_body,
)
from wallet.service import WalletService

KEY_ID = "rzp_test_wc186chainkey"
# Generated per run: the stand-in's signing secrets exist only for this process.
KEY_SECRET = f"standin{uuid4().hex}"
WEBHOOK_SECRET = f"standin{uuid4().hex}"
PACKAGE_CODE = "STARTER_LIVE"
STARTER_PRICE_PAISE = 59900
FULL_DISCOUNT_COUPON = "DEMO100"  # seeded by the init files for this agent version at 100 percent
WIRE = json.loads((Path(__file__).resolve().parents[1] / "fixtures" / "wc186-hire-wire.json").read_text())

# A valid GSTIN (checksum included) for the stand-in supplier; it is a test identity, not the Founder's.
SUPPLIER = {
    "GST_LEGAL_NAME": "WAOOAW Test Supplier",
    "GST_GSTIN": "29ABCDE1234F1Z" + gstin_checksum("29ABCDE1234F1Z"),
    "GST_ADDRESS": "1 Test Street, Bengaluru",
    "GST_STATE_CODE": "29",
}


def sign(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


@dataclass
class RazorpayStandIn:
    """What Razorpay's HTTP API would answer. Nothing here decides a business outcome: it records what Billing asked."""

    orders: dict[str, dict[str, Any]] = field(default_factory=dict)
    payments: dict[str, dict[str, Any]] = field(default_factory=dict)
    order_requests: int = 0
    unreachable: bool = False
    token: str = field(default_factory=lambda: uuid4().hex[:10])

    def handler(self, request: httpx.Request) -> Any:
        return self._answer(request)

    async def _answer(self, request: httpx.Request) -> httpx.Response:
        if self.unreachable:
            raise httpx.ConnectError("stand-in unreachable", request=request)
        path = request.url.path
        if request.method == "POST" and path == "/v1/orders":
            body = json.loads(request.content)
            self.order_requests += 1
            order_id = f"order_{self.token}{self.order_requests:03d}"
            # Razorpay takes a moment to answer, which is when a second click on Pay arrives.
            await asyncio.sleep(0.05)
            self.orders[order_id] = {
                "id": order_id,
                "amount": body["amount"],
                "currency": body["currency"],
                "notes": body["notes"],
            }
            return httpx.Response(200, json=self.orders[order_id])
        if request.method == "GET" and path.startswith("/v1/payments/"):
            payment = self.payments.get(path.rsplit("/", 1)[1])
            return httpx.Response(200, json=payment) if payment else httpx.Response(404, json={"error": "not found"})
        return httpx.Response(404, json={"error": "unhandled"})

    def attempt(self, order_id: str, *, outcome: str = "captured", amount: int | None = None) -> dict[str, Any]:
        """The customer pays on Razorpay's own page: a declined card leaves a failed payment on the order."""
        order = self.orders[order_id]
        payment_id = f"pay_{self.token}{len(self.payments) + 1:03d}"
        self.payments[payment_id] = {
            "id": payment_id,
            "order_id": order_id,
            "amount": amount if amount is not None else order["amount"],
            "currency": "INR",
            "status": outcome,
            "notes": order["notes"],
        }
        return self.payments[payment_id]

    @staticmethod
    def browser_result(payment: dict[str, Any]) -> dict[str, str]:
        order_id, payment_id = payment["order_id"], payment["id"]
        return {
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": sign(KEY_SECRET, f"{order_id}|{payment_id}".encode()),
        }

    @staticmethod
    def webhook(event: str, payment: dict[str, Any], event_id: str | None = None) -> tuple[bytes, dict[str, str]]:
        body = json.dumps({"event": event, "payload": {"payment": {"entity": payment}}}).encode()
        return body, {
            "X-Razorpay-Signature": sign(WEBHOOK_SECRET, body),
            "X-Razorpay-Event-Id": event_id or f"evt_{payment['id']}_{event}",
            "Content-Type": "application/json",
        }


@dataclass
class Customer:
    """One registered customer: the account that pays and signs in, and the organisation (tenant) that owns the hire."""

    account_id: UUID
    tenant_id: UUID
    relationship_id: UUID = field(default_factory=uuid4)
    intent_id: UUID = field(default_factory=uuid4)
    correlation_id: UUID = field(default_factory=uuid4)
    contract_id: UUID = field(default_factory=uuid4)
    acceptance_id: UUID = field(default_factory=uuid4)
    consent_id: UUID = field(default_factory=uuid4)
    contract_checkout_intent_id: UUID = field(default_factory=uuid4)
    contract_hash: str = field(default_factory=lambda: hashlib.sha256(uuid4().bytes).hexdigest())


@dataclass
class Environment:
    client: httpx.AsyncClient
    razorpay: RazorpayStandIn
    admin_url: str
    session_factory: Any
    package: Any

    def customer(self) -> Customer:
        """A customer as identity provisioning leaves one: the organisation id is the tenant id, never the account id."""
        customer = Customer(account_id=uuid4(), tenant_id=uuid4())
        with _admin(self.admin_url) as cursor:
            cursor.execute(
                "INSERT INTO business.organisations (id, tenant_id, name) VALUES (%s, %s, %s)",
                (str(customer.tenant_id), str(customer.tenant_id), "WC186 throwaway tenant"),
            )
        return customer

    def scalar(self, query: str, *params: Any) -> Any:
        with _admin(self.admin_url) as cursor:
            cursor.execute(query, params)
            return cursor.fetchone()[0]

    def rows(self, query: str, *params: Any) -> list[tuple[Any, ...]]:
        with _admin(self.admin_url) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()

    def invoices_of(self, payment_id: str) -> list[tuple[Any, ...]]:
        return self.rows(
            "SELECT total_paise, payer_customer_id::text FROM business.tax_documents "
            "WHERE source_kind = 'PAYMENT' AND source_reference = %s AND document_kind = 'TAX_INVOICE'",
            payment_id,
        )


class Hire:
    """One customer's hire, step by step, each step as the web route or the Business Platform performs it."""

    def __init__(self, env: Environment, customer: Customer) -> None:
        self.env, self.customer = env, customer
        self.order_id: str | None = None
        self.payment: dict[str, Any] | None = None
        self.evidence_id: UUID | None = None
        self.subscription_id: UUID | None = None

    @property
    def intent(self) -> str:
        return str(self.customer.intent_id)

    def checkout_body(self, **more: Any) -> dict[str, Any]:
        package = self.env.package
        return {
            "checkout_intent_id": self.intent,
            "correlation_id": str(self.customer.correlation_id),
            "customer_id": str(self.customer.account_id),
            "professional_type": AGENT_TYPE,
            "professional_version": AGENT_VERSION,
            "disclosure_revision": "1.0.0",
            "terms_version": "2026-11-30",
            "gross_amount_inr_paise": package.price_incl_gst_paise,
            "gst_amount_inr_paise": package.gst_paise,
            "cadence": "MONTHLY",
            **more,
        }

    async def start(self, **more: Any) -> httpx.Response:
        response = await self.env.client.post("/payments/hire-checkout", json=self.checkout_body(**more))
        if response.status_code == 200 and response.json().get("provider_order_reference"):
            self.order_id = response.json()["provider_order_reference"]
        return response

    def pay(self, outcome: str = "captured", amount: int | None = None) -> dict[str, Any]:
        assert self.order_id, "no order to pay"
        payment = self.env.razorpay.attempt(self.order_id, outcome=outcome, amount=amount)
        if outcome == "captured":
            self.payment = payment
        return payment

    async def confirm(self, payment: dict[str, Any] | None = None, customer_id: UUID | None = None) -> httpx.Response:
        payment = payment or self.payment
        assert payment
        return await self.env.client.post(
            "/payments/hire-checkout/confirm",
            json={
                "checkout_intent_id": self.intent,
                "customer_id": str(customer_id or self.customer.account_id),
                **self.env.razorpay.browser_result(payment),
            },
        )

    async def webhook(
        self, payment: dict[str, Any] | None = None, event: str = "payment.captured", event_id: str | None = None
    ) -> httpx.Response:
        body, headers = self.env.razorpay.webhook(event, payment or self.payment, event_id)
        return await self.env.client.post("/payments/webhooks/razorpay", content=body, headers=headers)

    def continuation(self) -> None:
        """The Business Platform's continuation: a relationship in Configuring with the paying account as employer."""
        with _admin(self.env.admin_url) as cursor:
            cursor.execute(
                "INSERT INTO business.employment_relationships "
                "(relationship_id, tenant_id, professional_type, evaluation_intent_id, initiating_participant_id, state, "
                " acquisition_mode, authority_snapshot_id) VALUES (%s, %s, %s, %s, %s, 'CONFIGURING', 'HIRE', %s)",
                (
                    str(self.customer.relationship_id),
                    str(self.customer.tenant_id),
                    AGENT_TYPE,
                    self.intent,
                    str(self.customer.account_id),
                    str(uuid4()),
                ),
            )

    async def bind(self, relationship_id: UUID | None = None, customer_id: UUID | None = None) -> httpx.Response:
        return await self.env.client.post(
            "/payments/hire-checkout/bind",
            json={
                "checkout_intent_id": self.intent,
                "customer_id": str(customer_id or self.customer.account_id),
                "relationship_id": str(relationship_id or self.customer.relationship_id),
            },
        )

    def accept_contract(self) -> None:
        with _admin(self.env.admin_url) as cursor:
            cursor.execute(
                "UPDATE business.employment_relationships SET accepted_contract_id = %s, "
                "state = 'CONTRACT_ACCEPTED_PENDING_PAYMENT' WHERE relationship_id = %s",
                (str(self.customer.contract_id), str(self.customer.relationship_id)),
            )

    def relationship_checkout_body(self, checkout_intent_id: UUID | None = None) -> dict[str, Any]:
        customer, package = self.customer, self.env.package
        return {
            "checkout_intent_id": str(checkout_intent_id or customer.contract_checkout_intent_id),
            "tenant_id": str(customer.tenant_id),
            "customer_id": str(customer.account_id),
            "relationship_id": str(customer.relationship_id),
            "contract_id": str(customer.contract_id),
            "contract_version": 1,
            "contract_hash": customer.contract_hash,
            "contract_acceptance_id": str(customer.acceptance_id),
            "payment_consent_evidence_id": str(customer.consent_id),
            "agent_type": AGENT_TYPE,
            "bundle_tier": package.package_code,
            "gross_amount_inr_paise": package.price_incl_gst_paise,
            "gst_amount_inr_paise": package.gst_paise,
            "quote_version": "q" * 64,
            "idempotency_key": str(uuid4()),
        }

    async def relationship_checkout(self, checkout_intent_id: UUID | None = None) -> httpx.Response:
        """What the Business Platform asks Billing once the contract is accepted (HttpRelationshipPaymentGateway)."""
        response = await self.env.client.post(
            "/payments/relationship-checkout", json=self.relationship_checkout_body(checkout_intent_id)
        )
        if response.status_code == 200 and response.json().get("commercial_evidence_id"):
            self.evidence_id = UUID(response.json()["commercial_evidence_id"])
        return response

    async def activate(self, activation_intent_id: UUID | None = None, zero_price: bool = False) -> UUID:
        """Billing's paid-activation (or zero-price) service, as the private route calls it after the workload checks."""
        customer = self.customer
        correlation = customer.correlation_id
        async with self.env.session_factory() as db:
            wallet = WalletService(db=db, redis_client=fakeredis.FakeAsyncRedis(decode_responses=True))
            if zero_price:
                result = await ZeroPriceActivationService(db, wallet).activate(
                    ZeroPriceActivationRequest(
                        tenant_id=customer.tenant_id,
                        relationship_id=customer.relationship_id,
                        activation_intent_id=activation_intent_id or customer.consent_id,
                        accepted_contract_id=customer.contract_id,
                        contract_version=1,
                        contract_acceptance_id=customer.acceptance_id,
                        commercial_outcome_reference=f"zero-price:{customer.contract_checkout_intent_id}",
                        commercial_evidence_id=self.evidence_id,
                        correlation_id=correlation,
                    )
                )
            else:
                result = await PaidActivationService(db, wallet).activate(
                    PaidActivationRequest(
                        tenant_id=customer.tenant_id,
                        relationship_id=customer.relationship_id,
                        activation_intent_id=activation_intent_id or customer.consent_id,
                        accepted_contract_id=customer.contract_id,
                        contract_version=1,
                        contract_acceptance_id=customer.acceptance_id,
                        payment_reference=self.payment["id"],
                        payment_evidence_id=self.evidence_id,
                        correlation_id=correlation,
                    )
                )
        self.subscription_id = result.subscription_id
        return result.subscription_id

    async def paid_through_to_a_bound_hire(self, **more: Any) -> None:
        """Pay, confirm in the browser, let the webhook arrive, continue the acquisition and bind the payment."""
        started = await self.start(**more)
        assert started.status_code == 200 and started.json()["outcome_kind"] == "RAZORPAY_CHECKOUT_REQUIRED", started.text
        self.pay()
        confirmed = await self.confirm()
        assert confirmed.status_code == 200 and confirmed.json()["outcome_kind"] == "CAPTURED", confirmed.text
        assert (await self.webhook()).status_code == 200
        self.continuation()
        bound = await self.bind()
        assert bound.status_code == 200, bound.text

    async def accepted_and_checked_out(self) -> httpx.Response:
        self.accept_contract()
        checkout = await self.relationship_checkout()
        assert checkout.status_code == 200, checkout.text
        return checkout


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Any:
    for name, value in {
        "DATABASE_URL": "postgresql+asyncpg://unused",
        "REDIS_URL": "redis://unused:6379/0",
        "OPS_AUTH_TOKEN": "chain-test",
        "CONSTITUTIONAL_ENGINE_ADDRESS": "unused:5002",
        "BILLING_CONTRACT_ID": "goal006-demo",
        "WAOOAW_ENVIRONMENT": "demo",
        "RAZORPAY_KEY_ID": KEY_ID,
        "RAZORPAY_KEY_SECRET": KEY_SECRET,
        "RAZORPAY_WEBHOOK_SECRET": WEBHOOK_SECRET,
        "RAZORPAY_READINESS_STATE": "READY_TEST",
        "RAZORPAY_MERCHANT_DISPLAY_NAME": "WAOOAW",
        "RAZORPAY_ENABLED_METHOD_FAMILIES": "CARD,UPI",
        "WALLET_AUTHORITY": "WALLET",
        "MAX_DISCOUNT_PCT": "100",
        **SUPPLIER,
    }.items():
        monkeypatch.setenv(name, value)
    real = _real_module("config").Settings()
    monkeypatch.setattr(payment_router, "_settings", real)
    # wallet.mirror reads the process-wide settings object, which this directory's conftest replaces with a mock.
    monkeypatch.setattr(billing_config.settings, "WALLET_AUTHORITY", "WALLET", raising=False)
    return real


@pytest.fixture
def razorpay(monkeypatch: pytest.MonkeyPatch) -> RazorpayStandIn:
    stand_in = RazorpayStandIn()
    real_client = httpx.AsyncClient

    def client(*args: Any, **kwargs: Any) -> httpx.AsyncClient:
        return real_client(transport=httpx.MockTransport(stand_in.handler), **kwargs)

    monkeypatch.setattr(razorpay_client, "httpx", SimpleNamespace(AsyncClient=client, Response=httpx.Response))
    monkeypatch.setattr(razorpay_client, "_RAZORPAY_BASE", "https://razorpay.stand-in/v1")
    return stand_in


@pytest.fixture
async def starter_on_sale(session_factory: Any, contracts_root: Path, ce: Any) -> Any:  # noqa: F811
    """The Starter package on sale at 59,900 paise, published exactly as the WC-183 chain test publishes it."""
    validator, _ = ce
    async with session_factory() as session:
        page = await PackageCatalog(session).list_for_sale(AGENT_TYPE, AGENT_VERSION, after=None, limit=100)
        if PACKAGE_CODE not in {item.package_code for item in page.items}:
            service = _service(session, contracts_root, validator)
            rate = await _publish(service, PricingKind.RATE, WHATSAPP_RATE)
            assert rate.state in (VersionState.AUTHORIZED, VersionState.EFFECTIVE)
            package = await _publish(service, PricingKind.PACKAGE, starter_live_body())
            await service.activate_for_sale(FOUNDER, package.version_id)
    async with session_factory() as session:
        page = await PackageCatalog(session).list_for_sale(AGENT_TYPE, AGENT_VERSION, after=None, limit=100)
    starter = {item.package_code: item for item in page.items}[PACKAGE_CODE]
    assert starter.price_incl_gst_paise == STARTER_PRICE_PAISE
    return starter


@pytest.fixture
async def env(
    admin_url: str,
    session_factory: Any,
    settings: Any,
    razorpay: RazorpayStandIn,
    starter_on_sale: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> Environment:
    """Billing's payment router as deployed: its own session factory is the real billing_runtime login."""
    monkeypatch.setattr(payment_router, "get_session_factory", lambda: session_factory)
    redis = fakeredis.FakeAsyncRedis(decode_responses=True)
    monkeypatch.setattr(payment_router.aioredis, "from_url", lambda *args, **kwargs: redis)
    app = FastAPI()
    app.include_router(payment_router.router)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://billing-engine")
    yield Environment(client, razorpay, admin_url, session_factory, starter_on_sale)
    await client.aclose()


async def test_a_paid_hire_goes_from_the_starter_quote_to_an_active_subscription_with_its_first_period(env: Environment) -> None:
    hire = Hire(env, env.customer())
    customer = hire.customer
    assert customer.account_id != customer.tenant_id

    await hire.paid_through_to_a_bound_hire()
    payment_id = hire.payment["id"]
    assert env.razorpay.order_requests == 1
    assert env.invoices_of(payment_id) == [(STARTER_PRICE_PAISE, str(customer.account_id))], "one GST invoice for the amount paid"
    # The payment is bound to the relationship the continuation created, and the customer was charged once.
    assert (
        env.scalar("SELECT status FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent)
        == "CAPTURED"
    )
    assert env.scalar(
        "SELECT relationship_id::text FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent
    ) == str(customer.relationship_id)

    # The contract is accepted, then the first checkout call finds the payment already taken and returns it, never an order.
    checkout = await hire.accepted_and_checked_out()
    assert checkout.json()["outcome_kind"] == "CAPTURED"
    assert checkout.json()["commercial_outcome_reference"] == payment_id
    assert env.razorpay.order_requests == 1, "binding a captured payment to the contract must not open a second order"

    subscription = await hire.activate()
    assert env.rows(
        "SELECT status, outcome_subscription_id::text FROM business.payment_intents WHERE razorpay_payment_id = %s", payment_id
    ) == [("ACTIVATED", str(subscription))]
    assert env.scalar(
        "SELECT organisation_id::text FROM business.paid_subscriptions WHERE subscription_id = %s", str(subscription)
    ) == str(customer.tenant_id), "billing files the subscription under the organisation, not under the paying account"
    # The package is pinned to the relationship and the first period is credited: the customer has what they paid for.
    assert (
        env.scalar(
            "SELECT p.agent_type || '/' || p.bundle_tier FROM business.relationship_commercial_authorities a "
            "JOIN institutional.bundle_profiles p ON p.id = a.bundle_profile_id WHERE a.tenant_id = %s AND a.relationship_id = %s",
            str(customer.tenant_id),
            str(customer.relationship_id),
        )
        == f"{AGENT_TYPE}/{PACKAGE_CODE}"
    )
    assert env.scalar("SELECT count(*) FROM business.relationship_periods WHERE tenant_id = %s", str(customer.tenant_id)) == 1
    assert (
        env.scalar(
            "SELECT sum(l.credited_paise) FROM business.wallet_accounts a JOIN business.wallet_lots l "
            "ON l.tenant_id = a.tenant_id AND l.account_id = a.account_id "
            "WHERE a.tenant_id = %s AND a.account_class = 'SUBSCRIPTION'",
            str(customer.tenant_id),
        )
        > 0
    )


async def test_a_hundred_percent_coupon_hire_charges_nothing_and_still_activates(env: Environment) -> None:
    hire = Hire(env, env.customer())
    customer = hire.customer
    before = env.scalar("SELECT uses_count FROM business.coupon_codes WHERE code = %s", FULL_DISCOUNT_COUPON)

    started = await hire.start(coupon_code=FULL_DISCOUNT_COUPON)
    assert started.status_code == 200, started.text
    assert started.json()["outcome_kind"] == "FULLY_DISCOUNTED"
    assert (started.json()["payable_inr_paise"], started.json()["discount_inr_paise"]) == (0, STARTER_PRICE_PAISE)
    assert env.razorpay.order_requests == 0, "a fully discounted hire never opens a Razorpay order"

    hire.continuation()
    bound = await hire.bind()
    assert bound.status_code == 200, bound.text
    assert env.scalar("SELECT uses_count FROM business.coupon_codes WHERE code = %s", FULL_DISCOUNT_COUPON) == before + 1
    # A second bind of the same hire does not use the coupon twice.
    assert (await hire.bind()).status_code == 200
    assert env.scalar("SELECT uses_count FROM business.coupon_codes WHERE code = %s", FULL_DISCOUNT_COUPON) == before + 1

    hire.accept_contract()
    checkout = await hire.relationship_checkout()
    assert checkout.status_code == 200, checkout.text
    assert checkout.json()["outcome_kind"] == "FULLY_DISCOUNTED"
    assert checkout.json()["payable_inr_paise"] == 0

    subscription = await hire.activate(zero_price=True)
    assert env.scalar(
        "SELECT organisation_id::text FROM business.paid_subscriptions WHERE subscription_id = %s", str(subscription)
    ) == str(customer.tenant_id)
    assert (
        env.scalar(
            "SELECT status FROM business.zero_price_commercial_outcomes WHERE relationship_id = %s", str(customer.relationship_id)
        )
        == "ACTIVATED"
    )
    assert (
        env.scalar("SELECT count(*) FROM business.payment_intents WHERE relationship_id = %s", str(customer.relationship_id)) == 0
    ), "no payment exists"
    assert (
        env.scalar("SELECT count(*) FROM business.tax_documents WHERE payer_customer_id = %s", str(customer.account_id)) == 0
    ), "no money, no invoice"
    # The customer still has what the coupon gave them: the package is pinned and the first period starts, at a fee of nothing.
    assert env.rows("SELECT fee_paid_paise FROM business.relationship_periods WHERE tenant_id = %s", str(customer.tenant_id)) == [
        (0,)
    ]
    assert (
        env.scalar(
            "SELECT count(*) FROM business.relationship_commercial_authorities WHERE tenant_id = %s", str(customer.tenant_id)
        )
        == 1
    )


async def test_the_messages_billing_exchanges_with_the_business_platform_are_the_ones_both_sides_pin(env: Environment) -> None:
    from relationship_workspace import PaidActivationBody

    hire = Hire(env, env.customer())
    await hire.paid_through_to_a_bound_hire()
    hire.accept_contract()
    checkout = await hire.relationship_checkout()

    assert set(hire.relationship_checkout_body()) == set(WIRE["relationship_checkout_request"])
    assert set(WIRE["relationship_checkout_captured_response"]) <= set(checkout.json())
    assert set(PaidActivationBody.model_fields) == set(WIRE["paid_activation_request"]) | set(
        WIRE["paid_activation_optional_request"]
    )
    assert {"status", "subscription_id"} == set(WIRE["paid_activation_response"])
    assert set(PaidActivationResult.__dataclass_fields__) == set(WIRE["paid_activation_response"])


async def test_a_declined_card_then_a_retry_on_the_same_order_pays_once_and_invoices_once(env: Environment) -> None:
    hire = Hire(env, env.customer())
    await hire.start()

    declined = hire.pay(outcome="failed")
    assert (await hire.webhook(declined, event="payment.failed")).status_code == 200
    refused = await hire.confirm(declined)
    assert refused.status_code == 409 and refused.json()["detail"]["code"] == "PAYMENT_NOT_CAPTURED"
    assert (
        env.scalar("SELECT status FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent)
        == "AWAITING_PROVIDER"
    )
    assert env.invoices_of(declined["id"]) == [], "a declined card is never invoiced"

    # The customer tries again on the same order with another card.
    retry = hire.pay()
    confirmed = await hire.confirm()
    assert confirmed.status_code == 200 and confirmed.json()["outcome_kind"] == "CAPTURED"
    assert (await hire.webhook()).status_code == 200

    assert env.razorpay.order_requests == 1, "the retry reuses the order"
    assert (
        env.scalar("SELECT razorpay_payment_id FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent)
        == retry["id"]
    )
    assert env.invoices_of(retry["id"]) == [(STARTER_PRICE_PAISE, str(hire.customer.account_id))]
    assert (
        env.scalar("SELECT count(*) FROM business.pre_hire_checkout_orders WHERE customer_id = %s", str(hire.customer.account_id))
        == 1
    )


async def test_a_confirmed_payment_is_invoiced_even_when_razorpay_never_sends_the_webhook(env: Environment) -> None:
    hire = Hire(env, env.customer())
    await hire.start()
    hire.pay()

    assert (await hire.confirm()).json()["outcome_kind"] == "CAPTURED"

    assert env.invoices_of(hire.payment["id"]) == [(STARTER_PRICE_PAISE, str(hire.customer.account_id))]
    # The webhook that does arrive later finds the invoice and issues nothing more.
    assert (await hire.webhook()).status_code == 200
    assert len(env.invoices_of(hire.payment["id"])) == 1


async def test_a_payment_for_less_than_the_price_is_never_accepted_as_the_hire(env: Environment) -> None:
    hire = Hire(env, env.customer())
    await hire.start()
    short = hire.pay(amount=100)

    refused = await hire.confirm(short)

    assert refused.status_code == 409 and refused.json()["detail"]["code"] == "PAYMENT_NOT_CAPTURED"
    assert (
        env.scalar("SELECT status FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent)
        == "AWAITING_PROVIDER"
    )
    assert (await hire.bind()).status_code == 409, "an unpaid checkout cannot be bound to a relationship"


async def test_a_double_click_on_pay_opens_one_order_and_charges_one_payment(env: Environment) -> None:
    hire = Hire(env, env.customer())

    first, second = await asyncio.gather(hire.start(), hire.start())

    assert env.razorpay.order_requests == 1, "two clicks must open exactly one Razorpay order"
    assert first.status_code == 200 and second.status_code == 200
    assert {first.json()["outcome_kind"], second.json()["outcome_kind"]} <= {"RAZORPAY_CHECKOUT_REQUIRED", "OUTCOME_UNRESOLVED"}
    settled = await hire.start()
    assert settled.json()["outcome_kind"] == "RAZORPAY_CHECKOUT_REQUIRED"
    assert settled.json()["provider_order_reference"] == hire.order_id
    assert (
        env.scalar("SELECT count(*) FROM business.pre_hire_checkout_orders WHERE customer_id = %s", str(hire.customer.account_id))
        == 1
    )

    # The same double click on the confirmation, and the webhook delivered twice at once, still settle one payment.
    hire.pay()
    confirmations = await asyncio.gather(hire.confirm(), hire.confirm())
    assert [item.json()["outcome_kind"] for item in confirmations] == ["CAPTURED", "CAPTURED"]
    deliveries = await asyncio.gather(hire.webhook(), hire.webhook())
    assert all(item.status_code == 200 for item in deliveries)
    assert env.invoices_of(hire.payment["id"]) == [(STARTER_PRICE_PAISE, str(hire.customer.account_id))]
    assert env.scalar("SELECT count(*) FROM business.razorpay_captures WHERE payment_id = %s", hire.payment["id"]) == 1


async def test_a_browser_closed_after_payment_is_completed_by_the_webhook_and_resumed_without_paying_again(
    env: Environment,
) -> None:
    hire = Hire(env, env.customer())
    await hire.start()
    hire.pay()
    # The customer closed the tab on the Razorpay page: only the webhook arrives.
    assert (await hire.webhook()).status_code == 200

    payment_id = hire.payment["id"]
    assert (
        env.scalar("SELECT status FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent)
        == "CAPTURED"
    )
    assert env.scalar("SELECT status FROM business.razorpay_captures WHERE payment_id = %s", payment_id) == "COMPLETED"
    assert env.invoices_of(payment_id) == [(STARTER_PRICE_PAISE, str(hire.customer.account_id))], (
        "the invoice does not wait for the browser"
    )

    # Back on the page the same hire resumes as paid: no second order is opened.
    resumed = await hire.start()
    assert resumed.json()["outcome_kind"] == "CAPTURED" and resumed.json()["commercial_outcome_reference"] == payment_id
    assert env.razorpay.order_requests == 1
    hire.continuation()
    assert (await hire.bind()).status_code == 200
    await hire.accepted_and_checked_out()
    await hire.activate()
    assert env.scalar("SELECT status FROM business.payment_intents WHERE razorpay_payment_id = %s", payment_id) == "ACTIVATED"


async def test_a_webhook_before_the_bind_and_again_after_activation_changes_nothing(env: Environment) -> None:
    hire = Hire(env, env.customer())
    await hire.start()
    hire.pay()
    assert (await hire.webhook()).status_code == 200, "the webhook arrives before the browser and before any relationship"
    assert (await hire.confirm()).json()["outcome_kind"] == "CAPTURED"
    hire.continuation()
    assert (await hire.bind()).status_code == 200
    await hire.accepted_and_checked_out()
    subscription = await hire.activate()
    payment_id = hire.payment["id"]

    redelivered = await hire.webhook()
    assert redelivered.json()["status"] == "replayed", "the same event again is acknowledged and not repeated"
    resent = await hire.webhook(event_id="evt_resent_by_razorpay")
    assert resent.status_code == 200, resent.text

    assert env.scalar("SELECT status FROM business.payment_intents WHERE razorpay_payment_id = %s", payment_id) == "ACTIVATED"
    assert env.scalar(
        "SELECT outcome_subscription_id::text FROM business.payment_intents WHERE razorpay_payment_id = %s", payment_id
    ) == str(subscription)
    assert env.invoices_of(payment_id) == [(STARTER_PRICE_PAISE, str(hire.customer.account_id))]
    assert (
        env.scalar("SELECT count(*) FROM business.paid_subscriptions WHERE organisation_id = %s", str(hire.customer.tenant_id))
        == 1
    )
    assert env.scalar(
        "SELECT relationship_id::text FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent
    ) == str(hire.customer.relationship_id)


async def test_retrying_each_step_of_the_same_payment_never_doubles_it(env: Environment) -> None:
    hire = Hire(env, env.customer())
    customer = hire.customer
    await hire.paid_through_to_a_bound_hire()
    payment_id = hire.payment["id"]

    assert (await hire.confirm()).json()["outcome_kind"] == "CAPTURED", "the browser confirms twice"
    assert (await hire.bind()).status_code == 200, "the web route retries the bind"
    elsewhere = await hire.bind(relationship_id=uuid4())
    assert elsewhere.status_code == 409 and elsewhere.json()["detail"]["code"] == "PRE_HIRE_RELATIONSHIP_CONFLICT"

    first = await hire.accepted_and_checked_out()
    again = await hire.relationship_checkout()
    assert again.json()["commercial_evidence_id"] == first.json()["commercial_evidence_id"]
    # The Business Platform creates a new checkout intent on every press of Confirm funding, so a reload or a second
    # press of the very same contract must repeat the bound payment, not fail (found live on Demo: 409 then 503).
    repeat = await hire.relationship_checkout(checkout_intent_id=uuid4())
    assert repeat.status_code == 200 and repeat.json()["outcome_kind"] == "CAPTURED"
    assert repeat.json()["commercial_evidence_id"] == first.json()["commercial_evidence_id"]
    assert env.scalar("SELECT count(*) FROM business.payment_intents WHERE razorpay_payment_id = %s", payment_id) == 1
    other_contract = hire.relationship_checkout_body(uuid4())
    other_contract["contract_hash"] = "f" * 64
    other_contract["contract_id"] = str(uuid4())
    refused = await env.client.post("/payments/relationship-checkout", json=other_contract)
    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "PRE_HIRE_CONTRACT_CONFLICT", "one payment cannot buy a different contract"

    subscription = await hire.activate()
    assert await hire.activate() == subscription, "the activation retried by the workflow returns the same subscription"
    with pytest.raises(HTTPException) as conflict:
        await hire.activate(activation_intent_id=uuid4())
    assert conflict.value.detail == {"code": "ACTIVATION_REPLAY_CONFLICT"}

    assert env.razorpay.order_requests == 1
    assert env.scalar("SELECT count(*) FROM business.paid_subscriptions WHERE organisation_id = %s", str(customer.tenant_id)) == 1
    assert env.scalar("SELECT count(*) FROM business.relationship_periods WHERE tenant_id = %s", str(customer.tenant_id)) == 1
    assert (
        env.scalar(
            "SELECT count(*) FROM business.wallet_lots l JOIN business.wallet_accounts a ON a.account_id = l.account_id AND a.tenant_id = l.tenant_id "
            "WHERE a.tenant_id = %s AND a.account_class = 'SUBSCRIPTION'",
            str(customer.tenant_id),
        )
        == 1
    )
    assert env.invoices_of(payment_id) == [(STARTER_PRICE_PAISE, str(customer.account_id))]


async def test_two_customers_paying_at_once_never_see_or_touch_each_other(env: Environment) -> None:
    first, second = Hire(env, env.customer()), Hire(env, env.customer())

    async def complete(hire: Hire) -> UUID:
        await hire.paid_through_to_a_bound_hire()
        await hire.accepted_and_checked_out()
        return await hire.activate()

    first_subscription, second_subscription = await asyncio.gather(complete(first), complete(second))

    for hire, subscription, other in ((first, first_subscription, second), (second, second_subscription, first)):
        customer = hire.customer
        assert env.invoices_of(hire.payment["id"]) == [(STARTER_PRICE_PAISE, str(customer.account_id))]
        assert env.scalar(
            "SELECT organisation_id::text FROM business.paid_subscriptions WHERE subscription_id = %s", str(subscription)
        ) == str(customer.tenant_id)
        assert env.scalar(
            "SELECT customer_id::text FROM business.payment_intents WHERE razorpay_payment_id = %s", hire.payment["id"]
        ) == str(customer.account_id)
        assert env.scalar("SELECT count(*) FROM business.relationship_periods WHERE tenant_id = %s", str(customer.tenant_id)) == 1
        assert (
            env.scalar("SELECT count(*) FROM business.relationship_periods WHERE tenant_id = %s", str(other.customer.tenant_id))
            == 1
        )
        # Each customer's hire is refused to the other customer, whatever they send.
        assert (await other.confirm(hire.payment, customer_id=other.customer.account_id)).status_code == 409
        stolen_bind = await other.bind(relationship_id=customer.relationship_id)
        assert stolen_bind.status_code == 409, "a customer cannot bind a payment to someone else's relationship"
        assert env.scalar(
            "SELECT relationship_id::text FROM business.pre_hire_checkout_orders WHERE checkout_intent_id = %s", hire.intent
        ) == str(customer.relationship_id)
    assert first.payment["id"] != second.payment["id"] and env.razorpay.order_requests == 2


async def test_a_payment_captured_whose_activation_fails_is_never_lost_and_activates_once_on_retry(
    env: Environment, monkeypatch: pytest.MonkeyPatch
) -> None:
    hire = Hire(env, env.customer())
    customer = hire.customer
    await hire.paid_through_to_a_bound_hire()
    await hire.accepted_and_checked_out()
    payment_id = hire.payment["id"]
    real_credit = paid_activation.credit_paid_period

    async def failing_credit(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("the wallet is unavailable")

    monkeypatch.setattr(paid_activation, "credit_paid_period", failing_credit)
    with pytest.raises(RuntimeError):
        await hire.activate()

    # Nothing half-done is left, and the payment is still recorded, invoiced and waiting for another try.
    assert (
        env.scalar("SELECT status FROM business.payment_intents WHERE razorpay_payment_id = %s", payment_id) == "FAILED_RETRYABLE"
    )
    assert env.scalar("SELECT count(*) FROM business.paid_subscriptions WHERE organisation_id = %s", str(customer.tenant_id)) == 0
    assert env.scalar("SELECT count(*) FROM business.relationship_periods WHERE tenant_id = %s", str(customer.tenant_id)) == 0
    assert env.invoices_of(payment_id) == [(STARTER_PRICE_PAISE, str(customer.account_id))]

    monkeypatch.setattr(paid_activation, "credit_paid_period", real_credit)
    subscription = await hire.activate()
    assert await hire.activate() == subscription
    assert env.scalar("SELECT status FROM business.payment_intents WHERE razorpay_payment_id = %s", payment_id) == "ACTIVATED"
    assert env.scalar("SELECT count(*) FROM business.paid_subscriptions WHERE organisation_id = %s", str(customer.tenant_id)) == 1
    assert env.scalar("SELECT count(*) FROM business.relationship_periods WHERE tenant_id = %s", str(customer.tenant_id)) == 1


async def test_a_customer_who_closed_the_browser_and_pays_again_has_the_unused_first_payment_flagged_for_refund(
    env: Environment, settings: Any
) -> None:
    first = Hire(env, env.customer())
    await first.start()
    first.pay()
    assert (await first.webhook()).status_code == 200, "the first payment was captured, then the browser closed"

    # Back on a fresh page the same customer accepts again: a new key, a new order, a new payment.
    again = replace(
        first.customer,
        intent_id=uuid4(),
        correlation_id=uuid4(),
        relationship_id=uuid4(),
        contract_id=uuid4(),
        acceptance_id=uuid4(),
        consent_id=uuid4(),
        contract_checkout_intent_id=uuid4(),
        contract_hash=hashlib.sha256(uuid4().bytes).hexdigest(),
    )
    second = Hire(env, again)
    await second.paid_through_to_a_bound_hire()
    await second.accepted_and_checked_out()
    await second.activate()

    async def complete(payment: dict[str, Any]) -> dict[str, Any]:
        return await payment_router.complete_captured_payment(payment, "", razorpay_client.RazorpayClient(settings=settings))

    later = datetime.now(timezone.utc) + timedelta(hours=25)
    await reconcile_captures(env.session_factory, None, settings=settings, completer=complete, now=lambda: later)

    # Both payments are recorded and invoiced; the one that bought no hire is marked so the Founder refunds it.
    assert env.scalar("SELECT status FROM business.razorpay_captures WHERE payment_id = %s", first.payment["id"]) == "REFUND_DUE"
    assert env.scalar("SELECT status FROM business.razorpay_captures WHERE payment_id = %s", second.payment["id"]) == "COMPLETED"
    assert env.invoices_of(first.payment["id"]) == [(STARTER_PRICE_PAISE, str(first.customer.account_id))]
    assert (
        env.scalar("SELECT count(*) FROM business.paid_subscriptions WHERE organisation_id = %s", str(first.customer.tenant_id))
        == 1
    )


async def test_a_captured_payment_that_never_activates_is_marked_for_refund_and_an_activated_one_is_not(
    env: Environment, settings: Any
) -> None:
    stuck, active = Hire(env, env.customer()), Hire(env, env.customer())
    for hire in (stuck, active):
        await hire.paid_through_to_a_bound_hire()
        await hire.accepted_and_checked_out()
    await active.activate()

    async def complete(payment: dict[str, Any]) -> dict[str, Any]:
        return await payment_router.complete_captured_payment(payment, "", razorpay_client.RazorpayClient(settings=settings))

    later = datetime.now(timezone.utc) + timedelta(hours=25)
    await reconcile_captures(env.session_factory, None, settings=settings, completer=complete, now=lambda: later)

    assert env.scalar("SELECT status FROM business.razorpay_captures WHERE payment_id = %s", stuck.payment["id"]) == "REFUND_DUE"
    assert env.scalar("SELECT status FROM business.razorpay_captures WHERE payment_id = %s", active.payment["id"]) == "COMPLETED"


async def test_a_paid_hire_with_a_versioned_coupon_records_what_was_paid_and_the_redemption(
    env: Environment,
    session_factory: Any,
    contracts_root: Path,
    ce: Any,  # noqa: F811
) -> None:
    # Found live on Demo: a Hire paid at half price (DEMO50) still opened its first period at the full price, because the
    # coupon was looked up through the wrong checkout id and never redeemed. Refunds and the Billing page read that fee.
    validator, _ = ce
    expires = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    async with session_factory() as session:
        coupon = await _publish(
            _service(session, contracts_root, validator),
            PricingKind.COUPON,
            {
                "code": "HALF50",
                "agentType": AGENT_TYPE,
                "agentVersion": AGENT_VERSION,
                "percentOff": 50,
                "capPaise": 500000,
                "expiresAt": expires,
                "reason": "Demo testing",
                "maxRedemptions": 15,
            },
        )
    assert coupon.state in (VersionState.AUTHORIZED, VersionState.EFFECTIVE)

    hire = Hire(env, env.customer())
    await hire.paid_through_to_a_bound_hire(coupon_code="HALF50")
    await hire.accepted_and_checked_out()
    await hire.activate()

    paid = int(hire.payment["amount"])
    assert paid == STARTER_PRICE_PAISE // 2
    tenant = str(hire.customer.tenant_id)
    assert env.rows("SELECT fee_paid_paise FROM business.relationship_periods WHERE tenant_id = %s", tenant) == [(paid,)]
    assert env.scalar("SELECT count(*) FROM business.coupon_version_redemptions WHERE tenant_id = %s", tenant) == 1

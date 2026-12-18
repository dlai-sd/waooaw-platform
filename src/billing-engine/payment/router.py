# Implements: architecture/reference/api-specs/business-platform.openapi.yaml §RelationshipCheckoutOutcome
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-10
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-07
# Implements: work-contracts/WC-176-customer-journeys-registration-trial-hire-and-pages.md WC176-R015
# Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.10 (WC220-R065)
# Constitutional basis: C-059, C-088, C-090
"""Payment FastAPI router — onboarding order + Razorpay webhook endpoint."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, UUID, uuid5

import redis.asyncio as aioredis
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_session_factory
from config import Settings
from invoicing.hooks import issue_invoice_safely, payer_of
from markup.package_engine import SqlPackageReferenceData
from payment.lifecycle import BillingAdjustments, LifecycleError, LifecycleService
from payment.models import (
    CheckoutOutcomeKind,
    OnboardingOrderRequest,
    PaymentCapturedEvent,
    PaymentEnvironment,
    RelationshipCheckoutRequest,
    RelationshipCheckoutResult,
)
from payment.commercial_outcomes import ZeroPriceCommercialOutcomeStore
from payment.confirmation_mode import (
    MODE_PROVIDER,
    MODE_SIMULATED,
    ConfirmationRefused,
    record_simulated_confirmation,
    require_simulation_allowed,
)
from payment.capture_records import (
    SOURCE_WEBHOOK,
    CaptureLedger,
    capture_options,
    event_id_of,
    notes_of,
    provider_event_time_of,
)
from payment.onboarding import OnboardingService
from payment.razorpay_client import RazorpayClient
from payment.renewals import start_grace_once
from payment.webhook import WebhookHandler
from promotions.coupon_versions import CouponError
from promotions.service import PromotionsService
from wallet import mirror
from wallet.service import WalletService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/payments", tags=["payments"])
_HANDLED_WEBHOOK_EVENTS = frozenset({"payment.captured", "payment.failed", "refund.processed"})

_settings = Settings()


class OnboardingOrderBody(BaseModel):
    tenant_id: UUID | None = None
    customer_id: UUID
    agent_type: str
    bundle_tier: str
    subscription_amount_paise: int = Field(gt=0)
    wallet_seed_paise: int = Field(ge=0)
    coupon_code: str = ""
    relationship_id: UUID | None = None
    contract_id: UUID | None = None
    contract_version: int | None = Field(default=None, gt=0)
    contract_hash: str = Field(default="", pattern=r"^[0-9a-f]{64}$|^$")
    contract_acceptance_id: UUID | None = None
    payment_consent_evidence_id: UUID | None = None

    @model_validator(mode="after")
    def require_complete_contract_link(self) -> OnboardingOrderBody:
        if self.relationship_id is not None and self.coupon_code:
            raise ValueError("relationship onboarding orders cannot use payment bypass coupons")
        contract_link = (
            self.tenant_id,
            self.relationship_id,
            self.contract_id,
            self.contract_version,
            self.contract_hash or None,
            self.contract_acceptance_id,
            self.payment_consent_evidence_id,
        )
        if any(value is not None for value in contract_link) and any(value is None for value in contract_link):
            raise ValueError("relationship onboarding orders require the complete contract link")
        return self


class PaymentCaptureBody(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    customer_id: UUID
    agent_type: str
    bundle_tier: str
    is_bypass: bool = False


class HireCommercialPreviewBody(BaseModel):
    professional_type: str = Field(min_length=1, max_length=64)
    professional_version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    gross_amount_inr_paise: int = Field(gt=0)
    gst_amount_inr_paise: int = Field(ge=0)
    cadence: str = Field(min_length=1, max_length=32)
    coupon_code: str | None = Field(default=None, max_length=64)


class HireCommercialPreview(BaseModel):
    outcome_kind: str
    professional_type: str
    list_price_inr_paise: int
    discount_inr_paise: int
    tax_inr_paise: int
    payable_inr_paise: int
    currency: str = "INR"
    cadence: str
    coupon_code: str | None = None
    coupon_version_id: UUID | None = Field(default=None, exclude=True)
    provider: str = "RAZORPAY"
    payment_method_required: bool
    payments_enabled: bool
    renewal_consequence: str


class RelationshipCheckoutBody(BaseModel):
    checkout_intent_id: UUID
    tenant_id: UUID
    customer_id: UUID
    relationship_id: UUID
    contract_id: UUID
    contract_version: int = Field(gt=0)
    contract_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    contract_acceptance_id: UUID
    payment_consent_evidence_id: UUID
    agent_type: str = Field(min_length=1)
    bundle_tier: str = Field(min_length=1)
    gross_amount_inr_paise: int = Field(gt=0)
    gst_amount_inr_paise: int = Field(ge=0)
    quote_version: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1, max_length=200)


class RelationshipCheckoutReconcileBody(BaseModel):
    tenant_id: UUID
    relationship_id: UUID
    contract_id: UUID
    contract_version: int = Field(gt=0)
    contract_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    contract_acceptance_id: UUID
    payment_consent_evidence_id: UUID


class RazorpayCheckoutConfirmationBody(BaseModel):
    razorpay_order_id: str = Field(min_length=1, max_length=128)
    razorpay_payment_id: str = Field(min_length=1, max_length=128)
    razorpay_signature: str = Field(min_length=1, max_length=256)


class PreHireCheckoutBody(HireCommercialPreviewBody):
    checkout_intent_id: UUID
    correlation_id: UUID
    customer_id: UUID
    disclosure_revision: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    terms_version: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class PreHireCheckoutConfirmationBody(RazorpayCheckoutConfirmationBody):
    checkout_intent_id: UUID
    customer_id: UUID


class PreHireCheckoutBindingBody(BaseModel):
    checkout_intent_id: UUID
    customer_id: UUID
    relationship_id: UUID


class PreHireCheckoutCancellationBody(BaseModel):
    checkout_intent_id: UUID
    customer_id: UUID


class PreHireCheckoutOutcome(BaseModel):
    outcome_kind: str
    checkout_intent_id: UUID
    provider_order_reference: str | None = None
    public_checkout_key: str | None = None
    amount_inr_paise: int
    currency: str = "INR"
    merchant_display_name: str | None = None
    enabled_method_families: list[str] | None = None
    expires_at: datetime | None = None
    list_price_inr_paise: int
    discount_inr_paise: int
    tax_inr_paise: int
    payable_inr_paise: int
    coupon_code: str | None = None
    commercial_outcome_reference: str | None = None
    commercial_evidence_id: UUID | None = None
    customer_safe_next_action: str | None = None


@router.post("/hire-preview", response_model=HireCommercialPreview)
async def create_hire_commercial_preview(body: HireCommercialPreviewBody) -> HireCommercialPreview:
    """Return server-owned commercial truth before a Hire relationship is created."""
    if body.gst_amount_inr_paise > body.gross_amount_inr_paise:
        raise HTTPException(status_code=422, detail={"code": "INVALID_COMMERCIAL_PREVIEW"})
    coupon_code = body.coupon_code.strip().upper() if body.coupon_code else None
    discount_pct = 0
    versioned_discount: int | None = None
    coupon_version_id: UUID | None = None
    if coupon_code:
        redis_client = aioredis.from_url(_settings.REDIS_URL, decode_responses=False)
        try:
            promotions = PromotionsService(
                session_factory=get_session_factory(),
                redis_client=redis_client,
                settings=_settings,
            )
            try:
                quote = await promotions.quote_versioned_coupon(
                    code=coupon_code,
                    agent_type=body.professional_type,
                    agent_version=body.professional_version,
                    price_incl_gst_paise=body.gross_amount_inr_paise,
                    event="HIRE",
                )
                versioned_discount, coupon_version_id = quote.discount_paise, quote.version_id
            except CouponError as refusal:
                if refusal.code != "COUPON_NOT_FOUND":
                    raise HTTPException(status_code=refusal.status_code, detail={"code": refusal.code}) from None
            if versioned_discount is None:
                validation = await promotions.validate_commercial_preview_coupon(
                    coupon_code,
                    body.professional_type,
                    body.professional_version,
                )
        finally:
            await redis_client.aclose()
        if versioned_discount is None:
            if not validation.valid:
                raise HTTPException(status_code=422, detail={"code": validation.error_code or "COUPON_INVALID"})
            discount_pct = validation.discount_pct
    discount = versioned_discount if versioned_discount is not None else body.gross_amount_inr_paise * discount_pct // 100
    fully_discounted = discount == body.gross_amount_inr_paise
    expected_readiness = "READY_LIVE" if _settings.WAOOAW_ENVIRONMENT == PaymentEnvironment.PRODUCTION.value else "READY_TEST"
    configured_values = (
        _settings.RAZORPAY_KEY_ID,
        _settings.RAZORPAY_KEY_SECRET,
        _settings.RAZORPAY_MERCHANT_DISPLAY_NAME,
        _settings.RAZORPAY_ENABLED_METHOD_FAMILIES,
    )
    payments_enabled = (
        all(isinstance(value, str) and bool(value.strip()) for value in configured_values)
        and _settings.RAZORPAY_READINESS_STATE == expected_readiness
    )
    return HireCommercialPreview(
        outcome_kind="FULLY_DISCOUNTED" if fully_discounted else "PAYMENT_REQUIRED_AFTER_CONTRACT",
        professional_type=body.professional_type,
        list_price_inr_paise=body.gross_amount_inr_paise,
        discount_inr_paise=discount,
        tax_inr_paise=body.gst_amount_inr_paise,
        payable_inr_paise=body.gross_amount_inr_paise - discount,
        cadence=body.cadence,
        coupon_code=coupon_code,
        coupon_version_id=coupon_version_id,
        payment_method_required=not fully_discounted,
        payments_enabled=payments_enabled,
        renewal_consequence=_settings.DEMO_RENEWAL_CONSEQUENCE,
    )


def _pre_hire_outcome(row: object) -> PreHireCheckoutOutcome:
    status = str(row.status)
    expires_at = None
    if status == "AWAITING_PROVIDER":
        created_at = _utc_datetime(row.created_at)
        if created_at is None:
            raise RuntimeError("Persisted pre-Hire checkout has no creation timestamp.")
        expires_at = created_at + timedelta(seconds=_settings.RAZORPAY_CHECKOUT_TTL_SECONDS)
    return PreHireCheckoutOutcome(
        outcome_kind={
            "AWAITING_PROVIDER": "RAZORPAY_CHECKOUT_REQUIRED",
            "CAPTURED": "CAPTURED",
            "FULLY_DISCOUNTED": "FULLY_DISCOUNTED",
            "CANCELLED": "CANCELLED",
        }.get(status, "OUTCOME_UNRESOLVED"),
        checkout_intent_id=UUID(str(row.checkout_intent_id)),
        provider_order_reference=row.razorpay_order_id,
        public_checkout_key=_settings.RAZORPAY_KEY_ID if status == "AWAITING_PROVIDER" else None,
        amount_inr_paise=row.payable_inr_paise,
        merchant_display_name=(_settings.RAZORPAY_MERCHANT_DISPLAY_NAME if status == "AWAITING_PROVIDER" else None),
        enabled_method_families=(list(_settings.razorpay_enabled_method_families) if status == "AWAITING_PROVIDER" else None),
        expires_at=expires_at,
        list_price_inr_paise=row.list_price_inr_paise,
        discount_inr_paise=row.discount_inr_paise,
        tax_inr_paise=row.tax_inr_paise,
        payable_inr_paise=row.payable_inr_paise,
        coupon_code=row.coupon_code,
        commercial_outcome_reference=(
            row.razorpay_payment_id
            if status == "CAPTURED"
            else f"zero-price:{row.checkout_intent_id}"
            if status == "FULLY_DISCOUNTED"
            else None
        ),
        commercial_evidence_id=(UUID(str(row.commercial_evidence_id)) if row.commercial_evidence_id else None),
        customer_safe_next_action=(
            "Wait while the existing checkout is reconciled."
            if status in {"CREATING", "UNRESOLVED"}
            else "Checkout cancelled. Any reserved coupon capacity was released."
            if status == "CANCELLED"
            else None
        ),
    )


def _validate_pre_hire_replay(row: object, body: PreHireCheckoutBody) -> None:
    expected = (
        str(body.customer_id),
        str(body.correlation_id),
        body.professional_type,
        body.professional_version,
        body.disclosure_revision,
        body.terms_version,
        body.cadence,
        body.gross_amount_inr_paise,
        body.gst_amount_inr_paise,
        body.coupon_code.strip().upper() if body.coupon_code else None,
    )
    actual = (
        str(row.customer_id),
        str(row.correlation_id),
        row.professional_type,
        row.professional_version,
        row.disclosure_revision,
        row.terms_version,
        row.cadence,
        row.list_price_inr_paise,
        row.tax_inr_paise,
        row.coupon_code,
    )
    if actual != expected:
        raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CHECKOUT_CONFLICT"})


def _uuid_bind(db: AsyncSession, value: UUID) -> UUID | str:
    return value if db.bind is not None and db.bind.dialect.name == "postgresql" else str(value)


def _simulated_mode() -> bool:
    """True only when the setting says exactly SIMULATED, so an unset or mocked setting keeps the delivered provider behaviour."""
    return getattr(_settings, "PAYMENT_CONFIRMATION_MODE", MODE_PROVIDER) == MODE_SIMULATED


def _require_simulation() -> None:
    try:
        require_simulation_allowed(_settings.WAOOAW_ENVIRONMENT)
    except ConfirmationRefused as refusal:
        raise HTTPException(status_code=403, detail={"code": refusal.code}) from None


async def _simulated_relationship_checkout(db: AsyncSession, body: RelationshipCheckoutBody) -> RelationshipCheckoutResult:
    """WC-220 R065: a captured outcome from a labelled simulated confirmation. No provider order is made and no money moves; the
    payment record, evidence and activation that follow are the same as for a provider capture."""
    _require_simulation()
    confirmation = await record_simulated_confirmation(
        db,
        checkout_intent_id=body.checkout_intent_id,
        amount_paise=body.gross_amount_inr_paise,
        environment=_settings.WAOOAW_ENVIRONMENT,
    )
    evidence_id = uuid5(NAMESPACE_URL, f"waooaw:payment:{confirmation.payment_reference}")
    await db.execute(
        text(
            "INSERT INTO payment_intents "
            "(razorpay_order_id, razorpay_payment_id, customer_id, status, relationship_id, "
            "tenant_id, accepted_contract_id, contract_version, contract_hash, "
            "contract_acceptance_id, payment_consent_evidence_id, payment_evidence_id, "
            "checkout_intent_id, agent_type, bundle_tier) VALUES "
            "(:order_id, :payment_id, :customer_id, 'CAPTURED', :relationship_id, :tenant_id, "
            ":contract_id, :contract_version, :contract_hash, :acceptance_id, :consent_id, "
            ":evidence_id, :checkout_intent_id, :agent_type, :bundle_tier) "
            "ON CONFLICT (razorpay_payment_id) DO NOTHING"
        ).bindparams(
            order_id=confirmation.order_reference,
            payment_id=confirmation.payment_reference,
            customer_id=_uuid_bind(db, body.customer_id),
            relationship_id=_uuid_bind(db, body.relationship_id),
            tenant_id=_uuid_bind(db, body.tenant_id),
            contract_id=_uuid_bind(db, body.contract_id),
            contract_version=body.contract_version,
            contract_hash=body.contract_hash,
            acceptance_id=_uuid_bind(db, body.contract_acceptance_id),
            consent_id=_uuid_bind(db, body.payment_consent_evidence_id),
            evidence_id=_uuid_bind(db, evidence_id),
            checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
            agent_type=body.agent_type,
            bundle_tier=body.bundle_tier,
        )
    )
    await db.commit()
    return RelationshipCheckoutResult(
        outcome_kind=CheckoutOutcomeKind.CAPTURED,
        checkout_intent_id=body.checkout_intent_id,
        relationship_id=body.relationship_id,
        contract_version=body.contract_version,
        produced_at=datetime.now(timezone.utc),
        commercial_outcome_reference=confirmation.payment_reference,
        commercial_evidence_id=evidence_id,
        evidence_state="COMMITTED",
    )


def _utc_datetime(value: object) -> datetime | None:
    if value is None:
        return None
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


async def _reserve_checkout_coupon(
    db: AsyncSession,
    body: PreHireCheckoutBody,
    preview: HireCommercialPreview,
) -> None:
    if preview.coupon_code is None or preview.coupon_version_id is not None:
        # A versioned coupon is capacity-checked when it is redeemed at activation (C5-07).
        return
    now = datetime.now(tz=timezone.utc)
    expires_at = now + timedelta(seconds=_settings.RAZORPAY_CHECKOUT_TTL_SECONDS)
    coupon_query = text(
        "SELECT coupon_id, max_uses, uses_count FROM coupon_codes "
        "WHERE code = :coupon_code AND active = TRUE "
        "AND (agent_type IS NULL OR agent_type = :professional_type) "
        "AND (agent_version IS NULL OR agent_version = :professional_version) "
        "AND valid_from <= :now AND (valid_until IS NULL OR valid_until > :now)"
    )
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        coupon_query = text(
            "SELECT coupon_id, max_uses, uses_count FROM coupon_codes "
            "WHERE code = :coupon_code AND active = TRUE "
            "AND (agent_type IS NULL OR agent_type = :professional_type) "
            "AND (agent_version IS NULL OR agent_version = :professional_version) "
            "AND valid_from <= :now AND (valid_until IS NULL OR valid_until > :now) "
            "FOR UPDATE"
        )
    coupon = (
        await db.execute(
            coupon_query.bindparams(
                coupon_code=preview.coupon_code,
                professional_type=body.professional_type,
                professional_version=body.professional_version,
                now=now,
            )
        )
    ).fetchone()
    if coupon is None:
        raise HTTPException(status_code=409, detail={"code": "COUPON_RESERVATION_UNAVAILABLE"})
    await db.execute(
        text(
            "UPDATE coupon_reservations SET status = 'EXPIRED' "
            "WHERE coupon_id = :coupon_id AND status = 'RESERVED' AND expires_at <= :now"
        ).bindparams(coupon_id=coupon.coupon_id, now=now)
    )
    existing = (
        await db.execute(
            text("SELECT status FROM coupon_reservations WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
            )
        )
    ).fetchone()
    if existing is not None:
        if existing.status == "RESERVED":
            return
        raise HTTPException(status_code=409, detail={"code": "COUPON_RESERVATION_UNAVAILABLE"})
    active_reservations = (
        await db.execute(
            text(
                "SELECT COUNT(*) FROM coupon_reservations "
                "WHERE coupon_id = :coupon_id AND status = 'RESERVED' AND expires_at > :now"
            ).bindparams(coupon_id=coupon.coupon_id, now=now)
        )
    ).scalar_one()
    if coupon.max_uses is not None and coupon.uses_count + active_reservations >= coupon.max_uses:
        raise HTTPException(status_code=409, detail={"code": "COUPON_RESERVATION_UNAVAILABLE"})
    inserted = await db.execute(
        text(
            "INSERT INTO coupon_reservations "
            "(reservation_id, checkout_intent_id, coupon_id, customer_id, professional_type, "
            "professional_version, status, reserved_at, expires_at) "
            "VALUES (:reservation_id, :checkout_intent_id, :coupon_id, :customer_id, "
            ":professional_type, :professional_version, 'RESERVED', :now, :expires_at) "
            "ON CONFLICT (checkout_intent_id) DO NOTHING"
        ).bindparams(
            reservation_id=_uuid_bind(db, uuid5(NAMESPACE_URL, f"waooaw:coupon:{body.checkout_intent_id}")),
            checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
            coupon_id=coupon.coupon_id,
            customer_id=_uuid_bind(db, body.customer_id),
            professional_type=body.professional_type,
            professional_version=body.professional_version,
            now=now,
            expires_at=expires_at,
        )
    )
    if inserted.rowcount == 1:
        return
    existing = (
        await db.execute(
            text("SELECT status FROM coupon_reservations WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
            )
        )
    ).fetchone()
    if existing is None or existing.status != "RESERVED":
        raise HTTPException(status_code=409, detail={"code": "COUPON_RESERVATION_UNAVAILABLE"})


async def _consume_checkout_coupon(db: AsyncSession, checkout_intent_id: UUID) -> None:
    reservation = (
        await db.execute(
            text(
                "SELECT coupon_id, status, expires_at FROM coupon_reservations WHERE checkout_intent_id = :checkout_intent_id"
            ).bindparams(checkout_intent_id=_uuid_bind(db, checkout_intent_id))
        )
    ).fetchone()
    if reservation is None or reservation.status == "CONSUMED":
        return
    expires_at = _utc_datetime(reservation.expires_at)
    if reservation.status != "RESERVED" or expires_at is None or expires_at <= datetime.now(tz=timezone.utc):
        raise HTTPException(status_code=409, detail={"code": "COUPON_RESERVATION_EXPIRED"})
    consumed = await db.execute(
        text(
            "UPDATE coupon_reservations SET status = 'CONSUMED', consumed_at = CURRENT_TIMESTAMP "
            "WHERE checkout_intent_id = :checkout_intent_id AND status = 'RESERVED'"
        ).bindparams(checkout_intent_id=_uuid_bind(db, checkout_intent_id))
    )
    if consumed.rowcount != 1:
        raise HTTPException(status_code=409, detail={"code": "COUPON_RESERVATION_CONFLICT"})
    await db.execute(
        text("UPDATE coupon_codes SET uses_count = uses_count + 1 WHERE coupon_id = :coupon_id").bindparams(
            coupon_id=reservation.coupon_id
        )
    )


@router.post("/hire-checkout", response_model=PreHireCheckoutOutcome)
async def create_pre_hire_checkout(body: PreHireCheckoutBody) -> PreHireCheckoutOutcome:
    """Create one customer-bound Razorpay order before Hire setup begins (a labelled simulated confirmation where the mode says so)."""
    simulated = _simulated_mode()
    if simulated:
        _require_simulation()
    session_factory = get_session_factory()
    async with session_factory() as db:
        existing = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).fetchone()
        if existing is not None:
            _validate_pre_hire_replay(existing, body)
            return _pre_hire_outcome(existing)

    preview = await create_hire_commercial_preview(
        HireCommercialPreviewBody(
            professional_type=body.professional_type,
            professional_version=body.professional_version,
            gross_amount_inr_paise=body.gross_amount_inr_paise,
            gst_amount_inr_paise=body.gst_amount_inr_paise,
            cadence=body.cadence,
            coupon_code=body.coupon_code,
        )
    )
    if preview.payable_inr_paise > 0 and not preview.payments_enabled and not simulated:
        return PreHireCheckoutOutcome(
            outcome_kind="PROVIDER_CONFIGURATION_PENDING",
            checkout_intent_id=body.checkout_intent_id,
            amount_inr_paise=preview.payable_inr_paise,
            list_price_inr_paise=preview.list_price_inr_paise,
            discount_inr_paise=preview.discount_inr_paise,
            tax_inr_paise=preview.tax_inr_paise,
            payable_inr_paise=preview.payable_inr_paise,
            coupon_code=preview.coupon_code,
            customer_safe_next_action="Razorpay Checkout is not configured for this environment.",
        )

    async with session_factory() as db:
        existing = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).fetchone()
        if existing is not None:
            _validate_pre_hire_replay(existing, body)
            return _pre_hire_outcome(existing)

        evidence_id = uuid5(NAMESPACE_URL, f"waooaw:pre-hire:{body.checkout_intent_id}")
        status = "FULLY_DISCOUNTED" if preview.payable_inr_paise == 0 else "CREATING"
        await _reserve_checkout_coupon(db, body, preview)
        inserted = await db.execute(
            text(
                "INSERT INTO pre_hire_checkout_orders "
                "(checkout_intent_id, customer_id, professional_type, professional_version, "
                "correlation_id, disclosure_revision, terms_version, cadence, list_price_inr_paise, "
                "discount_inr_paise, tax_inr_paise, payable_inr_paise, coupon_code, "
                "commercial_evidence_id, status) VALUES "
                "(:checkout_intent_id, :customer_id, :professional_type, :professional_version, "
                ":correlation_id, :disclosure_revision, :terms_version, :cadence, :list_price, :discount, :tax, "
                ":payable, :coupon_code, :evidence_id, :status) "
                "ON CONFLICT (checkout_intent_id) DO NOTHING"
            ).bindparams(
                checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
                customer_id=_uuid_bind(db, body.customer_id),
                professional_type=body.professional_type,
                professional_version=body.professional_version,
                correlation_id=_uuid_bind(db, body.correlation_id),
                disclosure_revision=body.disclosure_revision,
                terms_version=body.terms_version,
                cadence=body.cadence,
                list_price=preview.list_price_inr_paise,
                discount=preview.discount_inr_paise,
                tax=preview.tax_inr_paise,
                payable=preview.payable_inr_paise,
                coupon_code=preview.coupon_code,
                evidence_id=_uuid_bind(db, evidence_id),
                status=status,
            )
        )
        if inserted.rowcount != 1:
            raced = (
                await db.execute(
                    text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                        checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                    )
                )
            ).one()
            _validate_pre_hire_replay(raced, body)
            return _pre_hire_outcome(raced)
        await db.commit()
        if status == "CREATING" and simulated:
            # WC-220 R065: the workflow runs with a labelled simulated confirmation; no provider is called and no money moves.
            confirmation = await record_simulated_confirmation(
                db,
                checkout_intent_id=body.checkout_intent_id,
                amount_paise=preview.payable_inr_paise,
                environment=_settings.WAOOAW_ENVIRONMENT,
            )
            await db.execute(
                text(
                    "UPDATE pre_hire_checkout_orders SET razorpay_order_id = :order_id, razorpay_payment_id = :payment_id, "
                    "status = 'CAPTURED', updated_at = CURRENT_TIMESTAMP "
                    "WHERE checkout_intent_id = :checkout_intent_id AND status = 'CREATING'"
                ).bindparams(
                    order_id=confirmation.order_reference,
                    payment_id=confirmation.payment_reference,
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
                )
            )
            await db.commit()
        elif status == "CREATING":
            try:
                order = await RazorpayClient(settings=_settings).create_order(
                    amount_paise=preview.payable_inr_paise,
                    notes={
                        "checkout_kind": "PRE_HIRE",
                        "checkout_intent_id": str(body.checkout_intent_id),
                        "customer_id": str(body.customer_id),
                        "agent_type": body.professional_type,
                        "professional_version": body.professional_version,
                    },
                )
                await db.execute(
                    text(
                        "UPDATE pre_hire_checkout_orders SET razorpay_order_id = :order_id, "
                        "status = 'AWAITING_PROVIDER', updated_at = CURRENT_TIMESTAMP "
                        "WHERE checkout_intent_id = :checkout_intent_id AND status = 'CREATING'"
                    ).bindparams(
                        order_id=str(order["id"]),
                        checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
                    )
                )
                await db.commit()
            except Exception:
                await db.rollback()
                await db.execute(
                    text(
                        "UPDATE coupon_reservations SET status = 'RELEASED', "
                        "released_at = CURRENT_TIMESTAMP WHERE checkout_intent_id = :checkout_intent_id "
                        "AND status = 'RESERVED'"
                    ).bindparams(checkout_intent_id=_uuid_bind(db, body.checkout_intent_id))
                )
                await db.execute(
                    text(
                        "UPDATE pre_hire_checkout_orders SET status = 'UNRESOLVED', "
                        "updated_at = CURRENT_TIMESTAMP WHERE checkout_intent_id = :checkout_intent_id"
                    ).bindparams(checkout_intent_id=_uuid_bind(db, body.checkout_intent_id))
                )
                await db.commit()
                raise HTTPException(status_code=503, detail={"code": "RAZORPAY_ORDER_UNRESOLVED"}) from None
        stored = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).one()
        return _pre_hire_outcome(stored)


@router.post("/hire-checkout/confirm", response_model=PreHireCheckoutOutcome)
async def confirm_pre_hire_checkout(
    body: PreHireCheckoutConfirmationBody,
) -> PreHireCheckoutOutcome:
    """Verify and retain Razorpay's signed browser result without activating an unconfigured agent."""
    session_factory = get_session_factory()
    async with session_factory() as db:
        row = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail={"code": "PRE_HIRE_CHECKOUT_NOT_FOUND"})
        if str(row.customer_id) != str(body.customer_id) or row.razorpay_order_id != body.razorpay_order_id:
            raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CHECKOUT_MISMATCH"})
        if row.status == "CAPTURED":
            if row.razorpay_payment_id != body.razorpay_payment_id:
                raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_PAYMENT_CONFLICT"})
            return _pre_hire_outcome(row)
        if row.status != "AWAITING_PROVIDER":
            raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CHECKOUT_NOT_CONFIRMABLE"})
        razorpay = RazorpayClient(settings=_settings)
        if not razorpay.verify_payment_signature(
            order_id=body.razorpay_order_id,
            payment_id=body.razorpay_payment_id,
            signature=body.razorpay_signature,
        ):
            raise HTTPException(status_code=400, detail={"code": "INVALID_SIGNATURE"})
        try:
            provider_payment = await razorpay.fetch_payment(body.razorpay_payment_id)
        except Exception:
            raise HTTPException(status_code=503, detail={"code": "PAYMENT_STATUS_UNRESOLVED"}) from None
        if (
            provider_payment.get("id") != body.razorpay_payment_id
            or provider_payment.get("order_id") != body.razorpay_order_id
            or provider_payment.get("status") != "captured"
            or provider_payment.get("currency") != "INR"
            or provider_payment.get("amount") != row.payable_inr_paise
        ):
            raise HTTPException(status_code=409, detail={"code": "PAYMENT_NOT_CAPTURED"})
        await db.execute(
            text(
                "UPDATE pre_hire_checkout_orders SET razorpay_payment_id = :payment_id, "
                "status = 'CAPTURED', updated_at = CURRENT_TIMESTAMP "
                "WHERE checkout_intent_id = :checkout_intent_id AND status = 'AWAITING_PROVIDER'"
            ).bindparams(
                payment_id=body.razorpay_payment_id,
                checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
            )
        )
        await db.commit()
        await issue_invoice_safely(
            db, _settings, payment_reference=body.razorpay_payment_id, amount_paise=_amount_of(provider_payment),
            payer_customer_id=UUID(str(row.customer_id)),
        )
        stored = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).one()
        return _pre_hire_outcome(stored)


@router.post("/hire-checkout/bind", response_model=PreHireCheckoutOutcome)
async def bind_pre_hire_checkout(
    body: PreHireCheckoutBindingBody,
) -> PreHireCheckoutOutcome:
    """Bind one captured or zero-price outcome to the relationship created after payment."""
    session_factory = get_session_factory()
    async with session_factory() as db:
        row = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail={"code": "PRE_HIRE_CHECKOUT_NOT_FOUND"})
        if str(row.customer_id) != str(body.customer_id) or row.status not in {"CAPTURED", "FULLY_DISCOUNTED"}:
            raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CHECKOUT_NOT_BINDABLE"})
        if row.relationship_id is not None and str(row.relationship_id) != str(body.relationship_id):
            raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_RELATIONSHIP_CONFLICT"})
        if row.coupon_code is not None:
            await _consume_checkout_coupon(db, body.checkout_intent_id)
        await db.execute(
            text(
                "UPDATE pre_hire_checkout_orders SET relationship_id = :relationship_id, "
                "updated_at = CURRENT_TIMESTAMP WHERE checkout_intent_id = :checkout_intent_id"
            ).bindparams(
                relationship_id=_uuid_bind(db, body.relationship_id),
                checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
            )
        )
        await db.commit()
        stored = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).one()
        return _pre_hire_outcome(stored)


@router.post("/hire-checkout/cancel", response_model=PreHireCheckoutOutcome)
async def cancel_pre_hire_checkout(
    body: PreHireCheckoutCancellationBody,
) -> PreHireCheckoutOutcome:
    """Cancel an unpaid checkout and release its coupon reservation."""
    session_factory = get_session_factory()
    async with session_factory() as db:
        row = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail={"code": "PRE_HIRE_CHECKOUT_NOT_FOUND"})
        if str(row.customer_id) != str(body.customer_id):
            raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CHECKOUT_MISMATCH"})
        if row.status in {"CAPTURED", "FULLY_DISCOUNTED"}:
            raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CHECKOUT_NOT_CANCELLABLE"})
        if row.status != "CANCELLED":
            await db.execute(
                text(
                    "UPDATE pre_hire_checkout_orders SET status = 'CANCELLED', "
                    "updated_at = CURRENT_TIMESTAMP WHERE checkout_intent_id = :checkout_intent_id"
                ).bindparams(checkout_intent_id=_uuid_bind(db, body.checkout_intent_id))
            )
            await db.execute(
                text(
                    "UPDATE coupon_reservations SET status = 'RELEASED', "
                    "released_at = CURRENT_TIMESTAMP WHERE checkout_intent_id = :checkout_intent_id "
                    "AND status = 'RESERVED'"
                ).bindparams(checkout_intent_id=_uuid_bind(db, body.checkout_intent_id))
            )
            await db.commit()
        stored = (
            await db.execute(
                text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id)
                )
            )
        ).one()
        return _pre_hire_outcome(stored)


@router.post("/relationship-checkout", response_model=RelationshipCheckoutResult)
async def create_relationship_checkout(body: RelationshipCheckoutBody) -> RelationshipCheckoutResult:
    """Return WBE-owned commercial truth for one accepted relationship contract."""
    session_factory = get_session_factory()
    async with session_factory() as db:
        pre_hire = (
            await db.execute(
                text(
                    "SELECT * FROM pre_hire_checkout_orders WHERE relationship_id = :relationship_id "
                    "AND customer_id = :customer_id AND professional_type = :agent_type "
                    "ORDER BY created_at DESC LIMIT 1"
                ).bindparams(
                    relationship_id=_uuid_bind(db, body.relationship_id),
                    customer_id=_uuid_bind(db, body.customer_id),
                    agent_type=body.agent_type,
                )
            )
        ).fetchone()
        if pre_hire is not None:
            previous_intent_id = pre_hire.contract_checkout_intent_id
            replayed_contract = False
            if previous_intent_id is not None and str(previous_intent_id) != str(body.checkout_intent_id):
                # A reload or a second press of Confirm funding arrives with a new intent id. For the very same
                # relationship and contract that is a repeat of the bound payment, not a different contract.
                bound = (
                    await db.execute(
                        text(
                            "SELECT 1 FROM payment_intents WHERE razorpay_payment_id = :payment_id "
                            "AND relationship_id = :relationship_id AND contract_hash = :contract_hash"
                        ).bindparams(
                            payment_id=pre_hire.razorpay_payment_id,
                            relationship_id=_uuid_bind(db, body.relationship_id),
                            contract_hash=body.contract_hash,
                        )
                    )
                ).fetchone()
                if bound is None:
                    raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CONTRACT_CONFLICT"})
                replayed_contract = True
            if (
                pre_hire.list_price_inr_paise != body.gross_amount_inr_paise
                or pre_hire.tax_inr_paise != body.gst_amount_inr_paise
            ):
                raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CONTRACT_PRICE_MISMATCH"})
            claim = await db.execute(
                text(
                    "UPDATE pre_hire_checkout_orders SET contract_checkout_intent_id = :contract_checkout_intent_id, "
                    "updated_at = CURRENT_TIMESTAMP WHERE checkout_intent_id = :pre_hire_checkout_intent_id "
                    + (
                        ""
                        if replayed_contract
                        else "AND (contract_checkout_intent_id IS NULL OR contract_checkout_intent_id = :contract_checkout_intent_id)"
                    )
                ).bindparams(
                    contract_checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
                    pre_hire_checkout_intent_id=_uuid_bind(db, UUID(str(pre_hire.checkout_intent_id))),
                )
            )
            if claim.rowcount != 1:
                await db.rollback()
                raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CONTRACT_CONFLICT"})
            if pre_hire.status == "CAPTURED":
                await db.execute(
                    text(
                        "INSERT INTO payment_intents "
                        "(razorpay_order_id, razorpay_payment_id, customer_id, status, relationship_id, "
                        "tenant_id, accepted_contract_id, contract_version, contract_hash, "
                        "contract_acceptance_id, payment_consent_evidence_id, payment_evidence_id, "
                        "checkout_intent_id, agent_type, bundle_tier) VALUES "
                        "(:order_id, :payment_id, :customer_id, 'CAPTURED', :relationship_id, :tenant_id, "
                        ":contract_id, :contract_version, :contract_hash, :acceptance_id, :consent_id, "
                        ":evidence_id, :checkout_intent_id, :agent_type, :bundle_tier) "
                        "ON CONFLICT (razorpay_payment_id) DO NOTHING"
                    ).bindparams(
                        order_id=pre_hire.razorpay_order_id,
                        payment_id=pre_hire.razorpay_payment_id,
                        customer_id=_uuid_bind(db, body.customer_id),
                        relationship_id=_uuid_bind(db, body.relationship_id),
                        tenant_id=_uuid_bind(db, body.tenant_id),
                        contract_id=_uuid_bind(db, body.contract_id),
                        contract_version=body.contract_version,
                        contract_hash=body.contract_hash,
                        acceptance_id=_uuid_bind(db, body.contract_acceptance_id),
                        consent_id=_uuid_bind(db, body.payment_consent_evidence_id),
                        evidence_id=_uuid_bind(db, UUID(str(pre_hire.commercial_evidence_id))),
                        checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
                        agent_type=body.agent_type,
                        bundle_tier=body.bundle_tier,
                    )
                )
                await db.commit()
                return RelationshipCheckoutResult(
                    outcome_kind=CheckoutOutcomeKind.CAPTURED,
                    checkout_intent_id=body.checkout_intent_id,
                    relationship_id=body.relationship_id,
                    contract_version=body.contract_version,
                    produced_at=datetime.now(timezone.utc),
                    commercial_outcome_reference=pre_hire.razorpay_payment_id,
                    commercial_evidence_id=UUID(str(pre_hire.commercial_evidence_id)),
                    evidence_state="COMMITTED",
                )
            if pre_hire.status == "FULLY_DISCOUNTED":
                outcome = RelationshipCheckoutResult(
                    outcome_kind=CheckoutOutcomeKind.FULLY_DISCOUNTED,
                    checkout_intent_id=body.checkout_intent_id,
                    relationship_id=body.relationship_id,
                    contract_version=body.contract_version,
                    produced_at=datetime.now(timezone.utc),
                    quote_version=body.quote_version,
                    promotion_version="pre-hire-coupon-v1",
                    coupon_code=pre_hire.coupon_code,
                    list_price_inr_paise=pre_hire.list_price_inr_paise,
                    discount_inr_paise=pre_hire.discount_inr_paise,
                    tax_inr_paise=pre_hire.tax_inr_paise,
                    payable_inr_paise=0,
                    commercial_outcome_reference=f"zero-price:{body.checkout_intent_id}",
                    commercial_evidence_id=UUID(str(pre_hire.commercial_evidence_id)),
                    evidence_state="COMMITTED",
                )
                await ZeroPriceCommercialOutcomeStore(db).record(RelationshipCheckoutRequest(**body.model_dump()), outcome)
                await db.commit()
                return outcome
            await db.rollback()
            raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_PAYMENT_NOT_FINAL"})
        if _simulated_mode():
            return await _simulated_relationship_checkout(db, body)
        result = await OnboardingService(
            settings=_settings,
            zero_price_outcomes=ZeroPriceCommercialOutcomeStore(db),
        ).create_relationship_checkout(RelationshipCheckoutRequest(**body.model_dump()))
        if result.outcome_kind == CheckoutOutcomeKind.RAZORPAY_CHECKOUT_REQUIRED:
            await db.execute(
                text(
                    "INSERT INTO razorpay_checkout_orders "
                    "(checkout_intent_id, razorpay_order_id, tenant_id, customer_id, relationship_id, "
                    "accepted_contract_id, contract_version, contract_hash, contract_acceptance_id, "
                    "payment_consent_evidence_id, agent_type, bundle_tier) "
                    "VALUES (:checkout_intent_id, :order_id, :tenant_id, :customer_id, :relationship_id, "
                    ":contract_id, :contract_version, :contract_hash, :acceptance_id, :consent_id, "
                    ":agent_type, :bundle_tier) ON CONFLICT (checkout_intent_id) DO NOTHING"
                ).bindparams(
                    checkout_intent_id=_uuid_bind(db, body.checkout_intent_id),
                    order_id=result.provider_order_reference,
                    tenant_id=_uuid_bind(db, body.tenant_id),
                    customer_id=_uuid_bind(db, body.customer_id),
                    relationship_id=_uuid_bind(db, body.relationship_id),
                    contract_id=_uuid_bind(db, body.contract_id),
                    contract_version=body.contract_version,
                    contract_hash=body.contract_hash,
                    acceptance_id=_uuid_bind(db, body.contract_acceptance_id),
                    consent_id=_uuid_bind(db, body.payment_consent_evidence_id),
                    agent_type=body.agent_type,
                    bundle_tier=body.bundle_tier,
                )
            )
            await db.commit()
        return result


@router.post("/relationship-checkout/{checkout_intent_id}/confirm")
async def confirm_razorpay_checkout(
    checkout_intent_id: UUID,
    body: RazorpayCheckoutConfirmationBody,
) -> RelationshipCheckoutResult:
    """Verify Razorpay Standard Checkout's signed browser response."""
    session_factory = get_session_factory()
    async with session_factory() as db:
        row = (
            await db.execute(
                text(
                    "SELECT razorpay_order_id, tenant_id, customer_id, relationship_id, accepted_contract_id, "
                    "contract_version, contract_hash, contract_acceptance_id, payment_consent_evidence_id, "
                    "agent_type, bundle_tier FROM razorpay_checkout_orders "
                    "WHERE checkout_intent_id = :checkout_intent_id"
                ).bindparams(checkout_intent_id=_uuid_bind(db, checkout_intent_id))
            )
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail={"code": "CHECKOUT_ORDER_NOT_FOUND"})
        if row.razorpay_order_id != body.razorpay_order_id:
            raise HTTPException(status_code=409, detail={"code": "CHECKOUT_ORDER_MISMATCH"})

        razorpay = RazorpayClient(settings=_settings)
        if not razorpay.verify_payment_signature(
            order_id=body.razorpay_order_id,
            payment_id=body.razorpay_payment_id,
            signature=body.razorpay_signature,
        ):
            raise HTTPException(status_code=400, detail={"code": "INVALID_SIGNATURE"})
        try:
            provider_payment = await razorpay.fetch_payment(body.razorpay_payment_id)
        except Exception:
            raise HTTPException(status_code=503, detail={"code": "PAYMENT_STATUS_UNRESOLVED"}) from None
        if (
            provider_payment.get("id") != body.razorpay_payment_id
            or provider_payment.get("order_id") != body.razorpay_order_id
            or provider_payment.get("status") != "captured"
            or provider_payment.get("currency") != "INR"
        ):
            raise HTTPException(status_code=409, detail={"code": "PAYMENT_NOT_CAPTURED"})

        event = PaymentCapturedEvent(
            razorpay_order_id=body.razorpay_order_id,
            razorpay_payment_id=body.razorpay_payment_id,
            razorpay_signature=body.razorpay_signature,
            customer_id=UUID(str(row.customer_id)),
            agent_type=row.agent_type,
            bundle_tier=row.bundle_tier,
            tenant_id=UUID(str(row.tenant_id)),
            relationship_id=UUID(str(row.relationship_id)),
            accepted_contract_id=UUID(str(row.accepted_contract_id)),
            contract_version=row.contract_version,
            contract_hash=row.contract_hash,
            contract_acceptance_id=UUID(str(row.contract_acceptance_id)),
            payment_consent_evidence_id=UUID(str(row.payment_consent_evidence_id)),
            payment_evidence_id=uuid5(NAMESPACE_URL, f"waooaw:payment:{body.razorpay_payment_id}"),
            checkout_intent_id=checkout_intent_id,
            amount_paise=_amount_of(provider_payment),
        )
        redis_client = aioredis.from_url(_settings.REDIS_URL, decode_responses=True)
        try:
            result = await WebhookHandler(
                db=db,
                wallet_service=WalletService(db=db, redis_client=redis_client),
                razorpay_client=razorpay,
                settings=_settings,
            ).handle_payment_captured(event)
        finally:
            await redis_client.aclose()
        return RelationshipCheckoutResult(
            outcome_kind=CheckoutOutcomeKind.CAPTURED,
            checkout_intent_id=checkout_intent_id,
            relationship_id=UUID(str(row.relationship_id)),
            contract_version=row.contract_version,
            produced_at=datetime.now(timezone.utc),
            commercial_outcome_reference=result.payment_reference,
            commercial_evidence_id=result.payment_evidence_id,
            evidence_state="COMMITTED",
        )


@router.post("/relationship-checkout/{checkout_intent_id}/reconcile", response_model=RelationshipCheckoutResult)
async def reconcile_relationship_checkout(
    checkout_intent_id: UUID,
    body: RelationshipCheckoutReconcileBody,
) -> RelationshipCheckoutResult:
    session_factory = get_session_factory()
    async with session_factory() as db:
        row = (
            await db.execute(
                text(
                    "SELECT tenant_id, relationship_id, accepted_contract_id, contract_version, contract_hash, "
                    "contract_acceptance_id, payment_consent_evidence_id, payment_evidence_id, "
                    "razorpay_payment_id, status FROM payment_intents WHERE checkout_intent_id = :checkout_intent_id"
                ).bindparams(checkout_intent_id=_uuid_bind(db, checkout_intent_id))
            )
        ).fetchone()
        if row is None:
            return RelationshipCheckoutResult(
                outcome_kind=CheckoutOutcomeKind.OUTCOME_UNRESOLVED,
                checkout_intent_id=checkout_intent_id,
                relationship_id=body.relationship_id,
                contract_version=body.contract_version,
                produced_at=datetime.now(timezone.utc),
                reason_code="RECONCILIATION_PENDING",
                retryable=True,
                customer_safe_next_action="Wait while the existing checkout is reconciled.",
            )
        expected = tuple(
            str(value)
            for value in (
                body.tenant_id,
                body.relationship_id,
                body.contract_id,
                body.contract_version,
                body.contract_hash,
                body.contract_acceptance_id,
                body.payment_consent_evidence_id,
            )
        )
        if tuple(str(row[index]) for index in range(7)) != expected:
            raise HTTPException(status_code=409, detail={"code": "CHECKOUT_RECONCILIATION_CONFLICT"})
        if row.status != "CAPTURED":
            return RelationshipCheckoutResult(
                outcome_kind=CheckoutOutcomeKind.OUTCOME_UNRESOLVED,
                checkout_intent_id=checkout_intent_id,
                relationship_id=body.relationship_id,
                contract_version=body.contract_version,
                produced_at=datetime.now(timezone.utc),
                reason_code="RECONCILIATION_PENDING",
                retryable=True,
                customer_safe_next_action="Wait while the existing checkout is reconciled.",
            )
        return RelationshipCheckoutResult(
            outcome_kind=CheckoutOutcomeKind.CAPTURED,
            checkout_intent_id=checkout_intent_id,
            relationship_id=body.relationship_id,
            contract_version=body.contract_version,
            produced_at=datetime.now(timezone.utc),
            commercial_outcome_reference=str(row.razorpay_payment_id),
            commercial_evidence_id=UUID(str(row.payment_evidence_id)),
            evidence_state="COMMITTED",
        )


@router.post("/onboarding-order")
async def create_onboarding_order(body: OnboardingOrderBody) -> dict:
    """Create a Razorpay order combining first-month subscription + wallet seed (ADR-022 §1.2)."""
    svc = OnboardingService(settings=_settings)
    req = OnboardingOrderRequest(
        customer_id=body.customer_id,
        agent_type=body.agent_type,
        bundle_tier=body.bundle_tier,
        subscription_amount_paise=body.subscription_amount_paise,
        wallet_seed_paise=body.wallet_seed_paise,
        coupon_code=body.coupon_code,
        tenant_id=body.tenant_id,
        relationship_id=body.relationship_id,
        contract_id=body.contract_id,
        contract_version=body.contract_version,
        contract_hash=body.contract_hash,
        contract_acceptance_id=body.contract_acceptance_id,
        payment_consent_evidence_id=body.payment_consent_evidence_id,
    )
    result = await svc.create_onboarding_order(req)
    return {
        "order_id": result.order_id,
        "amount_paise": result.amount_paise,
        "currency": result.currency,
        "is_bypass": result.is_bypass,
        "coupon_applied": result.coupon_applied,
    }


@router.post("/webhooks/razorpay")
async def razorpay_webhook(request: Request) -> dict:
    """Razorpay webhook endpoint — handles payment.captured, payment.failed and refund.processed.

    Signature verified via HMAC-SHA256 (ADR-014). Each event id is recorded once and a capture is recorded before it is
    completed, so a replay changes nothing and a capture whose completion failed is finished by the reconciliation.
    """
    signature = request.headers.get("X-Razorpay-Signature", "")
    raw_body = await request.body()
    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail={"code": "INVALID_WEBHOOK_BODY"}) from None

    event_type = payload.get("event", "")
    if event_type not in _HANDLED_WEBHOOK_EVENTS:
        # Acknowledge unhandled events gracefully
        return {"status": "ignored", "event": event_type}
    razorpay_client = RazorpayClient(settings=_settings)
    if not razorpay_client.verify_webhook_signature(raw_body, signature):
        raise HTTPException(status_code=400, detail={"code": "INVALID_SIGNATURE"})

    entities = payload.get("payload", {})
    event_id = event_id_of(request.headers.get("X-Razorpay-Event-Id", ""), raw_body)
    if event_type == "refund.processed":
        return await _record_refund_processed(event_id, event_type, raw_body, entities.get("refund", {}).get("entity", {}))
    payment = entities.get("payment", {}).get("entity", {})
    if event_type == "payment.failed":
        return await _record_payment_failed(event_id, event_type, raw_body, payment)

    notes = notes_of(payment)
    if notes.get("checkout_kind") != "UPGRADE_FEE":
        try:
            UUID(notes.get("customer_id", ""))
        except (ValueError, AttributeError, TypeError):
            raise HTTPException(status_code=400, detail={"code": "MISSING_CUSTOMER_ID"}) from None
    payment_id = str(payment.get("id", ""))
    async with get_session_factory()() as db:
        ledger = CaptureLedger(db)
        if not await ledger.begin_event(event_id, event_type, payment_id, raw_body):
            return {"status": "replayed", "event": event_type, "payment_reference": payment_id}
        await ledger.record_capture(
            payment, SOURCE_WEBHOOK, event_time=provider_event_time_of(payload), **capture_options()
        )
    try:
        result = await complete_captured_payment(payment, signature, razorpay_client)
    except HTTPException as error:
        code = error.detail.get("code", "") if isinstance(error.detail, dict) else ""
        async with get_session_factory()() as db:
            await CaptureLedger(db).mark_failed(payment_id, str(code))
        raise
    async with get_session_factory()() as db:
        ledger = CaptureLedger(db)
        await ledger.mark_completed(payment_id)
        await ledger.finish_event(event_id, str(result.get("status", "COMPLETED")))
    return result


async def _record_payment_failed(event_id: str, event_type: str, raw_body: bytes, payment: dict) -> dict:
    """A failed payment is recorded; a failed renewal also starts its grace period (once)."""
    notes = notes_of(payment)
    async with get_session_factory()() as db:
        ledger = CaptureLedger(db)
        if not await ledger.begin_event(event_id, event_type, str(payment.get("id", "")) or None, raw_body):
            return {"status": "replayed", "event": event_type}
        outcome = "RECORDED"
        tenant_id, relationship_id = _optional_uuid(notes.get("tenant_id")), _optional_uuid(notes.get("relationship_id"))
        if notes.get("checkout_kind") == "RENEWAL" and tenant_id is not None and relationship_id is not None:
            outcome = await start_grace_once(db, tenant_id, relationship_id)
        await ledger.finish_event(event_id, outcome)
    return {"status": outcome, "event": event_type}


async def _record_refund_processed(event_id: str, event_type: str, raw_body: bytes, refund: dict) -> dict:
    """A processed refund closes the capture it returned in full; its credit note is issued by the lifecycle sweep."""
    payment_id = str(refund.get("payment_id", ""))
    async with get_session_factory()() as db:
        ledger = CaptureLedger(db)
        if not await ledger.begin_event(event_id, event_type, payment_id or None, raw_body):
            return {"status": "replayed", "event": event_type}
        amount = refund.get("amount")
        closed = bool(payment_id) and isinstance(amount, int) and await ledger.mark_refunded(
            payment_id, str(refund.get("id", "")), amount
        )
        outcome = "REFUNDED" if closed else "RECORDED"
        await ledger.finish_event(event_id, outcome)
    return {"status": outcome, "event": event_type}


async def complete_captured_payment(payment: dict, signature: str, razorpay_client: RazorpayClient) -> dict:
    """Complete one captured payment: the single path of the webhook and of the reconciliation.

    Every branch is replay-safe, so completing the same payment twice changes nothing the second time.
    """
    notes = notes_of(payment)

    if notes.get("checkout_kind") == "UPGRADE_FEE":
        return await _capture_upgrade_fee(payment, notes)

    try:
        customer_id = UUID(notes.get("customer_id", ""))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=400, detail={"code": "MISSING_CUSTOMER_ID"}) from None

    if notes.get("checkout_kind") == "RENEWAL":
        return await _capture_renewal(payment, notes, customer_id)

    if notes.get("checkout_kind") == "PRE_HIRE":
        try:
            checkout_intent_id = UUID(notes.get("checkout_intent_id", ""))
        except (ValueError, AttributeError):
            raise HTTPException(status_code=400, detail={"code": "MISSING_CHECKOUT_INTENT_ID"}) from None
        order_id = payment.get("order_id", "")
        payment_id = payment.get("id", "")
        if not order_id or not payment_id:
            raise HTTPException(status_code=400, detail={"code": "INVALID_PAYMENT_REFERENCE"})
        session_factory = get_session_factory()
        async with session_factory() as db:
            stored = (
                await db.execute(
                    text("SELECT * FROM pre_hire_checkout_orders WHERE checkout_intent_id = :checkout_intent_id").bindparams(
                        checkout_intent_id=_uuid_bind(db, checkout_intent_id)
                    )
                )
            ).fetchone()
            if (
                stored is None
                or str(stored.customer_id) != str(customer_id)
                or stored.razorpay_order_id != order_id
                or stored.professional_type != notes.get("agent_type")
                or stored.professional_version != notes.get("professional_version")
            ):
                raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CAPTURE_CONFLICT"})
            if stored.status not in {"AWAITING_PROVIDER", "CAPTURED"} or (
                stored.razorpay_payment_id is not None and stored.razorpay_payment_id != payment_id
            ):
                raise HTTPException(status_code=409, detail={"code": "PRE_HIRE_CAPTURE_CONFLICT"})
            evidence_id = UUID(str(stored.commercial_evidence_id))
            await db.execute(
                text(
                    "UPDATE pre_hire_checkout_orders SET razorpay_payment_id = :payment_id, "
                    "status = 'CAPTURED', updated_at = CURRENT_TIMESTAMP "
                    "WHERE checkout_intent_id = :checkout_intent_id"
                ).bindparams(
                    payment_id=payment_id,
                    checkout_intent_id=_uuid_bind(db, checkout_intent_id),
                )
            )
            await db.commit()
            await issue_invoice_safely(
                db, _settings, payment_reference=payment_id, amount_paise=_amount_of(payment),
                payer_customer_id=customer_id,
            )
        return {
            "status": "CAPTURED",
            "payment_reference": payment_id,
            "payment_evidence_id": str(evidence_id),
        }

    event = PaymentCapturedEvent(
        razorpay_order_id=payment.get("order_id", ""),
        razorpay_payment_id=payment.get("id", ""),
        razorpay_signature=signature,
        customer_id=customer_id,
        agent_type=notes.get("agent_type", ""),
        bundle_tier=notes.get("bundle_tier", ""),
        tenant_id=_optional_uuid(notes.get("tenant_id")),
        relationship_id=_optional_uuid(notes.get("relationship_id")),
        accepted_contract_id=_optional_uuid(notes.get("contract_id")),
        contract_version=int(notes["contract_version"]) if notes.get("contract_version") else None,
        contract_hash=notes.get("contract_hash", ""),
        contract_acceptance_id=_optional_uuid(notes.get("contract_acceptance_id")),
        payment_consent_evidence_id=_optional_uuid(notes.get("payment_consent_evidence_id")),
        payment_evidence_id=uuid5(NAMESPACE_URL, f"waooaw:payment:{payment.get('id', '')}"),
        checkout_intent_id=_optional_uuid(notes.get("checkout_intent_id")),
        amount_paise=_amount_of(payment),
    )

    session_factory = get_session_factory()
    async with session_factory() as db:
        redis_client = aioredis.from_url(_settings.REDIS_URL, decode_responses=True)
        wallet_svc = WalletService(db=db, redis_client=redis_client)
        handler = WebhookHandler(
            db=db,
            wallet_service=wallet_svc,
            razorpay_client=razorpay_client,
            settings=_settings,
        )
        result = await handler.handle_payment_captured(event, is_bypass=False, webhook_signature_verified=True)

    if hasattr(result, "payment_evidence_id"):
        return {
            "status": result.status,
            "payment_reference": result.payment_reference,
            "payment_evidence_id": str(result.payment_evidence_id),
        }
    return {"status": "activated", "subscription_id": str(result.subscription_id), "customer_id": str(result.customer_id)}


async def _capture_upgrade_fee(payment: dict, notes: dict) -> dict:
    """An upgrade fee order was captured: record the collection against its billing adjustment (C4-10)."""
    payment_id = str(payment.get("id", ""))
    adjustment_id = _optional_uuid(notes.get("adjustment_id"))
    if not payment_id or adjustment_id is None:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PAYMENT_REFERENCE"})
    async with get_session_factory()() as db:
        try:
            recorded = await BillingAdjustments(db).mark_charge_captured(
                adjustment_id, payment_id, int(payment.get("amount", -1))
            )
        except LifecycleError as error:
            await db.rollback()
            raise HTTPException(status_code=409, detail={"code": error.code}) from None
        await db.commit()
        tenant_id = _optional_uuid(notes.get("tenant_id"))
        relationship_id = _optional_uuid(notes.get("relationship_id"))
        await issue_invoice_safely(
            db, _settings, payment_reference=payment_id, amount_paise=_amount_of(payment),
            payer_customer_id=await payer_of(db, tenant_id, relationship_id) if tenant_id and relationship_id else None,
            tenant_id=tenant_id, relationship_id=relationship_id,
        )
    return {"status": "COLLECTED" if recorded else "REPLAYED", "payment_reference": payment_id}


async def _capture_renewal(payment: dict, notes: dict, customer_id: UUID) -> dict:
    """A renewal order was captured: start the next period and credit its wallet lot (C4-10)."""
    payment_id = str(payment.get("id", ""))
    tenant_id = _optional_uuid(notes.get("tenant_id"))
    relationship_id = _optional_uuid(notes.get("relationship_id"))
    if not payment_id or tenant_id is None or relationship_id is None:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PAYMENT_REFERENCE"})
    async with get_session_factory()() as db:
        try:
            period = await LifecycleService(db, rates=SqlPackageReferenceData(db)).renew_paid(
                tenant_id,
                relationship_id,
                customer_id,
                payment_reference=payment_id,
                fee_paid_paise=int(payment.get("amount", -1)),
                evidence_id=uuid5(NAMESPACE_URL, f"waooaw:payment:{payment_id}"),
                authority=mirror.wallet_authority(),
                coupon_code=(str(notes["coupon_code"]).strip().upper() if notes.get("coupon_code") else None),
            )
        except LifecycleError as error:
            await db.rollback()
            raise HTTPException(status_code=409, detail={"code": error.code}) from None
        await db.commit()
        await issue_invoice_safely(
            db, _settings, payment_reference=payment_id, amount_paise=_amount_of(payment),
            payer_customer_id=customer_id, tenant_id=tenant_id, relationship_id=relationship_id,
        )
    return {
        "status": "RENEWED" if period is not None else "NOT_APPLICABLE",
        "payment_reference": payment_id,
        "period_start": period.period_start.isoformat() if period is not None else None,
    }

def _amount_of(payment: dict) -> int | None:
    amount = payment.get("amount")
    return amount if isinstance(amount, int) and not isinstance(amount, bool) and amount > 0 else None


def _optional_uuid(value: object) -> UUID | None:
    if value in (None, ""):
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(status_code=400, detail={"code": "INVALID_CONTRACT_LINK"}) from None


@router.post("/activate-bypass")
async def activate_bypass(body: PaymentCaptureBody) -> dict:
    """Activate subscription for demo/UAT bypass order (coupon = 100% discount). FA-029."""
    if not body.is_bypass:
        raise HTTPException(status_code=400, detail={"code": "NOT_A_BYPASS_ORDER"})

    event = PaymentCapturedEvent(
        razorpay_order_id=body.razorpay_order_id,
        razorpay_payment_id=body.razorpay_payment_id,
        razorpay_signature="",
        customer_id=body.customer_id,
        agent_type=body.agent_type,
        bundle_tier=body.bundle_tier,
    )
    session_factory = get_session_factory()
    async with session_factory() as db:
        redis_client = aioredis.from_url(_settings.REDIS_URL, decode_responses=True)
        wallet_svc = WalletService(db=db, redis_client=redis_client)
        handler = WebhookHandler(db=db, wallet_service=wallet_svc, settings=_settings)
        result = await handler.handle_payment_captured(event, is_bypass=True)

    return {
        "status": "activated",
        "subscription_id": str(result.subscription_id),
        "customer_id": str(result.customer_id),
    }

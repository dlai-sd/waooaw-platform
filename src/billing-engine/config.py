# Implements: architecture/reference/api-specs/business-platform.openapi.yaml §RelationshipCheckoutOutcome
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C3-03 C4-02
# Constitutional basis: C-043, C-059, C-088, C-089
"""Environment-only Billing Engine configuration."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import Field, HttpUrl, PositiveInt, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Fail-closed runtime settings loaded exclusively from the environment."""

    model_config = SettingsConfigDict(case_sensitive=False, extra="ignore")

    DATABASE_URL: str = Field(min_length=1)
    REDIS_URL: str = Field(min_length=1)
    OPS_AUTH_TOKEN: str = Field(min_length=1)
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""
    RAZORPAY_READINESS_STATE: Literal[
        "NOT_CONFIGURED", "CONFIGURED_UNVERIFIED", "READY_TEST", "READY_LIVE", "DEGRADED", "REVOKED"
    ] = "NOT_CONFIGURED"
    RAZORPAY_MERCHANT_DISPLAY_NAME: str = ""
    RAZORPAY_ENABLED_METHOD_FAMILIES: str = ""
    RAZORPAY_CHECKOUT_TTL_SECONDS: PositiveInt = 900
    WAOOAW_ENVIRONMENT: Literal["demo", "uat", "production"] = "production"
    DEMO_PROMOTION_ENABLED: bool = False
    DEMO_PROMOTION_VERSION: str = ""
    DEMO_COUPON_CODE: str = ""
    DEMO_RENEWAL_CONSEQUENCE: str = "Standard paid renewal terms apply after the Demo period."
    CONSTITUTIONAL_ENGINE_ADDRESS: str = Field(min_length=1)
    BILLING_CONTRACT_ID: str = Field(min_length=1)
    BILLING_DECISION_SPACE_VERSION: PositiveInt = 1
    # The Constitutional Engine requires a tenant on every call; Pricing actions belong to the platform, not a customer.
    BILLING_PLATFORM_TENANT_ID: UUID = UUID(int=0)
    CONSTITUTIONAL_ENGINE_TIMEOUT_SECONDS: float = Field(default=2.0, gt=0)
    WBE_INTERNAL_BASE_URL: HttpUrl = HttpUrl("http://localhost:8140")
    THREAD_CATALOG_CACHE_TTL_SECONDS: PositiveInt = 30
    TRIAL_FREE_UNITS: dict[str, dict[str, int]] = Field(default_factory=dict)
    TRIAL_DURATION_DAYS: PositiveInt = 14
    MAX_DISCOUNT_PCT: int = Field(default=0, ge=0, le=100)
    TRIAL_IDENTITY_BINDING_MODE: Literal["OFF", "RECORD", "ENFORCE"] = "RECORD"
    # WC-220 (pack 6): the Founder switch trial_end_hire_enabled, off unless a Founder-authorized setting turns it on. Off means the
    # delivered conversion: an active trial only, the server's clock, and the "under 15 days" offer boundary.
    TRIAL_END_HIRE_ENABLED: bool = False
    # WC-230 (employment lifecycle conformance): off keeps the delivered period-end termination; on terminates at the customer's instant with a
    # second-precision pro-rata refund (C-038, AD-014). Authorised implementation only; enabling it is a Founder-authorised setting.
    WC230_LIFECYCLE_CONFORMANCE: bool = False
    # WC-220 R018 (pack 4): the Founder switch for the 200-rupee trial cap. Off means the delivered trial grant and no spend routes.
    # The cap is a ceiling in paise; the shares open the cap in tranches that follow engagement and must sum to 100. The split is a
    # starting value until the first measured trials (R039, FR-13).
    TRIAL_SPEND_CAP_ENABLED: bool = False
    TRIAL_SPEND_CAP_PAISE: PositiveInt = 20000
    TRIAL_TRANCHE_SHARES: dict[str, int] = Field(default_factory=lambda: {"T1": 40, "T2": 20, "T3": 20, "T4": 20})
    # WC-220 R065: who confirms the payment that starts a hire. PROVIDER (the default) is the payment provider's confirmation; SIMULATED
    # runs the whole payment workflow with a labelled simulated confirmation and moves no money. SIMULATED is refused outside Demo and UAT.
    PAYMENT_CONFIRMATION_MODE: Literal["PROVIDER", "SIMULATED"] = "PROVIDER"
    GST_LEGAL_NAME: str = ""
    GST_GSTIN: str = ""
    GST_ADDRESS: str = ""
    GST_STATE_CODE: str = ""
    GST_SAC_CODE: str = "9984"
    GST_RATE_PERCENT: int = Field(default=18, ge=0, le=100)
    RAZORPAY_PAYMENT_MODE: Literal["TEST", "LIVE"] = "TEST"
    WALLET_AUTHORITY: Literal["LEGACY", "SHADOW", "WALLET"] = "LEGACY"
    WALLET_OVERRUN_TOLERANCE_PAISE: int = Field(default=0, ge=0)
    # WC-212 (pack M, ADR-066): the credit guard switches, off unless a Founder-authorized setting turns them on.
    DMA_CREDIT_ESTIMATE_ENABLED: bool = False
    DMA_RESERVATION_EXPIRY_ENABLED: bool = False
    # A placeholder hold (pack M 12.4), measured in the replay; it is a time, not a price.
    DMA_RESERVATION_HOLD_MINUTES: PositiveInt = 15
    # WC-229 / WC-230 switches (all off unless a Founder-authorised setting turns them on; activation stays a separate decision). Each is read where it applies.
    PERIOD_COST_CAP_WRITE_ENABLED: bool = False  # P6.1: the period cost cap follows the fee and refunds
    PERIOD_COST_CAP_ENFORCED: bool = False  # P6.11: the reserve statement reads the cap
    UNCERTAIN_EXPOSURE_HELD: bool = (
        False  # P6.11: an expired employed reservation keeps its exposure until reconciled (read by meter.allowance_service)
    )
    # WC236-R007: an unresolved wallet hold (trial, setup grant) past its expiry moves to UNKNOWN with a reconciliation obligation; it is never released by time.
    WALLET_HOLD_RECONCILIATION_ENABLED: bool = False
    WALLET_HOLD_RECONCILIATION_GRACE_MINUTES: PositiveInt = 10  # evidence-derived: see the WC-236 batch 2 status note
    OFFERING_ALLOCATION_GRANT_ENABLED: bool = False  # P6.1: a component period opens with its allocation
    WC230_LIFECYCLE_FENCE: bool = False  # WC230-R010: a decided period keeps the rule it was decided under
    WC230_TOPUP_LOTS_ENABLED: bool = False  # WC230-S05: open top-up lots are closed out at termination
    TOPUP_CAPACITY_COMPONENT_IDS: str = (
        ""  # P6.11 (G-31.1): the component ids declared as WORK_CAPACITY; only these may be funded by a lot
    )
    TOPUP_FUNDING_ENABLED: bool = (
        False  # P6.11 (G-30): a reservation may be funded by a top-up lot (earmark, reversal and recognition by period)
    )

    @model_validator(mode="after")
    def refuse_simulated_confirmation_outside_lower_environments(self) -> Settings:
        if self.PAYMENT_CONFIRMATION_MODE == "SIMULATED" and self.WAOOAW_ENVIRONMENT not in ("demo", "uat"):
            raise ValueError("PAYMENT_CONFIRMATION_MODE=SIMULATED is allowed only in demo and uat")
        return self

    @property
    def database_url(self) -> str:
        return self.DATABASE_URL

    @property
    def redis_url(self) -> str:
        return self.REDIS_URL

    @property
    def thread_catalog_cache_ttl_seconds(self) -> int:
        return self.THREAD_CATALOG_CACHE_TTL_SECONDS

    @property
    def razorpay_enabled_method_families(self) -> tuple[str, ...]:
        return tuple(method.strip().upper() for method in self.RAZORPAY_ENABLED_METHOD_FAMILIES.split(",") if method.strip())


settings = Settings()

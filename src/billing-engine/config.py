# Implements: architecture/reference/api-specs/business-platform.openapi.yaml §RelationshipCheckoutOutcome
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C3-03 C4-02
# Constitutional basis: C-043, C-059, C-088, C-089
"""Environment-only Billing Engine configuration."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import Field, HttpUrl, PositiveInt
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

#!/usr/bin/env python3
"""Create fail-closed GOAL-006 Terraform workload inputs from a release tuple."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from goal006_lease import parse_lease_timestamp, validate_active_lease
from goal006_registry_manifest import RELEASE_MEMBERS, validate_registry_manifest

LEASE_FIELDS = frozenset(
    {
        "lease_purpose",
        "manifest_digest",
        "owner_principal_id",
        "lease_issued_at",
        "lease_expires_at",
        "lease_state",
        "cost_centre",
        "evidence_digest",
    }
)
DMA_MEMBER = "agent-runtime-adapter-digital-marketing"
DATABASE_SECRET_NAMES = {
    "constitutional-engine": "db-ce-runtime",
    "business-platform": "db-bp-runtime",
    "billing-engine": "db-billing-runtime",
    "professional-runtime": "db-pr-runtime",
    "ai-runtime": "db-air-runtime",
    "billing-migration": "db-billing-migration",
    "keycloak": "db-keycloak-runtime",
    "database-update": "db-database-update",
    "keycloak-migration": "db-keycloak-migration",
    "pgbouncer": "db-pgbouncer-auth",
    "temporal": "db-temporal-runtime-demo",
    "temporal-migration": "db-temporal-migration-demo",
}
WHATSAPP_SECRET_NAMES = frozenset(
    {
        "whatsapp-provider-binding",
        "whatsapp-verify-token",
        "whatsapp-app-secret",
        "whatsapp-outbound-authority",
    }
)
WHATSAPP_PUBLIC_SUBJECT_KEY_NAME = "whatsapp-phone-subject-hmac"


class BoundedInt:
    """A whole number within an inclusive range."""

    def __init__(self, minimum: int, maximum: int) -> None:
        self.minimum, self.maximum = minimum, maximum

    def valid(self, value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and self.minimum <= value <= self.maximum

    def expected(self) -> str:
        return f"a whole number from {self.minimum} to {self.maximum}"


class WordList:
    """A list of distinct words from a fixed set."""

    def __init__(self, allowed: tuple[str, ...]) -> None:
        self.allowed = allowed

    def valid(self, value: Any) -> bool:
        return (
            isinstance(value, list)
            and all(isinstance(item, str) and item in self.allowed for item in value)
            and len(set(value)) == len(value)
        )

    def expected(self) -> str:
        return "a list of distinct words from " + ", ".join(self.allowed)


class PatternList:
    """A bounded list of distinct strings that each match one pattern."""

    def __init__(self, pattern: str, maximum: int) -> None:
        self.pattern, self.maximum = re.compile(pattern), maximum

    def valid(self, value: Any) -> bool:
        return (
            isinstance(value, list)
            and len(value) <= self.maximum
            and len(set(value)) == len(value)
            and all(isinstance(item, str) and self.pattern.fullmatch(item) for item in value)
        )

    def expected(self) -> str:
        return f"a list of at most {self.maximum} distinct strings matching {self.pattern.pattern}"


class PatternString:
    """A string that matches one pattern."""

    def __init__(self, pattern: str) -> None:
        self.pattern = re.compile(pattern)

    def valid(self, value: Any) -> bool:
        return isinstance(value, str) and self.pattern.fullmatch(value) is not None

    def expected(self) -> str:
        return f"a string matching {self.pattern.pattern}"


class AdapterList:
    """The employed turn's adapter targets: at most 20 distinct registry names, each with an https base address; mirrors the Terraform variable."""

    NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
    URL = re.compile(r"https://[A-Za-z0-9.-]{1,253}(?::[0-9]{1,5})?(?:/[A-Za-z0-9._~/-]{0,200})?")

    def valid(self, value: Any) -> bool:
        return (
            isinstance(value, list)
            and len(value) <= 20
            and all(
                isinstance(item, Mapping)
                and set(item) == {"name", "baseUrl"}
                and isinstance(item["name"], str)
                and self.NAME.fullmatch(item["name"]) is not None
                and isinstance(item["baseUrl"], str)
                and self.URL.fullmatch(item["baseUrl"]) is not None
                for item in value
            )
            and len({item["name"] for item in value}) == len(value)
        )

    def expected(self) -> str:
        return "a list of at most 20 objects with a distinct lower-case name and an https baseUrl"


class TrialModel:
    """The trial model pass's provider, model, tier and token rates; all of it or none of it, mirroring the Terraform variable."""

    PROVIDERS = ("sarvam", "openai", "anthropic", "google")
    FIELDS = frozenset({"provider", "model", "tier", "input_paise_per_million", "output_paise_per_million"})
    MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
    TIER = re.compile(r"[A-Z][A-Z0-9_]{0,15}")

    def valid(self, value: Any) -> bool:
        if not isinstance(value, Mapping) or set(value) - self.FIELDS:
            return False
        provider, model, tier = value.get("provider", ""), value.get("model", ""), value.get("tier", "")
        rates = [value.get("input_paise_per_million", 0), value.get("output_paise_per_million", 0)]
        if not all(isinstance(item, str) for item in (provider, model, tier)):
            return False
        if not all(isinstance(rate, int) and not isinstance(rate, bool) and rate >= 0 for rate in rates):
            return False
        if provider not in ("", *self.PROVIDERS):
            return False
        if (model and self.MODEL.fullmatch(model) is None) or (tier and self.TIER.fullmatch(tier) is None):
            return False
        if provider == "":
            return not model and not tier and rates == [0, 0]
        return bool(model) and all(rate > 0 for rate in rates)

    def expected(self) -> str:
        return (
            "an object of provider (" + ", ".join(self.PROVIDERS) + "), model, tier and whole-number input_paise_per_million "
            "and output_paise_per_million; with a provider the model and both rates must be above 0, without one all stay empty or 0"
        )


# WC212-R003: the DMA mesh switches. Observation sources are the verified set only (pack C section 4, GC-R013); a skill
# identifier is the stable UPPER_SNAKE id of ADR-071 B. Every key is off, empty or its launch default until the Founder
# authorizes a value for an environment in a pull request (settings policy S5 and S8).
DMA_OBSERVATION_SOURCES = ("youtube.public", "instagram.connected_media", "google.place_public", "site.audit")
DMA_LANGUAGES = ("en-IN", "hi-IN", "mr-IN")
DMA_BOOST_WALLET_MODELS = ("UNDECIDED", "PREPAID_BOOST_WALLET", "OWNER_DIRECT_TO_META")
DMA_WEBSITE_HOSTING_MODELS = ("UNDECIDED", "WAOOAW_HOSTED_STATIC", "OWNER_DOMAIN_STATIC", "OWNER_BUILDER_HANDOFF")
DMA_MEDIA_IMAGE_VENDORS = ("NONE", "GEMINI_IMAGE")
DMA_ADS_MODES = ("TEST", "LIVE")
DMA_FEATURE_SETTING_TYPES: dict[str, Any] = {
    "dma_tool_loop_skills": PatternList(r"[A-Z][A-Z0-9_]{2,63}", 50),
    "dma_skill_completion_enabled": bool,
    "dma_credit_estimate_enabled": bool,
    "dma_credit_ladder_enabled": bool,
    "dma_reservation_expiry_enabled": bool,
    "dma_observation_sources": WordList(DMA_OBSERVATION_SOURCES),
    "dma_context_read_enabled": bool,
    "dma_improvement_ledger_enabled": bool,
    "dma_approval_expiry_enabled": bool,
    "dma_approval_window_hours": BoundedInt(1, 168),
    "dma_approval_long_window_hours": BoundedInt(1, 168),
    "dma_connection_events_enabled": bool,
    "dma_agent_declared_alerts_enabled": bool,
    "dma_policy_checks_enabled": bool,
    "dma_scheduler_enabled": bool,
    "dma_daily_cap_instagram": BoundedInt(0, 10),
    "dma_daily_cap_facebook": BoundedInt(0, 10),
    "dma_publish_quiet_window": PatternString(r"(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d"),
    "dma_post_gap_minutes": BoundedInt(0, 240),
    "dma_retry_delay_minutes": BoundedInt(1, 60),
    "dma_instagram_publish_enabled": bool,
    "dma_media_images_enabled": bool,
    "dma_media_uploads_enabled": bool,
    "dma_inbox_enabled": bool,
    "dma_conversation_layer_enabled": bool,
    # WC-225 (R032): the common intelligence loop of the DMA type; off, with no environment value, until the Founder switches it on.
    "dma_professional_loop_enabled": bool,
    "dma_languages": WordList(DMA_LANGUAGES),
    # WC216-R043: the business's time zone for the publishing quiet window and the day's cap (pack K 15.2). The caps, the window, the gap and the
    # retry delay are the launch settings above; this is the one schedule value with no default, so a Demo value needs the Founder's authorization.
    "dma_daily_cap_google": BoundedInt(0, 10),
    "dma_schedule_time_zone": PatternString(r"UTC|[A-Za-z]+(?:/[A-Za-z0-9_+-]+)+"),
    # WC-217: the publish pipeline, the two executors and the Google custody decision. Off by default; no live Google token while
    # dma_google_custody_decided is off, and a Demo value needs the Founder's authorization in a pull request (UAT and Production stay {}).
    "dma_publication_enabled": bool,
    "dma_gbp_executor_enabled": bool,
    "dma_booking_executor_enabled": bool,
    "dma_google_custody_decided": bool,
    # WC-218 (package C, WC218-R054): the paid advertising executor. Off by default; no spend runs while this is off. The mode, the live start
    # and the safe-direction pause arrive below (WC-219), each absent or off until the Founder's gates are met.
    "dma_ads_executor_enabled": bool,
    # WC-219 (package W2): the settings WC-218 read in code but never plumbed, the two executors of WC-219, the three closed models and
    # the image vendor. Absent means off or refuse; UNDECIDED and NONE refuse before any spend or call. Recommended choices
    # (PREPAID_BOOST_WALLET, WAOOAW_HOSTED_STATIC, GEMINI_IMAGE) are shown to the Founder and never applied automatically.
    "dma_email_executor_enabled": bool,
    "dma_messaging_executor_enabled": bool,
    "dma_boost_wallet_model": DMA_BOOST_WALLET_MODELS,
    "dma_website_hosting_model": DMA_WEBSITE_HOSTING_MODELS,
    "dma_media_image_vendor": DMA_MEDIA_IMAGE_VENDORS,
    "dma_ads_executor_mode": DMA_ADS_MODES,
    "dma_ads_live_started": bool,
    "dma_ads_safe_direction_pause": bool,
    "dma_ads_spend_tolerance_minor": BoundedInt(0, 1_000_000_000),
}
FEATURE_SETTING_TYPES: dict[str, Any] = {
    "workbench_enabled": bool,
    "wallet_authority": ("LEGACY", "SHADOW", "WALLET"),
    "trial_identity_binding_mode": ("OFF", "RECORD", "ENFORCE"),
    "whatsapp_stop_acknowledgement_enabled": bool,
    "acceptance_synthetic_tenants_enabled": bool,
    "acceptance_synthetic_whatsapp_messages_per_minute": int,
    "employment_protocol_enabled": bool,
    "employment_protocol_rollback_epoch": int,
    "web_conversation_enabled": bool,
    # WC-232: the experience, intent-first and three retirement switches. Booleans only, off when absent, present in every environment.
    "wc232_experience_enabled": bool,
    "wc232_intent_first_enabled": bool,
    "wc232_retire_legacy_skill_selector": bool,
    "wc232_retire_legacy_relationship_body": bool,
    "wc232_retire_legacy_maturity_score": bool,
    # WC-220 (R065): who confirms the payment that starts a hire. PROVIDER by default; SIMULATED runs the workflow with no money moving and
    # exists only for Demo and UAT (Production rejects the key before Terraform).
    "payment_confirmation_mode": ("PROVIDER", "SIMULATED"),
    **DMA_FEATURE_SETTING_TYPES,
    # WC-213 (GVM-R001): the Meta Graph API version, a well-formed version only; required per environment, no default.
    "graph_api_version": PatternString(r"v[0-9]{1,2}\.[0-9]{1,2}"),
    # WC-215 (CEH-R013): the Constitutional Engine hardening flags and the publish evidence guard. Booleans only, off when absent;
    # a Demo value needs the Founder's authorization in a pull request, UAT and Production stay {} (settings policy S5).
    "ce_artifact_binding_strict_decisions": bool,
    "ce_artifact_binding_verify_evidence": bool,
    "real_work_publish_guard_enabled": bool,
    # WC-217: the opaque account ids each sandbox family may act on (the Meta list is the existing Publish sandbox list); empty by default.
    "sandbox_allow_google_profile": PatternList(r"[A-Za-z0-9_.:-]{1,128}", 50),
    "sandbox_allow_payment": PatternList(r"[A-Za-z0-9_.:-]{1,128}", 50),
    # WC-219: the same opaque-id allow-lists for the ads, email and messaging families; empty by default, a lift is a separate Founder act.
    "sandbox_allow_ads": PatternList(r"[A-Za-z0-9_.:-]{1,128}", 50),
    "sandbox_allow_email": PatternList(r"[A-Za-z0-9_.:-]{1,128}", 50),
    "sandbox_allow_messaging": PatternList(r"[A-Za-z0-9_.:-]{1,128}", 50),
    # WC-218 keys the code read and nothing set: the private asset container (https, no query or key), the capability rules file and the
    # payment link scope. Absent means no asset is known, the seed rule set, and a payment link that reads SCOPE_MISSING.
    "publication_asset_store_url": PatternString(r"https://[A-Za-z0-9.-]{1,253}(?::[0-9]{1,5})?/[A-Za-z0-9._~/-]{1,200}"),
    "publication_capability_rules_file": PatternString(r"[A-Za-z0-9._/-]{1,200}"),
    "booking_payment_link_scope": PatternString(r"[A-Za-z0-9_.:/-]{1,128}"),
    # WC-220 (R056): the trial planner, its 200-rupee spend and its public-page reading. Off by default; a Demo value needs the Founder's
    # authorization in a pull request (UAT and Production stay {}). The Founder screen can also turn each on live.
    "trial_planner_enabled": bool,
    "trial_spend_enabled": bool,
    "trial_observation_enabled": bool,
    "trial_model_pass_enabled": bool,
    # The trial model pass's provider, model, tier and rates (paise per million tokens): off-safe when absent, and a Demo value needs the
    # Founder's authorization. The spend cap is off when absent; the reader timeout is the seconds the runtime waits on a page reader.
    "trial_model": TrialModel(),
    "trial_spend_cap_enabled": bool,
    # WC236-R007: the wallet hold reconciler of the billing engine (off when absent) and its grace in whole minutes after the hold's expiry.
    "wallet_hold_reconciliation_enabled": bool,
    "wallet_hold_reconciliation_grace_minutes": BoundedInt(1, 1440),
    "trial_reader_timeout_seconds": BoundedInt(1, 20),
    # WC-220 (R061): the AI Native trial screen; the Founder switch of the same name overlays it live.
    "ai_native_trial_ui": bool,
    # WC-225 (CS-11): the employed turn's adapter gateway, the registry targets it may reach and the allowance estimate read. Off and empty
    # when absent; Demo only (the module refuses them elsewhere) and a value needs the Founder's authorization.
    "employed_adapter_gateway_enabled": bool,
    "employed_adapters": AdapterList(),
    "offering_usage_estimate_enabled": bool,
}

# Settings that exist only for Demo and UAT; Production rejects the key before Terraform (ADR-055 decision 4).
NON_PRODUCTION_FEATURE_SETTINGS = frozenset(
    {"acceptance_synthetic_tenants_enabled", "acceptance_synthetic_whatsapp_messages_per_minute", "payment_confirmation_mode"}
)
FOUNDER_EMAIL = re.compile(r"[a-z0-9._%+-]+@[a-z0-9.-]+[.][a-z]{2,}")
FOUNDER_SUBJECT = re.compile(r"[A-Za-z0-9._:@-]{8,128}")


def merge_environment_settings(configuration: Mapping[str, Any], settings: Any) -> dict[str, Any]:
    """Layer the repository's per-environment settings file under the private configuration blob (WC137-R007).

    The same release images are promoted Demo -> UAT -> Prod, so these values are data per environment, never code.
    A value present in the blob wins, key by key, so an operator can still override without a pull request.
    """
    if not isinstance(settings, Mapping) or set(settings) - {"feature_settings", "platform_access", "safe_fetch_worker"}:
        raise ValueError("environment settings may only define feature_settings, platform_access and safe_fetch_worker")
    merged = dict(configuration)
    for name in ("feature_settings", "platform_access", "safe_fetch_worker"):
        base, override = settings.get(name), configuration.get(name)
        if base is None:
            continue
        if override is None:
            merged[name] = base
        elif name != "platform_access" and isinstance(base, Mapping) and isinstance(override, Mapping):
            merged[name] = {**base, **override}
    return merged


def feature_settings_inputs(configuration: Mapping[str, Any]) -> dict[str, Any]:
    """Validate the closed per-environment feature switches and Founder identities (WC137-R001, R002)."""
    inputs: dict[str, Any] = {}
    settings = configuration.get("feature_settings")
    if settings is not None:
        if not isinstance(settings, Mapping) or set(settings) - set(FEATURE_SETTING_TYPES):
            raise ValueError("feature_settings fields are closed: " + ", ".join(sorted(FEATURE_SETTING_TYPES)))
        for name, value in settings.items():
            allowed = FEATURE_SETTING_TYPES[name]
            if isinstance(allowed, (AdapterList, BoundedInt, WordList, PatternList, PatternString, TrialModel)):
                valid, expected = allowed.valid(value), allowed.expected()
            else:
                if allowed is bool:
                    valid = isinstance(value, bool)
                elif allowed is int:
                    valid = isinstance(value, int) and not isinstance(value, bool) and value >= 0
                else:
                    valid = isinstance(value, str) and value in allowed
                expected = (
                    "a boolean"
                    if allowed is bool
                    else "a whole number of at least 0"
                    if allowed is int
                    else "one of " + ", ".join(allowed)
                )
            if not valid:
                raise ValueError(f"feature_settings.{name} must be {expected}")
        inputs["feature_settings"] = dict(settings)
    access = configuration.get("platform_access")
    if access is not None:
        founders = access.get("founders") if isinstance(access, Mapping) and set(access) <= {"founders"} else None
        if not isinstance(founders, list) or not founders:
            raise ValueError("platform_access must be a closed object with a non-empty founders list")
        seen: set[str] = set()
        for founder in founders:
            if (
                not isinstance(founder, Mapping)
                or set(founder) - {"email", "subject", "rebind_on_start"}
                or not isinstance(founder.get("email"), str)
                or FOUNDER_EMAIL.fullmatch(founder["email"]) is None
                or (
                    founder.get("subject") is not None
                    and (not isinstance(founder["subject"], str) or FOUNDER_SUBJECT.fullmatch(founder["subject"]) is None)
                )
                or (founder.get("rebind_on_start") is not None and not isinstance(founder["rebind_on_start"], bool))
                or (founder.get("rebind_on_start") is True and founder.get("subject") is not None)
                or founder["email"] in seen
            ):
                raise ValueError(
                    "every Founder needs a unique lower-case email, an optional safe identity-provider subject, "
                    "and an optional boolean rebind_on_start that cannot be combined with a subject"
                )
            seen.add(founder["email"])
        inputs["platform_access"] = {"founders": [dict(founder) for founder in founders]}
    return inputs


def temporal_cloud_inputs(environment: str, configuration: Mapping[str, Any]) -> dict[str, Any]:
    """Validate the non-secret Temporal Cloud connection for UAT (WC219-R051); the certificate and key live only in the Key Vault."""
    block = configuration.get("temporal_cloud")
    if block is None:
        return {}
    fields = {"enabled", "namespace", "address", "retention_days", "cost_premise_accepted", "credentials_in_vault"}
    if not isinstance(block, Mapping) or set(block) - fields:
        raise ValueError("temporal_cloud fields are closed: " + ", ".join(sorted(fields)))
    for name in ("enabled", "cost_premise_accepted", "credentials_in_vault"):
        if name in block and not isinstance(block[name], bool):
            raise ValueError(f"temporal_cloud.{name} must be a boolean")
    retention = block.get("retention_days", 7)
    if not BoundedInt(1, 90).valid(retention):
        raise ValueError("temporal_cloud.retention_days must be a whole number from 1 to 90")
    if block.get("enabled") is True:
        if environment != "uat":
            raise ValueError("temporal_cloud is wired for UAT only")
        namespace, address = block.get("namespace"), block.get("address")
        if not isinstance(namespace, str) or re.fullmatch(r"[a-z0-9][a-z0-9-]{0,38}[.][a-z0-9]{5,}", namespace) is None:
            raise ValueError("temporal_cloud.namespace must look like name.accountid")
        if not isinstance(address, str) or re.fullmatch(r"[a-z0-9.-]+[.]tmprl[.]cloud:7233", address) is None:
            raise ValueError("temporal_cloud.address must end .tmprl.cloud:7233")
        if block.get("cost_premise_accepted") is not True or block.get("credentials_in_vault") is not True:
            raise ValueError(
                "temporal_cloud stays off until the cost premise is accepted and the credentials are in the Key Vault"
            )
    return {"temporal_cloud": dict(block)}


SAFE_FETCH_PUBLIC_KEY = re.compile(r"-----BEGIN PUBLIC KEY-----\n[A-Za-z0-9+/=\n]{40,200}-----END PUBLIC KEY-----\n?")


def safe_fetch_worker_inputs(environment: str, configuration: Mapping[str, Any]) -> dict[str, Any]:
    """Validate the non-secret block that wires the DMA safe-fetch worker for Demo (WC220-R067); the caller private key lives only in the Key Vault.

    The block stays off unless it says so, and turning it on needs the caller public key (configuration, not a secret) and the statement that the
    caller private key is already in the Key Vault. The worker runs from the Digital Marketing adapter's release image, so there is no image field.
    It also needs the fetch environment, which the foundation creates only when dma_fetch_worker_enabled is on; the module refuses the plan without it.
    """
    block = configuration.get("safe_fetch_worker")
    if block is None:
        return {}
    fields = {"enabled", "caller_public_key_pem", "private_key_in_vault"}
    if not isinstance(block, Mapping) or set(block) - fields:
        raise ValueError("safe_fetch_worker fields are closed: " + ", ".join(sorted(fields)))
    for name in ("enabled", "private_key_in_vault"):
        if name in block and not isinstance(block[name], bool):
            raise ValueError(f"safe_fetch_worker.{name} must be a boolean")
    if block.get("enabled") is True:
        if environment != "demo":
            raise ValueError("safe_fetch_worker is wired for Demo only")
        key = block.get("caller_public_key_pem")
        if not isinstance(key, str) or SAFE_FETCH_PUBLIC_KEY.fullmatch(key) is None:
            raise ValueError("safe_fetch_worker.caller_public_key_pem must be a PEM public key")
        if block.get("private_key_in_vault") is not True:
            raise ValueError("safe_fetch_worker stays off until the caller private key is in the Key Vault")
    return {"safe_fetch_worker": dict(block)}


def whatsapp_provider_configuration(environment: str, configuration: Mapping[str, Any]) -> dict[str, Any] | None:
    provider = configuration.get("whatsapp_provider")
    if provider is None:
        return None
    if environment != "demo":
        raise ValueError("WhatsApp provider configuration is Demo-only")
    if not isinstance(provider, dict) or set(provider) != {
        "callback_host",
        "secret_versions",
        "authority_reference",
        "verification_enabled",
    }:
        raise ValueError("WhatsApp provider configuration fields are closed")
    host = provider["callback_host"]
    if (
        not isinstance(host, str)
        or len(host) > 253
        or re.fullmatch(r"whatsapp-demo[.](?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}", host) is None
    ):
        raise ValueError("WhatsApp callback host must be the exact dedicated whatsapp-demo hostname")
    authority = provider["authority_reference"]
    if not isinstance(authority, str) or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9:._/-]{0,255}", authority) is None:
        raise ValueError("WhatsApp provider enablement requires an opaque authority reference")
    if type(provider["verification_enabled"]) is not bool:
        raise ValueError("WhatsApp verification_enabled must be a boolean")
    versions = provider["secret_versions"]
    if (
        not isinstance(versions, dict)
        or set(versions)
        not in {
            WHATSAPP_SECRET_NAMES,
            WHATSAPP_SECRET_NAMES | {WHATSAPP_PUBLIC_SUBJECT_KEY_NAME},
        }
        or not all(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{32}", value) for value in versions.values())
    ):
        raise ValueError(
            "WhatsApp requires four pinned provider secret versions, with only the optional "
            "public subject HMAC key permitted in addition"
        )
    vaults = {uri.split("/secrets/", 1)[0] for uri in configuration["key_vault_secret_uris"].values()}
    if vaults != {"https://kv-waooaw-demo.vault.azure.net"}:
        raise ValueError("WhatsApp provider must use the canonical Demo vault")
    scopes = {value.split("/secrets/", 1)[0] for value in configuration["key_vault_secret_resource_ids"].values()}
    if len(scopes) != 1 or not next(iter(scopes)).endswith("/vaults/kv-waooaw-demo"):
        raise ValueError("WhatsApp provider requires a single canonical Demo vault RBAC scope")
    return provider


def whatsapp_provider_inputs(environment: str, configuration: Mapping[str, Any], manifest: Mapping[str, Any]) -> dict[str, Any]:
    provider = whatsapp_provider_configuration(environment, configuration)
    if provider is None:
        return {}
    return {
        "whatsapp_provider": {
            **provider,
            "release_digest": manifest["images"]["business-platform"].split("@", 1)[1],
            "configuration_digest": "sha256:"
            + hashlib.sha256(json.dumps(provider, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
            "catalog_digest": "sha256:"
            + hashlib.sha256(
                (Path(__file__).resolve().parents[1] / "infrastructure/environment-readiness/secret-catalog.json").read_bytes()
            ).hexdigest(),
        }
    }


def whatsapp_monitoring_inputs(environment: str, configuration: Mapping[str, Any], manifest: Mapping[str, Any]) -> dict[str, Any]:
    monitoring = configuration.get("whatsapp_monitoring")
    if monitoring is None:
        return {}
    fields = {
        "workspace_id",
        "action_group_id",
        "approval_reference",
        "query_digest",
        "activation_digest",
        "release_digest",
        "configuration_digest",
        "starts_at",
        "expires_at",
    }
    if environment != "demo" or not isinstance(monitoring, dict) or set(monitoring) != fields:
        raise ValueError("WhatsApp monitoring is a closed Demo-only configuration")
    if not all(isinstance(value, str) for value in monitoring.values()):
        raise ValueError("WhatsApp monitoring fields must be strings")
    workspace = re.fullmatch(
        r"/subscriptions/([0-9a-f-]{36})/resourceGroups/waooaw-demo-rg/providers/"
        r"Microsoft[.]OperationalInsights/workspaces/[A-Za-z0-9_-]+",
        monitoring["workspace_id"],
    )
    group = re.fullmatch(
        r"/subscriptions/([0-9a-f-]{36})/resourceGroups/waooaw-demo-rg/providers/"
        r"Microsoft[.]Insights/actionGroups/[A-Za-z0-9_-]+",
        monitoring["action_group_id"],
    )
    if workspace is None or group is None or workspace[1] != group[1]:
        raise ValueError("WhatsApp monitoring resources must share the canonical Demo subscription/group")
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9:._/-]{0,255}", monitoring["approval_reference"]) is None:
        raise ValueError("WhatsApp monitoring requires an opaque reviewed-plan reference")
    query = Path(__file__).resolve().parents[1] / "infrastructure/operations/wc134-whatsapp-monitor.kql"
    if monitoring["query_digest"] != "sha256:" + hashlib.sha256(query.read_bytes()).hexdigest():
        raise ValueError("WhatsApp monitoring approval must bind the exact repository query")
    if (
        re.fullmatch(r"[0-9a-f]{64}", monitoring["activation_digest"]) is None
        or any(
            re.fullmatch(r"sha256:[0-9a-f]{64}", monitoring[field]) is None
            for field in ("release_digest", "configuration_digest")
        )
        or monitoring["release_digest"] != manifest["images"]["business-platform"].split("@", 1)[1]
    ):
        raise ValueError("WhatsApp monitoring must bind the exact release/configuration/activation digests")
    for field in ("starts_at", "expires_at"):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", monitoring[field]) is None:
            raise ValueError("WhatsApp monitoring requires canonical UTC timestamps")
    starts = parse_lease_timestamp("monitoring.starts_at", monitoring["starts_at"])
    expires = parse_lease_timestamp("monitoring.expires_at", monitoring["expires_at"])
    if starts >= expires:
        raise ValueError("WhatsApp monitoring requires a bounded activation window")
    return {"whatsapp_monitoring": dict(monitoring)}


def parse_key_vault_url(value: Any):
    if not isinstance(value, str):
        return None
    parsed = urlsplit(value)
    valid = (
        parsed.scheme == "https"
        and parsed.hostname is not None
        and re.fullmatch(r"[a-z0-9-]{3,24}[.]vault[.]azure[.]net", parsed.hostname) is not None
        and parsed.username is None
        and parsed.password is None
        and parsed.port is None
        and not parsed.query
        and not parsed.fragment
    )
    return parsed if valid else None


def add_key_vault_references(
    configuration: Mapping[str, Any],
    key_vault_id: str,
    key_vault_uri: str,
    environment: str | None = None,
) -> dict[str, Any]:
    if not key_vault_id.startswith("/subscriptions/") or "/vaults/" not in key_vault_id:
        raise ValueError("key_vault_id must be an Azure Key Vault resource ID")
    parsed_vault_uri = parse_key_vault_url(key_vault_uri)
    if parsed_vault_uri is None or parsed_vault_uri.path != "/":
        raise ValueError("key_vault_uri must be an Azure Key Vault URI")
    values = dict(configuration)
    values["key_vault_secret_uris"] = {
        member: f"{key_vault_uri}secrets/{'professional-runtime' if member == DMA_MEMBER else member}"
        for member in RELEASE_MEMBERS
    }
    values["key_vault_secret_resource_ids"] = {
        member: f"{key_vault_id}/secrets/{'professional-runtime' if member == DMA_MEMBER else member}"
        for member in RELEASE_MEMBERS
    }
    if environment in {"demo", "uat"}:
        database_secret_names = {
            principal: secret_name
            for principal, secret_name in DATABASE_SECRET_NAMES.items()
            if environment == "demo" or principal not in {"temporal", "temporal-migration"}
        }
        values["database_secret_uris"] = {
            principal: f"{key_vault_uri}secrets/{secret_name}" for principal, secret_name in database_secret_names.items()
        }
        values["database_secret_resource_ids"] = {
            principal: f"{key_vault_id}/secrets/{secret_name}" for principal, secret_name in database_secret_names.items()
        }
    return values


def create_inputs(
    environment: str,
    manifest: Mapping[str, Any],
    configuration: Mapping[str, Any],
    ghcr_packages_public_verified: bool,
    current_time: datetime | None = None,
    image_registry_server: str = "",
    image_pull_identity_id: str = "",
) -> dict[str, Any]:
    violations = validate_registry_manifest(manifest)
    if violations:
        raise ValueError("invalid release manifest: " + ", ".join(violations))
    if environment not in {"demo", "uat", "prod"}:
        raise ValueError("environment must be demo, uat, or prod")
    if configuration.get("whatsapp_provider") is not None and environment != "demo":
        raise ValueError("WhatsApp provider configuration is Demo-only")
    configured_settings = configuration.get("feature_settings")
    if (
        environment == "prod"
        and isinstance(configured_settings, Mapping)
        and NON_PRODUCTION_FEATURE_SETTINGS & set(configured_settings)
    ):
        raise ValueError(
            "feature_settings "
            + ", ".join(sorted(NON_PRODUCTION_FEATURE_SETTINGS & set(configured_settings)))
            + " exist only for Demo and UAT"
        )
    if (
        environment == "prod"
        and isinstance(configured_settings, Mapping)
        and configured_settings.get("dma_media_uploads_enabled") is True
    ):
        raise ValueError("feature_settings.dma_media_uploads_enabled stays off in Production until hash matching is qualified")
    if (
        environment != "prod"
        and isinstance(configured_settings, Mapping)
        and (
            configured_settings.get("dma_ads_executor_mode") == "LIVE" or configured_settings.get("dma_ads_live_started") is True
        )
    ):
        raise ValueError("feature_settings.dma_ads_executor_mode LIVE and dma_ads_live_started exist only for Production")
    if not ghcr_packages_public_verified:
        raise ValueError("anonymous digest pulls must be verified for all exact-seven GHCR packages")
    secret_uris = configuration.get("key_vault_secret_uris")
    if not isinstance(secret_uris, Mapping) or set(secret_uris) != RELEASE_MEMBERS:
        raise ValueError("key_vault_secret_uris must contain exactly the seven release members")
    if not all(
        (parsed := parse_key_vault_url(value)) is not None and re.fullmatch(r"/secrets/[^/]+", parsed.path) is not None
        for value in secret_uris.values()
    ):
        raise ValueError("every Key Vault runtime reference must be a versionless secret URI")
    secret_resource_ids = configuration.get("key_vault_secret_resource_ids")
    if not isinstance(secret_resource_ids, Mapping) or set(secret_resource_ids) != RELEASE_MEMBERS:
        raise ValueError("key_vault_secret_resource_ids must contain exactly the seven release members")
    if not all(
        isinstance(value, str) and value.startswith("/subscriptions/") and "/secrets/" in value
        for value in secret_resource_ids.values()
    ):
        raise ValueError("every Key Vault RBAC scope must be a secret resource ID")
    database_secret_uris = configuration.get("database_secret_uris")
    database_secret_resource_ids = configuration.get("database_secret_resource_ids")
    if environment in {"demo", "uat"}:
        expected_database_principals = set(DATABASE_SECRET_NAMES) - (
            {"temporal", "temporal-migration"} if environment == "uat" else set()
        )
        if not isinstance(database_secret_uris, Mapping) or set(database_secret_uris) != expected_database_principals:
            raise ValueError("database_secret_uris must contain the exact persistent-state principals")
        if not all(
            (parsed := parse_key_vault_url(value)) is not None and re.fullmatch(r"/secrets/[^/]+", parsed.path) is not None
            for value in database_secret_uris.values()
        ):
            raise ValueError("every database credential must be a versionless Key Vault secret URI")
        if (
            not isinstance(database_secret_resource_ids, Mapping)
            or set(database_secret_resource_ids) != expected_database_principals
            or not all(
                isinstance(value, str) and value.startswith("/subscriptions/") and "/secrets/" in value
                for value in database_secret_resource_ids.values()
            )
        ):
            raise ValueError("every database credential requires an exact Key Vault RBAC scope")
    dma_admission_content_digest = configuration.get("dma_admission_content_digest")
    if (
        not isinstance(dma_admission_content_digest, str)
        or re.fullmatch(r"sha256:[0-9a-f]{64}", dma_admission_content_digest) is None
    ):
        raise ValueError("dma_admission_content_digest must be an immutable sha256 digest")
    for field in ("planned_incremental_monthly_cost_inr", "cumulative_one_time_cost_inr"):
        value = configuration.get(field)
        if not isinstance(value, int | float) or value < 0:
            raise ValueError(f"{field} must be a nonnegative accepted INR value")

    if bool(image_registry_server) != bool(image_pull_identity_id):
        raise ValueError("image registry server and pull identity must be provided together")
    image_digests = dict(manifest["images"])
    if image_registry_server:
        if (
            re.fullmatch(rf"acrwaooaw{environment}[0-9a-f]{{6}}[.]azurecr[.]io", image_registry_server) is None
            or re.fullmatch(
                rf"/subscriptions/[0-9a-f-]{{36}}/resourceGroups/waooaw-{environment}-rg/providers/"
                rf"Microsoft[.]ManagedIdentity/userAssignedIdentities/id-waooaw-{environment}-image-pull",
                image_pull_identity_id,
            )
            is None
        ):
            raise ValueError("image registry must be the environment ACR with its image-pull identity")

    inputs: dict[str, Any] = {
        "dma_admission_content_digest": dma_admission_content_digest,
        "ghcr_packages_public": True,
        "image_digests": image_digests,
        "key_vault_secret_uris": dict(secret_uris),
        "key_vault_secret_resource_ids": dict(secret_resource_ids),
    }
    inputs.update(whatsapp_provider_inputs(environment, configuration, manifest))
    inputs.update(whatsapp_monitoring_inputs(environment, configuration, manifest))
    inputs.update(feature_settings_inputs(configuration))
    inputs.update(temporal_cloud_inputs(environment, configuration))
    inputs.update(safe_fetch_worker_inputs(environment, configuration))
    if "graph_api_version" not in inputs.get("feature_settings", {}):
        raise ValueError("feature_settings.graph_api_version is required for every environment")
    if image_registry_server:
        inputs["image_registry_server"] = image_registry_server
        inputs["image_pull_identity_id"] = image_pull_identity_id
    if environment in {"demo", "uat"}:
        missing = sorted(field for field in LEASE_FIELDS if not configuration.get(field))
        if missing:
            raise ValueError("missing lease fields: " + ", ".join(missing))
        validate_active_lease(configuration, current_time or datetime.now(timezone.utc))
        if "whatsapp_monitoring" in inputs:
            monitoring = inputs["whatsapp_monitoring"]
            lease_start = parse_lease_timestamp("lease_issued_at", configuration["lease_issued_at"])
            lease_end = parse_lease_timestamp("lease_expires_at", configuration["lease_expires_at"])
            monitor_start = parse_lease_timestamp("monitoring.starts_at", monitoring["starts_at"])
            monitor_end = parse_lease_timestamp("monitoring.expires_at", monitoring["expires_at"])
            if monitor_start < lease_start or monitor_end > lease_end:
                raise ValueError("WhatsApp monitoring window must be contained in the active workload lease")
        inputs.update({field: configuration[field] for field in LEASE_FIELDS})
        inputs["lease_revoked_at"] = configuration.get("lease_revoked_at")
        inputs["database_secret_uris"] = dict(database_secret_uris)
        inputs["database_secret_resource_ids"] = dict(database_secret_resource_ids)
    else:
        for field in ("ce_min_replicas", "pr_min_replicas"):
            value = configuration.get(field)
            if not isinstance(value, int) or value <= 0:
                raise ValueError(f"{field} must be an accepted positive integer")
            inputs[field] = value
    return inputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--configuration", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--key-vault-id")
    parser.add_argument("--key-vault-uri")
    parser.add_argument("--ghcr-packages-public-verified", action="store_true")
    parser.add_argument("--image-registry-server", default="")
    parser.add_argument("--image-pull-identity-id", default="")
    parser.add_argument("--environment-settings", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    configuration = json.loads(args.configuration.read_text(encoding="utf-8"))
    if args.environment_settings is not None:
        configuration = merge_environment_settings(
            configuration, json.loads(args.environment_settings.read_text(encoding="utf-8"))
        )
    if bool(args.key_vault_id) != bool(args.key_vault_uri):
        parser.error("--key-vault-id and --key-vault-uri must be provided together")
    if args.key_vault_id:
        configuration = add_key_vault_references(
            configuration,
            args.key_vault_id,
            args.key_vault_uri,
            args.environment,
        )
    inputs = create_inputs(
        args.environment,
        manifest,
        configuration,
        args.ghcr_packages_public_verified,
        image_registry_server=args.image_registry_server,
        image_pull_identity_id=args.image_pull_identity_id,
    )
    args.output.write_text(json.dumps(inputs, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

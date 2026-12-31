"""WC212-R003: the DMA mesh settings machinery - closed value kinds, module variable, runtime maps, default-off values."""

# Implements: architecture/reference/components/dma-mesh-implementation-start-here.md section 5 - Settings And Switches
# Constitutional basis: C-059, C-071

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from goal006_deployment_inputs import (
    DMA_FEATURE_SETTING_TYPES,
    DMA_OBSERVATION_SOURCES,
    FEATURE_SETTING_TYPES,
    feature_settings_inputs,
)

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "infrastructure/terraform/phase2/modules/workload"
FEATURE_SETTINGS_TF = (MODULE / "feature-settings.tf").read_text(encoding="utf-8")
MAIN_TF = (MODULE / "main.tf").read_text(encoding="utf-8")
ENVIRONMENT_ROOTS = ("demo", "uat", "prod")
# Launch defaults of the packs; every other key is false or an empty list.
LAUNCH_DEFAULTS = {
    "dma_approval_window_hours": 24,
    "dma_approval_long_window_hours": 72,
    "dma_daily_cap_instagram": 2,
    "dma_daily_cap_facebook": 1,
    "dma_daily_cap_google": 1,
    "dma_publish_quiet_window": "22:00-08:00",
    "dma_post_gap_minutes": 30,
    "dma_retry_delay_minutes": 5,
    "dma_languages": ["en-IN"],
    # WC-219 (W2): the closed models and the vendor refuse by default; the tolerance is zero.
    "dma_boost_wallet_model": "UNDECIDED",
    "dma_website_hosting_model": "UNDECIDED",
    "dma_media_image_vendor": "NONE",
    "dma_ads_spend_tolerance_minor": 0,
}
# WC-216 (WC216-R043): the business's time zone has no default anywhere; its module declaration carries no default value.
# WC-219: the ads mode has none either; absent, the ads path refuses.
SCHEDULE_WITHOUT_DEFAULT = {"dma_schedule_time_zone": "string", "dma_ads_executor_mode": "string"}


def _variable_object() -> str:
    start = FEATURE_SETTINGS_TF.index('variable "feature_settings"')
    return FEATURE_SETTINGS_TF[start : FEATURE_SETTINGS_TF.index("default = {}", start)]


def _runtime_block(service: str) -> str:
    start = FEATURE_SETTINGS_TF.index(f'"{service}" = ')
    return FEATURE_SETTINGS_TF[start : start + 4000]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("dma_tool_loop_skills", []),
        ("dma_tool_loop_skills", ["MARKET_RESEARCH_AND_MATURITY"]),
        ("dma_observation_sources", list(DMA_OBSERVATION_SOURCES)),
        ("dma_languages", ["en-IN", "mr-IN"]),
        ("dma_approval_window_hours", 72),
        ("dma_daily_cap_instagram", 0),
        ("dma_publish_quiet_window", "22:00-08:00"),
        ("dma_skill_completion_enabled", True),
    ],
)
def test_the_new_closed_value_kinds_accept_valid_values(key: str, value: Any) -> None:
    assert feature_settings_inputs({"feature_settings": {key: value}}) == {"feature_settings": {key: value}}


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("dma_tool_loop_skills", ["market_research"]),
        ("dma_tool_loop_skills", ["ABC", "ABC"]),
        ("dma_tool_loop_skills", "ABC"),
        ("dma_observation_sources", ["google.business_profile"]),
        ("dma_observation_sources", ["site.audit", "site.audit"]),
        ("dma_languages", ["fr-FR"]),
        ("dma_approval_window_hours", 0),
        ("dma_approval_window_hours", 169),
        ("dma_daily_cap_facebook", 11),
        ("dma_daily_cap_instagram", True),
        ("dma_retry_delay_minutes", 0),
        ("dma_publish_quiet_window", "22:00"),
        ("dma_publish_quiet_window", "24:00-08:00"),
        ("dma_skill_completion_enabled", "true"),
    ],
)
def test_the_new_closed_value_kinds_refuse_everything_else(key: str, value: Any) -> None:
    with pytest.raises(ValueError, match=key):
        feature_settings_inputs({"feature_settings": {key: value}})


def test_unverified_observation_sources_are_never_selectable() -> None:
    """The source list is the verified set only (pack C section 4, GC-R013)."""
    assert set(DMA_OBSERVATION_SOURCES) == {"youtube.public", "instagram.connected_media", "google.place_public", "site.audit"}


def test_every_dma_key_is_in_the_module_variable_with_its_default() -> None:
    variable = _variable_object()
    declared = dict(re.findall(r"^\s+(dma_[a-z_]+)\s+= optional\((.+)\)$", variable, re.MULTILINE))
    assert set(declared) == set(DMA_FEATURE_SETTING_TYPES)
    for key, declaration in declared.items():
        if key in SCHEDULE_WITHOUT_DEFAULT:
            assert declaration == SCHEDULE_WITHOUT_DEFAULT[key], key
        elif key in LAUNCH_DEFAULTS:
            expected = json.dumps(LAUNCH_DEFAULTS[key])
            assert declaration.endswith(expected), key
        elif declaration.startswith("list("):
            assert declaration.endswith("[]"), key
        else:
            assert declaration == "bool, false", key


def test_every_dma_key_reaches_a_service_through_a_runtime_map() -> None:
    runtime = FEATURE_SETTINGS_TF[FEATURE_SETTINGS_TF.index("feature_settings_runtime = {") :]
    for key in DMA_FEATURE_SETTING_TYPES:
        assert f"var.feature_settings.{key}" in runtime, key
    for service in ("professional-runtime", "ai-runtime"):
        assert f'local.feature_settings_runtime["{service}"]' in MAIN_TF
    assert "SkillEngine__SkillCompletionEnabled" in _runtime_block("business-platform")
    assert "DMA_CREDIT_ESTIMATE_ENABLED" in _runtime_block("billing-engine")


def test_no_key_is_enabled_by_the_machinery_itself() -> None:
    """Demo, UAT and Production carry no DMA value until the Founder authorizes one in a pull request.

    WC-213 adds the one required non-DMA key, graph_api_version, to every environment (Founder direction 2026-12-10).
    The exceptions are Demo's dma_skill_completion_enabled, authorised by the Founder on 2026-12-21 ("Terraform ... what was reason for you -
    waiting on me?"): the AI Runtime reads DMA_SKILL_COMPLETION_ENABLED from its environment only, so without it a release turns the model path off;
    and Demo's dma_context_read_enabled, authorised by the Founder on 2026-12-31 ("Approve the consolidated business capability configuration
    recommended in #789 ... You are authorized to prepare the minimal Demo-only configuration PR for enabling context read"): the professional reads what
    the platform knows about the business, which independent professional-intelligence testing needs.
    """
    for environment in ("uat", "prod"):
        settings = json.loads((ROOT / f"infrastructure/platform-settings/{environment}.json").read_text())
        assert not [key for key in settings.get("feature_settings", {}) if key.startswith("dma_")], environment
        assert settings == {"feature_settings": {"graph_api_version": settings["feature_settings"]["graph_api_version"]}}
    for environment in ENVIRONMENT_ROOTS:
        variables = (ROOT / f"infrastructure/terraform/phase2/environments/{environment}/workload/variables.tf").read_text()
        assert re.search(r'variable "feature_settings" \{[^}]*type\s+= any', variables, re.DOTALL), environment


def test_demo_turns_on_only_the_founder_authorised_dma_keys() -> None:
    demo = json.loads((ROOT / "infrastructure/platform-settings/demo.json").read_text())["feature_settings"]
    assert {key: value for key, value in demo.items() if key.startswith("dma_")} == {
        "dma_skill_completion_enabled": True,
        "dma_context_read_enabled": True,
    }
    for environment in ("uat", "prod"):
        committed = json.loads((ROOT / f"infrastructure/platform-settings/{environment}.json").read_text())["feature_settings"]
        assert "dma_skill_completion_enabled" not in committed and not [key for key in committed if key.startswith("dma_")]


@pytest.mark.parametrize(
    "trial_model",
    [
        {
            "provider": "google",
            "model": "gemini-flash-lite-latest",
            "tier": "MID",
            "input_paise_per_million": 2600,
            "output_paise_per_million": 21200,
        },
        {},
    ],
)
def test_trial_model_accepts_a_complete_value_or_none(trial_model: dict[str, Any]) -> None:
    assert (
        feature_settings_inputs({"feature_settings": {"trial_model": trial_model}})["feature_settings"]["trial_model"]
        == trial_model
    )


@pytest.mark.parametrize(
    "trial_model",
    [
        {"provider": "mystery", "model": "m", "input_paise_per_million": 1, "output_paise_per_million": 1},
        {"provider": "google", "model": "-bad model", "input_paise_per_million": 1, "output_paise_per_million": 1},
        {"provider": "google", "model": "m", "input_paise_per_million": 0, "output_paise_per_million": 1},
        {"provider": "google", "model": "m", "input_paise_per_million": -1, "output_paise_per_million": 1},
        {"provider": "google", "model": "m", "input_paise_per_million": 1.5, "output_paise_per_million": 1},
        {"provider": "google", "input_paise_per_million": 1, "output_paise_per_million": 1},
        {"model": "m"},
        {"provider": "google", "model": "m", "input_paise_per_million": 1, "output_paise_per_million": 1, "extra": "x"},
        "google",
    ],
)
def test_trial_model_refuses_partial_or_malformed_values(trial_model: Any) -> None:
    with pytest.raises(ValueError, match="trial_model"):
        feature_settings_inputs({"feature_settings": {"trial_model": trial_model}})


@pytest.mark.parametrize("seconds", [0, 21, True, "12"])
def test_trial_reader_timeout_stays_within_one_to_twenty(seconds: Any) -> None:
    with pytest.raises(ValueError, match="trial_reader_timeout_seconds"):
        feature_settings_inputs({"feature_settings": {"trial_reader_timeout_seconds": seconds}})
    assert feature_settings_inputs({"feature_settings": {"trial_reader_timeout_seconds": 20}})


def test_media_uploads_stay_off_in_production() -> None:
    assert "dma_media_uploads_enabled stays off in Production" in FEATURE_SETTINGS_TF
    assert "dma_media_uploads_enabled" in FEATURE_SETTING_TYPES

"""WC213-R062: the approval window is a closed per-environment setting that Business Platform reads without a built-in default."""

# Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R062
# Constitutional basis: C-059, C-071, ADR-058

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from goal006_deployment_inputs import DMA_FEATURE_SETTING_TYPES, feature_settings_inputs

ROOT = Path(__file__).resolve().parents[2]
FEATURE_SETTINGS_TF = (ROOT / "infrastructure/terraform/phase2/modules/workload/feature-settings.tf").read_text(encoding="utf-8")
OPTIONS_CS = (ROOT / "src/business-platform/Services/RealWork/ApprovalWindowAndNotifier.cs").read_text(encoding="utf-8")
WINDOW_KEYS = ("dma_approval_window_hours", "dma_approval_long_window_hours")


@pytest.mark.parametrize("key", WINDOW_KEYS)
@pytest.mark.parametrize("value", [1, 24, 72, 168])
def test_a_window_of_one_to_168_whole_hours_is_accepted(key: str, value: int) -> None:
    assert feature_settings_inputs({"feature_settings": {key: value}}) == {"feature_settings": {key: value}}


@pytest.mark.parametrize("key", WINDOW_KEYS)
@pytest.mark.parametrize("value", [0, 169, -1, True, "72", 1.5])
def test_anything_else_is_refused_by_name(key: str, value: Any) -> None:
    with pytest.raises(ValueError, match=key):
        feature_settings_inputs({"feature_settings": {key: value}})


def test_the_long_window_is_a_closed_key_with_the_launch_default_and_a_validation() -> None:
    assert "dma_approval_long_window_hours" in DMA_FEATURE_SETTING_TYPES
    assert re.search(r"dma_approval_long_window_hours\s+= optional\(number, 72\)", FEATURE_SETTINGS_TF)
    assert "var.feature_settings.dma_approval_long_window_hours, 1, 168" in FEATURE_SETTINGS_TF


def test_both_windows_reach_business_platform_under_the_names_it_reads() -> None:
    assert "SkillEngine__ApprovalWindowHours" in FEATURE_SETTINGS_TF
    assert "SkillEngine__ApprovalLongWindowHours" in FEATURE_SETTINGS_TF
    assert 'HoursKey = "SkillEngine:ApprovalWindowHours"' in OPTIONS_CS
    assert 'ExtendedHoursKey = "SkillEngine:ApprovalLongWindowHours"' in OPTIONS_CS


def test_business_platform_has_no_built_in_window_and_refuses_to_start_without_one() -> None:
    assert "has no built-in default" in OPTIONS_CS
    assert "ApprovalWindowStartupCheck" in OPTIONS_CS


def test_no_environment_carries_a_window_value_until_the_founder_authorizes_one() -> None:
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((ROOT / f"infrastructure/platform-settings/{environment}.json").read_text(encoding="utf-8"))
        configured = settings.get("feature_settings", {})
        assert not [key for key in configured if key.startswith("dma_approval")], environment

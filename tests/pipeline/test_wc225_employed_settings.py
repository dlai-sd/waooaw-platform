"""WC-225 CS-11: the employed gateway, its adapter list and the allowance estimate are closed, off-by-default, Demo-only settings."""

# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.3 and §8 step 2 (CS-11)
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from goal006_deployment_inputs import feature_settings_inputs

ROOT = Path(__file__).resolve().parents[2]
FEATURE_SETTINGS_TF = (ROOT / "infrastructure/terraform/phase2/modules/workload/feature-settings.tf").read_text(encoding="utf-8")
KEYS = ("employed_adapter_gateway_enabled", "employed_adapters", "offering_usage_estimate_enabled")
ENTRY = {"name": "alpha-adapter", "baseUrl": "https://alpha.internal.example"}


def test_a_stated_gateway_and_adapter_list_are_accepted() -> None:
    settings = {"employed_adapter_gateway_enabled": True, "employed_adapters": [ENTRY], "offering_usage_estimate_enabled": True}
    assert feature_settings_inputs({"feature_settings": settings}) == {"feature_settings": settings}


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("employed_adapter_gateway_enabled", "true"),
        ("offering_usage_estimate_enabled", 1),
        ("employed_adapters", "[]"),
        ("employed_adapters", [{"name": "alpha", "baseUrl": "http://alpha.example"}]),
        ("employed_adapters", [{"name": "Bad Name", "baseUrl": "https://alpha.example"}]),
        ("employed_adapters", [ENTRY, ENTRY]),
        ("employed_adapters", [{"name": "alpha"}]),
        ("employed_adapters", [{**ENTRY, "extra": "x"}]),
    ],
)
def test_anything_else_is_refused_before_terraform(key: str, value: Any) -> None:
    with pytest.raises(ValueError, match=key):
        feature_settings_inputs({"feature_settings": {key: value}})


def test_the_module_declares_each_key_off_or_empty_and_maps_it_to_the_professional_runtime_only() -> None:
    assert re.search(r"employed_adapter_gateway_enabled = optional\(bool, false\)", FEATURE_SETTINGS_TF)
    assert re.search(r"offering_usage_estimate_enabled = optional\(bool, false\)", FEATURE_SETTINGS_TF)
    assert re.search(r"employed_adapters = optional\(list\(object\(\{[^)]*\}\)\), \[\]\)", FEATURE_SETTINGS_TF)
    runtime = FEATURE_SETTINGS_TF[FEATURE_SETTINGS_TF.index("feature_settings_runtime = {") :]
    professional_runtime = runtime[runtime.index('"professional-runtime" = merge') : runtime.index('"ai-runtime" = merge')]
    for variable in ("EMPLOYED_ADAPTER_GATEWAY_ENABLED", "EMPLOYED_ADAPTERS", "OFFERING_USAGE_ESTIMATE_ENABLED"):
        assert runtime.count(variable) == 1 and variable in professional_runtime, variable
    assert "environment == \"demo\"" in FEATURE_SETTINGS_TF


def test_demo_states_all_three_off_and_uat_and_production_carry_none() -> None:
    demo = json.loads((ROOT / "infrastructure/platform-settings/demo.json").read_text())["feature_settings"]
    assert (demo["employed_adapter_gateway_enabled"], demo["employed_adapters"], demo["offering_usage_estimate_enabled"]) == (
        False,
        [],
        False,
    )
    feature_settings_inputs({"feature_settings": demo})
    for environment in ("uat", "prod"):
        committed = json.loads((ROOT / f"infrastructure/platform-settings/{environment}.json").read_text())["feature_settings"]
        assert not [key for key in KEYS if key in committed], environment

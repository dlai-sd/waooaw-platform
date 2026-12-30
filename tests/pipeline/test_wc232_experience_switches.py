"""WC-232: the five activation switches are closed, off-by-default RUNTIME settings read by the web app; none is an authority input."""

# Implements: work-contracts/WC-232-native-ai-customer-experience.md (runtime activation switches)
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
SWITCHES = {
    "wc232_experience_enabled": "WC232_EXPERIENCE_ENABLED",
    "wc232_intent_first_enabled": "WC232_INTENT_FIRST_ENABLED",
    "wc232_retire_legacy_skill_selector": "WC232_RETIRE_LEGACY_SKILL_SELECTOR",
    "wc232_retire_legacy_relationship_body": "WC232_RETIRE_LEGACY_RELATIONSHIP_BODY",
    "wc232_retire_legacy_maturity_score": "WC232_RETIRE_LEGACY_MATURITY_SCORE",
}


def _source_files(base: str, suffixes: tuple[str, ...]) -> list[Path]:
    skipped = {"node_modules", ".next", "bin", "obj"}
    return [p for p in (ROOT / base).rglob("*") if p.is_file() and p.suffix in suffixes and not skipped & set(p.parts)]


@pytest.mark.parametrize("key", SWITCHES)
@pytest.mark.parametrize("value", [True, False])
def test_each_switch_accepts_a_boolean(key: str, value: bool) -> None:
    assert feature_settings_inputs({"feature_settings": {key: value}}) == {"feature_settings": {key: value}}


@pytest.mark.parametrize("key", SWITCHES)
@pytest.mark.parametrize("value", ["true", 1, None, []])
def test_each_switch_refuses_a_non_boolean_by_name(key: str, value: Any) -> None:
    with pytest.raises(ValueError, match=key):
        feature_settings_inputs({"feature_settings": {key: value}})


def test_all_five_together_are_accepted() -> None:
    settings = dict.fromkeys(SWITCHES, True)
    assert feature_settings_inputs({"feature_settings": settings}) == {"feature_settings": settings}


def test_the_module_declares_each_switch_off_and_maps_it_to_the_web_app_only() -> None:
    runtime = FEATURE_SETTINGS_TF[FEATURE_SETTINGS_TF.index("feature_settings_runtime = {") :]
    web = runtime[runtime.index('"web" = merge') : runtime.index('"billing-engine"')]
    for key, env_name in SWITCHES.items():
        assert re.search(rf"\b{key}\s+= optional\(bool, false\)", FEATURE_SETTINGS_TF), key
        assert re.search(rf"\b{env_name}\s+= tostring\(var\.feature_settings\.{key}\)", web), env_name
        assert runtime.count(env_name) == 1, env_name


def test_the_web_app_reads_exactly_these_names_at_request_time() -> None:
    flags = (ROOT / "web/lib/experience/flags.ts").read_text(encoding="utf-8")
    assert sorted(set(re.findall(r"env\.(WC232_[A-Z_]+)", flags))) == sorted(SWITCHES.values())
    for name in SWITCHES.values():
        assert f"env.{name} === 'true'" in flags


def test_no_build_time_switch_names_remain_in_the_web_app() -> None:
    offenders = [
        str(p)
        for p in _source_files("web", (".ts", ".tsx", ".js", ".mjs", ".json", ".yaml", ".yml"))
        if "NEXT_PUBLIC_WC232_" in p.read_text(encoding="utf-8", errors="ignore")
    ]
    assert offenders == []
    for dockerfile in (ROOT / "web").glob("Dockerfile*"):
        assert "NEXT_PUBLIC_WC232_" not in dockerfile.read_text(encoding="utf-8")


DEMO_ACTIVATION = {"wc232_experience_enabled": True, "wc232_intent_first_enabled": True}


@pytest.mark.parametrize("environment", ["demo", "uat", "prod"])
def test_only_demo_activates_the_two_experience_switches_and_no_retirement_switch_is_set(environment: str) -> None:
    committed = json.loads((ROOT / f"infrastructure/platform-settings/{environment}.json").read_text())["feature_settings"]
    carried = {key: value for key, value in committed.items() if key.startswith("wc232_")}
    assert carried == (DEMO_ACTIVATION if environment == "demo" else {}), environment


def test_the_backend_never_reads_a_switch_so_client_visible_configuration_is_not_authority() -> None:
    # Presentation switches are visible to the client; authority is enforced server-side and must never depend on them.
    names = [*SWITCHES.values(), *(key for key in SWITCHES)]
    offenders = []
    for base in ("src/business-platform", "src/professional-runtime"):
        for path in _source_files(base, (".cs", ".py", ".json", ".yaml", ".yml", ".ts")):
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            offenders += [f"{path}:{name}" for name in names if name.lower() in text]
    assert offenders == []

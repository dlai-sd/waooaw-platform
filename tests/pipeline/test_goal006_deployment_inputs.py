from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest

from goal006_deployment_inputs import (
    DATABASE_SECRET_NAMES,
    LEASE_FIELDS,
    add_key_vault_references,
    create_inputs,
    feature_settings_inputs,
    merge_environment_settings,
    whatsapp_monitoring_inputs,
)
from goal006_registry_manifest import RELEASE_MEMBERS

# WC-213: every environment must carry the Graph version; fixtures use a version no real Graph release has.
GRAPH_API_VERSION = "v99.0"


def manifest() -> dict[str, Any]:
    images = {member: f"ghcr.io/dlai-sd/{member}@sha256:{'a' * 64}" for member in RELEASE_MEMBERS}
    return {
        "schema": "waooaw.registry-release/v1",
        "immutable": True,
        "source_commit": "a" * 40,
        "builder_workflow": ".github/workflows/ci.yaml",
        "qualification": {"status": "pass", "github_run_id": "123"},
        "images": images,
        "evidence": {
            member: {
                "scan": {
                    "artifact": f"goal006-scan-{member}",
                    "policy": "fixable-high-critical",
                    "sha256": "b" * 64,
                },
                "sbom": {
                    "artifact": f"goal006-attestation-{member}",
                    "format": "spdx",
                    "oci_subject": images[member],
                    "sha256": "c" * 64,
                },
                "provenance": {
                    "artifact": f"goal006-attestation-{member}",
                    "mode": "max",
                    "oci_subject": images[member],
                    "sha256": "d" * 64,
                },
                "signature": {
                    "artifact": f"goal006-attestation-{member}",
                    "issuer": "github-oidc",
                    "oci_subject": images[member],
                    "sha256": "e" * 64,
                },
            }
            for member in RELEASE_MEMBERS
        },
    }


def configuration(environment: str = "demo") -> dict[str, Any]:
    database_secret_names = {
        principal: secret_name
        for principal, secret_name in DATABASE_SECRET_NAMES.items()
        if environment == "demo" or principal not in {"temporal", "temporal-migration"}
    }
    values: dict[str, Any] = {
        "key_vault_secret_uris": {member: f"https://kv-demo.vault.azure.net/secrets/{member}" for member in RELEASE_MEMBERS},
        "key_vault_secret_resource_ids": {
            member: f"/subscriptions/test/resourceGroups/test/providers/Microsoft.KeyVault/vaults/test/secrets/{member}"
            for member in RELEASE_MEMBERS
        },
        "database_secret_uris": {
            principal: f"https://kv-demo.vault.azure.net/secrets/{secret_name}"
            for principal, secret_name in database_secret_names.items()
        },
        "database_secret_resource_ids": {
            principal: (f"/subscriptions/test/resourceGroups/test/providers/Microsoft.KeyVault/vaults/test/secrets/{secret_name}")
            for principal, secret_name in database_secret_names.items()
        },
        "planned_incremental_monthly_cost_inr": 1000,
        "cumulative_one_time_cost_inr": 1000,
        "dma_admission_content_digest": "sha256:" + "f" * 64,
        "feature_settings": {"graph_api_version": GRAPH_API_VERSION},
    }
    values.update({field: f"accepted-{field}" for field in LEASE_FIELDS})
    values["lease_state"] = "ACTIVE"
    values["lease_issued_at"] = "2026-08-23T12:46:35Z"
    values["lease_expires_at"] = "2099-08-27T12:46:35Z"
    return values


def monitoring_configuration() -> dict[str, Any]:
    prefix = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/waooaw-demo-rg/providers/"
    query = Path(__file__).parents[2] / "infrastructure/operations/wc134-whatsapp-monitor.kql"
    return {
        "workspace_id": prefix + "Microsoft.OperationalInsights/workspaces/law-waooaw-demo-validation",
        "action_group_id": prefix + "Microsoft.Insights/actionGroups/approved-demo-receiver",
        "approval_reference": "test:reviewed-monitor-plan",
        "query_digest": "sha256:" + hashlib.sha256(query.read_bytes()).hexdigest(),
        "activation_digest": "d" * 64,
        "release_digest": "sha256:" + "a" * 64,
        "configuration_digest": "sha256:" + "b" * 64,
        "starts_at": "2026-11-07T09:00:00Z",
        "expires_at": "2026-11-07T09:30:00Z",
    }


def test_monitoring_defaults_off_and_preserves_exact_reviewed_tuple() -> None:
    values = configuration()
    assert "whatsapp_monitoring" not in create_inputs("demo", manifest(), values, True)
    values["whatsapp_monitoring"] = monitoring_configuration()
    inputs = create_inputs("demo", manifest(), values, True)
    assert inputs["whatsapp_monitoring"] == values["whatsapp_monitoring"]
    assert "whatsapp_provider" not in inputs


@pytest.mark.parametrize("environment", ["uat", "prod"])
def test_monitoring_does_not_admit_other_environments(environment: str) -> None:
    with pytest.raises(ValueError, match="Demo-only"):
        whatsapp_monitoring_inputs(environment, {"whatsapp_monitoring": monitoring_configuration()}, manifest())


@pytest.mark.parametrize(
    "field,value",
    [
        ("approval_reference", ""),
        ("query_digest", "sha256:" + "0" * 64),
        ("release_digest", "sha256:" + "c" * 64),
        ("configuration_digest", "latest"),
        ("activation_digest", "opaque-activation-reference"),
        ("starts_at", "2026-11-07T09:00:00"),
        ("starts_at", "2026-13-07T09:00:00Z"),
        ("expires_at", "2026-11-07T09:00:00Z"),
        ("workspace_id", "/unrelated/workspace"),
        ("action_group_id", "/unrelated/receiver"),
        ("activation_digest", None),
    ],
)
def test_monitoring_rejects_invalid_plan_before_terraform(field: str, value: Any) -> None:
    monitoring = monitoring_configuration()
    monitoring[field] = value
    with pytest.raises(ValueError):
        whatsapp_monitoring_inputs("demo", {"whatsapp_monitoring": monitoring}, manifest())


def test_monitoring_rejects_unknown_fields_and_cross_subscription_receiver() -> None:
    monitoring = monitoring_configuration()
    monitoring["phone_number"] = "not-an-approved-field"
    with pytest.raises(ValueError, match="closed"):
        whatsapp_monitoring_inputs("demo", {"whatsapp_monitoring": monitoring}, manifest())
    del monitoring["phone_number"]
    monitoring["action_group_id"] = monitoring["action_group_id"].replace(
        "00000000-0000-0000-0000-000000000001", "00000000-0000-0000-0000-000000000002"
    )
    with pytest.raises(ValueError, match="subscription/group"):
        whatsapp_monitoring_inputs("demo", {"whatsapp_monitoring": monitoring}, manifest())


@pytest.mark.parametrize(
    "field,value",
    [
        ("starts_at", "2025-11-07T09:00:00Z"),
        ("expires_at", "2100-11-07T09:30:00Z"),
    ],
)
def test_monitoring_window_cannot_extend_workload_lease(field: str, value: str) -> None:
    values = configuration()
    monitoring = monitoring_configuration()
    monitoring[field] = value
    values["whatsapp_monitoring"] = monitoring
    with pytest.raises(ValueError, match="contained"):
        create_inputs("demo", manifest(), values, True)


def test_monitoring_rule_uses_exact_machine_observation_and_existing_receiver() -> None:
    root = Path(__file__).parents[2]
    query = (root / "infrastructure/operations/wc134-whatsapp-monitor.kql").read_text()
    rule = (root / "infrastructure/terraform/phase2/modules/workload/whatsapp-monitoring.tf").read_text()
    entry = (root / "infrastructure/terraform/phase2/environments/demo/workload/main.tf").read_text()
    for field in ("activationDigest", "releaseDigest", "configurationDigest"):
        assert "Observation." + field in query
    assert 'Observation.kind == "HEARTBEAT"' in query
    assert "ObservedAt >= ago(2m) and ObservedAt <= now()" in query
    assert "now() >= StartsAt + 2m and Heartbeats == 0" in query
    assert "now() >= StartsAt and now() < ExpiresAt" in query
    assert "OPERATIONS_HEARTBEAT_MISSING" in query
    assert "var.workload_enabled && var.whatsapp_monitoring != null ? 1 : 0" in rule
    assert "evaluation_frequency" in rule and '"PT5M"' in rule
    assert "action_groups = [var.whatsapp_monitoring.action_group_id]" in rule
    assert 'resource "azurerm_monitor_action_group"' not in rule
    assert "whatsapp_monitoring" in entry
    assert "log_analytics_workspace_id" in entry


@pytest.mark.parametrize("environment", ["demo", "uat"])
def test_nonproduction_inputs_require_lease_and_preserve_exact_tuple(environment: str) -> None:
    inputs = create_inputs(
        environment,
        manifest(),
        configuration(environment),
        True,
        current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
    )
    assert set(inputs["image_digests"]) == RELEASE_MEMBERS
    assert inputs["lease_state"] == "ACTIVE"
    assert inputs["ghcr_packages_public"] is True
    assert "whatsapp_provider" not in inputs
    assert inputs["feature_settings"] == {"graph_api_version": GRAPH_API_VERSION} and "platform_access" not in inputs


def configured(environment: str, **fields: Any) -> dict[str, Any]:
    values = configuration(environment)
    values.update(fields)
    if isinstance(fields.get("feature_settings"), dict):
        values["feature_settings"] = {"graph_api_version": GRAPH_API_VERSION, **fields["feature_settings"]}
    return values


def test_feature_settings_and_founders_pass_through_unchanged_for_any_environment() -> None:
    settings = {
        "workbench_enabled": True,
        "wallet_authority": "SHADOW",
        "trial_identity_binding_mode": "RECORD",
        "whatsapp_stop_acknowledgement_enabled": True,
    }
    access = {
        "founders": [
            {"email": "founder@example.org", "subject": "a1b2c3d4-e5f6"},
            {"email": "second@example.org", "rebind_on_start": True},
        ]
    }
    for environment in ("demo", "uat", "prod"):
        inputs = create_inputs(
            environment,
            manifest(),
            configured(environment, feature_settings=settings, platform_access=access, ce_min_replicas=1, pr_min_replicas=1),
            True,
            current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
        )
        assert inputs["feature_settings"] == {**settings, "graph_api_version": GRAPH_API_VERSION}
        assert inputs["platform_access"] == access


@pytest.mark.parametrize("environment", ["demo", "uat"])
def test_acceptance_synthetic_tenants_setting_is_available_for_demo_and_uat(environment: str) -> None:
    inputs = create_inputs(
        environment,
        manifest(),
        configured(environment, feature_settings={"acceptance_synthetic_tenants_enabled": True}),
        True,
        current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
    )
    assert inputs["feature_settings"] == {"acceptance_synthetic_tenants_enabled": True, "graph_api_version": GRAPH_API_VERSION}


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("acceptance_synthetic_tenants_enabled", True),
        ("acceptance_synthetic_tenants_enabled", False),
        ("acceptance_synthetic_whatsapp_messages_per_minute", 60),
        ("acceptance_synthetic_whatsapp_messages_per_minute", 0),
    ],
)
def test_acceptance_synthetic_tenants_setting_is_rejected_for_production_before_terraform(key: str, value: object) -> None:
    with pytest.raises(ValueError, match="exist only for Demo and UAT"):
        create_inputs(
            "prod",
            manifest(),
            configured(
                "prod",
                feature_settings={key: value},
                ce_min_replicas=1,
                pr_min_replicas=1,
            ),
            True,
            current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
        )


def test_acceptance_synthetic_tenants_setting_must_be_a_boolean() -> None:
    with pytest.raises(ValueError, match="acceptance_synthetic_tenants_enabled must be a boolean"):
        create_inputs(
            "demo",
            manifest(),
            configured("demo", feature_settings={"acceptance_synthetic_tenants_enabled": "true"}),
            True,
            current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
        )


@pytest.mark.parametrize(
    "fields",
    [
        {"feature_settings": {"unknown_flag": True}},
        {"feature_settings": {"workbench_enabled": "true"}},
        {"feature_settings": {"wallet_authority": "AUTO"}},
        {"feature_settings": {"trial_identity_binding_mode": "record"}},
        {"feature_settings": ["workbench_enabled"]},
        {"platform_access": {"founders": []}},
        {"platform_access": {"founders": [{"email": "Founder@Example.org"}]}},
        {"platform_access": {"founders": [{"email": "a@example.org"}, {"email": "a@example.org"}]}},
        {"platform_access": {"founders": [{"email": "a@example.org", "subject": "short"}]}},
        {"platform_access": {"founders": [{"email": "a@example.org", "role": "founder"}]}},
        {"platform_access": {"founders": [{"email": "a@example.org", "rebind_on_start": "true"}]}},
        {"platform_access": {"founders": [{"email": "a@example.org", "subject": "a1b2c3d4-e5f6", "rebind_on_start": True}]}},
        {"platform_access": {"admins": [{"email": "a@example.org"}]}},
        {"feature_settings": {"employment_protocol_rollback_epoch": -1}},
        {"feature_settings": {"employment_protocol_rollback_epoch": True}},
        {"feature_settings": {"employment_protocol_enabled": "true"}},
    ],
)
def test_invalid_feature_settings_or_founders_fail_before_terraform(fields: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        create_inputs(
            "demo", manifest(), configured("demo", **fields), True, current_time=datetime(2026, 8, 25, tzinfo=timezone.utc)
        )


def test_wc170_employment_activation_settings_pass_through_for_demo() -> None:
    settings = {
        "employment_protocol_enabled": True,
        "employment_protocol_rollback_epoch": 2,
        "web_conversation_enabled": True,
    }
    inputs = create_inputs(
        "demo",
        manifest(),
        configured("demo", feature_settings=settings),
        True,
        current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
    )
    assert inputs["feature_settings"] == {**settings, "graph_api_version": GRAPH_API_VERSION}


SETTINGS_DIR = Path(__file__).resolve().parents[2] / "infrastructure" / "platform-settings"


@pytest.mark.parametrize("value", ["v27.0", "v9.1", "v21.0", "v99.10"])
def test_graph_api_version_accepts_only_well_formed_versions(value: str) -> None:
    # Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R001
    assert feature_settings_inputs({"feature_settings": {"graph_api_version": value}})["feature_settings"] == {
        "graph_api_version": value
    }


@pytest.mark.parametrize(
    "value", ["27.0", "v27", "../evil", "", True, 27.0, None, " v27.0", "v27.0 ", "v27.0\n", "v100.0", "v27.0/x", "V27.0"]
)
def test_graph_api_version_rejects_everything_else(value: Any) -> None:
    # Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R001
    with pytest.raises(ValueError, match="graph_api_version"):
        feature_settings_inputs({"feature_settings": {"graph_api_version": value}})


@pytest.mark.parametrize("environment", ["demo", "uat", "prod"])
def test_every_environment_requires_graph_api_version(environment: str) -> None:
    # Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R002
    values = configured(environment, ce_min_replicas=1, pr_min_replicas=1)
    now = datetime(2026, 8, 25, tzinfo=timezone.utc)
    assert create_inputs(environment, manifest(), values, True, current_time=now)["feature_settings"] == {
        "graph_api_version": GRAPH_API_VERSION
    }
    for missing in (None, {}, {"workbench_enabled": True}):
        values = configured(environment, ce_min_replicas=1, pr_min_replicas=1)
        values.pop("feature_settings")
        if missing is not None:
            values["feature_settings"] = missing
        with pytest.raises(ValueError, match="graph_api_version"):
            create_inputs(environment, manifest(), values, True, current_time=now)


@pytest.mark.parametrize(("environment", "expected"), [("demo", "v27.0"), ("uat", "v21.0"), ("prod", "v21.0")])
def test_platform_settings_files_carry_a_valid_graph_api_version(environment: str, expected: str) -> None:
    # Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R004
    # Founder direction 2026-12-10 recorded in dma-mesh-spec-graph-version-move.md: Demo v27.0; UAT and Production explicit v21.0.
    import json

    settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
    merged = merge_environment_settings({}, settings)
    assert feature_settings_inputs(merged)["feature_settings"]["graph_api_version"] == expected
    override = merge_environment_settings({"feature_settings": {"graph_api_version": "v99.0"}}, settings)
    assert feature_settings_inputs(override)["feature_settings"]["graph_api_version"] == "v99.0"


CE_HARDENING_FLAGS = (
    "ce_artifact_binding_strict_decisions",
    "ce_artifact_binding_verify_evidence",
    "real_work_publish_guard_enabled",
)


def test_ce_hardening_flags_are_closed_boolean_and_default_off() -> None:
    # Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R005
    module = SETTINGS_DIR.parents[1] / "infrastructure" / "terraform" / "phase2" / "modules" / "workload"
    feature_settings = (module / "feature-settings.tf").read_text(encoding="utf-8")
    for flag in CE_HARDENING_FLAGS:
        assert feature_settings_inputs({"feature_settings": {flag: True}})["feature_settings"] == {flag: True}
        assert feature_settings_inputs({"feature_settings": {flag: False}})["feature_settings"] == {flag: False}
        for value in ("true", "false", "yes", 1, 0, None, [], {}, "", "on"):
            with pytest.raises(ValueError, match=flag):
                feature_settings_inputs({"feature_settings": {flag: value}})
        assert re.search(rf"^\s+{flag}\s+= optional\(bool, false\)$", feature_settings, re.MULTILINE)
        assert f"var.feature_settings.{flag}" in feature_settings
    with pytest.raises(ValueError, match="closed"):
        feature_settings_inputs({"feature_settings": {"ce_artifact_binding_unknown": True}})
    assert feature_settings_inputs({"feature_settings": {}})["feature_settings"] == {}
    assert "feature_settings" not in feature_settings_inputs({})
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
        assert not set(CE_HARDENING_FLAGS) & set(settings.get("feature_settings", {})), environment


def test_environment_settings_file_is_the_base_and_the_private_blob_wins_key_by_key() -> None:
    file_settings = {
        "feature_settings": {"workbench_enabled": True, "wallet_authority": "WALLET"},
        "platform_access": {"founders": [{"email": "file@example.org"}]},
    }
    merged = merge_environment_settings({"lease_state": "ACTIVE"}, file_settings)
    assert merged["feature_settings"] == file_settings["feature_settings"]
    assert merged["platform_access"] == file_settings["platform_access"]
    override = {
        "feature_settings": {"wallet_authority": "SHADOW"},
        "platform_access": {"founders": [{"email": "blob@example.org"}]},
    }
    merged = merge_environment_settings(override, file_settings)
    assert merged["feature_settings"] == {"workbench_enabled": True, "wallet_authority": "SHADOW"}
    assert merged["platform_access"] == override["platform_access"]
    assert merge_environment_settings({"lease_state": "ACTIVE"}, {}) == {"lease_state": "ACTIVE"}


@pytest.mark.parametrize("settings", [{"image_digests": {}}, {"feature_settings": {}, "lease_state": "ACTIVE"}, [], "x"])
def test_environment_settings_file_is_closed_to_the_two_setting_groups(settings: Any) -> None:
    with pytest.raises(ValueError):
        merge_environment_settings({}, settings)


@pytest.mark.parametrize("environment", ["demo", "uat", "prod"])
def test_committed_environment_settings_are_valid_for_every_environment(environment: str) -> None:
    import json

    settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
    feature_settings_inputs(merge_environment_settings({}, settings))


def test_demo_enables_the_workbench_and_names_a_founder() -> None:
    import json

    inputs = feature_settings_inputs(
        merge_environment_settings({}, json.loads((SETTINGS_DIR / "demo.json").read_text(encoding="utf-8")))
    )
    assert inputs["feature_settings"]["workbench_enabled"] is True
    assert inputs["platform_access"]["founders"]


def whatsapp_configuration() -> dict[str, Any]:
    values = add_key_vault_references(
        configuration(),
        "/subscriptions/test/resourceGroups/demo/providers/Microsoft.KeyVault/vaults/kv-waooaw-demo",
        "https://kv-waooaw-demo.vault.azure.net/",
        "demo",
    )
    values["whatsapp_provider"] = {
        "callback_host": "whatsapp-demo.example.com",
        "secret_versions": {
            name: "a" * 32
            for name in (
                "whatsapp-provider-binding",
                "whatsapp-verify-token",
                "whatsapp-app-secret",
                "whatsapp-outbound-authority",
            )
        },
        "authority_reference": "FA:demo-provider",
        "verification_enabled": False,
    }
    return values


def test_whatsapp_deployment_inputs_pin_release_and_remain_registration_only() -> None:
    values = whatsapp_configuration()
    first = create_inputs("demo", manifest(), values, True)
    assert first == create_inputs("demo", manifest(), values, True)
    provider = first["whatsapp_provider"]
    assert provider["release_digest"] == "sha256:" + "a" * 64
    assert provider["configuration_digest"].startswith("sha256:")
    assert provider["catalog_digest"].startswith("sha256:")
    assert provider["verification_enabled"] is False
    assert set(provider) == {
        "callback_host",
        "secret_versions",
        "authority_reference",
        "verification_enabled",
        "release_digest",
        "configuration_digest",
        "catalog_digest",
    }
    values["whatsapp_provider"]["verification_enabled"] = True
    changed = create_inputs("demo", manifest(), values, True)["whatsapp_provider"]
    assert changed["configuration_digest"] != provider["configuration_digest"]
    assert changed["verification_enabled"] is True
    values = whatsapp_configuration()
    values["whatsapp_provider"]["secret_versions"]["whatsapp-phone-subject-hmac"] = "e" * 32
    public = create_inputs("demo", manifest(), values, True)["whatsapp_provider"]
    assert public["secret_versions"]["whatsapp-phone-subject-hmac"] == "e" * 32


@pytest.mark.parametrize("environment", ["uat", "prod"])
def test_whatsapp_configuration_cannot_cross_environments(environment: str) -> None:
    with pytest.raises(ValueError, match="Demo-only"):
        create_inputs(environment, manifest(), whatsapp_configuration(), True)


@pytest.mark.parametrize(
    "mutation",
    [
        "unknown",
        "media",
        "missing-secret",
        "wrong-version",
        "wrong-host",
        "url-in-host",
        "empty-authority",
        "string-switch",
        "wrong-vault",
    ],
)
def test_invalid_whatsapp_configuration_fails_before_terraform(mutation: str) -> None:
    values = whatsapp_configuration()
    provider = values["whatsapp_provider"]
    if mutation == "unknown":
        provider["dispatch_enabled"] = True
    elif mutation == "media":
        provider["secret_versions"]["whatsapp-media-authority"] = "b" * 32
    elif mutation == "missing-secret":
        del provider["secret_versions"]["whatsapp-app-secret"]
    elif mutation == "wrong-version":
        provider["secret_versions"]["whatsapp-app-secret"] = "latest"
    elif mutation == "wrong-host":
        provider["callback_host"] = "cp.demo.waooaw.com"
    elif mutation == "url-in-host":
        provider["callback_host"] = "https://whatsapp-demo.example.com/webhook"
    elif mutation == "empty-authority":
        provider["authority_reference"] = ""
    elif mutation == "string-switch":
        provider["verification_enabled"] = "false"
    elif mutation == "wrong-vault":
        values["key_vault_secret_uris"]["web"] = "https://kv-uat.vault.azure.net/secrets/web"
    with pytest.raises(ValueError, match="WhatsApp"):
        create_inputs("demo", manifest(), values, True)


def test_expired_nonproduction_lease_is_rejected_before_terraform_inputs() -> None:
    values = configuration()
    values["lease_expires_at"] = "2026-08-25T12:46:35Z"

    with pytest.raises(ValueError, match="deployment lease expired at 2026-08-25T12:46:35Z"):
        create_inputs(
            "demo",
            manifest(),
            values,
            True,
            current_time=datetime(2026, 8, 25, 17, 23, tzinfo=timezone.utc),
        )


def test_anonymous_ghcr_verification_is_required() -> None:
    with pytest.raises(ValueError, match="anonymous digest pulls"):
        create_inputs("demo", manifest(), configuration(), False)


def test_missing_member_or_lease_field_is_rejected() -> None:
    values = configuration()
    del values["key_vault_secret_uris"]["web"]
    with pytest.raises(ValueError, match="exactly the seven"):
        create_inputs("demo", manifest(), values, True)
    values = configuration("uat")
    del values["lease_expires_at"]
    with pytest.raises(ValueError, match="lease_expires_at"):
        create_inputs("uat", manifest(), values, True)


def test_secret_uri_and_rbac_scope_types_are_not_interchangeable() -> None:
    values = configuration()
    values["key_vault_secret_uris"] = values["key_vault_secret_resource_ids"]
    with pytest.raises(ValueError, match="versionless secret URI"):
        create_inputs("demo", manifest(), values, True)


def test_vault_references_are_derived_from_foundation_outputs() -> None:
    values = configuration()
    del values["key_vault_secret_uris"]
    del values["key_vault_secret_resource_ids"]
    values = add_key_vault_references(
        values,
        "/subscriptions/test/resourceGroups/demo/providers/Microsoft.KeyVault/vaults/kv-demo",
        "https://kv-demo.vault.azure.net/",
        "demo",
    )
    inputs = create_inputs("demo", manifest(), values, True)
    assert inputs["key_vault_secret_uris"]["web"] == "https://kv-demo.vault.azure.net/secrets/web"
    assert inputs["key_vault_secret_resource_ids"]["web"].endswith("/vaults/kv-demo/secrets/web")
    assert inputs["key_vault_secret_uris"]["agent-runtime-adapter-digital-marketing"].endswith("/secrets/professional-runtime")


@pytest.mark.parametrize(
    "vault_uri",
    [
        "https://attacker.example/.vault.azure.net/",
        "https://kv-demo.vault.azure.net.attacker.example/",
        "https://user@kv-demo.vault.azure.net/",
        "https://kv-demo.vault.azure.net/?redirect=attacker",
    ],
)
def test_foundation_vault_uri_rejects_spoofed_urls(vault_uri: str) -> None:
    with pytest.raises(ValueError, match="Azure Key Vault URI"):
        add_key_vault_references(
            configuration(),
            "/subscriptions/test/resourceGroups/demo/providers/Microsoft.KeyVault/vaults/kv-demo",
            vault_uri,
        )


def test_runtime_secret_uri_rejects_vault_text_in_path() -> None:
    values = configuration()
    values["key_vault_secret_uris"]["web"] = "https://attacker.example/.vault.azure.net/secrets/web"
    with pytest.raises(ValueError, match="versionless secret URI"):
        create_inputs("demo", manifest(), values, True)


def test_runtime_secret_uri_rejects_versioned_or_nested_paths() -> None:
    values = configuration()
    values["key_vault_secret_uris"]["web"] = "https://kv-demo.vault.azure.net/secrets/web/version"
    with pytest.raises(ValueError, match="versionless secret URI"):
        create_inputs("demo", manifest(), values, True)


def test_invalid_secret_resource_ids_are_rejected() -> None:
    values = configuration()
    values["key_vault_secret_resource_ids"] = values["key_vault_secret_uris"]
    with pytest.raises(ValueError, match="secret resource ID"):
        create_inputs("demo", manifest(), values, True)


def test_production_requires_positive_accepted_replica_values() -> None:
    values = configuration()
    values.update(ce_min_replicas=1, pr_min_replicas=1)
    inputs = create_inputs("prod", manifest(), values, True)
    assert inputs["ce_min_replicas"] == inputs["pr_min_replicas"] == 1
    values["ce_min_replicas"] = 0
    with pytest.raises(ValueError, match="ce_min_replicas"):
        create_inputs("prod", manifest(), values, True)


def test_tampered_manifest_is_rejected_before_input_generation() -> None:
    release = manifest()
    release["images"]["web"] = "ghcr.io/dlai-sd/web:latest"
    with pytest.raises(ValueError, match="invalid release manifest"):
        create_inputs("demo", release, configuration(), True)


def test_missing_or_negative_cost_assumptions_are_rejected() -> None:
    values = configuration()
    del values["planned_incremental_monthly_cost_inr"]
    with pytest.raises(ValueError, match="planned_incremental_monthly_cost_inr"):
        create_inputs("demo", manifest(), values, True)
    values = configuration("uat")
    values["cumulative_one_time_cost_inr"] = -1
    with pytest.raises(ValueError, match="cumulative_one_time_cost_inr"):
        create_inputs("uat", manifest(), values, True)


def test_image_registry_inputs_are_environment_bound_and_keep_canonical_ghcr_digests() -> None:
    server = "acrwaooawdemo2ed118.azurecr.io"
    pull_identity = (
        "/subscriptions/2ed11839-6a0f-4eaa-bd94-44ca96ff5d84/resourceGroups/waooaw-demo-rg/providers/"
        "Microsoft.ManagedIdentity/userAssignedIdentities/id-waooaw-demo-image-pull"
    )
    now = datetime(2026, 8, 25, tzinfo=timezone.utc)
    github = create_inputs("demo", manifest(), configuration(), True, current_time=now)
    assert "image_registry_server" not in github
    azure = create_inputs(
        "demo",
        manifest(),
        configuration(),
        True,
        current_time=now,
        image_registry_server=server,
        image_pull_identity_id=pull_identity,
    )
    assert azure["image_registry_server"] == server
    assert azure["image_pull_identity_id"] == pull_identity
    assert azure["image_digests"] == github["image_digests"]
    for arguments in (
        {"image_registry_server": server},
        {"image_registry_server": "acrwaooawuat2ed118.azurecr.io", "image_pull_identity_id": pull_identity},
        {"image_registry_server": server, "image_pull_identity_id": pull_identity.replace("demo-image", "uat-image")},
    ):
        with pytest.raises(ValueError, match="image"):
            create_inputs("demo", manifest(), configuration(), True, current_time=now, **arguments)


@pytest.mark.parametrize(("environment", "expected"), [("demo", True), ("uat", None), ("prod", None)])
def test_only_demo_enables_synthetic_acceptance_tenants_in_the_committed_settings(
    environment: str, expected: bool | None
) -> None:
    import json

    settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
    assert settings.get("feature_settings", {}).get("acceptance_synthetic_tenants_enabled") is expected


def test_the_database_principals_the_inputs_script_names_match_the_terraform_validation() -> None:
    # The workload module accepts exactly these principals in Demo; a missing or extra one fails planning after a long apply.
    import re

    variables = (SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2/modules/workload/variables.tf").read_text(
        encoding="utf-8"
    )
    block = re.search(r'var\.environment == "demo" \? \[(.*?)\] : \[', variables, re.S)
    assert block is not None
    assert set(re.findall(r'"([a-z-]+)"', block.group(1))) == set(DATABASE_SECRET_NAMES)


# WC216-R043: the business's time zone for the publishing schedule is closed, typed and never defaulted; the caps, window, gap and
# retry delay are the WC-212 launch settings and are covered by test_wc212_dma_settings.py.
@pytest.mark.parametrize(
    ("key", "value"), [("dma_schedule_time_zone", "Asia/Kolkata"), ("dma_schedule_time_zone", "UTC"), ("dma_daily_cap_google", 1)]
)
def test_schedule_settings_accept_their_closed_kinds(key: str, value: Any) -> None:
    assert feature_settings_inputs({"feature_settings": {key: value}})["feature_settings"] == {key: value}


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("dma_schedule_time_zone", "not a zone"),
        ("dma_schedule_time_zone", 5),
        ("dma_daily_cap_google", 11),
        ("dma_daily_cap_google", True),
    ],
)
def test_schedule_settings_refuse_everything_else(key: str, value: Any) -> None:
    with pytest.raises(ValueError, match=key):
        feature_settings_inputs({"feature_settings": {key: value}})


def test_the_schedule_time_zone_has_no_default_and_no_committed_value() -> None:
    module = SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2/modules/workload/feature-settings.tf"
    text = module.read_text(encoding="utf-8")
    assert re.search(r"^\s+dma_schedule_time_zone\s+= optional\(string\)$", text, re.M)
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
        assert "dma_schedule_time_zone" not in settings.get("feature_settings", {}), environment
    assert "Scheduler__Enabled" in text and "Policy__Enabled" in text and "Scheduler__TimeZone" in text


# WC217-R200 (publishing hands): the publication switches, the Google custody decision and the family sandbox lists are closed, typed
# and off or empty everywhere until the Founder authorizes a Demo value in a pull request.
PUBLICATION_SWITCHES = (
    "dma_publication_enabled",
    "dma_gbp_executor_enabled",
    "dma_booking_executor_enabled",
    "dma_google_custody_decided",
)
SANDBOX_LISTS = ("sandbox_allow_google_profile", "sandbox_allow_payment")


# WC218-R054: the paid advertising executor switch is a closed boolean, off by default and with no committed value, and it reaches the
# Business Platform as AdsExecutor__Enabled.
def test_the_ads_executor_switch_is_a_closed_boolean_with_no_committed_value() -> None:
    key = "dma_ads_executor_enabled"
    assert feature_settings_inputs({"feature_settings": {key: True}})["feature_settings"] == {key: True}
    for value in ("true", 1, None):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})
    module = SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2/modules/workload/feature-settings.tf"
    text = module.read_text(encoding="utf-8")
    assert re.search(rf"^\s+{key}\s+= optional\(bool, false\)$", text, re.M)
    assert f"AdsExecutor__Enabled        = tostring(var.feature_settings.{key})" in text
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
        assert key not in settings.get("feature_settings", {}), environment


@pytest.mark.parametrize("key", PUBLICATION_SWITCHES)
def test_publication_switches_accept_only_booleans(key: str) -> None:
    assert feature_settings_inputs({"feature_settings": {key: True}})["feature_settings"] == {key: True}
    for value in ("true", 1, None):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})


@pytest.mark.parametrize("key", SANDBOX_LISTS)
def test_sandbox_allow_lists_hold_opaque_distinct_ids_only(key: str) -> None:
    assert feature_settings_inputs({"feature_settings": {key: ["acct-1", "loc.2:x"]}})["feature_settings"] == {
        key: ["acct-1", "loc.2:x"]
    }
    for value in (["a b"], ["same", "same"], "acct-1", [1], [""], ["x" * 129], [f"id{n}" for n in range(51)]):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})


def test_publication_settings_are_off_or_empty_in_the_module_and_absent_from_every_committed_environment() -> None:
    text = (SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2/modules/workload/feature-settings.tf").read_text(
        encoding="utf-8"
    )
    for key in PUBLICATION_SWITCHES:
        assert re.search(rf"^\s+{key}\s+= optional\(bool, false\)$", text, re.M), key
    for key in SANDBOX_LISTS:
        assert re.search(rf"^\s+{key}\s+= optional\(list\(string\), \[\]\)$", text, re.M), key
    for variable in (
        "Publication__Enabled",
        "GbpExecutor__Enabled",
        "BookingExecutor__Enabled",
        "Google__CustodyDecided",
        "Sandbox__AllowGoogleProfile",
        "Sandbox__AllowPayment",
    ):
        assert re.search(rf"^\s+{variable}\s+= ", text, re.M), variable
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
        assert not set(PUBLICATION_SWITCHES + SANDBOX_LISTS) & set(settings.get("feature_settings", {})), environment


# WC-219 (package W2): the email and messaging switches, the three closed models, the image vendor, the ads settings WC-218 read in code
# and the three keys for the asset store, the capability rules and the payment link scope. All closed, all off, empty, UNDECIDED or
# absent, and none of them has a value in a committed environment.
WC219_SWITCHES = (
    "dma_email_executor_enabled",
    "dma_messaging_executor_enabled",
    "dma_ads_live_started",
    "dma_ads_safe_direction_pause",
)
WC219_ENUMS = {
    "dma_boost_wallet_model": ("UNDECIDED", "PREPAID_BOOST_WALLET", "OWNER_DIRECT_TO_META"),
    "dma_website_hosting_model": ("UNDECIDED", "WAOOAW_HOSTED_STATIC", "OWNER_DOMAIN_STATIC", "OWNER_BUILDER_HANDOFF"),
    "dma_media_image_vendor": ("NONE", "GEMINI_IMAGE"),
    "dma_ads_executor_mode": ("TEST", "LIVE"),
}
WC219_SANDBOX_LISTS = ("sandbox_allow_ads", "sandbox_allow_email", "sandbox_allow_messaging")
WC219_TEXT_KEYS = {
    "publication_asset_store_url": (
        "https://stwaooawdemomedia.blob.core.windows.net/media-assets",
        ["http://x.test/c", "https://a b/c", "https://x.test/c?sig=1", 5],
    ),
    "publication_capability_rules_file": ("rules/capability-rules.json", ["a b", "x?y", "", 5]),
    "booking_payment_link_scope": ("payment_link.create", ["a b", "", "x" * 129, 5]),
}
FEATURE_SETTINGS_TF = SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2/modules/workload/feature-settings.tf"
WC219_ENVIRONMENT_NAMES = {
    "dma_email_executor_enabled": "EmailExecutor__Enabled",
    "dma_messaging_executor_enabled": "MessagingExecutor__Enabled",
    "dma_boost_wallet_model": "AdsExecutor__WalletModel",
    "dma_website_hosting_model": "Website__HostingModel",
    "dma_media_image_vendor": "MEDIA_IMAGE_VENDOR",
    "dma_ads_executor_mode": "AdsExecutor__Mode",
    "dma_ads_live_started": "AdsExecutor__LiveStarted",
    "dma_ads_safe_direction_pause": "AdsExecutor__SafeDirectionPause",
    "dma_ads_spend_tolerance_minor": "AdsExecutor__SpendToleranceMinor",
    "sandbox_allow_ads": "Sandbox__AllowAds",
    "sandbox_allow_email": "Sandbox__AllowEmail",
    "sandbox_allow_messaging": "Sandbox__AllowMessaging",
    "publication_asset_store_url": "Publication__AssetStoreUrl",
    "publication_capability_rules_file": "Publication__CapabilityRulesFile",
    "booking_payment_link_scope": "BookingExecutor__PaymentLinkScope",
}


@pytest.mark.parametrize("key", WC219_SWITCHES)
def test_wc219_switches_accept_only_booleans(key: str) -> None:
    assert feature_settings_inputs({"feature_settings": {key: True}})["feature_settings"] == {key: True}
    for value in ("true", 1, None):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})


@pytest.mark.parametrize(("key", "words"), list(WC219_ENUMS.items()))
def test_wc219_models_and_vendor_accept_only_their_closed_words(key: str, words: tuple[str, ...]) -> None:
    for word in words:
        assert feature_settings_inputs({"feature_settings": {key: word}})["feature_settings"] == {key: word}
    for value in ("", "undecided", words[0].lower(), "OTHER", True, None, 1):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})


@pytest.mark.parametrize("key", WC219_SANDBOX_LISTS)
def test_wc219_sandbox_allow_lists_hold_opaque_distinct_ids_only(key: str) -> None:
    assert feature_settings_inputs({"feature_settings": {key: ["acct-1", "loc.2:x"]}})["feature_settings"] == {
        key: ["acct-1", "loc.2:x"]
    }
    for value in (["a b"], ["same", "same"], "acct-1", [1], [""], ["x" * 129], [f"id{n}" for n in range(51)]):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})


@pytest.mark.parametrize(("key", "case"), list(WC219_TEXT_KEYS.items()))
def test_wc219_text_settings_accept_one_plain_shape(key: str, case: tuple[str, list[Any]]) -> None:
    good, bad = case
    assert feature_settings_inputs({"feature_settings": {key: good}})["feature_settings"] == {key: good}
    for value in bad:
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})


def test_wc219_spend_tolerance_is_a_bounded_whole_number() -> None:
    key = "dma_ads_spend_tolerance_minor"
    for value in (0, 500):
        assert feature_settings_inputs({"feature_settings": {key: value}})["feature_settings"] == {key: value}
    for value in (-1, 1_000_000_001, True, "5", 1.5):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})


@pytest.mark.parametrize("field", ["dma_ads_executor_mode", "dma_ads_live_started"])
def test_wc219_live_ads_exist_only_for_production(field: str) -> None:
    value: Any = "LIVE" if field == "dma_ads_executor_mode" else True
    now = datetime(2026, 8, 25, tzinfo=timezone.utc)
    for environment in ("demo", "uat"):
        with pytest.raises(ValueError, match="only for Production"):
            create_inputs(
                environment, manifest(), configured(environment, feature_settings={field: value}), True, current_time=now
            )
    inputs = create_inputs(
        "prod",
        manifest(),
        configured("prod", feature_settings={field: value}, ce_min_replicas=1, pr_min_replicas=2),
        True,
        current_time=now,
    )
    assert inputs["feature_settings"][field] == value
    test_mode = create_inputs(
        "demo", manifest(), configured("demo", feature_settings={"dma_ads_executor_mode": "TEST"}), True, current_time=now
    )
    assert test_mode["feature_settings"]["dma_ads_executor_mode"] == "TEST"


def test_wc219_module_defaults_are_off_and_every_key_reaches_the_business_platform_or_the_ai_runtime() -> None:
    text = FEATURE_SETTINGS_TF.read_text(encoding="utf-8")
    for key in WC219_SWITCHES:
        assert re.search(rf"^\s+{key}\s+= optional\(bool, false\)$", text, re.M), key
    for key in WC219_SANDBOX_LISTS:
        assert re.search(rf"^\s+{key}\s+= optional\(list\(string\), \[\]\)$", text, re.M), key
    for key in ("dma_boost_wallet_model", "dma_website_hosting_model"):
        assert re.search(rf'^\s+{key}\s+= optional\(string, "UNDECIDED"\)$', text, re.M), key
    assert re.search(r'^\s+dma_media_image_vendor\s+= optional\(string, "NONE"\)$', text, re.M)
    assert re.search(r"^\s+dma_ads_spend_tolerance_minor\s+= optional\(number, 0\)$", text, re.M)
    for key in ("dma_ads_executor_mode", *WC219_TEXT_KEYS):
        assert re.search(rf"^\s+{key}\s+= optional\(string\)$", text, re.M), key
    runtime = text[text.index("feature_settings_runtime = {") :]
    for key, name in WC219_ENVIRONMENT_NAMES.items():
        assert re.search(rf"\b{name}\s+= .*var\.feature_settings\.{key}\b", runtime), key
    air = runtime[runtime.index('"ai-runtime" = merge(') :]
    assert "MEDIA_IMAGE_VENDOR = var.feature_settings.dma_media_image_vendor" in air


def test_wc219_terraform_refuses_unknown_models_and_live_ads_outside_production() -> None:
    text = FEATURE_SETTINGS_TF.read_text(encoding="utf-8")
    assert (
        'contains(["UNDECIDED", "PREPAID_BOOST_WALLET", "OWNER_DIRECT_TO_META"], var.feature_settings.dma_boost_wallet_model)'
        in text
    )
    assert 'contains(["UNDECIDED", "WAOOAW_HOSTED_STATIC", "OWNER_DOMAIN_STATIC", "OWNER_BUILDER_HANDOFF"]' in text
    assert 'contains(["NONE", "GEMINI_IMAGE"], var.feature_settings.dma_media_image_vendor)' in text
    assert (
        'var.environment == "prod" || (var.feature_settings.dma_ads_executor_mode != "LIVE" && !var.feature_settings.dma_ads_live_started)'
        in text
    )


def test_wc219_no_committed_environment_carries_a_value() -> None:
    keys = (
        set(WC219_SWITCHES)
        | set(WC219_ENUMS)
        | set(WC219_SANDBOX_LISTS)
        | set(WC219_TEXT_KEYS)
        | {"dma_ads_spend_tolerance_minor"}
    )
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
        assert not keys & set(settings.get("feature_settings", {})), environment


# WC219-R051: Temporal Cloud for UAT is a closed, non-secret block that stays off until the Founder accepts the ADR-015 cost premise and
# the certificate and key are in the Key Vault. Terraform code only; the certificate and key are never in the block.
TEMPORAL_ON: dict[str, Any] = {
    "enabled": True,
    "namespace": "waooaw-uat.a1b2c",
    "address": "waooaw-uat.a1b2c.tmprl.cloud:7233",
    "retention_days": 7,
    "cost_premise_accepted": True,
    "credentials_in_vault": True,
}


def test_wc219_r051_temporal_cloud_is_wired_for_uat_only_and_passes_through() -> None:
    now = datetime(2026, 8, 25, tzinfo=timezone.utc)
    inputs = create_inputs("uat", manifest(), configured("uat", temporal_cloud=TEMPORAL_ON), True, current_time=now)
    assert inputs["temporal_cloud"] == TEMPORAL_ON
    assert "temporal_cloud" not in create_inputs("uat", manifest(), configured("uat"), True, current_time=now)
    off = {"enabled": False, "retention_days": 30}
    assert (
        create_inputs("demo", manifest(), configured("demo", temporal_cloud=off), True, current_time=now)["temporal_cloud"] == off
    )
    for environment in ("demo", "prod"):
        with pytest.raises(ValueError, match="UAT only"):
            create_inputs(
                environment,
                manifest(),
                configured(environment, temporal_cloud=TEMPORAL_ON, ce_min_replicas=1, pr_min_replicas=2),
                True,
                current_time=now,
            )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"namespace": "Bad Namespace"}, "namespace"),
        ({"namespace": None}, "namespace"),
        ({"address": "host.example.com:7233"}, "address"),
        ({"address": None}, "address"),
        ({"retention_days": 0}, "retention"),
        ({"retention_days": 91}, "retention"),
        ({"retention_days": True}, "retention"),
        ({"enabled": "yes"}, "boolean"),
        ({"cost_premise_accepted": False}, "cost premise"),
        ({"credentials_in_vault": False}, "cost premise"),
        ({"client_certificate": "-----BEGIN"}, "closed"),
    ],
)
def test_wc219_r051_temporal_cloud_refuses_everything_else(change: dict[str, Any], message: str) -> None:
    now = datetime(2026, 8, 25, tzinfo=timezone.utc)
    block = {**TEMPORAL_ON, **change}
    with pytest.raises(ValueError, match=message):
        create_inputs("uat", manifest(), configured("uat", temporal_cloud=block), True, current_time=now)
    with pytest.raises(ValueError, match="closed"):
        create_inputs("uat", manifest(), configured("uat", temporal_cloud=["enabled"]), True, current_time=now)


def test_wc219_r051_the_terraform_wiring_holds_no_secret_and_is_off_by_default() -> None:
    root = SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2"
    text = (root / "modules/workload/temporal-cloud.tf").read_text(encoding="utf-8")
    assert re.search(r"enabled\s+= optional\(bool, false\)", text)
    assert re.search(r"cost_premise_accepted\s+= optional\(bool, false\)", text)
    assert 'var.environment == "uat"' in text
    assert "temporal-cloud-client-cert" in text and "temporal-cloud-client-key" in text
    assert "azurerm_key_vault_secret" not in text
    main = (root / "modules/workload/main.tf").read_text(encoding="utf-8")
    assert "local.temporal_cloud_runtime" in main and "azurerm_role_assignment.temporal_cloud_secret" in main
    assert 'storage_type = "Secret"' in main and "local.temporal_cloud_secret_uris" in main
    assert "temporal_cloud" in (root / "environments/uat/workload/main.tf").read_text(encoding="utf-8")
    for environment in ("demo", "prod"):
        assert "temporal_cloud" not in (root / f"environments/{environment}/workload/main.tf").read_text(encoding="utf-8")
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
        assert "temporal_cloud" not in settings


# WC219-R052: Production hardening in code only. The Professional Runtime floor of two replicas is a validation of the module; the ZRS,
# NAT Gateway and flow log choices are default-off variables that wait for the Founder's recorded decision.
def test_wc219_r052_production_needs_two_professional_runtime_replicas_in_the_module() -> None:
    root = SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2"
    variables = (root / "modules/workload/variables.tf").read_text(encoding="utf-8")
    block = variables.split('variable "pr_min_replicas"', 1)[1].split("\nvariable ", 1)[0]
    assert 'var.environment != "prod" || var.pr_min_replicas >= 2' in block
    assert "default = 0" in block
    prod = (root / "environments/prod/workload/main.tf").read_text(encoding="utf-8")
    assert re.search(r"pr_min_replicas\s*=\s*var\.pr_min_replicas", prod)


def test_wc219_r052_zrs_nat_and_flow_logs_are_off_by_default_and_for_production_only() -> None:
    root = SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2"
    text = (root / "modules/foundation/production-hardening.tf").read_text(encoding="utf-8")
    for name in ("media_store_zrs_enabled", "nat_gateway_enabled", "network_flow_logs_enabled"):
        block = text.split(f'variable "{name}"', 1)[1].split("\nvariable ", 1)[0].split("\nresource ", 1)[0]
        assert re.search(r"default\s+= false", block), name
    for name in ("nat_gateway_enabled", "network_flow_logs_enabled"):
        block = text.split(f'variable "{name}"', 1)[1].split("\nvariable ", 1)[0]
        assert 'var.environment == "prod"' in block, name
    assert "count = var.nat_gateway_enabled ? 1 : 0" in text and "count = var.network_flow_logs_enabled ? 1 : 0" in text
    media = (root / "modules/foundation/media.tf").read_text(encoding="utf-8")
    assert 'account_replication_type        = var.media_store_zrs_enabled ? "ZRS" : "LRS"' in media
    prod = (root / "environments/prod/foundation/main.tf").read_text(encoding="utf-8")
    for name in ("media_store_zrs_enabled", "nat_gateway_enabled", "network_flow_logs_enabled"):
        assert f"{name}" in prod
    for environment in ("demo", "uat"):
        assert "nat_gateway_enabled" not in (root / f"environments/{environment}/foundation/main.tf").read_text(encoding="utf-8")


# WC220-R067: the DMA safe-fetch worker on Demo is a closed, non-secret block that stays off until the caller public key and the private
# key in the Key Vault are both stated. The image is the Digital Marketing adapter's release image, so the block has no image field.
# Terraform code only: the caller private key is never in the block or in Terraform.
SAFE_FETCH_PUBLIC_KEY_PEM = "-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEAGb9ECWmEzf6FQbrBZ9w7lshQhqowtrbLDFw4rXAxZuE=\n-----END PUBLIC KEY-----\n"
SAFE_FETCH_ON: dict[str, Any] = {
    "enabled": True,
    "caller_public_key_pem": SAFE_FETCH_PUBLIC_KEY_PEM,
    "private_key_in_vault": True,
}


def test_wc220_r067_the_fetch_worker_block_is_demo_only_and_passes_through() -> None:
    now = datetime(2026, 8, 25, tzinfo=timezone.utc)
    inputs = create_inputs("demo", manifest(), configured("demo", safe_fetch_worker=SAFE_FETCH_ON), True, current_time=now)
    assert inputs["safe_fetch_worker"] == SAFE_FETCH_ON
    assert "safe_fetch_worker" not in create_inputs("demo", manifest(), configured("demo"), True, current_time=now)
    off = {"enabled": False}
    assert create_inputs("demo", manifest(), configured("demo", safe_fetch_worker=off), True, current_time=now)["safe_fetch_worker"] == off
    for environment in ("uat", "prod"):
        with pytest.raises(ValueError, match="Demo only"):
            create_inputs(
                environment,
                manifest(),
                configured(environment, safe_fetch_worker=SAFE_FETCH_ON, ce_min_replicas=1, pr_min_replicas=2),
                True,
                current_time=now,
            )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"image": "acrwaooawdemo0a1b2c.azurecr.io/waooaw/safe-fetch-worker@sha256:" + "a" * 64}, "closed"),
        ({"caller_public_key_pem": None}, "PEM public key"),
        ({"caller_public_key_pem": "-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n"}, "PEM public key"),
        ({"private_key_in_vault": False}, "Key Vault"),
        ({"enabled": "yes"}, "boolean"),
        ({"private_key_in_vault": "yes"}, "boolean"),
        ({"caller_private_key_pem": "-----BEGIN"}, "closed"),
    ],
)
def test_wc220_r067_the_fetch_worker_block_refuses_everything_else(change: dict[str, Any], message: str) -> None:
    now = datetime(2026, 8, 25, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match=message):
        create_inputs("demo", manifest(), configured("demo", safe_fetch_worker={**SAFE_FETCH_ON, **change}), True, current_time=now)
    with pytest.raises(ValueError, match="closed"):
        create_inputs("demo", manifest(), configured("demo", safe_fetch_worker=["enabled"]), True, current_time=now)


def test_wc220_r067_the_terraform_wiring_is_off_by_default_private_and_holds_no_secret() -> None:
    root = SETTINGS_DIR.parents[1] / "infrastructure/terraform/phase2"
    foundation = (root / "modules/foundation/fetch-worker.tf").read_text(encoding="utf-8")
    switch = foundation.split('variable "dma_fetch_worker_enabled"', 1)[1].split("\n}\n", 1)[0]
    assert re.search(r"default\s+= false", switch) and 'var.environment == "demo"' in switch
    assert 'output "fetch_environment_default_domain"' in foundation
    assert re.search(r"^\s+dma_fetch_worker_enabled\s+= false$", (root / "environments/demo/foundation/main.tf").read_text(encoding="utf-8"), re.M)
    for environment in ("uat", "prod"):
        assert "dma_fetch_worker_enabled" not in (root / f"environments/{environment}/foundation/main.tf").read_text(encoding="utf-8")

    # The path in: a private endpoint and a private DNS zone linked to the platform network (ADR-047), all counted on the one switch, and no peering.
    network = "\n".join(line for line in foundation.splitlines() if not line.lstrip().startswith("#"))
    resources = re.findall(r'resource "(\w+)" "(\w+)" \{\n(.*?)\n\}\n', network, re.S)
    assert {kind for kind, _, _ in resources} >= {
        "azurerm_private_endpoint",
        "azurerm_private_dns_zone",
        "azurerm_private_dns_zone_virtual_network_link",
        "azurerm_private_dns_a_record",
        "azapi_update_resource",
    }
    assert all("count = var.dma_fetch_worker_enabled ? 1 : 0" in body for _, _, body in resources)
    assert not [path for path in root.rglob("*.tf") if "virtual_network_peering" in path.read_text(encoding="utf-8")]
    endpoint = network.split('resource "azurerm_private_endpoint" "fetch"', 1)[1].split("\n}\n", 1)[0]
    assert re.search(r"subnet_id\s+= azurerm_subnet\.private_endpoints\.id", endpoint)
    assert re.search(r'subresource_names\s+= \["managedEnvironments"\]', endpoint) and "azurerm_container_app_environment.fetch[0].id" in endpoint
    assert "azapi_update_resource.fetch_public_network_access" in endpoint
    assert 'publicNetworkAccess = "Disabled"' in network and "internal_load_balancer_enabled" not in network
    assert re.search(r'workload_profile_type\s+= "Consumption"', network)
    assert re.search(r'name\s+= "privatelink\.\$\{azurerm_resource_group\.environment\.location\}\.azurecontainerapps\.io"', network)
    assert re.search(r"virtual_network_id\s+= azurerm_virtual_network\.environment\.id", network)
    assert 'split(".", azurerm_container_app_environment.fetch[0].default_domain)[0]' in network
    assert "azurerm_private_endpoint.fetch[0].private_service_connection[0].private_ip_address" in network
    # The fetch subnet is a /27 slice of the /24 (the minimum a workload-profiles environment accepts); the egress denies and the one inbound source stay.
    assert re.search(r"cidrsubnet\(local\.fetch_address_spaces\[var\.environment\], 3, 0\)", network) and '"10.70.0.0/24"' in network
    for rule in ("deny-metadata-link-local", "deny-platform-private-ranges", "deny-private-172", "deny-private-192", "deny-all-outbound"):
        assert f'name = "{rule}"' in network
    assert "source_address_prefix      = azurerm_subnet.private_endpoints.address_prefixes[0]" in network

    text = (root / "modules/workload/fetch-worker.tf").read_text(encoding="utf-8")
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert re.search(r"enabled\s+= optional\(bool, false\)", code) and re.search(r"private_key_in_vault\s+= optional\(bool, false\)", code)
    assert 'var.environment == "demo"' in code and "@sha256:" not in code
    assert "azurerm_key_vault_secret" not in code and "BEGIN PRIVATE KEY" not in code and "private_key_pem" not in code.replace(
        "SAFE_FETCH_CALLER_PRIVATE_KEY_PEM", ""
    )
    assert 'safe_fetch_worker_url = local.safe_fetch_worker_enabled ? "https://${local.safe_fetch_worker_name}.${var.fetch_environment_default_domain}" : null' in code
    assert ".internal." not in code
    worker = code.split('resource "azurerm_container_app" "safe_fetch"', 1)[1].split("\n}\n", 1)[0]
    assert "external_enabled = true" in worker and "target_port      = local.safe_fetch_worker_port" in worker
    assert "SAFE_FETCH_CALLER_PUBLIC_KEY_PEM" in worker and 'name  = "SAFE_FETCH_CALLER_PUBLIC_KEY_PEM"' in worker
    assert "secret_name" not in worker and "key_vault_secret_id" not in worker  # the worker holds no secret
    assert re.findall(r'resource "azurerm_role_assignment" "(\w+)"', code) == ["safe_fetch_caller_secret"]
    assignment = code.split('resource "azurerm_role_assignment" "safe_fetch_caller_secret"', 1)[1].split("\n}\n", 1)[0]
    assert 'member["professional-runtime"]' in assignment and "Key Vault Secrets User" in assignment
    assert "business-platform" not in code  # Business Platform does not read the worker

    main = (root / "modules/workload/main.tf").read_text(encoding="utf-8")
    assert "local.safe_fetch_runtime" in main and "azurerm_role_assignment.safe_fetch_caller_secret" in main
    assert 'name        = "SAFE_FETCH_CALLER_PRIVATE_KEY_PEM"' in main and "local.safe_fetch_caller_secret_uris" in main
    assert "safe_fetch_worker" in (root / "environments/demo/workload/main.tf").read_text(encoding="utf-8")
    for environment in ("uat", "prod"):
        assert "safe_fetch" not in (root / f"environments/{environment}/workload/main.tf").read_text(encoding="utf-8")
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8"))
        assert not any("fetch" in key for key in settings.get("feature_settings", {}))
        # Demo declares the block off, with no image digest and no key; UAT and Production carry none.
        assert settings.get("safe_fetch_worker") == ({"enabled": False} if environment == "demo" else None)
    demo_inputs = create_inputs(
        "demo",
        manifest(),
        configured("demo", **merge_environment_settings({}, json.loads((SETTINGS_DIR / "demo.json").read_text(encoding="utf-8")))),
        True,
        current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
    )
    assert demo_inputs["safe_fetch_worker"] == {"enabled": False}


def test_wc220_r067_the_environment_settings_file_may_declare_the_fetch_worker_and_the_blob_still_wins() -> None:
    merged = merge_environment_settings({}, {"safe_fetch_worker": {"enabled": False}})
    assert merged["safe_fetch_worker"] == {"enabled": False}
    blob = {"safe_fetch_worker": {"enabled": True, "private_key_in_vault": True}}
    assert merge_environment_settings(blob, {"safe_fetch_worker": {"enabled": False}})["safe_fetch_worker"] == blob["safe_fetch_worker"]
    with pytest.raises(ValueError, match="closed"):
        create_inputs(
            "demo",
            manifest(),
            configured("demo", safe_fetch_worker={"enabled": False, "caller_private_key_pem": "x"}),
            True,
            current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
        )


def test_wc220_r067_demo_simulates_payment_and_ships_every_trial_switch_off_while_uat_and_production_keep_the_provider() -> None:
    demo = json.loads((SETTINGS_DIR / "demo.json").read_text(encoding="utf-8"))["feature_settings"]
    assert demo["payment_confirmation_mode"] == "SIMULATED"
    switches = ("trial_planner_enabled", "trial_observation_enabled", "trial_spend_enabled", "trial_model_pass_enabled")
    assert all(demo[name] is False for name in switches)
    for environment in ("uat", "prod"):
        committed = json.loads((SETTINGS_DIR / f"{environment}.json").read_text(encoding="utf-8")).get("feature_settings", {})
        assert "payment_confirmation_mode" not in committed and not set(switches) & set(committed)
    with pytest.raises(ValueError, match="exist only for Demo and UAT"):
        create_inputs(
            "prod",
            manifest(),
            configured("prod", feature_settings={"payment_confirmation_mode": "SIMULATED"}, ce_min_replicas=1, pr_min_replicas=1),
            True,
            current_time=datetime(2026, 8, 25, tzinfo=timezone.utc),
        )
    with pytest.raises(ValueError, match="payment_confirmation_mode"):
        feature_settings_inputs({"feature_settings": {"payment_confirmation_mode": "WALLET"}})


def test_wc220_r067_the_names_match_what_the_worker_and_the_runtime_read() -> None:
    repo = SETTINGS_DIR.parents[1]
    terraform = (repo / "infrastructure/terraform/phase2/modules/workload/fetch-worker.tf").read_text(encoding="utf-8")
    main = (repo / "infrastructure/terraform/phase2/modules/workload/main.tf").read_text(encoding="utf-8")
    worker = (repo / "src/safe-fetch-worker/fetch_app.py").read_text(encoding="utf-8")
    runtime = (repo / "src/professional-runtime/trial_observation_chain.py").read_text(encoding="utf-8")
    for name in ("SAFE_FETCH_CALLER_PUBLIC_KEY_PEM", "WAOOAW_ENVIRONMENT", "SAFE_FETCH_HOSTILE_SCREEN"):
        assert name in worker and f'"{name}"' in terraform, name
    assert "SAFE_FETCH_WORKER_URL" in runtime and "SAFE_FETCH_WORKER_URL = local.safe_fetch_worker_url" in terraform
    assert "SAFE_FETCH_CALLER_PRIVATE_KEY_PEM" in runtime and '"SAFE_FETCH_CALLER_PRIVATE_KEY_PEM"' in main
    # The worker runs from the Digital Marketing adapter's release image with its own start command: no eighth image, no image setting.
    dma_image = (repo / "src/digital-marketing-agent/Dockerfile").read_text(encoding="utf-8")
    assert "safe-fetch-worker/main.py" in dma_image and "/app/safe_fetch_worker/" in dma_image
    assert not (repo / "src/safe-fetch-worker/Dockerfile").exists()
    assert 'image   = local.image_refs["agent-runtime-adapter-digital-marketing"]' in terraform
    assert 'command = ["python", "/app/safe_fetch_worker/main.py"]' in terraform
    assert "safe_fetch_worker.image" not in terraform
    assert re.search(r"safe_fetch_worker_port\s+= 8080", terraform)


class FakeVault:
    """A stand-in for az and openssl: a vault holding at most one secret, and keys that are recognisable only by the word FAKE."""

    def __init__(self, existing: str | None = None) -> None:
        self.value = existing
        self.writes: list[str] = []
        self.file_modes: list[int] = []

    def __call__(self, command: list[str], stdin: bytes | None = None) -> Any:
        import os
        import subprocess

        def done(code: int = 0, out: bytes = b"", err: bytes = b"") -> Any:
            return subprocess.CompletedProcess(command, code, out, err)

        if command[:4] == ["az", "keyvault", "secret", "show"]:
            return done(0, json.dumps(self.value).encode()) if self.value is not None else done(3, b"", b"ERROR: (SecretNotFound) not found")
        if command[:4] == ["az", "keyvault", "secret", "set"]:
            assert "--value" not in command and command[command.index("--output") + 1] == "none"
            path = command[command.index("--file") + 1]
            self.file_modes.append(os.stat(path).st_mode & 0o777)
            self.value = Path(path).read_text(encoding="ascii")
            self.writes.append(self.value)
            return done()
        if command[:3] == ["openssl", "genpkey", "-algorithm"]:
            return done(0, b"-----BEGIN PRIVATE KEY-----\nFAKE\n-----END PRIVATE KEY-----\n")
        if command[:3] == ["openssl", "pkey", "-pubout"]:
            return done(0, SAFE_FETCH_PUBLIC_KEY_PEM.encode()) if stdin is not None and b"FAKE" in stdin else done(1, b"", b"not a key")
        raise AssertionError(command)


def test_wc220_r067_the_caller_key_is_made_once_kept_in_the_vault_and_only_the_public_half_is_published(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import wc220_safe_fetch_caller_key as script

    vault = FakeVault()
    public_file, summary = tmp_path / "public.pem", tmp_path / "summary.md"
    arguments = ["--vault-name", "kv-waooaw-demo", "--public-key-file", str(public_file), "--summary-file", str(summary)]
    assert script.main(arguments, run=vault) == 0
    assert len(vault.writes) == 1 and vault.file_modes == [0o600]
    assert public_file.read_text(encoding="ascii") == SAFE_FETCH_PUBLIC_KEY_PEM and SAFE_FETCH_PUBLIC_KEY_PEM in summary.read_text(encoding="utf-8")
    first = capsys.readouterr().out
    assert "status=created" in first and "PRIVATE" not in first and "FAKE" not in first
    assert script.main(arguments, run=vault) == 0
    assert len(vault.writes) == 1  # a second run changes nothing and still yields the public key
    second = capsys.readouterr().out
    assert "status=present" in second and "PRIVATE" not in second and "FAKE" not in second
    assert "FAKE" not in public_file.read_text(encoding="ascii") + summary.read_text(encoding="utf-8")


def test_wc220_r067_a_present_secret_that_is_not_an_ed25519_key_is_never_overwritten(tmp_path: Path) -> None:
    import wc220_safe_fetch_caller_key as script

    vault = FakeVault(existing="something else")
    with pytest.raises(SystemExit):
        script.main(["--vault-name", "kv-waooaw-demo", "--public-key-file", str(tmp_path / "public.pem")], run=vault)
    assert vault.writes == [] and vault.value == "something else"
    assert not (tmp_path / "public.pem").exists()
    with pytest.raises(SystemExit):
        script.main(["--vault-name", "KV_BAD", "--public-key-file", str(tmp_path / "public.pem")], run=vault)


def test_wc220_r067_the_caller_key_step_is_demo_apply_only_and_the_script_never_prints_or_commits_the_private_half() -> None:
    repo = SETTINGS_DIR.parents[1]
    source = (repo / "scripts/wc220_safe_fetch_caller_key.py").read_text(encoding="utf-8")
    assert "BEGIN PRIVATE KEY" not in source and "--value" not in source and '"--output", "none"' in source
    engine = (repo / ".github/workflows/environment-deployment.yaml").read_text(encoding="utf-8")
    name = "      - name: Provision the safe-fetch caller key and publish only its public half"
    step = engine.split(name, 1)[1].split("\n      - name:", 1)[0]
    assert "if: inputs.apply && inputs.environment == 'demo' && inputs.provision_safe_fetch_caller_key" in step
    assert "scripts/wc220_safe_fetch_caller_key.py" in step and "--public-key-file wc220-safe-fetch-caller-public-key.pem" in step
    assert engine.count("wc220-safe-fetch-caller-public-key.pem") == 2  # the step writes it and the evidence artifact keeps it
    assert engine.index("      - name: Run private credential seeder") < engine.index(name) < engine.index("      - name: Decide WC-124 database chain reuse")
    deploy = (repo / ".github/workflows/deploy.yaml").read_text(encoding="utf-8")
    assert re.search(r"provision_safe_fetch_caller_key:\n(?:        .*\n)+?        type: boolean\n        default: false\n", engine)
    assert re.search(r"provision_safe_fetch_caller_key:\n(?:        .*\n)+?        default: false\n        type: boolean\n", deploy)
    assert 'true) test "$TARGET_ENVIRONMENT:$EXECUTION_MODE" = demo:apply' in deploy.split('PROVISION_SAFE_FETCH_CALLER_KEY" in', 1)[1]

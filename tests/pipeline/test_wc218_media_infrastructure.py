"""WC218 pack E infrastructure: the asset store and the Content Safety account as Terraform code, the media settings and the catalogue lines."""

# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §5 and §6 (WC218-R001, WC218-R002, WC218-R028)
# Constitutional basis: C-061, C-063
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from goal006_deployment_inputs import DMA_FEATURE_SETTING_TYPES, feature_settings_inputs

ROOT = Path(__file__).resolve().parents[2]
PHASE2 = ROOT / "infrastructure/terraform/phase2"
FOUNDATION = (PHASE2 / "modules/foundation/media.tf").read_text(encoding="utf-8")
WORKLOAD = (PHASE2 / "modules/workload/media.tf").read_text(encoding="utf-8")
FEATURE_SETTINGS = (PHASE2 / "modules/workload/feature-settings.tf").read_text(encoding="utf-8")
CATALOGUE = (ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc212-01-dma-engine-catalogue-and-registry.sql").read_text(
    encoding="utf-8"
)


def block(text: str, header: str) -> str:
    """The text of one top-level block, from its header line to the closing brace at column zero."""
    start = text.index(header)
    return text[start : text.index("\n}\n", start) + 3]


def test_wc218_r001_the_switches_default_off_and_are_demo_only() -> None:
    for name in ("dma_media_store_enabled", "dma_content_safety_enabled"):
        variable = block(FOUNDATION, f'variable "{name}"')
        assert re.search(r"default\s+= false", variable), name
        assert 'var.environment == "demo"' in variable, name
    assert not re.search(
        r"\bdma_media_store_enabled\b|\bdma_content_safety_enabled\b",
        (PHASE2 / "environments/demo/foundation/main.tf").read_text(),
    )
    for resource in re.findall(r'^resource "[a-z_]+" "(?:media|content_safety)[a-z_]*" \{\n  count = (.+)$', FOUNDATION, re.M):
        assert "dma_media_store_enabled" in resource or "dma_content_safety_enabled" in resource


def test_wc218_r001_the_asset_store_is_private_azure_ad_only_with_deletion_final() -> None:
    account = block(FOUNDATION, 'resource "azurerm_storage_account" "media"')
    for setting in (
        "shared_access_key_enabled       = false",
        "default_to_oauth_authentication = true",
        "allow_nested_items_to_be_public = false",
        "public_network_access_enabled   = false",
        'min_tls_version                 = "TLS1_2"',
        'default_action = "Deny"',
        "prevent_destroy = true",
    ):
        assert setting in account, setting
    final = block(FOUNDATION, 'resource "azapi_update_resource" "media_deletion_is_final"')
    for setting in (
        "deleteRetentionPolicy          = { enabled = false }",
        "containerDeleteRetentionPolicy = { enabled = false }",
        "isVersioningEnabled            = false",
        "changeFeed                     = { enabled = false }",
    ):
        assert setting in final, setting
    container = block(FOUNDATION, 'resource "azapi_resource" "media_container"')
    assert (
        'name      = "media-assets"' in container
        and 'publicAccess = "None"' in container
        and "blobServices/containers" in container
    )
    endpoint = block(FOUNDATION, 'resource "azurerm_private_endpoint" "media_blob"')
    assert 'subresource_names              = ["blob"]' in endpoint and "azurerm_private_dns_zone.media_blob[0].id" in endpoint
    assert 'name                = "privatelink.blob.core.windows.net"' in block(
        FOUNDATION, 'resource "azurerm_private_dns_zone" "media_blob"'
    )
    assert "azurerm_virtual_network.environment.id" in block(
        FOUNDATION, 'resource "azurerm_private_dns_zone_virtual_network_link" "media_blob"'
    )
    assert "delete_after_days_since_creation_greater_than = 120" in block(
        FOUNDATION, 'resource "azurerm_storage_management_policy" "media_backstop"'
    )
    assert 'category = "StorageDelete"' in FOUNDATION


def test_wc218_r001_no_key_no_sas_and_no_public_blob_anywhere_in_the_media_code() -> None:
    code = "\n".join(line for line in (FOUNDATION + "\n" + WORKLOAD).splitlines() if not line.lstrip().startswith("#"))
    for forbidden in (
        "primary_access_key",
        "secondary_access_key",
        "connection_string",
        "azurerm_storage_account_sas",
        "sas_token",
        "allow_blob_public_access",
        'publicAccess = "Blob"',
        'publicAccess = "Container"',
    ):
        assert forbidden not in code, forbidden
    assert "azurerm_key_vault_secret" not in code


def test_wc218_r001_two_role_assignments_on_the_container_and_nothing_for_anyone_else() -> None:
    assignments = re.findall(r'resource "azurerm_role_assignment" "(\w+)"', WORKLOAD)
    assert assignments == ["media_air_writer", "media_bp_reader", "content_safety_air"]
    writer = block(WORKLOAD, 'resource "azurerm_role_assignment" "media_air_writer"')
    reader = block(WORKLOAD, 'resource "azurerm_role_assignment" "media_bp_reader"')
    assert 'role_definition_name = "Storage Blob Data Contributor"' in writer and 'member["ai-runtime"]' in writer
    assert 'role_definition_name = "Storage Blob Data Reader"' in reader and 'member["business-platform"]' in reader
    for assignment in (writer, reader):
        assert (
            "scope                = var.media_container_resource_id" in assignment
            and "count = local.media_store_enabled" in assignment
        )
    for variable in (
        "media_container_resource_id",
        "content_safety_account_id",
        "media_store_account_url",
        "content_safety_endpoint",
    ):
        assert re.search(rf'variable "{variable}" \{{[^}}]*default\s+= null', WORKLOAD, re.S), variable
    assert "local.media_ai_runtime_environment" in FEATURE_SETTINGS


def test_wc218_r002_content_safety_is_s0_in_southindia_with_local_auth_off_and_a_private_endpoint() -> None:
    account = block(FOUNDATION, 'resource "azurerm_cognitive_account" "content_safety"')
    for setting in (
        'kind                          = "ContentSafety"',
        'sku_name                      = "S0"',
        "local_auth_enabled            = false",
        "public_network_access_enabled = false",
        "location                      = var.content_safety_location",
        'default_action = "Deny"',
    ):
        assert setting in account, setting
    assert re.search(r'variable "content_safety_location" \{[^}]*default\s+= "southindia"', FOUNDATION, re.S)
    assert "custom_subdomain_name" in account
    endpoint = block(FOUNDATION, 'resource "azurerm_private_endpoint" "content_safety"')
    assert 'subresource_names              = ["account"]' in endpoint
    assert "privatelink.cognitiveservices.azure.com" in block(FOUNDATION, 'resource "azurerm_private_dns_zone" "content_safety"')
    assert re.search(r'variable "content_safety_private_endpoint_enabled" \{[^}]*default\s+= true', FOUNDATION, re.S)
    role = block(WORKLOAD, 'resource "azurerm_role_assignment" "content_safety_air"')
    assert 'role_definition_name = "Cognitive Services User"' in role and 'member["ai-runtime"]' in role
    assert "preview" not in account.lower()  # no preview feature may be used (ADR-061)


def test_wc218_r002_the_scan_units_exist_in_the_catalogue_pending_the_founder() -> None:
    for unit in ("media.scan_image", "media.scan_text", "media.scan_waste"):
        assert f"('{unit}'," in CATALOGUE, unit
    assert (
        "'PENDING_FOUNDER_AUTH', NULL, NULL" in CATALOGUE
    )  # every cost is 0 until the Founder enters it through the Pricing Console
    assert "0, 0, 0, 0, TRUE" in CATALOGUE


@pytest.mark.parametrize("key", ["dma_media_images_enabled", "dma_media_uploads_enabled"])
def test_wc218_r028_the_media_switches_are_closed_booleans_off_by_default_and_never_valued_in_an_environment(key: str) -> None:
    assert DMA_FEATURE_SETTING_TYPES[key] is bool
    assert feature_settings_inputs({"feature_settings": {key: True}}) == {"feature_settings": {key: True}}
    for value in ("true", 1, None, "on"):
        with pytest.raises(ValueError, match=key):
            feature_settings_inputs({"feature_settings": {key: value}})
    assert re.search(rf"^\s+{key}\s+= optional\(bool, false\)$", FEATURE_SETTINGS, re.M)
    for environment in ("demo", "uat", "prod"):
        settings = json.loads((ROOT / f"infrastructure/platform-settings/{environment}.json").read_text(encoding="utf-8"))
        assert key not in settings.get("feature_settings", {}), environment


def test_wc218_r028_uploads_stay_off_in_production_and_reach_the_ai_runtime_under_the_name_it_reads() -> None:
    assert "dma_media_uploads_enabled stays off in Production" in FEATURE_SETTINGS
    runtime = FEATURE_SETTINGS[FEATURE_SETTINGS.index('"ai-runtime" = merge(') :]
    assert "DMA_MEDIA_UPLOADS_ENABLED      = tostring(var.feature_settings.dma_media_uploads_enabled)" in runtime
    assert "DMA_MEDIA_IMAGES_ENABLED       = tostring(var.feature_settings.dma_media_images_enabled)" in runtime
    reader = (ROOT / "src/ai-runtime/media/settings.py").read_text(encoding="utf-8")
    assert 'ENV_UPLOADS = "DMA_MEDIA_UPLOADS_ENABLED"' in reader and 'ENV_IMAGES = "DMA_MEDIA_IMAGES_ENABLED"' in reader
    script = (ROOT / "scripts/goal006_deployment_inputs.py").read_text(encoding="utf-8")
    assert 'configured_settings.get("dma_media_uploads_enabled") is True' in script

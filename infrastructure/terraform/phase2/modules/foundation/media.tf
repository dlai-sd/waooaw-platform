# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §5 and §6 (asset store and Content Safety; WC218-R001, WC218-R002)
# Implements: adr/ADR-061-content-safety-scanner-for-generated-media.md
# Constitutional basis: C-061, C-063
#
# Terraform code only. Both switches default to off and nothing here is applied until the Founder accepts ADR-061 and authorizes the
# spend. The asset store is a private blob container in a new storage account (the foundation had none): Azure AD only, no shared key,
# no SAS, no public access, deletion final (soft delete, versioning and change feed off, set through the control plane and read back
# after apply by the Docker/Demo evidence step). Content Safety is an S0 account in southindia with local keys off. The role
# assignments live in the workload module (modules/workload/media.tf), where the identities are.
# Unverified until a Demo what-if: private endpoint support for the Content Safety account kind, and whether the provider reads
# storage properties through the data plane when shared keys are off (storage_use_azuread).

variable "dma_media_store_enabled" {
  type        = bool
  description = "Creates the private media asset store (storage account, container, private endpoint, DNS). Demo only until the Founder authorises more."
  default     = false
  validation {
    condition     = !var.dma_media_store_enabled || var.environment == "demo"
    error_message = "The media asset store is created only in demo until the Founder authorises more."
  }
}

variable "dma_content_safety_enabled" {
  type        = bool
  description = "Creates the Azure AI Content Safety account for ADR-061. Demo only; needs ADR-061 accepted and the spend authorised by the Founder."
  default     = false
  validation {
    condition     = !var.dma_content_safety_enabled || var.environment == "demo"
    error_message = "The Content Safety account is created only in demo until the Founder authorises more."
  }
}

variable "content_safety_location" {
  type        = string
  description = "Region of the Content Safety account (image analysis is offered in southindia, not centralindia); a region move is a change of this value."
  default     = "southindia"
}

variable "content_safety_private_endpoint_enabled" {
  type        = bool
  description = "Creates the private endpoint for the Content Safety account. Support for this account kind is unverified; with it off the account is unreachable and the Founder and INST-007 decide the fallback."
  default     = true
}

locals {
  media_account_name = "stwaooaw${var.environment}media${substr(replace(azurerm_resource_group.environment.id, "-", ""), 15, 6)}"
  media_blob_service = var.dma_media_store_enabled ? "${azurerm_storage_account.media[0].id}/blobServices/default" : null
}

resource "azurerm_storage_account" "media" {
  count = var.dma_media_store_enabled ? 1 : 0

  name                            = local.media_account_name
  location                        = azurerm_resource_group.environment.location
  resource_group_name             = azurerm_resource_group.environment.name
  account_kind                    = "StorageV2"
  account_tier                    = "Standard"
  account_replication_type        = var.media_store_zrs_enabled ? "ZRS" : "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  allow_nested_items_to_be_public = false
  public_network_access_enabled   = false
  tags                            = local.tags

  network_rules {
    default_action = "Deny"
    bypass         = ["None"]
  }

  # Assets are data-bearing: a teardown of the workload or a flipped switch must not delete them.
  lifecycle {
    prevent_destroy = true
  }
}

# Deletion is final: a soft-deleted blob would survive a data-erasure request, so every retention feature is switched off here and
# read back after apply (pack E section 7; Platform Architect request 3 item 3.4).
resource "azapi_update_resource" "media_deletion_is_final" {
  count = var.dma_media_store_enabled ? 1 : 0

  type        = "Microsoft.Storage/storageAccounts/blobServices@2023-05-01"
  resource_id = local.media_blob_service
  body = {
    properties = {
      deleteRetentionPolicy          = { enabled = false }
      containerDeleteRetentionPolicy = { enabled = false }
      isVersioningEnabled            = false
      changeFeed                     = { enabled = false }
    }
  }
}

# Created through the control plane: the data-plane route would need the private runner to reach this account with shared keys off.
resource "azapi_resource" "media_container" {
  count = var.dma_media_store_enabled ? 1 : 0

  type      = "Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01"
  name      = "media-assets"
  parent_id = local.media_blob_service
  body = {
    properties = {
      publicAccess = "None"
    }
  }

  depends_on = [azapi_update_resource.media_deletion_is_final]

  lifecycle {
    prevent_destroy = true
  }
}

resource "azurerm_private_dns_zone" "media_blob" {
  count = var.dma_media_store_enabled ? 1 : 0

  name                = "privatelink.blob.core.windows.net"
  resource_group_name = azurerm_resource_group.environment.name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "media_blob" {
  count = var.dma_media_store_enabled ? 1 : 0

  name                  = "link-${local.name}-media-blob"
  resource_group_name   = azurerm_resource_group.environment.name
  private_dns_zone_name = azurerm_private_dns_zone.media_blob[0].name
  virtual_network_id    = azurerm_virtual_network.environment.id
  tags                  = local.tags
}

resource "azurerm_private_endpoint" "media_blob" {
  count = var.dma_media_store_enabled ? 1 : 0

  name                = "pe-${local.name}-media"
  location            = azurerm_resource_group.environment.location
  resource_group_name = azurerm_resource_group.environment.name
  subnet_id           = azurerm_subnet.private_endpoints.id
  tags                = local.tags

  private_service_connection {
    name                           = "psc-${local.name}-media"
    private_connection_resource_id = azurerm_storage_account.media[0].id
    subresource_names              = ["blob"]
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = "zone-${local.name}-media"
    private_dns_zone_ids = [azurerm_private_dns_zone.media_blob[0].id]
  }
}

# A backstop only: the application deletes by the retention rule set; these rules never act earlier than policy (120 days).
resource "azurerm_storage_management_policy" "media_backstop" {
  count = var.dma_media_store_enabled ? 1 : 0

  storage_account_id = azurerm_storage_account.media[0].id

  dynamic "rule" {
    for_each = ["draft", "discarded"]
    content {
      name    = "ceiling-${rule.value}"
      enabled = true
      filters {
        blob_types   = ["blockBlob"]
        prefix_match = ["media-assets/"]
        match_blob_index_tag {
          name      = "class"
          operation = "=="
          value     = rule.value
        }
      }
      actions {
        base_blob {
          delete_after_days_since_creation_greater_than = 120
        }
      }
    }
  }
}

resource "azurerm_monitor_diagnostic_setting" "media_blob" {
  count = var.dma_media_store_enabled ? 1 : 0

  name                       = "diag-${local.name}-media"
  target_resource_id         = local.media_blob_service
  log_analytics_workspace_id = azurerm_log_analytics_workspace.environment.id

  enabled_log {
    category = "StorageRead"
  }
  enabled_log {
    category = "StorageWrite"
  }
  enabled_log {
    category = "StorageDelete"
  }
}

resource "azurerm_cognitive_account" "content_safety" {
  count = var.dma_content_safety_enabled ? 1 : 0

  name                          = "cs-${local.name}"
  location                      = var.content_safety_location
  resource_group_name           = azurerm_resource_group.environment.name
  kind                          = "ContentSafety"
  sku_name                      = "S0"
  custom_subdomain_name         = "cs-${local.name}"
  local_auth_enabled            = false
  public_network_access_enabled = false
  tags                          = local.tags

  network_acls {
    default_action = "Deny"
  }
}

resource "azurerm_private_dns_zone" "content_safety" {
  count = var.dma_content_safety_enabled && var.content_safety_private_endpoint_enabled ? 1 : 0

  name                = "privatelink.cognitiveservices.azure.com"
  resource_group_name = azurerm_resource_group.environment.name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "content_safety" {
  count = var.dma_content_safety_enabled && var.content_safety_private_endpoint_enabled ? 1 : 0

  name                  = "link-${local.name}-content-safety"
  resource_group_name   = azurerm_resource_group.environment.name
  private_dns_zone_name = azurerm_private_dns_zone.content_safety[0].name
  virtual_network_id    = azurerm_virtual_network.environment.id
  tags                  = local.tags
}

# The endpoint sits in the platform VNet (centralindia) and the account in southindia; cross-region is expected to work and is proven in Demo.
resource "azurerm_private_endpoint" "content_safety" {
  count = var.dma_content_safety_enabled && var.content_safety_private_endpoint_enabled ? 1 : 0

  name                = "pe-${local.name}-content-safety"
  location            = azurerm_resource_group.environment.location
  resource_group_name = azurerm_resource_group.environment.name
  subnet_id           = azurerm_subnet.private_endpoints.id
  tags                = local.tags

  private_service_connection {
    name                           = "psc-${local.name}-content-safety"
    private_connection_resource_id = azurerm_cognitive_account.content_safety[0].id
    subresource_names              = ["account"]
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = "zone-${local.name}-content-safety"
    private_dns_zone_ids = [azurerm_private_dns_zone.content_safety[0].id]
  }
}

output "media_account_name" {
  value = var.dma_media_store_enabled ? azurerm_storage_account.media[0].name : null
}

output "media_account_url" {
  value = var.dma_media_store_enabled ? azurerm_storage_account.media[0].primary_blob_endpoint : null
}

output "media_container_resource_id" {
  value = var.dma_media_store_enabled ? azapi_resource.media_container[0].id : null
}

output "content_safety_account_id" {
  value = var.dma_content_safety_enabled ? azurerm_cognitive_account.content_safety[0].id : null
}

output "content_safety_endpoint" {
  value = var.dma_content_safety_enabled ? azurerm_cognitive_account.content_safety[0].endpoint : null
}

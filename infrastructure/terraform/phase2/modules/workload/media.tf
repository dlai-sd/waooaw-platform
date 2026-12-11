# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §5.1 item 3.3 and §6.2 item 4.3 (WC218-R001, WC218-R002)
# Constitutional basis: C-061, C-063
#
# Managed-identity access only; no key, no SAS. AIR writes and deletes assets (it needs list for retention and erasure) and holds the
# one Content Safety role; BP reads assets for delivery. PR, CE, DMA, the deployment and verification identities and the Founder hold
# no data-plane role. Both inputs default to null (off); the foundation module's outputs fill them once the Founder authorises the spend.

variable "media_container_resource_id" {
  type        = string
  description = "Resource id of the private media-assets container (foundation output media_container_resource_id). Null keeps the two role assignments off."
  default     = null
  validation {
    condition     = var.media_container_resource_id == null || can(regex("/blobServices/default/containers/media-assets$", var.media_container_resource_id))
    error_message = "The media container id must be the media-assets container."
  }
}

variable "content_safety_account_id" {
  type        = string
  description = "Resource id of the Content Safety account (foundation output content_safety_account_id). Null keeps its role assignment off."
  default     = null
}

variable "media_store_account_url" {
  type        = string
  description = "Non-secret blob endpoint of the media account for AIR and BP (foundation output media_account_url)."
  default     = null
}

variable "content_safety_endpoint" {
  type        = string
  description = "Non-secret Content Safety endpoint for AIR (foundation output content_safety_endpoint)."
  default     = null
}

locals {
  media_store_enabled = var.workload_enabled && var.media_container_resource_id != null
  # Added to the AIR environment map in feature-settings.tf; empty while the store and the scanner do not exist.
  media_ai_runtime_environment = merge(
    var.media_store_account_url == null ? {} : { MEDIA_STORE_ACCOUNT_URL = var.media_store_account_url },
    var.content_safety_endpoint == null ? {} : { CONTENT_SAFETY_ENDPOINT = var.content_safety_endpoint },
  )
}

resource "azurerm_role_assignment" "media_air_writer" {
  count = local.media_store_enabled ? 1 : 0

  scope                = var.media_container_resource_id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.member["ai-runtime"].principal_id
}

resource "azurerm_role_assignment" "media_bp_reader" {
  count = local.media_store_enabled ? 1 : 0

  scope                = var.media_container_resource_id
  role_definition_name = "Storage Blob Data Reader"
  principal_id         = azurerm_user_assigned_identity.member["business-platform"].principal_id
}

resource "azurerm_role_assignment" "content_safety_air" {
  count = var.workload_enabled && var.content_safety_account_id != null ? 1 : 0

  scope                = var.content_safety_account_id
  role_definition_name = "Cognitive Services User"
  principal_id         = azurerm_user_assigned_identity.member["ai-runtime"].principal_id
}

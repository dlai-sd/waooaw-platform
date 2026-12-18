# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 and §4.2 item 2.2 (the fetch worker app, its private-endpoint ingress, identity and caller key) (WC220-R067)
# Constitutional basis: C-041, C-062, C-063
#
# Terraform code only; nothing here is applied and no value is committed. The worker app runs in the fetch environment that the foundation module
# creates behind dma_fetch_worker_enabled (Demo only, off by default), and the Professional Runtime is given its address and the key it signs with.
# Every resource below is off unless the foundation environment exists (its outputs fill fetch_environment_id and fetch_environment_default_domain)
# and safe_fetch_worker.enabled is true, so a plan with the defaults changes nothing.
#
# The caller key is an Ed25519 pair made by the operator. The private half is a Key Vault secret the operator writes (never Terraform, which holds no
# value) and only the Professional Runtime reads, through its own identity, as SAFE_FETCH_CALLER_PRIVATE_KEY_PEM. The public half is configuration,
# not a secret: the worker reads it as SAFE_FETCH_CALLER_PUBLIC_KEY_PEM, and it is registered by being the value of safe_fetch_worker.caller_public_key_pem.
# The worker holds no secret and its identity holds no role: it needs no vault, and its network could not reach one (the fetch subnet denies every
# private range). Business Platform does not read the worker, so it gets neither setting.
#
# The Professional Runtime reaches the worker through a private endpoint on the fetch environment with a private DNS zone linked to the platform
# network (foundation module, modules/foundation/fetch-worker.tf; no peering exists or is added). The worker's address is therefore
# https://<app>.<default domain> with no ".internal." label: public network access is Disabled on that environment, so the ingress below is
# "external" only in the sense that it accepts the private endpoint. The first apply must prove the path from the Professional Runtime.
#
# Not decided here: how the worker image is built, scanned, signed and published (it is not one of the seven release members), so safe_fetch_worker.image
# stays a digest the Founder supplies. Until the foundation switch, the image, the key and this block are all set, the address is absent and a page is
# reported as one the agent could not read, which is the safe state.

variable "safe_fetch_worker" {
  description = "The DMA safe-fetch worker app and the Professional Runtime's address and key for it: off by default, Demo only, and needs the immutable image, the caller public key and the statement that the private key is already in the Key Vault."
  type = object({
    enabled               = optional(bool, false)
    image                 = optional(string)
    caller_public_key_pem = optional(string)
    private_key_in_vault  = optional(bool, false)
  })
  default = {}

  validation {
    condition     = !var.safe_fetch_worker.enabled || var.environment == "demo"
    error_message = "The safe-fetch worker is wired for Demo only until the Founder authorises more."
  }

  validation {
    condition = !var.safe_fetch_worker.enabled || (
      var.safe_fetch_worker.image != null &&
      can(regex("^[a-z0-9][a-z0-9./_-]{0,200}@sha256:[0-9a-f]{64}$", coalesce(var.safe_fetch_worker.image, "-")))
    )
    error_message = "The safe-fetch worker image must be an immutable digest reference."
  }

  validation {
    condition = !var.safe_fetch_worker.enabled || (
      var.safe_fetch_worker.caller_public_key_pem != null &&
      can(regex("^-----BEGIN PUBLIC KEY-----\\n[A-Za-z0-9+/=\\n]{40,200}-----END PUBLIC KEY-----\\n?$", coalesce(var.safe_fetch_worker.caller_public_key_pem, "-")))
    )
    error_message = "The safe-fetch caller public key must be a PEM public key."
  }

  validation {
    condition     = !var.safe_fetch_worker.enabled || var.safe_fetch_worker.private_key_in_vault
    error_message = "The safe-fetch worker stays off until the caller private key is in the Key Vault under safe-fetch-caller-private-key."
  }
}

variable "fetch_environment_id" {
  type        = string
  description = "Resource id of the fetch Container Apps environment (foundation output fetch_environment_id). Null while the foundation switch is off."
  default     = null
}

variable "fetch_environment_default_domain" {
  type        = string
  description = "Default domain of the fetch environment (foundation output fetch_environment_default_domain). Null while the foundation switch is off."
  default     = null
}

locals {
  safe_fetch_worker_enabled         = var.workload_enabled && var.safe_fetch_worker.enabled && var.fetch_environment_id != null && var.fetch_environment_default_domain != null
  safe_fetch_worker_name            = "ca-${var.environment}-safe-fetch"
  safe_fetch_worker_port            = 8080
  safe_fetch_caller_key_secret_name = "safe-fetch-caller-private-key"
  # An app whose ingress is external answers on <app>.<default domain>; the private endpoint's DNS zone makes that name resolve inside the platform network.
  safe_fetch_worker_url = local.safe_fetch_worker_enabled ? "https://${local.safe_fetch_worker_name}.${var.fetch_environment_default_domain}" : null
  safe_fetch_caller_secret_uris = local.safe_fetch_worker_enabled ? {
    (local.safe_fetch_caller_key_secret_name) = "${trimsuffix(var.key_vault_secret_uris["professional-runtime"], "/professional-runtime")}/${local.safe_fetch_caller_key_secret_name}"
  } : {}
  safe_fetch_caller_secret_resource_ids = local.safe_fetch_worker_enabled ? {
    (local.safe_fetch_caller_key_secret_name) = "${trimsuffix(var.key_vault_secret_resource_ids["professional-runtime"], "/professional-runtime")}/${local.safe_fetch_caller_key_secret_name}"
  } : {}
  # Added to the Professional Runtime environment map in main.tf; empty while the worker is off, so the runtime reads no site.
  safe_fetch_runtime = local.safe_fetch_worker_enabled ? { SAFE_FETCH_WORKER_URL = local.safe_fetch_worker_url } : {}
}

# Turning the switch on with no fetch environment would otherwise leave the wiring silently off; this refuses the plan instead.
resource "terraform_data" "safe_fetch_inputs" {
  count = var.safe_fetch_worker.enabled ? 1 : 0

  lifecycle {
    precondition {
      condition     = var.fetch_environment_id != null && var.fetch_environment_default_domain != null
      error_message = "safe_fetch_worker.enabled needs the fetch environment: set dma_fetch_worker_enabled in the Demo foundation first."
    }
  }
}

resource "azurerm_user_assigned_identity" "safe_fetch" {
  count = local.safe_fetch_worker_enabled ? 1 : 0

  name                = "id-${var.environment}-safe-fetch"
  location            = var.location
  resource_group_name = var.resource_group_name
}

# Only the Professional Runtime reads the caller private key, and only that one secret.
resource "azurerm_role_assignment" "safe_fetch_caller_secret" {
  for_each = local.safe_fetch_caller_secret_resource_ids

  scope                = each.value
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.member["professional-runtime"].principal_id
}

resource "azurerm_container_app" "safe_fetch" {
  count = local.safe_fetch_worker_enabled ? 1 : 0

  name                         = "ca-${var.environment}-safe-fetch"
  container_app_environment_id = var.fetch_environment_id
  resource_group_name          = var.resource_group_name
  revision_mode                = "Single"
  max_inactive_revisions       = 1
  workload_profile_name        = "Consumption"

  identity {
    type         = "UserAssigned"
    identity_ids = concat([azurerm_user_assigned_identity.safe_fetch[0].id], local.image_pull_identity_ids)
  }

  dynamic "registry" {
    for_each = local.image_pull_identity_ids
    content {
      server   = var.image_registry_server
      identity = registry.value
    }
  }

  template {
    min_replicas = 1
    max_replicas = 5

    http_scale_rule {
      name                = "concurrent-requests"
      concurrent_requests = "10"
    }

    container {
      name   = "safe-fetch"
      image  = var.safe_fetch_worker.image
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name  = "WAOOAW_ENVIRONMENT"
        value = var.environment
      }

      env {
        name  = "SAFE_FETCH_CALLER_PUBLIC_KEY_PEM"
        value = var.safe_fetch_worker.caller_public_key_pem
      }

      env {
        name  = "SAFE_FETCH_HOSTILE_SCREEN"
        value = "true"
      }

      startup_probe {
        transport               = "TCP"
        port                    = local.safe_fetch_worker_port
        interval_seconds        = 5
        timeout                 = 3
        failure_count_threshold = 30
      }

      readiness_probe {
        transport               = "TCP"
        port                    = local.safe_fetch_worker_port
        interval_seconds        = 10
        timeout                 = 3
        failure_count_threshold = 3
        success_count_threshold = 1
      }
    }
  }

  ingress {
    # Reachable only through the private endpoint: the fetch environment has public network access Disabled (foundation module).
    external_enabled = true
    target_port      = local.safe_fetch_worker_port
    transport        = "auto"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  depends_on = [terraform_data.safe_fetch_inputs]
}

# Non-secret facts for the qualification run and the Founder's record; null while the worker is off.
output "safe_fetch_worker_contract" {
  value = local.safe_fetch_worker_enabled ? {
    app_name            = local.safe_fetch_worker_name
    url                 = local.safe_fetch_worker_url
    secret_name         = local.safe_fetch_caller_key_secret_name
    identity_client_id  = azurerm_user_assigned_identity.safe_fetch[0].client_id
    caller_key_consumer = "professional-runtime"
  } : null
}

variable "environment" {
  type = string
}

variable "auth_preview_origin" {
  type        = string
  default     = null
  nullable    = true
  description = "Exact Demo-only Codespaces origin for the public PKCE authentication preview client."

  validation {
    condition = var.auth_preview_origin == null || (
      var.environment == "demo" &&
      can(regex("^https://[a-z0-9-]+-[0-9]+[.]app[.]github[.]dev$", var.auth_preview_origin))
    )
    error_message = "Authentication preview origin must be one exact Demo Codespaces HTTPS origin without a path or wildcard."
  }
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "container_app_environment_id" {
  type = string
}

variable "container_app_environment_default_domain" {
  type    = string
  default = "unconfigured.invalid"
}

variable "persistent_state_enabled" {
  type        = bool
  default     = false
  description = "Route Demo/UAT authority traffic through the dedicated PgBouncer dependency."

  validation {
    condition     = !var.persistent_state_enabled || contains(["demo", "uat"], var.environment)
    error_message = "Persistent-state workload routing is authorized only for Demo and UAT."
  }
}

variable "postgresql_server_fqdn" {
  type        = string
  default     = null
  nullable    = true
  description = "Private Flexible Server hostname consumed only by PgBouncer."

  validation {
    condition     = !var.persistent_state_enabled || can(regex("^[a-z0-9-]+[.]postgres[.]database[.]azure[.]com$", var.postgresql_server_fqdn))
    error_message = "Persistent-state workloads require the private Flexible Server FQDN."
  }
}

variable "database_secret_uris" {
  type        = map(string)
  default     = {}
  description = "Distinct immutable-version database credential references by principal."

  validation {
    condition = !var.persistent_state_enabled || (
      toset(keys(var.database_secret_uris)) == toset(var.environment == "demo" ? [
        "constitutional-engine", "business-platform", "billing-engine", "professional-runtime", "ai-runtime",
        "billing-migration", "keycloak", "keycloak-migration", "pgbouncer",
        "database-update", "temporal", "temporal-migration",
        ] : [
        "constitutional-engine", "business-platform", "billing-engine", "professional-runtime", "ai-runtime",
        "billing-migration", "keycloak", "keycloak-migration", "pgbouncer",
        "database-update",
      ]) &&
      alltrue([for uri in values(var.database_secret_uris) : can(regex("^https://[^/]+[.]vault[.]azure[.]net/secrets/[^/]+/[^/]+$", uri))])
    )
    error_message = "Persistent-state workloads require the exact runtime, migration, and PgBouncer database credential references."
  }
}

variable "application_activation_enabled" {
  type        = bool
  default     = true
  description = "Starts application minimum replicas after runtime dependencies are healthy."
}

variable "dependency_activation_enabled" {
  type        = bool
  default     = false
  description = "Starts runtime dependencies before application revisions are activated."
}

variable "database_secret_resource_ids" {
  type        = map(string)
  default     = {}
  description = "RBAC scopes for the distinct database credential references."

  validation {
    condition = !var.persistent_state_enabled || (
      toset(keys(var.database_secret_resource_ids)) == toset(keys(var.database_secret_uris)) &&
      alltrue([for id in values(var.database_secret_resource_ids) : can(regex("^/subscriptions/.+/secrets/[^/]+$", id))])
    )
    error_message = "Every database credential requires one Key Vault secret RBAC scope."
  }
}

variable "web_custom_hostname" {
  type        = string
  default     = null
  nullable    = true
  description = "Optional public custom hostname for the customer web application."

  validation {
    condition     = var.web_custom_hostname == null || can(regex("^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])$", var.web_custom_hostname))
    error_message = "Web custom hostname must be a lowercase DNS hostname without a scheme or path."
  }
}

variable "identity_custom_hostname" {
  type        = string
  default     = null
  nullable    = true
  description = "Optional public custom hostname for the identity edge."

  validation {
    condition     = var.identity_custom_hostname == null || can(regex("^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])$", var.identity_custom_hostname))
    error_message = "Identity custom hostname must be a lowercase DNS hostname without a scheme or path."
  }
}

variable "api_custom_hostname" {
  type        = string
  default     = null
  nullable    = true
  description = "Optional public custom hostname for the Business Platform API."

  validation {
    condition     = var.api_custom_hostname == null || can(regex("^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])$", var.api_custom_hostname))
    error_message = "API custom hostname must be a lowercase DNS hostname without a scheme or path."
  }
}

variable "verification_principal_id" {
  type        = string
  description = "Independent verification identity permitted only to execute the scoped internal probe job."
  default     = null
  nullable    = true
}

variable "image_digests" {
  type = map(string)
  validation {
    condition = (
      length(var.image_digests) == 7 &&
      alltrue([for image in values(var.image_digests) : can(regex("@sha256:[0-9a-f]{64}$", image))])
    )
    error_message = "Exactly seven immutable sha256 image references are required."
  }
}

variable "dma_admission_content_digest" {
  type        = string
  description = "Immutable SHA-256 digest of the admitted DMA Release 1 content."
  validation {
    condition     = can(regex("^sha256:[0-9a-f]{64}$", var.dma_admission_content_digest))
    error_message = "DMA admission content digest must be an immutable sha256 digest."
  }
}

variable "key_vault_secret_uris" {
  type = map(string)
  validation {
    condition = (
      toset(keys(var.key_vault_secret_uris)) == toset(keys(var.image_digests)) &&
      alltrue([for uri in values(var.key_vault_secret_uris) : can(regex("^https://[^/]+[.]vault[.]azure[.]net/secrets/[^/]+$", uri))])
    )
    error_message = "Every release member requires one versionless Key Vault secret URI."
  }
}

variable "key_vault_secret_resource_ids" {
  type = map(string)
  validation {
    condition = (
      toset(keys(var.key_vault_secret_resource_ids)) == toset(keys(var.image_digests)) &&
      alltrue([for id in values(var.key_vault_secret_resource_ids) : can(regex("^/subscriptions/.+/secrets/[^/]+$", id))])
    )
    error_message = "Every release member requires one Key Vault secret RBAC resource ID."
  }
}

variable "ce_min_replicas" {
  type    = number
  default = 0
}

variable "pr_min_replicas" {
  type    = number
  default = 0
  # WC219-R052: Production never starts with a single Professional Runtime replica (PA I-9); the floor is a Terraform fact, not a convention.
  validation {
    condition     = var.environment != "prod" || var.pr_min_replicas >= 2
    error_message = "Production needs pr_min_replicas of at least 2 before any Production start (WC219-R052)."
  }
}

variable "billing_min_replicas" {
  description = "Billing engine minimum replicas. Business Platform reaches the private mutual-TLS port 5444, which does not wake a scaled-to-zero replica, so one replica stays warm."
  type        = number
  default     = 1
  validation {
    condition     = var.billing_min_replicas >= 0 && var.billing_min_replicas <= 1
    error_message = "Billing engine minimum replicas must be zero or one."
  }
}

variable "bp_min_replicas" {
  type    = number
  default = 0
  validation {
    condition     = var.bp_min_replicas >= 0 && var.bp_min_replicas <= 1
    error_message = "Business Platform minimum replicas must be zero or one."
  }
}

variable "air_min_replicas" {
  description = "AI runtime minimum replicas. The private mutual-TLS port does not wake a scaled-to-zero replica, so the Founder provider probe needs one warm replica."
  type        = number
  default     = 1
  validation {
    condition     = var.air_min_replicas >= 0 && var.air_min_replicas <= 1
    error_message = "AI runtime minimum replicas must be zero or one."
  }
}

variable "web_min_replicas" {
  type    = number
  default = 0
  validation {
    condition     = var.web_min_replicas >= 0 && var.web_min_replicas <= 1
    error_message = "Web minimum replicas must be zero or one."
  }
}

variable "max_replicas" {
  type    = number
  default = 10
  validation {
    condition     = var.max_replicas > 0 && var.max_replicas <= 10
    error_message = "ADR-027 limits each offline workload contract to 10 replicas."
  }
}

variable "workload_enabled" {
  type        = bool
  description = "False after lease expiry or revocation; removes disposable workload resources from desired state."
  default     = true
}

# The Demo root passes it in and the module only validates it (Demo must name its data generation).
# tflint-ignore: terraform_unused_declarations
variable "demo_data_generation_id" {
  type        = string
  description = "Immutable identifier for the disposable Demo data generation."
  default     = null
  nullable    = true
  validation {
    condition     = var.environment != "demo" || can(regex("^sha256:[0-9a-f]{64}$", var.demo_data_generation_id))
    error_message = "Demo requires a sha256-bound disposable data generation identifier."
  }
}

# The Demo root passes it in and the module only validates it (Demo must name its fixture).
# tflint-ignore: terraform_unused_declarations
variable "demo_fixture_digest" {
  type        = string
  description = "SHA-256 digest of the complete synthetic Demo fixture inputs."
  default     = null
  nullable    = true
  validation {
    condition     = var.environment != "demo" || can(regex("^[0-9a-f]{64}$", var.demo_fixture_digest))
    error_message = "Demo requires an exact synthetic fixture digest."
  }
}

variable "identity_hmac_active_version" {
  type        = string
  description = "Stable version identifier for the active identity HMAC key."
  default     = "v1"
  validation {
    condition     = can(regex("^[A-Za-z0-9_-]+$", var.identity_hmac_active_version))
    error_message = "Identity HMAC active version must be alphanumeric with optional hyphens or underscores."
  }
}

variable "image_registry_server" {
  type        = string
  description = "Environment ACR mirror login server; empty pulls release images from GHCR (WC-127)."
  default     = ""
  validation {
    condition     = var.image_registry_server == "" || can(regex("^acrwaooaw${var.environment}[0-9a-f]{6}[.]azurecr[.]io$", var.image_registry_server))
    error_message = "Image registry server must be empty or this environment's WAOOAW ACR mirror."
  }
}

variable "image_pull_identity_id" {
  type        = string
  description = "AcrPull user-assigned identity used with image_registry_server."
  default     = ""
  validation {
    condition = (
      (var.image_pull_identity_id == "") == (var.image_registry_server == "") &&
      (var.image_pull_identity_id == "" || can(regex("/providers/Microsoft[.]ManagedIdentity/userAssignedIdentities/id-waooaw-${var.environment}-image-pull$", var.image_pull_identity_id)))
    )
    error_message = "Image pull identity must accompany the image registry server and be this environment's image-pull identity."
  }
}

variable "ghcr_packages_public" {
  type        = bool
  description = "Administrator attestation that all exact-seven GHCR packages allow anonymous digest pulls."
  default     = false
}

variable "web_session_mode" {
  type        = string
  description = "Server-side session migration state. Enabling shadow or enforced requires the complete WC-123 runtime contract."

  validation {
    condition     = contains(["disabled", "shadow", "enforced"], var.web_session_mode)
    error_message = "Web session mode must be disabled, shadow, or enforced."
  }
}

variable "otlp_endpoint" {
  type        = string
  default     = null
  nullable    = true
  description = "OTLP collector address for the Business Platform, Billing Engine and web application (ADR-054 W4, WC107-R018). Null keeps trace export off; the collector itself is a separate Founder-authorized change."

  validation {
    condition     = var.otlp_endpoint == null || can(regex("^https?://[A-Za-z0-9.-]+(:[0-9]+)?(/.*)?$", var.otlp_endpoint))
    error_message = "The OTLP endpoint must be null or an http or https address."
  }
}

variable "web_diagnostic_detail" {
  type        = string
  default     = "standard"
  description = "Web server failure-log detail. stack adds redacted error messages and stack frames; credentials, tokens, cookies and payloads are never logged."

  validation {
    condition     = contains(["standard", "stack"], var.web_diagnostic_detail)
    error_message = "Web diagnostic detail must be standard or stack."
  }
}

variable "auth_abuse_redis_url" {
  type        = string
  default     = null
  nullable    = true
  sensitive   = true
  description = "Environment-local authentication limiter endpoint. Production receives the private HA foundation output."

  validation {
    condition = (
      var.environment != "prod" ||
      !var.workload_enabled ||
      (var.auth_abuse_redis_url != null && can(regex("^rediss://[^/]+:6380/0$", var.auth_abuse_redis_url)))
    )
    error_message = "An active Production workload requires the private TLS HA Redis foundation endpoint."
  }
}

variable "web_session_config_digest" {
  type        = string
  default     = null
  nullable    = true
  description = "Accepted WC-123 Web session configuration digest."

  validation {
    condition     = var.web_session_mode == "disabled" || can(regex("^sha256:[0-9a-f]{64}$", var.web_session_config_digest))
    error_message = "Enabled Web session authority requires an immutable configuration digest."
  }
}

variable "web_session_expected_config_digest" {
  type        = string
  default     = null
  nullable    = true
  description = "Independently accepted WC-123 Web session configuration digest."

  validation {
    condition     = var.web_session_mode == "disabled" || can(regex("^sha256:[0-9a-f]{64}$", var.web_session_expected_config_digest))
    error_message = "Enabled Web session authority requires an independently accepted configuration digest."
  }
}

variable "web_session_telemetry_route_digest" {
  type        = string
  default     = null
  nullable    = true
  description = "Accepted WC-123 telemetry route digest."

  validation {
    condition     = var.web_session_mode == "disabled" || can(regex("^sha256:[0-9a-f]{64}$", var.web_session_telemetry_route_digest))
    error_message = "Enabled Web session authority requires an immutable telemetry route digest."
  }
}

variable "web_session_expected_telemetry_route_digest" {
  type        = string
  default     = null
  nullable    = true
  description = "Independently accepted WC-123 telemetry route digest."

  validation {
    condition     = var.web_session_mode == "disabled" || can(regex("^sha256:[0-9a-f]{64}$", var.web_session_expected_telemetry_route_digest))
    error_message = "Enabled Web session authority requires an independently accepted telemetry route digest."
  }
}

variable "web_session_deploy_version" {
  type        = string
  default     = "wc123-auth-session-v1"
  description = "Schema-compatible WC-123 Web session deploy version."

  validation {
    condition     = can(regex("^wc123-auth-session-v[0-9]+$", var.web_session_deploy_version))
    error_message = "Web session deploy version must use the accepted wc123-auth-session-vN form."
  }
}

variable "web_session_handle_digest_write_version" {
  type        = string
  default     = "v1"
  description = "Active write version for the WC-123 session-handle digest keyring."

  validation {
    condition     = can(regex("^v[1-9][0-9]*$", var.web_session_handle_digest_write_version))
    error_message = "Session-handle digest write version must use the accepted vN form."
  }
}

variable "web_session_protocol_digest_write_version" {
  type        = string
  default     = "v1"
  description = "Active write version for the WC-123 protocol digest keyring."

  validation {
    condition     = can(regex("^v[1-9][0-9]*$", var.web_session_protocol_digest_write_version))
    error_message = "Protocol digest write version must use the accepted vN form."
  }
}

variable "web_session_token_envelope_write_version" {
  type        = string
  default     = "v1"
  description = "Active write version for the WC-123 token-envelope keyring."

  validation {
    condition     = can(regex("^v[1-9][0-9]*$", var.web_session_token_envelope_write_version))
    error_message = "Token-envelope write version must use the accepted vN form."
  }
}

variable "environment_spend_hard_maximum_inr" {
  type        = number
  default     = 100
  description = "Hard ceiling in INR on the environment's rolling 24-hour model and messaging exposure (EnvironmentSpend__HardMaximumInr). Business Platform refuses a conversation reply that would pass it, before any provider call. It can only tighten the approved activation's own maximum, never widen it."

  validation {
    condition     = var.environment_spend_hard_maximum_inr > 0 && var.environment_spend_hard_maximum_inr <= 500 && var.environment_spend_hard_maximum_inr == floor(var.environment_spend_hard_maximum_inr * 100) / 100
    error_message = "The environment spend ceiling must be greater than 0 and at most 500 INR (the Business Platform default), in whole paise."
  }
}
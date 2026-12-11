# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R051
# Implements: adr/ADR-015-temporal-workflow-orchestration.md (cost premise) and the platform architecture PA 1.9, I-8
# Constitutional basis: C-009, C-063
#
# Terraform code only; nothing here is applied and no value is committed. UAT runs no self-hosted Temporal server (that is Demo only), so
# its workflows need Temporal Cloud. The switch is off by default and refuses to turn on without three things stated: the namespace and
# address (non-secret), the Founder's acceptance of the ADR-015 cost premise, and that the client certificate and key already sit in the
# environment Key Vault under the two names below. Terraform never holds either value: the Professional Runtime reads both through its
# own identity and finds them as files (it already connects with TEMPORAL_CLOUD_CERT_PATH and TEMPORAL_CLOUD_KEY_PATH). Retention is a
# property of the Temporal Cloud namespace (set there); it is recorded here so the plan carries the decision. The Business Platform
# Temporal client has no TLS option yet, so it is left on its own settings; that is a code change recorded for the lead, not made here.
# The ADR-015 environment-name note is the Enterprise Architect's and is not made here.

variable "temporal_cloud" {
  description = "Temporal Cloud connection for UAT: off by default; needs the namespace, the address, the retention and the Founder's acceptance of the ADR-015 cost premise."
  type = object({
    enabled               = optional(bool, false)
    namespace             = optional(string)
    address               = optional(string)
    retention_days        = optional(number, 7)
    cost_premise_accepted = optional(bool, false)
    credentials_in_vault  = optional(bool, false)
  })
  default = {}

  validation {
    condition     = !var.temporal_cloud.enabled || var.environment == "uat"
    error_message = "Temporal Cloud is wired for UAT only; Demo runs its own Temporal server and Production waits for its own Founder decision."
  }

  validation {
    condition = !var.temporal_cloud.enabled || (
      var.temporal_cloud.namespace != null &&
      var.temporal_cloud.address != null &&
      can(regex("^[a-z0-9][a-z0-9-]{0,38}[.][a-z0-9]{5,}$", coalesce(var.temporal_cloud.namespace, "-"))) &&
      can(regex("^[a-z0-9.-]+[.]tmprl[.]cloud:7233$", coalesce(var.temporal_cloud.address, "-")))
    )
    error_message = "Temporal Cloud needs a namespace such as name.accountid and an address ending .tmprl.cloud:7233."
  }

  validation {
    condition = (
      var.temporal_cloud.retention_days >= 1 &&
      var.temporal_cloud.retention_days <= 90 &&
      var.temporal_cloud.retention_days == floor(var.temporal_cloud.retention_days)
    )
    error_message = "Temporal Cloud retention must be a whole number of days from 1 to 90."
  }

  validation {
    condition     = !var.temporal_cloud.enabled || (var.temporal_cloud.cost_premise_accepted && var.temporal_cloud.credentials_in_vault)
    error_message = "Temporal Cloud stays off until the Founder accepts the ADR-015 cost premise (or changes the plan) and the client certificate and key are in the Key Vault."
  }
}

locals {
  temporal_cloud_enabled     = var.workload_enabled && var.temporal_cloud.enabled
  temporal_cloud_secret_name = ["temporal-cloud-client-cert", "temporal-cloud-client-key"]
  temporal_cloud_mount_path  = "/mnt/temporal-cloud"
  temporal_cloud_secret_uris = local.temporal_cloud_enabled ? {
    for name in local.temporal_cloud_secret_name :
    name => "${trimsuffix(var.key_vault_secret_uris["professional-runtime"], "/professional-runtime")}/${name}"
  } : {}
  temporal_cloud_secret_resource_ids = local.temporal_cloud_enabled ? {
    for name in local.temporal_cloud_secret_name :
    name => "${trimsuffix(var.key_vault_secret_resource_ids["professional-runtime"], "/professional-runtime")}/${name}"
  } : {}
  # The names the Professional Runtime already reads; empty while the switch is off, so UAT keeps today's behaviour.
  temporal_cloud_runtime = local.temporal_cloud_enabled ? {
    TEMPORAL_ADDRESS         = var.temporal_cloud.address
    TEMPORAL_NAMESPACE       = var.temporal_cloud.namespace
    TEMPORAL_CLOUD_CERT_PATH = "${local.temporal_cloud_mount_path}/temporal-cloud-client-cert"
    TEMPORAL_CLOUD_KEY_PATH  = "${local.temporal_cloud_mount_path}/temporal-cloud-client-key"
  } : {}
}

resource "azurerm_role_assignment" "temporal_cloud_secret" {
  for_each = local.temporal_cloud_secret_resource_ids

  scope                = each.value
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.member["professional-runtime"].principal_id
}

# Non-secret facts for the UAT connectivity check and the Founder decision record.
output "temporal_cloud_contract" {
  value = local.temporal_cloud_enabled ? {
    namespace      = var.temporal_cloud.namespace
    address        = var.temporal_cloud.address
    retention_days = var.temporal_cloud.retention_days
    secret_names   = local.temporal_cloud_secret_name
  } : null
}

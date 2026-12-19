terraform {
  required_version = "= 1.9.8"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "= 4.14.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "= 3.6.3"
    }
    azapi = {
      source  = "Azure/azapi"
      version = "= 2.2.0"
    }
  }
  backend "azurerm" {
    key = "goal006/demo/foundation.tfstate"
  }
}

provider "azurerm" {
  use_oidc                        = true
  use_cli                         = false
  resource_provider_registrations = "none"
  features {}
}

provider "azurerm" {
  alias                           = "deployment"
  client_id                       = var.deployment_client_id
  use_oidc                        = true
  use_cli                         = false
  resource_provider_registrations = "none"
  features {}
}

import {
  to = module.foundation.azurerm_log_analytics_workspace.environment
  id = "/subscriptions/2ed11839-6a0f-4eaa-bd94-44ca96ff5d84/resourceGroups/waooaw-demo-rg/providers/Microsoft.OperationalInsights/workspaces/law-waooaw-demo-validation"
}

module "foundation" {
  source = "../../../modules/foundation"
  providers = {
    azurerm            = azurerm
    azurerm.deployment = azurerm.deployment
  }
  environment                               = "demo"
  location                                  = "centralindia"
  repository_id                             = "dlai-sd/waooaw-platform"
  repository_environment                    = "demo"
  runner_resource_group_name                = var.runner_resource_group_name
  runner_private_endpoints_subnet_id        = var.runner_private_endpoints_subnet_id
  tfstate_storage_account_id                = var.tfstate_storage_account_id
  external_environment                      = true
  persistent_state_enabled                  = true
  postgresql_password_auth_enabled          = var.postgresql_password_auth_enabled
  database_bootstrap_admin_enabled          = var.database_bootstrap_admin_enabled
  database_provisioner_vault_access_enabled = var.database_provisioner_vault_access_enabled
  # ADR-054 (WC-159): the acceptance run needs the identity this creates. Enabled for Demo by the Founder's instruction (WC-165).
  acceptance_enabled = true
  # WC-164: a separate, internet-reachable vault for sandbox secrets only; the Founder (object id below) is its only writer.
  acceptance_vault_enabled         = true
  acceptance_vault_secret_officers = ["1d96e171-e1dd-4f24-a35d-abc8ea4235ac"]
  acceptance_secret_names = [
    "acceptance-keycloak-provisioner-client-secret",
    "acceptance-meta-app-id",
    "acceptance-meta-app-secret",
    "acceptance-meta-test-user-session",
    "acceptance-meta-test-page-id",
    "acceptance-meta-test-page-token",
    "acceptance-demo-coupon-code",
    "acceptance-whatsapp-sandbox-recipient",
    "acceptance-whatsapp-webhook-secret",
    "acceptance-whatsapp-callback-origin",
    "acceptance-whatsapp-waba-id",
    "acceptance-whatsapp-phone-number-id",
    "razorpay-test-key-id",
    "razorpay-test-key-secret",
    "razorpay-test-webhook-secret",
  ]
  log_analytics_workspace_name = "law-waooaw-demo-validation"
  # WC220-R067: the isolated network, environment and private endpoint of the DMA safe-fetch worker. Declared and off; the Founder turns it on with
  # a one-line pull request (true), together with safe_fetch_worker.enabled in infrastructure/platform-settings/demo.json, and only after authorising the spend.
  dma_fetch_worker_enabled = false
}

output "resource_group_name" {
  value = module.foundation.resource_group_name
}

output "log_analytics_workspace_id" {
  value = module.foundation.log_analytics_workspace_id
}

output "container_app_environment_id" {
  value = module.foundation.container_app_environment_id
}

output "container_app_environment_name" {
  value = module.foundation.container_app_environment_name
}

output "container_app_environment_default_domain" {
  value = module.foundation.container_app_environment_default_domain
}

output "key_vault_id" {
  value = module.foundation.key_vault_id
}

output "key_vault_name" {
  value = module.foundation.key_vault_name
}

output "key_vault_uri" {
  value = module.foundation.key_vault_uri
}

output "runner_key_vault_dns_record_id" {
  value = module.foundation.runner_key_vault_dns_record_id
}

output "runner_key_vault_private_endpoint_id" {
  value = module.foundation.runner_key_vault_private_endpoint_id
}

output "location" {
  value = module.foundation.location
}

output "deployment_client_id" {
  value = module.foundation.deployment_client_id
}

output "deployment_identity_id" {
  value = module.foundation.deployment_identity_id
}

output "verification_client_id" {
  value = module.foundation.verification_client_id
}

output "verification_principal_id" {
  value = module.foundation.verification_principal_id
}

output "auth_abuse_redis_url" {
  value     = module.foundation.auth_abuse_redis_url
  sensitive = true
}

output "postgresql_server_id" {
  value = module.foundation.postgresql_server_id
}

output "postgresql_server_fqdn" {
  value = module.foundation.postgresql_server_fqdn
}

output "database_bootstrap_client_id" {
  value = module.foundation.database_bootstrap_client_id
}

output "database_bootstrap_identity_id" {
  value = module.foundation.database_bootstrap_identity_id
}

output "database_provisioner_client_id" {
  value = module.foundation.database_provisioner_client_id
}

output "database_provisioner_identity_id" {
  value = module.foundation.database_provisioner_identity_id
}

output "image_registry_name" {
  value = module.foundation.image_registry_name
}

output "image_registry_login_server" {
  value = module.foundation.image_registry_login_server
}

output "image_registry_id" {
  value = module.foundation.image_registry_id
}

output "image_pull_identity_id" {
  value = module.foundation.image_pull_identity_id
}

output "image_pull_client_id" {
  value = module.foundation.image_pull_client_id
}

output "image_publish_client_id" {
  value = module.foundation.image_publish_client_id
}

output "acceptance_client_id" {
  value = module.foundation.acceptance_client_id
}

output "acceptance_key_vault_name" {
  value = module.foundation.acceptance_key_vault_name
}

output "acceptance_key_vault_id" {
  value = module.foundation.acceptance_key_vault_id
}

output "acceptance_key_vault_uri" {
  value = module.foundation.acceptance_key_vault_uri
}

# Null while the page-reading worker switch is off (dma_fetch_worker_enabled is declared false above until the Founder authorises the spend); the Demo workload reads them with try().
output "fetch_environment_id" {
  value = module.foundation.fetch_environment_id
}

output "fetch_environment_default_domain" {
  value = module.foundation.fetch_environment_default_domain
}

# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R052
# Implements: the platform architecture PA I-9 (Production hardening before any Production start)
# Constitutional basis: C-009, C-063
#
# Terraform code only; nothing here is applied and no value is committed. Each decision the Founder still owes is a default-off
# variable: ZRS for the media asset store, a NAT Gateway for the Container Apps subnet's outbound traffic (a fixed outbound address, which
# partners may need to allow-list), and virtual network flow logs. The two network choices exist for Production only; every one costs
# money and waits for the Founder's recorded decision. The Professional Runtime floor of two replicas is in the workload module.
# Unverified until a Production what-if: that the Container Apps environment accepts the NAT association on its delegated subnet, and the
# flow log API version for the network watcher in this region.

variable "media_store_zrs_enabled" {
  type        = bool
  description = "Stores the media assets zone-redundantly (ZRS) instead of locally (LRS). Off until the Founder decides the asset durability and its cost."
  default     = false
}

variable "nat_gateway_enabled" {
  type        = bool
  description = "Puts a NAT Gateway with one static public address on the Container Apps subnet. Production only; off until the Founder decides."
  default     = false
  validation {
    condition     = !var.nat_gateway_enabled || var.environment == "prod"
    error_message = "The NAT Gateway decision belongs to Production only."
  }
}

variable "network_flow_logs_enabled" {
  type        = bool
  description = "Records virtual network flow logs to the storage account named below. Production only; off until the Founder decides."
  default     = false
  validation {
    condition     = !var.network_flow_logs_enabled || var.environment == "prod"
    error_message = "The flow log decision belongs to Production only."
  }
  validation {
    condition     = !var.network_flow_logs_enabled || var.network_flow_logs_storage_account_id != null
    error_message = "Flow logs need network_flow_logs_storage_account_id, the storage account that receives them."
  }
}

variable "network_flow_logs_storage_account_id" {
  type        = string
  description = "Resource ID of the storage account that receives flow logs (not created here)."
  default     = null
  nullable    = true
  validation {
    condition     = var.network_flow_logs_storage_account_id == null || can(regex("^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft.Storage/storageAccounts/[a-z0-9]{3,24}$", var.network_flow_logs_storage_account_id))
    error_message = "network_flow_logs_storage_account_id must be a storage account resource ID."
  }
}

variable "network_flow_logs_retention_days" {
  type        = number
  description = "Days the flow logs are kept; 0 keeps them until the storage account's own rules remove them."
  default     = 30
  validation {
    condition     = var.network_flow_logs_retention_days >= 0 && var.network_flow_logs_retention_days <= 365 && var.network_flow_logs_retention_days == floor(var.network_flow_logs_retention_days)
    error_message = "network_flow_logs_retention_days must be a whole number from 0 to 365."
  }
}

resource "azurerm_public_ip" "nat" {
  count = var.nat_gateway_enabled ? 1 : 0

  name                = "pip-${local.name}-nat"
  location            = azurerm_resource_group.environment.location
  resource_group_name = azurerm_resource_group.environment.name
  allocation_method   = "Static"
  sku                 = "Standard"
  tags                = local.tags
}

resource "azurerm_nat_gateway" "environment" {
  count = var.nat_gateway_enabled ? 1 : 0

  name                = "natgw-${local.name}"
  location            = azurerm_resource_group.environment.location
  resource_group_name = azurerm_resource_group.environment.name
  sku_name            = "Standard"
  tags                = local.tags
}

resource "azurerm_nat_gateway_public_ip_association" "environment" {
  count = var.nat_gateway_enabled ? 1 : 0

  nat_gateway_id       = azurerm_nat_gateway.environment[0].id
  public_ip_address_id = azurerm_public_ip.nat[0].id
}

resource "azurerm_subnet_nat_gateway_association" "container_apps" {
  count = var.nat_gateway_enabled ? 1 : 0

  subnet_id      = azurerm_subnet.container_apps.id
  nat_gateway_id = azurerm_nat_gateway.environment[0].id
}

# The network watcher is the regional one Azure creates in NetworkWatcherRG; it is named here, not created.
resource "azapi_resource" "network_flow_log" {
  count = var.network_flow_logs_enabled ? 1 : 0

  type      = "Microsoft.Network/networkWatchers/flowLogs@2024-01-01"
  name      = "fl-${local.name}-vnet"
  parent_id = "/subscriptions/${data.azurerm_client_config.image_registry.subscription_id}/resourceGroups/NetworkWatcherRG/providers/Microsoft.Network/networkWatchers/NetworkWatcher_${azurerm_resource_group.environment.location}"
  location  = azurerm_resource_group.environment.location
  tags      = local.tags
  body = {
    properties = {
      targetResourceId = azurerm_virtual_network.environment.id
      storageId        = var.network_flow_logs_storage_account_id
      enabled          = true
      format           = { type = "JSON", version = 2 }
      retentionPolicy  = { days = var.network_flow_logs_retention_days, enabled = var.network_flow_logs_retention_days > 0 }
    }
  }
}

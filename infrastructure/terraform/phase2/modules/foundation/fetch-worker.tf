# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 and §4.2 item 2.1 (own environment, VNet, subnet and NSG for the fetch worker)
# Implements: work-contracts/WC-212-skill-engine.md WC212-R111 (network isolation, and the private endpoint that reaches it)
# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.2 item 2.2 (the worker app is declared in the workload module, modules/workload/fetch-worker.tf; WC220-R067, amendment A4)
# Constitutional basis: C-041, C-062, C-063
#
# The fetch worker runs in its own virtual network, subnet, network security group and Container Apps environment, so that an
# egress policy can be applied to it and nothing else (the shared subnet allows outbound Internet and cannot be restricted).
# The switch defaults to off and is validated to allow demo only until the Founder authorises the spend and the Security
# Architect and Enterprise Architect decide how the platform authenticates to the worker (R111 stop condition). The worker app, its
# identity and the caller key are declared in the workload module (off by default).
#
# Network path (ADR-047 pattern: a private endpoint and a private DNS zone linked to the platform virtual network; there is no peering anywhere
# and none is added). Microsoft Learn (Container Apps, "Use a private endpoint with an Azure Container Apps environment") supports a private endpoint
# only on a workload-profiles environment (this one declares the Consumption profile; the subnet is a /27, the minimum), with public network access
# Disabled on the environment, group id managedEnvironments, the private DNS zone privatelink.<region>.azurecontainerapps.io linked to the
# consuming network, and one A record named by the first label of the environment's default domain. An app's address is then <app>.<default domain>
# (a public-DNS alias of <label>.privatelink.<region>.azurecontainerapps.io); public network access being Disabled, only the private endpoint reaches it.
# The pinned azurerm 4.14.0 has no public_network_access argument on azurerm_container_app_environment, so it is set through azapi (already pinned in
# this root), after the environment and before the private endpoint. Everything is counted on dma_fetch_worker_enabled, so a plan with the default
# changes nothing. The Learn procedure is the only evidence for this path: the first apply must prove it (see the proofs listed in the PR).

variable "dma_fetch_worker_enabled" {
  type        = bool
  description = "Creates the isolated network and Container Apps environment for the DMA safe-fetch worker. Demo only until the Founder authorises it."
  default     = false
  validation {
    condition     = !var.dma_fetch_worker_enabled || var.environment == "demo"
    error_message = "The safe-fetch worker network is created only in demo until the Founder authorises more."
  }
}

locals {
  fetch_address_spaces = {
    demo = "10.70.0.0/24"
    uat  = "10.71.0.0/24"
    prod = "10.72.0.0/24"
  }
}

resource "azurerm_virtual_network" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                = "vnet-${local.name}-fetch"
  location            = azurerm_resource_group.environment.location
  resource_group_name = azurerm_resource_group.environment.name
  address_space       = [local.fetch_address_spaces[var.environment]]
  tags                = local.tags
}

resource "azurerm_subnet" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                 = "snet-fetch"
  resource_group_name  = azurerm_resource_group.environment.name
  virtual_network_name = azurerm_virtual_network.fetch[0].name
  address_prefixes     = [cidrsubnet(local.fetch_address_spaces[var.environment], 3, 0)]

  delegation {
    name = "container-apps"
    service_delegation {
      name    = "Microsoft.App/environments"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}

locals {
  fetch_outbound_rules = [
    { name = "allow-dns-resolver", priority = 100, access = "Allow", protocol = "*", ports = ["53"], destination = "168.63.129.16/32" },
    { name = "allow-fetch-subnet", priority = 110, access = "Allow", protocol = "*", ports = ["*"], destination = "VirtualNetwork" },
    { name = "allow-registry", priority = 120, access = "Allow", protocol = "Tcp", ports = ["443"], destination = "MicrosoftContainerRegistry" },
    { name = "allow-front-door", priority = 121, access = "Allow", protocol = "Tcp", ports = ["443"], destination = "AzureFrontDoor.FirstParty" },
    { name = "allow-entra", priority = 122, access = "Allow", protocol = "Tcp", ports = ["443"], destination = "AzureActiveDirectory" },
    { name = "allow-monitor", priority = 123, access = "Allow", protocol = "Tcp", ports = ["443"], destination = "AzureMonitor" },
    { name = "allow-acr", priority = 124, access = "Allow", protocol = "Tcp", ports = ["443"], destination = "AzureContainerRegistry" },
    { name = "deny-metadata-link-local", priority = 200, access = "Deny", protocol = "*", ports = ["*"], destination = "169.254.0.0/16" },
    { name = "deny-platform-private-ranges", priority = 220, access = "Deny", protocol = "*", ports = ["*"], destination = "10.0.0.0/8" },
    { name = "deny-private-172", priority = 221, access = "Deny", protocol = "*", ports = ["*"], destination = "172.16.0.0/12" },
    { name = "deny-private-192", priority = 222, access = "Deny", protocol = "*", ports = ["*"], destination = "192.168.0.0/16" },
    { name = "deny-shared-address-space", priority = 223, access = "Deny", protocol = "*", ports = ["*"], destination = "100.64.0.0/10" },
    { name = "allow-internet-https", priority = 300, access = "Allow", protocol = "Tcp", ports = ["443"], destination = "Internet" },
    { name = "deny-all-outbound", priority = 4096, access = "Deny", protocol = "*", ports = ["*"], destination = "*" },
  ]
}

resource "azurerm_network_security_group" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                = "nsg-${local.name}-fetch"
  location            = azurerm_resource_group.environment.location
  resource_group_name = azurerm_resource_group.environment.name
  tags                = local.tags

  dynamic "security_rule" {
    for_each = local.fetch_outbound_rules
    content {
      name                       = security_rule.value.name
      priority                   = security_rule.value.priority
      direction                  = "Outbound"
      access                     = security_rule.value.access
      protocol                   = security_rule.value.protocol
      source_port_range          = "*"
      destination_port_range     = security_rule.value.ports[0]
      source_address_prefix      = "*"
      destination_address_prefix = security_rule.value.destination
    }
  }

  # Inbound is only the platform private-endpoint subnet (where pe-<name>-fetch sits) and the load balancer probes; the outbound denies stay as
  # they were (replies are stateful, so a request that arrives through the private endpoint is answered without an outbound allow). Whether the
  # Container Apps environment sees the private endpoint's own subnet address or a service-side address is unverified: the first apply must show a
  # signed request reaching the worker, and if it does not, this rule's source is the first thing to read.
  security_rule {
    name                       = "allow-platform-private-endpoint-in"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_ranges    = ["443", "31443"]
    source_address_prefix      = azurerm_subnet.private_endpoints.address_prefixes[0]
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "allow-load-balancer-probes"
    priority                   = 110
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "30000-32767"
    source_address_prefix      = "AzureLoadBalancer"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "deny-all-inbound"
    priority                   = 4096
    direction                  = "Inbound"
    access                     = "Deny"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }
}

resource "azurerm_subnet_network_security_group_association" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  subnet_id                 = azurerm_subnet.fetch[0].id
  network_security_group_id = azurerm_network_security_group.fetch[0].id
}

resource "azurerm_container_app_environment" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                       = "cae-${local.name}-fetch"
  location                   = azurerm_resource_group.environment.location
  resource_group_name        = azurerm_resource_group.environment.name
  infrastructure_subnet_id   = azurerm_subnet.fetch[0].id
  log_analytics_workspace_id = azurerm_log_analytics_workspace.environment.id
  tags                       = local.tags

  # A private endpoint is supported only on a workload-profiles environment; the worker app already names this profile.
  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }

  depends_on = [azurerm_subnet_network_security_group_association.fetch]

  lifecycle {
    ignore_changes = [infrastructure_resource_group_name]
  }
}

# Required before a private endpoint can be created on the environment. Set through azapi because the pinned azurerm has no argument for it.
resource "azapi_update_resource" "fetch_public_network_access" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  type        = "Microsoft.App/managedEnvironments@2024-10-02-preview"
  resource_id = azurerm_container_app_environment.fetch[0].id
  body = {
    properties = {
      publicNetworkAccess = "Disabled"
    }
  }
}

resource "azurerm_private_endpoint" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                = "pe-${local.name}-fetch"
  location            = azurerm_resource_group.environment.location
  resource_group_name = azurerm_resource_group.environment.name
  subnet_id           = azurerm_subnet.private_endpoints.id
  tags                = local.tags

  private_service_connection {
    name                           = "psc-${local.name}-fetch"
    private_connection_resource_id = azurerm_container_app_environment.fetch[0].id
    subresource_names              = ["managedEnvironments"]
    is_manual_connection           = false
  }

  depends_on = [azapi_update_resource.fetch_public_network_access]
}

resource "azurerm_private_dns_zone" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                = "privatelink.${azurerm_resource_group.environment.location}.azurecontainerapps.io"
  resource_group_name = azurerm_resource_group.environment.name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                  = "link-${local.name}-fetch"
  resource_group_name   = azurerm_resource_group.environment.name
  private_dns_zone_name = azurerm_private_dns_zone.fetch[0].name
  virtual_network_id    = azurerm_virtual_network.environment.id
  tags                  = local.tags
}

# The record is named by the first label of the environment's default domain, as in the Learn procedure; the app's own name is a public-DNS alias to it.
resource "azurerm_private_dns_a_record" "fetch" {
  count = var.dma_fetch_worker_enabled ? 1 : 0

  name                = split(".", azurerm_container_app_environment.fetch[0].default_domain)[0]
  zone_name           = azurerm_private_dns_zone.fetch[0].name
  resource_group_name = azurerm_resource_group.environment.name
  ttl                 = 300
  records             = [azurerm_private_endpoint.fetch[0].private_service_connection[0].private_ip_address]
}

output "fetch_environment_id" {
  value = var.dma_fetch_worker_enabled ? azurerm_container_app_environment.fetch[0].id : null
}

# An app in the fetch environment is addressed as <app>.<this domain>; the workload module builds the worker address from it. It resolves to the
# private endpoint only from the platform virtual network (the linked private DNS zone above).
output "fetch_environment_default_domain" {
  value = var.dma_fetch_worker_enabled ? azurerm_container_app_environment.fetch[0].default_domain : null
}

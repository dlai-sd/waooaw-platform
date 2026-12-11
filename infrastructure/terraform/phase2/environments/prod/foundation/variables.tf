variable "tfstate_storage_account_id" {
  type = string
}

variable "runner_resource_group_name" {
  type = string
}

variable "runner_private_endpoints_subnet_id" {
  type = string
}

variable "deployment_client_id" {
  type     = string
  default  = null
  nullable = true
}

variable "auth_redis_ha_enabled" {
  type        = bool
  default     = false
  description = "Separately authorized switch for the retained private Production HA authentication limiter."
}

variable "media_store_zrs_enabled" {
  type        = bool
  default     = false
  description = "WC219-R052: ZRS for the media asset store; off until the Founder records the decision."
}

variable "nat_gateway_enabled" {
  type        = bool
  default     = false
  description = "WC219-R052: NAT Gateway for the Container Apps subnet; off until the Founder records the decision."
}

variable "network_flow_logs_enabled" {
  type        = bool
  default     = false
  description = "WC219-R052: virtual network flow logs; off until the Founder records the decision."
}

variable "network_flow_logs_storage_account_id" {
  type     = string
  default  = null
  nullable = true
}

variable "network_flow_logs_retention_days" {
  type    = number
  default = 30
}

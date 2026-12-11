# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md request 1, item 1.8 (WC216-R028)
# Constitutional basis: C-023, C-059, C-063
# The scheduler's alert rule: a slipped booking, a late publish and a failed SchedulerWorkflow task (a non-determinism signature).
# Null creates nothing; this is not traffic or spend authority, and no value is set in any environment without the Founder's
# authorization. Schedule-to-start latency and the dispatch backlog are read from the Temporal metrics of the self-hosted Demo server.

variable "scheduler_monitoring" {
  description = "Optional reviewed Demo-only alert plan for the scheduler. Null creates no resources."
  type = object({
    workspace_id       = string
    action_group_id    = string
    approval_reference = string
    query_digest       = string
    lateness_seconds   = number
    app_name           = string
  })
  default  = null
  nullable = true

  validation {
    condition = var.scheduler_monitoring == null ? true : (
      var.environment == "demo" &&
      can(regex("^/subscriptions/[0-9a-f-]{36}/resourceGroups/waooaw-demo-rg/providers/Microsoft[.]OperationalInsights/workspaces/[A-Za-z0-9_-]+$", var.scheduler_monitoring.workspace_id)) &&
      can(regex("^/subscriptions/[0-9a-f-]{36}/resourceGroups/waooaw-demo-rg/providers/Microsoft[.]Insights/actionGroups/[A-Za-z0-9_-]+$", var.scheduler_monitoring.action_group_id)) &&
      can(regex("^[A-Za-z0-9][A-Za-z0-9:._/-]{0,255}$", var.scheduler_monitoring.approval_reference)) &&
      var.scheduler_monitoring.query_digest == "sha256:${filesha256("${path.module}/../../../../operations/wc216-scheduler-monitor.kql")}" &&
      var.scheduler_monitoring.lateness_seconds > 0 &&
      can(regex("^ca-demo-professional-runtime$", var.scheduler_monitoring.app_name))
    )
    error_message = "Scheduler monitoring requires a reviewed Demo workspace and action group, the exact query digest, a positive lateness threshold and the Demo Professional Runtime app name."
  }
}

resource "azurerm_monitor_scheduled_query_rules_alert_v2" "scheduler_operations" {
  count                   = var.workload_enabled && var.scheduler_monitoring != null ? 1 : 0
  name                    = "waooaw-demo-scheduler-operations"
  resource_group_name     = var.resource_group_name
  location                = var.location
  scopes                  = [var.scheduler_monitoring.workspace_id]
  description             = "WC-216 scheduler: a slipped booking, a publish later than the Founder-set threshold, or a failed SchedulerWorkflow task."
  enabled                 = true
  severity                = 2
  evaluation_frequency    = "PT5M"
  window_duration         = "PT15M"
  auto_mitigation_enabled = true

  criteria {
    query = templatefile("${path.module}/../../../../operations/wc216-scheduler-monitor.kql", {
      lateness_seconds = var.scheduler_monitoring.lateness_seconds
      app_name         = var.scheduler_monitoring.app_name
    })
    time_aggregation_method = "Count"
    operator                = "GreaterThan"
    threshold               = 0
    failing_periods {
      minimum_failing_periods_to_trigger_alert = 1
      number_of_evaluation_periods             = 1
    }
  }

  action {
    action_groups = [var.scheduler_monitoring.action_group_id]
    custom_properties = {
      workContract = "WC-216"
      environment  = "demo"
      queryDigest  = var.scheduler_monitoring.query_digest
    }
  }

  tags = {
    work_contract      = "WC-216"
    approval_reference = var.scheduler_monitoring.approval_reference
  }

  lifecycle {
    precondition {
      condition     = var.resource_group_name == "waooaw-demo-rg"
      error_message = "Scheduler monitoring must not mutate an unrelated resource group."
    }
  }
}

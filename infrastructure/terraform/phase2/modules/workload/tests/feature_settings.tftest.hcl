# Implements: work-contracts/WC-220-ai-native-trial.md WC220-R065, WC220-R067 (native tests of the workload module's feature settings)
# Constitutional basis: C-041, C-059, C-080
#
# These run with `terraform test` against mocked providers: no Azure login, no state and no spend. They prove the module compiles and plans, and that
# the feature settings behave: every WC-220 switch is off by default, and payment simulation exists only where it is allowed.

mock_provider "azurerm" {}
mock_provider "azapi" {}

variables {
  environment                  = "uat"
  ghcr_packages_public         = true
  location                     = "centralindia"
  resource_group_name          = "rg-test"
  container_app_environment_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.App/managedEnvironments/cae-test"
  dma_admission_content_digest = "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  web_session_mode             = "disabled"
  demo_data_generation_id      = "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  demo_fixture_digest          = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
  database_secret_resource_ids = {
    for name in ["constitutional-engine", "business-platform", "billing-engine", "professional-runtime", "ai-runtime", "pgbouncer", "temporal", "temporal-migration", "keycloak", "keycloak-migration", "billing-migration", "database-update"] :
    name => "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/db-${name}"
  }
  database_secret_uris = {
    for name in ["constitutional-engine", "business-platform", "billing-engine", "professional-runtime", "ai-runtime", "pgbouncer", "temporal", "temporal-migration", "keycloak", "keycloak-migration", "billing-migration", "database-update"] :
    name => "https://kv-test.vault.azure.net/secrets/db-${name}"
  }
  image_digests = {
    constitutional-engine                   = "ghcr.io/dlai-sd/constitutional-engine@sha256:1111111111111111111111111111111111111111111111111111111111111111"
    business-platform                       = "ghcr.io/dlai-sd/business-platform@sha256:2222222222222222222222222222222222222222222222222222222222222222"
    professional-runtime                    = "ghcr.io/dlai-sd/professional-runtime@sha256:3333333333333333333333333333333333333333333333333333333333333333"
    ai-runtime                              = "ghcr.io/dlai-sd/ai-runtime@sha256:4444444444444444444444444444444444444444444444444444444444444444"
    web                                     = "ghcr.io/dlai-sd/web@sha256:5555555555555555555555555555555555555555555555555555555555555555"
    billing-engine                          = "ghcr.io/dlai-sd/billing-engine@sha256:6666666666666666666666666666666666666666666666666666666666666666"
    agent-runtime-adapter-digital-marketing = "ghcr.io/dlai-sd/agent-runtime-adapter-digital-marketing@sha256:7777777777777777777777777777777777777777777777777777777777777777"
  }
  key_vault_secret_resource_ids = {
    constitutional-engine                   = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/constitutional-engine"
    business-platform                       = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/business-platform"
    professional-runtime                    = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/professional-runtime"
    ai-runtime                              = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/ai-runtime"
    web                                     = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/web"
    billing-engine                          = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/billing-engine"
    agent-runtime-adapter-digital-marketing = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test/secrets/domain-adapter-dma"
  }
  key_vault_secret_uris = {
    constitutional-engine                   = "https://kv-test.vault.azure.net/secrets/constitutional-engine"
    business-platform                       = "https://kv-test.vault.azure.net/secrets/business-platform"
    professional-runtime                    = "https://kv-test.vault.azure.net/secrets/professional-runtime"
    ai-runtime                              = "https://kv-test.vault.azure.net/secrets/ai-runtime"
    web                                     = "https://kv-test.vault.azure.net/secrets/web"
    billing-engine                          = "https://kv-test.vault.azure.net/secrets/billing-engine"
    agent-runtime-adapter-digital-marketing = "https://kv-test.vault.azure.net/secrets/domain-adapter-dma"
  }
}

run "the_module_compiles_and_plans_with_every_default" {
  command = plan
}

run "every_trial_switch_is_off_and_payments_use_the_provider_by_default" {
  command = plan

  assert {
    condition = alltrue([
      local.feature_settings_runtime["business-platform"]["TrialPlanner__Enabled"] == "false",
      local.feature_settings_runtime["business-platform"]["TrialSpend__Enabled"] == "false",
      local.feature_settings_runtime["business-platform"]["TrialObservation__Enabled"] == "false",
      local.feature_settings_runtime["business-platform"]["TrialModelPass__Enabled"] == "false",
      local.feature_settings_runtime["professional-runtime"]["TRIAL_PLANNER_ENABLED"] == "false",
      local.feature_settings_runtime["professional-runtime"]["TRIAL_MODEL_PASS_ENABLED"] == "false",
      local.feature_settings_runtime["business-platform"]["AiNativeTrial__UiEnabled"] == "false",
      local.feature_settings_runtime["professional-runtime"]["AI_NATIVE_TRIAL_UI"] == "false",
    ])
    error_message = "Every WC-220 trial switch must be off unless a setting turns it on."
  }

  assert {
    condition     = local.feature_settings_runtime["billing-engine"]["PAYMENT_CONFIRMATION_MODE"] == "PROVIDER"
    error_message = "Payments must be confirmed by the provider unless a setting says otherwise."
  }
}

run "a_trial_switch_turns_on_alone_when_stated" {
  command = plan

  variables {
    feature_settings = {
      trial_planner_enabled = true
    }
  }

  assert {
    condition = (
      local.feature_settings_runtime["business-platform"]["TrialPlanner__Enabled"] == "true" &&
      local.feature_settings_runtime["business-platform"]["TrialSpend__Enabled"] == "false" &&
      local.feature_settings_runtime["professional-runtime"]["TRIAL_PLANNER_ENABLED"] == "true"
    )
    error_message = "Stating one trial switch must turn on that switch and no other."
  }
}

run "the_ai_native_trial_ui_setting_reaches_both_services_alone" {
  command = plan

  variables {
    feature_settings = {
      ai_native_trial_ui = true
    }
  }

  assert {
    condition = (
      local.feature_settings_runtime["professional-runtime"]["AI_NATIVE_TRIAL_UI"] == "true" &&
      local.feature_settings_runtime["business-platform"]["AiNativeTrial__UiEnabled"] == "true" &&
      local.feature_settings_runtime["professional-runtime"]["TRIAL_PLANNER_ENABLED"] == "false"
    )
    error_message = "The AI Native trial setting must reach Professional Runtime and Business Platform and turn on no other trial switch."
  }
}

run "the_professional_runtime_reaches_business_platform_on_its_private_mutual_tls_listener" {
  command = plan

  assert {
    condition     = local.wid_service_environment["professional-runtime"]["BP_REAL_WORK_BASE_URL"] == "https://ca-uat-business-platform:5445"
    error_message = "Professional Runtime needs Business Platform's private listener address, or it cannot poll the Founder switches with Key Vault credentials."
  }

  assert {
    condition     = !contains(keys(local.wid_service_environment["ai-runtime"]), "BP_REAL_WORK_BASE_URL")
    error_message = "Only Professional Runtime is given the real-work address."
  }
}

run "a_non_production_environment_may_simulate_payments" {
  command = plan

  variables {
    feature_settings = {
      payment_confirmation_mode = "SIMULATED"
    }
  }

  assert {
    condition     = local.feature_settings_runtime["billing-engine"]["PAYMENT_CONFIRMATION_MODE"] == "SIMULATED"
    error_message = "A simulated payment mode must reach the billing engine where it is allowed."
  }
}

run "production_refuses_simulated_payments" {
  command = plan

  variables {
    environment          = "prod"
    pr_min_replicas      = 2
    ce_min_replicas      = 1
    auth_abuse_redis_url = "rediss://redis.example.internal:6380/0"
    feature_settings = {
      payment_confirmation_mode = "SIMULATED"
    }
  }

  expect_failures = [var.feature_settings]
}

run "an_unknown_payment_mode_is_refused" {
  command = plan

  variables {
    feature_settings = {
      payment_confirmation_mode = "MAGIC"
    }
  }

  expect_failures = [var.feature_settings]
}

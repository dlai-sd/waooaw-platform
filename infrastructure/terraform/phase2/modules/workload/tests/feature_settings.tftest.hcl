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

run "the_defaults_carry_no_trial_model_setting_and_the_spend_cap_is_off" {
  command = plan

  assert {
    condition = alltrue([
      for service, settings in local.feature_settings_runtime :
      !contains(keys(settings), "TRIAL_MODEL_INPUT_PAISE_PER_MILLION") && !contains(keys(settings), "TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION")
    ])
    error_message = "With no trial model stated, no service may carry the trial model rates."
  }

  assert {
    condition = alltrue([
      for key in ["TrialModelPass__ProviderName", "TrialModelPass__Model", "TrialModelPass__Tier", "TrialModelPass__InputPaisePerMillion", "TrialModelPass__OutputPaisePerMillion"] :
      !contains(keys(local.feature_settings_runtime["business-platform"]), key)
    ])
    error_message = "With no trial model stated, no TrialModelPass model setting may reach Business Platform."
  }

  assert {
    condition     = local.feature_settings_runtime["billing-engine"]["TRIAL_SPEND_CAP_ENABLED"] == "false"
    error_message = "The trial spend cap must be off unless a setting turns it on."
  }

  assert {
    condition     = local.feature_settings_runtime["professional-runtime"]["TRIAL_READER_TIMEOUT_SECONDS"] == "12"
    error_message = "The trial reader timeout defaults to 12 seconds."
  }

  assert {
    condition     = local.feature_settings_runtime["ai-runtime"]["DMA_SKILL_COMPLETION_ENABLED"] == "false"
    error_message = "The AI runtime reads DMA_SKILL_COMPLETION_ENABLED and it is off by default."
  }
}

run "the_stated_trial_values_reach_the_right_apps" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        provider                 = "google"
        model                    = "gemini-flash-lite-latest"
        tier                     = "MID"
        input_paise_per_million  = 2600
        output_paise_per_million = 21200
      }
      trial_spend_cap_enabled      = true
      trial_reader_timeout_seconds = 15
      dma_skill_completion_enabled = true
    }
  }

  assert {
    condition = (
      local.feature_settings_runtime["business-platform"]["TrialModelPass__ProviderName"] == "google" &&
      local.feature_settings_runtime["business-platform"]["TrialModelPass__Model"] == "gemini-flash-lite-latest" &&
      local.feature_settings_runtime["business-platform"]["TrialModelPass__Tier"] == "MID" &&
      local.feature_settings_runtime["business-platform"]["TrialModelPass__InputPaisePerMillion"] == "2600" &&
      local.feature_settings_runtime["business-platform"]["TrialModelPass__OutputPaisePerMillion"] == "21200" &&
      local.feature_settings_runtime["business-platform"]["TrialModelPass__Enabled"] == "false"
    )
    error_message = "The trial model settings must reach Business Platform and must not turn the model pass on by themselves."
  }

  assert {
    condition = alltrue([
      for service in ["professional-runtime", "billing-engine", "ai-runtime", "constitutional-engine", "web"] :
      !contains(keys(local.feature_settings_runtime[service]), "TrialModelPass__Model")
    ])
    error_message = "Only Business Platform is given the trial model settings."
  }

  assert {
    condition = alltrue([
      for service in ["business-platform", "billing-engine", "ai-runtime", "constitutional-engine", "web"] :
      !contains(keys(local.feature_settings_runtime[service]), "TRIAL_MODEL_INPUT_PAISE_PER_MILLION") &&
      !contains(keys(local.feature_settings_runtime[service]), "TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION")
    ])
    error_message = "Only Professional Runtime is given the trial model rates."
  }

  assert {
    condition = (
      local.feature_settings_runtime["professional-runtime"]["TRIAL_MODEL_INPUT_PAISE_PER_MILLION"] == "2600" &&
      local.feature_settings_runtime["professional-runtime"]["TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION"] == "21200" &&
      local.feature_settings_runtime["professional-runtime"]["TRIAL_MODEL_INPUT_PAISE_PER_MILLION"] == local.feature_settings_runtime["business-platform"]["TrialModelPass__InputPaisePerMillion"] &&
      local.feature_settings_runtime["professional-runtime"]["TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION"] == local.feature_settings_runtime["business-platform"]["TrialModelPass__OutputPaisePerMillion"]
    )
    error_message = "Professional Runtime must charge at the same rates as the Business Platform binding."
  }

  assert {
    condition = (
      local.feature_settings_runtime["billing-engine"]["TRIAL_SPEND_CAP_ENABLED"] == "true" &&
      local.feature_settings_runtime["professional-runtime"]["TRIAL_READER_TIMEOUT_SECONDS"] == "15" &&
      local.feature_settings_runtime["ai-runtime"]["DMA_SKILL_COMPLETION_ENABLED"] == "true"
    )
    error_message = "The spend cap reaches the billing engine, the reader timeout the Professional Runtime and the skill completion switch the AI runtime."
  }

  assert {
    condition = (
      local.wid_service_environment["professional-runtime"]["WBE_SPEND_BASE_URL"] == "https://ca-uat-billing-engine:5444" &&
      local.wid_service_environment["professional-runtime"]["AIR_EMPLOYMENT_BASE_URL"] == "https://ca-uat-ai-runtime:5444"
    )
    error_message = "Professional Runtime reaches the billing engine and the AI runtime on their private mutual-TLS listeners for its own environment."
  }
}

run "the_professional_runtime_peer_addresses_follow_the_environment_and_stay_with_it" {
  command = plan

  assert {
    condition = (
      local.wid_service_environment["professional-runtime"]["WBE_SPEND_BASE_URL"] == "https://ca-uat-billing-engine:5444" &&
      local.wid_service_environment["professional-runtime"]["AIR_EMPLOYMENT_BASE_URL"] == "https://ca-uat-ai-runtime:5444"
    )
    error_message = "The peer addresses must name the environment's own apps."
  }

  assert {
    condition = alltrue([
      for service in ["business-platform", "billing-engine", "ai-runtime", "domain-adapter-dma"] :
      !contains(keys(local.wid_service_environment[service]), "WBE_SPEND_BASE_URL") && !contains(keys(local.wid_service_environment[service]), "AIR_EMPLOYMENT_BASE_URL")
    ])
    error_message = "Only Professional Runtime is given the spend and employment addresses."
  }
}

run "production_defaults_carry_no_trial_model_setting_and_keep_the_cap_off" {
  command = plan

  variables {
    environment          = "prod"
    pr_min_replicas      = 2
    ce_min_replicas      = 1
    auth_abuse_redis_url = "rediss://redis.example.internal:6380/0"
  }

  assert {
    condition = alltrue([
      for key in ["TrialModelPass__ProviderName", "TrialModelPass__Model", "TrialModelPass__Tier", "TrialModelPass__InputPaisePerMillion", "TrialModelPass__OutputPaisePerMillion"] :
      !contains(keys(local.feature_settings_runtime["business-platform"]), key)
    ])
    error_message = "Production must carry no trial model setting until one is stated."
  }

  assert {
    condition     = local.feature_settings_runtime["billing-engine"]["TRIAL_SPEND_CAP_ENABLED"] == "false"
    error_message = "Production keeps the trial spend cap off until one is stated."
  }
}

run "no_service_is_given_an_ops_token_setting" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        provider                 = "google"
        model                    = "gemini-flash-lite-latest"
        tier                     = "MID"
        input_paise_per_million  = 2600
        output_paise_per_million = 21200
      }
      trial_spend_cap_enabled = true
    }
  }

  assert {
    condition = alltrue(flatten([
      for service, settings in local.feature_settings_runtime : [for key in keys(settings) : !can(regex("(?i)ops.?auth.?token|ops.?token", key))]
    ]))
    error_message = "No feature setting may carry a shared operations token."
  }

  assert {
    condition = alltrue(flatten([
      for service, settings in local.wid_service_environment : [for key in keys(settings) : !can(regex("(?i)ops.?auth.?token|ops.?token", key))]
    ]))
    error_message = "No workload setting may carry a shared operations token."
  }
}

run "an_unknown_trial_model_provider_is_refused" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        provider                 = "mystery"
        model                    = "gemini-flash-lite-latest"
        input_paise_per_million  = 2600
        output_paise_per_million = 21200
      }
    }
  }

  expect_failures = [var.feature_settings]
}

run "a_malformed_trial_model_name_is_refused" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        provider                 = "google"
        model                    = "-bad model"
        input_paise_per_million  = 2600
        output_paise_per_million = 21200
      }
    }
  }

  expect_failures = [var.feature_settings]
}

run "a_negative_trial_model_rate_is_refused" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        provider                 = "google"
        model                    = "gemini-flash-lite-latest"
        input_paise_per_million  = -1
        output_paise_per_million = 21200
      }
    }
  }

  expect_failures = [var.feature_settings]
}

run "a_trial_model_provider_without_a_rate_is_refused" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        provider                = "google"
        model                   = "gemini-flash-lite-latest"
        input_paise_per_million = 2600
      }
    }
  }

  expect_failures = [var.feature_settings]
}

run "a_trial_model_provider_without_a_model_is_refused" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        provider                 = "google"
        input_paise_per_million  = 2600
        output_paise_per_million = 21200
      }
    }
  }

  expect_failures = [var.feature_settings]
}

run "a_trial_model_without_a_provider_is_refused" {
  command = plan

  variables {
    feature_settings = {
      trial_model = {
        model = "gemini-flash-lite-latest"
      }
    }
  }

  expect_failures = [var.feature_settings]
}

run "a_trial_reader_timeout_outside_one_to_twenty_is_refused" {
  command = plan

  variables {
    feature_settings = {
      trial_reader_timeout_seconds = 21
    }
  }

  expect_failures = [var.feature_settings]
}

run "the_employed_gateway_adapters_and_estimate_are_off_and_empty_by_default" {
  command = plan

  assert {
    condition = (
      local.feature_settings_runtime["professional-runtime"]["EMPLOYED_ADAPTER_GATEWAY_ENABLED"] == "false" &&
      local.feature_settings_runtime["professional-runtime"]["EMPLOYED_ADAPTERS"] == "[]" &&
      local.feature_settings_runtime["professional-runtime"]["OFFERING_USAGE_ESTIMATE_ENABLED"] == "false"
    )
    error_message = "The employed gateway, its adapter list and the allowance estimate must be off and empty with no value."
  }
}

run "the_employed_gateway_settings_are_refused_outside_demo" {
  command = plan

  variables {
    feature_settings = {
      offering_usage_estimate_enabled = true
    }
  }

  expect_failures = [var.feature_settings]
}

run "the_employed_gateway_needs_a_valid_adapter_list" {
  command = plan

  variables {
    feature_settings = {
      employed_adapter_gateway_enabled = true
    }
  }

  expect_failures = [var.feature_settings]
}

run "the_wc232_web_switches_are_off_by_default_and_reach_the_web_app_alone" {
  command = plan

  assert {
    condition = alltrue([
      for name in ["WC232_EXPERIENCE_ENABLED", "WC232_INTENT_FIRST_ENABLED", "WC232_RETIRE_LEGACY_SKILL_SELECTOR", "WC232_RETIRE_LEGACY_RELATIONSHIP_BODY", "WC232_RETIRE_LEGACY_MATURITY_SCORE"] :
      local.feature_settings_runtime["web"][name] == "false"
    ])
    error_message = "Every WC-232 web switch must be off by default."
  }

  assert {
    condition = alltrue([
      for service in ["business-platform", "professional-runtime", "billing-engine", "ai-runtime", "constitutional-engine"] :
      !contains(keys(local.feature_settings_runtime[service]), "WC232_EXPERIENCE_ENABLED")
    ])
    error_message = "Only the web app is given the WC-232 switches."
  }
}

run "a_stated_wc232_switch_turns_on_alone" {
  command = plan

  variables {
    feature_settings = {
      wc232_intent_first_enabled = true
    }
  }

  assert {
    condition     = local.feature_settings_runtime["web"]["WC232_INTENT_FIRST_ENABLED"] == "true" && local.feature_settings_runtime["web"]["WC232_EXPERIENCE_ENABLED"] == "false"
    error_message = "A stated WC-232 switch must turn on alone."
  }
}

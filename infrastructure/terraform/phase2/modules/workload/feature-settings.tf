# Implements: work-contracts/WC-137-platform-access-and-environment-feature-settings.md WC137-R001, WC137-R002
# Constitutional basis: C-009, C-023, C-059, C-063
# Per-environment feature settings and platform access. Only non-secret values live here. The module defaults
# are the safe, off values; each environment's workload-configuration.json decides what is turned on, so
# switching a feature for Demo, UAT or Production is a configuration edit and never a code change.

variable "feature_settings" {
  description = "Closed set of non-secret feature switches. Every value defaults to the pre-WC-136 behaviour."
  type = object({
    workbench_enabled                     = optional(bool, false)
    wallet_authority                      = optional(string, "LEGACY")
    trial_identity_binding_mode           = optional(string, "RECORD")
    whatsapp_stop_acknowledgement_enabled = optional(bool, false)
    # Demo and UAT only (ADR-055 decision 4); the validation below refuses it for Production.
    acceptance_synthetic_tenants_enabled = optional(bool, false)
    # Demo and UAT only: a higher WhatsApp per-minute limit for synthetic acceptance tenants alone (0 keeps the activation's limit).
    acceptance_synthetic_whatsapp_messages_per_minute = optional(number, 0)
    # WC-170: the employment protocol gate and its rollback epoch. The epoch is never reused; raising it blocks in-flight commands.
    employment_protocol_enabled        = optional(bool, false)
    employment_protocol_rollback_epoch = optional(number, 0)
    # WC-170: the web switch that moves the conversation stories from the stream route to the events route.
    web_conversation_enabled = optional(bool, false)
    # WC-232: the web experience switches, read by the web app at request time. Retirement also needs the parity record.
    wc232_experience_enabled              = optional(bool, false)
    wc232_intent_first_enabled            = optional(bool, false)
    wc232_retire_legacy_skill_selector    = optional(bool, false)
    wc232_retire_legacy_relationship_body = optional(bool, false)
    wc232_retire_legacy_maturity_score    = optional(bool, false)
    # WC-220 (R065): who confirms the payment that starts a hire. PROVIDER (the provider's confirmation) is the default and the only value
    # Production accepts; SIMULATED runs the payment workflow with no money moving, for Demo and UAT only.
    payment_confirmation_mode = optional(string, "PROVIDER")
    # WC-212 (settings policy S1 to S9): the DMA mesh switches. Each is off, empty or its launch default; Demo values enter only in a
    # pull request that quotes the Founder's authorization, and UAT and Production stay {}.
    dma_tool_loop_skills              = optional(list(string), [])
    dma_skill_completion_enabled      = optional(bool, false)
    dma_credit_estimate_enabled       = optional(bool, false)
    dma_credit_ladder_enabled         = optional(bool, false)
    dma_reservation_expiry_enabled    = optional(bool, false)
    dma_observation_sources           = optional(list(string), [])
    dma_context_read_enabled          = optional(bool, false)
    dma_improvement_ledger_enabled    = optional(bool, false)
    dma_approval_expiry_enabled       = optional(bool, false)
    dma_approval_window_hours         = optional(number, 24)
    dma_approval_long_window_hours    = optional(number, 72)
    dma_connection_events_enabled     = optional(bool, false)
    dma_agent_declared_alerts_enabled = optional(bool, false)
    dma_policy_checks_enabled         = optional(bool, false)
    dma_scheduler_enabled             = optional(bool, false)
    dma_daily_cap_instagram           = optional(number, 2)
    dma_daily_cap_facebook            = optional(number, 1)
    dma_publish_quiet_window          = optional(string, "22:00-08:00")
    dma_post_gap_minutes              = optional(number, 30)
    dma_retry_delay_minutes           = optional(number, 5)
    dma_instagram_publish_enabled     = optional(bool, false)
    dma_media_images_enabled          = optional(bool, false)
    dma_media_uploads_enabled         = optional(bool, false)
    dma_inbox_enabled                 = optional(bool, false)
    dma_conversation_layer_enabled    = optional(bool, false)
    dma_professional_loop_enabled     = optional(bool, false)
    dma_languages                     = optional(list(string), ["en-IN"])
    # WC-216 (WC216-R043): caps, window, gap and retry delay are the launch settings above. The business's time zone has no default:
    # with dma_scheduler_enabled on, a missing one stops the Professional Runtime at start-up and names it. dma_daily_cap_google is the
    # Google profile post cap (BA batch 2 PC-24, launch default one a day).
    dma_daily_cap_google   = optional(number, 1)
    dma_schedule_time_zone = optional(string)
    # WC-213 (GVM-R003): the Meta Graph API version every Graph call uses. Required per environment by the deployment inputs;
    # there is no default value anywhere, so a missing value emits no variable and the Business Platform refuses to start.
    graph_api_version = optional(string)
    # WC-215 (CEH-R013): Constitutional Engine hardening and the publish evidence guard. Off by default in every environment;
    # Demo values enter only in a pull request that quotes the Founder's authorization, and UAT and Production stay {}.
    ce_artifact_binding_strict_decisions = optional(bool, false)
    ce_artifact_binding_verify_evidence  = optional(bool, false)
    real_work_publish_guard_enabled      = optional(bool, false)
    # WC-217 (publishing hands and skills; settings policy S1 to S9). Every switch is off and every list empty by default; Demo values
    # enter only in a pull request that quotes the Founder's authorization, and UAT and Production stay {}. dma_google_custody_decided
    # stays off until the Founder records the keep-or-exit decision on custody: while it is off no live Google token is stored or used.
    # The two allow-lists hold opaque account ids a family may act on (the Meta list is the existing Publish sandbox account list).
    dma_publication_enabled      = optional(bool, false)
    dma_gbp_executor_enabled     = optional(bool, false)
    dma_booking_executor_enabled = optional(bool, false)
    dma_google_custody_decided   = optional(bool, false)
    sandbox_allow_google_profile = optional(list(string), [])
    sandbox_allow_payment        = optional(list(string), [])
    # WC-218 (paid advertising executor): off by default in every environment; a Demo value needs the Founder's authorization.
    dma_ads_executor_enabled = optional(bool, false)
    # WC-219 (W2): the email and messaging executors, the ads mode and live start, the three closed models and the image vendor. Off, empty,
    # UNDECIDED or NONE by default, and each of those refuses before any spend or call. The mode is TEST or LIVE and has no default: absent,
    # the ads path refuses. Demo values enter only in a pull request that quotes the Founder's authorization; UAT and Production stay {}.
    dma_email_executor_enabled     = optional(bool, false)
    dma_messaging_executor_enabled = optional(bool, false)
    dma_boost_wallet_model         = optional(string, "UNDECIDED")
    dma_website_hosting_model      = optional(string, "UNDECIDED")
    dma_media_image_vendor         = optional(string, "NONE")
    dma_ads_executor_mode          = optional(string)
    dma_ads_live_started           = optional(bool, false)
    dma_ads_safe_direction_pause   = optional(bool, false)
    dma_ads_spend_tolerance_minor  = optional(number, 0)
    sandbox_allow_ads              = optional(list(string), [])
    sandbox_allow_email            = optional(list(string), [])
    sandbox_allow_messaging        = optional(list(string), [])
    # WC-218 keys the code read but nothing plumbed: the private asset container address, the capability rules file and the payment
    # link scope. Absent means no asset is known, the seed rule set, and a payment link reading SCOPE_MISSING.
    publication_asset_store_url       = optional(string)
    publication_capability_rules_file = optional(string)
    booking_payment_link_scope        = optional(string)
    # WC-220 (R056): the trial planner, its 200-rupee spend and its public-page reading. Off by default in every environment; Demo values enter
    # only in a pull request that quotes the Founder's authorization, and UAT and Production stay {}. The Founder screen overlays each live.
    trial_planner_enabled     = optional(bool, false)
    trial_spend_enabled       = optional(bool, false)
    trial_observation_enabled = optional(bool, false)
    # WC-220 (R067, amendment A4): the trial-only model pass that lets planner thinking reach the model inside the 200 rupees. Off by default.
    trial_model_pass_enabled = optional(bool, false)
    # WC-220 (R061): the AI Native trial screen. Off by default; the Founder switch of the same name overlays it live, and the runtime reads the
    # environment value only until its first poll of Business Platform answers.
    ai_native_trial_ui = optional(bool, false)
    # The trial model pass's provider, model, tier and token rates (paise per million tokens). The default is off-safe: no provider, no model and
    # zero rates, and then no TrialModelPass model setting reaches any app. An environment states all of it or none of it; UAT and Production
    # state none until the Founder authorizes a value in a pull request.
    trial_model = optional(object({
      provider                 = optional(string, "")
      model                    = optional(string, "")
      tier                     = optional(string, "")
      input_paise_per_million  = optional(number, 0)
      output_paise_per_million = optional(number, 0)
    }), {})
    # The trial spend cap the billing engine enforces; off by default, on for Demo only until the Founder authorizes it elsewhere.
    trial_spend_cap_enabled = optional(bool, false)
    # WC236-R007: the wallet hold reconciler of the billing engine. Off by default; it only moves an expired hold to UNKNOWN with an obligation, and a settle or
    # release still needs outcome evidence. The grace is minutes after the hold's expiry (computed from the system timings at about 10); 1 to 1440.
    wallet_hold_reconciliation_enabled       = optional(bool, false)
    wallet_hold_reconciliation_grace_minutes = optional(number, 10)
    # Seconds the Professional Runtime waits on a trial page reader; 1 to 20.
    trial_reader_timeout_seconds = optional(number, 12)
    # WC-225 (CS-11): the employed turn's adapter execution gateway, the registry targets it may reach and the allowance estimate read of the
    # reasoning loop. Off and empty by default in every environment, with no environment value until the Founder authorizes one; Demo only.
    employed_adapter_gateway_enabled = optional(bool, false)

    employed_adapters = optional(list(object({
      name    = string
      baseUrl = string
    })), [])

    offering_usage_estimate_enabled = optional(bool, false)
  })
  default = {}

  validation {
    condition = (
      contains(["LEGACY", "SHADOW", "WALLET"], var.feature_settings.wallet_authority) &&
      contains(["OFF", "RECORD", "ENFORCE"], var.feature_settings.trial_identity_binding_mode)
    )
    error_message = "wallet_authority must be LEGACY, SHADOW or WALLET and trial_identity_binding_mode must be OFF, RECORD or ENFORCE."
  }

  validation {
    condition = (
      var.feature_settings.employment_protocol_rollback_epoch >= 0 &&
      var.feature_settings.employment_protocol_rollback_epoch == floor(var.feature_settings.employment_protocol_rollback_epoch)
    )
    error_message = "employment_protocol_rollback_epoch must be a whole number of at least 0."
  }

  validation {
    condition     = var.environment != "prod" || !var.feature_settings.acceptance_synthetic_tenants_enabled
    error_message = "acceptance_synthetic_tenants_enabled exists only for Demo and UAT and cannot be enabled in Production."
  }

  validation {
    condition = (
      var.feature_settings.acceptance_synthetic_whatsapp_messages_per_minute >= 0 &&
      var.feature_settings.acceptance_synthetic_whatsapp_messages_per_minute <= 600 &&
      var.feature_settings.acceptance_synthetic_whatsapp_messages_per_minute == floor(var.feature_settings.acceptance_synthetic_whatsapp_messages_per_minute) &&
      (var.environment != "prod" || var.feature_settings.acceptance_synthetic_whatsapp_messages_per_minute == 0)
    )
    error_message = "acceptance_synthetic_whatsapp_messages_per_minute must be a whole number from 0 to 600 and exists only for Demo and UAT."
  }

  validation {
    condition     = contains(["PROVIDER", "SIMULATED"], var.feature_settings.payment_confirmation_mode) && (var.environment != "prod" || var.feature_settings.payment_confirmation_mode == "PROVIDER")
    error_message = "payment_confirmation_mode must be PROVIDER or SIMULATED, and SIMULATED exists only for Demo and UAT, never Production."
  }

  validation {
    condition = (
      length(var.feature_settings.dma_tool_loop_skills) <= 50 &&
      alltrue([for skill in var.feature_settings.dma_tool_loop_skills : can(regex("^[A-Z][A-Z0-9_]{2,63}$", skill))]) &&
      length(distinct(var.feature_settings.dma_tool_loop_skills)) == length(var.feature_settings.dma_tool_loop_skills)
    )
    error_message = "dma_tool_loop_skills must be at most 50 distinct stable skill ids (UPPER_SNAKE, 3 to 64 characters)."
  }

  validation {
    condition = (
      alltrue([for source in var.feature_settings.dma_observation_sources : contains(["youtube.public", "instagram.connected_media", "google.place_public", "site.audit"], source)]) &&
      length(distinct(var.feature_settings.dma_observation_sources)) == length(var.feature_settings.dma_observation_sources)
    )
    error_message = "dma_observation_sources may name only the verified sources youtube.public, instagram.connected_media, google.place_public and site.audit."
  }

  validation {
    condition = (
      alltrue([for language in var.feature_settings.dma_languages : contains(["en-IN", "hi-IN", "mr-IN"], language)]) &&
      length(distinct(var.feature_settings.dma_languages)) == length(var.feature_settings.dma_languages)
    )
    error_message = "dma_languages must be distinct values of en-IN, hi-IN and mr-IN."
  }

  validation {
    condition = alltrue([
      for value in [
        [var.feature_settings.dma_approval_window_hours, 1, 168],
        [var.feature_settings.dma_approval_long_window_hours, 1, 168],
        [var.feature_settings.dma_daily_cap_instagram, 0, 10],
        [var.feature_settings.dma_daily_cap_facebook, 0, 10],
        [var.feature_settings.dma_post_gap_minutes, 0, 240],
        [var.feature_settings.dma_retry_delay_minutes, 1, 60],
      ] : value[0] >= value[1] && value[0] <= value[2] && value[0] == floor(value[0])
    ])
    error_message = "dma_approval_window_hours and dma_approval_long_window_hours must be 1 to 168, the daily caps 0 to 10, dma_post_gap_minutes 0 to 240 and dma_retry_delay_minutes 1 to 60, all whole numbers."
  }

  validation {
    condition     = can(regex("^([01][0-9]|2[0-3]):[0-5][0-9]-([01][0-9]|2[0-3]):[0-5][0-9]$", var.feature_settings.dma_publish_quiet_window))
    error_message = "dma_publish_quiet_window must be written HH:MM-HH:MM."
  }

  validation {
    condition = (
      var.feature_settings.dma_daily_cap_google >= 0 &&
      var.feature_settings.dma_daily_cap_google <= 10 &&
      var.feature_settings.dma_daily_cap_google == floor(var.feature_settings.dma_daily_cap_google)
    )
    error_message = "dma_daily_cap_google must be a whole number from 0 to 10."
  }

  validation {
    condition     = var.feature_settings.dma_schedule_time_zone == null ? true : can(regex("^(UTC|[A-Za-z]+(/[A-Za-z0-9_+-]+)+)$", var.feature_settings.dma_schedule_time_zone))
    error_message = "dma_schedule_time_zone must be an IANA time zone name such as Asia/Kolkata."
  }

  validation {
    condition     = var.feature_settings.graph_api_version == null || can(regex("^v[0-9]{1,2}\\.[0-9]{1,2}$", var.feature_settings.graph_api_version))
    error_message = "graph_api_version must be a Graph version such as v27.0."
  }

  validation {
    condition     = var.environment != "prod" || !var.feature_settings.dma_media_uploads_enabled
    error_message = "dma_media_uploads_enabled stays off in Production until hash matching is qualified or counsel advises."
  }

  validation {
    condition = alltrue([
      for list in [var.feature_settings.sandbox_allow_google_profile, var.feature_settings.sandbox_allow_payment] :
      length(list) <= 50 && length(distinct(list)) == length(list) && alltrue([for id in list : can(regex("^[A-Za-z0-9_.:-]{1,128}$", id))])
    ])
    error_message = "sandbox_allow_google_profile and sandbox_allow_payment hold at most 50 distinct opaque ids of letters, digits and _ . : -."
  }

  validation {
    condition = alltrue([
      for list in [var.feature_settings.sandbox_allow_ads, var.feature_settings.sandbox_allow_email, var.feature_settings.sandbox_allow_messaging] :
      length(list) <= 50 && length(distinct(list)) == length(list) && alltrue([for id in list : can(regex("^[A-Za-z0-9_.:-]{1,128}$", id))])
    ])
    error_message = "sandbox_allow_ads, sandbox_allow_email and sandbox_allow_messaging hold at most 50 distinct opaque ids of letters, digits and _ . : -."
  }

  validation {
    condition = (
      contains(["UNDECIDED", "PREPAID_BOOST_WALLET", "OWNER_DIRECT_TO_META"], var.feature_settings.dma_boost_wallet_model) &&
      contains(["UNDECIDED", "WAOOAW_HOSTED_STATIC", "OWNER_DOMAIN_STATIC", "OWNER_BUILDER_HANDOFF"], var.feature_settings.dma_website_hosting_model) &&
      contains(["NONE", "GEMINI_IMAGE"], var.feature_settings.dma_media_image_vendor)
    )
    error_message = "dma_boost_wallet_model must be UNDECIDED, PREPAID_BOOST_WALLET or OWNER_DIRECT_TO_META; dma_website_hosting_model must be UNDECIDED, WAOOAW_HOSTED_STATIC, OWNER_DOMAIN_STATIC or OWNER_BUILDER_HANDOFF; dma_media_image_vendor must be NONE or GEMINI_IMAGE."
  }

  validation {
    condition = (
      (var.feature_settings.dma_ads_executor_mode == null ? true : contains(["TEST", "LIVE"], var.feature_settings.dma_ads_executor_mode)) &&
      var.feature_settings.dma_ads_spend_tolerance_minor >= 0 &&
      var.feature_settings.dma_ads_spend_tolerance_minor <= 1000000000 &&
      var.feature_settings.dma_ads_spend_tolerance_minor == floor(var.feature_settings.dma_ads_spend_tolerance_minor)
    )
    error_message = "dma_ads_executor_mode must be TEST or LIVE when set and dma_ads_spend_tolerance_minor a whole number from 0 to 1000000000."
  }

  validation {
    condition     = var.environment == "prod" || (var.feature_settings.dma_ads_executor_mode != "LIVE" && !var.feature_settings.dma_ads_live_started)
    error_message = "dma_ads_executor_mode LIVE and dma_ads_live_started exist only for Production, after the Founder starts live spend."
  }

  validation {
    condition = (
      (var.feature_settings.publication_asset_store_url == null ? true : can(regex("^https://[A-Za-z0-9.-]{1,253}(:[0-9]{1,5})?/[A-Za-z0-9._~/-]{1,200}$", var.feature_settings.publication_asset_store_url))) &&
      (var.feature_settings.publication_capability_rules_file == null ? true : can(regex("^[A-Za-z0-9._/-]{1,200}$", var.feature_settings.publication_capability_rules_file))) &&
      (var.feature_settings.booking_payment_link_scope == null ? true : can(regex("^[A-Za-z0-9_.:/-]{1,128}$", var.feature_settings.booking_payment_link_scope)))
    )
    error_message = "publication_asset_store_url must be an https container address, publication_capability_rules_file a plain file path and booking_payment_link_scope a plain scope name."
  }

  validation {
    condition = (
      contains(["", "sarvam", "openai", "anthropic", "google"], var.feature_settings.trial_model.provider) &&
      (var.feature_settings.trial_model.model == "" || can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$", var.feature_settings.trial_model.model))) &&
      (var.feature_settings.trial_model.tier == "" || can(regex("^[A-Z][A-Z0-9_]{0,15}$", var.feature_settings.trial_model.tier))) &&
      var.feature_settings.trial_model.input_paise_per_million >= 0 &&
      var.feature_settings.trial_model.output_paise_per_million >= 0 &&
      var.feature_settings.trial_model.input_paise_per_million == floor(var.feature_settings.trial_model.input_paise_per_million) &&
      var.feature_settings.trial_model.output_paise_per_million == floor(var.feature_settings.trial_model.output_paise_per_million)
    )
    error_message = "trial_model.provider must be empty or one of sarvam, openai, anthropic or google; model must be empty or a plain model name; tier must be empty or UPPER_SNAKE; both rates must be whole numbers of at least 0."
  }

  validation {
    condition = (
      var.feature_settings.trial_model.provider == "" ?
      (var.feature_settings.trial_model.model == "" && var.feature_settings.trial_model.tier == "" && var.feature_settings.trial_model.input_paise_per_million == 0 && var.feature_settings.trial_model.output_paise_per_million == 0) :
      (var.feature_settings.trial_model.model != "" && var.feature_settings.trial_model.input_paise_per_million > 0 && var.feature_settings.trial_model.output_paise_per_million > 0)
    )
    error_message = "trial_model states all of it or none of it: with a provider, the model and both rates must be above 0; without one, every field stays empty or 0."
  }

  validation {
    condition = (
      var.feature_settings.trial_reader_timeout_seconds >= 1 &&
      var.feature_settings.trial_reader_timeout_seconds <= 20 &&
      var.feature_settings.trial_reader_timeout_seconds == floor(var.feature_settings.trial_reader_timeout_seconds)
    )
    error_message = "trial_reader_timeout_seconds must be a whole number from 1 to 20."
  }

  validation {
    condition = (
      var.feature_settings.wallet_hold_reconciliation_grace_minutes >= 1 &&
      var.feature_settings.wallet_hold_reconciliation_grace_minutes <= 1440 &&
      var.feature_settings.wallet_hold_reconciliation_grace_minutes == floor(var.feature_settings.wallet_hold_reconciliation_grace_minutes)
    )
    error_message = "wallet_hold_reconciliation_grace_minutes must be a whole number from 1 to 1440."
  }

  validation {
    condition = (
      length(var.feature_settings.employed_adapters) <= 20 &&
      alltrue([for adapter in var.feature_settings.employed_adapters : can(regex("^[a-z0-9][a-z0-9-]{0,62}$", adapter.name))]) &&
      alltrue([for adapter in var.feature_settings.employed_adapters : can(regex("^https://[A-Za-z0-9.-]{1,253}(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]{0,200})?$", adapter.baseUrl))]) &&
      length(distinct([for adapter in var.feature_settings.employed_adapters : adapter.name])) == length(var.feature_settings.employed_adapters)
    )
    error_message = "employed_adapters must hold at most 20 distinct registry target names (lower-case letters, digits and hyphens) each with an https base address."
  }

  validation {
    condition     = !var.feature_settings.employed_adapter_gateway_enabled || length(var.feature_settings.employed_adapters) > 0
    error_message = "employed_adapter_gateway_enabled needs at least one entry in employed_adapters; with none the gateway stays off."
  }

  validation {
    condition     = var.environment == "demo" || (!var.feature_settings.employed_adapter_gateway_enabled && length(var.feature_settings.employed_adapters) == 0 && !var.feature_settings.offering_usage_estimate_enabled)
    error_message = "employed_adapter_gateway_enabled, employed_adapters and offering_usage_estimate_enabled are Demo only until the Founder authorizes another environment."
  }
}

variable "platform_access" {
  description = "Founder identities for this environment. The Business Platform re-asserts them at every start, so they survive redeploys, database resets and fresh databases."
  type = object({
    founders = optional(list(object({
      email           = string
      subject         = optional(string)
      rebind_on_start = optional(bool, false)
    })), [])
  })
  default = {}

  validation {
    condition = alltrue([
      for founder in var.platform_access.founders :
      can(regex("^[a-z0-9._%+-]+@[a-z0-9.-]+[.][a-z]{2,}$", founder.email)) &&
      (founder.subject == null ? true : can(regex("^[A-Za-z0-9._:@-]{8,128}$", founder.subject))) &&
      !(founder.rebind_on_start && founder.subject != null)
    ])
    error_message = "Every Founder needs a lower-case email address; an optional identity-provider subject must be 8 to 128 safe characters, and rebind_on_start cannot be combined with a subject."
  }
}

locals {
  feature_settings_runtime = {
    "business-platform" = merge(
      {
        Workbench__Enabled = tostring(var.feature_settings.workbench_enabled)
        # The web address WhatsApp replies link to (the plan, the item, the secure portal). Unset, no reply carried a link.
        Workbench__HandoffBaseUrl                             = local.service_urls.web
        Protocol__WhatsAppStopAcknowledgementEnabled          = tostring(var.feature_settings.whatsapp_stop_acknowledgement_enabled)
        AcceptanceSyntheticTenants__Enabled                   = tostring(var.feature_settings.acceptance_synthetic_tenants_enabled)
        AcceptanceSyntheticTenants__WhatsAppMessagesPerMinute = tostring(var.feature_settings.acceptance_synthetic_whatsapp_messages_per_minute)
        EmploymentProtocol__GateId                            = "conversational-employment-candidate-v1"
        EmploymentProtocol__Enabled                           = tostring(var.feature_settings.employment_protocol_enabled)
        EmploymentProtocol__RollbackEpoch                     = tostring(var.feature_settings.employment_protocol_rollback_epoch)
        EmploymentReadiness__Environment                      = var.environment
        EmploymentReadiness__ProfessionalRuntimeUrl           = local.service_urls.professional_runtime
        EmploymentReadiness__AiRuntimeUrl                     = local.service_urls.ai_runtime
        EmploymentReadiness__DomainAdapterUrl                 = local.service_urls.dma_adapter
        SkillEngine__SkillCompletionEnabled                   = tostring(var.feature_settings.dma_skill_completion_enabled)
        SkillEngine__CreditEstimateEnabled                    = tostring(var.feature_settings.dma_credit_estimate_enabled)
        SkillEngine__ReservationExpiryEnabled                 = tostring(var.feature_settings.dma_reservation_expiry_enabled)
        SkillEngine__ObservationSources                       = jsonencode(var.feature_settings.dma_observation_sources)
        SkillEngine__ContextReadEnabled                       = tostring(var.feature_settings.dma_context_read_enabled)
        SkillEngine__ImprovementLedgerEnabled                 = tostring(var.feature_settings.dma_improvement_ledger_enabled)
        SkillEngine__ApprovalExpiryEnabled                    = tostring(var.feature_settings.dma_approval_expiry_enabled)
        SkillEngine__ApprovalWindowHours                      = tostring(var.feature_settings.dma_approval_window_hours)
        SkillEngine__ApprovalLongWindowHours                  = tostring(var.feature_settings.dma_approval_long_window_hours)
        SkillEngine__ConnectionEventsEnabled                  = tostring(var.feature_settings.dma_connection_events_enabled)
        SkillEngine__AgentDeclaredAlertsEnabled               = tostring(var.feature_settings.dma_agent_declared_alerts_enabled)
        SkillEngine__InstagramPublishEnabled                  = tostring(var.feature_settings.dma_instagram_publish_enabled)
        SkillEngine__MediaUploadsEnabled                      = tostring(var.feature_settings.dma_media_uploads_enabled)
        SkillEngine__InboxEnabled                             = tostring(var.feature_settings.dma_inbox_enabled)
        SkillEngine__ConversationLayerEnabled                 = tostring(var.feature_settings.dma_conversation_layer_enabled)
        SkillEngine__Languages                                = jsonencode(var.feature_settings.dma_languages)
        PublishGuard__Enabled                                 = tostring(var.feature_settings.real_work_publish_guard_enabled)
        TrialPlanner__Enabled                                 = tostring(var.feature_settings.trial_planner_enabled)
        TrialSpend__Enabled                                   = tostring(var.feature_settings.trial_spend_enabled)
        TrialObservation__Enabled                             = tostring(var.feature_settings.trial_observation_enabled)
        TrialModelPass__Enabled                               = tostring(var.feature_settings.trial_model_pass_enabled)
        AiNativeTrial__UiEnabled                              = tostring(var.feature_settings.ai_native_trial_ui)
        # WC-216 (pack I): the policy service reads Policy:Enabled; absent or false means off and nothing reaches execution on its verdict.
        Policy__Enabled = tostring(var.feature_settings.dma_policy_checks_enabled)
        # WC-216 (pack K): the publish-due route and slot proposals read Scheduler:Enabled; off they answer as if they did not exist.
        Scheduler__Enabled = tostring(var.feature_settings.dma_scheduler_enabled)
        # WC-217: the publish pipeline, the two executors, the Google custody decision and the per-family sandbox allow-lists. Off or empty
        # means off; no live Google token while Google__CustodyDecided is false.
        Publication__Enabled        = tostring(var.feature_settings.dma_publication_enabled)
        GbpExecutor__Enabled        = tostring(var.feature_settings.dma_gbp_executor_enabled)
        BookingExecutor__Enabled    = tostring(var.feature_settings.dma_booking_executor_enabled)
        Google__CustodyDecided      = tostring(var.feature_settings.dma_google_custody_decided)
        AdsExecutor__Enabled        = tostring(var.feature_settings.dma_ads_executor_enabled)
        Sandbox__AllowGoogleProfile = join(",", var.feature_settings.sandbox_allow_google_profile)
        Sandbox__AllowPayment       = join(",", var.feature_settings.sandbox_allow_payment)

        # WC-219 (W2): the two new executors, the closed models and the ads settings WC-218 read but nothing set. Every value off, empty,
        # UNDECIDED or absent means the path refuses; the mode, the asset address, the rules file and the payment scope are emitted only when set.
        EmailExecutor__Enabled           = tostring(var.feature_settings.dma_email_executor_enabled)
        MessagingExecutor__Enabled       = tostring(var.feature_settings.dma_messaging_executor_enabled)
        Sandbox__AllowAds                = join(",", var.feature_settings.sandbox_allow_ads)
        Sandbox__AllowEmail              = join(",", var.feature_settings.sandbox_allow_email)
        Sandbox__AllowMessaging          = join(",", var.feature_settings.sandbox_allow_messaging)
        AdsExecutor__WalletModel         = var.feature_settings.dma_boost_wallet_model
        Website__HostingModel            = var.feature_settings.dma_website_hosting_model
        AdsExecutor__LiveStarted         = tostring(var.feature_settings.dma_ads_live_started)
        AdsExecutor__SafeDirectionPause  = tostring(var.feature_settings.dma_ads_safe_direction_pause)
        AdsExecutor__SpendToleranceMinor = tostring(var.feature_settings.dma_ads_spend_tolerance_minor)
      },
      var.feature_settings.dma_ads_executor_mode == null ? {} : { AdsExecutor__Mode = var.feature_settings.dma_ads_executor_mode },
      var.feature_settings.publication_asset_store_url == null ? {} : { Publication__AssetStoreUrl = var.feature_settings.publication_asset_store_url },
      var.feature_settings.publication_capability_rules_file == null ? {} : { Publication__CapabilityRulesFile = var.feature_settings.publication_capability_rules_file },
      var.feature_settings.booking_payment_link_scope == null ? {} : { BookingExecutor__PaymentLinkScope = var.feature_settings.booking_payment_link_scope },
      # WC-225 (R032): the common intelligence loop switch of the DMA type; the key is the professional type, so the shared code names no professional.
      { ProfessionalLoop__DIGITAL_MARKETING_LOCAL_SERVICE__Enabled = tostring(var.feature_settings.dma_professional_loop_enabled) },
      # Emitted only when a provider is stated, so an environment that states none carries no model setting at all.
      var.feature_settings.trial_model.provider == "" ? {} : merge(
        {
          TrialModelPass__ProviderName          = var.feature_settings.trial_model.provider
          TrialModelPass__Model                 = var.feature_settings.trial_model.model
          TrialModelPass__InputPaisePerMillion  = tostring(var.feature_settings.trial_model.input_paise_per_million)
          TrialModelPass__OutputPaisePerMillion = tostring(var.feature_settings.trial_model.output_paise_per_million)
        },
        var.feature_settings.trial_model.tier == "" ? {} : { TrialModelPass__Tier = var.feature_settings.trial_model.tier }
      ),
      merge([
        for index, founder in var.platform_access.founders : merge(
          { "PlatformAccess__Founders__${index}__Email" = founder.email },
          founder.subject == null ? {} : { "PlatformAccess__Founders__${index}__Subject" = founder.subject },
          founder.rebind_on_start ? { "PlatformAccess__Founders__${index}__RebindOnStart" = "true" } : {}
        )
      ]...)
    )
    # WC-215 (CEH-R005 to R012): the Constitutional Engine reads these as ArtifactBinding options (settings policy S6).
    "constitutional-engine" = {
      ArtifactBinding__StrictDecisions = tostring(var.feature_settings.ce_artifact_binding_strict_decisions)
      ArtifactBinding__VerifyEvidence  = tostring(var.feature_settings.ce_artifact_binding_verify_evidence)
    }
    "web" = merge(
      {
        WC120_CONVERSATION_ENABLED            = tostring(var.feature_settings.web_conversation_enabled)
        WC232_EXPERIENCE_ENABLED              = tostring(var.feature_settings.wc232_experience_enabled)
        WC232_INTENT_FIRST_ENABLED            = tostring(var.feature_settings.wc232_intent_first_enabled)
        WC232_RETIRE_LEGACY_SKILL_SELECTOR    = tostring(var.feature_settings.wc232_retire_legacy_skill_selector)
        WC232_RETIRE_LEGACY_RELATIONSHIP_BODY = tostring(var.feature_settings.wc232_retire_legacy_relationship_body)
        WC232_RETIRE_LEGACY_MATURITY_SCORE    = tostring(var.feature_settings.wc232_retire_legacy_maturity_score)
      },
      var.feature_settings.graph_api_version == null ? {} : { META_GRAPH_API_VERSION = var.feature_settings.graph_api_version }
    )
    "billing-engine" = {
      WALLET_AUTHORITY                         = var.feature_settings.wallet_authority
      TRIAL_IDENTITY_BINDING_MODE              = var.feature_settings.trial_identity_binding_mode
      PAYMENT_CONFIRMATION_MODE                = var.feature_settings.payment_confirmation_mode
      DMA_CREDIT_ESTIMATE_ENABLED              = tostring(var.feature_settings.dma_credit_estimate_enabled)
      DMA_RESERVATION_EXPIRY_ENABLED           = tostring(var.feature_settings.dma_reservation_expiry_enabled)
      TRIAL_SPEND_CAP_ENABLED                  = tostring(var.feature_settings.trial_spend_cap_enabled)
      WALLET_HOLD_RECONCILIATION_ENABLED       = tostring(var.feature_settings.wallet_hold_reconciliation_enabled)
      WALLET_HOLD_RECONCILIATION_GRACE_MINUTES = tostring(var.feature_settings.wallet_hold_reconciliation_grace_minutes)
    }
    # WC-212 (pack A, C, D, F, K, E, O): the DMA mesh switches Professional Runtime reads. Lists and the quiet window are
    # passed as JSON or plain text; a value that is absent means off.
    "professional-runtime" = merge({
      DMA_TOOL_LOOP_SKILLS           = jsonencode(var.feature_settings.dma_tool_loop_skills)
      DMA_SKILL_COMPLETION_ENABLED   = tostring(var.feature_settings.dma_skill_completion_enabled)
      DMA_CREDIT_ESTIMATE_ENABLED    = tostring(var.feature_settings.dma_credit_estimate_enabled)
      DMA_CREDIT_LADDER_ENABLED      = tostring(var.feature_settings.dma_credit_ladder_enabled)
      DMA_OBSERVATION_SOURCES        = jsonencode(var.feature_settings.dma_observation_sources)
      DMA_CONTEXT_READ_ENABLED       = tostring(var.feature_settings.dma_context_read_enabled)
      DMA_APPROVAL_EXPIRY_ENABLED    = tostring(var.feature_settings.dma_approval_expiry_enabled)
      DMA_POLICY_CHECKS_ENABLED      = tostring(var.feature_settings.dma_policy_checks_enabled)
      DMA_SCHEDULER_ENABLED          = tostring(var.feature_settings.dma_scheduler_enabled)
      Scheduler__Enabled             = tostring(var.feature_settings.dma_scheduler_enabled)
      DMA_DAILY_CAP_INSTAGRAM        = tostring(var.feature_settings.dma_daily_cap_instagram)
      DMA_DAILY_CAP_FACEBOOK         = tostring(var.feature_settings.dma_daily_cap_facebook)
      DMA_DAILY_CAP_GOOGLE           = tostring(var.feature_settings.dma_daily_cap_google)
      DMA_PUBLISH_QUIET_WINDOW       = var.feature_settings.dma_publish_quiet_window
      DMA_POST_GAP_MINUTES           = tostring(var.feature_settings.dma_post_gap_minutes)
      DMA_RETRY_DELAY_MINUTES        = tostring(var.feature_settings.dma_retry_delay_minutes)
      DMA_MEDIA_IMAGES_ENABLED       = tostring(var.feature_settings.dma_media_images_enabled)
      DMA_CONVERSATION_LAYER_ENABLED = tostring(var.feature_settings.dma_conversation_layer_enabled)
      DMA_LANGUAGES                  = jsonencode(var.feature_settings.dma_languages)
      DMA_PROFESSIONAL_LOOP_ENABLED  = tostring(var.feature_settings.dma_professional_loop_enabled)
      TRIAL_PLANNER_ENABLED          = tostring(var.feature_settings.trial_planner_enabled)
      TRIAL_SPEND_ENABLED            = tostring(var.feature_settings.trial_spend_enabled)
      TRIAL_OBSERVATION_ENABLED      = tostring(var.feature_settings.trial_observation_enabled)
      TRIAL_MODEL_PASS_ENABLED       = tostring(var.feature_settings.trial_model_pass_enabled)
      AI_NATIVE_TRIAL_UI             = tostring(var.feature_settings.ai_native_trial_ui)
      TRIAL_READER_TIMEOUT_SECONDS   = tostring(var.feature_settings.trial_reader_timeout_seconds)
      # WC-225 (CS-11): off and empty unless Demo states otherwise; the gateway also needs a non-empty adapter list.
      EMPLOYED_ADAPTER_GATEWAY_ENABLED = tostring(var.feature_settings.employed_adapter_gateway_enabled)
      EMPLOYED_ADAPTERS                = jsonencode(var.feature_settings.employed_adapters)
      OFFERING_USAGE_ESTIMATE_ENABLED  = tostring(var.feature_settings.offering_usage_estimate_enabled)
      },
      # WC-216 (WC216-R043): the business's time zone has no default; unset emits no variable and the runtime, with the scheduler on,
      # refuses to start and names it.
      var.feature_settings.dma_schedule_time_zone == null ? {} : { Scheduler__TimeZone = var.feature_settings.dma_schedule_time_zone },
      # The same rates Business Platform binds from trial_model, so trial model calls are charged at one price; none when no provider is stated.
      var.feature_settings.trial_model.provider == "" ? {} : {
        TRIAL_MODEL_INPUT_PAISE_PER_MILLION  = tostring(var.feature_settings.trial_model.input_paise_per_million)
        TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION = tostring(var.feature_settings.trial_model.output_paise_per_million)
      },
    )
    "ai-runtime" = merge({
      DMA_SKILL_COMPLETION_ENABLED   = tostring(var.feature_settings.dma_skill_completion_enabled)
      DMA_CONVERSATION_LAYER_ENABLED = tostring(var.feature_settings.dma_conversation_layer_enabled)
      DMA_MEDIA_IMAGES_ENABLED       = tostring(var.feature_settings.dma_media_images_enabled)
      DMA_MEDIA_UPLOADS_ENABLED      = tostring(var.feature_settings.dma_media_uploads_enabled)
      # WC-219 (W2): the image vendor the media route uses; NONE (the default) answers vendor_not_enabled before any call.
      MEDIA_IMAGE_VENDOR = var.feature_settings.dma_media_image_vendor
    }, local.media_ai_runtime_environment)
  }
}

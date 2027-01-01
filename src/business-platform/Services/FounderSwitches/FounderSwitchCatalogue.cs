// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the closed catalogue, package F)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-023, C-059, C-063, FD-24

using Waooaw.BusinessPlatform.Services.FounderViewAs;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Waooaw.BusinessPlatform.Services.TrialPass;

namespace Waooaw.BusinessPlatform.Services.FounderSwitches;

public enum SwitchNeedKind
{
    /// <summary>A fact the platform cannot read (counsel, App Review, a merchant account): shown as text, acknowledged by the Founder.</summary>
    Text,

    /// <summary>A provider credential that must be connected on the Admin > Providers screen; only its presence is read, never the secret.</summary>
    Provider,

    /// <summary>Another switch that must already be on (or chosen).</summary>
    Switch,

    /// <summary>A platform setting that must be complete for this environment, read from the live configuration (never a secret).</summary>
    Setting,
}

/// <param name="Text">The plain-language need.</param>
/// <param name="Hard">A hard need blocks turning the switch on; a soft need only has to be acknowledged.</param>
/// <param name="Kind">How the need is checked.</param>
/// <param name="Target">The image vendor or the switch key a <see cref="SwitchNeedKind.Provider"/> or <see cref="SwitchNeedKind.Switch"/> need reads.</param>
public sealed record SwitchNeedDefinition(
    string Text,
    bool Hard,
    SwitchNeedKind Kind = SwitchNeedKind.Text,
    string? Target = null
);

/// <summary>One switch the Founder sees. A locked switch is shown read-only with its reason and never changes at runtime.</summary>
public sealed record SwitchDefinition(
    string Key,
    string Title,
    string Group,
    string Kind,
    IReadOnlyList<string>? Options,
    string? Recommended,
    string DefaultValue,
    IReadOnlyList<string> Consumers,
    IReadOnlyList<string> BpConfigKeys,
    bool AppliesLive,
    string? LockedReason,
    bool ProdLocked,
    IReadOnlyList<SwitchNeedDefinition> Needs
)
{
    public const string BoolKind = "bool";
    public const string EnumKind = "enum";

    public bool Locked => LockedReason is not null;

    /// <summary>The value that means off or refuse: false for a switch, the first option (UNDECIDED or NONE) for a model.</summary>
    public string OffValue => Kind == BoolKind ? "false" : DefaultValue;

    public bool IsOff(string? value) => string.Equals(value, OffValue, StringComparison.Ordinal);

    public bool Allows(string? value) =>
        value is not null
        && (
            Kind == BoolKind
                ? value is "true" or "false"
                : Options is { } options && options.Contains(value, StringComparer.Ordinal)
        );
}

/// <summary>
/// The closed set of switches of the Founder screen: every boolean or enumerated <c>feature_settings</c> key plus the three models, and
/// the read-only rows (sandbox lists, money authority, kill switches, tuning). A key outside the set can never be stored. Each row names
/// who reads it (<c>bp</c>, <c>pr</c>, <c>air</c> and others), the Business Platform configuration keys the runtime overlay writes, and
/// what it needs before it may be turned on. <c>AppliesLive</c> is true only where the reader asks for the value on each use.
/// </summary>
public static class FounderSwitchCatalogue
{
    public const string Skills = "Skills";
    public const string Publishing = "Publishing";
    public const string Pictures = "Pictures";
    public const string AdsAndMoney = "Ads and money";
    public const string MessagingAndEmail = "Messaging and email";
    public const string Models = "Models";
    public const string Safety = "Safety";

    /// <summary>The provider each image vendor is read from on Admin > Providers (a registry provider name, never a secret).</summary>
    public static readonly IReadOnlyDictionary<string, string> ImageVendorProviders =
        new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["GEMINI_IMAGE"] = "gemini-image",
        };

    private static readonly string[] Bp = ["bp"];
    private static readonly string[] BpPr = ["bp", "pr"];
    private static readonly string[] BpAir = ["bp", "air"];
    private static readonly string[] Pr = ["pr"];
    private static readonly string[] PrAir = ["pr", "air"];
    private static readonly string[] Air = ["air"];
    private static readonly string[] NoKeys = [];
    private static readonly SwitchNeedDefinition[] NoNeeds = [];

    public static readonly IReadOnlyList<SwitchDefinition> All = Build();

    private static readonly Dictionary<string, SwitchDefinition> ByKey = All.ToDictionary(
        item => item.Key,
        StringComparer.Ordinal
    );

    public static SwitchDefinition? Find(string? key) =>
        key is not null && ByKey.TryGetValue(key, out var found) ? found : null;

    /// <summary>True when the value is the off or refuse value of a known, changeable switch. Anything else is never safe to keep.</summary>
    public static bool IsSafeValue(string key, string value) =>
        Find(key) is { Locked: false } found && found.IsOff(value);

    /// <summary>The professional types the platform admits, read from the admitted-manifest configuration rather than named here.</summary>
    private static string[] DeclaredProfessionalTypes() =>
        Services.DeclaredProfessionals.AdmittedTypes(AppContext.BaseDirectory);

    private static SwitchDefinition Flag(
        string key,
        string title,
        string group,
        string[] consumers,
        string[] bpKeys,
        SwitchNeedDefinition[]? needs = null,
        bool live = false,
        bool prodLocked = false
    ) =>
        new(
            key,
            title,
            group,
            SwitchDefinition.BoolKind,
            ["true", "false"],
            null,
            "false",
            consumers,
            bpKeys,
            live,
            null,
            prodLocked,
            needs ?? NoNeeds
        );

    private static SwitchDefinition Model(
        string key,
        string title,
        string group,
        string[] options,
        string recommended,
        string[] consumers,
        string[] bpKeys,
        SwitchNeedDefinition[] needs,
        bool live = false,
        bool prodLocked = false
    ) =>
        new(
            key,
            title,
            group,
            SwitchDefinition.EnumKind,
            options,
            recommended,
            options[0],
            consumers,
            bpKeys,
            live,
            null,
            prodLocked,
            needs
        );

    private static SwitchDefinition Locked(
        string key,
        string title,
        string reason,
        string[] consumers,
        string[] bpKeys,
        string defaultValue = ""
    ) =>
        new(
            key,
            title,
            Safety,
            SwitchDefinition.EnumKind,
            null,
            null,
            defaultValue,
            consumers,
            bpKeys,
            false,
            reason,
            true,
            NoNeeds
        );

    private static SwitchNeedDefinition Soft(string text) => new(text, false);

    private static SwitchNeedDefinition After(string key, string text) =>
        new(text, true, SwitchNeedKind.Switch, key);

    /// <summary>WC223: the trial's model provider, model and prices must be set before the model pass can be switched on, so a new environment never
    /// has a switch that is on and a path that silently does nothing.</summary>
    public const string TrialModelSettingsTarget = "trial_model";

    private static SwitchNeedDefinition TrialModelSettings() =>
        new(
            "The trial's model settings (provider, model and prices) are set for this environment.",
            true,
            SwitchNeedKind.Setting,
            TrialModelSettingsTarget
        );

    /// <summary>WC235-R010: the daily ceiling and the first tranche must be set before the ceiling can be switched on; absent amounts count as zero and
    /// would queue every new trial start.</summary>
    public const string TrialCeilingAmountsTarget = "trial_ceiling_amounts";

    private static SwitchNeedDefinition TrialCeilingAmounts() =>
        new(
            "The daily ceiling and the first tranche are set for this environment (both above zero).",
            true,
            SwitchNeedKind.Setting,
            TrialCeilingAmountsTarget
        );

    private static IReadOnlyList<SwitchDefinition> Build()
    {
        const string sandbox =
            "The sandbox allow-lists are lifted by a separate Founder act and never from this screen.";
        const string tuning =
            "A tuning value: it changes with the environment configuration in a reviewed change, not at runtime.";
        return
        [
            // Skills
            Flag(
                "dma_skill_completion_enabled",
                "Skills can complete work with the platform",
                Skills,
                ["bp", "pr", "air", "billing"],
                ["SkillEngine:SkillCompletionEnabled"],
                live: true
            ),
            Flag(
                "dma_conversation_layer_enabled",
                "Skills can answer in the owner conversation",
                Skills,
                ["bp", "pr", "air"],
                ["SkillEngine:ConversationLayerEnabled"],
                live: true
            ),
            Flag(
                "ai_native_trial_ui",
                "The AI Native trial: the puzzle conversation page and its output events",
                Skills,
                BpPr,
                [AiNativeTrialSwitch.ConfigurationKey],
                live: true
            ),
            Flag(
                TrialPlannerSwitches.Planner,
                "The AI Native trial planner: it chooses each turn, asks only what it cannot see and stops within one turn of an Emergency Stop",
                Skills,
                BpPr,
                [TrialPlannerSwitches.PlannerKey],
                [After("ai_native_trial_ui", "The AI Native trial is on.")],
                live: true
            ),
            Flag(
                TrialPlannerSwitches.Observation,
                "The planner may read public pages behind the owner's notice (never on its own: the notice, the source rules and the hostile-page screen still apply)",
                Safety,
                Pr,
                [TrialPlannerSwitches.ObservationKey],
                live: true
            ),
            Flag(
                TrialPlannerSwitches.Spend,
                "The planner may spend its trial grant by reservation (never above the cap and the released tranche)",
                Safety,
                ["pr", "billing"],
                [TrialPlannerSwitches.SpendKey],
                live: true
            ),
            Flag(
                TrialPlannerSwitches.ModelPass,
                "The trial planner may think with the model inside the trial's own allowance, through a one-turn pass that carries the paise already reserved as its ceiling (never on its own: the planner switch, the spend reservation and the pass checks still apply)",
                Safety,
                BpPr,
                [TrialPlannerSwitches.ModelPassKey],
                [
                    After(TrialPlannerSwitches.Planner, "The trial planner is on."),
                    TrialModelSettings(),
                ],
                live: true
            ),
            Flag(
                TrialEndHireSwitches.EndHire,
                "The end of a trial: days left, the story, the hire on the payment confirmation time, the goal confirmed after payment and the retention",
                Skills,
                ["bp", "billing"],
                [TrialEndHireSwitches.EndHireKey],
                live: true
            ),
            Flag(
                TrialEndHireSwitches.DailyCeiling,
                "A daily limit on new trial starts in India time, with a waiting line",
                Safety,
                ["bp", "billing"],
                [TrialEndHireSwitches.DailyCeilingKey],
                [TrialCeilingAmounts()],
                live: true
            ),
            Flag(
                TrialEndHireSwitches.AdmissionPaused,
                "Pause new trial starts (they wait in line; trials already started carry on)",
                Safety,
                Bp,
                [TrialEndHireSwitches.AdmissionPausedKey],
                live: true
            ),
            Flag(
                PurchaseReadinessService.SwitchKey,
                "Purchase readiness: before any payment is taken for a hire, check that every purchased capability is admitted, published, bound and available (fails closed: an unavailable offering never captures payment)",
                Safety,
                Bp,
                [PurchaseReadinessService.EnabledKey],
                live: true
            ),
            Flag(
                TrialEndHireSwitches.Funnel,
                "Record the bounded trial funnel events J0 to J8",
                Safety,
                Bp,
                [TrialEndHireSwitches.FunnelKey],
                live: true
            ),
            Flag(
                TrialEndHireSwitches.Board,
                "The Founder trial economics board",
                Safety,
                Bp,
                [TrialEndHireSwitches.BoardKey],
                live: true
            ),
            Flag(
                FounderViewAsSwitch.Key,
                "The Founder may view the customer pages as one chosen customer sees them: read only, for 15 minutes, every request recorded, the customer is not told",
                Safety,
                Bp,
                [FounderViewAsSwitch.ConfigurationKey],
                live: true
            ),
            Flag(
                "dma_context_read_enabled",
                "Skills can read what the platform knows about the business",
                Skills,
                BpPr,
                ["SkillEngine:ContextReadEnabled"]
            ),
            Flag(
                "dma_professional_loop_enabled",
                "The professional reasons turn by turn in the owner conversation (the common intelligence loop), inside one reserved allowance per turn",
                Skills,
                BpPr,
                DeclaredProfessionalTypes().Select(ProfessionalLoopSwitches.KeyFor).ToArray(),
                [
                    After(
                        "dma_conversation_layer_enabled",
                        "Skills can answer in the owner conversation."
                    ),
                ],
                live: true
            ),
            Flag(
                "dma_improvement_ledger_enabled",
                "The improvement ledger records what each skill learns",
                Skills,
                Bp,
                ["SkillEngine:ImprovementLedgerEnabled"]
            ),
            Flag(
                "dma_credit_estimate_enabled",
                "Show a credit estimate before a skill runs",
                Skills,
                ["bp", "pr", "billing"],
                ["SkillEngine:CreditEstimateEnabled"]
            ),
            Flag(
                "dma_credit_ladder_enabled",
                "Step a skill down a cheaper ladder when credit runs low",
                Skills,
                Pr,
                NoKeys
            ),
            Flag(
                "dma_reservation_expiry_enabled",
                "Release credit held for work that never finished",
                Skills,
                ["bp", "billing"],
                ["SkillEngine:ReservationExpiryEnabled"]
            ),
            Flag(
                "dma_approval_expiry_enabled",
                "Approvals expire when the owner does not answer in time",
                Skills,
                BpPr,
                ["SkillEngine:ApprovalExpiryEnabled"]
            ),
            Flag(
                "dma_connection_events_enabled",
                "Tell skills when an owner connects or disconnects an account",
                Skills,
                Bp,
                ["SkillEngine:ConnectionEventsEnabled"]
            ),
            Flag(
                "dma_agent_declared_alerts_enabled",
                "Let a skill raise an alert to the owner",
                Skills,
                Bp,
                ["SkillEngine:AgentDeclaredAlertsEnabled"]
            ),
            Flag(
                "dma_policy_checks_enabled",
                "Check every proposal against the platform rules before it goes on",
                Skills,
                BpPr,
                ["Policy:Enabled"],
                live: true
            ),
            Flag(
                "dma_scheduler_enabled",
                "Schedule approved posts and publish them at the planned time",
                Skills,
                BpPr,
                ["Scheduler:Enabled"],
                [Soft("A business time zone is set for the environment.")],
                live: true
            ),
            Flag(
                "dma_inbox_enabled",
                "Customer inbox, contact book and lead cases",
                Skills,
                Bp,
                ["SkillEngine:InboxEnabled", "Inbox:Enabled"],
                [
                    Soft("Counsel has reviewed the consent and STOP wording (counsel status)."),
                    Soft("The channel the inbox reads is set up in a test account."),
                ]
            ),
            // Publishing
            Flag(
                "dma_publication_enabled",
                "The publishing pipeline (every post goes through its checks)",
                Publishing,
                Bp,
                ["Publication:Enabled"],
                [Soft("Posting stays inside the sandbox accounts until the Founder lifts it.")]
            ),
            Flag(
                "dma_instagram_publish_enabled",
                "Publish to Instagram",
                Publishing,
                Bp,
                ["SkillEngine:InstagramPublishEnabled"],
                [
                    After("dma_publication_enabled", "The publishing pipeline is on."),
                    Soft("Meta App Review is approved for Instagram publishing."),
                ]
            ),
            Flag(
                "dma_google_custody_decided",
                "The Founder has decided how Google tokens are kept",
                Publishing,
                Bp,
                ["Google:CustodyDecided"],
                [
                    Soft(
                        "The keep-or-exit custody decision is recorded; until then no live Google token is stored or used."
                    ),
                ]
            ),
            Flag(
                "dma_gbp_executor_enabled",
                "Post to the Google Business Profile",
                Publishing,
                Bp,
                ["GbpExecutor:Enabled"],
                [
                    After("dma_publication_enabled", "The publishing pipeline is on."),
                    After("dma_google_custody_decided", "The Google custody decision is recorded."),
                    Soft("Google verification of the platform is complete."),
                ]
            ),
            Flag(
                "real_work_publish_guard_enabled",
                "Require recorded approval evidence before anything is published",
                Publishing,
                Bp,
                ["PublishGuard:Enabled"]
            ),
            Flag(
                "ce_artifact_binding_strict_decisions",
                "Constitutional Engine: bind each decision to its exact artifact",
                Publishing,
                ["ce"],
                NoKeys
            ),
            Flag(
                "ce_artifact_binding_verify_evidence",
                "Constitutional Engine: verify the evidence behind a decision",
                Publishing,
                ["ce"],
                NoKeys
            ),
            Model(
                "dma_website_hosting_model",
                "Website hosting model",
                Publishing,
                [
                    "UNDECIDED",
                    "WAOOAW_HOSTED_STATIC",
                    "OWNER_DOMAIN_STATIC",
                    "OWNER_BUILDER_HANDOFF",
                ],
                "WAOOAW_HOSTED_STATIC",
                Bp,
                ["Website:HostingModel"],
                [
                    Soft(
                        "The Founder has decided the hosting model; nothing is provisioned by this switch."
                    ),
                ]
            ),
            // Pictures
            Flag(
                "dma_media_images_enabled",
                "Make pictures for posts",
                Pictures,
                PrAir,
                NoKeys,
                [
                    Soft(
                        "An image vendor is chosen under Models and its key is connected on Admin > Providers."
                    ),
                    Soft("The content safety scanner decision is recorded."),
                ],
                live: true,
                prodLocked: true
            ),
            Flag(
                "dma_media_uploads_enabled",
                "Let owners upload their own pictures",
                Pictures,
                BpAir,
                ["SkillEngine:MediaUploadsEnabled"],
                [
                    Soft(
                        "Hash matching of uploads is qualified (stays off in Production until then)."
                    ),
                ],
                live: true,
                prodLocked: true
            ),
            // Ads and money
            Flag(
                "dma_booking_executor_enabled",
                "Take booking holds and payment links",
                AdsAndMoney,
                Bp,
                ["BookingExecutor:Enabled"],
                [
                    Soft(
                        "A merchant account and payment gateway keys are set up (test mode first)."
                    ),
                    Soft(
                        "A captured payment never confirms a booking; the owner confirms every booking."
                    ),
                ],
                prodLocked: true
            ),
            Model(
                "dma_boost_wallet_model",
                "Boost wallet model",
                AdsAndMoney,
                ["UNDECIDED", "PREPAID_BOOST_WALLET", "OWNER_DIRECT_TO_META"],
                "PREPAID_BOOST_WALLET",
                Bp,
                ["AdsExecutor:WalletModel"],
                [Soft("Counsel has reviewed how boost money is held (counsel status).")],
                prodLocked: true
            ),
            Flag(
                "dma_ads_executor_enabled",
                "Run paid boosts and ads",
                AdsAndMoney,
                Bp,
                ["AdsExecutor:Enabled"],
                [
                    After(
                        "dma_boost_wallet_model",
                        "A boost wallet model is chosen (not undecided)."
                    ),
                    Soft("Counsel has reviewed paid campaigns, audiences and customer content."),
                    Soft("The Meta tester app or App Review is in place for ads."),
                    Soft("A WAOOAW-owned ad account exists for the sandbox."),
                ],
                prodLocked: true
            ),
            // Messaging and email
            Flag(
                "dma_email_executor_enabled",
                "Send email to customers",
                MessagingAndEmail,
                Bp,
                ["EmailExecutor:Enabled"],
                [
                    Soft("An email provider is chosen and its sender domain is authenticated."),
                    Soft(
                        "Counsel has reviewed the email wording and unsubscribe rules (counsel status)."
                    ),
                ],
                prodLocked: true
            ),
            Flag(
                "dma_messaging_executor_enabled",
                "Send WhatsApp messages to customers",
                MessagingAndEmail,
                Bp,
                ["MessagingExecutor:Enabled"],
                [
                    Soft("WhatsApp templates are approved and the business number is verified."),
                    Soft("Counsel has reviewed customer messaging (counsel status)."),
                ],
                prodLocked: true
            ),
            Flag(
                "whatsapp_stop_acknowledgement_enabled",
                "Acknowledge a customer's STOP on WhatsApp",
                MessagingAndEmail,
                Bp,
                ["Protocol:WhatsAppStopAcknowledgementEnabled"]
            ),
            // Models
            Model(
                "dma_media_image_vendor",
                "Image vendor",
                Models,
                ["NONE", "GEMINI_IMAGE"],
                "GEMINI_IMAGE",
                Air,
                NoKeys,
                [
                    new SwitchNeedDefinition(
                        "The vendor key is connected on Admin > Providers.",
                        true,
                        SwitchNeedKind.Provider,
                        "GEMINI_IMAGE"
                    ),
                ],
                live: true,
                prodLocked: true
            ),
            // Platform
            Flag("workbench_enabled", "The owner workbench", Safety, Bp, ["Workbench:Enabled"]),
            Flag(
                "web_conversation_enabled",
                "Web conversation stories use the events route",
                Safety,
                ["web"],
                NoKeys
            ),
            Flag(
                "employment_protocol_enabled",
                "The employment protocol gate",
                Safety,
                Bp,
                ["EmploymentProtocol:Enabled"]
            ),
            Locked(
                "wallet_authority",
                "Who is the authority for the wallet",
                "The wallet authority is a money switch with its own recorded Founder decision (S8); it changes only in a reviewed change.",
                ["bp", "billing"],
                NoKeys,
                "LEGACY"
            ),
            Locked(
                "trial_identity_binding_mode",
                "Trial identity binding mode",
                "An identity guard on trials; it changes only in a reviewed change.",
                ["billing"],
                NoKeys,
                "RECORD"
            ),
            Locked(
                "employment_protocol_rollback_epoch",
                "Employment protocol rollback epoch",
                "The epoch is never reused and only moves forward in a reviewed change.",
                Bp,
                ["EmploymentProtocol:RollbackEpoch"]
            ),
            Locked(
                "acceptance_synthetic_tenants_enabled",
                "Synthetic customers for acceptance tests",
                "Synthetic acceptance settings exist only for Demo and UAT and are set in the environment configuration.",
                Bp,
                ["AcceptanceSyntheticTenants:Enabled"]
            ),
            Locked(
                "acceptance_synthetic_whatsapp_messages_per_minute",
                "Synthetic WhatsApp messages per minute",
                tuning,
                Bp,
                ["AcceptanceSyntheticTenants:WhatsAppMessagesPerMinute"]
            ),
            Locked(
                "graph_api_version",
                "Meta Graph API version",
                "A version change needs a reviewed change and a replay of the Meta contract tests.",
                ["bp", "web"],
                NoKeys
            ),
            Locked(
                "platform_access",
                "Founder and staff access list",
                "Access is granted only from the environment configuration and the access screen, never from a switch.",
                Bp,
                NoKeys
            ),
            Locked(
                "kill_switch_skills",
                "Emergency stop of a skill",
                "The emergency stop has its own Founder screen and evidence; it is not a switch.",
                Bp,
                NoKeys
            ),
            Locked(
                "publish_sandbox_only",
                "Publishing stays in the sandbox accounts",
                "Lifting the publishing sandbox is a separate Founder act (FD-24).",
                Bp,
                NoKeys
            ),
            Locked(
                "sandbox_allow_google_profile",
                "Sandbox accounts: Google Business Profile",
                sandbox,
                Bp,
                ["Sandbox:AllowGoogleProfile"]
            ),
            Locked(
                "sandbox_allow_payment",
                "Sandbox accounts: payment",
                sandbox,
                Bp,
                ["Sandbox:AllowPayment"]
            ),
            Locked(
                "sandbox_allow_email",
                "Sandbox accounts: email",
                sandbox,
                Bp,
                ["Sandbox:AllowEmail"]
            ),
            Locked(
                "sandbox_allow_messaging",
                "Sandbox accounts: messaging",
                sandbox,
                Bp,
                ["Sandbox:AllowMessaging"]
            ),
            Locked("sandbox_allow_ads", "Sandbox accounts: ads", sandbox, Bp, ["Sandbox:AllowAds"]),
            Locked(
                "dma_approval_window_hours",
                "Approval window (hours)",
                tuning,
                Bp,
                ["SkillEngine:ApprovalWindowHours"]
            ),
            Locked(
                "dma_approval_long_window_hours",
                "Long approval window (hours)",
                tuning,
                Bp,
                ["SkillEngine:ApprovalLongWindowHours"]
            ),
            Locked("dma_daily_cap_instagram", "Daily post cap: Instagram", tuning, Pr, NoKeys),
            Locked("dma_daily_cap_facebook", "Daily post cap: Facebook", tuning, Pr, NoKeys),
            Locked("dma_daily_cap_google", "Daily post cap: Google profile", tuning, Pr, NoKeys),
            Locked("dma_post_gap_minutes", "Minutes between two posts", tuning, Pr, NoKeys),
            Locked("dma_retry_delay_minutes", "Minutes before a retry", tuning, Pr, NoKeys),
            Locked("dma_publish_quiet_window", "Quiet hours for publishing", tuning, Pr, NoKeys),
        ];
    }
}

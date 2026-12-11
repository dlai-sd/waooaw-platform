// Implements: architecture/reference/components/dma-executors-pack.md §5.3, §5.5, §5.11 (WC218-R041, WC218-R042, WC218-R045, WC218-R051, WC218-R053, WC218-R054)
// Constitutional basis: C-023, C-041, C-043, C-056, C-059, C-062, C-063, ADR-066, ADR-069

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>The codes of the paid advertising executor beyond the shared set (executors pack section 5.3).</summary>
public static class AdsCodes
{
    public const string BoostIneligible = "BOOST_INELIGIBLE";
    public const string CapExceeded = "cap_exceeded";
    public const string FundingSourceNotAllowed = "FUNDING_SOURCE_NOT_ALLOWED";
    public const string AccountCapMismatch = "ACCOUNT_CAP_MISMATCH";
    public const string ReadAccessMissing = "READ_ACCESS_MISSING";
    public const string SpendDiscrepancy = "SPEND_DISCREPANCY";
    public const string PriceUnknown = "price_unknown";
    public const string SuccessorRequired = "SUCCESSOR_REQUIRED";
    public const string AccountNotFunded = "ACCOUNT_NOT_FUNDED";
    public const string ModeMismatch = "ADS_MODE_MISMATCH";
    public const string LiveNotStarted = "ADS_LIVE_NOT_STARTED";
    public const string StandingRuleRefused = "STANDING_RULE_REFUSED";
    public const string SystemActorRefused = "SYSTEM_ACTOR_REFUSED";
    public const string SafeDirectionPending = "SAFE_DIRECTION_PENDING";
    public const string SafeDirectionNotAccepted = "SAFE_DIRECTION_NOT_ACCEPTED";
    public const string DiscretionaryPauseRefused = "DISCRETIONARY_PAUSE_REFUSED";
    public const string TriggerNotLatched = "TRIGGER_NOT_LATCHED";
    public const string CampaignNotFound = "CAMPAIGN_NOT_FOUND";
    public const string CeAvailable = "CE_AVAILABLE";
    public const string CreateNotPaused = "CREATE_NOT_PAUSED";
}

/// <summary>The funding buckets of the Ad Spend Wallet. Only <see cref="AdSpend"/> may fund a boost (ADR-066 decision 8).</summary>
public static class AdsFunding
{
    public const string AdSpend = "ad_spend";
    public const string CreditTopUp = "credit_topup";

    /// <summary>The owner pays Meta directly (wallet model <c>OWNER_DIRECT_TO_META</c>): the spend is recorded as owner-paid and no WAOOAW wallet is drawn.</summary>
    public const string OwnerDirect = "owner_direct";

    public static bool IsAdSpend(string? source) =>
        string.Equals(source, AdSpend, StringComparison.Ordinal);
}

/// <summary>The campaign states of <c>CampaignState</c> (demand contract 7.1) that the executor uses, plus <c>RESERVED</c> before dispatch.</summary>
public static class AdsCampaignStates
{
    public const string Reserved = "RESERVED";
    public const string Dispatching = "DISPATCHING";
    public const string Active = "ACTIVE";
    public const string PausePending = "PAUSE_PENDING";
    public const string Paused = "PAUSED";
    public const string Reconciling = "RECONCILING";
    public const string Failed = "FAILED";
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";
    public const string Superseded = "SUPERSEDED";

    public static bool IsLive(string state) => state is Active or PausePending;
}

public static class AdsAccountModels
{
    public const string WaooawManaged = "WAOOAW_MANAGED";
}

/// <summary>The closed reasons of a pause (pack 5.3). <see cref="Owner"/> is the discretionary one: it needs a decision and never the safe-direction path.</summary>
public static class AdsPauseReasons
{
    public const string StopRuleCap = "STOP_RULE_CAP";
    public const string StopRuleEndDate = "STOP_RULE_END_DATE";
    public const string StopRuleOwnerThreshold = "STOP_RULE_OWNER_THRESHOLD";
    public const string ProviderRejection = "PROVIDER_REJECTION";
    public const string KillSwitch = "KILL_SWITCH";
    public const string EmergencyStop = "EMERGENCY_STOP";
    public const string ApprovalExpiry = "APPROVAL_EXPIRY";
    public const string ConnectionRevoked = "CONNECTION_REVOKED";
    public const string ViewerAccessLost = "VIEWER_ACCESS_LOST";
    public const string SpendDiscrepancy = "SPEND_DISCREPANCY";
    public const string FailSafeHalt = "FAIL_SAFE_HALT";
    public const string Owner = "OWNER";

    public static readonly IReadOnlySet<string> All = new HashSet<string>(StringComparer.Ordinal)
    {
        StopRuleCap,
        StopRuleEndDate,
        StopRuleOwnerThreshold,
        ProviderRejection,
        KillSwitch,
        EmergencyStop,
        ApprovalExpiry,
        ConnectionRevoked,
        ViewerAccessLost,
        SpendDiscrepancy,
        FailSafeHalt,
        Owner,
    };

    /// <summary>The triggers the safe-direction path accepts: every reason that is a condition already latched in BP, never the owner's discretion.</summary>
    public static bool IsLatchable(string? reason) =>
        reason is not null && reason != Owner && All.Contains(reason);
}

/// <summary>
/// What the owner approved, exactly (executors pack 5.6 check 1): the object, the creative, the budget, the schedule, the targeting, the
/// stop rules and the funding source. Two records are equal only when every field is, so any change is a different boost and needs a
/// successor version with new owner acts (WC218-R042). <c>SpecialAdCategories</c> is always <c>NONE</c>. Amounts are minor units.
/// </summary>
public sealed record BoostTerms(
    string AdAccountRef,
    string ObjectKind,
    string ObjectRef,
    string CreativeDigest,
    string TargetingDigest,
    int MinimumAudienceAge,
    string ClaimsDomain,
    string Currency,
    long TotalCapMinor,
    long DailyBudgetMinor,
    DateTimeOffset StartsAt,
    DateTimeOffset EndsAt,
    long? MaxCostPerEnquiryMinor,
    string FundingSource,
    string SpecialAdCategories
)
{
    public const string FacebookPost = "FACEBOOK_POST";
    public const string InstagramMedia = "INSTAGRAM_MEDIA";
    public const string NoSpecialCategory = "NONE";

    public bool Shaped =>
        !string.IsNullOrWhiteSpace(AdAccountRef)
        && ObjectKind is FacebookPost or InstagramMedia
        && !string.IsNullOrWhiteSpace(ObjectRef)
        && !string.IsNullOrWhiteSpace(CreativeDigest)
        && !string.IsNullOrWhiteSpace(TargetingDigest)
        && !string.IsNullOrWhiteSpace(ClaimsDomain)
        && Currency.Length == 3
        && TotalCapMinor > 0
        && DailyBudgetMinor > 0
        && EndsAt > StartsAt
        && MinimumAudienceAge is >= 13 and <= 99
        && (MaxCostPerEnquiryMinor is null or > 0);
}

/// <summary>The request body of an executor call: the approved terms, the campaign it acts on (activate, update, pause) and the reason of a pause.</summary>
public sealed record AdsRendering(BoostTerms? Terms, Guid? CampaignId, string? Reason)
{
    public static AdsRendering? TryParse(JsonElement rendering)
    {
        if (rendering.ValueKind != JsonValueKind.Object)
            return null;
        try
        {
            BoostTerms? terms = null;
            if (rendering.TryGetProperty("terms", out var element))
            {
                terms = ReadTerms(element);
                if (terms is null)
                    return null;
            }
            Guid? campaign = null;
            if (rendering.TryGetProperty("campaignId", out var id))
            {
                if (!Guid.TryParse(id.GetString(), out var parsed))
                    return null;
                campaign = parsed;
            }
            return new AdsRendering(
                terms,
                campaign,
                rendering.TryGetProperty("reason", out var reason) ? reason.GetString() : null
            );
        }
        catch (Exception exception)
            when (exception
                    is JsonException
                        or InvalidOperationException
                        or FormatException
                        or OverflowException
            )
        {
            return null;
        }
    }

    private static BoostTerms? ReadTerms(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Object)
            return null;
        string? Text(string name) =>
            element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
                ? value.GetString()
                : null;
        long? Number(string name) =>
            element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.Number
                ? value.GetInt64()
                : null;
        if (
            Text("adAccountRef") is not { } account
            || Text("objectKind") is not { } kind
            || Text("objectRef") is not { } objectRef
            || Text("creativeDigest") is not { } creative
            || Text("targetingDigest") is not { } targeting
            || Text("claimsDomain") is not { } claims
            || Text("currency") is not { } currency
            || Text("fundingSource") is not { } funding
            || Text("specialAdCategories") is not { } special
            || Number("minimumAudienceAge") is not { } age
            || Number("totalCapMinor") is not { } cap
            || Number("dailyBudgetMinor") is not { } daily
            || !DateTimeOffset.TryParse(Text("startsAt"), out var startsAt)
            || !DateTimeOffset.TryParse(Text("endsAt"), out var endsAt)
        )
            return null;
        var terms = new BoostTerms(
            account,
            kind,
            objectRef,
            creative,
            targeting,
            (int)age,
            claims,
            currency,
            cap,
            daily,
            startsAt.ToUniversalTime(),
            endsAt.ToUniversalTime(),
            Number("maxCostPerEnquiryMinor"),
            funding,
            special
        );
        return terms.Shaped ? terms : null;
    }

    /// <summary>The wire form of the terms, as the owner's approved artifact carries them.</summary>
    public static JsonElement Render(
        BoostTerms? terms,
        Guid? campaignId = null,
        string? reason = null
    )
    {
        var body = new Dictionary<string, object?>();
        if (terms is not null)
            body["terms"] = new Dictionary<string, object?>
            {
                ["adAccountRef"] = terms.AdAccountRef,
                ["objectKind"] = terms.ObjectKind,
                ["objectRef"] = terms.ObjectRef,
                ["creativeDigest"] = terms.CreativeDigest,
                ["targetingDigest"] = terms.TargetingDigest,
                ["minimumAudienceAge"] = terms.MinimumAudienceAge,
                ["claimsDomain"] = terms.ClaimsDomain,
                ["currency"] = terms.Currency,
                ["totalCapMinor"] = terms.TotalCapMinor,
                ["dailyBudgetMinor"] = terms.DailyBudgetMinor,
                ["startsAt"] = terms.StartsAt.ToString("O"),
                ["endsAt"] = terms.EndsAt.ToString("O"),
                ["maxCostPerEnquiryMinor"] = terms.MaxCostPerEnquiryMinor,
                ["fundingSource"] = terms.FundingSource,
                ["specialAdCategories"] = terms.SpecialAdCategories,
            };
        if (campaignId is { } id)
            body["campaignId"] = id.ToString("D");
        if (reason is not null)
            body["reason"] = reason;
        return JsonSerializer.SerializeToElement(body);
    }
}

/// <summary>What the executor returns: the shared receipt (state, opaque references, digest, code) and the campaign it concerns.</summary>
public sealed record AdsExecutorResult(
    ExecutorReceipt Receipt,
    Guid? CampaignId,
    string? CampaignState
)
{
    public bool Succeeded => Receipt.Code is null && Receipt.State == PublicationStates.Published;

    public static AdsExecutorResult Refused(string code) =>
        new(
            new ExecutorReceipt(PublicationStates.Blocked, null, null, null, null, code),
            null,
            null
        );
}

/// <summary>
/// The settings of the paid advertising executor, every one off or empty by default. <c>AdsExecutor:Enabled</c> switches the executor,
/// the monitor and the sweep; <c>AdsExecutor:Mode</c> is <c>TEST</c> or <c>LIVE</c> and is read only while the executor is on;
/// <c>AdsExecutor:LiveStarted</c> is the Founder's start of live spend; <c>AdsExecutor:SafeDirectionPause</c> is on only after the
/// Founder accepts ADR-069 decision 6 (without it the path is absent and a pause needs a decision). No token is part of it.
/// </summary>
public sealed record AdsOptions(
    bool Enabled,
    string Environment,
    string Mode,
    bool LiveStarted,
    bool SafeDirectionPause,
    long SpendToleranceMinor,
    TimeSpan JournalSubmitWithin,
    TimeSpan SweepInterval
)
{
    public const string EnabledKey = "AdsExecutor:Enabled";
    public const string ModeKey = "AdsExecutor:Mode";
    public const string LiveStartedKey = "AdsExecutor:LiveStarted";
    public const string SafeDirectionPauseKey = "AdsExecutor:SafeDirectionPause";
    public const string SpendToleranceKey = "AdsExecutor:SpendToleranceMinor";
    public const string JournalSubmitSecondsKey = "AdsExecutor:JournalSubmitSeconds";
    public const string SweepSecondsKey = "AdsExecutor:SweepSeconds";

    public static AdsOptions From(IConfiguration configuration, string? environmentName)
    {
        static bool On(string? value) =>
            string.Equals(value, "true", StringComparison.OrdinalIgnoreCase);
        static int Seconds(string? value, int fallback) =>
            int.TryParse(value, out var parsed) && parsed > 0 ? parsed : fallback;
        return new AdsOptions(
            On(configuration[EnabledKey]),
            (environmentName ?? string.Empty).Trim().ToLowerInvariant(),
            (configuration[ModeKey] ?? string.Empty).Trim().ToUpperInvariant(),
            On(configuration[LiveStartedKey]),
            On(configuration[SafeDirectionPauseKey]),
            long.TryParse(configuration[SpendToleranceKey], out var tolerance) && tolerance >= 0
                ? tolerance
                : 0,
            TimeSpan.FromSeconds(Seconds(configuration[JournalSubmitSecondsKey], 300)),
            TimeSpan.FromSeconds(Seconds(configuration[SweepSecondsKey], 60))
        );
    }
}

public sealed class AdsModeException(string code) : InvalidOperationException(code)
{
    public string Code { get; } = code;
}

/// <summary>
/// The platform ads token's mode must agree with the environment and with the setting, or the service refuses to start (pattern of
/// <c>money_mode.py</c>): live only in production and only after the Founder started it, test everywhere else. An absent or unreadable
/// mode is a mismatch, never a default.
/// </summary>
public static class AdsModeCheck
{
    public const string Test = "TEST";
    public const string Live = "LIVE";

    public static string? Evaluate(
        string environment,
        string configuredMode,
        string providerMode,
        bool liveStarted
    )
    {
        if (configuredMode is not (Test or Live))
            return AdsCodes.ModeMismatch;
        var production = string.Equals(
            environment,
            "production",
            StringComparison.OrdinalIgnoreCase
        );
        if (production != (configuredMode == Live))
            return AdsCodes.ModeMismatch;
        if (!string.Equals(providerMode, configuredMode, StringComparison.Ordinal))
            return AdsCodes.ModeMismatch;
        return configuredMode == Live && !liveStarted ? AdsCodes.LiveNotStarted : null;
    }

    public static void Require(AdsOptions options, string providerMode)
    {
        if (
            Evaluate(options.Environment, options.Mode, providerMode, options.LiveStarted) is
            { } code
        )
            throw new AdsModeException(code);
    }
}

/// <summary>Checked once at start-up while the executor is on: a mismatch stops the host, so a test boost never reaches production and live spend never starts by accident.</summary>
public sealed class AdsStartupCheck(AdsOptions options, IMetaAdsClient client) : IHostedService
{
    public Task StartAsync(CancellationToken cancellationToken)
    {
        if (options.Enabled)
            AdsModeCheck.Require(options, client.Mode);
        return Task.CompletedTask;
    }

    public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;
}

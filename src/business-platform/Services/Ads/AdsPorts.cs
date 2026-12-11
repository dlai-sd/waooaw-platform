// Implements: architecture/reference/components/dma-executors-pack.md §5.2, §5.3, §5.5, §5.6 (WC218-R041, WC218-R049, WC218-R050, WC218-R051, WC218-R052, WC218-R054)
// Constitutional basis: C-023, C-041, C-043, C-056, C-059, C-062, C-063, ADR-066, ADR-069

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>The provider states the executor reads back after a call.</summary>
public static class AdsProviderStates
{
    public const string Paused = "PAUSED";
    public const string Active = "ACTIVE";
    public const string Rejected = "REJECTED";
}

/// <summary>What the provider reports for one campaign: opaque reference, state, spend and enquiries so far (minor units).</summary>
public sealed record AdsProviderCampaign(
    string ProviderCampaignRef,
    string ProviderState,
    long SpentMinor,
    long Enquiries,
    long? TotalCapMinor = null
);

/// <summary>The facts of <c>meta.ads.get_account_readiness</c> (pack 5.3): bound, funded, the account cap, Page and Instagram linked, viewer access.</summary>
public sealed record AdAccountReadiness(
    bool AccountBound,
    bool Funded,
    bool ViewerAccessPresent,
    long? SpendCapMinor,
    bool PageLinked,
    bool InstagramLinked
);

/// <summary>Eligibility is read first; an ineligible object is <c>BOOST_INELIGIBLE</c> and spends nothing (pack 5.4 fact 1).</summary>
public sealed record BoostEligibility(bool Eligible, string? Reason);

public sealed record AdsCreateCall(
    Guid TenantId,
    Guid RelationshipId,
    string RequestRef,
    BoostTerms Terms
);

public sealed record AdsCampaignCall(
    Guid TenantId,
    Guid RelationshipId,
    string AdAccountRef,
    string ProviderCampaignRef,
    string RequestRef
);

public sealed record AdsBudgetCall(
    Guid TenantId,
    Guid RelationshipId,
    string ProviderCampaignRef,
    string RequestRef,
    BoostTerms Terms
);

/// <summary>The provider refused the call with a code of the closed set; nothing was created.</summary>
public sealed class AdsProviderRejectedException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public sealed class AdsNotConfiguredException() : InvalidOperationException("NOT_CONFIGURED");

/// <summary>
/// The authority a pause cites. A pause is the one call that may run without a new decision, and only under
/// <see cref="SafeDirectionPauseAuthority"/>, which only the safe-direction path can make (ADR-069 decision 6). Every other provider call
/// takes the <see cref="ExecutorClearance"/> of a Constitutional Engine decision.
/// </summary>
public abstract record AdsPauseAuthority;

public sealed record DecisionPauseAuthority(ExecutorClearance Clearance) : AdsPauseAuthority;

/// <summary>Cites the decision of the approved create and the journal row written before the call. Built only by <see cref="SafeDirectionPause"/>.</summary>
public sealed record SafeDirectionPauseAuthority : AdsPauseAuthority
{
    internal SafeDirectionPauseAuthority(Guid parentDecisionId, Guid journalId)
    {
        ParentDecisionId = parentDecisionId;
        JournalId = journalId;
    }

    public Guid ParentDecisionId { get; }

    public Guid JournalId { get; }
}

/// <summary>
/// The Meta Marketing client over the platform's own ads credential, which only the platform reads. No member returns the credential. Every
/// call that can spend takes the engine clearance first; a pause takes a <see cref="AdsPauseAuthority"/>; reads take none because they
/// change nothing.
/// </summary>
public interface IMetaAdsClient
{
    /// <summary><c>TEST</c> or <c>LIVE</c>; <c>NONE</c> when nothing is connected.</summary>
    string Mode { get; }

    Task<AdAccountReadiness> GetAccountReadinessAsync(
        Guid tenantId,
        Guid relationshipId,
        string adAccountRef,
        CancellationToken ct
    );

    Task<BoostEligibility> ReadEligibilityAsync(
        string adAccountRef,
        string objectKind,
        string objectRef,
        CancellationToken ct
    );

    Task<AdsProviderCampaign> CreateBoostAsync(
        ExecutorClearance clearance,
        AdsCreateCall call,
        CancellationToken ct
    );

    Task<AdsProviderCampaign> ActivateBoostAsync(
        ExecutorClearance clearance,
        AdsCampaignCall call,
        CancellationToken ct
    );

    Task<AdsProviderCampaign> UpdateBudgetAsync(
        ExecutorClearance clearance,
        AdsBudgetCall call,
        CancellationToken ct
    );

    Task<AdsProviderCampaign> PauseBoostAsync(
        AdsPauseAuthority authority,
        AdsCampaignCall call,
        CancellationToken ct
    );

    /// <summary><c>meta.ads.get_status</c> and <c>get_spend</c>: null when the provider has no such campaign.</summary>
    Task<AdsProviderCampaign?> GetCampaignAsync(
        string adAccountRef,
        string providerCampaignRef,
        CancellationToken ct
    );

    /// <summary>The provider read a reconciliation makes first: the campaign created for one request, if it exists.</summary>
    Task<AdsProviderCampaign?> FindCampaignByRequestAsync(
        string adAccountRef,
        string requestRef,
        CancellationToken ct
    );
}

/// <summary>Connected to nothing: mode <c>NONE</c>, every call refused. The default until the Founder's gates are met.</summary>
public sealed class UnconfiguredMetaAdsClient : IMetaAdsClient
{
    public string Mode => "NONE";

    public Task<AdAccountReadiness> GetAccountReadinessAsync(
        Guid tenantId,
        Guid relationshipId,
        string adAccountRef,
        CancellationToken ct
    ) => Task.FromException<AdAccountReadiness>(new AdsNotConfiguredException());

    public Task<BoostEligibility> ReadEligibilityAsync(
        string adAccountRef,
        string objectKind,
        string objectRef,
        CancellationToken ct
    ) => Task.FromException<BoostEligibility>(new AdsNotConfiguredException());

    public Task<AdsProviderCampaign> CreateBoostAsync(
        ExecutorClearance clearance,
        AdsCreateCall call,
        CancellationToken ct
    ) => Task.FromException<AdsProviderCampaign>(new AdsNotConfiguredException());

    public Task<AdsProviderCampaign> ActivateBoostAsync(
        ExecutorClearance clearance,
        AdsCampaignCall call,
        CancellationToken ct
    ) => Task.FromException<AdsProviderCampaign>(new AdsNotConfiguredException());

    public Task<AdsProviderCampaign> UpdateBudgetAsync(
        ExecutorClearance clearance,
        AdsBudgetCall call,
        CancellationToken ct
    ) => Task.FromException<AdsProviderCampaign>(new AdsNotConfiguredException());

    public Task<AdsProviderCampaign> PauseBoostAsync(
        AdsPauseAuthority authority,
        AdsCampaignCall call,
        CancellationToken ct
    ) => Task.FromException<AdsProviderCampaign>(new AdsNotConfiguredException());

    public Task<AdsProviderCampaign?> GetCampaignAsync(
        string adAccountRef,
        string providerCampaignRef,
        CancellationToken ct
    ) => Task.FromException<AdsProviderCampaign?>(new AdsNotConfiguredException());

    public Task<AdsProviderCampaign?> FindCampaignByRequestAsync(
        string adAccountRef,
        string requestRef,
        CancellationToken ct
    ) => Task.FromException<AdsProviderCampaign?>(new AdsNotConfiguredException());
}

/// <summary>The ad account bound to a relationship and its model (pack 5.5 Segregation). Nothing bound reads as null.</summary>
public sealed record AdAccountBinding(string AdAccountRef, string AccountModel);

public interface IAdAccountBindingReader
{
    Task<AdAccountBinding?> ReadAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

/// <summary>The account spend cap the package entitles the customer to, in minor units; null when no entitlement is recorded. No figure is typed here.</summary>
public interface IAdAccountEntitlements
{
    Task<long?> SpendCapMinorAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

/// <summary>
/// The owner's approval of one boost version: the digest, the exact terms, the predecessor campaign a budget change replaces, when the
/// approval expires and how the two owner records came to exist. A standing rule or a system actor behind either record is refused.
/// </summary>
public sealed record BoostApproval(
    string ArtifactDigest,
    BoostTerms Terms,
    Guid? PredecessorCampaignId,
    DateTimeOffset ApprovalExpiresAt,
    bool OwnerActsRecorded,
    bool ViaStandingRule,
    bool SystemActorRecordedAct
);

public interface IBoostApprovalReader
{
    Task<BoostApproval?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    );
}

/// <summary>Age and claim rules as data (pack 5.4 fact 10): the minimum audience age per claims domain. A domain without a rule has no age rule here; policy covers the claims.</summary>
public sealed record AdsRuleSet(IReadOnlyDictionary<string, int> MinimumAgeByClaimsDomain)
{
    public int? MinimumAgeOf(string claimsDomain) =>
        MinimumAgeByClaimsDomain.TryGetValue(claimsDomain, out var age) ? age : null;
}

public interface IAdsRuleSetSource
{
    AdsRuleSet Current { get; }
}

/// <summary>Health, beauty and fitness advertising is for audiences aged 18 and over (pack 5.4 fact 10, verified); any other rule is data a Founder-owned update adds.</summary>
public sealed class SeedAdsRuleSetSource : IAdsRuleSetSource
{
    public AdsRuleSet Current { get; } =
        new(
            new Dictionary<string, int>(StringComparer.Ordinal)
            {
                ["health"] = 18,
                ["beauty"] = 18,
                ["fitness"] = 18,
            }
        );
}

/// <summary>The remaining included grant (not lapsed) of the customer's Ad Spend Wallet, and the draw against it. No customer-funded money exists while the top-up is dormant.</summary>
public interface IAdGrantBalance
{
    Task<long> RemainingMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset asOf,
        CancellationToken ct
    );

    Task<long> DrawMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid drawId,
        long amountMinor,
        string campaignRef,
        Guid? evidenceId,
        DateTimeOffset asOf,
        CancellationToken ct
    );
}

/// <summary>The customer's approved monthly ad ceiling, which counts the grant (C-043, DC-6). Null when none is approved.</summary>
public interface IAdMonthlyCeilingReader
{
    Task<long?> CeilingMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset asOf,
        CancellationToken ct
    );
}

/// <summary>Whether the Thread Catalog has the unit registered. A missing unit is <c>price_unknown</c>.</summary>
public interface IAdThreadCatalogUnits
{
    Task<bool> IsRegisteredAsync(string unit, CancellationToken ct);
}

public static class AdsUnits
{
    public const string IncludedSpend = "boost.included_spend";
}

/// <summary>What the WBE ledger records as spent for one campaign, to compare with what the provider reports each cycle (pack 5.5 Reconciliation).</summary>
public interface IAdSpendLedgerReader
{
    Task<long> RecordedSpendMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    );
}

public static class AdsAlertAudiences
{
    public const string Owner = "OWNER";
    public const string Founder = "FOUNDER";
    public const string PlatformOwner = "PLATFORM_OWNER";
}

public static class AdsAlertCodes
{
    public const string SpendDiscrepancy = "SPEND_DISCREPANCY";
    public const string PauseNotSent = "PAUSE_NOT_SENT";
    public const string JournalNotSubmitted = "JOURNAL_NOT_SUBMITTED";
    public const string ProviderRejection = "PROVIDER_REJECTION";
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";
}

/// <summary>An alert names a rule code and a campaign, never a token, a targeting detail or a payment detail.</summary>
public sealed record AdsAlert(
    Guid TenantId,
    Guid RelationshipId,
    string Audience,
    string Code,
    Guid? CampaignId
);

public interface IAdsAlerts
{
    Task AlertAsync(AdsAlert alert, CancellationToken ct);
}

public sealed class UnconfiguredAdsAlerts : IAdsAlerts
{
    public Task AlertAsync(AdsAlert alert, CancellationToken ct) => Task.CompletedTask;
}

/// <summary>Submits <c>SPEND_HALT_RECORDED</c> to the Constitutional Engine as evidence, with the delay between the pause and the submission.</summary>
public interface ISpendHaltEvidence
{
    Task SubmitAsync(SafeDirectionRow row, TimeSpan delay, CancellationToken ct);
}

public sealed class UnavailableSpendHaltEvidence : ISpendHaltEvidence
{
    public Task SubmitAsync(SafeDirectionRow row, TimeSpan delay, CancellationToken ct) =>
        Task.FromException(new InvalidOperationException("ce_unavailable"));
}

/// <summary>Whether the Constitutional Engine answers now. Only a "no" opens the safe-direction path, and only when the Founder accepted it.</summary>
public interface ICeAvailability
{
    Task<bool> IsAvailableAsync(CancellationToken ct);
}

public sealed class UnavailableCe : ICeAvailability
{
    public Task<bool> IsAvailableAsync(CancellationToken ct) => Task.FromResult(false);
}

/// <summary>Cancels the queued sends of a relationship locally, with no provider call; returns how many were cancelled.</summary>
public interface IQueuedSendCanceller
{
    Task<int> CancelAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

public sealed class NoQueuedSends : IQueuedSendCanceller
{
    public Task<int> CancelAsync(Guid tenantId, Guid relationshipId, CancellationToken ct) =>
        Task.FromResult(0);
}

public sealed class UnconfiguredAdAccountBindingReader : IAdAccountBindingReader
{
    public Task<AdAccountBinding?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult<AdAccountBinding?>(null);
}

public sealed class UnconfiguredAdAccountEntitlements : IAdAccountEntitlements
{
    public Task<long?> SpendCapMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult<long?>(null);
}

public sealed class UnconfiguredBoostApprovalReader : IBoostApprovalReader
{
    public Task<BoostApproval?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) => Task.FromResult<BoostApproval?>(null);
}

public sealed class UnconfiguredAdGrantBalance : IAdGrantBalance
{
    public Task<long> RemainingMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset asOf,
        CancellationToken ct
    ) => Task.FromResult(0L);

    public Task<long> DrawMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid drawId,
        long amountMinor,
        string campaignRef,
        Guid? evidenceId,
        DateTimeOffset asOf,
        CancellationToken ct
    ) => Task.FromException<long>(new AdsNotConfiguredException());
}

public sealed class UnconfiguredAdMonthlyCeilingReader : IAdMonthlyCeilingReader
{
    public Task<long?> CeilingMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset asOf,
        CancellationToken ct
    ) => Task.FromResult<long?>(null);
}

public sealed class UnregisteredAdThreadCatalogUnits : IAdThreadCatalogUnits
{
    public Task<bool> IsRegisteredAsync(string unit, CancellationToken ct) =>
        Task.FromResult(false);
}

public sealed class UnconfiguredAdSpendLedgerReader : IAdSpendLedgerReader
{
    public Task<long> RecordedSpendMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    ) => Task.FromException<long>(new AdsNotConfiguredException());
}

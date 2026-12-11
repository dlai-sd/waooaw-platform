// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H7, §5.1, §11 (WC217-R027, WC217-R028, WC217-R029, WC217-R030)
// Implements: architecture/reference/components/dma-executors-pack.md §3.2, §3.4 facts 10, 11, 16 (WC217-R044, WC217-R045)
// Constitutional basis: C-023, C-059, C-063

using Waooaw.BusinessPlatform.Services.Connections;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// The scope groups of the one <c>GOOGLE</c> connector family (pack H H7). Each group is requested alone, through an explicit owner step
/// on Google's own screen, and never silently.
/// </summary>
public static class GoogleScopeGroups
{
    public const string BusinessProfile = "BUSINESS_PROFILE";
    public const string SearchConsole = "SEARCH_CONSOLE";
    public const string Analytics = "ANALYTICS";

    public static readonly IReadOnlyList<string> All = [BusinessProfile, SearchConsole, Analytics];

    // Public OAuth scope names, one per group; they are identifiers, not secrets.
    private static readonly IReadOnlyDictionary<string, string> ScopeOf = new Dictionary<
        string,
        string
    >
    {
        [BusinessProfile] = "https://www.googleapis.com/auth/business.manage",
        [SearchConsole] = "https://www.googleapis.com/auth/webmasters.readonly",
        [Analytics] = "https://www.googleapis.com/auth/analytics.readonly",
    };

    public static bool IsKnown(string? group) => group is not null && ScopeOf.ContainsKey(group);

    public static string ScopeFor(string group) => ScopeOf[group];

    /// <summary>The groups a granted scope list covers; scopes that belong to no group are ignored.</summary>
    public static IReadOnlyList<string> GroupsOf(IEnumerable<string> grantedScopes)
    {
        var granted = grantedScopes.ToHashSet(StringComparer.Ordinal);
        return [.. All.Where(group => granted.Contains(ScopeOf[group]))];
    }
}

/// <summary>Review status of one scope group (executors pack fact 16): testing-mode tokens expire in 7 days and an unverified app is capped.</summary>
public static class GoogleReviewStatuses
{
    public const string NotSubmitted = "NOT_SUBMITTED";
    public const string InReview = "IN_REVIEW";
    public const string Verified = "VERIFIED";
    public const string TestingOnly = "TESTING_ONLY";

    public static readonly IReadOnlyList<string> All =
    [
        NotSubmitted,
        InReview,
        Verified,
        TestingOnly,
    ];

    public static bool IsKnown(string? status) => status is not null && All.Contains(status);
}

/// <summary>Business Profile API access (executors pack fact 1): quota 0 means not approved.</summary>
public static class GoogleApiAccess
{
    public const string Quota0 = "QUOTA_0";
    public const string Approved = "APPROVED";

    public static bool IsKnown(string? value) => value is Quota0 or Approved;
}

/// <summary>Readiness vocabulary of pack H section 6, as the Google executor reads it.</summary>
public static class GoogleReadinessStates
{
    public const string Ready = "READY";
    public const string NeedsConnection = "NEEDS_CONNECTION";
    public const string ScopeUpgradeNeeded = "SCOPE_UPGRADE_NEEDED";
    public const string NeedsRepair = "NEEDS_REPAIR";
}

/// <summary>Codes added by the Google family beyond the shared publication set (executors pack section 3.3).</summary>
public static class GoogleCodes
{
    public const string NeedsConnection = GoogleReadinessStates.NeedsConnection;
    public const string ScopeUpgradeNeeded = GoogleReadinessStates.ScopeUpgradeNeeded;
    public const string NeedsRepair = GoogleReadinessStates.NeedsRepair;
    public const string ScopeConfirmationMissing = "SCOPE_CONFIRMATION_MISSING";
    public const string ActionOptInMissing = "ACTION_OPT_IN_MISSING";
    public const string BeforeValueChanged = "BEFORE_VALUE_CHANGED";
    public const string VersionConflict = "VERSION_CONFLICT";
    public const string NotAccessible = "NOT_ACCESSIBLE";
    public const string ContentRejected = "content_rejected";
    public const string CustodyNotDecided = "CONNECTION_CUSTODY_NOT_DECIDED";
    public const string LateSuccessEvidenceOnly = "LATE_SUCCESS_EVIDENCE_ONLY";
}

/// <summary>The tag every stored piece of Google-derived data carries, and its limit (executors pack fact 9).</summary>
public static class GoogleDerived
{
    public const string Tag = "google_derived";
    public const int RetentionDays = 30;
}

/// <summary>One Google location inside the one connection: an opaque reference and a version that moves when the location changes.</summary>
public sealed record GoogleLocationRef(string Ref, int Version, string ContentDigest);

/// <summary>What a later location sync reports for one location: its reference and a digest of what was read.</summary>
public sealed record GoogleLocationInput(string Ref, string ContentDigest);

/// <summary>
/// What a caller may know about the Google connection (pack H H7). Ids, closed statuses, scope group names and times only: never a key,
/// token or vault path.
/// </summary>
public sealed record GoogleConnectionFacts(
    Guid ConnectionId,
    string Connector,
    string Status,
    string Health,
    string AccountId,
    string AccountName,
    IReadOnlyList<string> ScopeGroups,
    IReadOnlyDictionary<string, string> ReviewStatus,
    string ApiAccess,
    IReadOnlyList<GoogleLocationRef> Locations,
    DateTimeOffset? LastVerifiedAt,
    DateTimeOffset? ExpiresAt
)
{
    public const string ConnectorName = "GOOGLE";
}

/// <summary>
/// The Google family interface over the one custody component (ADR-069 decision 4). No member returns a key, token, vault path or
/// webhook secret (WC217-R043). The token is read only inside the service that calls Google.
/// </summary>
public interface IGoogleProfileConnection
{
    /// <summary>Null when the owner has no Google connection.</summary>
    Task<GoogleConnectionFacts?> GetFactsAsync(Guid tenantId, CancellationToken ct);

    /// <summary>Sets <c>NEEDS_REPAIR</c> after <c>invalid_grant</c> or an expired token; never retried (level 2 case 13).</summary>
    Task MarkNeedsRepairAsync(Guid tenantId, Guid connectionId, CancellationToken ct);
}

/// <summary>The result of readiness for one scope group: a closed state and one plain prompt when a scope is missing.</summary>
public sealed record GoogleReadiness(string State, string? Prompt);

/// <summary>Pure readiness comparison for the Google family (WC217-R044, WC217-R045). It has no side effect, so it can never request a scope.</summary>
public static class GoogleReadinessEvaluator
{
    public const string UpgradePrompt =
        "To do this on your Google Business Profile we need your permission for it. Choose Connect Google and give it on Google's own screen.";

    public static GoogleReadiness Evaluate(GoogleConnectionFacts? facts, string scopeGroup)
    {
        if (facts is null)
            return new GoogleReadiness(GoogleReadinessStates.NeedsConnection, null);
        if (facts.Health == ConnectionHealth.NeedsRepair)
            return new GoogleReadiness(GoogleReadinessStates.NeedsRepair, null);
        if (!facts.ScopeGroups.Contains(scopeGroup, StringComparer.Ordinal))
            return new GoogleReadiness(GoogleReadinessStates.ScopeUpgradeNeeded, UpgradePrompt);
        return new GoogleReadiness(GoogleReadinessStates.Ready, null);
    }
}

// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H6, H7, §14.1 (WC217-R027, WC217-R030)
// Constitutional basis: C-023, C-059, C-063

using System.Text;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// Google family settings. Every behaviour is off by default and an absent or unreadable value means off or the stricter value
/// (<c>Google:CustodyDecided</c> absent means no live token; API access absent means <c>QUOTA_0</c>).
/// </summary>
public sealed record GoogleOptions(
    bool CustodyDecided,
    string? RedirectUri,
    IReadOnlyDictionary<string, string> ReviewStatus,
    string BusinessProfileApiAccess,
    bool PublicationEnabled,
    bool GbpExecutorEnabled,
    int EditsPerMinute,
    TimeSpan ReconcileWindow,
    TimeSpan RateLimitRetryDelay
)
{
    public const string CustodyKey = "Google:CustodyDecided";
    public const string RedirectKey = "Google:RedirectUri";
    public const string ReviewStatusKey = "Google:ReviewStatus";
    public const string ApiAccessKey = "Google:BusinessProfileApiAccess";
    public const string PublicationKey = "Publication:Enabled";
    public const string ExecutorKey = "GbpExecutor:Enabled";
    public const string EditsPerMinuteKey = "GbpExecutor:EditsPerMinute";
    public const string ReconcileMinutesKey = "GbpExecutor:ReconcileWindowMinutes";
    public const string RetryDelaySecondsKey = "GbpExecutor:RateLimitRetryDelaySeconds";

    /// <summary>The provider's own limit is 10 edits a minute per profile (fact 5); pacing always stays below it.</summary>
    public const int ProviderEditLimitPerMinute = 10;

    public const int DefaultEditsPerMinute = 6;
    public const string AuthorizationEndpoint = "https://accounts.google.com/o/oauth2/v2/auth";

    public static GoogleOptions From(IConfiguration configuration)
    {
        var review = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var group in GoogleScopeGroups.All)
        {
            var value = configuration[$"{ReviewStatusKey}:{group}"]?.Trim();
            review[group] = GoogleReviewStatuses.IsKnown(value)
                ? value!
                : GoogleReviewStatuses.NotSubmitted;
        }
        var access = configuration[ApiAccessKey]?.Trim();
        var perMinute = int.TryParse(configuration[EditsPerMinuteKey], out var parsed)
            ? parsed
            : DefaultEditsPerMinute;
        return new GoogleOptions(
            IsTrue(configuration[CustodyKey]),
            configuration[RedirectKey]?.Trim(),
            review,
            GoogleApiAccess.IsKnown(access) ? access! : GoogleApiAccess.Quota0,
            IsTrue(configuration[PublicationKey]),
            IsTrue(configuration[ExecutorKey]),
            Math.Clamp(perMinute, 1, ProviderEditLimitPerMinute - 1),
            TimeSpan.FromMinutes(
                int.TryParse(configuration[ReconcileMinutesKey], out var minutes) && minutes > 0
                    ? minutes
                    : 30
            ),
            TimeSpan.FromSeconds(
                int.TryParse(configuration[RetryDelaySecondsKey], out var seconds) && seconds > 0
                    ? seconds
                    : 30
            )
        );
    }

    /// <summary>The review status of a scope group, or <c>NOT_SUBMITTED</c> when the setting names no valid value.</summary>
    public string ReviewStatusOf(string group) =>
        ReviewStatus.TryGetValue(group, out var status)
            ? status
            : GoogleReviewStatuses.NotSubmitted;

    public Uri? ValidRedirect =>
        Uri.TryCreate(RedirectUri, UriKind.Absolute, out var uri)
        && string.IsNullOrEmpty(uri.UserInfo)
        && string.IsNullOrEmpty(uri.Fragment)
        && (uri.Scheme == Uri.UriSchemeHttps || (uri.Scheme == Uri.UriSchemeHttp && uri.IsLoopback))
            ? uri
            : null;

    /// <summary>
    /// The URL of Google's own allow screen for exactly one scope group. It never carries a token, and a group is asked for only here,
    /// from an explicit owner step.
    /// </summary>
    public Uri AuthorizationUrl(string clientId, string state, string scopeGroup, Uri redirect)
    {
        var query = new StringBuilder();
        void Add(string name, string value)
        {
            if (query.Length > 0)
                query.Append('&');
            query
                .Append(Uri.EscapeDataString(name))
                .Append('=')
                .Append(Uri.EscapeDataString(value));
        }
        Add("client_id", clientId);
        Add("redirect_uri", redirect.ToString());
        Add("response_type", "code");
        Add("scope", GoogleScopeGroups.ScopeFor(scopeGroup));
        Add("access_type", "offline");
        Add("prompt", "consent");
        Add("include_granted_scopes", "true");
        Add("state", state);
        return new Uri($"{AuthorizationEndpoint}?{query}");
    }

    private static bool IsTrue(string? value) =>
        string.Equals(value?.Trim(), "true", StringComparison.OrdinalIgnoreCase);
}

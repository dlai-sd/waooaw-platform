// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md section 6.3 and 6.4; architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.4 (WC220-R008, R009, R019, R052)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services.TrialPlanner;

/// <summary>What the registration page shows and records about reading public pages. The text itself is never sent: the platform keeps only its digest.</summary>
public sealed record TrialPublicNotice(
    string NoticeVersion,
    string TextDigest,
    string Language,
    IReadOnlyList<string>? Scope = null,
    string? WebsiteUrl = null
);

/// <summary>
/// Writes the facts the planner reads when the trial starts: the public-observation notice (append-only, before any read), the end of the trial
/// from billing's own result, and the owner's own public website as a registered reference. A write never fails the trial: it is retried by the
/// planner's own read of the missing fact (which then refuses to observe).
/// </summary>
public sealed partial class TrialPlannerFactWriter(ITrialPlannerStore store)
{
    public const string NoticeKey = "public_observation_notice";
    public const string ExpiryKey = "trial_expires_at";
    public const string RefsKey = "observation_refs";
    public const string WebsitePiece = "site";
    public static readonly IReadOnlyList<string> ScopeValues =
    [
        "OWNER_PUBLIC_PAGES",
        "NEARBY_BUSINESS_PUBLIC_PAGES",
    ];

    [GeneratedRegex(@"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")]
    private static partial Regex VersionPattern();

    [GeneratedRegex(@"^sha256:[0-9a-f]{64}$")]
    private static partial Regex DigestPattern();

    [GeneratedRegex(@"^[a-z]{2,3}(-[A-Z]{2})?$")]
    private static partial Regex LanguagePattern();

    public async Task RecordTrialStartAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset expiresAt,
        TrialPublicNotice? notice,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        await store.PutFactAsync(
            tenantId,
            relationshipId,
            ExpiryKey,
            Json(expiresAt.ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")),
            ct
        );
        if (notice is null)
            return;
        var scope = ScopeOf(notice);
        if (
            scope.Count == 0
            || !VersionPattern().IsMatch(notice.NoticeVersion ?? "")
            || !DigestPattern().IsMatch(notice.TextDigest ?? "")
            || !LanguagePattern().IsMatch(notice.Language ?? "")
        )
            return;
        // The notice is append-only: a notice already recorded is never replaced.
        if (await store.GetFactAsync(tenantId, relationshipId, NoticeKey, ct) is null)
            await store.PutFactAsync(
                tenantId,
                relationshipId,
                NoticeKey,
                Json(
                    new
                    {
                        schemaVersion = "1.0",
                        factKey = NoticeKey,
                        relationshipId,
                        noticeVersion = notice.NoticeVersion,
                        textDigest = notice.TextDigest,
                        language = notice.Language,
                        scope,
                        givenAt = now.ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ"),
                        provenance = "OWNER_BOUND_ASSUMPTION",
                        requirementRef = DeclaredRequirementSet.RefFor(
                            "Public-observation scope and notice"
                        ),
                    }
                ),
                ct
            );
        var website = SafeWebsite(notice.WebsiteUrl);
        if (website is not null)
            await store.PutFactAsync(
                tenantId,
                relationshipId,
                RefsKey,
                Json(new Dictionary<string, string> { [WebsitePiece] = website }),
                ct
            );
    }

    /// <summary>Only an https address with a host, no credentials and no spaces is registered as a reference the planner may read.</summary>
    public static string? SafeWebsite(string? raw)
    {
        var value = raw?.Trim();
        if (string.IsNullOrEmpty(value) || value.Length > 300 || value.Any(char.IsWhiteSpace))
            return null;
        if (!Uri.TryCreate(value, UriKind.Absolute, out var uri))
            return null;
        return
            uri.Scheme == Uri.UriSchemeHttps
            && !string.IsNullOrEmpty(uri.Host)
            && string.IsNullOrEmpty(uri.UserInfo)
            && uri.IsDefaultPort
            ? uri.AbsoluteUri
            : null;
    }

    private static List<string> ScopeOf(TrialPublicNotice notice) =>
        (notice.Scope ?? ScopeValues).Where(item => ScopeValues.Contains(item)).Distinct().ToList();

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);
}

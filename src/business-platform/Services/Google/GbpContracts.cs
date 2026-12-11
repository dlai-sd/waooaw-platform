// Implements: architecture/reference/components/dma-executors-pack.md §3.3, §3.5 (operations, states, read-back) (WC217-R031, WC217-R032, WC217-R035, WC217-R036, WC217-R039)
// Constitutional basis: C-023, C-041, C-059, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Google;

public enum GoogleClientFailure
{
    /// <summary>The token or grant was refused (<c>invalid_grant</c> or expired): the owner must reconnect.</summary>
    InvalidGrant,

    RateLimited,
    ContentRejected,
    NotAccessible,

    /// <summary>The call timed out: whether Google applied it is not known.</summary>
    Timeout,

    Unavailable,

    /// <summary>No live client is wired (the default until the custody decision and the live client).</summary>
    NotConfigured,
}

/// <summary>A Google call failure. The message is fixed text: a provider body is never copied into it.</summary>
public sealed class GoogleClientException(GoogleClientFailure failure)
    : Exception($"Google call failed: {failure}")
{
    public GoogleClientFailure Failure { get; } = failure;
}

/// <summary>
/// The connection and the confirmed location for one call. The live client resolves the token itself, inside custody, from the
/// connection id; no member here or on the client carries one.
/// </summary>
public sealed record GoogleCallContext(Guid TenantId, Guid ConnectionId, string LocationRef);

public sealed record GbpMedia(string Ref, string Digest);

public sealed record GbpPostContent(string Text, IReadOnlyList<GbpMedia> Media);

/// <summary>An opaque correlation and an opaque reference to what Google created or changed.</summary>
public sealed record GbpWriteReceipt(string ProviderCorrelation, string Ref);

/// <summary>A post read back: whether it exists and the digest of its text (computed in the adapter; the text never leaves it).</summary>
public sealed record GbpPostReadback(bool Exists, string? ContentDigest, string? Ref);

/// <summary>
/// A profile field read back: the digest of its value, plus the value itself for display to the owner only. The display value is
/// Google-derived, is never stored and never enters an intent, receipt or event.
/// </summary>
public sealed record GbpFieldReadback(string ValueDigest, string LiveValueForDisplay);

public sealed record GbpReviewReadback(bool Exists, bool HasReply, string? ReplyDigest);

/// <summary>Read operations: they never change Google, and the reconciliation worker may use only these.</summary>
public interface IGoogleBusinessReader
{
    Task<GbpPostReadback> GetPostAsync(
        GoogleCallContext context,
        string postRef,
        CancellationToken ct
    );

    /// <summary>Looks for a recent post at the location whose text digest equals the given one (a timed-out create left no reference).</summary>
    Task<GbpPostReadback> FindPostByContentAsync(
        GoogleCallContext context,
        string contentDigest,
        CancellationToken ct
    );

    Task<GbpFieldReadback> GetProfileFieldAsync(
        GoogleCallContext context,
        string field,
        CancellationToken ct
    );

    Task<GbpReviewReadback> GetReviewAsync(
        GoogleCallContext context,
        string reviewRef,
        CancellationToken ct
    );
}

/// <summary>
/// The Google Business Profile client. Every write is reachable only through <see cref="GbpExecutor"/> (WC217-R031). It has no
/// create-location method, because WAOOAW must not create a listing (executors pack fact 2, WC217-R039). Nothing it takes or returns is a
/// key or token.
/// </summary>
public interface IGoogleBusinessClient : IGoogleBusinessReader
{
    Task<GbpWriteReceipt> CreatePostAsync(
        GoogleCallContext context,
        GbpPostContent content,
        string idempotencyKey,
        CancellationToken ct
    );

    Task<GbpWriteReceipt> UpdateProfileFieldAsync(
        GoogleCallContext context,
        string field,
        JsonElement value,
        string idempotencyKey,
        CancellationToken ct
    );

    Task<GbpWriteReceipt> ReplyToReviewAsync(
        GoogleCallContext context,
        string reviewRef,
        string text,
        string language,
        string idempotencyKey,
        CancellationToken ct
    );
}

/// <summary>Every call refuses until the live client exists and the custody decision is recorded.</summary>
public sealed class UnconfiguredGoogleBusinessClient : IGoogleBusinessClient
{
    private static GoogleClientException Refused() => new(GoogleClientFailure.NotConfigured);

    public Task<GbpPostReadback> GetPostAsync(
        GoogleCallContext context,
        string postRef,
        CancellationToken ct
    ) => throw Refused();

    public Task<GbpPostReadback> FindPostByContentAsync(
        GoogleCallContext context,
        string contentDigest,
        CancellationToken ct
    ) => throw Refused();

    public Task<GbpFieldReadback> GetProfileFieldAsync(
        GoogleCallContext context,
        string field,
        CancellationToken ct
    ) => throw Refused();

    public Task<GbpReviewReadback> GetReviewAsync(
        GoogleCallContext context,
        string reviewRef,
        CancellationToken ct
    ) => throw Refused();

    public Task<GbpWriteReceipt> CreatePostAsync(
        GoogleCallContext context,
        GbpPostContent content,
        string idempotencyKey,
        CancellationToken ct
    ) => throw Refused();

    public Task<GbpWriteReceipt> UpdateProfileFieldAsync(
        GoogleCallContext context,
        string field,
        JsonElement value,
        string idempotencyKey,
        CancellationToken ct
    ) => throw Refused();

    public Task<GbpWriteReceipt> ReplyToReviewAsync(
        GoogleCallContext context,
        string reviewRef,
        string text,
        string language,
        string idempotencyKey,
        CancellationToken ct
    ) => throw Refused();
}

/// <summary>The closed profile field set of <c>gbp.profile.update</c> (hours and services list only).</summary>
public static class GbpProfileFields
{
    public const string Hours = "hours";
    public const string Services = "services";

    public static bool IsAdmitted(string? field) => field is Hours or Services;
}

public static class GbpOperations
{
    public static readonly IReadOnlyList<string> All =
    [
        ExecutorOperations.GbpPostCreate,
        ExecutorOperations.GbpProfileUpdate,
        ExecutorOperations.GbpReviewReply,
    ];

    public static bool IsGbp(string? operation) => operation is not null && All.Contains(operation);
}

/// <summary>The digests the approval artifact and the read-back are compared with. Content is hashed here and nowhere else.</summary>
public static class GbpDigests
{
    public static string Sha256Hex(string value) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));

    /// <summary>The compact JSON text of a value, so the same value always hashes the same.</summary>
    public static string CanonicalJson(JsonElement value) => JsonSerializer.Serialize(value);

    public static string ValueDigest(JsonElement value) => Sha256Hex(CanonicalJson(value));

    public static string ForPost(string text, IEnumerable<string> mediaDigests) =>
        Sha256Hex($"{ExecutorOperations.GbpPostCreate}\n{text}\n{string.Join(',', mediaDigests)}");

    public static string ForProfileUpdate(string field, JsonElement value, string beforeDigest) =>
        Sha256Hex(
            $"{ExecutorOperations.GbpProfileUpdate}\n{field}\n{CanonicalJson(value)}\n{beforeDigest}"
        );

    public static string ForReply(string reviewRef, string language, string text) =>
        Sha256Hex($"{ExecutorOperations.GbpReviewReply}\n{reviewRef}\n{language}\n{text}");
}

/// <summary>The exact approved content of one request, read from <see cref="ExecutorRequest.Rendering"/>.</summary>
public sealed record GbpParsedRequest(
    string Operation,
    string Subject,
    string ComputedArtifactDigest,
    string ExpectedReadbackDigest,
    GbpPostContent? Post,
    string? Field,
    JsonElement? Value,
    string? BeforeDigest,
    string? ReviewRef,
    string? Language,
    string? ReplyText
);

/// <summary>
/// Reads the rendering of a request. Only the closed property set of each operation is accepted; any other property, and any profile
/// field outside hours and services, is <c>INVALID_REQUEST</c>.
/// </summary>
public static partial class GbpRenderingParser
{
    public const int MaximumTextLength = 4096;

    [GeneratedRegex("^[A-Za-z0-9_./:=-]{1,200}$")]
    private static partial Regex RefPattern();

    [GeneratedRegex("^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")]
    private static partial Regex LanguagePattern();

    public static bool IsValidRef(string? value) =>
        value is not null && RefPattern().IsMatch(value);

    public static (GbpParsedRequest? Parsed, string? Code) Parse(ExecutorRequest request)
    {
        if (request.Rendering.ValueKind != JsonValueKind.Object || !IsValidRef(request.TargetRef))
            return (null, PublicationCodes.InvalidRequest);
        var allowed = request.Operation switch
        {
            ExecutorOperations.GbpPostCreate => new[] { "text", "media", "window" },
            ExecutorOperations.GbpProfileUpdate => new[] { "field", "value", "beforeDigest" },
            ExecutorOperations.GbpReviewReply => new[] { "reviewRef", "text", "language" },
            _ => Array.Empty<string>(),
        };
        if (
            allowed.Length == 0
            || request.Rendering.EnumerateObject().Any(p => !allowed.Contains(p.Name))
        )
            return (null, PublicationCodes.InvalidRequest);
        var root = request.Rendering;
        switch (request.Operation)
        {
            case ExecutorOperations.GbpPostCreate:
            {
                var text = Text(root, "text");
                if (text is null)
                    return (null, PublicationCodes.InvalidRequest);
                var media = new List<GbpMedia>();
                if (root.TryGetProperty("media", out var list))
                {
                    if (list.ValueKind != JsonValueKind.Array)
                        return (null, PublicationCodes.InvalidRequest);
                    foreach (var item in list.EnumerateArray())
                    {
                        var isObject = item.ValueKind == JsonValueKind.Object;
                        var mediaRef = isObject ? Text(item, "ref") : null;
                        var digest = isObject ? Text(item, "digest") : null;
                        if (!IsValidRef(mediaRef) || !IsValidRef(digest))
                            return (null, PublicationCodes.InvalidRequest);
                        media.Add(new GbpMedia(mediaRef!, digest!));
                    }
                }
                return (
                    new GbpParsedRequest(
                        request.Operation,
                        string.Empty,
                        GbpDigests.ForPost(text, media.Select(m => m.Digest)),
                        GbpDigests.Sha256Hex(text),
                        new GbpPostContent(text, media),
                        null,
                        null,
                        null,
                        null,
                        null,
                        null
                    ),
                    null
                );
            }
            case ExecutorOperations.GbpProfileUpdate:
            {
                var field = Text(root, "field");
                var before = Text(root, "beforeDigest");
                if (
                    !GbpProfileFields.IsAdmitted(field)
                    || !IsValidRef(before)
                    || !root.TryGetProperty("value", out var value)
                    || value.ValueKind is JsonValueKind.Null or JsonValueKind.Undefined
                )
                    return (null, PublicationCodes.InvalidRequest);
                return (
                    new GbpParsedRequest(
                        request.Operation,
                        field!,
                        GbpDigests.ForProfileUpdate(field!, value, before!),
                        GbpDigests.ValueDigest(value),
                        null,
                        field,
                        value.Clone(),
                        before,
                        null,
                        null,
                        null
                    ),
                    null
                );
            }
            default:
            {
                var reviewRef = Text(root, "reviewRef");
                var text = Text(root, "text");
                var language = Text(root, "language");
                if (
                    !IsValidRef(reviewRef)
                    || text is null
                    || language is null
                    || !LanguagePattern().IsMatch(language)
                )
                    return (null, PublicationCodes.InvalidRequest);
                return (
                    new GbpParsedRequest(
                        request.Operation,
                        reviewRef!,
                        GbpDigests.ForReply(reviewRef!, language, text),
                        GbpDigests.Sha256Hex(text),
                        null,
                        null,
                        null,
                        null,
                        reviewRef,
                        language,
                        text
                    ),
                    null
                );
            }
        }
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
        && value.GetString() is { Length: > 0 } text
        && text.Length <= MaximumTextLength
            ? text
            : null;
}

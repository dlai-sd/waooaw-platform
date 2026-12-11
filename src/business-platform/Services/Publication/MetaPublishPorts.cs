// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §4.3, §5, U4, U5, U6, U12 (WC217-R005, WC217-R013, WC217-R020, WC217-R021, WC217-R022, WC217-R023, WC217-R026)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Publication;

public static class MetaReadinessStates
{
    public const string Ready = "READY";
    public const string NeedsConnection = "NEEDS_CONNECTION";
    public const string NeedsRepair = "NEEDS_REPAIR";
    public const string ScopeMissing = "SCOPE_MISSING";
}

/// <summary>Whether the connected Instagram account can publish now. Read from the connection facts; no provider is called.</summary>
public sealed record MetaPublishReadiness(string State, Guid? ConnectionId);

public sealed record MetaContainerSpec(
    string MediaKind,
    string MediaUrl,
    string Caption,
    bool IsAiGenerated
);

public static class MetaContainerStatusCodes
{
    public const string InProgress = "IN_PROGRESS";
    public const string Finished = "FINISHED";
    public const string Error = "ERROR";
    public const string Expired = "EXPIRED";
    public const string Published = "PUBLISHED";
}

public sealed record MetaContainerStatus(string Code, int? Subcode);

public sealed record MetaPublishedMedia(
    string MediaId,
    string? Permalink,
    DateTimeOffset? PublishedAt,
    string? ConfigIssue
);

public enum MetaPublishFailure
{
    CredentialExpired,
    ScopeInsufficient,
    AccountUnsupported,
    ContentRejected,
    RateLimited,
    Unavailable,
    NotConfigured,
    NotAuthorized,
}

/// <summary>A refusal from the Meta family. The message is fixed text; a provider body is never copied into it.</summary>
public sealed class MetaPublishException(MetaPublishFailure failure, string? ownerMessage = null)
    : Exception($"Meta publication failed: {failure}")
{
    public MetaPublishFailure Failure { get; } = failure;

    public string? OwnerMessage { get; } = ownerMessage;
}

/// <summary>
/// The narrow family interface for <c>META_PUBLISH</c> over one custody component (U12). It takes ids and returns ids, states and times,
/// never a key, a token, a vault path or a webhook secret. Every provider call takes the <see cref="ExecutorClearance"/> of the
/// Constitutional Engine step and refuses without one (WC217-R023). The connection that custody holds stays behind it.
/// </summary>
public interface IMetaPublishConnection
{
    Task<MetaPublishReadiness> GetReadinessAsync(
        Guid tenantId,
        string accountId,
        CancellationToken ct
    );

    Task<string> CreateContainerAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        MetaContainerSpec spec,
        CancellationToken ct
    );

    Task<MetaContainerStatus> GetContainerStatusAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string containerId,
        CancellationToken ct
    );

    Task<string> PublishContainerAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string containerId,
        CancellationToken ct
    );

    Task<MetaPublishedMedia> ReadMediaAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string mediaId,
        CancellationToken ct
    );
}

/// <summary>One approved asset of a rendering, as the rendering states it.</summary>
public sealed record RenderingAsset(
    string Ref,
    string Digest,
    string ContentType,
    long Bytes,
    int? Width,
    int? Height,
    double? Seconds
);

/// <summary>The rendering of an Instagram post as <see cref="ExecutorRequest.Rendering"/> carries it. The artifact digest covers all of it.</summary>
public sealed record InstagramRendering(
    string Caption,
    string MediaKind,
    IReadOnlyList<RenderingAsset> Assets,
    bool IsAiGenerated,
    string PlatformId,
    string? SlotDate
)
{
    public const string Image = "IMAGE";
    public const string Reel = "REEL";

    public static InstagramRendering? Read(JsonElement rendering)
    {
        if (rendering.ValueKind != JsonValueKind.Object)
            return null;
        var kind = Text(rendering, "mediaKind") ?? Image;
        var assets = new List<RenderingAsset>();
        if (
            rendering.TryGetProperty("assets", out var list)
            && list.ValueKind == JsonValueKind.Array
        )
            foreach (var asset in list.EnumerateArray())
            {
                if (asset.ValueKind != JsonValueKind.Object)
                    continue;
                assets.Add(
                    new RenderingAsset(
                        Text(asset, "ref") ?? string.Empty,
                        Text(asset, "digest") ?? string.Empty,
                        Text(asset, "contentType") ?? string.Empty,
                        Long(asset, "bytes") ?? 0,
                        (int?)Long(asset, "width"),
                        (int?)Long(asset, "height"),
                        Double(asset, "seconds")
                    )
                );
            }
        return new InstagramRendering(
            Text(rendering, "caption") ?? string.Empty,
            kind,
            assets,
            rendering.TryGetProperty("isAiGenerated", out var ai)
                && ai.ValueKind == JsonValueKind.True,
            Text(rendering, "platformId") ?? string.Empty,
            Text(rendering, "slotDate")
        );
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static long? Long(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Number
        && value.TryGetInt64(out var number)
            ? number
            : null;

    private static double? Double(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Number
        && value.TryGetDouble(out var number)
            ? number
            : null;
}

/// <summary>
/// The capability rule set (U4): limits are data with the date they were read and an expiry, never constants in a check. An expired set
/// raises <c>CAPABILITY_STALE</c> instead of letting a stale limit decide (WC217-R020).
/// </summary>
public sealed record CapabilityRuleSet(
    DateOnly FetchedOn,
    DateOnly ExpiresOn,
    IReadOnlyList<string> ImageContentTypes,
    long MaxImageBytes,
    double MinAspect,
    double MaxAspect,
    int MinPixels,
    int MaxPixels,
    double MinReelSeconds,
    double MaxReelSeconds,
    long MaxReelBytes,
    int MaxCaptionCharacters,
    int MaxHashtags,
    int MaxMentions,
    int PostsPer24Hours,
    int ContainersPer24Hours
)
{
    /// <summary>The values of the IT Expert facts record read on 2026-12-10 (U4). Meta's own pages disagree on the daily post limit; the lower one is used.</summary>
    public static CapabilityRuleSet Seed { get; } =
        new(
            new DateOnly(2026, 12, 10),
            new DateOnly(2027, 3, 10),
            ["image/jpeg"],
            8 * 1024 * 1024,
            0.8,
            1.91,
            320,
            1440,
            3,
            900,
            300L * 1024 * 1024,
            2200,
            30,
            20,
            50,
            400
        );

    public bool IsExpired(DateTimeOffset now) => DateOnly.FromDateTime(now.UtcDateTime) > ExpiresOn;
}

public interface ICapabilityRuleSource
{
    CapabilityRuleSet Current { get; }
}

public sealed class SeedCapabilityRuleSource : ICapabilityRuleSource
{
    public CapabilityRuleSet Current => CapabilityRuleSet.Seed;
}

/// <summary>Validates one rendering against the rule set before any provider call (pack G section 4.3 step 1).</summary>
public static partial class InstagramRenderingValidator
{
    [GeneratedRegex(@"#\w+")]
    private static partial Regex Hashtag();

    [GeneratedRegex(@"(?<![\w.])@\w+")]
    private static partial Regex Mention();

    public static string? Validate(
        InstagramRendering? rendering,
        CapabilityRuleSet rules,
        DateTimeOffset now
    )
    {
        if (rules.IsExpired(now))
            return PublicationCodes.CapabilityStale;
        if (rendering is null || rendering.Assets.Count != 1)
            return PublicationCodes.InvalidRequest;
        var asset = rendering.Assets[0];
        if (
            asset.Ref.Length == 0
            || asset.Digest.Length != 64
            || rendering.Caption.Length > rules.MaxCaptionCharacters
            || Hashtag().Matches(rendering.Caption).Count > rules.MaxHashtags
            || Mention().Matches(rendering.Caption).Count > rules.MaxMentions
        )
            return PublicationCodes.InvalidRequest;
        if (rendering.MediaKind == InstagramRendering.Image)
        {
            if (
                !rules.ImageContentTypes.Contains(asset.ContentType, StringComparer.Ordinal)
                || asset.Bytes < 1
                || asset.Bytes > rules.MaxImageBytes
                || asset.Width is not { } width
                || asset.Height is not { } height
                || width < rules.MinPixels
                || width > rules.MaxPixels
                || height < 1
            )
                return PublicationCodes.InvalidRequest;
            var aspect = (double)width / height;
            return aspect < rules.MinAspect || aspect > rules.MaxAspect
                ? PublicationCodes.InvalidRequest
                : null;
        }
        if (rendering.MediaKind == InstagramRendering.Reel)
            return
                asset.Seconds is { } seconds
                && seconds >= rules.MinReelSeconds
                && seconds <= rules.MaxReelSeconds
                && asset.Bytes >= 1
                && asset.Bytes <= rules.MaxReelBytes
                ? null
                : PublicationCodes.InvalidRequest;
        return PublicationCodes.InvalidRequest;
    }
}

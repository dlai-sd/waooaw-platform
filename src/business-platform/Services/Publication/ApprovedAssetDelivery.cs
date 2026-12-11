// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §5 (WC218-R032)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>One stored approved asset: its bytes and the type the asset store holds for it.</summary>
public sealed record StoredAsset(byte[] Content, string ContentType);

public static class ApprovedAssetLimits
{
    /// <summary>The delivery path holds an asset in memory to prove its digest, so a larger asset is refused (pictures are 8 MB at most).</summary>
    public const int MaxBytes = 16 * 1024 * 1024;
}

public static partial class AssetRefs
{
    [GeneratedRegex(@"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")]
    private static partial Regex Safe();

    /// <summary>A reference names one object under the tenant and relationship; it can never name another path.</summary>
    public static bool IsSafe(string? assetRef) => assetRef is not null && Safe().IsMatch(assetRef);
}

/// <summary>
/// The private asset store read by reference, key <c>/{tenant}/{relationship}/{ref}</c> (pack E section 7). Only the Business Platform
/// reads it for delivery; it returns nothing for another tenant's key, an unsafe reference, an absent asset or one over the limit.
/// </summary>
public interface IApprovedAssetBlobStore
{
    Task<StoredAsset?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string assetRef,
        CancellationToken ct
    );
}

/// <summary>Until an asset store address is configured no asset is known, so no delivery URL is issued.</summary>
public sealed class UnconfiguredApprovedAssetBlobStore : IApprovedAssetBlobStore
{
    public Task<StoredAsset?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string assetRef,
        CancellationToken ct
    ) => Task.FromResult<StoredAsset?>(null);
}

/// <summary>
/// The approved-asset source of the delivery URL service, read from the asset store: the digest is computed from the stored bytes, so a
/// swapped object can never match the digest the owner approved. Any failure reads as "no such asset" and no URL is issued.
/// </summary>
public sealed class StoreBackedApprovedAssetSource(
    IApprovedAssetBlobStore store,
    ILogger<StoreBackedApprovedAssetSource>? logger = null
) : IApprovedAssetSource
{
    public async Task<ApprovedAssetFacts?> DescribeAsync(
        Guid tenantId,
        Guid relationshipId,
        string assetRef,
        CancellationToken ct
    )
    {
        if (!AssetRefs.IsSafe(assetRef))
            return null;
        try
        {
            var stored = await store.ReadAsync(tenantId, relationshipId, assetRef, ct);
            return stored is null
                ? null
                : new ApprovedAssetFacts(
                    DigestOf(stored.Content),
                    stored.ContentType,
                    stored.Content.LongLength
                );
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("asset_store_unreadable reason={Reason}", exception.GetType().Name);
            return null;
        }
    }

    public static string DigestOf(byte[] content) =>
        Convert.ToHexStringLower(SHA256.HashData(content));
}

/// <summary>The bytes the delivery route returns, with the digest that was proven for them.</summary>
public sealed record ServedAsset(byte[] Content, string ContentType, string Digest);

/// <summary>
/// What the public delivery route does for a token: a live token names one approved asset of one relationship; the stored bytes must
/// still match the approved digest, or nothing is served. The token is never logged, only the digest.
/// </summary>
public sealed class ApprovedAssetDelivery(
    IMediaDeliveryUrlService urls,
    IApprovedAssetBlobStore store,
    ILogger<ApprovedAssetDelivery>? logger = null
)
{
    public const int MinTokenLength = 32;
    public const int MaxTokenLength = 64;

    public async Task<ServedAsset?> ServeAsync(string? token, CancellationToken ct)
    {
        if (!IsPlausible(token) || await urls.ResolveAsync(token!, ct) is not { } resolved)
            return null;
        StoredAsset? stored;
        try
        {
            stored = await store.ReadAsync(
                resolved.TenantId,
                resolved.RelationshipId,
                resolved.AssetRef,
                ct
            );
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning(
                "media_serve_unreadable digest={AssetDigest} reason={Reason}",
                resolved.Digest,
                exception.GetType().Name
            );
            return null;
        }
        if (
            stored is null
            || !string.Equals(
                StoreBackedApprovedAssetSource.DigestOf(stored.Content),
                resolved.Digest,
                StringComparison.Ordinal
            )
        )
        {
            logger?.LogWarning("media_serve_refused digest={AssetDigest}", resolved.Digest);
            return null;
        }
        logger?.LogInformation("media_served digest={AssetDigest}", resolved.Digest);
        return new ServedAsset(stored.Content, stored.ContentType, resolved.Digest);
    }

    private static bool IsPlausible(string? token) =>
        token is { Length: >= MinTokenLength and <= MaxTokenLength }
        && token.All(character => char.IsAsciiLetterOrDigit(character) || character is '-' or '_');
}

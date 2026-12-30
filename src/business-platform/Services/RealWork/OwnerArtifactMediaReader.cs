// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09/S10 (M04-A04-01, M04-A04-02, BP04-10-a, ADD-13)
// Constitutional basis: C-023, C-059, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>An owner-readable picture: bytes proven against the digest the artifact names, with a type the browser may render.</summary>
public sealed record OwnerMediaRead(byte[] Content, string ContentType, string Digest);

/// <summary>
/// The owner-facing read of one picture an artifact names. It adds no storage and no URL: the caller has already proven membership and tenant
/// scope; this reads only an asset the stored artifact itself lists, from the existing private store under the caller's tenant and relationship,
/// and serves it only when the stored bytes still hash to the digest the artifact names. Anything else is "not found".
/// </summary>
public sealed class OwnerArtifactMediaReader(
    RealWorkArtifactService artifacts,
    IApprovedAssetBlobStore store,
    ILogger<OwnerArtifactMediaReader>? logger = null
)
{
    private static readonly HashSet<string> Renderable = new(StringComparer.Ordinal)
    {
        "image/png",
        "image/jpeg",
        "image/webp",
        "image/gif",
    };

    public async Task<OwnerMediaRead?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string assetId,
        CancellationToken ct
    )
    {
        if (!AssetRefs.IsSafe(assetId))
            return null;
        var artifact = artifacts.Get(tenantId, relationshipId, artifactId);
        if (artifact is null || NamedDigest(artifact.Content, assetId) is not { } digest)
            return null;
        try
        {
            var stored = await store.ReadAsync(tenantId, relationshipId, digest, ct);
            if (
                stored is null
                || !Renderable.Contains(stored.ContentType)
                || !string.Equals(
                    StoreBackedApprovedAssetSource.DigestOf(stored.Content),
                    digest,
                    StringComparison.Ordinal
                )
            )
            {
                logger?.LogWarning("owner_media_refused digest={AssetDigest}", digest);
                return null;
            }
            return new OwnerMediaRead(stored.Content, stored.ContentType, digest);
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("owner_media_unreadable reason={Reason}", exception.GetType().Name);
            return null;
        }
    }

    /// <summary>The digest the artifact binds to this asset id, or null when the artifact does not list it (or names no usable digest).</summary>
    public static string? NamedDigest(JsonElement content, string assetId)
    {
        if (
            content.ValueKind != JsonValueKind.Object
            || !content.TryGetProperty("media", out var media)
            || media.ValueKind != JsonValueKind.Array
        )
            return null;
        foreach (var entry in media.EnumerateArray())
        {
            if (entry.ValueKind != JsonValueKind.Object)
                continue;
            var id = Text(entry, "assetId") ?? Text(entry, "assetRef");
            if (!string.Equals(id, assetId, StringComparison.Ordinal))
                continue;
            var digest =
                Text(entry, "digest") ?? Text(entry, "assetDigest") ?? (IsDigest(id) ? id : null);
            return IsDigest(digest) ? digest : null;
        }
        return null;
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static bool IsDigest(string? value) =>
        value is { Length: 64 } && value.All(c => c is >= '0' and <= '9' or >= 'a' and <= 'f');
}

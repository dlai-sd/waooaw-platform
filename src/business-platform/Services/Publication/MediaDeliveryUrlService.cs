// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §5, U3 (WC217-R010)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>What the asset store says an approved asset is: its exact digest, type and size.</summary>
public sealed record ApprovedAssetFacts(string Digest, string ContentType, long Bytes);

/// <summary>The asset store of the approved rendering. It holds no provider credential and is read by reference only.</summary>
public interface IApprovedAssetSource
{
    Task<ApprovedAssetFacts?> DescribeAsync(
        Guid tenantId,
        Guid relationshipId,
        string assetRef,
        CancellationToken ct
    );
}

/// <summary>Until pictures arrive (WC-218) no asset is known, so no delivery URL is issued.</summary>
public sealed class UnconfiguredApprovedAssetSource : IApprovedAssetSource
{
    public Task<ApprovedAssetFacts?> DescribeAsync(
        Guid tenantId,
        Guid relationshipId,
        string assetRef,
        CancellationToken ct
    ) => Task.FromResult<ApprovedAssetFacts?>(null);
}

/// <summary>Configuration key <c>Publication:MediaBaseUrl</c>: the HTTPS host the provider fetches from. Absent means no URL is issued.</summary>
public sealed record MediaDeliveryOptions(string? BaseUrl)
{
    public const string BaseUrlKey = "Publication:MediaBaseUrl";

    public static MediaDeliveryOptions From(IConfiguration configuration) =>
        new(configuration[BaseUrlKey]?.Trim());

    public Uri? BaseUri =>
        Uri.TryCreate(BaseUrl, UriKind.Absolute, out var uri)
        && uri.Scheme == Uri.UriSchemeHttps
        && string.IsNullOrEmpty(uri.UserInfo)
        && string.IsNullOrEmpty(uri.Query)
        && string.IsNullOrEmpty(uri.Fragment)
            ? uri
            : null;
}

public sealed class MediaDeliveryRefusedException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public sealed record IssuedMediaUrl(string Url, DateTimeOffset ExpiresAt, string AssetDigest)
{
    // The URL is the only thing that lets a stranger fetch the asset, so it never prints itself.
    public override string ToString() => $"IssuedMediaUrl {{ AssetDigest = {AssetDigest} }}";
}

/// <summary>What the delivery route serves for a live token: the approved asset reference and its digest.</summary>
public sealed record ResolvedMediaAsset(
    Guid TenantId,
    Guid RelationshipId,
    string AssetRef,
    string Digest
);

public interface IMediaDeliveryUrlService
{
    Task<IssuedMediaUrl> IssueAsync(
        ExecutorRequest request,
        RenderingAsset asset,
        CancellationToken ct
    );

    ResolvedMediaAsset? Resolve(string token);

    /// <summary>Revokes every URL of one intent: the container is <c>FINISHED</c>, <c>PUBLISHED</c> or failed.</summary>
    void Settle(Guid tenantId, string idempotencyKey);

    /// <summary>The same as <see cref="Resolve"/> for a store that is read asynchronously; callers on the request path use this one.</summary>
    Task<ResolvedMediaAsset?> ResolveAsync(string token, CancellationToken ct) =>
        Task.FromResult(Resolve(token));

    /// <summary>The same as <see cref="Settle"/> for a store that is written asynchronously.</summary>
    Task SettleAsync(Guid tenantId, string idempotencyKey, CancellationToken ct)
    {
        Settle(tenantId, idempotencyKey);
        return Task.CompletedTask;
    }
}

/// <summary>
/// The small service beside the asset store that turns one approved asset into a time-limited public HTTPS URL for the provider to fetch
/// (pack G section 5). It issues only for a digest of the approved rendering whose stored type and size match, from container creation
/// until it is settled and never past the container's own 24-hour life; the URL is multi-fetch (Meta states no fetch count) and revoked
/// on settle; the path is random and names no customer; it is logged by digest only and holds no provider credential. The URLs live in a
/// <see cref="IMediaUrlGrantStore"/> (a database in production), so any instance can serve a URL another one issued and a restart loses none.
/// </summary>
public sealed class MediaDeliveryUrlService(
    IApprovedAssetSource assets,
    MediaDeliveryOptions options,
    TimeProvider clock,
    PublicationTiming? timing = null,
    ILogger<MediaDeliveryUrlService>? logger = null,
    IMediaUrlGrantStore? grants = null
) : IMediaDeliveryUrlService
{
    private readonly IMediaUrlGrantStore _grants = grants ?? new InMemoryMediaUrlGrantStore();

    public async Task<IssuedMediaUrl> IssueAsync(
        ExecutorRequest request,
        RenderingAsset asset,
        CancellationToken ct
    )
    {
        var baseUri =
            options.BaseUri
            ?? throw new MediaDeliveryRefusedException(PublicationCodes.NotConfigured);
        var rendering = InstagramRendering.Read(request.Rendering);
        if (
            rendering is null
            || !rendering.Assets.Any(approved =>
                string.Equals(approved.Digest, asset.Digest, StringComparison.Ordinal)
                && string.Equals(approved.Ref, asset.Ref, StringComparison.Ordinal)
            )
        )
            throw new MediaDeliveryRefusedException(PublicationCodes.DigestMismatch);
        var facts = await assets.DescribeAsync(
            request.TenantId,
            request.RelationshipId,
            asset.Ref,
            ct
        );
        if (
            facts is null
            || !string.Equals(facts.Digest, asset.Digest, StringComparison.Ordinal)
            || !string.Equals(facts.ContentType, asset.ContentType, StringComparison.Ordinal)
            || facts.Bytes != asset.Bytes
        )
            throw new MediaDeliveryRefusedException(PublicationCodes.DigestMismatch);

        var now = clock.GetUtcNow();
        var expires = now + (timing ?? PublicationTiming.Default).ContainerLife;
        var token = Convert
            .ToBase64String(RandomNumberGenerator.GetBytes(32))
            .TrimEnd('=')
            .Replace('+', '-')
            .Replace('/', '_');
        await _grants.AddAsync(
            new MediaUrlGrant(
                Hash(token),
                request.TenantId,
                request.RelationshipId,
                request.IdempotencyKey,
                asset.Ref,
                asset.Digest,
                expires
            ),
            ct
        );
        await PurgeAsync(now, ct);
        logger?.LogInformation(
            "media_url_issued digest={AssetDigest} expiresAt={ExpiresAt:O}",
            asset.Digest,
            expires
        );
        return new IssuedMediaUrl(
            $"{baseUri.ToString().TrimEnd('/')}/{token}",
            expires,
            asset.Digest
        );
    }

    // The synchronous members serve callers that cannot await; the request path uses the asynchronous ones below.
    public ResolvedMediaAsset? Resolve(string token) =>
        ResolveAsync(token, CancellationToken.None).GetAwaiter().GetResult();

    public void Settle(Guid tenantId, string idempotencyKey) =>
        SettleAsync(tenantId, idempotencyKey, CancellationToken.None).GetAwaiter().GetResult();

    /// <summary>A URL the store cannot read is not served: any failure reads as "no such URL".</summary>
    public async Task<ResolvedMediaAsset?> ResolveAsync(string token, CancellationToken ct)
    {
        if (string.IsNullOrEmpty(token))
            return null;
        MediaUrlGrant? grant;
        try
        {
            grant = await _grants.FindAsync(Hash(token), ct);
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("media_url_unreadable reason={Reason}", exception.GetType().Name);
            return null;
        }
        if (grant is null || grant.Revoked || clock.GetUtcNow() >= grant.ExpiresAt)
            return null;
        return new ResolvedMediaAsset(
            grant.TenantId,
            grant.RelationshipId,
            grant.AssetRef,
            grant.Digest
        );
    }

    /// <summary>A revoke that cannot be written is logged and not thrown: the URL still dies at its expiry and serves only bytes that match the approved digest.</summary>
    public async Task SettleAsync(Guid tenantId, string idempotencyKey, CancellationToken ct)
    {
        try
        {
            var revoked = await _grants.RevokeAsync(
                tenantId,
                idempotencyKey,
                clock.GetUtcNow(),
                ct
            );
            foreach (var digest in revoked)
                logger?.LogInformation("media_url_revoked digest={AssetDigest}", digest);
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("media_url_revoke_failed reason={Reason}", exception.GetType().Name);
        }
    }

    private async Task PurgeAsync(DateTimeOffset now, CancellationToken ct)
    {
        try
        {
            await _grants.PurgeAsync(now, ct);
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("media_url_purge_failed reason={Reason}", exception.GetType().Name);
        }
    }

    private static string Hash(string token) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(token)));
}

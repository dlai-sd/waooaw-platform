// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §5; dma-group-e-media-build-pack.md §7 (WC218-R032)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>Configuration key <c>Publication:AssetStoreUrl</c>: the HTTPS address of the private asset container. Absent means no asset is known.</summary>
public sealed record AssetStoreOptions(string? ContainerUrl)
{
    public const string ContainerUrlKey = "Publication:AssetStoreUrl";

    public static AssetStoreOptions From(IConfiguration configuration) =>
        new(configuration[ContainerUrlKey]?.Trim());

    public Uri? ContainerUri =>
        Uri.TryCreate(ContainerUrl, UriKind.Absolute, out var uri)
        && uri.Scheme == Uri.UriSchemeHttps
        && string.IsNullOrEmpty(uri.UserInfo)
        && string.IsNullOrEmpty(uri.Query)
        && string.IsNullOrEmpty(uri.Fragment)
            ? uri
            : null;
}

/// <summary>
/// The identity token the asset store accepts. No shared key and no SAS exist for the store; this is the only access. It is internal to
/// the asset store reader so it is never a connection or family interface that could hand a credential to a caller.
/// </summary>
internal interface IStorageTokenSource
{
    Task<string?> GetTokenAsync(CancellationToken ct);
}

/// <summary>The workload's managed identity token for storage, cached until shortly before it ends. A failed read is "no token".</summary>
internal sealed class ManagedIdentityStorageTokenSource(
    IConfiguration configuration,
    HttpClient client,
    TimeProvider clock
) : IStorageTokenSource
{
    private const string Resource = "https://storage.azure.com";
    private static readonly TimeSpan Margin = TimeSpan.FromMinutes(5);
    private static readonly TimeSpan Fallback = TimeSpan.FromMinutes(10);
    private readonly SemaphoreSlim _gate = new(1, 1);
    private string? _token;
    private DateTimeOffset _validUntil;

    public async Task<string?> GetTokenAsync(CancellationToken ct)
    {
        if (_token is not null && clock.GetUtcNow() < _validUntil)
            return _token;
        await _gate.WaitAsync(ct);
        try
        {
            if (_token is not null && clock.GetUtcNow() < _validUntil)
                return _token;
            return await FetchAsync(ct);
        }
        finally
        {
            _gate.Release();
        }
    }

    private async Task<string?> FetchAsync(CancellationToken ct)
    {
        var header = configuration["IDENTITY_HEADER"];
        if (
            !Uri.TryCreate(configuration["IDENTITY_ENDPOINT"], UriKind.Absolute, out var endpoint)
            || endpoint.Scheme != Uri.UriSchemeHttp
            || !endpoint.IsLoopback
            || !string.IsNullOrEmpty(endpoint.UserInfo)
            || !string.IsNullOrEmpty(endpoint.Query)
            || !string.IsNullOrEmpty(endpoint.Fragment)
            || string.IsNullOrWhiteSpace(header)
        )
            return null;
        var query = $"?api-version=2019-08-01&resource={Uri.EscapeDataString(Resource)}";
        if (configuration["WAOOAW_WID_MANAGED_IDENTITY_CLIENT_ID"]?.Trim() is { Length: > 0 } id)
            query += $"&client_id={Uri.EscapeDataString(id)}";
        using var request = new HttpRequestMessage(HttpMethod.Get, $"{endpoint}{query}");
        request.Headers.Add("X-IDENTITY-HEADER", header);
        using var response = await client.SendAsync(request, ct);
        if (!response.IsSuccessStatusCode)
            return null;
        using var document = await JsonDocument.ParseAsync(
            await response.Content.ReadAsStreamAsync(ct),
            cancellationToken: ct
        );
        var root = document.RootElement;
        if (
            root.ValueKind != JsonValueKind.Object
            || !root.TryGetProperty("access_token", out var token)
            || token.ValueKind != JsonValueKind.String
            || string.IsNullOrWhiteSpace(token.GetString())
            || !root.TryGetProperty("resource", out var resource)
            || resource.ValueKind != JsonValueKind.String
            || resource.GetString()?.TrimEnd('/') != Resource
        )
            return null;
        _token = token.GetString();
        _validUntil = clock.GetUtcNow() + Fallback;
        if (
            root.TryGetProperty("expires_on", out var expires)
            && long.TryParse(
                expires.ValueKind == JsonValueKind.String
                    ? expires.GetString()
                    : expires.GetRawText(),
                NumberStyles.None,
                CultureInfo.InvariantCulture,
                out var epoch
            )
        )
            _validUntil = DateTimeOffset.FromUnixTimeSeconds(epoch) - Margin;
        return _token;
    }
}

/// <summary>
/// Reads one approved asset from the private blob container over HTTPS with the workload's identity token. The key is
/// <c>{tenant}/{relationship}/{ref}</c>, so one tenant can never name another's object; an unsafe reference, a missing object, an object
/// over <see cref="ApprovedAssetLimits.MaxBytes"/> or no token all read as "no such asset".
/// </summary>
internal sealed class HttpApprovedAssetBlobStore(
    HttpClient client,
    Uri container,
    IStorageTokenSource tokens
) : IApprovedAssetBlobStore
{
    private const string ServiceVersion = "2023-11-03";

    public async Task<StoredAsset?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string assetRef,
        CancellationToken ct
    )
    {
        if (!AssetRefs.IsSafe(assetRef) || await tokens.GetTokenAsync(ct) is not { } token)
            return null;
        var address = new Uri(
            $"{container.ToString().TrimEnd('/')}/{tenantId:D}/{relationshipId:D}/{assetRef}"
        );
        using var request = new HttpRequestMessage(HttpMethod.Get, address);
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        request.Headers.Add("x-ms-version", ServiceVersion);
        using var response = await client.SendAsync(
            request,
            HttpCompletionOption.ResponseHeadersRead,
            ct
        );
        if (response.StatusCode == HttpStatusCode.NotFound || !response.IsSuccessStatusCode)
            return null;
        if (response.Content.Headers.ContentLength > ApprovedAssetLimits.MaxBytes)
            return null;
        await using var stream = await response.Content.ReadAsStreamAsync(ct);
        using var buffer = new MemoryStream();
        var chunk = new byte[8192];
        int read;
        while ((read = await stream.ReadAsync(chunk, ct)) > 0)
        {
            buffer.Write(chunk, 0, read);
            if (buffer.Length > ApprovedAssetLimits.MaxBytes)
                return null;
        }
        var type = response.Content.Headers.ContentType?.MediaType?.ToLowerInvariant();
        return string.IsNullOrEmpty(type) ? null : new StoredAsset(buffer.ToArray(), type);
    }
}

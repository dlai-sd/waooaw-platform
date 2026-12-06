// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-023, C-049, C-059, C-063
// The models a provider says it offers right now, read with the provider's saved key so the Founder picks from the live list.
// The list carries model ids and names only: no key, no provider body and no price (the lists do not publish prices).

using System.Net;
using System.Net.Sockets;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed record ProviderModelEntry(string Id, string? DisplayName);

public sealed record ProviderModelList(
    string ProviderName,
    IReadOnlyList<ProviderModelEntry> Models
);

public interface IProviderModelLister
{
    Task<ProviderModelList> ListAsync(Guid providerId, CancellationToken ct);
}

/// <summary>One HTTPS GET of a provider's model list. The address must be public and is pinned; redirects are never followed.</summary>
public interface IProviderModelFetcher
{
    Task<string> GetBodyAsync(
        ProviderTestTarget target,
        Uri uri,
        string credential,
        CancellationToken ct
    );
}

public sealed class ProviderModelFetcher : IProviderModelFetcher
{
    private const int MaximumBytes = 1_048_576;
    private static readonly TimeSpan Timeout = TimeSpan.FromSeconds(10);

    public async Task<string> GetBodyAsync(
        ProviderTestTarget target,
        Uri uri,
        string credential,
        CancellationToken ct
    )
    {
        if (
            uri.Scheme != Uri.UriSchemeHttps
            || uri.Port != 443
            || !string.IsNullOrEmpty(uri.UserInfo)
        )
            throw Unavailable("The provider's list address must be an https URL.");
        IPAddress[] addresses;
        try
        {
            addresses = await Dns.GetHostAddressesAsync(uri.DnsSafeHost, ct);
        }
        catch (Exception exception) when (exception is SocketException or ArgumentException)
        {
            throw Unavailable("The provider's host could not be resolved.");
        }
        if (
            addresses.Length == 0
            || addresses.Any(address => !ProviderCredentialTester.IsPublic(address))
        )
            throw Unavailable("The provider's host resolves to a blocked address.");

        using var request = new HttpRequestMessage(HttpMethod.Get, uri);
        if (!ProviderCredentialTester.TryApplyAuth(request, target, credential))
            throw Unavailable("The saved key could not be sent as a request header.");
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
        timeout.CancelAfter(Timeout);
        try
        {
            using var client = new HttpClient(
                ProviderCredentialTester.PinnedHandler(addresses[0]),
                disposeHandler: true
            )
            {
                Timeout = System.Threading.Timeout.InfiniteTimeSpan,
            };
            using var response = await client.SendAsync(
                request,
                HttpCompletionOption.ResponseHeadersRead,
                timeout.Token
            );
            if (!response.IsSuccessStatusCode)
                throw Unavailable($"The provider answered HTTP {(int)response.StatusCode}.");
            await using var stream = await response.Content.ReadAsStreamAsync(timeout.Token);
            using var buffer = new MemoryStream();
            var chunk = new byte[8192];
            int read;
            while ((read = await stream.ReadAsync(chunk, timeout.Token)) > 0)
            {
                buffer.Write(chunk, 0, read);
                if (buffer.Length > MaximumBytes)
                    throw Unavailable("The provider's list was larger than allowed.");
            }
            return System.Text.Encoding.UTF8.GetString(buffer.ToArray());
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            throw Unavailable("The provider did not answer within 10 seconds.");
        }
        catch (Exception exception) when (exception is HttpRequestException or IOException)
        {
            throw Unavailable("The provider could not be reached.");
        }
    }

    private static ProviderAdminException Unavailable(string detail) =>
        new(502, "MODEL_LIST_UNAVAILABLE", detail);
}

public sealed partial class ProviderModelLister(
    IDbContextFactory<ProviderRegistryDbContext> dbFactory,
    ISecretVault vault,
    IProviderModelFetcher fetcher,
    ILogger<ProviderModelLister> logger
) : IProviderModelLister
{
    private const int MaximumModels = 300;

    public async Task<ProviderModelList> ListAsync(Guid providerId, CancellationToken ct)
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var provider =
            await db.ProviderConfigs.SingleOrDefaultAsync(
                p => p.Id == providerId && p.TenantId == null && p.Category == "PLATFORM_LLM",
                ct
            )
            ?? throw new ProviderAdminException(
                404,
                "PROVIDER_NOT_FOUND",
                "That language model provider was not found."
            );
        if (
            string.IsNullOrWhiteSpace(provider.TestUrl)
            || !Uri.TryCreate(provider.TestUrl, UriKind.Absolute, out var uri)
        )
            throw new ProviderAdminException(
                409,
                "MODEL_LIST_NOT_SUPPORTED",
                "This provider has no model list address, so its models are typed by hand."
            );
        var version = provider.ActiveCredentialVersionId is { } versionId
            ? await db.ProviderCredentialVersions.SingleOrDefaultAsync(v => v.Id == versionId, ct)
            : null;
        if (version is null)
            throw new ProviderAdminException(
                409,
                "MODEL_LIST_NO_CREDENTIAL",
                "Save this provider's key on the Providers list to see its live models."
            );

        string? credential;
        try
        {
            credential = await vault.GetSecretAsync(
                version.VaultSecretName,
                version.VaultSecretVersion,
                ct
            );
        }
        catch (ProviderSecretStoreException)
        {
            throw new ProviderAdminException(
                502,
                "MODEL_LIST_UNAVAILABLE",
                "The saved key could not be read from the vault."
            );
        }
        if (string.IsNullOrWhiteSpace(credential))
            throw new ProviderAdminException(
                502,
                "MODEL_LIST_UNAVAILABLE",
                "The saved key could not be read from the vault."
            );

        var target = new ProviderTestTarget(
            provider.ProviderName,
            provider.TestUrl,
            provider.TestAuthScheme,
            provider.TestAuthHeader
        );
        var body = await fetcher.GetBodyAsync(
            target,
            WithPageSize(provider.ProviderName, uri),
            credential.Trim(),
            ct
        );
        var models = Parse(body);
        logger.LogInformation(
            "Provider model list read: provider={ProviderName} count={Count}",
            provider.ProviderName,
            models.Count
        );
        return new ProviderModelList(provider.ProviderName, models);
    }

    // Anthropic and Google page their lists by default; ask for everything in one answer.
    internal static Uri WithPageSize(string providerName, Uri uri)
    {
        var parameter = providerName switch
        {
            "anthropic" => "limit=1000",
            "google" => "pageSize=1000",
            _ => null,
        };
        return parameter is null ? uri : new UriBuilder(uri) { Query = parameter }.Uri;
    }

    /// <summary>Reads the three list shapes in use: { data: [{ id }] } and { models: [{ name }] } for Google.</summary>
    internal static IReadOnlyList<ProviderModelEntry> Parse(string body)
    {
        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(body);
        }
        catch (JsonException)
        {
            throw new ProviderAdminException(
                502,
                "MODEL_LIST_UNAVAILABLE",
                "The provider's list was not in a form WAOOAW understands."
            );
        }
        using (document)
        {
            var root = document.RootElement;
            var found = new Dictionary<string, string?>(StringComparer.Ordinal);
            if (root.ValueKind == JsonValueKind.Object)
            {
                if (
                    root.TryGetProperty("data", out var data)
                    && data.ValueKind == JsonValueKind.Array
                )
                    foreach (var item in data.EnumerateArray())
                        Add(found, Text(item, "id"), Text(item, "display_name"));
                else if (
                    root.TryGetProperty("models", out var models)
                    && models.ValueKind == JsonValueKind.Array
                )
                    foreach (var item in models.EnumerateArray())
                    {
                        if (!CanGenerate(item))
                            continue;
                        var name = Text(item, "name");
                        Add(
                            found,
                            name is not null && name.StartsWith("models/", StringComparison.Ordinal)
                                ? name["models/".Length..]
                                : name,
                            Text(item, "displayName")
                        );
                    }
            }
            return found
                .OrderBy(pair => pair.Key, StringComparer.Ordinal)
                .Take(MaximumModels)
                .Select(pair => new ProviderModelEntry(pair.Key, pair.Value))
                .ToList();
        }
    }

    private static bool CanGenerate(JsonElement item) =>
        !item.TryGetProperty("supportedGenerationMethods", out var methods)
        || methods.ValueKind != JsonValueKind.Array
        || methods
            .EnumerateArray()
            .Any(m => m.ValueKind == JsonValueKind.String && m.GetString() == "generateContent");

    private static string? Text(JsonElement item, string name) =>
        item.ValueKind == JsonValueKind.Object
        && item.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static void Add(Dictionary<string, string?> found, string? id, string? displayName)
    {
        if (id is null || !IdPattern().IsMatch(id))
            return;
        var name = displayName?.Trim();
        found.TryAdd(id, string.IsNullOrEmpty(name) || name.Length > 80 ? null : name);
    }

    [GeneratedRegex("^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")]
    private static partial Regex IdPattern();
}

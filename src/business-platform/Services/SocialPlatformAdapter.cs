// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R001, WC199-R003, WC199-R012
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services;

public enum SocialCapability
{
    Connect,
    ReadPosts,
    ReadPerformance,
    Publish,
    Renew,
    Revoke,
}

/// <summary>The platform's own OAuth client (held in Key Vault through the provider registry). Never leaves the service.</summary>
public sealed record SocialApp(string ClientId, string ClientSecret)
{
    public override string ToString() => "SocialApp { [redacted] }";

    /// <summary>Reads {"clientId","clientSecret"} or the Meta shape {"appId","appSecret"}.</summary>
    public static SocialApp? Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json))
            return null;
        try
        {
            using var document = JsonDocument.Parse(json);
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                return null;
            var id = Text(root, "clientId") ?? Text(root, "appId");
            var secret = Text(root, "clientSecret") ?? Text(root, "appSecret");
            return id is { Length: > 0 } && secret is { Length: > 0 }
                ? new SocialApp(id, secret)
                : null;
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private static string? Text(JsonElement root, string name) =>
        root.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

public sealed record SocialAccount(string Id, string Name);

/// <summary>What a completed consent returns: the account, the secret to keep, and what was granted.</summary>
public sealed record SocialGrant(
    SocialAccount Account,
    string Credential,
    IReadOnlyList<string> Scopes,
    DateTimeOffset? ExpiresAt
)
{
    public override string ToString() => "SocialGrant { [redacted] }";
}

/// <summary>One post with the numbers the platform gives. A number the platform hides is null, never zero.</summary>
public sealed record SocialPost(
    string PostId,
    string Title,
    string Excerpt,
    DateTimeOffset? PublishedAt,
    long? Views,
    long? Likes,
    long? Comments,
    long? Shares
);

/// <summary>The latest posts, plus a new secret when the read itself renewed the access.</summary>
public sealed record SocialReadResult(
    IReadOnlyList<SocialPost> Posts,
    string? RenewedCredential = null,
    DateTimeOffset? RenewedExpiresAt = null
)
{
    public override string ToString() =>
        $"SocialReadResult {{ Posts = {Posts.Count}, [redacted] }}";
}

public sealed record SocialRenewal(string Credential, DateTimeOffset? ExpiresAt)
{
    public override string ToString() => "SocialRenewal { [redacted] }";
}

public enum SocialFailure
{
    /// <summary>The platform refused the grant or the token: the customer must reconnect.</summary>
    AuthRejected,

    /// <summary>Refused for quota, permission or another client reason; the connection itself is not judged broken.</summary>
    Rejected,

    /// <summary>The platform could not be reached or failed on its side.</summary>
    Unavailable,

    /// <summary>The adapter does not do this (for example reading LinkedIn posts, or posting to YouTube).</summary>
    NotSupported,

    /// <summary>The platform's OAuth client is not configured.</summary>
    NotConfigured,

    /// <summary>The signed-in account has nothing to connect (for example a Google account with no YouTube channel).</summary>
    NoAccount,

    /// <summary>The platform did not grant lasting access, so a connection would end soon after it was made.</summary>
    NoLastingAccess,
}

/// <summary>A platform failure. The message is fixed text: provider bodies are never copied into it.</summary>
public sealed class SocialPlatformException(SocialFailure failure)
    : Exception($"Social platform call failed: {failure}")
{
    public SocialFailure Failure { get; } = failure;
}

/// <summary>
/// One platform behind the shared connection service. The screen, the vault, the health job, approvals and evidence
/// never change when a platform is added: a new platform is a new adapter and one registration (WC199-R001).
/// </summary>
public interface ISocialPlatformAdapter
{
    /// <summary>The id a customer sees in a route: facebook, instagram, youtube, linkedin.</summary>
    string Platform { get; }

    /// <summary>The connection row's provider and the provider-registry credential name: meta, youtube, linkedin.</summary>
    string Provider { get; }

    string DisplayName { get; }

    IReadOnlySet<SocialCapability> Capabilities { get; }

    IReadOnlyList<string> Scopes { get; }

    /// <summary>Calls one connection may make per day, set below the platform's own published limit (WC199-R012).</summary>
    int DailyCallBudget { get; }

    /// <summary>True when the customer may be offered Connect now (for example, the provider's review is recorded).</summary>
    bool Offered { get; }

    Uri? RedirectUri { get; }

    Uri AuthorizationUrl(SocialApp app, string state);

    Task<SocialGrant> ExchangeAsync(SocialApp app, string code, CancellationToken ct);

    Task<SocialReadResult> ReadLatestAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        int count,
        CancellationToken ct
    );

    Task<string> PublishAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        string message,
        CancellationToken ct
    );

    /// <summary>A renewed secret when the access is close to ending, or null when nothing needs renewing.</summary>
    Task<SocialRenewal?> RenewAsync(SocialApp? app, string credential, CancellationToken ct);

    Task RevokeAsync(SocialApp? app, string credential, CancellationToken ct);
}

/// <summary>Defaults that refuse what an adapter does not declare, so an adapter writes only what it supports.</summary>
public abstract class SocialPlatformAdapter : ISocialPlatformAdapter
{
    public abstract string Platform { get; }
    public abstract string Provider { get; }
    public abstract string DisplayName { get; }
    public abstract IReadOnlySet<SocialCapability> Capabilities { get; }
    public virtual IReadOnlyList<string> Scopes => [];
    public virtual int DailyCallBudget => 100;
    public virtual bool Offered => true;
    public virtual Uri? RedirectUri => null;

    public virtual Uri AuthorizationUrl(SocialApp app, string state) =>
        throw new SocialPlatformException(SocialFailure.NotSupported);

    public virtual Task<SocialGrant> ExchangeAsync(
        SocialApp app,
        string code,
        CancellationToken ct
    ) => throw new SocialPlatformException(SocialFailure.NotSupported);

    public virtual Task<SocialReadResult> ReadLatestAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        int count,
        CancellationToken ct
    ) => throw new SocialPlatformException(SocialFailure.NotSupported);

    public virtual Task<string> PublishAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        string message,
        CancellationToken ct
    ) => throw new SocialPlatformException(SocialFailure.NotSupported);

    public virtual Task<SocialRenewal?> RenewAsync(
        SocialApp? app,
        string credential,
        CancellationToken ct
    ) => Task.FromResult<SocialRenewal?>(null);

    public virtual Task RevokeAsync(SocialApp? app, string credential, CancellationToken ct) =>
        Task.CompletedTask;

    protected static Uri? ValidRedirect(string value) =>
        Uri.TryCreate(value, UriKind.Absolute, out var uri)
        && string.IsNullOrEmpty(uri.UserInfo)
        && string.IsNullOrEmpty(uri.Fragment)
        && (uri.Scheme == Uri.UriSchemeHttps || (uri.Scheme == Uri.UriSchemeHttp && uri.IsLoopback))
            ? uri
            : null;
}

/// <summary>Resolves an adapter by the platform id a customer sees. Adding a platform adds one registration.</summary>
public sealed class SocialPlatformRegistry(IEnumerable<ISocialPlatformAdapter> adapters)
{
    private readonly IReadOnlyList<ISocialPlatformAdapter> _adapters = [.. adapters];

    public IReadOnlyList<ISocialPlatformAdapter> All => _adapters;

    public ISocialPlatformAdapter? Find(string? platform) =>
        _adapters.FirstOrDefault(adapter =>
            string.Equals(adapter.Platform, platform, StringComparison.Ordinal)
        );

    public ISocialPlatformAdapter? ForConnection(string provider, string? platform) =>
        Find(platform) is { } adapter && adapter.Provider == provider ? adapter : null;
}

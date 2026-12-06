// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R001, WC199-R009, WC199-R014, WC199-R017
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Globalization;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services;

public sealed class LinkedInConnectionOptions
{
    public const string SectionName = "ProviderConnections:LinkedIn";
    public const string AuthorizationHost = "www.linkedin.com";
    public const string ApiHost = "api.linkedin.com";

    // Sign in with LinkedIn (OpenID) names the member; w_member_social lets an approved post be shared as that member.
    public static readonly IReadOnlyList<string> Scopes = ["openid", "profile", "w_member_social"];

    public string RedirectUri { get; init; } = string.Empty;

    /// <summary>Connect is offered only once the LinkedIn app and its "Share on LinkedIn" product are recorded as approved.</summary>
    public bool Offered { get; init; }

    public static LinkedInConnectionOptions From(IConfiguration configuration) =>
        new()
        {
            RedirectUri = configuration[$"{SectionName}:RedirectUri"]?.Trim() ?? string.Empty,
            Offered =
                bool.TryParse(configuration[$"{SectionName}:Offered"], out var offered) && offered,
        };
}

public sealed record LinkedInTokens(string AccessToken, string? RefreshToken, int ExpiresInSeconds)
{
    public override string ToString() => "LinkedInTokens { [redacted] }";
}

public sealed record LinkedInMember(string Id, string Name);

public interface ILinkedInClient
{
    Task<LinkedInTokens> ExchangeCodeAsync(
        string clientId,
        string clientSecret,
        string redirectUri,
        string code,
        CancellationToken ct
    );

    Task<LinkedInTokens> RefreshAsync(
        string clientId,
        string clientSecret,
        string refreshToken,
        CancellationToken ct
    );

    Task<LinkedInMember> GetMemberAsync(string accessToken, CancellationToken ct);

    Task<string> CreatePostAsync(
        string accessToken,
        string memberId,
        string text,
        CancellationToken ct
    );

    Task RevokeAsync(string clientId, string clientSecret, string token, CancellationToken ct);
}

/// <summary>
/// Calls LinkedIn over HTTPS on its two fixed hosts only. Tokens travel in POST bodies or the Authorization header,
/// never in a URL, and no response body is logged or copied into an exception.
/// </summary>
public sealed partial class LinkedInApiClient(HttpClient http) : ILinkedInClient
{
    private const int MaximumResponseBytes = 262_144;

    [GeneratedRegex("^[A-Za-z0-9_-]{1,64}$")]
    private static partial Regex IdPattern();

    public async Task<LinkedInTokens> ExchangeCodeAsync(
        string clientId,
        string clientSecret,
        string redirectUri,
        string code,
        CancellationToken ct
    )
    {
        using var document = await SendAsync(
            HttpMethod.Post,
            LinkedInConnectionOptions.AuthorizationHost,
            "/oauth/v2/accessToken",
            null,
            new Dictionary<string, string>
            {
                ["grant_type"] = "authorization_code",
                ["code"] = code,
                ["redirect_uri"] = redirectUri,
                ["client_id"] = clientId,
                ["client_secret"] = clientSecret,
            },
            null,
            ct
        );
        return Tokens(document);
    }

    public async Task<LinkedInTokens> RefreshAsync(
        string clientId,
        string clientSecret,
        string refreshToken,
        CancellationToken ct
    )
    {
        using var document = await SendAsync(
            HttpMethod.Post,
            LinkedInConnectionOptions.AuthorizationHost,
            "/oauth/v2/accessToken",
            null,
            new Dictionary<string, string>
            {
                ["grant_type"] = "refresh_token",
                ["refresh_token"] = refreshToken,
                ["client_id"] = clientId,
                ["client_secret"] = clientSecret,
            },
            null,
            ct
        );
        return Tokens(document);
    }

    public async Task<LinkedInMember> GetMemberAsync(string accessToken, CancellationToken ct)
    {
        using var document = await SendAsync(
            HttpMethod.Get,
            LinkedInConnectionOptions.ApiHost,
            "/v2/userinfo",
            accessToken,
            null,
            null,
            ct
        );
        var id = Text(document.RootElement, "sub");
        var name = Text(document.RootElement, "name");
        if (id is null || !IdPattern().IsMatch(id))
            throw new SocialPlatformException(SocialFailure.NoAccount);
        return new LinkedInMember(id, name is { Length: > 0 } ? name : "LinkedIn member");
    }

    public async Task<string> CreatePostAsync(
        string accessToken,
        string memberId,
        string text,
        CancellationToken ct
    )
    {
        if (!IdPattern().IsMatch(memberId))
            throw new SocialPlatformException(SocialFailure.Rejected);
        var body = JsonSerializer.Serialize(
            new Dictionary<string, object>
            {
                ["author"] = $"urn:li:person:{memberId}",
                ["lifecycleState"] = "PUBLISHED",
                ["specificContent"] = new Dictionary<string, object>
                {
                    ["com.linkedin.ugc.ShareContent"] = new Dictionary<string, object>
                    {
                        ["shareCommentary"] = new Dictionary<string, string> { ["text"] = text },
                        ["shareMediaCategory"] = "NONE",
                    },
                },
                ["visibility"] = new Dictionary<string, string>
                {
                    ["com.linkedin.ugc.MemberNetworkVisibility"] = "PUBLIC",
                },
            }
        );
        using var document = await SendAsync(
            HttpMethod.Post,
            LinkedInConnectionOptions.ApiHost,
            "/v2/ugcPosts",
            accessToken,
            null,
            body,
            ct
        );
        return Text(document.RootElement, "id") is { Length: > 0 and <= 128 } id
            ? id
            : throw new SocialPlatformException(SocialFailure.Rejected);
    }

    public async Task RevokeAsync(
        string clientId,
        string clientSecret,
        string token,
        CancellationToken ct
    )
    {
        using var document = await SendAsync(
            HttpMethod.Post,
            LinkedInConnectionOptions.AuthorizationHost,
            "/oauth/v2/revoke",
            null,
            new Dictionary<string, string>
            {
                ["client_id"] = clientId,
                ["client_secret"] = clientSecret,
                ["token"] = token,
            },
            null,
            ct,
            allowEmptyBody: true
        );
    }

    private async Task<JsonDocument> SendAsync(
        HttpMethod method,
        string host,
        string path,
        string? bearer,
        Dictionary<string, string>? form,
        string? json,
        CancellationToken ct,
        bool allowEmptyBody = false
    )
    {
        var uri = new Uri($"https://{host}{path}");
        if (uri.Scheme != Uri.UriSchemeHttps || uri.Host != host)
            throw new SocialPlatformException(SocialFailure.Rejected);
        using var request = new HttpRequestMessage(method, uri);
        if (form is not null)
            request.Content = new FormUrlEncodedContent(form);
        else if (json is not null)
        {
            request.Content = new StringContent(json, Encoding.UTF8, "application/json");
            request.Headers.Add("X-Restli-Protocol-Version", "2.0.0");
        }
        if (bearer is not null)
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", bearer);
        try
        {
            using var response = await http.SendAsync(
                request,
                HttpCompletionOption.ResponseHeadersRead,
                ct
            );
            var body = await ReadAsync(response, ct);
            JsonDocument? document = null;
            try
            {
                document = JsonDocument.Parse(body.Length == 0 ? "{}"u8.ToArray() : body);
            }
            catch (JsonException) { }
            if (response.IsSuccessStatusCode)
                return document is { RootElement.ValueKind: JsonValueKind.Object } ? document
                    : allowEmptyBody ? JsonDocument.Parse("{}")
                    : throw new SocialPlatformException(SocialFailure.Rejected);
            using (document)
                throw new SocialPlatformException(Classify((int)response.StatusCode, document));
        }
        catch (Exception exception)
            when (exception is HttpRequestException or TaskCanceledException or IOException)
        {
            throw new SocialPlatformException(SocialFailure.Unavailable);
        }
    }

    private static SocialFailure Classify(int status, JsonDocument? document)
    {
        if (status >= 500)
            return SocialFailure.Unavailable;
        if (status is 401)
            return SocialFailure.AuthRejected;
        var error =
            document?.RootElement.ValueKind == JsonValueKind.Object
            && document.RootElement.TryGetProperty("error", out var value)
            && value.ValueKind == JsonValueKind.String
                ? value.GetString()
                : null;
        return error is "invalid_grant" or "invalid_token" or "unauthorized_client"
            ? SocialFailure.AuthRejected
            : SocialFailure.Rejected;
    }

    private static async Task<byte[]> ReadAsync(HttpResponseMessage response, CancellationToken ct)
    {
        await using var stream = await response.Content.ReadAsStreamAsync(ct);
        using var buffer = new MemoryStream();
        var chunk = new byte[8192];
        int read;
        while ((read = await stream.ReadAsync(chunk, ct)) > 0)
        {
            buffer.Write(chunk, 0, read);
            if (buffer.Length > MaximumResponseBytes)
                throw new SocialPlatformException(SocialFailure.Rejected);
        }
        return buffer.ToArray();
    }

    private static LinkedInTokens Tokens(JsonDocument document)
    {
        var access = Text(document.RootElement, "access_token") is { Length: > 0 } token
            ? token
            : throw new SocialPlatformException(SocialFailure.Rejected);
        var seconds =
            document.RootElement.TryGetProperty("expires_in", out var expires)
            && expires.ValueKind == JsonValueKind.Number
            && expires.TryGetInt32(out var value)
                ? value
                : 0;
        return new LinkedInTokens(access, Text(document.RootElement, "refresh_token"), seconds);
    }

    private static string? Text(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object
        && element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

/// <summary>
/// LinkedIn behind the shared connection service: sign in, then share an approved post as the member. Reading post
/// numbers needs LinkedIn partner approval, so this adapter does not declare it. LinkedIn access lasts about sixty days
/// and renews only for approved partners, so the health job warns before expiry and asks for a Reconnect.
/// </summary>
public sealed class LinkedInAdapter(ILinkedInClient linkedin, LinkedInConnectionOptions options)
    : SocialPlatformAdapter
{
    private static readonly TimeSpan RenewWindow = TimeSpan.FromDays(14);

    public override string Platform => "linkedin";
    public override string Provider => "linkedin";
    public override string DisplayName => "LinkedIn";

    public override IReadOnlySet<SocialCapability> Capabilities { get; } =
        new HashSet<SocialCapability>
        {
            SocialCapability.Connect,
            SocialCapability.Publish,
            SocialCapability.Renew,
            SocialCapability.Revoke,
        };

    public override IReadOnlyList<string> Scopes => LinkedInConnectionOptions.Scopes;

    public override int DailyCallBudget => 100;

    public override bool Offered => options.Offered;

    public override Uri? RedirectUri => ValidRedirect(options.RedirectUri);

    public override Uri AuthorizationUrl(SocialApp app, string state)
    {
        var redirect =
            RedirectUri ?? throw new SocialPlatformException(SocialFailure.NotConfigured);
        var query = string.Join(
            "&",
            new Dictionary<string, string>
            {
                ["response_type"] = "code",
                ["client_id"] = app.ClientId,
                ["redirect_uri"] = redirect.ToString(),
                ["state"] = state,
                ["scope"] = string.Join(' ', Scopes),
            }.Select(pair => $"{pair.Key}={Uri.EscapeDataString(pair.Value)}")
        );
        return new Uri(
            $"https://{LinkedInConnectionOptions.AuthorizationHost}/oauth/v2/authorization?{query}"
        );
    }

    public override async Task<SocialGrant> ExchangeAsync(
        SocialApp app,
        string code,
        CancellationToken ct
    )
    {
        var redirect =
            RedirectUri ?? throw new SocialPlatformException(SocialFailure.NotConfigured);
        var tokens = await linkedin.ExchangeCodeAsync(
            app.ClientId,
            app.ClientSecret,
            redirect.ToString(),
            code,
            ct
        );
        var member = await linkedin.GetMemberAsync(tokens.AccessToken, ct);
        var expires =
            tokens.ExpiresInSeconds > 0
                ? DateTimeOffset.UtcNow.AddSeconds(tokens.ExpiresInSeconds)
                : (DateTimeOffset?)null;
        return new SocialGrant(
            new SocialAccount(member.Id, member.Name),
            Pack(tokens.AccessToken, tokens.RefreshToken, expires),
            Scopes,
            expires
        );
    }

    public override async Task<string> PublishAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        string message,
        CancellationToken ct
    )
    {
        var access =
            Unpack(credential).Access
            ?? throw new SocialPlatformException(SocialFailure.AuthRejected);
        return await linkedin.CreatePostAsync(access, account.Id, message, ct);
    }

    public override async Task<SocialRenewal?> RenewAsync(
        SocialApp? app,
        string credential,
        CancellationToken ct
    )
    {
        var (_, refresh, expires) = Unpack(credential);
        if (
            refresh is null
            || app is null
            || expires is not { } end
            || end - DateTimeOffset.UtcNow > RenewWindow
        )
            return null;
        var tokens = await linkedin.RefreshAsync(app.ClientId, app.ClientSecret, refresh, ct);
        var renewed =
            tokens.ExpiresInSeconds > 0
                ? DateTimeOffset.UtcNow.AddSeconds(tokens.ExpiresInSeconds)
                : (DateTimeOffset?)null;
        return new SocialRenewal(
            Pack(tokens.AccessToken, tokens.RefreshToken ?? refresh, renewed),
            renewed
        );
    }

    public override async Task RevokeAsync(SocialApp? app, string credential, CancellationToken ct)
    {
        if (app is null || Unpack(credential).Access is not { } access)
            return;
        try
        {
            await linkedin.RevokeAsync(app.ClientId, app.ClientSecret, access, ct);
        }
        catch (SocialPlatformException) { }
    }

    private static string Pack(string access, string? refresh, DateTimeOffset? expires) =>
        JsonSerializer.Serialize(
            new
            {
                accessToken = access,
                refreshToken = refresh,
                expiresAt = expires?.ToString("O", CultureInfo.InvariantCulture),
            }
        );

    private static (string? Access, string? Refresh, DateTimeOffset? Expires) Unpack(
        string credential
    )
    {
        try
        {
            using var document = JsonDocument.Parse(credential);
            var root = document.RootElement;
            string? Text(string name) =>
                root.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
                    ? value.GetString()
                    : null;
            return (
                Text("accessToken"),
                Text("refreshToken"),
                DateTimeOffset.TryParse(
                    Text("expiresAt"),
                    CultureInfo.InvariantCulture,
                    DateTimeStyles.AssumeUniversal,
                    out var when
                )
                    ? when
                    : null
            );
        }
        catch (JsonException)
        {
            return (null, null, null);
        }
    }
}

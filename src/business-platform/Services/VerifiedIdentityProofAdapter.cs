// Implements: adr/ADR-008-keycloak-identity-broker.md Amendment 3
// constitutional_basis: C-023, C-026, C-059

using System.IdentityModel.Tokens.Jwt;
using System.Net.Http.Headers;
using System.Net.Mail;
using System.Security.Claims;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed class IdentityBrokerReadOptions
{
    public const string SectionName = "IdentityBrokerRead";
    public bool Enabled { get; set; }
    public string ActorIssuer { get; set; } = "";
    public string PrivateOrigin { get; set; } = "";
    public string[] AllowedPrivateHosts { get; set; } = [];
    public string ClientId { get; set; } = "";
    public string ClientSecret { get; set; } = "";
    public string[] AllowedAuthorizedParties { get; set; } = [];
    public Dictionary<string, IdentityBrokerProviderOptions> Providers { get; set; } =
        new(StringComparer.Ordinal);

    public bool IsConfigured =>
        Enabled
        && Uri.TryCreate(ActorIssuer, UriKind.Absolute, out var issuer)
        && issuer.Scheme == "https"
        && issuer.AbsolutePath == "/realms/waooaw"
        && issuer.Query == ""
        && issuer.Fragment == ""
        && issuer.UserInfo == ""
        && Uri.TryCreate(PrivateOrigin, UriKind.Absolute, out var origin)
        && origin.Scheme == "https"
        && origin.AbsolutePath == "/"
        && origin.UserInfo == ""
        && origin.Query == ""
        && origin.Fragment == ""
        && AllowedPrivateHosts.Contains(origin.Host, StringComparer.Ordinal)
        && ClientId == "waooaw-bp-identity-reader"
        && !string.IsNullOrWhiteSpace(ClientSecret)
        && AllowedAuthorizedParties.Length > 0
        && AllowedAuthorizedParties.Distinct(StringComparer.Ordinal).Count()
            == AllowedAuthorizedParties.Length
        && AllowedAuthorizedParties.All(VerifiedIdentityProofAdapter.ValidKey)
        && Providers.Count > 0
        && Providers.All(provider =>
            provider.Key is "google" or "facebook" or "apple"
            && VerifiedIdentityProofAdapter.ValidKey(provider.Value.ProviderNamespace)
            && Regex.IsMatch(
                provider.Value.TrustConfigDigest,
                "\\A[0-9a-f]{64}\\z",
                RegexOptions.CultureInvariant
            )
        )
        && Providers
            .Values.Select(provider => provider.ProviderNamespace)
            .Distinct(StringComparer.Ordinal)
            .Count() == Providers.Count;
}

public sealed record BrokerUserMatch(
    string UserId,
    bool Enabled,
    bool EmailVerified,
    bool ServiceAccount
);

public sealed record BrokerUserLookup(
    IReadOnlyList<BrokerUserMatch> Users,
    string ActorIssuer,
    string TrustConfigDigest
);

public sealed class IdentityBrokerProviderOptions
{
    public string ProviderNamespace { get; set; } = "";
    public string TrustConfigDigest { get; set; } = "";
}

public interface IBrokerUserLookup
{
    Task<BrokerUserLookup> FindUsersByProviderSubjectAsync(
        string brokerAlias,
        string providerSubject,
        CancellationToken ct
    );
}

public sealed class VerifiedIdentityProofAdapter(
    HttpClient client,
    IOptions<IdentityBrokerReadOptions> options,
    ILogger<VerifiedIdentityProofAdapter>? logger = null,
    IOptions<IdentityEnvironmentOptions>? environment = null,
    IConfiguration? configuration = null
) : IBrokerUserLookup
{
    private readonly IdentityBrokerReadOptions _options = options.Value;
    private readonly bool _previewClaimsEnabled =
        environment?.Value.Environment == "local"
        && configuration?.GetValue<bool>("IdentityProviderPreview:ClaimsProofEnabled") == true;

    public bool IsConfigured => _options.IsConfigured || _previewClaimsEnabled;

    public CustomerWorkspaceTrust TrustFor(ClaimsPrincipal principal)
    {
        var (alias, provider) = ConfiguredProvider(principal);
        return new(
            _previewClaimsEnabled && !_options.IsConfigured
                ? ValidatePreviewActor(principal, requireFresh: false).Issuer
                : _options.ActorIssuer,
            provider.ProviderNamespace,
            alias,
            provider.TrustConfigDigest
        );
    }

    public IdentityAuthenticationPath AuthenticationPath(ClaimsPrincipal principal) =>
        ConfiguredProvider(principal).alias switch
        {
            "google" => IdentityAuthenticationPath.Google,
            "facebook" => IdentityAuthenticationPath.Meta,
            "apple" => IdentityAuthenticationPath.Apple,
            _ => Denied<IdentityAuthenticationPath>("unsupported_provider"),
        };

    public bool HasVerifiedEmail(ClaimsPrincipal principal) =>
        SingleClaim(principal, "email_verified") == "true";

    public string? VerifiedEmail(ClaimsPrincipal principal)
    {
        if (!HasVerifiedEmail(principal))
            return null;
        var email = SingleClaim(principal, "email");
        return MailAddress.TryCreate(email, out var parsed) && parsed.Address == email
            ? email
            : Denied<string?>("verified_email");
    }

    public VerifiedCustomerActor ValidateActor(ClaimsPrincipal principal, bool requireFresh = false)
    {
        if (_previewClaimsEnabled && !_options.IsConfigured)
            return ValidatePreviewActor(principal, requireFresh);
        RequireConfiguration();
        ConfiguredProvider(principal);
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var subject = principal.HasClaim(claim => claim.Type == "sub")
            ? SingleClaim(principal, "sub")
            : SingleClaim(principal, ClaimTypes.NameIdentifier);
        var issuer = SingleClaim(principal, "iss");
        if (principal.Identity?.IsAuthenticated != true)
            return Denied<VerifiedCustomerActor>("actor_unauthenticated");
        if (issuer != _options.ActorIssuer)
            return Denied<VerifiedCustomerActor>("actor_issuer");
        if (
            !ValidKey(subject)
            || subject is "." or ".."
            || subject!.StartsWith("service-account-", StringComparison.Ordinal)
        )
            return Denied<VerifiedCustomerActor>("actor_subject");
        if (
            !_options.AllowedAuthorizedParties.Contains(
                SingleClaim(principal, "azp"),
                StringComparer.Ordinal
            )
        )
            return Denied<VerifiedCustomerActor>("actor_client");
        if (!principal.FindAll("aud").Any(claim => claim.Value == "waooaw-platform"))
            return Denied<VerifiedCustomerActor>("actor_audience");
        if (principal.HasClaim("client_type", "service"))
            return Denied<VerifiedCustomerActor>("actor_service_client");
        if (!Timestamp(principal, "iat", out var issued) || issued > now + 30)
            return Denied<VerifiedCustomerActor>("actor_issued_at");
        if (!Timestamp(principal, "exp", out var expires) || expires <= now - 30)
            return Denied<VerifiedCustomerActor>("actor_expiry");
        if (expires <= issued || expires - issued > 900)
            return Denied<VerifiedCustomerActor>("actor_lifetime");
        if (!Timestamp(principal, "auth_time", out var authenticated) || authenticated > now + 30)
            return Denied<VerifiedCustomerActor>("actor_auth_time");
        if (authenticated > issued + 30)
            return Denied<VerifiedCustomerActor>("actor_auth_order");
        if (
            principal.HasClaim(claim => claim.Type == "nbf")
            && (!Timestamp(principal, "nbf", out var notBefore) || notBefore > now + 30)
        )
            return Denied<VerifiedCustomerActor>("actor_not_before");
        if (requireFresh && now - authenticated > 300)
            throw new CustomerWorkspaceException(
                CustomerWorkspaceError.FreshAuthenticationRequired
            );
        return new VerifiedCustomerActor(issuer!, subject!);
    }

    public async Task<VerifiedIdentityProof> ReadAsync(
        ClaimsPrincipal principal,
        CancellationToken ct
    )
    {
        if (_previewClaimsEnabled && !_options.IsConfigured)
        {
            var (previewBrokerAlias, previewProvider) = ConfiguredProvider(principal);
            var previewActor = ValidatePreviewActor(principal, requireFresh: true);
            if (!HasVerifiedEmail(principal))
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            if (!PreviewAuthenticationTime(principal, out var authenticated))
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            return new VerifiedIdentityProof(
                previewActor,
                previewProvider.ProviderNamespace,
                previewBrokerAlias,
                previewActor.Subject,
                DateTimeOffset.UtcNow,
                DateTimeOffset.FromUnixTimeSeconds(authenticated),
                previewProvider.TrustConfigDigest,
                Guid.NewGuid()
            );
        }
        var (brokerAlias, provider) = ConfiguredProvider(principal);
        var actor = ValidateActor(principal, requireFresh: true);
        if (!HasVerifiedEmail(principal))
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
        timeout.CancelAfter(TimeSpan.FromSeconds(10));
        try
        {
            var accessToken = await ReadAdminTokenAsync(timeout.Token);
            var path = "/admin/realms/waooaw/users/" + Uri.EscapeDataString(actor.Subject);
            using var user = await ReadUserAsync(path, accessToken, timeout.Token);
            var root = user.RootElement;
            if (
                root.GetProperty("id").GetString() != actor.Subject
                || root.GetProperty("enabled").ValueKind != JsonValueKind.True
                || root.GetProperty("emailVerified").ValueKind != JsonValueKind.True
                || root.TryGetProperty("serviceAccountClientId", out var serviceAccount)
                    && serviceAccount.ValueKind != JsonValueKind.Null
                || root.TryGetProperty("username", out var username)
                    && username
                        .GetString()
                        ?.StartsWith("service-account-", StringComparison.Ordinal) == true
            )
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            using var bindings = await ReadUserAsync(
                path + "/federated-identity",
                accessToken,
                timeout.Token
            );
            if (
                bindings.RootElement.ValueKind != JsonValueKind.Array
                || bindings.RootElement.GetArrayLength() != 1
            )
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            var binding = bindings.RootElement[0];
            var providerSubject = binding.GetProperty("userId").GetString();
            if (
                binding.GetProperty("identityProvider").GetString() != brokerAlias
                || !ValidKey(providerSubject)
            )
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            ValidateActor(principal, requireFresh: true);
            return new VerifiedIdentityProof(
                actor,
                provider.ProviderNamespace,
                brokerAlias,
                providerSubject!,
                DateTimeOffset.UtcNow,
                DateTimeOffset.FromUnixTimeSeconds(
                    long.Parse(SingleClaim(principal, "auth_time")!)
                ),
                provider.TrustConfigDigest,
                Guid.NewGuid()
            );
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or JsonException
                        or InvalidOperationException
                        or KeyNotFoundException
                        or FormatException
                || exception is OperationCanceledException && !ct.IsCancellationRequested
            )
        {
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        }
    }

    private async Task<string> ReadAdminTokenAsync(CancellationToken ct)
    {
        using var tokenRequest = new HttpRequestMessage(
            HttpMethod.Post,
            new Uri(new Uri(_options.PrivateOrigin), "/realms/waooaw/protocol/openid-connect/token")
        )
        {
            Content = new FormUrlEncodedContent(
                new Dictionary<string, string>
                {
                    ["grant_type"] = "client_credentials",
                    ["client_id"] = _options.ClientId,
                    ["client_secret"] = _options.ClientSecret,
                }
            ),
        };
        using var token = await SendAsync(tokenRequest, ct);
        if (
            token.RootElement.GetProperty("token_type").GetString() != "Bearer"
            || !token.RootElement.GetProperty("expires_in").TryGetInt32(out var lifetime)
            || lifetime is <= 0 or > 60
            || token.RootElement.TryGetProperty("refresh_token", out _)
        )
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        var accessToken = token.RootElement.GetProperty("access_token").GetString();
        if (string.IsNullOrWhiteSpace(accessToken))
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        return accessToken;
    }

    /// <summary>
    /// The Keycloak users that hold one federated link: the broker alias and the provider's own subject. A customer
    /// whose Keycloak user was deleted and created again has the same provider subject under a new Keycloak subject
    /// (WC-190 R001). Read-only; at most two users are read, enough to tell none, one and ambiguous apart.
    /// </summary>
    public async Task<BrokerUserLookup> FindUsersByProviderSubjectAsync(
        string brokerAlias,
        string providerSubject,
        CancellationToken ct
    )
    {
        RequireConfiguration();
        if (
            !_options.IsConfigured
            || !_options.Providers.TryGetValue(brokerAlias, out var provider)
            || !ValidKey(providerSubject)
        )
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
        timeout.CancelAfter(TimeSpan.FromSeconds(10));
        try
        {
            var accessToken = await ReadAdminTokenAsync(timeout.Token);
            var path =
                "/admin/realms/waooaw/users?max=2&idpAlias="
                + Uri.EscapeDataString(brokerAlias)
                + "&idpUserId="
                + Uri.EscapeDataString(providerSubject);
            using var users = await ReadUserAsync(path, accessToken, timeout.Token);
            if (users.RootElement.ValueKind != JsonValueKind.Array)
                throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
            var matches = users
                .RootElement.EnumerateArray()
                .Select(user => new BrokerUserMatch(
                    user.GetProperty("id").GetString() ?? "",
                    user.TryGetProperty("enabled", out var enabled)
                        && enabled.ValueKind == JsonValueKind.True,
                    user.TryGetProperty("emailVerified", out var verified)
                        && verified.ValueKind == JsonValueKind.True,
                    user.TryGetProperty("serviceAccountClientId", out var service)
                        && service.ValueKind != JsonValueKind.Null
                ))
                .ToArray();
            return new BrokerUserLookup(matches, _options.ActorIssuer, provider.TrustConfigDigest);
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or JsonException
                        or InvalidOperationException
                        or KeyNotFoundException
                        or FormatException
                || exception is OperationCanceledException && !ct.IsCancellationRequested
            )
        {
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        }
    }

    private async Task<JsonDocument> ReadUserAsync(string path, string token, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(
            HttpMethod.Get,
            new Uri(new Uri(_options.PrivateOrigin), path)
        );
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        return await SendAsync(request, ct);
    }

    private async Task<JsonDocument> SendAsync(HttpRequestMessage request, CancellationToken ct)
    {
        using var response = await client.SendAsync(
            request,
            HttpCompletionOption.ResponseHeadersRead,
            ct
        );
        if (!response.IsSuccessStatusCode)
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        await using var stream = await response.Content.ReadAsStreamAsync(ct);
        using var buffer = new MemoryStream();
        var chunk = new byte[4096];
        int count;
        while ((count = await stream.ReadAsync(chunk, ct)) != 0)
        {
            if (buffer.Length + count > 16384)
                throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
            buffer.Write(chunk, 0, count);
        }
        var document = JsonDocument.Parse(
            buffer.ToArray(),
            new JsonDocumentOptions { MaxDepth = 16 }
        );
        try
        {
            RejectDuplicateProperties(document.RootElement);
        }
        catch
        {
            document.Dispose();
            throw;
        }
        return document;
    }

    private static void RejectDuplicateProperties(JsonElement element)
    {
        if (element.ValueKind == JsonValueKind.Object)
        {
            var names = new HashSet<string>(StringComparer.Ordinal);
            foreach (var property in element.EnumerateObject())
            {
                if (!names.Add(property.Name))
                    throw new JsonException();
                RejectDuplicateProperties(property.Value);
            }
        }
        else if (element.ValueKind == JsonValueKind.Array)
            foreach (var item in element.EnumerateArray())
                RejectDuplicateProperties(item);
    }

    private void RequireConfiguration()
    {
        if (!_options.IsConfigured && !_previewClaimsEnabled)
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
    }

    private (string alias, IdentityBrokerProviderOptions provider) ConfiguredProvider(
        ClaimsPrincipal principal
    )
    {
        RequireConfiguration();
        var brokerClaim = SingleClaim(principal, "idp");
        var identityProviderClaim = SingleClaim(principal, "identity_provider");
        if (
            brokerClaim is not null
            && identityProviderClaim is not null
            && !string.Equals(brokerClaim, identityProviderClaim, StringComparison.Ordinal)
        )
            return Denied<(string, IdentityBrokerProviderOptions)>("actor_provider_conflict");
        var alias = identityProviderClaim ?? brokerClaim;
        if (alias is null)
            return Denied<(string, IdentityBrokerProviderOptions)>("actor_provider");
        if (_options.Providers.TryGetValue(alias, out var provider))
            return (alias, provider);
        if (!_previewClaimsEnabled || alias is not ("google" or "facebook"))
            return Denied<(string, IdentityBrokerProviderOptions)>("actor_provider");
        provider = new IdentityBrokerProviderOptions
        {
            ProviderNamespace = $"urn:waooaw:identity:local-preview:{alias}:customer-login:v1",
            TrustConfigDigest = Convert
                .ToHexString(
                    System.Security.Cryptography.SHA256.HashData(
                        Encoding.UTF8.GetBytes($"local-preview-claims:{alias}")
                    )
                )
                .ToLowerInvariant(),
        };
        return (alias, provider);
    }

    private VerifiedCustomerActor ValidatePreviewActor(ClaimsPrincipal principal, bool requireFresh)
    {
        ConfiguredProvider(principal);
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var subject = principal.HasClaim(claim => claim.Type == "sub")
            ? SingleClaim(principal, "sub")
            : SingleClaim(principal, ClaimTypes.NameIdentifier);
        var issuer = SingleClaim(principal, "iss");
        if (
            principal.Identity?.IsAuthenticated != true
            || !ValidKey(issuer)
            || !ValidKey(subject)
            || subject is "." or ".."
            || subject!.StartsWith("service-account-", StringComparison.Ordinal)
            || SingleClaim(principal, "azp") != "waooaw-web-preview"
            || !principal.FindAll("aud").Any(claim => claim.Value == "waooaw-platform")
            || principal.HasClaim("client_type", "service")
            || !Timestamp(principal, "iat", out var issued)
            || issued > now + 30
            || !Timestamp(principal, "exp", out var expires)
            || expires <= now - 30
            || expires <= issued
            || expires - issued > 900
            || !PreviewAuthenticationTime(principal, out var authenticated)
            || authenticated > issued + 30
        )
            return Denied<VerifiedCustomerActor>("preview_actor");
        if (requireFresh && now - authenticated > 300)
            throw new CustomerWorkspaceException(
                CustomerWorkspaceError.FreshAuthenticationRequired
            );
        return new VerifiedCustomerActor(issuer!, subject);
    }

    private T Denied<T>(string rule)
    {
        logger?.LogWarning("Customer identity actor denied by {Rule}", rule);
        throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
    }

    internal static bool ValidKey(string? value) =>
        !string.IsNullOrWhiteSpace(value)
        && Encoding.UTF8.GetByteCount(value) <= 256
        && !value.Any(char.IsControl)
        && !value.Any(char.IsSurrogate);

    internal static string? SingleClaim(ClaimsPrincipal principal, string type)
    {
        var claims = principal.FindAll(type).ToArray();
        if (
            claims.Length == 0
            && JwtSecurityTokenHandler.DefaultInboundClaimTypeMap.TryGetValue(type, out var mapped)
        )
            claims = principal.FindAll(mapped).ToArray();
        return claims.Length == 1 ? claims[0].Value : null;
    }

    private static bool Timestamp(ClaimsPrincipal principal, string type, out long value) =>
        long.TryParse(SingleClaim(principal, type), out value)
        && value > 0
        && value <= 253402300799;

    private static bool PreviewAuthenticationTime(ClaimsPrincipal principal, out long value) =>
        principal.HasClaim(claim => claim.Type == "auth_time")
            ? Timestamp(principal, "auth_time", out value)
            : Timestamp(principal, "iat", out value);
}

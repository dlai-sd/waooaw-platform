// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H6, H7, §7, §9 (WC217-R027, WC217-R028, WC217-R029, WC217-R030)
// Implements: architecture/reference/components/dma-executors-pack.md §3.2, §3.4 facts 10, 11, 15 (WC217-R040, WC217-R043)
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Connections;

namespace Waooaw.BusinessPlatform.Services.Google;

public enum GoogleCheckOutcome
{
    Skipped,
    Healthy,
    NeedsRepair,
    Unavailable,
}

/// <summary>The owner-facing lifecycle of the one <c>GOOGLE</c> connector family. No member returns a key.</summary>
public interface IGoogleConnectionService
{
    /// <summary>The explicit owner step that opens Google's own allow screen for exactly one scope group.</summary>
    Task<ProviderConnectionStart> StartAsync(
        Guid tenantId,
        Guid actorId,
        string scopeGroup,
        CancellationToken ct
    );

    Task<GoogleConnectionFacts> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    );

    /// <summary>Proves the grant still works; <c>invalid_grant</c> sets <c>NEEDS_REPAIR</c> and is never retried.</summary>
    Task<GoogleCheckOutcome> VerifyAsync(Guid tenantId, CancellationToken ct);

    Task RevokeAsync(Guid tenantId, Guid actorId, CancellationToken ct);

    /// <summary>Records the locations a read of the profile found; a location whose digest changed moves to the next version.</summary>
    Task<GoogleConnectionFacts> RecordLocationsAsync(
        Guid tenantId,
        IReadOnlyList<GoogleLocationInput> locations,
        CancellationToken ct
    );
}

/// <summary>
/// The Google connector family behind the custody component. The refresh token is written to the vault under
/// <c>customer-connection-{id}</c> and never reaches a response, a log line, an exception message or the store. While
/// <c>Google:CustodyDecided</c> is off or absent nothing is stored and the connect flow refuses (WC217-R030).
/// </summary>
public sealed partial class GoogleConnectionService(
    IGoogleConnectionStore store,
    ISecretVault vault,
    IProviderCredentialResolver appCredentials,
    IGoogleOAuthClient oauth,
    GoogleOptions options,
    TimeProvider clock,
    ILogger<GoogleConnectionService> logger
) : IGoogleConnectionService, IGoogleProfileConnection
{
    public const string Provider = "google";
    public static readonly TimeSpan TestingTokenLifetime = TimeSpan.FromDays(7);
    private const int MaximumLiveStates = 10;

    [GeneratedRegex("^[A-Za-z0-9_-]{32,128}$")]
    private static partial Regex StatePattern();

    [GeneratedRegex("^[^\\s\\p{C}]{1,2048}$")]
    private static partial Regex CodePattern();

    public async Task<ProviderConnectionStart> StartAsync(
        Guid tenantId,
        Guid actorId,
        string scopeGroup,
        CancellationToken ct
    )
    {
        RequireCustodyDecision();
        if (!GoogleScopeGroups.IsKnown(scopeGroup))
            throw new ProviderConnectionException(
                400,
                "CONNECTION_INVALID",
                "That Google permission is not one we ask for."
            );
        var redirect = options.ValidRedirect ?? throw NotConfigured();
        var (clientId, _) = await AppAsync(ct);
        var now = clock.GetUtcNow();
        if (await store.CountLiveStatesAsync(tenantId, actorId, now, ct) >= MaximumLiveStates)
            throw new ProviderConnectionException(
                429,
                "CONNECTION_TOO_MANY_ATTEMPTS",
                "Too many connection attempts are in progress. Try again in a few minutes."
            );
        var state = Base64Url(RandomNumberGenerator.GetBytes(32));
        var expires = now + ProviderConnectionService.StateLifetime;
        await store.AddStateAsync(
            new GoogleOAuthState(Digest(state), tenantId, actorId, scopeGroup, now, expires),
            ct
        );
        return new ProviderConnectionStart(
            options.AuthorizationUrl(clientId, state, scopeGroup, redirect).ToString(),
            expires
        );
    }

    public async Task<GoogleConnectionFacts> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    )
    {
        RequireCustodyDecision();
        if (
            request.State is null
            || request.Code is null
            || !StatePattern().IsMatch(request.State)
            || !CodePattern().IsMatch(request.Code)
        )
            throw new ProviderConnectionException(
                400,
                "CONNECTION_INVALID",
                "The authorization response is not valid."
            );
        var redirect = options.ValidRedirect ?? throw NotConfigured();
        var now = clock.GetUtcNow();
        // The state is consumed before anything else so a replay, a wrong tenant or a wrong actor can never succeed.
        _ =
            await store.ConsumeStateAsync(Digest(request.State), tenantId, actorId, now, ct)
            ?? throw new ProviderConnectionException(
                400,
                "CONNECTION_STATE_INVALID",
                "The connection attempt is invalid or has expired. Start again."
            );

        var (clientId, clientSecret) = await AppAsync(ct);
        GoogleGrant grant;
        try
        {
            grant = await oauth.ExchangeCodeAsync(
                clientId,
                clientSecret,
                redirect.ToString(),
                request.Code,
                ct
            );
        }
        catch (GoogleOAuthException failure)
        {
            throw Translate(failure);
        }

        // Without a refresh token the access would end within the hour, so it is refused rather than kept.
        if (string.IsNullOrEmpty(grant.RefreshToken))
            throw new ProviderConnectionException(
                400,
                "CONNECTION_NO_LASTING_ACCESS",
                "Google did not give lasting access, so the connection was not made."
            );
        var groups = GoogleScopeGroups.GroupsOf(grant.GrantedScopes);
        if (groups.Count == 0)
            throw new ProviderConnectionException(
                400,
                "CONNECTION_SCOPE_NOT_GRANTED",
                "No Google permission was given, so the connection was not made."
            );

        var existing = await store.FindActiveAsync(tenantId, ct);
        var connectionId = existing?.ConnectionId ?? Guid.NewGuid();
        var secretName = ProviderSecretNames.ForConnection(connectionId);
        string version;
        try
        {
            version = await vault.SetSecretAsync(
                secretName,
                JsonSerializer.Serialize(new { refreshToken = grant.RefreshToken }),
                ct
            );
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }

        // A testing-mode grant ends after 7 days (fact 10), so it is recorded with that end and reads NEEDS_REPAIR after it.
        DateTimeOffset? expiresAt = groups.Any(group =>
            options.ReviewStatusOf(group) == GoogleReviewStatuses.TestingOnly
        )
            ? now + TestingTokenLifetime
            : null;
        var record = new GoogleConnectionRecord(
            connectionId,
            tenantId,
            grant.AccountId,
            Cut(grant.AccountName, 200),
            groups,
            CustomerConnectionStatuses.Connected,
            secretName,
            version,
            now,
            null,
            expiresAt,
            null,
            existing?.Locations ?? [],
            actorId
        );
        await store.SaveAsync(record, ct);
        logger.LogInformation(
            "Google connection {Outcome}: tenant={TenantId} connection={ConnectionId} actor={ActorId} groups={Groups}",
            existing is null ? "connected" : "reconnected",
            tenantId,
            connectionId,
            actorId,
            string.Join(',', groups)
        );
        return Facts(record, now);
    }

    public async Task<GoogleCheckOutcome> VerifyAsync(Guid tenantId, CancellationToken ct)
    {
        // No live Google token is read or used before the custody decision.
        if (!options.CustodyDecided)
            return GoogleCheckOutcome.Skipped;
        var record = await store.FindActiveAsync(tenantId, ct);
        if (record is null || record.Status == CustomerConnectionStatuses.NeedsRepair)
            return GoogleCheckOutcome.Skipped;

        var refresh = await ReadRefreshTokenAsync(record, ct);
        if (refresh is null)
        {
            await MarkNeedsRepairAsync(tenantId, record.ConnectionId, ct);
            return GoogleCheckOutcome.NeedsRepair;
        }
        var (clientId, clientSecret) = await AppAsync(ct);
        try
        {
            await oauth.VerifyRefreshAsync(clientId, clientSecret, refresh, ct);
        }
        catch (GoogleOAuthException failure)
            when (failure.Failure == GoogleOAuthFailure.InvalidGrant)
        {
            await MarkNeedsRepairAsync(tenantId, record.ConnectionId, ct);
            return GoogleCheckOutcome.NeedsRepair;
        }
        catch (GoogleOAuthException)
        {
            await store.SaveAsync(record with { LastFailureCode = "PROVIDER_UNAVAILABLE" }, ct);
            return GoogleCheckOutcome.Unavailable;
        }
        await store.SaveAsync(
            record with
            {
                LastVerifiedAt = clock.GetUtcNow(),
                LastFailureCode = null,
            },
            ct
        );
        return GoogleCheckOutcome.Healthy;
    }

    public async Task RevokeAsync(Guid tenantId, Guid actorId, CancellationToken ct)
    {
        var record = await store.FindActiveAsync(tenantId, ct);
        if (record is null)
            return;
        // Withdrawing the grant at Google is best effort: the secret is deleted either way.
        if (await ReadRefreshTokenAsync(record, ct) is { } refresh)
            try
            {
                await oauth.RevokeAsync(refresh, ct);
            }
            catch (GoogleOAuthException)
            {
                logger.LogWarning("Google did not confirm the withdrawal of a grant.");
            }
        try
        {
            await vault.DeleteSecretAsync(record.SecretName, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }
        await store.SaveAsync(record with { Status = CustomerConnectionStatuses.Revoked }, ct);
        logger.LogInformation(
            "Google connection revoked: tenant={TenantId} connection={ConnectionId} actor={ActorId}",
            tenantId,
            record.ConnectionId,
            actorId
        );
    }

    public async Task<GoogleConnectionFacts> RecordLocationsAsync(
        Guid tenantId,
        IReadOnlyList<GoogleLocationInput> locations,
        CancellationToken ct
    )
    {
        var record =
            await store.FindActiveAsync(tenantId, ct)
            ?? throw new ProviderConnectionException(
                404,
                "CONNECTION_NOT_FOUND",
                "The connection was not found."
            );
        var previous = record.Locations.ToDictionary(l => l.Ref, StringComparer.Ordinal);
        var next = new List<GoogleLocationRef>();
        foreach (var input in locations.DistinctBy(l => l.Ref, StringComparer.Ordinal))
        {
            next.Add(
                previous.TryGetValue(input.Ref, out var known)
                    ? known.ContentDigest == input.ContentDigest
                        ? known
                        : known with
                        {
                            Version = known.Version + 1,
                            ContentDigest = input.ContentDigest,
                        }
                    : new GoogleLocationRef(input.Ref, 1, input.ContentDigest)
            );
        }
        var updated = record with { Locations = next };
        await store.SaveAsync(updated, ct);
        return Facts(updated, clock.GetUtcNow());
    }

    public async Task<GoogleConnectionFacts?> GetFactsAsync(Guid tenantId, CancellationToken ct) =>
        await store.FindActiveAsync(tenantId, ct) is { } record
            ? Facts(record, clock.GetUtcNow())
            : null;

    public async Task MarkNeedsRepairAsync(Guid tenantId, Guid connectionId, CancellationToken ct)
    {
        var record = await store.FindActiveAsync(tenantId, ct);
        if (
            record is null
            || record.ConnectionId != connectionId
            || record.Status == CustomerConnectionStatuses.NeedsRepair
        )
            return;
        await store.SaveAsync(
            record with
            {
                Status = CustomerConnectionStatuses.NeedsRepair,
                LastFailureCode = "invalid_grant",
            },
            ct
        );
    }

    private GoogleConnectionFacts Facts(GoogleConnectionRecord record, DateTimeOffset now) =>
        new(
            record.ConnectionId,
            GoogleConnectionFacts.ConnectorName,
            record.Status,
            ConnectionHealthDeriver.Derive(
                record.Status,
                record.ConnectedAt,
                record.LastVerifiedAt,
                record.ExpiresAt,
                record.LastFailureCode,
                now
            ),
            record.AccountId,
            record.AccountName,
            record.ScopeGroups,
            record.ScopeGroups.ToDictionary(group => group, options.ReviewStatusOf),
            options.BusinessProfileApiAccess,
            record.Locations,
            record.LastVerifiedAt,
            record.ExpiresAt
        );

    private void RequireCustodyDecision()
    {
        if (!options.CustodyDecided)
            throw new ProviderConnectionException(
                409,
                GoogleCodes.CustodyNotDecided,
                "Google cannot be connected yet."
            );
    }

    private async Task<string?> ReadRefreshTokenAsync(
        GoogleConnectionRecord record,
        CancellationToken ct
    )
    {
        string? value;
        try
        {
            value = await vault.GetSecretAsync(record.SecretName, record.SecretVersion, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }
        try
        {
            using var document = JsonDocument.Parse(value ?? string.Empty);
            return
                document.RootElement.ValueKind == JsonValueKind.Object
                && document.RootElement.TryGetProperty("refreshToken", out var token)
                && token.GetString() is { Length: > 0 } text
                ? text
                : null;
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private async Task<(string ClientId, string ClientSecret)> AppAsync(CancellationToken ct)
    {
        var resolved = await appCredentials.ResolveAsync(Provider, ct);
        if (resolved is null)
            throw NotConfigured();
        string? value;
        try
        {
            value = await vault.GetSecretAsync(resolved.SecretName, resolved.SecretVersion, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }
        return SocialApp.Parse(value) is { } app
            ? (app.ClientId, app.ClientSecret)
            : throw NotConfigured();
    }

    private static ProviderConnectionException Translate(GoogleOAuthException failure) =>
        failure.Failure switch
        {
            GoogleOAuthFailure.Unavailable => new ProviderConnectionException(
                503,
                "CONNECTION_PROVIDER_UNAVAILABLE",
                "Google could not be reached. Try again shortly."
            ),
            GoogleOAuthFailure.NotConfigured => NotConfigured(),
            GoogleOAuthFailure.InvalidGrant => new ProviderConnectionException(
                400,
                "CONNECTION_AUTHORIZATION_REFUSED",
                "Google refused the authorization."
            ),
            _ => new ProviderConnectionException(
                502,
                "CONNECTION_AUTHORIZATION_REFUSED",
                "Google did not accept the request."
            ),
        };

    private static ProviderConnectionException NotConfigured() =>
        new(503, "CONNECTION_PROVIDER_NOT_CONFIGURED", "Google connections are not configured.");

    private static ProviderConnectionException VaultUnavailable() =>
        new(
            503,
            "CONNECTION_VAULT_UNAVAILABLE",
            "The secure store is unavailable. Try again shortly."
        );

    private static string Cut(string value, int length) =>
        value.Length <= length ? value : value[..length];

    private static string Digest(string state) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(state)));

    private static string Base64Url(byte[] value) =>
        Convert.ToBase64String(value).TrimEnd('=').Replace('+', '-').Replace('/', '_');
}

// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R003, WC199-R004, WC199-R005, WC199-R006, WC199-R008, WC199-R015, WC199-R016
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed record YouTubeVideoView(
    string VideoId,
    string Title,
    string Excerpt,
    DateTimeOffset? PublishedAt,
    long? Views,
    long? Likes,
    long? Comments
);

public sealed record YouTubeTestResult(
    Guid ConnectionId,
    string ChannelName,
    DateTimeOffset VerifiedAt,
    IReadOnlyList<YouTubeVideoView> Videos
);

public interface IYouTubeConnectionService
{
    Task<ProviderConnectionStart> StartAsync(Guid tenantId, Guid actorId, CancellationToken ct);

    Task<ProviderConnectionSummary> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    );

    Task<YouTubeTestResult> TestAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        CancellationToken ct
    );

    Task DisconnectAsync(Guid tenantId, Guid actorId, Guid connectionId, CancellationToken ct);
}

/// <summary>
/// A customer's YouTube channel connection. Google's refresh token is written to Key Vault under
/// customer-connection-{id} and read back only inside a call to Google; the short-lived access token is never kept.
/// Nothing in a response, log line, exception message or database row carries a token or the client secret.
/// </summary>
public sealed partial class YouTubeConnectionService(
    IDbContextFactory<CustomerConnectionsDbContext> dbFactory,
    ISecretVault vault,
    IProviderCredentialResolver appCredentials,
    IYouTubeClient youtube,
    IProviderConnectionService connections,
    YouTubeConnectionOptions options,
    TimeProvider clock,
    ILogger<YouTubeConnectionService> logger
) : IYouTubeConnectionService
{
    public const string YouTubeProvider = "youtube";
    private const int MaximumLiveStates = 10;

    [GeneratedRegex("^[A-Za-z0-9_-]{32,128}$")]
    private static partial Regex StatePattern();

    [GeneratedRegex("^[^\\s\\p{C}]{1,2048}$")]
    private static partial Regex CodePattern();

    public async Task<ProviderConnectionStart> StartAsync(
        Guid tenantId,
        Guid actorId,
        CancellationToken ct
    )
    {
        if (options.RedirectUriValue is null)
            throw NotConfigured();
        var (clientId, _) = await ClientAsync(ct);
        var now = clock.GetUtcNow();
        var state = Base64Url(RandomNumberGenerator.GetBytes(32));
        var expires = now + ProviderConnectionService.StateLifetime;
        await InTenantAsync(
            tenantId,
            async db =>
            {
                var live = await db.States.CountAsync(
                    s =>
                        s.TenantId == tenantId
                        && s.ActorId == actorId
                        && s.ConsumedAt == null
                        && s.ExpiresAt > now,
                    ct
                );
                if (live >= MaximumLiveStates)
                    throw new ProviderConnectionException(
                        429,
                        "CONNECTION_TOO_MANY_ATTEMPTS",
                        "Too many connection attempts are in progress. Try again in a few minutes."
                    );
                db.States.Add(
                    new ProviderConnectionState
                    {
                        StateHash = Digest(state),
                        TenantId = tenantId,
                        ActorId = actorId,
                        Provider = YouTubeProvider,
                        CreatedAt = now,
                        ExpiresAt = expires,
                    }
                );
                await db.SaveChangesAsync(ct);
                return true;
            },
            ct
        );
        return new ProviderConnectionStart(
            options.AuthorizationUrl(clientId, state).ToString(),
            expires
        );
    }

    public async Task<ProviderConnectionSummary> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    )
    {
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
        var redirect = options.RedirectUriValue ?? throw NotConfigured();
        var now = clock.GetUtcNow();
        var hash = Digest(request.State);
        // The state is consumed before anything else so a replay, a wrong tenant or a wrong actor can never succeed.
        var consumed = await InTenantAsync(
            tenantId,
            db =>
                db.States.Where(s =>
                        s.StateHash == hash
                        && s.TenantId == tenantId
                        && s.ActorId == actorId
                        && s.Provider == YouTubeProvider
                        && s.ConsumedAt == null
                        && s.ExpiresAt > now
                    )
                    .ExecuteUpdateAsync(set => set.SetProperty(s => s.ConsumedAt, now), ct),
            ct
        );
        if (consumed != 1)
            throw new ProviderConnectionException(
                400,
                "CONNECTION_STATE_INVALID",
                "The connection attempt is invalid or has expired. Start again."
            );

        var (clientId, clientSecret) = await ClientAsync(ct);
        YouTubeChannel channel;
        string refreshToken;
        try
        {
            var tokens = await youtube.ExchangeCodeAsync(
                clientId,
                clientSecret,
                redirect.ToString(),
                request.Code,
                ct
            );
            refreshToken =
                tokens.RefreshToken
                ?? throw new ProviderConnectionException(
                    400,
                    "CONNECTION_NO_LASTING_ACCESS",
                    "Google did not give lasting access. Connect again and allow access when asked."
                );
            channel = await youtube.GetOwnChannelAsync(tokens.AccessToken, ct);
        }
        catch (YouTubeApiException failure)
        {
            throw Translate(failure, "CONNECTION_AUTHORIZATION_REFUSED");
        }

        var existingId = await InTenantAsync(
            tenantId,
            db =>
                db.Connections.AsNoTracking()
                    .Where(c =>
                        c.TenantId == tenantId
                        && c.Provider == YouTubeProvider
                        && c.AccountId == channel.Id
                        && c.Status != CustomerConnectionStatuses.Revoked
                    )
                    .Select(c => (Guid?)c.Id)
                    .SingleOrDefaultAsync(ct),
            ct
        );
        var connectionId = existingId ?? Guid.NewGuid();
        var secretName = ProviderSecretNames.ForConnection(connectionId);
        string version;
        try
        {
            version = await vault.SetSecretAsync(
                secretName,
                JsonSerializer.Serialize(new { refreshToken }),
                ct
            );
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }

        try
        {
            var summary = await InTenantAsync(
                tenantId,
                async db =>
                {
                    var row = existingId is null
                        ? null
                        : await db.Connections.SingleOrDefaultAsync(
                            c => c.Id == connectionId && c.TenantId == tenantId,
                            ct
                        );
                    if (row is null)
                    {
                        row = new CustomerProviderConnection
                        {
                            Id = connectionId,
                            TenantId = tenantId,
                            Provider = YouTubeProvider,
                            AccountId = channel.Id,
                            SecretName = secretName,
                        };
                        db.Connections.Add(row);
                    }
                    row.Status = CustomerConnectionStatuses.Connected;
                    row.AccountName = channel.Title;
                    row.Scopes = [.. YouTubeConnectionOptions.Scopes];
                    row.SecretVersion = version;
                    row.ExpiresAt = null;
                    row.ConnectedAt = now;
                    row.RevokedAt = null;
                    row.CreatedBy = actorId;
                    await db.SaveChangesAsync(ct);
                    return Summary(row);
                },
                ct
            );
            logger.LogInformation(
                "YouTube connection {Outcome}: tenant={TenantId} connection={ConnectionId} actor={ActorId}",
                existingId is null ? "connected" : "reconnected",
                tenantId,
                connectionId,
                actorId
            );
            return summary;
        }
        catch (DbUpdateException failure)
            when (failure.InnerException
                    is PostgresException { SqlState: PostgresErrorCodes.UniqueViolation }
            )
        {
            if (existingId is null)
                await TryDeleteAsync(secretName);
            throw new ProviderConnectionException(
                409,
                "CONNECTION_CONFLICT",
                "This channel is already being connected. Try again."
            );
        }
    }

    public async Task<YouTubeTestResult> TestAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        CancellationToken ct
    )
    {
        var connection = await FindAsync(tenantId, connectionId, ct);
        switch (connection.Status)
        {
            case CustomerConnectionStatuses.Revoked:
                throw new ProviderConnectionException(
                    409,
                    "CONNECTION_REVOKED",
                    "This connection has been revoked."
                );
            case CustomerConnectionStatuses.NeedsRepair:
                throw NeedsRepair();
        }
        var refreshToken = await ReadRefreshTokenAsync(connection, ct);
        if (refreshToken is null)
        {
            await MarkNeedsRepairAsync(tenantId, connectionId, ct);
            throw NeedsRepair();
        }

        var (clientId, clientSecret) = await ClientAsync(ct);
        IReadOnlyList<YouTubeVideo> videos;
        YouTubeChannel channel;
        try
        {
            var accessToken = await youtube.RefreshAccessTokenAsync(
                clientId,
                clientSecret,
                refreshToken,
                ct
            );
            channel = await youtube.GetOwnChannelAsync(accessToken, ct);
            videos = await youtube.GetLatestVideosAsync(
                accessToken,
                channel.UploadsPlaylistId,
                YouTubeConnectionOptions.LatestVideoCount,
                ct
            );
        }
        catch (YouTubeApiException failure) when (failure.Failure == YouTubeFailure.AuthRejected)
        {
            await MarkNeedsRepairAsync(tenantId, connectionId, ct);
            throw NeedsRepair();
        }
        catch (YouTubeApiException failure)
        {
            throw Translate(failure, "CONNECTION_READ_REFUSED");
        }

        var verifiedAt = clock.GetUtcNow();
        await InTenantAsync(
            tenantId,
            db =>
                db.Connections.Where(c => c.Id == connectionId && c.TenantId == tenantId)
                    .ExecuteUpdateAsync(
                        set => set.SetProperty(c => c.LastVerifiedAt, verifiedAt),
                        ct
                    ),
            ct
        );
        logger.LogInformation(
            "YouTube connection verified: tenant={TenantId} connection={ConnectionId} actor={ActorId} videos={Count}",
            tenantId,
            connectionId,
            actorId,
            videos.Count
        );
        return new YouTubeTestResult(
            connectionId,
            channel.Title,
            verifiedAt,
            [
                .. videos.Select(v => new YouTubeVideoView(
                    v.VideoId,
                    v.Title,
                    v.Excerpt,
                    v.PublishedAt,
                    v.Views,
                    v.Likes,
                    v.Comments
                )),
            ]
        );
    }

    public async Task DisconnectAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        CancellationToken ct
    )
    {
        var connection = await FindAsync(tenantId, connectionId, ct);
        if (connection.Status != CustomerConnectionStatuses.Revoked)
        {
            // Asking Google to withdraw the grant is best effort: the secret is deleted either way.
            var refreshToken = await ReadRefreshTokenAsync(connection, ct);
            if (refreshToken is not null)
                try
                {
                    await youtube.RevokeAsync(refreshToken, ct);
                }
                catch (YouTubeApiException)
                {
                    logger.LogWarning("Google did not confirm the withdrawal of a YouTube grant.");
                }
        }
        await connections.RevokeAsync(tenantId, actorId, connectionId, ct);
    }

    private async Task<string?> ReadRefreshTokenAsync(
        CustomerProviderConnection connection,
        CancellationToken ct
    )
    {
        string? value;
        try
        {
            value = await vault.GetSecretAsync(connection.SecretName, connection.SecretVersion, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }
        if (string.IsNullOrEmpty(value))
            return null;
        try
        {
            using var document = JsonDocument.Parse(value);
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

    private async Task<CustomerProviderConnection> FindAsync(
        Guid tenantId,
        Guid connectionId,
        CancellationToken ct
    ) =>
        await InTenantAsync(
            tenantId,
            db =>
                db.Connections.AsNoTracking()
                    .SingleOrDefaultAsync(
                        c =>
                            c.Id == connectionId
                            && c.TenantId == tenantId
                            && c.Provider == YouTubeProvider,
                        ct
                    ),
            ct
        )
        ?? throw new ProviderConnectionException(
            404,
            "CONNECTION_NOT_FOUND",
            "The connection was not found."
        );

    private Task MarkNeedsRepairAsync(Guid tenantId, Guid connectionId, CancellationToken ct) =>
        InTenantAsync(
            tenantId,
            db =>
                db.Connections.Where(c =>
                        c.Id == connectionId
                        && c.TenantId == tenantId
                        && c.Status == CustomerConnectionStatuses.Connected
                    )
                    .ExecuteUpdateAsync(
                        set =>
                            set.SetProperty(c => c.Status, CustomerConnectionStatuses.NeedsRepair),
                        ct
                    ),
            ct
        );

    private async Task<(string ClientId, string ClientSecret)> ClientAsync(CancellationToken ct)
    {
        var resolved = await appCredentials.ResolveAsync(YouTubeProvider, ct);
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
        try
        {
            using var document = JsonDocument.Parse(value ?? string.Empty);
            var root = document.RootElement;
            if (
                root.ValueKind == JsonValueKind.Object
                && root.TryGetProperty("clientId", out var id)
                && id.GetString() is { Length: > 0 } clientId
                && root.TryGetProperty("clientSecret", out var secret)
                && secret.GetString() is { Length: > 0 } clientSecret
            )
                return (clientId, clientSecret);
        }
        catch (JsonException) { }
        throw NotConfigured();
    }

    private async Task TryDeleteAsync(string secretName)
    {
        try
        {
            await vault.DeleteSecretAsync(secretName, CancellationToken.None);
        }
        catch (ProviderSecretStoreException)
        {
            logger.LogWarning("An orphaned customer connection secret could not be removed.");
        }
    }

    private async Task<T> InTenantAsync<T>(
        Guid tenantId,
        Func<CustomerConnectionsDbContext, Task<T>> work,
        CancellationToken ct
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT set_config('app.current_tenant_id', {tenantId.ToString("D")}, true)",
            ct
        );
        var result = await work(db);
        await transaction.CommitAsync(ct);
        return result;
    }

    private static ProviderConnectionException Translate(
        YouTubeApiException failure,
        string refused
    ) =>
        failure.Failure switch
        {
            YouTubeFailure.Unavailable => new ProviderConnectionException(
                503,
                "CONNECTION_PROVIDER_UNAVAILABLE",
                "Google could not be reached. Try again shortly."
            ),
            YouTubeFailure.AuthRejected => new ProviderConnectionException(
                400,
                refused,
                "Google refused the authorization."
            ),
            _ => new ProviderConnectionException(
                502,
                refused,
                "Google did not accept the request."
            ),
        };

    private static ProviderConnectionException NeedsRepair() =>
        new(
            409,
            "CONNECTION_NEEDS_REPAIR",
            "Google no longer accepts this connection. Reconnect it to continue."
        );

    private static ProviderConnectionException NotConfigured() =>
        new(503, "CONNECTION_PROVIDER_NOT_CONFIGURED", "YouTube connections are not configured.");

    private static ProviderConnectionException VaultUnavailable() =>
        new(
            503,
            "CONNECTION_VAULT_UNAVAILABLE",
            "The secure store is unavailable. Try again shortly."
        );

    private static ProviderConnectionSummary Summary(CustomerProviderConnection row) =>
        new(
            row.Id,
            row.Provider,
            row.Status,
            row.AccountName,
            row.AccountId,
            row.Scopes,
            row.ExpiresAt,
            row.ConnectedAt,
            row.LastVerifiedAt
        );

    private static string Digest(string state) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(state)));

    private static string Base64Url(byte[] value) =>
        Convert.ToBase64String(value).TrimEnd('=').Replace('+', '-').Replace('/', '_');
}

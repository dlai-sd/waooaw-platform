// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R001, WC199-R002, WC199-R003, WC199-R004, WC199-R005, WC199-R006, WC199-R007, WC199-R008, WC199-R009, WC199-R010
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R017
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Connections;

namespace Waooaw.BusinessPlatform.Services;

public sealed record SocialPlatformView(
    string Platform,
    string DisplayName,
    string ConnectRoute,
    bool Offered,
    bool Configured,
    IReadOnlyList<string> Capabilities
);

public sealed record SocialPostView(
    string PostId,
    string Title,
    string Excerpt,
    DateTimeOffset? PublishedAt,
    long? Views,
    long? Likes,
    long? Comments,
    long? Shares
);

public sealed record SocialTestResult(
    Guid ConnectionId,
    string Platform,
    string AccountName,
    DateTimeOffset VerifiedAt,
    IReadOnlyList<SocialPostView> Posts
);

public sealed record SocialSnapshotView(
    Guid ConnectionId,
    string Platform,
    SocialPostView Post,
    DateTimeOffset FetchedAt
);

public enum SocialCheckOutcome
{
    Skipped,
    Healthy,
    Renewed,
    Expiring,
    NeedsRepair,
    Unavailable,
}

public sealed record SocialCheckResult(
    Guid TenantId,
    Guid ConnectionId,
    string Platform,
    SocialCheckOutcome Outcome
);

public interface ISocialConnectionService
{
    Task<IReadOnlyList<SocialPlatformView>> PlatformsAsync(CancellationToken ct);

    Task<ProviderConnectionStart> StartAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        CancellationToken ct
    );

    Task<ProviderConnectionSummary> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    );

    Task<SocialTestResult> TestAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        Guid connectionId,
        CancellationToken ct
    );

    Task DisconnectAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        Guid connectionId,
        CancellationToken ct
    );

    /// <summary>Renews the access when it is close to ending and runs a light read; a refusal sets NEEDS_REPAIR (WC199-R007).</summary>
    Task<SocialCheckResult> CheckAsync(Guid tenantId, Guid connectionId, CancellationToken ct);

    /// <summary>Posts through the adapter with an idempotency key; approval and Emergency Stop are decided by the caller.</summary>
    Task<ProviderConnectionPublishResult> PublishAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        string message,
        CancellationToken ct
    );

    /// <summary>The newest normalized numbers per post, for the agent's performance digests (WC199-R010).</summary>
    Task<IReadOnlyList<SocialSnapshotView>> LatestSnapshotsAsync(
        Guid tenantId,
        CancellationToken ct
    );
}

/// <summary>
/// One lifecycle for every platform: connect, test, verify again, renew, check, post and disconnect. Everything
/// platform-specific lives in an adapter. A secret is read from Key Vault only inside the call that needs it, and is
/// never returned, logged, stored in the database or shown to the agent or a model (WC199-R003).
/// </summary>
public sealed partial class SocialConnectionService(
    SocialCallLedger ledger,
    ISecretVault vault,
    IProviderCredentialResolver appCredentials,
    SocialPlatformRegistry registry,
    IProviderConnectionService connections,
    SocialConnectionOptions options,
    TimeProvider clock,
    ILogger<SocialConnectionService> logger,
    ConnectionEventOptions? events = null
) : ISocialConnectionService
{
    private const int MaximumLiveStates = 10;
    private const int MaximumMessageLength = 2000;
    private static readonly TimeSpan ExpiryWarning = TimeSpan.FromDays(7);

    [GeneratedRegex("^[A-Za-z0-9_-]{32,128}$")]
    private static partial Regex StatePattern();

    [GeneratedRegex("^[^\\s\\p{C}]{1,2048}$")]
    private static partial Regex CodePattern();

    public async Task<IReadOnlyList<SocialPlatformView>> PlatformsAsync(CancellationToken ct)
    {
        var views = new List<SocialPlatformView>();
        foreach (var adapter in registry.All)
        {
            var configured =
                adapter.Capabilities.Contains(SocialCapability.Connect)
                && await appCredentials.ResolveAsync(adapter.Provider, ct) is not null
                && (
                    adapter.Provider == ProviderConnectionService.MetaProvider
                    || adapter.RedirectUri is not null
                );
            views.Add(
                new SocialPlatformView(
                    adapter.Platform,
                    adapter.DisplayName,
                    adapter.Provider == ProviderConnectionService.MetaProvider
                        ? "meta"
                        : adapter.Platform,
                    adapter.Offered,
                    configured,
                    [.. adapter.Capabilities.Select(c => c.ToString().ToLowerInvariant()).Order()]
                )
            );
        }
        return views;
    }

    public async Task<ProviderConnectionStart> StartAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        CancellationToken ct
    )
    {
        var adapter = Adapter(platform, SocialCapability.Connect);
        if (adapter.Provider == ProviderConnectionService.MetaProvider)
            return await connections.StartMetaAsync(tenantId, actorId, ct);
        if (!adapter.Offered)
            throw new ProviderConnectionException(
                409,
                "CONNECTION_NOT_OFFERED",
                $"{adapter.DisplayName} is not available to connect yet."
            );
        var app = await AppAsync(adapter, required: true, ct);
        var now = clock.GetUtcNow();
        var state = Base64Url(RandomNumberGenerator.GetBytes(32));
        var expires = now + ProviderConnectionService.StateLifetime;
        var url = adapter.AuthorizationUrl(app!, state);
        await ledger.InTenantAsync(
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
                        Provider = adapter.Provider,
                        CreatedAt = now,
                        ExpiresAt = expires,
                    }
                );
                await db.SaveChangesAsync(ct);
                return true;
            },
            ct
        );
        return new ProviderConnectionStart(url.ToString(), expires);
    }

    public async Task<ProviderConnectionSummary> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    )
    {
        var adapter = Adapter(platform, SocialCapability.Connect);
        if (adapter.Provider == ProviderConnectionService.MetaProvider)
            return await connections.CompleteMetaAsync(tenantId, actorId, request, ct);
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
        var now = clock.GetUtcNow();
        var hash = Digest(request.State);
        // The state is consumed before anything else so a replay, a wrong tenant or a wrong actor can never succeed.
        var consumed = await ledger.InTenantAsync(
            tenantId,
            db =>
                db.States.Where(s =>
                        s.StateHash == hash
                        && s.TenantId == tenantId
                        && s.ActorId == actorId
                        && s.Provider == adapter.Provider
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

        var app = await AppAsync(adapter, required: true, ct);
        SocialGrant grant;
        try
        {
            grant = await adapter.ExchangeAsync(app!, request.Code, ct);
        }
        catch (SocialPlatformException failure)
        {
            await ledger.RecordAsync(
                tenantId,
                null,
                adapter.Platform,
                SocialCallOperations.Connect,
                SocialCallOutcomes.Failed,
                FailureCode(failure.Failure),
                null,
                null,
                ct
            );
            throw Translate(failure, adapter, "CONNECTION_AUTHORIZATION_REFUSED");
        }

        var existingId = await ledger.InTenantAsync(
            tenantId,
            db =>
                db.Connections.AsNoTracking()
                    .Where(c =>
                        c.TenantId == tenantId
                        && c.Provider == adapter.Provider
                        && c.AccountId == grant.Account.Id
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
            version = await vault.SetSecretAsync(secretName, grant.Credential, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }

        try
        {
            var summary = await ledger.InTenantAsync(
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
                            Provider = adapter.Provider,
                            AccountId = grant.Account.Id,
                            SecretName = secretName,
                        };
                        db.Connections.Add(row);
                    }
                    row.Status = CustomerConnectionStatuses.Connected;
                    row.AccountName = Cut(grant.Account.Name, 200);
                    row.Scopes = [.. grant.Scopes];
                    row.SecretVersion = version;
                    row.ExpiresAt = grant.ExpiresAt;
                    row.ConnectedAt = now;
                    row.RevokedAt = null;
                    row.CreatedBy = actorId;
                    row.LastFailureCode = null;
                    await db.SaveChangesAsync(ct);
                    return Summary(row);
                },
                ct
            );
            await ledger.RecordAsync(
                tenantId,
                connectionId,
                adapter.Platform,
                SocialCallOperations.Connect,
                SocialCallOutcomes.Ok,
                null,
                null,
                null,
                ct
            );
            logger.LogInformation(
                "Social connection {Outcome}: platform={Platform} tenant={TenantId} connection={ConnectionId} actor={ActorId}",
                existingId is null ? "connected" : "reconnected",
                adapter.Platform,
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
                "This account is already being connected. Try again."
            );
        }
    }

    public async Task<SocialTestResult> TestAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        Guid connectionId,
        CancellationToken ct
    )
    {
        var adapter = Adapter(platform, SocialCapability.ReadPosts);
        var connection = await FindAsync(tenantId, connectionId, adapter, ct);
        RequireUsable(connection);
        await ledger.RequireBudgetAsync(
            tenantId,
            connectionId,
            adapter.Platform,
            adapter.DisplayName,
            adapter.DailyCallBudget,
            ct
        );
        var read = await ReadAsync(
            tenantId,
            connection,
            adapter,
            SocialCallOperations.Read,
            options.LatestPostCount,
            ct
        );
        var verifiedAt = clock.GetUtcNow();
        await UpdateAsync(
            tenantId,
            connectionId,
            row =>
            {
                row.LastVerifiedAt = verifiedAt;
                row.LastCheckedAt = verifiedAt;
                row.LastFailureCode = null;
                if (row.Status == CustomerConnectionStatuses.NeedsRepair)
                    row.Status = CustomerConnectionStatuses.Connected;
            },
            ct
        );
        logger.LogInformation(
            "Social connection verified: platform={Platform} tenant={TenantId} connection={ConnectionId} actor={ActorId} posts={Count}",
            adapter.Platform,
            tenantId,
            connectionId,
            actorId,
            read.Count
        );
        return new SocialTestResult(
            connectionId,
            adapter.Platform,
            connection.AccountName,
            verifiedAt,
            [.. read.Select(View)]
        );
    }

    public async Task DisconnectAsync(
        Guid tenantId,
        Guid actorId,
        string platform,
        Guid connectionId,
        CancellationToken ct
    )
    {
        var adapter = Adapter(platform, null);
        var connection = await FindAsync(tenantId, connectionId, adapter, ct);
        if (
            connection.Status != CustomerConnectionStatuses.Revoked
            && adapter.Capabilities.Contains(SocialCapability.Revoke)
        )
        {
            // Asking the provider to withdraw the grant is best effort: the secret is deleted either way.
            var credential = await ReadCredentialAsync(connection, ct);
            if (credential is not null)
                try
                {
                    await adapter.RevokeAsync(await AppAsync(adapter, false, ct), credential, ct);
                }
                catch (SocialPlatformException)
                {
                    logger.LogWarning(
                        "{Platform} did not confirm the withdrawal of a grant.",
                        adapter.Platform
                    );
                }
        }
        await connections.RevokeAsync(tenantId, actorId, connectionId, ct);
        await ledger.RecordAsync(
            tenantId,
            connectionId,
            adapter.Platform,
            SocialCallOperations.Revoke,
            SocialCallOutcomes.Ok,
            null,
            null,
            null,
            ct
        );
    }

    public async Task<SocialCheckResult> CheckAsync(
        Guid tenantId,
        Guid connectionId,
        CancellationToken ct
    )
    {
        var connection = await ledger.InTenantAsync(
            tenantId,
            db =>
                db.Connections.AsNoTracking()
                    .SingleOrDefaultAsync(c => c.Id == connectionId && c.TenantId == tenantId, ct),
            ct
        );
        var adapter = connection is null
            ? null
            : registry.All.FirstOrDefault(a => a.Provider == connection.Provider);
        if (
            connection is null
            || adapter is null
            || connection.Status
                is CustomerConnectionStatuses.Revoked
                    or CustomerConnectionStatuses.NeedsRepair
        )
            return new(
                tenantId,
                connectionId,
                adapter?.Platform ?? "unknown",
                SocialCheckOutcome.Skipped
            );

        var now = clock.GetUtcNow();
        await UpdateAsync(tenantId, connectionId, row => row.LastCheckedAt = now, ct);
        var outcome = SocialCheckOutcome.Healthy;
        try
        {
            await ledger.RequireBudgetAsync(
                tenantId,
                connectionId,
                adapter.Platform,
                adapter.DisplayName,
                adapter.DailyCallBudget,
                ct
            );
            var credential = await ReadCredentialAsync(connection, ct);
            if (credential is null)
                return await RepairAsync(tenantId, connectionId, adapter, "CREDENTIAL_MISSING", ct);

            var app = await AppAsync(adapter, false, ct);
            if (adapter.Capabilities.Contains(SocialCapability.Renew))
            {
                var renewal = await adapter.RenewAsync(app, credential, ct);
                if (renewal is not null)
                {
                    await PersistRenewalAsync(
                        tenantId,
                        connection,
                        renewal.Credential,
                        renewal.ExpiresAt,
                        ct
                    );
                    await ledger.RecordAsync(
                        tenantId,
                        connectionId,
                        adapter.Platform,
                        SocialCallOperations.Renew,
                        SocialCallOutcomes.Ok,
                        null,
                        null,
                        null,
                        ct
                    );
                    outcome = SocialCheckOutcome.Renewed;
                }
            }

            if (adapter.Capabilities.Contains(SocialCapability.ReadPosts))
            {
                await ReadAsync(
                    tenantId,
                    connection,
                    adapter,
                    SocialCallOperations.Check,
                    options.LatestPostCount,
                    ct
                );
                await UpdateAsync(
                    tenantId,
                    connectionId,
                    row =>
                    {
                        row.LastVerifiedAt = now;
                        row.LastFailureCode = null;
                    },
                    ct
                );
            }

            var expiresAt =
                outcome == SocialCheckOutcome.Renewed
                    ? (await FindAsync(tenantId, connectionId, adapter, ct)).ExpiresAt
                    : connection.ExpiresAt;
            if (expiresAt is { } end && end <= now)
                return await RepairAsync(tenantId, connectionId, adapter, "ACCESS_EXPIRED", ct);
            if (expiresAt is { } soon && soon - now < ExpiryWarning)
            {
                await UpdateAsync(
                    tenantId,
                    connectionId,
                    row => row.Status = CustomerConnectionStatuses.Expiring,
                    ct
                );
                outcome = SocialCheckOutcome.Expiring;
            }
            else if (connection.Status == CustomerConnectionStatuses.Expiring)
                await UpdateAsync(
                    tenantId,
                    connectionId,
                    row => row.Status = CustomerConnectionStatuses.Connected,
                    ct
                );
        }
        catch (ProviderConnectionException failure) when (failure.Code == "CONNECTION_NEEDS_REPAIR")
        {
            return new(tenantId, connectionId, adapter.Platform, SocialCheckOutcome.NeedsRepair);
        }
        catch (ProviderConnectionException failure)
        {
            await UpdateAsync(
                tenantId,
                connectionId,
                row => row.LastFailureCode = failure.Code[..Math.Min(60, failure.Code.Length)],
                ct
            );
            return new(tenantId, connectionId, adapter.Platform, SocialCheckOutcome.Unavailable);
        }
        return new(tenantId, connectionId, adapter.Platform, outcome);
    }

    public async Task<ProviderConnectionPublishResult> PublishAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        string message,
        CancellationToken ct
    )
    {
        if (string.IsNullOrWhiteSpace(message) || message.Length > MaximumMessageLength)
            throw new ProviderConnectionException(
                400,
                "CONNECTION_INVALID",
                $"The message must be between 1 and {MaximumMessageLength} characters."
            );
        var provider = await ledger.InTenantAsync(
            tenantId,
            db =>
                db.Connections.AsNoTracking()
                    .Where(c => c.Id == connectionId && c.TenantId == tenantId)
                    .Select(c => c.Provider)
                    .SingleOrDefaultAsync(ct),
            ct
        );
        var adapter = provider is null
            ? null
            : registry.All.FirstOrDefault(a =>
                a.Provider == provider && a.Capabilities.Contains(SocialCapability.Publish)
            );
        if (adapter is null)
            throw new ProviderConnectionException(
                provider is null ? 404 : 409,
                provider is null ? "CONNECTION_NOT_FOUND" : "CONNECTION_CAPABILITY_MISSING",
                provider is null ? "The connection was not found." : "This connection cannot post."
            );
        var connection = await FindAsync(tenantId, connectionId, adapter, ct);
        RequireUsable(connection);

        // The same message to the same connection on the same day is one post, however many times the call is repeated.
        var key = IdempotencyKey(connectionId, message, clock.GetUtcNow());
        var earlier = await ledger.FindPublishedAsync(tenantId, connectionId, key, ct);
        if (earlier is not null)
            return new ProviderConnectionPublishResult(earlier, clock.GetUtcNow());

        await ledger.RequireBudgetAsync(
            tenantId,
            connectionId,
            adapter.Platform,
            adapter.DisplayName,
            adapter.DailyCallBudget,
            ct
        );
        var credential = await ReadCredentialAsync(connection, ct);
        if (credential is null)
        {
            await RepairAsync(tenantId, connectionId, adapter, "CREDENTIAL_MISSING", ct);
            throw NeedsRepair(adapter);
        }
        string postId;
        try
        {
            postId = await adapter.PublishAsync(
                await AppAsync(adapter, false, ct),
                credential,
                new SocialAccount(connection.AccountId, connection.AccountName),
                message,
                ct
            );
        }
        catch (SocialPlatformException failure)
        {
            await ledger.RecordAsync(
                tenantId,
                connectionId,
                adapter.Platform,
                SocialCallOperations.Publish,
                SocialCallOutcomes.Failed,
                FailureCode(failure.Failure),
                null,
                null,
                ct
            );
            if (failure.Failure == SocialFailure.AuthRejected)
            {
                await RepairAsync(tenantId, connectionId, adapter, "AUTH_REJECTED", ct);
                throw NeedsRepair(adapter);
            }
            throw Translate(failure, adapter, "CONNECTION_PUBLISH_REJECTED");
        }
        await ledger.RecordAsync(
            tenantId,
            connectionId,
            adapter.Platform,
            SocialCallOperations.Publish,
            SocialCallOutcomes.Ok,
            null,
            key,
            Cut(postId, 128),
            ct
        );
        logger.LogInformation(
            "Social post published: platform={Platform} tenant={TenantId} connection={ConnectionId} actor={ActorId} messageLength={Length}",
            adapter.Platform,
            tenantId,
            connectionId,
            actorId,
            message.Length
        );
        return new ProviderConnectionPublishResult(postId, clock.GetUtcNow());
    }

    public async Task<IReadOnlyList<SocialSnapshotView>> LatestSnapshotsAsync(
        Guid tenantId,
        CancellationToken ct
    )
    {
        var rows = await ledger.InTenantAsync(
            tenantId,
            db =>
                db.Snapshots.AsNoTracking()
                    .Where(s => s.TenantId == tenantId)
                    .OrderByDescending(s => s.FetchedAt)
                    .Take(500)
                    .ToListAsync(ct),
            ct
        );
        return
        [
            .. rows.GroupBy(s => (s.ConnectionId, s.Platform, s.PostId))
                .Select(group => group.First())
                .Select(s => new SocialSnapshotView(
                    s.ConnectionId,
                    s.Platform,
                    new SocialPostView(
                        s.PostId,
                        s.Title,
                        s.Excerpt,
                        s.PublishedAt,
                        s.Views,
                        s.Likes,
                        s.Comments,
                        s.Shares
                    ),
                    s.FetchedAt
                )),
        ];
    }

    // One read for a test or a health check: budget already checked by the caller; renewals and failures are handled here.
    private async Task<IReadOnlyList<SocialPost>> ReadAsync(
        Guid tenantId,
        CustomerProviderConnection connection,
        ISocialPlatformAdapter adapter,
        string operation,
        int count,
        CancellationToken ct
    )
    {
        var credential = await ReadCredentialAsync(connection, ct);
        if (credential is null)
        {
            await RepairAsync(tenantId, connection.Id, adapter, "CREDENTIAL_MISSING", ct);
            throw NeedsRepair(adapter);
        }
        SocialReadResult result;
        try
        {
            result = await adapter.ReadLatestAsync(
                await AppAsync(adapter, false, ct),
                credential,
                new SocialAccount(connection.AccountId, connection.AccountName),
                count,
                ct
            );
        }
        catch (SocialPlatformException failure)
        {
            await ledger.RecordAsync(
                tenantId,
                connection.Id,
                adapter.Platform,
                operation,
                SocialCallOutcomes.Failed,
                FailureCode(failure.Failure),
                null,
                null,
                ct
            );
            if (failure.Failure == SocialFailure.AuthRejected)
            {
                await RepairAsync(tenantId, connection.Id, adapter, "AUTH_REJECTED", ct);
                throw NeedsRepair(adapter);
            }
            throw Translate(failure, adapter, "CONNECTION_READ_REFUSED");
        }
        if (result.RenewedCredential is not null)
            await PersistRenewalAsync(
                tenantId,
                connection,
                result.RenewedCredential,
                result.RenewedExpiresAt,
                ct
            );
        await StoreSnapshotsAsync(tenantId, connection.Id, adapter.Platform, result.Posts, ct);
        await ledger.RecordAsync(
            tenantId,
            connection.Id,
            adapter.Platform,
            operation,
            SocialCallOutcomes.Ok,
            null,
            null,
            null,
            ct
        );
        return result.Posts;
    }

    private Task StoreSnapshotsAsync(
        Guid tenantId,
        Guid connectionId,
        string platform,
        IReadOnlyList<SocialPost> posts,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var today = DateOnly.FromDateTime(now.UtcDateTime);
        var expires = now.AddDays(options.SnapshotRetentionDays);
        return ledger.InTenantAsync(
            tenantId,
            async db =>
            {
                await db
                    .Snapshots.Where(s =>
                        s.ConnectionId == connectionId
                        && s.Platform == platform
                        && s.FetchedOn == today
                    )
                    .ExecuteDeleteAsync(ct);
                foreach (var post in posts.DistinctBy(p => p.PostId))
                    db.Snapshots.Add(
                        new SocialPerformanceSnapshot
                        {
                            TenantId = tenantId,
                            ConnectionId = connectionId,
                            Platform = platform,
                            PostId = Cut(post.PostId, 128),
                            Title = Cut(post.Title, 200),
                            Excerpt = Cut(post.Excerpt, 140),
                            PublishedAt = post.PublishedAt,
                            Views = post.Views,
                            Likes = post.Likes,
                            Comments = post.Comments,
                            Shares = post.Shares,
                            FetchedAt = now,
                            FetchedOn = today,
                            ExpiresAt = expires,
                        }
                    );
                await db.SaveChangesAsync(ct);
                return true;
            },
            ct
        );
    }

    private async Task PersistRenewalAsync(
        Guid tenantId,
        CustomerProviderConnection connection,
        string credential,
        DateTimeOffset? expiresAt,
        CancellationToken ct
    )
    {
        string version;
        try
        {
            // A renewal writes a new secret version; none is ever overwritten.
            version = await vault.SetSecretAsync(connection.SecretName, credential, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }
        await UpdateAsync(
            tenantId,
            connection.Id,
            row =>
            {
                row.SecretVersion = version;
                row.ExpiresAt = expiresAt;
            },
            ct
        );
        connection.SecretVersion = version;
        connection.ExpiresAt = expiresAt;
    }

    private async Task<SocialCheckResult> RepairAsync(
        Guid tenantId,
        Guid connectionId,
        ISocialPlatformAdapter adapter,
        string code,
        CancellationToken ct
    )
    {
        await ledger.InTenantAsync(
            tenantId,
            async db =>
            {
                var row = await db.Connections.SingleOrDefaultAsync(
                    c => c.Id == connectionId && c.TenantId == tenantId,
                    ct
                );
                if (row is null)
                    return false;
                var entering =
                    row.Status
                    is not (
                        CustomerConnectionStatuses.Revoked
                        or CustomerConnectionStatuses.NeedsRepair
                    );
                if (row.Status != CustomerConnectionStatuses.Revoked)
                    row.Status = CustomerConnectionStatuses.NeedsRepair;
                row.LastFailureCode = code;
                if (entering)
                    ConnectionEventPublisher.Stage(
                        db,
                        events,
                        row,
                        ConnectionChanges.NeedsRepair,
                        ConnectionReasons.ProviderRefused,
                        clock.GetUtcNow()
                    );
                await db.SaveChangesAsync(ct);
                return true;
            },
            ct
        );
        return new SocialCheckResult(
            tenantId,
            connectionId,
            adapter.Platform,
            SocialCheckOutcome.NeedsRepair
        );
    }

    private Task UpdateAsync(
        Guid tenantId,
        Guid connectionId,
        Action<CustomerProviderConnection> change,
        CancellationToken ct
    ) =>
        ledger.InTenantAsync(
            tenantId,
            async db =>
            {
                var row = await db.Connections.SingleOrDefaultAsync(
                    c => c.Id == connectionId && c.TenantId == tenantId,
                    ct
                );
                if (row is null)
                    return false;
                change(row);
                await db.SaveChangesAsync(ct);
                return true;
            },
            ct
        );

    private ISocialPlatformAdapter Adapter(string platform, SocialCapability? required)
    {
        var adapter = registry.Find(platform);
        if (adapter is null)
            throw new ProviderConnectionException(
                404,
                "CONNECTION_NOT_FOUND",
                "That platform is not known."
            );
        if (required is { } capability && !adapter.Capabilities.Contains(capability))
            throw new ProviderConnectionException(
                409,
                "CONNECTION_CAPABILITY_MISSING",
                $"{adapter.DisplayName} does not support this yet."
            );
        return adapter;
    }

    private async Task<CustomerProviderConnection> FindAsync(
        Guid tenantId,
        Guid connectionId,
        ISocialPlatformAdapter adapter,
        CancellationToken ct
    ) =>
        await ledger.InTenantAsync(
            tenantId,
            db =>
                db.Connections.AsNoTracking()
                    .SingleOrDefaultAsync(
                        c =>
                            c.Id == connectionId
                            && c.TenantId == tenantId
                            && c.Provider == adapter.Provider,
                        ct
                    ),
            ct
        )
        ?? throw new ProviderConnectionException(
            404,
            "CONNECTION_NOT_FOUND",
            "The connection was not found."
        );

    private static void RequireUsable(CustomerProviderConnection connection)
    {
        switch (connection.Status)
        {
            case CustomerConnectionStatuses.Revoked:
                throw new ProviderConnectionException(
                    409,
                    "CONNECTION_REVOKED",
                    "This connection has been revoked."
                );
            case CustomerConnectionStatuses.NeedsRepair:
                throw new ProviderConnectionException(
                    409,
                    "CONNECTION_NEEDS_REPAIR",
                    "This connection no longer works. Reconnect it to continue."
                );
        }
    }

    private async Task<string?> ReadCredentialAsync(
        CustomerProviderConnection connection,
        CancellationToken ct
    )
    {
        try
        {
            var value = await vault.GetSecretAsync(
                connection.SecretName,
                connection.SecretVersion,
                ct
            );
            return string.IsNullOrEmpty(value) ? null : value;
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }
    }

    private async Task<SocialApp?> AppAsync(
        ISocialPlatformAdapter adapter,
        bool required,
        CancellationToken ct
    )
    {
        var resolved = await appCredentials.ResolveAsync(adapter.Provider, ct);
        if (resolved is null)
            return required ? throw NotConfigured(adapter) : null;
        string? value;
        try
        {
            value = await vault.GetSecretAsync(resolved.SecretName, resolved.SecretVersion, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw VaultUnavailable();
        }
        var app = SocialApp.Parse(value);
        return app is null && required ? throw NotConfigured(adapter) : app;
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

    private static ProviderConnectionException Translate(
        SocialPlatformException failure,
        ISocialPlatformAdapter adapter,
        string refused
    ) =>
        failure.Failure switch
        {
            SocialFailure.Unavailable => new(
                503,
                "CONNECTION_PROVIDER_UNAVAILABLE",
                $"{adapter.DisplayName} could not be reached. Try again shortly."
            ),
            SocialFailure.NotSupported => new(
                409,
                "CONNECTION_CAPABILITY_MISSING",
                $"{adapter.DisplayName} does not support this yet."
            ),
            SocialFailure.NotConfigured => NotConfigured(adapter),
            SocialFailure.NoAccount => new(
                400,
                "CONNECTION_NO_ACCOUNT",
                adapter.Platform switch
                {
                    "youtube" =>
                        "This Google account has no YouTube channel yet. Create one on youtube.com, then connect again.",
                    "instagram" =>
                        "No Instagram business account is linked to this Facebook Page. Link one in Instagram settings, then test again.",
                    _ => $"There is no {adapter.DisplayName} account to connect here.",
                }
            ),
            SocialFailure.NoLastingAccess => new(
                400,
                "CONNECTION_NO_LASTING_ACCESS",
                $"{adapter.DisplayName} did not give lasting access. Connect again and allow access when asked."
            ),
            SocialFailure.AuthRejected => new(
                400,
                refused,
                $"{adapter.DisplayName} refused the authorization."
            ),
            _ => new(502, refused, $"{adapter.DisplayName} did not accept the request."),
        };

    private static ProviderConnectionException NeedsRepair(ISocialPlatformAdapter adapter) =>
        new(
            409,
            "CONNECTION_NEEDS_REPAIR",
            $"{adapter.DisplayName} no longer accepts this connection. Reconnect it to continue."
        );

    private static ProviderConnectionException NotConfigured(ISocialPlatformAdapter adapter) =>
        new(
            503,
            "CONNECTION_PROVIDER_NOT_CONFIGURED",
            $"{adapter.DisplayName} connections are not configured."
        );

    private static ProviderConnectionException VaultUnavailable() =>
        new(
            503,
            "CONNECTION_VAULT_UNAVAILABLE",
            "The secure store is unavailable. Try again shortly."
        );

    private static string FailureCode(SocialFailure failure) =>
        failure switch
        {
            SocialFailure.AuthRejected => "AUTH_REJECTED",
            SocialFailure.Unavailable => "PROVIDER_UNAVAILABLE",
            SocialFailure.NotSupported => "NOT_SUPPORTED",
            SocialFailure.NotConfigured => "NOT_CONFIGURED",
            SocialFailure.NoAccount => "NO_ACCOUNT",
            SocialFailure.NoLastingAccess => "NO_LASTING_ACCESS",
            _ => "PROVIDER_REFUSED",
        };

    private static SocialPostView View(SocialPost post) =>
        new(
            post.PostId,
            post.Title,
            post.Excerpt,
            post.PublishedAt,
            post.Views,
            post.Likes,
            post.Comments,
            post.Shares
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
            row.LastVerifiedAt,
            row.LastFailureCode
        );

    private static string IdempotencyKey(Guid connectionId, string message, DateTimeOffset now) =>
        Convert.ToHexStringLower(
            SHA256.HashData(
                Encoding.UTF8.GetBytes($"{connectionId:D}|{now.UtcDateTime:yyyyMMdd}|{message}")
            )
        );

    private static string Cut(string value, int length) =>
        value.Length > length ? value[..length] : value;

    private static string Digest(string state) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(state)));

    private static string Base64Url(byte[] value) =>
        Convert.ToBase64String(value).TrimEnd('=').Replace('+', '-').Replace('/', '_');
}

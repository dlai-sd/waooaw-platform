// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R011, WC199-R012
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed class SocialConnectionOptions
{
    public const string SectionName = "SocialConnections";

    public bool HealthEnabled { get; init; } = true;
    public int HealthIntervalMinutes { get; init; } = 360;
    public int SnapshotRetentionDays { get; init; } = 90;
    public int PublicReadsPerDay { get; init; } = 30;
    public int LatestPostCount { get; init; } = 10;
    public int HealthBatchSize { get; init; } = 50;

    public static SocialConnectionOptions From(IConfiguration configuration) =>
        configuration.GetSection(SectionName).Get<SocialConnectionOptions>() ?? new();
}

/// <summary>
/// The evidence of every call made for a connection, and the daily budget it is counted against. Each connection (or,
/// for a public read, each tenant) has a budget set by its adapter below the platform's own published limit, and a call
/// that would exceed it is refused before the provider is contacted (WC199-R011, WC199-R012).
/// </summary>
public sealed class SocialCallLedger(
    IDbContextFactory<CustomerConnectionsDbContext> dbFactory,
    TimeProvider clock
)
{
    private static readonly string[] Counted =
    [
        SocialCallOperations.Read,
        SocialCallOperations.Publish,
        SocialCallOperations.Renew,
        SocialCallOperations.Check,
        SocialCallOperations.PublicRead,
    ];

    public async Task<T> InTenantAsync<T>(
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

    /// <summary>Throws the plain "limit reached" refusal when today's counted calls are at the budget; nothing is called.</summary>
    public async Task RequireBudgetAsync(
        Guid tenantId,
        Guid? connectionId,
        string platform,
        string displayName,
        int budget,
        CancellationToken ct
    )
    {
        var start = new DateTimeOffset(clock.GetUtcNow().UtcDateTime.Date, TimeSpan.Zero);
        var used = await InTenantAsync(
            tenantId,
            db =>
                db.Calls.AsNoTracking()
                    .CountAsync(
                        c =>
                            c.TenantId == tenantId
                            && c.ConnectionId == connectionId
                            && (connectionId != null || c.Platform == platform)
                            && c.CalledAt >= start
                            && c.Outcome != SocialCallOutcomes.Refused
                            && Counted.Contains(c.Operation),
                        ct
                    ),
            ct
        );
        if (used < budget)
            return;
        await RecordAsync(
            tenantId,
            connectionId,
            platform,
            connectionId is null ? SocialCallOperations.PublicRead : SocialCallOperations.Read,
            SocialCallOutcomes.Refused,
            "QUOTA_REACHED",
            null,
            null,
            ct
        );
        throw new ProviderConnectionException(
            429,
            "CONNECTION_QUOTA_REACHED",
            $"Today's limit for {displayName} is reached. WAOOAW will try again tomorrow."
        );
    }

    public Task RecordAsync(
        Guid tenantId,
        Guid? connectionId,
        string platform,
        string operation,
        string outcome,
        string? failureCode,
        string? idempotencyKey,
        string? reference,
        CancellationToken ct
    ) =>
        InTenantAsync(
            tenantId,
            async db =>
            {
                db.Calls.Add(
                    new SocialConnectionCall
                    {
                        TenantId = tenantId,
                        ConnectionId = connectionId,
                        Platform = platform,
                        Operation = operation,
                        Outcome = outcome,
                        FailureCode = failureCode,
                        IdempotencyKey = idempotencyKey,
                        Reference = reference,
                        CalledAt = clock.GetUtcNow(),
                    }
                );
                await db.SaveChangesAsync(ct);
                return true;
            },
            ct
        );

    /// <summary>The provider's identifier for a post already made under this key, so a repeat never posts twice.</summary>
    public Task<string?> FindPublishedAsync(
        Guid tenantId,
        Guid connectionId,
        string idempotencyKey,
        CancellationToken ct
    ) =>
        InTenantAsync(
            tenantId,
            db =>
                db.Calls.AsNoTracking()
                    .Where(c =>
                        c.TenantId == tenantId
                        && c.ConnectionId == connectionId
                        && c.Operation == SocialCallOperations.Publish
                        && c.IdempotencyKey == idempotencyKey
                        && c.Outcome == SocialCallOutcomes.Ok
                    )
                    .Select(c => c.Reference)
                    .FirstOrDefaultAsync(ct),
            ct
        );
}

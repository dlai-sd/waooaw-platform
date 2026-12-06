// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R007, WC199-R010
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed record SocialHealthRun(int Checked, int NeedsRepair, int Purged);

/// <summary>
/// One pass of the durable-connection upkeep: connections not checked for about a day are renewed where the platform
/// allows it and read lightly; a refusal sets NEEDS_REPAIR and raises one alert. Healthy connections are silent. Expired
/// snapshots and old call evidence are purged. Due connections and the purge come through SECURITY DEFINER functions, so
/// the job needs no cross-tenant database access of its own.
/// </summary>
public sealed class SocialConnectionHealthRunner(
    IDbContextFactory<CustomerConnectionsDbContext> dbFactory,
    ISocialConnectionService social,
    ISocialRepairNotifier notifier,
    SocialConnectionOptions options,
    ILogger<SocialConnectionHealthRunner> logger
)
{
    public async Task<SocialHealthRun> RunOnceAsync(CancellationToken ct)
    {
        List<DueRow> due;
        await using (var db = await dbFactory.CreateDbContextAsync(ct))
        {
            var batch = Math.Clamp(options.HealthBatchSize, 1, 200);
            due = await db
                .Database.SqlQuery<DueRow>(
                    $"SELECT tenant_id AS \"TenantId\", connection_id AS \"ConnectionId\", provider AS \"Provider\" FROM business.social_connections_due({batch})"
                )
                .ToListAsync(ct);
        }

        var checkedCount = 0;
        var repairs = 0;
        foreach (var row in due)
        {
            ct.ThrowIfCancellationRequested();
            try
            {
                var result = await social.CheckAsync(row.TenantId, row.ConnectionId, ct);
                checkedCount++;
                if (result.Outcome == SocialCheckOutcome.NeedsRepair)
                {
                    repairs++;
                    await notifier.NotifyAsync(row.TenantId, result.Platform, ct);
                }
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                // One connection failing never stops the others; it is checked again at the next pass.
                logger.LogWarning(
                    "Social connection check failed: connection={ConnectionId} reason={Reason}",
                    row.ConnectionId,
                    exception.GetType().Name
                );
            }
        }

        await using var purgeDb = await dbFactory.CreateDbContextAsync(ct);
        var purged = await purgeDb
            .Database.SqlQuery<int>($"SELECT business.social_purge_expired() AS \"Value\"")
            .SingleAsync(ct);
        logger.LogInformation(
            "Social connection health pass: checked={Checked} needsRepair={Repairs} purged={Purged}",
            checkedCount,
            repairs,
            purged
        );
        return new SocialHealthRun(checkedCount, repairs, purged);
    }

    private sealed class DueRow
    {
        public Guid TenantId { get; init; }
        public Guid ConnectionId { get; init; }
        public string Provider { get; init; } = string.Empty;
    }
}

public sealed class SocialConnectionHealthHostedService(
    SocialConnectionHealthRunner runner,
    SocialConnectionOptions options,
    ILogger<SocialConnectionHealthHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!options.HealthEnabled)
            return;
        try
        {
            await Task.Delay(TimeSpan.FromMinutes(2), stoppingToken);
            using var timer = new PeriodicTimer(
                TimeSpan.FromMinutes(Math.Max(5, options.HealthIntervalMinutes))
            );
            do
            {
                try
                {
                    await runner.RunOnceAsync(stoppingToken);
                }
                catch (Exception exception) when (exception is not OperationCanceledException)
                {
                    logger.LogError(
                        exception,
                        "The social connection health pass failed; it is retried."
                    );
                }
            } while (await timer.WaitForNextTickAsync(stoppingToken));
        }
        catch (OperationCanceledException) { }
    }
}

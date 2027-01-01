// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.8 (WC220-R035)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.Extensions.Options;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>Removes the trial scope of one relationship and appends a deletion record for each table (the ledger rule).</summary>
public interface ITrialErasure
{
    Task<int> EraseAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        string requestedBy,
        CancellationToken cancellationToken
    );
}

/// <summary>
/// Reuses the delivered erasure of the owner's context and ledger (<c>PostgresMemoryRetention.EraseRelationshipAsync</c>, which appends a
/// deletion record), and removes the previews the same way through <c>business.wc220_purge_trial_previews</c>.
/// </summary>
public sealed class PostgresTrialErasure(string connectionString, PostgresMemoryRetention memory)
    : ITrialErasure
{
    public async Task<int> EraseAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        string requestedBy,
        CancellationToken cancellationToken
    )
    {
        var removed = await memory.EraseRelationshipAsync(
            tenantId,
            trialRelationshipId,
            requestedBy,
            cancellationToken
        );
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var transaction = await connection.BeginTransactionAsync(cancellationToken);
        await using (
            var scope = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @t, true), set_config('app.current_relationship_id', @r, true)",
                connection,
                transaction
            )
        )
        {
            scope.Parameters.AddWithValue("t", tenantId.ToString("D"));
            scope.Parameters.AddWithValue("r", trialRelationshipId.ToString("D"));
            await scope.ExecuteNonQueryAsync(cancellationToken);
        }
        await using var purge = new NpgsqlCommand(
            "SELECT business.wc220_purge_trial_previews(@t, @r, @asof)",
            connection,
            transaction
        );
        purge.Parameters.AddWithValue("t", tenantId);
        purge.Parameters.AddWithValue("r", trialRelationshipId);
        purge.Parameters.AddWithValue("asof", DateTimeOffset.UtcNow);
        removed += Convert.ToInt32(await purge.ExecuteScalarAsync(cancellationToken));
        await transaction.CommitAsync(cancellationToken);
        return removed;
    }
}

/// <summary>
/// What happens to a trial that ended without a hire (WC220-R035, FR-2 open): the picture and previews are kept until
/// <c>endsAt + RetentionDays</c> (the Founder's to set, default 90, <c>TrialEndOptions.RetentionDays</c>), the owner can return and hire
/// later while they are kept, and after that a purge job erases the trial scope and appends a deletion record. Nothing is charged or
/// committed in trial, and the picture is used for nothing else.
/// </summary>
public sealed class TrialRetentionService(
    ITrialRetentionStore store,
    ITrialHireLinkStore links,
    ITrialErasure erasure,
    TrialFunnelService funnel,
    IOptions<TrialEndOptions> options,
    TimeProvider clock,
    ILogger<TrialRetentionService> logger,
    IConfiguration? configuration = null
)
{
    public const string PurgeRequester = "trial-retention-purge";

    /// <summary>
    /// True erases the trial scope of a CONVERTED trial when its retention ends and its carry-over finished. Off by default: the hire reads carried lessons and
    /// previews from the trial's own record, so the trial is kept (state HIRED) until the Founder decides how long a converted trial's record is kept.
    /// </summary>
    public const string PurgeConvertedKey = "TrialEndHire:PurgeConvertedTrial";
    private const int BatchSize = 50;

    /// <summary>
    /// Marks a trial the customer hired, at the moment it is closed. It has an end date like any trial, so the retention job decides it; once per trial.
    /// No "ended without a hire" event is raised.
    /// </summary>
    public async Task<TrialRetentionMark> MarkConvertedAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        Guid trialId,
        DateTimeOffset convertedAt,
        CancellationToken cancellationToken
    )
    {
        var mark = new TrialRetentionMark(
            tenantId,
            trialRelationshipId,
            trialId,
            convertedAt,
            convertedAt.AddDays(Math.Max(1, options.Value.RetentionDays)),
            TrialRetentionStates.Retained,
            null
        );
        await store.MarkAsync(mark, cancellationToken);
        return await store.GetAsync(tenantId, trialRelationshipId, cancellationToken) ?? mark;
    }

    /// <summary>Marks a trial that ended without a hire. Once per trial; a repeat changes nothing.</summary>
    public async Task<TrialRetentionMark> MarkEndedAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        Guid trialId,
        DateTimeOffset endsAt,
        CancellationToken cancellationToken
    )
    {
        var mark = new TrialRetentionMark(
            tenantId,
            trialRelationshipId,
            trialId,
            endsAt,
            endsAt.AddDays(Math.Max(1, options.Value.RetentionDays)),
            TrialRetentionStates.Retained,
            null
        );
        if (await store.MarkAsync(mark, cancellationToken))
            await funnel.TryRecordAsync(
                "trial_ended_no_hire",
                null,
                "TRIAL_ENDING",
                cancellationToken
            );
        return await store.GetAsync(tenantId, trialRelationshipId, cancellationToken) ?? mark;
    }

    /// <summary>Erases every trial whose retention has ended, unless it was hired in the meantime. Returns how many were purged.</summary>
    public async Task<int> PurgeDueAsync(CancellationToken cancellationToken)
    {
        var purged = 0;
        foreach (var mark in await store.DueAsync(clock.GetUtcNow(), BatchSize, cancellationToken))
        {
            try
            {
                var link = await links.ByTrialAsync(
                    mark.TenantId,
                    mark.TrialId,
                    cancellationToken
                );
                if (link is not null)
                {
                    // A trial hired after it ended (the customer returned) is kept. A converted trial waits for its carry-over to finish; once it has, it is
                    // kept for the hire or, when the Founder's setting says so, erased like any trial.
                    var erase =
                        link.LinkKind == TrialHireLinkKinds.Conversion
                        && link.CarryCompletedAt is not null
                        && TrialEndHireSwitches.On(configuration, PurgeConvertedKey);
                    if (link.LinkKind == TrialHireLinkKinds.Conversion && link.CarryCompletedAt is null)
                        continue;
                    if (!erase)
                    {
                        await store.SetStateAsync(
                            mark.TenantId,
                            mark.TrialRelationshipId,
                            TrialRetentionStates.Hired,
                            clock.GetUtcNow(),
                            cancellationToken
                        );
                        continue;
                    }
                }
                await erasure.EraseAsync(
                    mark.TenantId,
                    mark.TrialRelationshipId,
                    PurgeRequester,
                    cancellationToken
                );
                await store.SetStateAsync(
                    mark.TenantId,
                    mark.TrialRelationshipId,
                    TrialRetentionStates.Purged,
                    clock.GetUtcNow(),
                    cancellationToken
                );
                purged++;
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger.LogWarning(
                    exception,
                    "The retained trial {TrialId} could not be purged yet; it is retried.",
                    mark.TrialId
                );
            }
        }
        return purged;
    }
}

/// <summary>Runs the retention purge once a day while the Founder switch is on. A failed run is retried at the next tick.</summary>
public sealed class TrialRetentionHostedService(
    IServiceScopeFactory scopes,
    IConfiguration configuration,
    ILogger<TrialRetentionHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromHours(24));
        do
        {
            if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.EndHireKey))
                continue;
            try
            {
                await using var scope = scopes.CreateAsyncScope();
                var purged = await scope
                    .ServiceProvider.GetRequiredService<TrialRetentionService>()
                    .PurgeDueAsync(stoppingToken);
                logger.LogInformation("The trial retention purge removed {Count} trials.", purged);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger.LogError(exception, "The trial retention purge failed; it is retried.");
            }
        } while (await timer.WaitForNextTickAsync(stoppingToken));
    }
}

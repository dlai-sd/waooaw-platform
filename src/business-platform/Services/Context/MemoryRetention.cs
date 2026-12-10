// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §6 (retention, purge by google_derived tag, erasure with a deletion record)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R035, WC213-R036, WC213-R044, WC213-R045
// Constitutional basis: C-023, C-059, C-062, C-063, FD-21, ADR-068

using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.Observation;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>What a purge or an erasure removed. It names a table and a count, never the removed content.</summary>
public sealed record MemoryDeletionRecord(
    string Reason,
    string SourceTable,
    int RowsRemoved,
    string RequestedBy,
    DateTimeOffset DeletedAt
);

/// <summary>
/// Retention and erasure of the customer's context and ledger. Rows are never rewritten: a row leaves only through the database
/// functions, which append a deletion record in the same transaction. Derived numbers in the ledger keep their date and source.
/// </summary>
public sealed class PostgresMemoryRetention(string connectionString, TimeProvider clock)
{
    /// <summary>The retention job: removes Google-derived rows that were kept longer than their 30 days.</summary>
    public Task<int> RunRetentionAsync(CancellationToken ct) =>
        PurgeGoogleDerivedAsync(ObservationPolicy.GoogleRetentionDays, ct);

    /// <param name="olderThanDays">Null removes every row tagged google_derived (a purge by tag).</param>
    public async Task<int> PurgeGoogleDerivedAsync(int? olderThanDays, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT business.wc213_purge_google_derived(@asof, @days::integer)",
            connection
        );
        command.Parameters.AddWithValue("asof", clock.GetUtcNow());
        command.Parameters.AddWithValue("days", (object?)olderThanDays ?? DBNull.Value);
        return (int)(await command.ExecuteScalarAsync(ct))!;
    }

    /// <summary>Removes the relationship's context and ledger rows and appends a deletion record for each table.</summary>
    public async Task<int> EraseRelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        string requestedBy,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            tenantId,
            relationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var command = new NpgsqlCommand(
                "SELECT business.wc213_erase_relationship(@t, @r, @by, @asof)",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("t", tenantId);
            command.Parameters.AddWithValue("r", relationshipId);
            command.Parameters.AddWithValue("by", requestedBy);
            command.Parameters.AddWithValue("asof", clock.GetUtcNow());
            var removed = (int)(await command.ExecuteScalarAsync(ct))!;
            await transaction.CommitAsync(ct);
            return removed;
        }
    }

    public async Task<IReadOnlyList<MemoryDeletionRecord>> DeletionRecordsAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            tenantId,
            relationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var command = new NpgsqlCommand(
                "SELECT reason, source_table, rows_removed, requested_by, deleted_at FROM business.memory_deletion_records "
                    + "WHERE tenant_id=@t AND relationship_id=@r ORDER BY deleted_at, source_table",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("t", tenantId);
            command.Parameters.AddWithValue("r", relationshipId);
            var rows = new List<MemoryDeletionRecord>();
            await using var reader = await command.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                rows.Add(
                    new MemoryDeletionRecord(
                        reader.GetString(0),
                        reader.GetString(1),
                        reader.GetInt32(2),
                        reader.GetString(3),
                        reader.GetFieldValue<DateTimeOffset>(4)
                    )
                );
            return rows;
        }
    }
}

/// <summary>Runs the retention job once a day while either memory switch is on, so a Google-derived row never outlives its 30 days.</summary>
public sealed class MemoryRetentionHostedService(
    PostgresMemoryRetention retention,
    IConfiguration configuration,
    ILogger<MemoryRetentionHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        try
        {
            using var timer = new PeriodicTimer(TimeSpan.FromHours(24));
            do
            {
                if (
                    MemorySwitches.On(configuration, MemorySwitches.ContextRead)
                    || MemorySwitches.On(configuration, MemorySwitches.ImprovementLedger)
                )
                    try
                    {
                        var removed = await retention.RunRetentionAsync(stoppingToken);
                        logger.LogInformation("Memory retention removed {Rows} rows.", removed);
                    }
                    catch (Exception exception) when (exception is not OperationCanceledException)
                    {
                        logger.LogError(
                            exception,
                            "The memory retention pass failed; it is retried tomorrow."
                        );
                    }
            } while (await timer.WaitForNextTickAsync(stoppingToken));
        }
        catch (OperationCanceledException) { }
    }
}

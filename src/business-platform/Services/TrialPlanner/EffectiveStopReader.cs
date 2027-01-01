// Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R019 (every stop consumer reads the current effective stop state)
// Constitutional basis: C-059 (Implementation Traceability)

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.TrialPlanner;

/// <summary>The current effective stop of one relationship, read live (never from a turn's bound snapshot).</summary>
public interface IEffectiveStopReader
{
    Task<bool> IsStoppedAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

/// <summary>Reads the dispatch-stop fence through the append-only versioned effective-state record: the newest version decides.</summary>
public sealed class PostgresEffectiveStopReader(string connectionString) : IEffectiveStopReader
{
    public async Task<bool> IsStoppedAsync(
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
            await using var read = new NpgsqlCommand(
                """
                SELECT EXISTS (
                    SELECT 1 FROM constitutional.employment_dispatch_stops f
                    WHERE f.tenant_id = @t AND f.relationship_ref = @r
                ) AND NOT EXISTS (
                    SELECT 1 FROM business.employment_effective_stop_states v
                    WHERE v.tenant_id = @t AND v.relationship_ref = @r AND v.effective_state = 'RELEASED'
                      AND v.state_version = (
                          SELECT max(m.state_version) FROM business.employment_effective_stop_states m
                          WHERE m.tenant_id = v.tenant_id AND m.relationship_ref = v.relationship_ref)
                )
                """,
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId.ToString("D"));
            return await read.ExecuteScalarAsync(ct) is true;
        }
    }
}

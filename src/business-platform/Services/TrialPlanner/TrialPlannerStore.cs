// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.4, 6.5, 6.7, 6.11 (WC220-R016, R020, R025, R052)
// Constitutional basis: C-001, C-059, C-101

using System.Collections.Concurrent;
using System.Text.Json;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.TrialPlanner;

/// <summary>
/// The planner's own small stores: replaceable state (a declined ask, the last ask, the chase periods, the notice) and the append-only trajectory
/// (one record per run and step). Both are scoped to one tenant and one relationship; the trajectory holds identifiers, enumerations and digests only.
/// </summary>
public interface ITrialPlannerStore
{
    Task<JsonElement?> GetFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        CancellationToken ct
    );

    Task PutFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        JsonElement value,
        CancellationToken ct
    );

    /// <summary>False when a record for the run and step already exists: a replayed turn writes nothing new.</summary>
    Task<bool> AppendTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
        string dayKey,
        bool largeMoment,
        JsonElement record,
        CancellationToken ct
    );

    Task<JsonElement?> GetTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
        CancellationToken ct
    );

    Task<int> CountLargeMomentsAsync(
        Guid tenantId,
        Guid relationshipId,
        string dayKey,
        CancellationToken ct
    );

    /// <summary>
    /// WC236-R020: takes the relationship's turn lease for <paramref name="holder"/> (an execution): granted when it is free, expired, or already this
    /// holder's (a retry or a restart of the same execution), refused while another execution holds it. One atomic statement; no schema of its own.
    /// </summary>
    Task<bool> AcquireLeaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string holder,
        TimeSpan lifetime,
        CancellationToken ct
    ) => throw new NotSupportedException();

    /// <summary>Gives the lease up, and only if <paramref name="holder"/> still holds it.</summary>
    Task ReleaseLeaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string holder,
        CancellationToken ct
    ) => throw new NotSupportedException();
}

public sealed class PostgresTrialPlannerStore(string connectionString) : ITrialPlannerStore
{
    public async Task<JsonElement?> GetFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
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
                "SELECT value_json::text FROM business.trial_planner_state WHERE tenant_id = @t AND relationship_id = @r AND key = @k",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId);
            read.Parameters.AddWithValue("k", key);
            return Parse(await read.ExecuteScalarAsync(ct) as string);
        }
    }

    public async Task PutFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        JsonElement value,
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
            await using var upsert = new NpgsqlCommand(
                "INSERT INTO business.trial_planner_state (tenant_id, relationship_id, key, value_json) VALUES (@t,@r,@k,@v::jsonb) "
                    + "ON CONFLICT (tenant_id, relationship_id, key) DO UPDATE SET value_json = EXCLUDED.value_json, updated_at = now()",
                connection,
                transaction
            );
            upsert.Parameters.AddWithValue("t", tenantId);
            upsert.Parameters.AddWithValue("r", relationshipId);
            upsert.Parameters.AddWithValue("k", key);
            upsert.Parameters.AddWithValue("v", value.GetRawText());
            await upsert.ExecuteNonQueryAsync(ct);
            await transaction.CommitAsync(ct);
        }
    }

    public async Task<bool> AppendTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
        string dayKey,
        bool largeMoment,
        JsonElement record,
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
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.trial_planner_turns (tenant_id, relationship_id, run_id, step_index, day_key, large_moment, record_json) "
                    + "VALUES (@t,@r,@run,@s,@d,@l,@v::jsonb) ON CONFLICT DO NOTHING",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("t", tenantId);
            insert.Parameters.AddWithValue("r", relationshipId);
            insert.Parameters.AddWithValue("run", runId);
            insert.Parameters.AddWithValue("s", stepIndex);
            insert.Parameters.AddWithValue("d", dayKey);
            insert.Parameters.AddWithValue("l", largeMoment);
            insert.Parameters.AddWithValue("v", record.GetRawText());
            var written = await insert.ExecuteNonQueryAsync(ct) > 0;
            await transaction.CommitAsync(ct);
            return written;
        }
    }

    public async Task<JsonElement?> GetTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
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
                "SELECT record_json::text FROM business.trial_planner_turns WHERE tenant_id = @t AND relationship_id = @r AND run_id = @run AND step_index = @s",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId);
            read.Parameters.AddWithValue("run", runId);
            read.Parameters.AddWithValue("s", stepIndex);
            return Parse(await read.ExecuteScalarAsync(ct) as string);
        }
    }

    public async Task<int> CountLargeMomentsAsync(
        Guid tenantId,
        Guid relationshipId,
        string dayKey,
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
            await using var count = new NpgsqlCommand(
                "SELECT count(*) FROM business.trial_planner_turns WHERE tenant_id = @t AND relationship_id = @r AND day_key = @d AND large_moment",
                connection,
                transaction
            );
            count.Parameters.AddWithValue("t", tenantId);
            count.Parameters.AddWithValue("r", relationshipId);
            count.Parameters.AddWithValue("d", dayKey);
            return Convert.ToInt32(await count.ExecuteScalarAsync(ct));
        }
    }

    private static JsonElement? Parse(string? text) =>
        text is null ? null : JsonDocument.Parse(text).RootElement.Clone();

    // WC236-R020: the lease lives in the planner's own state table under one key; a conditional upsert is the atomic claim (no new table, no schema change).
    private const string LeaseKey = "turn_lease";

    public async Task<bool> AcquireLeaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string holder,
        TimeSpan lifetime,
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
            await using var claim = new NpgsqlCommand(
                "INSERT INTO business.trial_planner_state AS s (tenant_id, relationship_id, key, value_json) "
                    + "VALUES (@t,@r,@k, jsonb_build_object('holder', @h::text, 'expiresAt', (now() + make_interval(secs => @s))::text)) "
                    + "ON CONFLICT (tenant_id, relationship_id, key) DO UPDATE SET value_json = EXCLUDED.value_json, updated_at = now() "
                    + "WHERE s.value_json->>'holder' = @h OR (s.value_json->>'expiresAt')::timestamptz < now()",
                connection,
                transaction
            );
            claim.Parameters.AddWithValue("t", tenantId);
            claim.Parameters.AddWithValue("r", relationshipId);
            claim.Parameters.AddWithValue("k", LeaseKey);
            claim.Parameters.AddWithValue("h", holder);
            claim.Parameters.AddWithValue("s", lifetime.TotalSeconds);
            var granted = await claim.ExecuteNonQueryAsync(ct) > 0;
            await transaction.CommitAsync(ct);
            return granted;
        }
    }

    public async Task ReleaseLeaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string holder,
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
            await using var release = new NpgsqlCommand(
                "DELETE FROM business.trial_planner_state WHERE tenant_id = @t AND relationship_id = @r AND key = @k AND value_json->>'holder' = @h",
                connection,
                transaction
            );
            release.Parameters.AddWithValue("t", tenantId);
            release.Parameters.AddWithValue("r", relationshipId);
            release.Parameters.AddWithValue("k", LeaseKey);
            release.Parameters.AddWithValue("h", holder);
            await release.ExecuteNonQueryAsync(ct);
            await transaction.CommitAsync(ct);
        }
    }
}

/// <summary>A store that lives in memory, for tests of the service and the controller.</summary>
public sealed class InMemoryTrialPlannerStore : ITrialPlannerStore
{
    private readonly ConcurrentDictionary<(Guid, Guid, string), JsonElement> _facts = new();
    private readonly ConcurrentDictionary<
        (Guid, Guid, int),
        (string Day, bool Large, JsonElement Record)
    > _turns = new();
    private readonly object _leaseGate = new();
    private readonly Dictionary<Guid, (string Holder, DateTimeOffset Expires)> _leases = new();
    public TimeProvider Clock { get; init; } = TimeProvider.System;

    public Task<bool> AcquireLeaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string holder,
        TimeSpan lifetime,
        CancellationToken ct
    )
    {
        lock (_leaseGate)
        {
            var now = Clock.GetUtcNow();
            if (
                _leases.TryGetValue(relationshipId, out var current)
                && current.Holder != holder
                && current.Expires > now
            )
                return Task.FromResult(false);
            _leases[relationshipId] = (holder, now + lifetime);
            return Task.FromResult(true);
        }
    }

    public Task ReleaseLeaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string holder,
        CancellationToken ct
    )
    {
        lock (_leaseGate)
            if (_leases.TryGetValue(relationshipId, out var current) && current.Holder == holder)
                _leases.Remove(relationshipId);
        return Task.CompletedTask;
    }

    public Task<JsonElement?> GetFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        CancellationToken ct
    ) =>
        Task.FromResult<JsonElement?>(
            _facts.TryGetValue((tenantId, relationshipId, key), out var value) ? value : null
        );

    public Task PutFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        JsonElement value,
        CancellationToken ct
    )
    {
        _facts[(tenantId, relationshipId, key)] = value.Clone();
        return Task.CompletedTask;
    }

    public Task<bool> AppendTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
        string dayKey,
        bool largeMoment,
        JsonElement record,
        CancellationToken ct
    ) =>
        Task.FromResult(
            _turns.TryAdd((relationshipId, runId, stepIndex), (dayKey, largeMoment, record.Clone()))
        );

    public Task<JsonElement?> GetTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
        CancellationToken ct
    ) =>
        Task.FromResult<JsonElement?>(
            _turns.TryGetValue((relationshipId, runId, stepIndex), out var turn)
                ? turn.Record
                : null
        );

    public Task<int> CountLargeMomentsAsync(
        Guid tenantId,
        Guid relationshipId,
        string dayKey,
        CancellationToken ct
    ) =>
        Task.FromResult(
            _turns.Count(item =>
                item.Key.Item1 == relationshipId && item.Value.Day == dayKey && item.Value.Large
            )
        );
}

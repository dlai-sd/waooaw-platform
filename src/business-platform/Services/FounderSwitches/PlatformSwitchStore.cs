// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the override store and its append-only audit, package F)
// Constitutional basis: C-023, C-059, C-063

using System.Collections.Concurrent;
using Npgsql;

namespace Waooaw.BusinessPlatform.Services.FounderSwitches;

public sealed record SwitchOverride(
    string Key,
    string Value,
    string ChangedBy,
    DateTimeOffset ChangedAt
);

/// <summary>One audit row: who changed which switch from what to what, why and when. It never holds a secret.</summary>
public sealed record SwitchChange(
    Guid RequestId,
    string Key,
    string Action,
    string? OldValue,
    string? NewValue,
    string Reason,
    string ChangedBy,
    bool NeedsAcknowledged,
    DateTimeOffset ChangedAt
)
{
    public const string SetAction = "SET";
    public const string ClearAction = "CLEAR";
}

public enum SwitchApplyOutcome
{
    Applied,

    /// <summary>The request id was already recorded for this same change; nothing was written again.</summary>
    Replayed,

    /// <summary>The request id was already recorded for a different change.</summary>
    Conflict,
}

public sealed record SwitchApplyResult(SwitchApplyOutcome Outcome, SwitchChange Change);

public interface IPlatformSwitchStore
{
    Task<IReadOnlyList<SwitchOverride>> ListOverridesAsync(CancellationToken ct);

    /// <summary>Sets (a value) or clears (null) one runtime value and appends the audit row in one step; the request id is recorded once.</summary>
    Task<SwitchApplyResult> ApplyAsync(
        Guid requestId,
        string key,
        string? newValue,
        string reason,
        string changedBy,
        bool needsAcknowledged,
        DateTimeOffset at,
        CancellationToken ct
    );
}

public sealed class InMemoryPlatformSwitchStore : IPlatformSwitchStore
{
    private readonly object _gate = new();
    private readonly Dictionary<string, SwitchOverride> _overrides = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<Guid, SwitchChange> _events = new();
    private readonly List<SwitchChange> _log = [];

    public IReadOnlyCollection<SwitchChange> Events
    {
        get
        {
            lock (_gate)
                return [.. _log];
        }
    }

    public Task<IReadOnlyList<SwitchOverride>> ListOverridesAsync(CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<SwitchOverride>>([.. _overrides.Values]);
    }

    public Task<SwitchApplyResult> ApplyAsync(
        Guid requestId,
        string key,
        string? newValue,
        string reason,
        string changedBy,
        bool needsAcknowledged,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            if (_events.TryGetValue(requestId, out var existing))
                return Task.FromResult(
                    new SwitchApplyResult(
                        existing.Key == key && existing.NewValue == newValue
                            ? SwitchApplyOutcome.Replayed
                            : SwitchApplyOutcome.Conflict,
                        existing
                    )
                );
            var old = _overrides.TryGetValue(key, out var current) ? current.Value : null;
            var change = new SwitchChange(
                requestId,
                key,
                newValue is null ? SwitchChange.ClearAction : SwitchChange.SetAction,
                old,
                newValue,
                reason,
                changedBy,
                needsAcknowledged,
                at
            );
            _events[requestId] = change;
            _log.Add(change);
            if (newValue is null)
                _overrides.Remove(key);
            else
                _overrides[key] = new SwitchOverride(key, newValue, changedBy, at);
            return Task.FromResult(new SwitchApplyResult(SwitchApplyOutcome.Applied, change));
        }
    }
}

public sealed class PostgresPlatformSwitchStore(string connectionString) : IPlatformSwitchStore
{
    public async Task<IReadOnlyList<SwitchOverride>> ListOverridesAsync(CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT switch_key, value, changed_by, changed_at FROM business.platform_switch_overrides ORDER BY switch_key",
            connection
        );
        var rows = new List<SwitchOverride>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(
                new SwitchOverride(
                    reader.GetString(0),
                    reader.GetString(1),
                    reader.GetString(2),
                    reader.GetFieldValue<DateTimeOffset>(3)
                )
            );
        return rows;
    }

    public async Task<SwitchApplyResult> ApplyAsync(
        Guid requestId,
        string key,
        string? newValue,
        string reason,
        string changedBy,
        bool needsAcknowledged,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);
        await using (
            var gate = new NpgsqlCommand(
                "SELECT pg_advisory_xact_lock(hashtext(@k))",
                connection,
                transaction
            )
        )
        {
            gate.Parameters.AddWithValue("k", "platform_switch:" + key);
            await gate.ExecuteNonQueryAsync(ct);
        }

        string? old;
        await using (
            var read = new NpgsqlCommand(
                "SELECT value FROM business.platform_switch_overrides WHERE switch_key = @k",
                connection,
                transaction
            )
        )
        {
            read.Parameters.AddWithValue("k", key);
            old = await read.ExecuteScalarAsync(ct) as string;
        }

        var action = newValue is null ? SwitchChange.ClearAction : SwitchChange.SetAction;
        int inserted;
        await using (
            var insert = new NpgsqlCommand(
                "INSERT INTO business.platform_switch_events (request_id, switch_key, action, old_value, new_value, reason, changed_by, needs_acknowledged, changed_at) "
                    + "VALUES (@r, @k, @a, @o, @n, @why, @by, @ack, @at) ON CONFLICT (request_id) DO NOTHING",
                connection,
                transaction
            )
        )
        {
            insert.Parameters.AddWithValue("r", requestId);
            insert.Parameters.AddWithValue("k", key);
            insert.Parameters.AddWithValue("a", action);
            insert.Parameters.AddWithValue("o", (object?)old ?? DBNull.Value);
            insert.Parameters.AddWithValue("n", (object?)newValue ?? DBNull.Value);
            insert.Parameters.AddWithValue("why", reason);
            insert.Parameters.AddWithValue("by", changedBy);
            insert.Parameters.AddWithValue("ack", needsAcknowledged);
            insert.Parameters.AddWithValue("at", at);
            inserted = await insert.ExecuteNonQueryAsync(ct);
        }

        if (inserted == 0)
        {
            var existing = await ReadEventAsync(connection, transaction, requestId, ct);
            await transaction.RollbackAsync(ct);
            return new SwitchApplyResult(
                existing.Key == key && existing.NewValue == newValue
                    ? SwitchApplyOutcome.Replayed
                    : SwitchApplyOutcome.Conflict,
                existing
            );
        }

        var text = newValue is null
            ? "DELETE FROM business.platform_switch_overrides WHERE switch_key = @k"
            : "INSERT INTO business.platform_switch_overrides (switch_key, value, changed_by, changed_at) VALUES (@k, @n, @by, @at) "
                + "ON CONFLICT (switch_key) DO UPDATE SET value = EXCLUDED.value, changed_by = EXCLUDED.changed_by, changed_at = EXCLUDED.changed_at";
        await using (var write = new NpgsqlCommand(text, connection, transaction))
        {
            write.Parameters.AddWithValue("k", key);
            if (newValue is not null)
            {
                write.Parameters.AddWithValue("n", newValue);
                write.Parameters.AddWithValue("by", changedBy);
                write.Parameters.AddWithValue("at", at);
            }

            await write.ExecuteNonQueryAsync(ct);
        }

        await transaction.CommitAsync(ct);
        return new SwitchApplyResult(
            SwitchApplyOutcome.Applied,
            new SwitchChange(
                requestId,
                key,
                action,
                old,
                newValue,
                reason,
                changedBy,
                needsAcknowledged,
                at
            )
        );
    }

    private static async Task<SwitchChange> ReadEventAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid requestId,
        CancellationToken ct
    )
    {
        await using var command = new NpgsqlCommand(
            "SELECT switch_key, action, old_value, new_value, reason, changed_by, needs_acknowledged, changed_at "
                + "FROM business.platform_switch_events WHERE request_id = @r",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("r", requestId);
        await using var reader = await command.ExecuteReaderAsync(ct);
        await reader.ReadAsync(ct);
        return new SwitchChange(
            requestId,
            reader.GetString(0),
            reader.GetString(1),
            reader.IsDBNull(2) ? null : reader.GetString(2),
            reader.IsDBNull(3) ? null : reader.GetString(3),
            reader.GetString(4),
            reader.GetString(5),
            reader.GetBoolean(6),
            reader.GetFieldValue<DateTimeOffset>(7)
        );
    }
}

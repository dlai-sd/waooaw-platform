// Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §6 and §8 (ObservationCallLedger, observations, observation_facts)
// Implements: work-contracts/WC-212-skill-engine.md WC212-R095, WC212-R096, WC212-R097, WC212-R107
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22
using System.Text.Json;
using Npgsql;

namespace Waooaw.BusinessPlatform.Services.Observation;

public sealed record ObservationFact(
    string Key,
    JsonElement Value,
    string EvidenceRef,
    bool GoogleDerived,
    int? RetentionDays
);

public sealed record StoredObservation(
    string ObservationId,
    string Source,
    string TargetClass,
    string Status,
    DateTimeOffset ObservedAt,
    IReadOnlyList<ObservationFact> Facts
);

public static class ObservationPolicy
{
    public const int GoogleRetentionDays = 30;
    public const string OwnPresence = "OWN_PRESENCE";
    public const string OwnerNamedCompetitor = "OWNER_NAMED_COMPETITOR";

    /// <summary>A Google-derived fact is kept at most 30 days whatever a source row says; anything else keeps its row's period.</summary>
    public static int? Retention(bool googleDerived, int? rowRetentionDays) =>
        googleDerived
            ? Math.Min(rowRetentionDays ?? GoogleRetentionDays, GoogleRetentionDays)
            : rowRetentionDays;
}

/// <summary>
/// Counts reads per relationship, source and month against the plan's read budget and refuses before the provider is contacted;
/// stores each observation against the requesting relationship only. Tenant row security is set per transaction, so another
/// relationship in another tenant can never read a row, and a relationship filter keeps two relationships of one tenant apart.
/// </summary>
public sealed class PostgresObservationStore(string connectionString, TimeProvider clock)
{
    public static DateTime MonthStart(DateTimeOffset now) =>
        new(now.Year, now.Month, 1, 0, 0, 0, DateTimeKind.Unspecified);

    private async Task<(NpgsqlConnection Connection, NpgsqlTransaction Transaction)> OpenAsync(
        Guid tenantId,
        CancellationToken ct
    )
    {
        var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        var transaction = await connection.BeginTransactionAsync(ct);
        await using var scope = new NpgsqlCommand(
            "SELECT set_config('app.current_tenant_id', @tenant, true)",
            connection,
            transaction
        );
        scope.Parameters.AddWithValue("tenant", tenantId.ToString("D"));
        await scope.ExecuteNonQueryAsync(ct);
        return (connection, transaction);
    }

    /// <summary>True when the read may go ahead. A read over the budget is recorded as refused and nothing is called.</summary>
    public async Task<bool> TryReserveReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string source,
        int monthlyBudget,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await OpenAsync(tenantId, ct);
        await using (connection)
        await using (transaction)
        {
            var month = MonthStart(clock.GetUtcNow());
            // One advisory lock per relationship and month makes the count and the insert one decision under concurrency.
            await using (
                var gate = new NpgsqlCommand(
                    "SELECT pg_advisory_xact_lock(hashtextextended(@key, 0))",
                    connection,
                    transaction
                )
            )
            {
                gate.Parameters.AddWithValue(
                    "key",
                    $"{tenantId:N}:{relationshipId:N}:{month:yyyyMM}"
                );
                await gate.ExecuteNonQueryAsync(ct);
            }
            long used;
            await using (
                var count = new NpgsqlCommand(
                    "SELECT count(*) FROM business.observation_reads WHERE tenant_id=@t AND relationship_id=@r AND month_start=@m AND outcome <> 'REFUSED'",
                    connection,
                    transaction
                )
            )
            {
                count.Parameters.AddWithValue("t", tenantId);
                count.Parameters.AddWithValue("r", relationshipId);
                count.Parameters.AddWithValue("m", month);
                used = (long)(await count.ExecuteScalarAsync(ct))!;
            }
            var allowed = used < monthlyBudget;
            await RecordAsync(
                connection,
                transaction,
                tenantId,
                relationshipId,
                source,
                month,
                allowed ? "OK" : "REFUSED",
                allowed ? null : "read_budget_reached",
                ct
            );
            await transaction.CommitAsync(ct);
            return allowed;
        }
    }

    public async Task MarkFailedAsync(
        Guid tenantId,
        Guid relationshipId,
        string source,
        string failureCode,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await OpenAsync(tenantId, ct);
        await using (connection)
        await using (transaction)
        {
            await RecordAsync(
                connection,
                transaction,
                tenantId,
                relationshipId,
                source,
                MonthStart(clock.GetUtcNow()),
                "FAILED",
                failureCode,
                ct
            );
            await transaction.CommitAsync(ct);
        }
    }

    private static async Task RecordAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid tenantId,
        Guid relationshipId,
        string source,
        DateTime month,
        string outcome,
        string? failureCode,
        CancellationToken ct
    )
    {
        await using var insert = new NpgsqlCommand(
            "INSERT INTO business.observation_reads (tenant_id, relationship_id, source, month_start, outcome, failure_code) VALUES (@t,@r,@s,@m,@o,@f)",
            connection,
            transaction
        );
        insert.Parameters.AddWithValue("t", tenantId);
        insert.Parameters.AddWithValue("r", relationshipId);
        insert.Parameters.AddWithValue("s", source);
        insert.Parameters.AddWithValue("m", month);
        insert.Parameters.AddWithValue("o", outcome);
        insert.Parameters.AddWithValue("f", (object?)failureCode ?? DBNull.Value);
        await insert.ExecuteNonQueryAsync(ct);
    }

    public async Task StoreAsync(
        Guid tenantId,
        Guid relationshipId,
        string observationId,
        string source,
        string targetHash,
        string purpose,
        string targetClass,
        string status,
        decimal costRupees,
        int sourceCacheHours,
        IReadOnlyList<ObservationFact> facts,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var (connection, transaction) = await OpenAsync(tenantId, ct);
        await using (connection)
        await using (transaction)
        {
            var longest = facts
                .Select(f => ObservationPolicy.Retention(f.GoogleDerived, f.RetentionDays) ?? 365)
                .DefaultIfEmpty(1)
                .Max();
            await using (
                var insert = new NpgsqlCommand(
                    "INSERT INTO business.observations (observation_id, tenant_id, relationship_id, source, target_hash, purpose, target_class, status, cost_rupees, observed_at, expires_at) "
                        + "VALUES (@id,@t,@r,@s,@h,@p,@c,@st,@cost,@now,@exp)",
                    connection,
                    transaction
                )
            )
            {
                insert.Parameters.AddWithValue("id", observationId);
                insert.Parameters.AddWithValue("t", tenantId);
                insert.Parameters.AddWithValue("r", relationshipId);
                insert.Parameters.AddWithValue("s", source);
                insert.Parameters.AddWithValue("h", targetHash);
                insert.Parameters.AddWithValue("p", purpose);
                insert.Parameters.AddWithValue("c", targetClass);
                insert.Parameters.AddWithValue("st", status);
                insert.Parameters.AddWithValue("cost", costRupees);
                insert.Parameters.AddWithValue("now", now);
                insert.Parameters.AddWithValue("exp", now.AddDays(Math.Max(longest, 1)));
                await insert.ExecuteNonQueryAsync(ct);
            }
            foreach (var fact in facts)
            {
                var days = ObservationPolicy.Retention(fact.GoogleDerived, fact.RetentionDays);
                await using var row = new NpgsqlCommand(
                    "INSERT INTO business.observation_facts (observation_id, tenant_id, key, value_json, provenance, evidence_ref, google_derived, retention_days, expires_at) "
                        + "VALUES (@id,@t,@k,@v::jsonb,'OBSERVED',@e,@g,@d,@x)",
                    connection,
                    transaction
                );
                row.Parameters.AddWithValue("id", observationId);
                row.Parameters.AddWithValue("t", tenantId);
                row.Parameters.AddWithValue("k", fact.Key);
                row.Parameters.AddWithValue("v", fact.Value.GetRawText());
                row.Parameters.AddWithValue("e", fact.EvidenceRef);
                row.Parameters.AddWithValue("g", fact.GoogleDerived);
                row.Parameters.AddWithValue("d", (object?)days ?? DBNull.Value);
                row.Parameters.AddWithValue(
                    "x",
                    now.AddDays(days ?? Math.Max(sourceCacheHours / 24, 1))
                );
                await row.ExecuteNonQueryAsync(ct);
            }
            await transaction.CommitAsync(ct);
        }
    }

    /// <summary>The latest unexpired observation of this relationship for the target, or null. An expired Google-derived fact is never returned.</summary>
    public async Task<StoredObservation?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string source,
        string targetHash,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await OpenAsync(tenantId, ct);
        await using (connection)
        await using (transaction)
        {
            string? id = null,
                targetClass = null,
                status = null;
            DateTimeOffset observedAt = default;
            await using (
                var head = new NpgsqlCommand(
                    "SELECT observation_id, target_class, status, observed_at FROM business.observations "
                        + "WHERE tenant_id=@t AND relationship_id=@r AND source=@s AND target_hash=@h AND expires_at > now() ORDER BY observed_at DESC LIMIT 1",
                    connection,
                    transaction
                )
            )
            {
                head.Parameters.AddWithValue("t", tenantId);
                head.Parameters.AddWithValue("r", relationshipId);
                head.Parameters.AddWithValue("s", source);
                head.Parameters.AddWithValue("h", targetHash);
                await using var reader = await head.ExecuteReaderAsync(ct);
                if (await reader.ReadAsync(ct))
                {
                    id = reader.GetString(0);
                    targetClass = reader.GetString(1);
                    status = reader.GetString(2);
                    observedAt = reader.GetFieldValue<DateTimeOffset>(3);
                }
            }
            if (id is null)
                return null;
            var facts = new List<ObservationFact>();
            await using (
                var rows = new NpgsqlCommand(
                    "SELECT key, value_json::text, evidence_ref, google_derived, retention_days FROM business.observation_facts "
                        + "WHERE observation_id=@id AND tenant_id=@t AND expires_at > now() ORDER BY key",
                    connection,
                    transaction
                )
            )
            {
                rows.Parameters.AddWithValue("id", id);
                rows.Parameters.AddWithValue("t", tenantId);
                await using var reader = await rows.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    facts.Add(
                        new ObservationFact(
                            reader.GetString(0),
                            JsonDocument.Parse(reader.GetString(1)).RootElement.Clone(),
                            reader.GetString(2),
                            reader.GetBoolean(3),
                            reader.IsDBNull(4) ? null : reader.GetInt32(4)
                        )
                    );
            }
            await transaction.CommitAsync(ct);
            return new StoredObservation(id, source, targetClass!, status!, observedAt, facts);
        }
    }

    public async Task<int> PurgeExpiredAsync(CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT business.observation_purge_expired()",
            connection
        );
        return (int)(await command.ExecuteScalarAsync(ct))!;
    }
}

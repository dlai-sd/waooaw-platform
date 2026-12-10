// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4.2 B1 and §8 (observation_facts surfaced to context; row security by relationship)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R029, WC213-R034
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22

using System.Text.Json;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Observation;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>Opens a transaction in which row security sees one tenant and one relationship, and nothing else.</summary>
internal static class ScopedPostgres
{
    public static async Task<(
        NpgsqlConnection Connection,
        NpgsqlTransaction Transaction
    )> OpenAsync(string connectionString, Guid tenantId, Guid relationshipId, CancellationToken ct)
    {
        var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        var transaction = await connection.BeginTransactionAsync(ct);
        await using var scope = new NpgsqlCommand(
            "SELECT set_config('app.current_tenant_id', @tenant, true), set_config('app.current_relationship_id', @relationship, true)",
            connection,
            transaction
        );
        scope.Parameters.AddWithValue("tenant", tenantId.ToString("D"));
        scope.Parameters.AddWithValue("relationship", relationshipId.ToString("D"));
        await scope.ExecuteNonQueryAsync(ct);
        return (connection, transaction);
    }
}

/// <summary>The append-only store of Said and Observed facts. A second fact of one key and provenance is a new record with its own evidence.</summary>
public interface IContextFactStore
{
    /// <summary>False when the same key, provenance and evidence were already stored (an idempotent replay).</summary>
    Task<bool> AppendAsync(
        Guid tenantId,
        Guid relationshipId,
        ContextFact fact,
        string writtenBy,
        DateTimeOffset recordedAt,
        CancellationToken ct
    );

    /// <summary>Facts of this relationship that have not expired at <paramref name="now"/>, newest first.</summary>
    Task<IReadOnlyList<ContextFact>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset now,
        CancellationToken ct
    );
}

public sealed class InMemoryContextFactStore : IContextFactStore
{
    private readonly object gate = new();
    private readonly List<(Guid Tenant, Guid Relationship, ContextFact Fact)> rows = [];

    public Task<bool> AppendAsync(
        Guid tenantId,
        Guid relationshipId,
        ContextFact fact,
        string writtenBy,
        DateTimeOffset recordedAt,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (
                rows.Any(row =>
                    row.Tenant == tenantId
                    && row.Relationship == relationshipId
                    && row.Fact.Key == fact.Key
                    && row.Fact.Provenance == fact.Provenance
                    && row.Fact.EvidenceRef == fact.EvidenceRef
                )
            )
                return Task.FromResult(false);
            rows.Add((tenantId, relationshipId, fact));
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<ContextFact>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<ContextFact>>(
                rows.Where(row =>
                        row.Tenant == tenantId
                        && row.Relationship == relationshipId
                        && (row.Fact.ExpiresAt is null || row.Fact.ExpiresAt > now)
                    )
                    .Select(row => row.Fact)
                    .OrderByDescending(fact => fact.ObservedAt)
                    .ToArray()
            );
    }
}

public sealed class PostgresContextFactStore(string connectionString) : IContextFactStore
{
    public async Task<bool> AppendAsync(
        Guid tenantId,
        Guid relationshipId,
        ContextFact fact,
        string writtenBy,
        DateTimeOffset recordedAt,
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
                "INSERT INTO business.context_facts (tenant_id, relationship_id, key, provenance, written_by, value_json, evidence_ref, observed_at, google_derived, retention_days, expires_at, recorded_at) "
                    + "VALUES (@t,@r,@k,@p,@w,@v::jsonb,@e,@o,@g,@d,@x,@now) ON CONFLICT DO NOTHING",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("t", tenantId);
            insert.Parameters.AddWithValue("r", relationshipId);
            insert.Parameters.AddWithValue("k", fact.Key);
            insert.Parameters.AddWithValue("p", fact.Provenance);
            insert.Parameters.AddWithValue("w", writtenBy);
            insert.Parameters.AddWithValue("v", fact.Value.GetRawText());
            insert.Parameters.AddWithValue("e", fact.EvidenceRef);
            insert.Parameters.AddWithValue("o", fact.ObservedAt);
            insert.Parameters.AddWithValue("g", fact.GoogleDerived);
            insert.Parameters.AddWithValue("d", (object?)fact.RetentionDays ?? DBNull.Value);
            insert.Parameters.AddWithValue("x", (object?)fact.ExpiresAt ?? DBNull.Value);
            insert.Parameters.AddWithValue("now", recordedAt);
            var written = await insert.ExecuteNonQueryAsync(ct) > 0;
            await transaction.CommitAsync(ct);
            return written;
        }
    }

    public async Task<IReadOnlyList<ContextFact>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset now,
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
            await using var select = new NpgsqlCommand(
                "SELECT key, provenance, value_json::text, evidence_ref, observed_at, google_derived, retention_days, expires_at FROM business.context_facts "
                    + "WHERE tenant_id=@t AND relationship_id=@r AND (expires_at IS NULL OR expires_at > @now) ORDER BY observed_at DESC, key",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            select.Parameters.AddWithValue("now", now);
            var facts = new List<ContextFact>();
            await using var reader = await select.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                facts.Add(
                    new ContextFact(
                        reader.GetString(0),
                        reader.GetString(1),
                        JsonDocument.Parse(reader.GetString(2)).RootElement.Clone(),
                        reader.GetString(3),
                        reader.GetFieldValue<DateTimeOffset>(4),
                        reader.GetBoolean(5),
                        reader.IsDBNull(6) ? null : reader.GetInt32(6),
                        reader.IsDBNull(7) ? null : reader.GetFieldValue<DateTimeOffset>(7)
                    )
                );
            return facts;
        }
    }
}

/// <summary>The facts the platform observed (pack C), read for one relationship only. Expired facts are never returned.</summary>
public interface IObservationFactSource
{
    Task<IReadOnlyList<ContextFact>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset now,
        CancellationToken ct
    );
}

public sealed class PostgresObservationFactSource(string connectionString) : IObservationFactSource
{
    public async Task<IReadOnlyList<ContextFact>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset now,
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
            await using var select = new NpgsqlCommand(
                "SELECT f.key, f.value_json::text, f.evidence_ref, f.google_derived, f.retention_days, o.observed_at, f.expires_at, o.observation_id "
                    + "FROM business.observation_facts f JOIN business.observations o ON o.observation_id = f.observation_id "
                    + "WHERE o.tenant_id=@t AND o.relationship_id=@r AND f.tenant_id=@t AND f.expires_at > @now ORDER BY o.observed_at DESC, f.key",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            select.Parameters.AddWithValue("now", now);
            var facts = new List<ContextFact>();
            await using var reader = await select.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                facts.Add(
                    new ContextFact(
                        reader.GetString(0),
                        ContextProvenance.Observed,
                        JsonDocument.Parse(reader.GetString(1)).RootElement.Clone(),
                        reader.GetString(2),
                        reader.GetFieldValue<DateTimeOffset>(5),
                        reader.GetBoolean(3),
                        ObservationPolicy.Retention(
                            reader.GetBoolean(3),
                            reader.IsDBNull(4) ? null : reader.GetInt32(4)
                        ),
                        reader.GetFieldValue<DateTimeOffset>(6),
                        "observation:" + reader.GetString(7)
                    )
                );
            return facts;
        }
    }
}

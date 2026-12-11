// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §6 (publication_intents with operation_family, publication_events; WC217-R003, WC217-R004)
// Constitutional basis: C-023, C-026, C-059, C-062, C-063

using Npgsql;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>One line of the append-only history of an intent. Codes and states only.</summary>
public sealed record PublicationEvent(
    Guid IntentId,
    Guid TenantId,
    string State,
    string? Code,
    DateTimeOffset At
);

public sealed class InMemoryPublicationIntentStore(TimeProvider? clock = null)
    : IPublicationIntentStore
{
    private readonly object _gate = new();
    private readonly Dictionary<(Guid Tenant, string Key), PublicationIntent> _byKey = [];
    private readonly List<PublicationEvent> _events = [];

    private DateTimeOffset Now => (clock ?? TimeProvider.System).GetUtcNow();

    public IReadOnlyList<PublicationEvent> Events
    {
        get
        {
            lock (_gate)
                return [.. _events];
        }
    }

    public Task<(PublicationIntent Intent, bool Created)> BeginAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        string idempotencyKey,
        string requestDigest,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            if (_byKey.TryGetValue((tenantId, idempotencyKey), out var existing))
                return
                    existing.RequestDigest == requestDigest
                    && existing.RelationshipId == relationshipId
                    ? Task.FromResult((existing, false))
                    : Task.FromException<(PublicationIntent, bool)>(
                        new IdempotencyConflictException()
                    );
            var now = Now;
            var intent = new PublicationIntent(
                Guid.NewGuid(),
                tenantId,
                relationshipId,
                family,
                operation,
                idempotencyKey,
                requestDigest,
                PublicationStates.Requested,
                null,
                null,
                null,
                null,
                null,
                now,
                now
            );
            _byKey[(tenantId, idempotencyKey)] = intent;
            _events.Add(new PublicationEvent(intent.IntentId, tenantId, intent.State, null, now));
            return Task.FromResult((intent, true));
        }
    }

    public Task SaveAsync(PublicationIntent intent, CancellationToken ct)
    {
        lock (_gate)
        {
            if (
                !_byKey.TryGetValue((intent.TenantId, intent.IdempotencyKey), out var stored)
                || stored.IntentId != intent.IntentId
            )
                return Task.FromException(
                    new InvalidOperationException("publication_intent_not_found")
                );
            _byKey[(intent.TenantId, intent.IdempotencyKey)] = intent;
            _events.Add(
                new PublicationEvent(
                    intent.IntentId,
                    intent.TenantId,
                    intent.State,
                    intent.Code,
                    intent.UpdatedAt
                )
            );
            return Task.CompletedTask;
        }
    }

    public Task<PublicationIntent?> FindAsync(
        Guid tenantId,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(_byKey.GetValueOrDefault((tenantId, idempotencyKey)));
    }

    public Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
        string family,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<PublicationIntent>>([
                .. _byKey.Values.Where(intent =>
                    intent.Family == family && intent.State == PublicationStates.Reconciling
                ),
            ]);
    }
}

/// <summary>
/// The Postgres store: row security by tenant and relationship, unique on <c>(tenant_id, idempotency_key)</c>, an append-only
/// <c>publication_events</c> history, and a definer function for the cross-tenant list the reconciliation worker needs.
/// </summary>
public sealed class PostgresPublicationIntentStore(
    string connectionString,
    TimeProvider? clock = null
) : IPublicationIntentStore
{
    private const string Columns =
        "intent_id, tenant_id, relationship_id, operation_family, operation, idempotency_key, canonical_request_hash, state, step_ref, provider_correlation, publication_ref, receipt_digest, code, created_at, updated_at";

    private DateTimeOffset Now => (clock ?? TimeProvider.System).GetUtcNow();

    public async Task<(PublicationIntent Intent, bool Created)> BeginAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        string idempotencyKey,
        string requestDigest,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await OpenAsync(tenantId, relationshipId, ct);
        await using (connection)
        await using (transaction)
        {
            var now = Now;
            int inserted;
            await using (
                var insert = new NpgsqlCommand(
                    $"INSERT INTO business.publication_intents ({Columns}) VALUES (@id, @t, @r, @f, @o, @k, @h, 'REQUESTED', NULL, NULL, NULL, NULL, NULL, @now, @now) ON CONFLICT (tenant_id, idempotency_key) DO NOTHING",
                    connection,
                    transaction
                )
            )
            {
                insert.Parameters.AddWithValue("id", Guid.NewGuid());
                insert.Parameters.AddWithValue("t", tenantId);
                insert.Parameters.AddWithValue("r", relationshipId);
                insert.Parameters.AddWithValue("f", family);
                insert.Parameters.AddWithValue("o", operation);
                insert.Parameters.AddWithValue("k", idempotencyKey);
                insert.Parameters.AddWithValue("h", requestDigest);
                insert.Parameters.AddWithValue("now", now.ToUniversalTime());
                inserted = await insert.ExecuteNonQueryAsync(ct);
            }
            var stored =
                await ReadByKeyAsync(connection, transaction, tenantId, idempotencyKey, ct)
                ?? throw new IdempotencyConflictException();
            if (stored.RequestDigest != requestDigest || stored.RelationshipId != relationshipId)
                throw new IdempotencyConflictException();
            if (inserted == 1)
                await AppendEventAsync(connection, transaction, stored, ct);
            await transaction.CommitAsync(ct);
            return (stored, inserted == 1);
        }
    }

    public async Task SaveAsync(PublicationIntent intent, CancellationToken ct)
    {
        var (connection, transaction) = await OpenAsync(intent.TenantId, intent.RelationshipId, ct);
        await using (connection)
        await using (transaction)
        {
            var saved = intent;
            int updated;
            await using (
                var update = new NpgsqlCommand(
                    "UPDATE business.publication_intents SET state = @s, step_ref = @sr, provider_correlation = @pc, publication_ref = @pr, receipt_digest = @rd, code = @c, updated_at = @u WHERE intent_id = @id AND tenant_id = @t",
                    connection,
                    transaction
                )
            )
            {
                update.Parameters.AddWithValue("s", saved.State);
                update.Parameters.AddWithValue("sr", (object?)saved.StepRef ?? DBNull.Value);
                update.Parameters.AddWithValue(
                    "pc",
                    (object?)saved.ProviderCorrelation ?? DBNull.Value
                );
                update.Parameters.AddWithValue("pr", (object?)saved.PublicationRef ?? DBNull.Value);
                update.Parameters.AddWithValue("rd", (object?)saved.ReceiptDigest ?? DBNull.Value);
                update.Parameters.AddWithValue("c", (object?)saved.Code ?? DBNull.Value);
                update.Parameters.AddWithValue("u", saved.UpdatedAt.ToUniversalTime());
                update.Parameters.AddWithValue("id", saved.IntentId);
                update.Parameters.AddWithValue("t", saved.TenantId);
                updated = await update.ExecuteNonQueryAsync(ct);
            }
            if (updated != 1)
                throw new InvalidOperationException("publication_intent_not_found");
            await AppendEventAsync(connection, transaction, saved, ct);
            await transaction.CommitAsync(ct);
        }
    }

    public async Task<PublicationIntent?> FindAsync(
        Guid tenantId,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await OpenAsync(tenantId, null, ct);
        await using (connection)
        await using (transaction)
        {
            var found = await ReadByKeyAsync(connection, transaction, tenantId, idempotencyKey, ct);
            await transaction.CommitAsync(ct);
            return found;
        }
    }

    public async Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
        string family,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var select = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.publication_intents_reconciling(@f)",
            connection
        );
        select.Parameters.AddWithValue("f", family);
        await using var reader = await select.ExecuteReaderAsync(ct);
        var intents = new List<PublicationIntent>();
        while (await reader.ReadAsync(ct))
            intents.Add(Map(reader));
        return intents;
    }

    // The tenant is always set; the relationship only when the caller knows it (a read by key does not).
    private async Task<(NpgsqlConnection Connection, NpgsqlTransaction Transaction)> OpenAsync(
        Guid tenantId,
        Guid? relationshipId,
        CancellationToken ct
    )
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
        scope.Parameters.AddWithValue(
            "relationship",
            relationshipId?.ToString("D") ?? string.Empty
        );
        await scope.ExecuteNonQueryAsync(ct);
        return (connection, transaction);
    }

    private static async Task<PublicationIntent?> ReadByKeyAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid tenantId,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        await using var select = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.publication_intents WHERE tenant_id = @t AND idempotency_key = @k",
            connection,
            transaction
        );
        select.Parameters.AddWithValue("t", tenantId);
        select.Parameters.AddWithValue("k", idempotencyKey);
        await using var reader = await select.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct) ? Map(reader) : null;
    }

    private static async Task AppendEventAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        PublicationIntent intent,
        CancellationToken ct
    )
    {
        await using var insert = new NpgsqlCommand(
            "INSERT INTO business.publication_events (event_id, intent_id, tenant_id, relationship_id, state, code, recorded_at) VALUES (@e, @i, @t, @r, @s, @c, @at)",
            connection,
            transaction
        );
        insert.Parameters.AddWithValue("e", Guid.NewGuid());
        insert.Parameters.AddWithValue("i", intent.IntentId);
        insert.Parameters.AddWithValue("t", intent.TenantId);
        insert.Parameters.AddWithValue("r", intent.RelationshipId);
        insert.Parameters.AddWithValue("s", intent.State);
        insert.Parameters.AddWithValue("c", (object?)intent.Code ?? DBNull.Value);
        insert.Parameters.AddWithValue("at", intent.UpdatedAt.ToUniversalTime());
        await insert.ExecuteNonQueryAsync(ct);
    }

    private static PublicationIntent Map(NpgsqlDataReader reader) =>
        new(
            reader.GetGuid(0),
            reader.GetGuid(1),
            reader.GetGuid(2),
            reader.GetString(3),
            reader.GetString(4),
            reader.GetString(5),
            reader.GetString(6),
            reader.GetString(7),
            reader.IsDBNull(8) ? null : reader.GetString(8),
            reader.IsDBNull(9) ? null : reader.GetString(9),
            reader.IsDBNull(10) ? null : reader.GetString(10),
            reader.IsDBNull(11) ? null : reader.GetString(11),
            reader.IsDBNull(12) ? null : reader.GetString(12),
            reader.GetFieldValue<DateTimeOffset>(13),
            reader.GetFieldValue<DateTimeOffset>(14)
        );
}

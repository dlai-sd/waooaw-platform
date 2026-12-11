// Implements: architecture/reference/components/dma-executors-pack.md §5.5, §5.11 GX-ADS-R007, GX-ADS-R008, GX-ADS-R015 (WC218-R039, WC218-R040, WC218-R047, WC218-R048, WC218-R055)
// Constitutional basis: C-023, C-041, C-043, C-056, C-059, C-062, C-063, ADR-069

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Npgsql;
using NpgsqlTypes;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>
/// One approved boost on the owner's ad account. The row is created when the cost reservation is taken, so the reservation and the
/// campaign are one record: <c>PendingTerms</c> is a budget change (an approved successor) waiting for its provider call. <c>CreateDecisionId</c> is the
/// Constitutional Engine decision of the approved create, which a safe-direction pause cites as its parent. <c>LatchedTrigger</c> is a
/// stop condition already latched in the platform. Nothing here is a credential.
/// </summary>
public sealed record BoostCampaign(
    Guid CampaignId,
    Guid TenantId,
    Guid RelationshipId,
    string IdempotencyKey,
    Guid ItemId,
    int ItemVersion,
    string ArtifactDigest,
    BoostTerms Terms,
    string State,
    string? ProviderCampaignRef,
    Guid? CreateDecisionId,
    BoostTerms? PendingTerms,
    int PendingItemVersion,
    string? PendingDigest,
    string? PendingRequestRef,
    long SpentMinor,
    long DrawnMinor,
    string? LatchedTrigger,
    bool SpendBlocked,
    int Version,
    DateTimeOffset CreatedAt,
    DateTimeOffset UpdatedAt
)
{
    /// <summary>What this campaign still holds against the customer's allowance: the larger of its cap and a pending change, less what is already spent.</summary>
    public long HeldMinor(DateTimeOffset now)
    {
        if (State is AdsCampaignStates.Failed or AdsCampaignStates.Superseded)
            return 0;
        if (State == AdsCampaignStates.Paused && Terms.EndsAt <= now)
            return 0;
        return Math.Max(
            0,
            Math.Max(Terms.TotalCapMinor, PendingTerms?.TotalCapMinor ?? 0) - SpentMinor
        );
    }
}

public sealed record BoostCampaignRef(Guid TenantId, Guid RelationshipId, Guid CampaignId);

/// <summary>The same rules as the database, in memory: one row per (tenant, idempotency key), a versioned save.</summary>
public interface IBoostCampaignStore
{
    Task<(BoostCampaign Campaign, bool Created)> BeginAsync(
        BoostCampaign candidate,
        CancellationToken ct
    );

    Task<BoostCampaign?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    );

    /// <summary>The campaign a request reference (the idempotency key of its create) made.</summary>
    Task<BoostCampaign?> FindByRequestRefAsync(
        Guid tenantId,
        Guid relationshipId,
        string idempotencyKey,
        CancellationToken ct
    );

    Task<bool> TrySaveAsync(BoostCampaign updated, int expectedVersion, CancellationToken ct);

    Task<IReadOnlyList<BoostCampaign>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );

    /// <summary>The running boosts of every relationship (identifiers only), for the spend monitor.</summary>
    Task<IReadOnlyList<BoostCampaignRef>> ListLiveAsync(CancellationToken ct);
}

public static class BoostCampaignStoreExtensions
{
    /// <summary>Reads, changes and saves under the version, trying again when another writer got there first.</summary>
    public static async Task<BoostCampaign?> UpdateAsync(
        this IBoostCampaignStore store,
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        Func<BoostCampaign, BoostCampaign> change,
        TimeProvider clock,
        CancellationToken ct
    )
    {
        for (var attempt = 0; attempt < 5; attempt++)
        {
            var current = await store.GetAsync(tenantId, relationshipId, campaignId, ct);
            if (current is null)
                return null;
            var changed = change(current) with { UpdatedAt = clock.GetUtcNow() };
            if (await store.TrySaveAsync(changed, current.Version, ct))
                return changed with { Version = current.Version + 1 };
        }
        return null;
    }
}

public sealed class InMemoryBoostCampaignStore : IBoostCampaignStore
{
    private readonly object gate = new();
    private readonly Dictionary<Guid, BoostCampaign> rows = [];

    public Task<(BoostCampaign Campaign, bool Created)> BeginAsync(
        BoostCampaign candidate,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var existing = rows.Values.FirstOrDefault(row =>
                row.TenantId == candidate.TenantId && row.IdempotencyKey == candidate.IdempotencyKey
            );
            if (existing is not null)
                return Task.FromResult((existing, false));
            rows[candidate.CampaignId] = candidate;
            return Task.FromResult((candidate, true));
        }
    }

    public Task<BoostCampaign?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                rows.TryGetValue(campaignId, out var row)
                && row.TenantId == tenantId
                && row.RelationshipId == relationshipId
                    ? row
                    : null
            );
    }

    public Task<BoostCampaign?> FindByRequestRefAsync(
        Guid tenantId,
        Guid relationshipId,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                rows.Values.FirstOrDefault(row =>
                    row.TenantId == tenantId
                    && row.RelationshipId == relationshipId
                    && row.IdempotencyKey == idempotencyKey
                )
            );
    }

    public Task<bool> TrySaveAsync(BoostCampaign updated, int expectedVersion, CancellationToken ct)
    {
        lock (gate)
        {
            if (
                !rows.TryGetValue(updated.CampaignId, out var current)
                || current.TenantId != updated.TenantId
                || current.RelationshipId != updated.RelationshipId
                || current.Version != expectedVersion
            )
                return Task.FromResult(false);
            rows[updated.CampaignId] = updated with
            {
                IdempotencyKey = current.IdempotencyKey,
                Version = expectedVersion + 1,
            };
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<BoostCampaign>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<BoostCampaign>>(
                rows.Values.Where(row =>
                        row.TenantId == tenantId && row.RelationshipId == relationshipId
                    )
                    .OrderBy(row => row.CreatedAt)
                    .ToList()
            );
    }

    public Task<IReadOnlyList<BoostCampaignRef>> ListLiveAsync(CancellationToken ct)
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<BoostCampaignRef>>(
                rows.Values.Where(row => AdsCampaignStates.IsLive(row.State))
                    .Select(row => new BoostCampaignRef(
                        row.TenantId,
                        row.RelationshipId,
                        row.CampaignId
                    ))
                    .ToList()
            );
    }
}

/// <summary><c>business.ads_boost_campaigns</c> through the application role, in a transaction scoped to one tenant and one relationship; only the monitor's lookup uses the identifier-only function.</summary>
public sealed class PostgresBoostCampaignStore(string connectionString) : IBoostCampaignStore
{
    private const string Select =
        "SELECT data FROM business.ads_boost_campaigns WHERE tenant_id=@t AND relationship_id=@r";

    public async Task<(BoostCampaign Campaign, bool Created)> BeginAsync(
        BoostCampaign candidate,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            candidate.TenantId,
            candidate.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.ads_boost_campaigns (campaign_id, tenant_id, relationship_id, idempotency_key, state, spend_blocked, data, version, created_at, updated_at) "
                    + "VALUES (@id,@t,@r,@key,@state,@blocked,@data,@version,@created,@updated) ON CONFLICT (tenant_id, idempotency_key) DO NOTHING",
                connection,
                transaction
            );
            Bind(insert, candidate);
            var created = await insert.ExecuteNonQueryAsync(ct) == 1;
            await using var read = new NpgsqlCommand(
                Select + " AND idempotency_key=@key",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", candidate.TenantId);
            read.Parameters.AddWithValue("r", candidate.RelationshipId);
            read.Parameters.AddWithValue("key", candidate.IdempotencyKey);
            var stored = Read((string)(await read.ExecuteScalarAsync(ct))!);
            await transaction.CommitAsync(ct);
            return (stored, created);
        }
    }

    public Task<BoostCampaign?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    ) =>
        ReadOneAsync(
            tenantId,
            relationshipId,
            " AND campaign_id=@value",
            ("value", campaignId),
            ct
        );

    public Task<BoostCampaign?> FindByRequestRefAsync(
        Guid tenantId,
        Guid relationshipId,
        string idempotencyKey,
        CancellationToken ct
    ) =>
        ReadOneAsync(
            tenantId,
            relationshipId,
            " AND idempotency_key=@value",
            ("value", idempotencyKey),
            ct
        );

    public async Task<bool> TrySaveAsync(
        BoostCampaign updated,
        int expectedVersion,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            updated.TenantId,
            updated.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            var next = updated with { Version = expectedVersion + 1 };
            await using var command = new NpgsqlCommand(
                "UPDATE business.ads_boost_campaigns SET state=@state, spend_blocked=@blocked, data=@data, version=@version, updated_at=@updated "
                    + "WHERE campaign_id=@id AND tenant_id=@t AND relationship_id=@r AND version=@expected",
                connection,
                transaction
            );
            Bind(command, next);
            command.Parameters.AddWithValue("expected", expectedVersion);
            var rows = await command.ExecuteNonQueryAsync(ct);
            await transaction.CommitAsync(ct);
            return rows == 1;
        }
    }

    public async Task<IReadOnlyList<BoostCampaign>> ListAsync(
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
                Select + " ORDER BY created_at",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("t", tenantId);
            command.Parameters.AddWithValue("r", relationshipId);
            var found = new List<BoostCampaign>();
            await using var reader = await command.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                found.Add(Read(reader.GetString(0)));
            return found;
        }
    }

    public async Task<IReadOnlyList<BoostCampaignRef>> ListLiveAsync(CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT tenant_id, relationship_id, campaign_id FROM business.wc218_ads_live_campaigns()",
            connection
        );
        var found = new List<BoostCampaignRef>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            found.Add(
                new BoostCampaignRef(reader.GetGuid(0), reader.GetGuid(1), reader.GetGuid(2))
            );
        return found;
    }

    private async Task<BoostCampaign?> ReadOneAsync(
        Guid tenantId,
        Guid relationshipId,
        string where,
        (string Name, object Value) parameter,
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
            await using var command = new NpgsqlCommand(Select + where, connection, transaction);
            command.Parameters.AddWithValue("t", tenantId);
            command.Parameters.AddWithValue("r", relationshipId);
            command.Parameters.AddWithValue(parameter.Name, parameter.Value);
            return await command.ExecuteScalarAsync(ct) is string data ? Read(data) : null;
        }
    }

    private static BoostCampaign Read(string data) =>
        JsonSerializer.Deserialize<BoostCampaign>(data)!;

    private static void Bind(NpgsqlCommand command, BoostCampaign campaign)
    {
        command.Parameters.AddWithValue("id", campaign.CampaignId);
        command.Parameters.AddWithValue("t", campaign.TenantId);
        command.Parameters.AddWithValue("r", campaign.RelationshipId);
        command.Parameters.AddWithValue("key", campaign.IdempotencyKey);
        command.Parameters.AddWithValue("state", campaign.State);
        command.Parameters.AddWithValue("blocked", campaign.SpendBlocked);
        command.Parameters.Add(
            new NpgsqlParameter("data", NpgsqlDbType.Jsonb)
            {
                Value = JsonSerializer.Serialize(campaign),
            }
        );
        command.Parameters.AddWithValue("version", campaign.Version);
        command.Parameters.AddWithValue("created", campaign.CreatedAt.ToUniversalTime());
        command.Parameters.AddWithValue("updated", campaign.UpdatedAt.ToUniversalTime());
    }
}

public static class SafeDirectionActions
{
    public const string PauseBoost = "PAUSE_BOOST";
    public const string CancelQueuedSends = "CANCEL_QUEUED_SENDS";
}

/// <summary>
/// One durable row of the safe-direction journal (ADR-069 decision 6): what was done, because of which latched trigger, citing which
/// decision. The id is deterministic, so a repeat is the same row. <c>SubmittedAt</c> is set when <c>SPEND_HALT_RECORDED</c> reached the
/// Constitutional Engine; <c>SubmitDelaySeconds</c> is how long after the row was written that was.
/// </summary>
public sealed record SafeDirectionRow(
    Guid JournalId,
    long Sequence,
    Guid TenantId,
    Guid RelationshipId,
    Guid CampaignId,
    string Action,
    string Trigger,
    Guid ParentDecisionId,
    DateTimeOffset CreatedAt,
    DateTimeOffset? ProviderCalledAt,
    string? ProviderOutcome,
    DateTimeOffset? SubmittedAt,
    int? SubmitDelaySeconds,
    DateTimeOffset? AlertedAt
);

public static class SafeDirectionIds
{
    /// <summary>The same tenant, relationship, campaign, action and trigger always give the same id.</summary>
    public static Guid For(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        string action,
        string trigger
    )
    {
        var hash = SHA256.HashData(
            Encoding.UTF8.GetBytes(
                $"safe-direction|{tenantId:N}|{relationshipId:N}|{campaignId:N}|{action}|{trigger}"
            )
        );
        return new Guid(hash.AsSpan(0, 16));
    }
}

public interface ISafeDirectionJournal
{
    /// <summary>Writes the row before the provider call; a row with this id is returned as stored.</summary>
    Task<SafeDirectionRow> AppendAsync(SafeDirectionRow row, CancellationToken ct);

    Task<SafeDirectionRow?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        CancellationToken ct
    );

    Task RecordProviderCallAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        string outcome,
        CancellationToken ct
    );

    Task MarkSubmittedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        int delaySeconds,
        CancellationToken ct
    );

    Task MarkAlertedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        CancellationToken ct
    );

    /// <summary>Rows not yet submitted to the engine, in the order they were written, across every relationship.</summary>
    Task<IReadOnlyList<SafeDirectionRow>> ListUnsubmittedAsync(CancellationToken ct);
}

public sealed class InMemorySafeDirectionJournal : ISafeDirectionJournal
{
    private readonly object gate = new();
    private readonly List<SafeDirectionRow> rows = [];

    public Task<SafeDirectionRow> AppendAsync(SafeDirectionRow row, CancellationToken ct)
    {
        lock (gate)
        {
            var existing = rows.FirstOrDefault(item => item.JournalId == row.JournalId);
            if (existing is not null)
                return Task.FromResult(existing);
            var stored = row with { Sequence = rows.Count + 1 };
            rows.Add(stored);
            return Task.FromResult(stored);
        }
    }

    public Task<SafeDirectionRow?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                rows.FirstOrDefault(item =>
                    item.JournalId == journalId
                    && item.TenantId == tenantId
                    && item.RelationshipId == relationshipId
                )
            );
    }

    public Task RecordProviderCallAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        string outcome,
        CancellationToken ct
    ) =>
        Change(
            journalId,
            tenantId,
            relationshipId,
            row => row with { ProviderCalledAt = at, ProviderOutcome = outcome }
        );

    public Task MarkSubmittedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        int delaySeconds,
        CancellationToken ct
    ) =>
        Change(
            journalId,
            tenantId,
            relationshipId,
            row => row with { SubmittedAt = at, SubmitDelaySeconds = delaySeconds }
        );

    public Task MarkAlertedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        CancellationToken ct
    ) => Change(journalId, tenantId, relationshipId, row => row with { AlertedAt = at });

    public Task<IReadOnlyList<SafeDirectionRow>> ListUnsubmittedAsync(CancellationToken ct)
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<SafeDirectionRow>>(
                rows.Where(row => row.SubmittedAt is null).OrderBy(row => row.Sequence).ToList()
            );
    }

    private Task Change(
        Guid journalId,
        Guid tenantId,
        Guid relationshipId,
        Func<SafeDirectionRow, SafeDirectionRow> change
    )
    {
        lock (gate)
        {
            var index = rows.FindIndex(row =>
                row.JournalId == journalId
                && row.TenantId == tenantId
                && row.RelationshipId == relationshipId
            );
            if (index >= 0)
                rows[index] = change(rows[index]);
        }
        return Task.CompletedTask;
    }
}

/// <summary><c>business.safe_direction_journal</c>: in the database, written before the provider call, append-only. The recovery pass finds rows through the identifier-only function and reads each under its own scope.</summary>
public sealed class PostgresSafeDirectionJournal(string connectionString) : ISafeDirectionJournal
{
    private const string Columns =
        "journal_id, sequence, tenant_id, relationship_id, campaign_id, action, trigger_code, parent_decision_id, created_at, "
        + "provider_called_at, provider_outcome, submitted_at, submit_delay_seconds, alerted_at";

    public async Task<SafeDirectionRow> AppendAsync(SafeDirectionRow row, CancellationToken ct)
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            row.TenantId,
            row.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.safe_direction_journal (journal_id, tenant_id, relationship_id, campaign_id, action, trigger_code, parent_decision_id, created_at) "
                    + "VALUES (@id,@t,@r,@campaign,@action,@trigger,@parent,@created) ON CONFLICT (journal_id) DO NOTHING",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("id", row.JournalId);
            insert.Parameters.AddWithValue("t", row.TenantId);
            insert.Parameters.AddWithValue("r", row.RelationshipId);
            insert.Parameters.AddWithValue("campaign", row.CampaignId);
            insert.Parameters.AddWithValue("action", row.Action);
            insert.Parameters.AddWithValue("trigger", row.Trigger);
            insert.Parameters.AddWithValue("parent", row.ParentDecisionId);
            insert.Parameters.AddWithValue("created", row.CreatedAt.ToUniversalTime());
            await insert.ExecuteNonQueryAsync(ct);
            var stored = await ReadAsync(connection, transaction, row.JournalId, ct);
            await transaction.CommitAsync(ct);
            return stored!;
        }
    }

    public async Task<SafeDirectionRow?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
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
            return await ReadAsync(connection, transaction, journalId, ct);
    }

    public Task RecordProviderCallAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        string outcome,
        CancellationToken ct
    ) =>
        UpdateAsync(
            tenantId,
            relationshipId,
            journalId,
            "provider_called_at=@at, provider_outcome=@outcome",
            command =>
            {
                command.Parameters.AddWithValue("at", at.ToUniversalTime());
                command.Parameters.AddWithValue("outcome", outcome);
            },
            ct
        );

    public Task MarkSubmittedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        int delaySeconds,
        CancellationToken ct
    ) =>
        UpdateAsync(
            tenantId,
            relationshipId,
            journalId,
            "submitted_at=@at, submit_delay_seconds=@delay",
            command =>
            {
                command.Parameters.AddWithValue("at", at.ToUniversalTime());
                command.Parameters.AddWithValue("delay", delaySeconds);
            },
            ct
        );

    public Task MarkAlertedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        UpdateAsync(
            tenantId,
            relationshipId,
            journalId,
            "alerted_at=@at",
            command => command.Parameters.AddWithValue("at", at.ToUniversalTime()),
            ct
        );

    public async Task<IReadOnlyList<SafeDirectionRow>> ListUnsubmittedAsync(CancellationToken ct)
    {
        var scopes = new List<(Guid Tenant, Guid Relationship, Guid Journal)>();
        await using (var connection = new NpgsqlConnection(connectionString))
        {
            await connection.OpenAsync(ct);
            await using var command = new NpgsqlCommand(
                "SELECT tenant_id, relationship_id, journal_id FROM business.wc218_safe_direction_unsubmitted()",
                connection
            );
            await using var reader = await command.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                scopes.Add((reader.GetGuid(0), reader.GetGuid(1), reader.GetGuid(2)));
        }
        var rows = new List<SafeDirectionRow>();
        foreach (var (tenant, relationship, journal) in scopes)
            if (await GetAsync(tenant, relationship, journal, ct) is { } row)
                rows.Add(row);
        return rows;
    }

    private async Task UpdateAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid journalId,
        string set,
        Action<NpgsqlCommand> bind,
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
                $"UPDATE business.safe_direction_journal SET {set} WHERE journal_id=@id AND tenant_id=@t AND relationship_id=@r",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("id", journalId);
            command.Parameters.AddWithValue("t", tenantId);
            command.Parameters.AddWithValue("r", relationshipId);
            bind(command);
            await command.ExecuteNonQueryAsync(ct);
            await transaction.CommitAsync(ct);
        }
    }

    private static async Task<SafeDirectionRow?> ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid journalId,
        CancellationToken ct
    )
    {
        await using var command = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.safe_direction_journal WHERE journal_id=@id",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("id", journalId);
        await using var reader = await command.ExecuteReaderAsync(ct);
        if (!await reader.ReadAsync(ct))
            return null;
        return new SafeDirectionRow(
            reader.GetGuid(0),
            reader.GetInt64(1),
            reader.GetGuid(2),
            reader.GetGuid(3),
            reader.GetGuid(4),
            reader.GetString(5),
            reader.GetString(6),
            reader.GetGuid(7),
            reader.GetFieldValue<DateTimeOffset>(8),
            reader.IsDBNull(9) ? null : reader.GetFieldValue<DateTimeOffset>(9),
            reader.IsDBNull(10) ? null : reader.GetString(10),
            reader.IsDBNull(11) ? null : reader.GetFieldValue<DateTimeOffset>(11),
            reader.IsDBNull(12) ? null : reader.GetInt32(12),
            reader.IsDBNull(13) ? null : reader.GetFieldValue<DateTimeOffset>(13)
        );
    }
}

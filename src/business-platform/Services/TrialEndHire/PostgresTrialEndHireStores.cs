// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.7, §6.8 and architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.6 (WC220-R031 to WC220-R035, WC220-R048, WC220-R055)
// Constitutional basis: C-001, C-059, C-101

using Npgsql;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

internal static class TrialPg
{
    public static async Task<NpgsqlConnection> OpenAsync(
        string connectionString,
        CancellationToken cancellationToken
    )
    {
        var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(cancellationToken);
        return connection;
    }

    public static void Add(NpgsqlCommand command, string name, object? value) =>
        command.Parameters.AddWithValue(
            name,
            value switch
            {
                null => DBNull.Value,
                DateTimeOffset moment => moment.ToUniversalTime(),
                _ => value,
            }
        );
}

public sealed class PostgresTrialHireLinkStore(string connectionString) : ITrialHireLinkStore
{
    private const string Columns =
        "tenant_id, hire_relationship_id, trial_id, trial_relationship_id, link_kind, linked_at, carry_completed_at, acquisition_intent_id";

    // No conflict target: the primary key (one link per hire) and the unique claim on the trial (one hire per trial) both make this a no-op.
    public async Task<bool> AddAsync(TrialHireLink link, CancellationToken cancellationToken)
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "INSERT INTO business.trial_hire_links "
                + "(tenant_id, hire_relationship_id, trial_id, trial_relationship_id, link_kind, linked_at, acquisition_intent_id) "
                + "VALUES (@t, @h, @trial, @tr, @k, @at, @intent) ON CONFLICT DO NOTHING",
            connection
        );
        TrialPg.Add(command, "t", link.TenantId);
        TrialPg.Add(command, "h", link.HireRelationshipId);
        TrialPg.Add(command, "trial", link.TrialId);
        TrialPg.Add(command, "tr", link.TrialRelationshipId);
        TrialPg.Add(command, "k", link.LinkKind);
        TrialPg.Add(command, "at", link.LinkedAt);
        TrialPg.Add(command, "intent", link.AcquisitionIntentId);
        return await command.ExecuteNonQueryAsync(cancellationToken) == 1;
    }

    public async Task<bool> MarkCarryCompletedAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        DateTimeOffset at,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "UPDATE business.trial_hire_links SET carry_completed_at = @at "
                + "WHERE tenant_id = @t AND hire_relationship_id = @h AND carry_completed_at IS NULL",
            connection
        );
        TrialPg.Add(command, "t", tenantId);
        TrialPg.Add(command, "h", hireRelationshipId);
        TrialPg.Add(command, "at", at);
        return await command.ExecuteNonQueryAsync(cancellationToken) == 1;
    }

    public Task<IReadOnlyList<TrialHireLink>> PendingCarryAsync(
        int limit,
        CancellationToken cancellationToken
    ) =>
        ReadAsync(
            "WHERE carry_completed_at IS NULL",
            _ => { },
            cancellationToken,
            Math.Clamp(limit, 1, 500)
        );

    public async Task<TrialHireLink?> ByHireAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    ) =>
        (
            await ReadAsync(
                "WHERE tenant_id = @t AND hire_relationship_id = @h",
                command =>
                {
                    TrialPg.Add(command, "t", tenantId);
                    TrialPg.Add(command, "h", hireRelationshipId);
                },
                cancellationToken
            )
        ).FirstOrDefault();

    public async Task<TrialHireLink?> ByTrialAsync(
        Guid tenantId,
        Guid trialId,
        CancellationToken cancellationToken
    ) =>
        (
            await ReadAsync(
                "WHERE tenant_id = @t AND trial_id = @trial AND NOT claim_quarantined",
                command =>
                {
                    TrialPg.Add(command, "t", tenantId);
                    TrialPg.Add(command, "trial", trialId);
                },
                cancellationToken
            )
        ).FirstOrDefault();

    public Task<IReadOnlyList<TrialHireLink>> ListAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    ) =>
        ReadAsync(
            "WHERE linked_at >= @from AND linked_at < @to",
            command =>
            {
                TrialPg.Add(command, "from", from);
                TrialPg.Add(command, "to", to);
            },
            cancellationToken
        );

    private async Task<IReadOnlyList<TrialHireLink>> ReadAsync(
        string where,
        Action<NpgsqlCommand> bind,
        CancellationToken cancellationToken,
        int limit = 5000
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.trial_hire_links {where} ORDER BY linked_at LIMIT {limit}",
            connection
        );
        bind(command);
        var rows = new List<TrialHireLink>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
            rows.Add(
                new TrialHireLink(
                    reader.GetGuid(0),
                    reader.GetGuid(1),
                    reader.GetGuid(2),
                    reader.GetGuid(3),
                    reader.GetString(4),
                    reader.GetFieldValue<DateTimeOffset>(5),
                    reader.IsDBNull(6) ? null : reader.GetFieldValue<DateTimeOffset>(6),
                    reader.IsDBNull(7) ? null : reader.GetGuid(7)
                )
            );
        return rows;
    }
}

public sealed class PostgresCarryOverStore(string connectionString) : ICarryOverStore
{
    public async Task<bool> RecordAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        Guid hireRelationshipId,
        string itemKind,
        string sourceRef,
        DateTimeOffset at,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "INSERT INTO business.trial_carry_over_links "
                + "(tenant_id, trial_relationship_id, hire_relationship_id, item_kind, source_ref, carried_at) "
                + "VALUES (@t, @tr, @h, @k, @ref, @at) ON CONFLICT DO NOTHING",
            connection
        );
        TrialPg.Add(command, "t", tenantId);
        TrialPg.Add(command, "tr", trialRelationshipId);
        TrialPg.Add(command, "h", hireRelationshipId);
        TrialPg.Add(command, "k", itemKind);
        TrialPg.Add(command, "ref", sourceRef.Length > 256 ? sourceRef[..256] : sourceRef);
        TrialPg.Add(command, "at", at);
        return await command.ExecuteNonQueryAsync(cancellationToken) == 1;
    }

    public async Task<IReadOnlyList<(string Kind, string SourceRef)>> ListAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "SELECT item_kind, source_ref FROM business.trial_carry_over_links "
                + "WHERE tenant_id = @t AND hire_relationship_id = @h ORDER BY carried_at, item_kind, source_ref",
            connection
        );
        TrialPg.Add(command, "t", tenantId);
        TrialPg.Add(command, "h", hireRelationshipId);
        var rows = new List<(string Kind, string SourceRef)>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
            rows.Add((reader.GetString(0), reader.GetString(1)));
        return rows;
    }
}

public sealed class PostgresTrialRetentionStore(string connectionString) : ITrialRetentionStore
{
    private const string Columns =
        "tenant_id, trial_relationship_id, trial_id, ends_at, retain_until, state, purged_at";

    public async Task<bool> MarkAsync(TrialRetentionMark mark, CancellationToken cancellationToken)
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "INSERT INTO business.trial_retention (tenant_id, trial_relationship_id, trial_id, ends_at, retain_until, state) "
                + "VALUES (@t, @r, @trial, @ends, @until, @state) ON CONFLICT (tenant_id, trial_relationship_id) DO NOTHING",
            connection
        );
        TrialPg.Add(command, "t", mark.TenantId);
        TrialPg.Add(command, "r", mark.TrialRelationshipId);
        TrialPg.Add(command, "trial", mark.TrialId);
        TrialPg.Add(command, "ends", mark.EndsAt);
        TrialPg.Add(command, "until", mark.RetainUntil);
        TrialPg.Add(command, "state", mark.State);
        return await command.ExecuteNonQueryAsync(cancellationToken) == 1;
    }

    public async Task<TrialRetentionMark?> GetAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        CancellationToken cancellationToken
    ) =>
        (
            await ReadAsync(
                "WHERE tenant_id = @t AND trial_relationship_id = @r",
                command =>
                {
                    TrialPg.Add(command, "t", tenantId);
                    TrialPg.Add(command, "r", trialRelationshipId);
                },
                1,
                cancellationToken
            )
        ).FirstOrDefault();

    public async Task<TrialRetentionMark?> GetByTrialAsync(
        Guid tenantId,
        Guid trialId,
        CancellationToken cancellationToken
    ) =>
        (
            await ReadAsync(
                "WHERE tenant_id = @t AND trial_id = @trial",
                command =>
                {
                    TrialPg.Add(command, "t", tenantId);
                    TrialPg.Add(command, "trial", trialId);
                },
                1,
                cancellationToken
            )
        ).FirstOrDefault();

    public async Task SetStateAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        string state,
        DateTimeOffset at,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "UPDATE business.trial_retention SET state = @state, "
                + "purged_at = CASE WHEN @state = 'PURGED' THEN @at ELSE purged_at END "
                + "WHERE tenant_id = @t AND trial_relationship_id = @r AND state <> 'PURGED'",
            connection
        );
        TrialPg.Add(command, "state", state);
        TrialPg.Add(command, "at", at);
        TrialPg.Add(command, "t", tenantId);
        TrialPg.Add(command, "r", trialRelationshipId);
        await command.ExecuteNonQueryAsync(cancellationToken);
    }

    public Task<IReadOnlyList<TrialRetentionMark>> DueAsync(
        DateTimeOffset now,
        int limit,
        CancellationToken cancellationToken
    ) =>
        ReadAsync(
            "WHERE state = 'RETAINED' AND retain_until <= @now",
            command => TrialPg.Add(command, "now", now),
            limit,
            cancellationToken
        );

    private async Task<IReadOnlyList<TrialRetentionMark>> ReadAsync(
        string where,
        Action<NpgsqlCommand> bind,
        int limit,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.trial_retention {where} ORDER BY retain_until LIMIT {Math.Clamp(limit, 1, 500)}",
            connection
        );
        bind(command);
        var rows = new List<TrialRetentionMark>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
            rows.Add(
                new TrialRetentionMark(
                    reader.GetGuid(0),
                    reader.GetGuid(1),
                    reader.GetGuid(2),
                    reader.GetFieldValue<DateTimeOffset>(3),
                    reader.GetFieldValue<DateTimeOffset>(4),
                    reader.GetString(5),
                    reader.IsDBNull(6) ? null : reader.GetFieldValue<DateTimeOffset>(6)
                )
            );
        return rows;
    }
}

public sealed class PostgresTrialQueueStore(string connectionString) : ITrialQueueStore
{
    private const string Columns =
        "queue_id, tenant_id, acquisition_intent_id, professional_type, reason, status, queued_at, expires_at";

    public async Task<TrialQueueEntry?> GetByIntentAsync(
        Guid intentId,
        CancellationToken cancellationToken
    ) =>
        (
            await ReadAsync(
                "WHERE acquisition_intent_id = @i",
                command => TrialPg.Add(command, "i", intentId),
                1,
                cancellationToken
            )
        ).FirstOrDefault();

    public async Task<TrialQueueEntry> EnqueueAsync(
        TrialQueueEntry entry,
        CancellationToken cancellationToken
    )
    {
        await using (var connection = await TrialPg.OpenAsync(connectionString, cancellationToken))
        await using (
            var command = new NpgsqlCommand(
                "INSERT INTO business.trial_admission_queue "
                    + "(queue_id, tenant_id, acquisition_intent_id, professional_type, reason, status, queued_at, expires_at) "
                    + "VALUES (@q, @t, @i, @p, @reason, 'QUEUED', @at, @until) ON CONFLICT (acquisition_intent_id) DO NOTHING",
                connection
            )
        )
        {
            TrialPg.Add(command, "q", entry.QueueId);
            TrialPg.Add(command, "t", entry.TenantId);
            TrialPg.Add(command, "i", entry.IntentId);
            TrialPg.Add(command, "p", entry.ProfessionalType);
            TrialPg.Add(command, "reason", entry.Reason);
            TrialPg.Add(command, "at", entry.QueuedAt);
            TrialPg.Add(command, "until", entry.ExpiresAt);
            await command.ExecuteNonQueryAsync(cancellationToken);
        }
        return await GetByIntentAsync(entry.IntentId, cancellationToken) ?? entry;
    }

    public async Task<int> PositionAsync(Guid intentId, CancellationToken cancellationToken)
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "SELECT COUNT(*) + 1 FROM business.trial_admission_queue o "
                + "WHERE o.status = 'QUEUED' AND o.queued_at < "
                + "(SELECT queued_at FROM business.trial_admission_queue WHERE acquisition_intent_id = @i)",
            connection
        );
        TrialPg.Add(command, "i", intentId);
        return Convert.ToInt32(await command.ExecuteScalarAsync(cancellationToken));
    }

    public async Task<int> CountWaitingAsync(CancellationToken cancellationToken) =>
        await CountAsync("QUEUED", cancellationToken);

    public async Task<int> CountReadyAsync(CancellationToken cancellationToken) =>
        await CountAsync("READY", cancellationToken);

    private async Task<int> CountAsync(string status, CancellationToken cancellationToken)
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "SELECT COUNT(*) FROM business.trial_admission_queue WHERE status = @s",
            connection
        );
        TrialPg.Add(command, "s", status);
        return Convert.ToInt32(await command.ExecuteScalarAsync(cancellationToken));
    }

    public Task<IReadOnlyList<TrialQueueEntry>> OldestQueuedAsync(
        int limit,
        CancellationToken cancellationToken
    ) => ReadAsync("WHERE status = 'QUEUED'", _ => { }, limit, cancellationToken);

    public Task<IReadOnlyList<TrialQueueEntry>> ExpiredAsync(
        DateTimeOffset now,
        int limit,
        CancellationToken cancellationToken
    ) =>
        ReadAsync(
            "WHERE status = 'QUEUED' AND expires_at <= @now",
            command => TrialPg.Add(command, "now", now),
            limit,
            cancellationToken
        );

    public async Task MarkAsync(
        Guid queueId,
        string status,
        DateTimeOffset at,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "UPDATE business.trial_admission_queue SET status = @s, "
                + "ready_at = CASE WHEN @s = 'READY' THEN @at ELSE ready_at END, "
                + "admitted_at = CASE WHEN @s = 'ADMITTED' THEN @at ELSE admitted_at END, "
                + "ended_at = CASE WHEN @s = 'ENDED' THEN @at ELSE ended_at END "
                + "WHERE queue_id = @q AND status <> 'ENDED'",
            connection
        );
        TrialPg.Add(command, "s", status);
        TrialPg.Add(command, "at", at);
        TrialPg.Add(command, "q", queueId);
        await command.ExecuteNonQueryAsync(cancellationToken);
    }

    private async Task<IReadOnlyList<TrialQueueEntry>> ReadAsync(
        string where,
        Action<NpgsqlCommand> bind,
        int limit,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.trial_admission_queue {where} ORDER BY queued_at LIMIT {Math.Clamp(limit, 1, 500)}",
            connection
        );
        bind(command);
        var rows = new List<TrialQueueEntry>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
            rows.Add(
                new TrialQueueEntry(
                    reader.GetGuid(0),
                    reader.GetGuid(1),
                    reader.GetGuid(2),
                    reader.GetString(3),
                    reader.GetString(4),
                    reader.GetString(5),
                    reader.GetFieldValue<DateTimeOffset>(6),
                    reader.GetFieldValue<DateTimeOffset>(7)
                )
            );
        return rows;
    }
}

public sealed class PostgresTrialFunnelStore(string connectionString) : ITrialFunnelStore
{
    public async Task AppendAsync(
        string eventName,
        string step,
        string? domainTag,
        string? pathTag,
        DateTimeOffset at,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "INSERT INTO business.trial_funnel_events (event_name, step, domain_tag, path_tag, occurred_at) "
                + "VALUES (@n, @s, @d, @p, @at)",
            connection
        );
        TrialPg.Add(command, "n", eventName);
        TrialPg.Add(command, "s", step);
        TrialPg.Add(command, "d", domainTag);
        TrialPg.Add(command, "p", pathTag);
        TrialPg.Add(command, "at", at);
        await command.ExecuteNonQueryAsync(cancellationToken);
    }

    public async Task<IReadOnlyList<FunnelCount>> CountAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    )
    {
        await using var connection = await TrialPg.OpenAsync(connectionString, cancellationToken);
        await using var command = new NpgsqlCommand(
            "SELECT event_name, step, path_tag, COUNT(*) FROM business.trial_funnel_events "
                + "WHERE occurred_at >= @from AND occurred_at < @to GROUP BY event_name, step, path_tag "
                + "ORDER BY step, event_name, path_tag",
            connection
        );
        TrialPg.Add(command, "from", from);
        TrialPg.Add(command, "to", to);
        var rows = new List<FunnelCount>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
            rows.Add(
                new FunnelCount(
                    reader.GetString(0),
                    reader.GetString(1),
                    reader.IsDBNull(2) ? null : reader.GetString(2),
                    reader.GetInt64(3)
                )
            );
        return rows;
    }
}

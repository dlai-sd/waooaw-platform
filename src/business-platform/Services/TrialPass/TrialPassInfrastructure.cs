// Implements: architecture/reference/components/ai-native-trial-trial-pass-proposal.md (WC220-R016, WC220-R018, WC220-R067)
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using System.Text.Json.Nodes;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services.TrialPass;

public sealed class PostgresTrialModelPassStore(string connectionString) : ITrialModelPassStore
{
    private const string Columns =
        "pass_id, tenant_id, relationship_id, turn_id, reservation_id, ceiling_paise, mandate_digest, mandate_json::text, expires_at, state, created_at";

    public async Task<TrialModelPassRecord?> FindByTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        string turnId,
        CancellationToken ct
    ) =>
        await ReadAsync(
            "tenant_id = @t AND relationship_id = @r AND turn_id = @k",
            tenantId,
            relationshipId,
            turnId,
            ct
        );

    public async Task<TrialModelPassRecord?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        CancellationToken ct
    ) =>
        await ReadAsync(
            "tenant_id = @t AND relationship_id = @r AND pass_id = @k::uuid",
            tenantId,
            relationshipId,
            passId.ToString("D"),
            ct
        );

    public async Task<bool> TryAddAsync(TrialModelPassRecord record, CancellationToken ct)
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            record.TenantId,
            record.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.trial_model_passes (pass_id, tenant_id, relationship_id, turn_id, reservation_id, ceiling_paise, mandate_digest, mandate_json, expires_at, state, created_at) "
                    + "VALUES (@p,@t,@r,@k,@v,@c,@d,@j::jsonb,@e,@s,@n) ON CONFLICT DO NOTHING",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("p", record.PassId);
            insert.Parameters.AddWithValue("t", record.TenantId);
            insert.Parameters.AddWithValue("r", record.RelationshipId);
            insert.Parameters.AddWithValue("k", record.TurnId);
            insert.Parameters.AddWithValue("v", record.ReservationId);
            insert.Parameters.AddWithValue("c", record.CeilingPaise);
            insert.Parameters.AddWithValue("d", record.MandateDigest);
            insert.Parameters.AddWithValue("j", record.MandateJson);
            insert.Parameters.AddWithValue("e", record.ExpiresAt);
            insert.Parameters.AddWithValue("s", record.State);
            insert.Parameters.AddWithValue("n", record.CreatedAt);
            var written = await insert.ExecuteNonQueryAsync(ct) > 0;
            await transaction.CommitAsync(ct);
            return written;
        }
    }

    public async Task<bool> TryConsumeAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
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
            // One statement, so two callers can never both win.
            await using var update = new NpgsqlCommand(
                "UPDATE business.trial_model_passes SET state = 'CONSUMED', consumed_at = @n WHERE tenant_id = @t AND relationship_id = @r AND pass_id = @p AND state = 'MINTED' AND expires_at > @n",
                connection,
                transaction
            );
            update.Parameters.AddWithValue("t", tenantId);
            update.Parameters.AddWithValue("r", relationshipId);
            update.Parameters.AddWithValue("p", passId);
            update.Parameters.AddWithValue("n", now);
            var won = await update.ExecuteNonQueryAsync(ct) == 1;
            await transaction.CommitAsync(ct);
            return won;
        }
    }

    private async Task<TrialModelPassRecord?> ReadAsync(
        string where,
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
                $"SELECT {Columns} FROM business.trial_model_passes WHERE {where}",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId);
            read.Parameters.AddWithValue("k", key);
            await using var reader = await read.ExecuteReaderAsync(ct);
            if (!await reader.ReadAsync(ct))
                return null;
            return new TrialModelPassRecord(
                reader.GetGuid(0),
                reader.GetGuid(1),
                reader.GetGuid(2),
                reader.GetString(3),
                reader.GetGuid(4),
                reader.GetInt64(5),
                reader.GetString(6),
                reader.GetString(7),
                reader.GetFieldValue<DateTimeOffset>(8),
                reader.GetString(9),
                reader.GetFieldValue<DateTimeOffset>(10)
            );
        }
    }
}

/// <summary>Reads the TRIAL_ADVISORY mandate the turn carries from the delivered mandate snapshots, and whether the relationship has been stopped.</summary>
public sealed class PostgresTrialPassParents(string connectionString) : ITrialPassParents
{
    public async Task<TrialPassParent?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid mandateId,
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
                "SELECT m.mandate_json::text, (r.stopped_at IS NOT NULL) FROM business.operational_mandate_snapshots m "
                    + "JOIN business.employment_relationships r ON r.tenant_id = m.tenant_id AND r.relationship_id = m.relationship_id "
                    + "WHERE m.tenant_id = @t AND m.relationship_id = @r AND m.mandate_id = @m",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId);
            read.Parameters.AddWithValue("m", mandateId);
            await using var reader = await read.ExecuteReaderAsync(ct);
            if (!await reader.ReadAsync(ct))
                return null;
            return JsonNode.Parse(reader.GetString(0)) is JsonObject mandate
                ? new TrialPassParent(mandate, reader.GetBoolean(1))
                : null;
        }
    }
}

public sealed class PromptLayerStoreTrialPassLayers(IPromptLayerStore store) : ITrialPassLayers
{
    public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
        store.FindAsync(name, version, ct);
}

public static class TrialPassRegistration
{
    /// <summary>Registers the pass service. Every route behind it answers as if it did not exist until both Founder switches are on.</summary>
    public static IServiceCollection AddTrialModelPass(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.AddSingleton<ITrialModelPassStore>(_ => new PostgresTrialModelPassStore(
            connection
        ));
        services.AddSingleton<ITrialPassParents>(_ => new PostgresTrialPassParents(connection));
        services.AddSingleton<ITrialPassLayers>(provider => new PromptLayerStoreTrialPassLayers(
            provider.GetRequiredService<IPromptLayerStore>()
        ));
        // Until billing can answer "does this reservation exist and what does it hold", no pass is minted: a caller's word is never enough.
        services.AddSingleton<ITrialReservationProof, UnconfiguredTrialReservationProof>();
        services.AddSingleton<Func<TrialModelPassOptions>>(() =>
            TrialModelPassOptions.From(configuration)
        );
        services.AddSingleton(provider => new TrialModelPassService(
            provider.GetRequiredService<Func<TrialModelPassOptions>>(),
            provider.GetRequiredService<ITrialPassParents>(),
            provider.GetRequiredService<ITrialPassLayers>(),
            provider.GetRequiredService<ITrialReservationProof>(),
            provider.GetRequiredService<ITrialModelPassStore>(),
            provider.GetRequiredService<TimeProvider>()
        ));
        services.AddSingleton(
            provider => new Waooaw.BusinessPlatform.Services.TrialObservation.TrialObservationReadService(
                provider.GetRequiredService<Waooaw.BusinessPlatform.Services.Google.IGoogleProfileConnection>(),
                provider.GetRequiredService<Waooaw.BusinessPlatform.Services.Google.IGoogleBusinessReader>(),
                provider.GetRequiredService<Waooaw.BusinessPlatform.Services.Observation.IPlacesClient>(),
                provider.GetRequiredService<IYouTubePublicReadService>(),
                provider.GetRequiredService<TimeProvider>()
            )
        );
        return services;
    }
}

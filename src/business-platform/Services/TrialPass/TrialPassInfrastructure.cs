// Implements: architecture/reference/components/ai-native-trial-trial-pass-proposal.md (WC220-R016, WC220-R018, WC220-R067)
// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
// Constitutional basis: C-001, C-023, C-059, C-063, C-078, C-101

using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services.TrialPass;

public sealed class PostgresTrialModelPassStore(string connectionString) : ITrialModelPassStore
{
    private const string Columns =
        "pass_id, tenant_id, relationship_id, turn_id, reservation_id, ceiling_paise, mandate_digest, mandate_json::text, expires_at, state, created_at, consumed_execution_id";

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

    public async Task<bool> TryConsumeForExecutionAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        Guid executionId,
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
            // One statement, so two callers can never both win; the winner's execution is the only one that may settle.
            await using var update = new NpgsqlCommand(
                "UPDATE business.trial_model_passes SET state = 'CONSUMED', consumed_at = @n, consumed_execution_id = @x WHERE tenant_id = @t AND relationship_id = @r AND pass_id = @p AND state = 'MINTED' AND expires_at > @n",
                connection,
                transaction
            );
            update.Parameters.AddWithValue("t", tenantId);
            update.Parameters.AddWithValue("r", relationshipId);
            update.Parameters.AddWithValue("p", passId);
            update.Parameters.AddWithValue("x", executionId);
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
                reader.GetFieldValue<DateTimeOffset>(10),
                reader.IsDBNull(11) ? null : reader.GetGuid(11)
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

/// <summary>
/// Asks the billing engine, over its private mutual-TLS listener with a signed delegated context (no shared token), whether the reservation exists on
/// this tenant's and relationship's trial account, is still held, and what it holds. Fail closed: any error, any answer but 200, any mismatch or a hold
/// that is not positive is no reservation.
/// </summary>
public sealed class SignedTrialReservationProof(
    HttpClient client,
    Func<DelegatedRequestContext, string, string, string, string> sign,
    string? accountClass = null
) : ITrialReservationProof
{
    public const string Route = "/internal/v1/relationships/{relationshipId}/trial-spend/proof";
    public const string Operation = "wbeGetTrialSpendProof";

    public static SignedTrialReservationProof For(
        WorkloadIdentityClient identity,
        Uri billing,
        string? accountClass = null
    ) =>
        new(
            identity.CreateClient(billing, "billing-engine"),
            (context, route, operation, digest) =>
                identity.Sign(
                    context,
                    identity.GetAudience("billing-engine"),
                    "POST",
                    route,
                    operation,
                    1,
                    digest,
                    DateTimeOffset.UtcNow
                ),
            accountClass
        );

    public async Task<long?> HeldPaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    )
    {
        try
        {
            // The exact bytes billing hashes: its compact, key-sorted JSON of the members (the account class only when it is not the trial's).
            var bytes = Encoding.UTF8.GetBytes(
                accountClass is null
                    ? $"{{\"reservationId\":\"{reservationId:D}\"}}"
                    : $"{{\"accountClass\":\"{accountClass}\",\"reservationId\":\"{reservationId:D}\"}}"
            );
            var key = Guid.NewGuid().ToString("D");
            var context = new DelegatedRequestContext(
                "business-platform",
                "PLATFORM",
                tenantId.ToString("D"),
                relationshipId.ToString("D"),
                "TRIAL_RESERVATION_PROOF",
                reservationId.ToString("D"),
                key,
                key,
                new Dictionary<string, string>(),
                key
            );
            var token = sign(
                context,
                Route,
                Operation,
                Convert.ToHexStringLower(SHA256.HashData(bytes))
            );
            using var request = new HttpRequestMessage(
                HttpMethod.Post,
                Route.Replace("{relationshipId}", relationshipId.ToString("D"))
            )
            {
                Content = new ByteArrayContent(bytes),
            };
            request.Content.Headers.ContentType = new("application/json");
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
            request.Headers.Add("X-Correlation-ID", key);
            request.Headers.Add("Idempotency-Key", key);
            using var response = await client.SendAsync(request, ct);
            if (response.StatusCode != HttpStatusCode.OK)
                return null;
            using var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(ct),
                cancellationToken: ct
            );
            var root = document.RootElement;
            if (
                root.ValueKind != JsonValueKind.Object
                || root.GetProperty("tenantId").GetGuid() != tenantId
                || root.GetProperty("relationshipId").GetGuid() != relationshipId
                || root.GetProperty("reservationId").GetGuid() != reservationId
                || root.GetProperty("held").ValueKind != JsonValueKind.True
            )
                return null;
            var held = root.GetProperty("heldPaise").GetInt64();
            return held > 0 ? held : null;
        }
        catch (Exception exception)
            when (!ct.IsCancellationRequested
                && exception
                    is HttpRequestException
                        or TaskCanceledException
                        or JsonException
                        or InvalidOperationException
                        or KeyNotFoundException
                        or FormatException
            )
        {
            return null;
        }
    }
}

/// <summary>WC236-R002: the same signed proof, asked of the relationship's per-hire SETUP_GRANT account (the body names the account class).</summary>
public sealed class SignedHireReservationProof(SignedTrialReservationProof inner)
    : IHireReservationProof
{
    public static SignedHireReservationProof For(WorkloadIdentityClient identity, Uri billing) =>
        new(SignedTrialReservationProof.For(identity, billing, "SETUP_GRANT"));

    public Task<long?> HeldPaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    ) => inner.HeldPaiseAsync(tenantId, relationshipId, reservationId, ct);
}

/// <summary>Reads the mandate snapshot Business Platform stored for a dispatch, by its idempotency identity. A read only: no schema is added.</summary>
public sealed class PostgresReasoningMandates(string connectionString) : IReasoningMandates
{
    public async Task<JsonObject?> FindByIdempotencyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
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
                "SELECT mandate_json::text FROM business.operational_mandate_snapshots "
                    + "WHERE tenant_id = @t AND relationship_id = @r AND idempotency_identity = @k",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId);
            read.Parameters.AddWithValue("k", idempotencyIdentity);
            return
                await read.ExecuteScalarAsync(ct) is string json
                && JsonNode.Parse(json) is JsonObject mandate
                ? mandate
                : null;
        }
    }
}

/// <summary>Whether a model pass minted for the reservation was used by a generation (a read of the pass table).</summary>
public sealed class PostgresReasoningPassUsage(string connectionString) : IReasoningPassUsage
{
    public async Task<bool> UsedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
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
                "SELECT 1 FROM business.trial_model_passes WHERE tenant_id = @t AND relationship_id = @r "
                    + "AND reservation_id = @k AND state = 'CONSUMED' LIMIT 1",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId);
            read.Parameters.AddWithValue("k", reservationId);
            return await read.ExecuteScalarAsync(ct) is not null;
        }
    }
}

public sealed class PromptLayerStoreTrialPassLayers(IPromptLayerStore store) : ITrialPassLayers
{
    public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
        store.FindAsync(name, version, ct);
}

/// <summary>
/// The domain (L3) layer an employed engagement pinned at hire (WC-225 CS-13), read from the relationship's own pins under its tenant and
/// relationship scope. A retired layer is still served to the engagement that pinned it; a pin whose digest differs from the stored layer is refused.
/// </summary>
public sealed class PostgresDomainLayerSource(string connectionString, ITrialPassLayers layers)
    : IDomainLayerSource
{
    public async Task<PromptLayer?> FindPinnedL3Async(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var pins = new List<(string Ref, string? Digest)>();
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
                "SELECT ref, digest FROM business.employment_relationship_pins WHERE tenant_id = @t "
                    + "AND relationship_id = @r AND element = @e ORDER BY pinned_at DESC, pin_id",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("t", tenantId);
            read.Parameters.AddWithValue("r", relationshipId);
            read.Parameters.AddWithValue("e", Binding.PinElements.PromptLayer);
            await using var rows = await read.ExecuteReaderAsync(ct);
            while (await rows.ReadAsync(ct))
                pins.Add((rows.GetString(0), rows.IsDBNull(1) ? null : rows.GetString(1)));
        }
        foreach (var (reference, digest) in pins)
        {
            var at = reference.LastIndexOf('@');
            if (at <= 0 || !int.TryParse(reference[(at + 1)..], out var version))
                continue;
            var layer = await layers.FindAsync(reference[..at], version, ct);
            if (layer is null || layer.Layer != "L3")
                continue;
            if (
                layer.Status is not ("PUBLISHED" or "RETIRED")
                || digest is null
                || layer.TextDigest != digest
            )
                throw new TrialModelPassException(TrialModelPassCodes.Tampered);
            return layer;
        }
        return null;
    }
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
        services.AddSingleton<IDomainLayerSource>(provider => new PostgresDomainLayerSource(
            connection,
            provider.GetRequiredService<ITrialPassLayers>()
        ));
        // Billing answers "does this reservation exist and what does it hold"; a caller's word is never enough. The ask is signed with this workload's
        // own identity over the private listener: there is no shared token. Without that identity or an https address, no pass can be minted.
        services.AddSingleton<ITrialReservationProof>(provider =>
            provider.GetService<WorkloadIdentityClient>() is { } identity
            && Uri.TryCreate(
                configuration["BillingEngine:RelationshipWorkspaceBaseUrl"],
                UriKind.Absolute,
                out var billing
            )
            && billing.Scheme == Uri.UriSchemeHttps
                ? SignedTrialReservationProof.For(identity, billing)
                : new UnconfiguredTrialReservationProof()
        );
        services.AddSingleton<IHireReservationProof>(provider =>
            provider.GetService<WorkloadIdentityClient>() is { } identity
            && Uri.TryCreate(
                configuration["BillingEngine:RelationshipWorkspaceBaseUrl"],
                UriKind.Absolute,
                out var billing
            )
            && billing.Scheme == Uri.UriSchemeHttps
                ? SignedHireReservationProof.For(identity, billing)
                : new UnconfiguredHireReservationProof()
        );
        services.AddSingleton<Func<TrialModelPassOptions>>(() =>
            TrialModelPassOptions.From(configuration)
        );
        services.AddSingleton<Func<TrialPassInferenceOptions>>(() =>
            TrialPassInferenceOptions.From(configuration)
        );
        services.AddSingleton<Func<string?, TrialPassInferenceOptions>>(_ =>
            layer => TrialPassInferenceOptions.For(configuration, layer)
        );
        services.AddSingleton<ITrialPassProviders>(_ => new PostgresTrialPassProviders(connection));
        services.AddScoped<ITrialPassEvidence>(provider => new ConstitutionalTrialPassEvidence(
            provider.GetRequiredService<IConfiguration>(),
            provider.GetRequiredService<ConversationInferenceEvidence>(),
            provider.GetRequiredService<IRelationshipConstitutionalGateway>()
        ));
        // The governed inference owner hands a request that carries a trial pass to this owner; with it unregistered every pass request is refused.
        services.AddScoped<ITrialPassInferenceOwner>(provider => new TrialPassInferenceOwner(
            provider.GetRequiredService<TrialModelPassService>(),
            provider.GetRequiredService<ITrialPassProviders>(),
            provider.GetRequiredService<ITrialPassEvidence>(),
            provider.GetRequiredService<Func<TrialPassInferenceOptions>>(),
            provider.GetRequiredService<ILogger<TrialPassInferenceOwner>>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System,
            provider.GetRequiredService<Func<string?, TrialPassInferenceOptions>>()
        ));
        services.AddSingleton<IReasoningReservationLedger>(
            provider => new InMemoryReasoningReservationLedger(
                provider.GetService<TimeProvider>() ?? TimeProvider.System
            )
        );
        services.AddSingleton<IReasoningMandates>(_ => new PostgresReasoningMandates(connection));
        services.AddSingleton<IReasoningPassUsage>(_ => new PostgresReasoningPassUsage(connection));
        // Reserved only while a professional type's loop switch is on and both loop layers are published; without the billing gateway there is no allowance and the envelope is unchanged.
        services.AddScoped<IProfessionalReasoningReservations>(provider =>
            provider.GetService<IAuthenticatedOfferingUsageGateway>() is { } billing
                ? new BillingReasoningReservations(
                    billing,
                    provider.GetRequiredService<IReasoningReservationLedger>(),
                    provider.GetRequiredService<IConfiguration>(),
                    provider.GetService<TimeProvider>() ?? TimeProvider.System,
                    provider.GetRequiredService<ITrialPassLayers>(),
                    provider.GetRequiredService<IReasoningMandates>(),
                    provider.GetRequiredService<IReasoningPassUsage>(),
                    provider.GetService<ILogger<BillingReasoningReservations>>(),
                    provider.GetService<PlatformNotices.IPlatformNotices>()
                )
                : new NoReasoningReservations()
        );
        services.AddSingleton<IActiveGoalCheck>(provider => new OperationActiveGoalCheck(
            provider.GetRequiredService<Waooaw.BusinessPlatform.Services.AgentOperation.IAgentOperationStore>()
        ));
        services.AddSingleton(provider => new TrialModelPassService(
            provider.GetRequiredService<Func<TrialModelPassOptions>>(),
            provider.GetRequiredService<ITrialPassParents>(),
            provider.GetRequiredService<ITrialPassLayers>(),
            provider.GetRequiredService<ITrialReservationProof>(),
            provider.GetRequiredService<ITrialModelPassStore>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<IAuthenticatedOfferingUsageGateway>() is { } billing
                ? new EmployedReasoningReservationProof(
                    billing,
                    provider.GetRequiredService<IReasoningReservationLedger>(),
                    provider.GetRequiredService<IConfiguration>(),
                    provider.GetRequiredService<TimeProvider>()
                )
                : null,
            provider.GetRequiredService<IDomainLayerSource>(),
            provider.GetRequiredService<IActiveGoalCheck>(),
            provider.GetRequiredService<IHireReservationProof>()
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

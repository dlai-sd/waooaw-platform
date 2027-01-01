// Architecture-Asset: as-implemented-reference-architecture.md#12.5 | finding F8 | story S9 | WC236-R019 | converted to desired-behaviour assertions
// WC-236 R019 (Business Platform): emergency stop with in-flight executions, release, and a repeated stop. Converted from the diagnostic batch 1
// characterisation tests (evidence: validation/evidence/wc236/diag-batch1-stop-release.md) into assertions of the desired behaviour.
// Select with: dotnet test --filter "FullyQualifiedName~Wc236Diag".
//
// Levels: the REAL RelationshipEmergencyStopService, GrpcRelationshipEmergencyStopGateway, EmploymentRelationshipService and ConversationStopFence
// over REAL PostgreSQL in which the REAL infrastructure/postgres/init/85 dispatch-stop fence script and the REAL WC-236 effective-stop-state
// script (99zzzzzzzz-wc236-01) are applied (insert trigger included).
// The Constitutional Engine is a loopback gRPC server whose TriggerEmergencyStop mirrors the real CE rule for a null ITemporalClient
// (PendingSessions = every active session) and for a working one (none pending); the real CE rule itself is proven in the CE test project
// (Wc236DiagEmergencyStopTemporalTests). The connecting role is a superuser, so row-level security is bypassed here; privileges of the real
// runtime roles are asserted with has_table_privilege and SET ROLE.
// Database: WC236_DIAG_NPGSQL (an Npgsql connection string to a throwaway server's superuser) or, when unset, a Testcontainers PostgreSQL.
using System.Buffers.Binary;
using System.Net;
using Google.Protobuf;
using Google.Protobuf.WellKnownTypes;
using Grpc.Core;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Hosting.Server;
using Microsoft.AspNetCore.Hosting.Server.Features;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.ConstitutionalEngine.Grpc;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc236DiagStopReleaseFixture : IAsyncLifetime
{
    private PostgreSqlContainer? _container;
    private string _admin = string.Empty;
    public string DatabaseName { get; } = "wc236_bp_" + Guid.NewGuid().ToString("N");
    public string Password { get; } = Guid.NewGuid().ToString("N");

    public string ConnectionFor(Guid? tenant = null)
    {
        var builder = new NpgsqlConnectionStringBuilder(_admin) { Database = DatabaseName };
        if (tenant is { } value)
            builder.Options = $"-c app.current_tenant_id={value:D}";
        return builder.ConnectionString;
    }

    public async Task InitializeAsync()
    {
        var configured = Environment.GetEnvironmentVariable("WC236_DIAG_NPGSQL");
        if (string.IsNullOrWhiteSpace(configured))
        {
            _container = new PostgreSqlBuilder("pgvector/pgvector:pg16").Build();
            await _container.StartAsync();
            configured = _container.GetConnectionString();
        }
        _admin = configured;
        await using (var admin = new NpgsqlConnection(_admin))
        {
            await admin.OpenAsync();
            await ExecuteAsync(
                admin,
                $"""
                DO $roles$ DECLARE r text;
                BEGIN
                  FOREACH r IN ARRAY ARRAY['bp_owner','ce_owner','air_owner'] LOOP
                    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOBYPASSRLS', r); END IF;
                  END LOOP;
                  FOREACH r IN ARRAY ARRAY['business_app','ai_runtime_app','constitutional_app'] LOOP
                    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOBYPASSRLS', r); END IF;
                  END LOOP;
                END $roles$;
                """
            );
            await ExecuteAsync(admin, $"CREATE DATABASE {DatabaseName}");
        }
        await using var db = new NpgsqlConnection(ConnectionFor());
        await db.OpenAsync();
        var relationshipOptions = new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
            .UseNpgsql(ConnectionFor())
            .Options;
        var conversationOptions = new DbContextOptionsBuilder<ConversationStoreDbContext>()
            .UseNpgsql(ConnectionFor())
            .Options;
        await using (var relationships = new EmploymentRelationshipDbContext(relationshipOptions))
            await ExecuteAsync(db, relationships.Database.GenerateCreateScript());
        await using (var conversations = new ConversationStoreDbContext(conversationOptions))
            await ExecuteAsync(db, conversations.Database.GenerateCreateScript());
        await ExecuteAsync(
            db,
            "CREATE SCHEMA IF NOT EXISTS constitutional; CREATE SCHEMA IF NOT EXISTS ai_runtime;"
        );
        await ExecuteAsync(
            db,
            // The latch table's state check and runtime-login grants exactly as infrastructure/postgres/init/36 and 82 declare them.
            """
            ALTER TABLE business.relationship_emergency_stop_latches
                ADD CONSTRAINT relationship_emergency_stop_latch_state_check CHECK (state IN ('LATCHED', 'EVIDENCE_CONFIRMED'));
            GRANT USAGE ON SCHEMA business TO business_app;
            GRANT SELECT, INSERT ON business.relationship_emergency_stop_latches TO business_app;
            REVOKE UPDATE, DELETE ON business.relationship_emergency_stop_latches FROM business_app;
            GRANT UPDATE (state, evidence_id, evidence_confirmed_at) ON business.relationship_emergency_stop_latches TO business_app;
            """
        );
        await ExecuteAsync(
            db,
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/85-wc134-employment-dispatch-stop-fence.sql"
                )
            )
        );
        await ExecuteAsync(
            db,
            "GRANT USAGE, CREATE ON SCHEMA business TO bp_owner;\n"
                + "GRANT USAGE ON SCHEMA business TO constitutional_app, ai_runtime_app;\n"
                + "GRANT SELECT ON business.employment_relationships, business.relationship_emergency_stop_latches TO bp_owner;\nBEGIN;\n"
                + await File.ReadAllTextAsync(
                    RepositoryPaths.Resolve(
                        "infrastructure/postgres/init/99zzzzzzzz-wc236-01-effective-stop-state.sql"
                    )
                )
                + "\nCOMMIT;"
        );
    }

    public async Task DisposeAsync()
    {
        NpgsqlConnection.ClearAllPools();
        await using (var admin = new NpgsqlConnection(_admin))
        {
            await admin.OpenAsync();
            await ExecuteAsync(admin, $"DROP DATABASE IF EXISTS {DatabaseName} WITH (FORCE)");
        }
        if (_container is not null)
            await _container.DisposeAsync();
    }

    public static async Task ExecuteAsync(NpgsqlConnection connection, string sql)
    {
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }
}

public sealed class Wc236DiagStopReleasePostgresTests : IClassFixture<Wc236DiagStopReleaseFixture>
{
    private readonly Wc236DiagStopReleaseFixture _db;

    public Wc236DiagStopReleasePostgresTests(Wc236DiagStopReleaseFixture db) => _db = db;

    private sealed class Scope
    {
        public Guid Tenant = Guid.NewGuid();
        public Guid Relationship = Guid.NewGuid();
        public Guid Employer = Guid.NewGuid();
        public Guid Execution = Guid.NewGuid();
        public Wc120ConversationOptions Options = new() { Environment = "wc236diag" };
        public FakeConstitutionalEngine Engine = default!;
        public RelationshipEmergencyStopService Stop = default!;
        public EmploymentRelationshipService Relationships = default!;
        public RecordingRelationshipConstitutionalGateway Evidence = new();
        public ConversationStopFence Fence = default!;
        public Factory<ConversationStoreDbContext> Conversations = default!;
        public Factory<EmploymentRelationshipDbContext> RelationshipFactory = default!;
    }

    private sealed class Factory<T>(DbContextOptions<T> options) : IDbContextFactory<T>
        where T : DbContext
    {
        public T CreateDbContext() => (T)Activator.CreateInstance(typeof(T), options)!;
    }

    private async Task<Scope> SeedAsync(
        EmploymentRelationshipState state,
        FakeConstitutionalEngine engine,
        bool inFlightExecution
    )
    {
        var scope = new Scope { Engine = engine };
        scope.Conversations = new(
            new DbContextOptionsBuilder<ConversationStoreDbContext>()
                .UseNpgsql(_db.ConnectionFor(scope.Tenant))
                .Options
        );
        scope.RelationshipFactory = new(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(_db.ConnectionFor(scope.Tenant))
                .Options
        );
        await using (var db = scope.RelationshipFactory.CreateDbContext())
        {
            db.EmploymentRelationships.Add(
                new EmploymentRelationship
                {
                    TenantId = scope.Tenant,
                    RelationshipId = scope.Relationship,
                    InitiatingParticipantId = scope.Employer,
                    EvaluationIntentId = Guid.NewGuid(),
                    ProfessionalType = "DMA",
                    State = state,
                }
            );
            db.RelationshipParticipants.Add(
                new RelationshipParticipant
                {
                    TenantId = scope.Tenant,
                    RelationshipId = scope.Relationship,
                    ParticipantId = scope.Employer,
                    Role = RelationshipParticipantRole.Employer,
                    BoundEvidenceId = Guid.NewGuid(),
                }
            );
            await db.SaveChangesAsync();
        }
        if (inFlightExecution)
        {
            // An in-flight (QUEUED) execution. Foreign keys to conversation and message rows are not the mechanism under test: this one
            // seeding connection relaxes them (session_replication_role) and is never used by the services under test.
            var seedOptions = new NpgsqlConnectionStringBuilder(_db.ConnectionFor(scope.Tenant))
            {
                Options =
                    $"-c app.current_tenant_id={scope.Tenant:D} -c session_replication_role=replica",
            };
            await using var seed = new ConversationStoreDbContext(
                new DbContextOptionsBuilder<ConversationStoreDbContext>()
                    .UseNpgsql(seedOptions.ConnectionString)
                    .Options
            );
            seed.Executions.Add(
                new ConversationExecution
                {
                    ExecutionId = scope.Execution,
                    TenantId = scope.Tenant,
                    RelationshipId = scope.Relationship,
                    ConversationId = Guid.NewGuid(),
                    MessageId = Guid.NewGuid(),
                    ProcessingState = "QUEUED",
                }
            );
            await seed.SaveChangesAsync();
        }
        scope.Relationships = new EmploymentRelationshipService(
            scope.RelationshipFactory,
            scope.Evidence,
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { ["ConstitutionalEngine:GrpcUrl"] = engine.Url }
            )
            .Build();
        scope.Stop = new RelationshipEmergencyStopService(
            scope.Conversations,
            scope.Relationships,
            new GrpcRelationshipEmergencyStopGateway(configuration),
            Options.Create(scope.Options),
            NullLogger<RelationshipEmergencyStopService>.Instance
        );
        scope.Fence = new ConversationStopFence(scope.Conversations, Options.Create(scope.Options));
        return scope;
    }

    private async Task<(string State, Guid? Evidence)> LatchAsync(Scope scope)
    {
        await using var db = scope.Conversations.CreateDbContext();
        var latch = await db
            .EmergencyStopLatches.AsNoTracking()
            .SingleAsync(value =>
                value.TenantId == scope.Tenant && value.RelationshipId == scope.Relationship
            );
        return (latch.State, latch.EvidenceId);
    }

    private async Task<long> DispatchStopRowsAsync(Scope scope)
    {
        await using var connection = new NpgsqlConnection(_db.ConnectionFor());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            "SELECT count(*) FROM constitutional.employment_dispatch_stops WHERE tenant_id = @t AND relationship_ref = @r",
            connection
        );
        command.Parameters.AddWithValue("t", scope.Tenant);
        command.Parameters.AddWithValue("r", scope.Relationship.ToString("D"));
        return (long)(await command.ExecuteScalarAsync())!;
    }

    private async Task<EmploymentRelationship> RelationshipAsync(Scope scope)
    {
        await using var db = scope.RelationshipFactory.CreateDbContext();
        return await db
            .EmploymentRelationships.AsNoTracking()
            .SingleAsync(value =>
                value.TenantId == scope.Tenant && value.RelationshipId == scope.Relationship
            );
    }

    private static Task<EmploymentRelationship?> StopAsync(Scope scope) =>
        scope.Stop.StopAsync(
            scope.Tenant,
            scope.Relationship,
            scope.Employer,
            RelationshipParticipantRole.Employer,
            Guid.NewGuid(),
            CancellationToken.None
        );

    [Fact]
    public async Task R019_NoTemporalWithAnInFlightExecution_ReportsPendingTruthfully_TheFenceIsLiveAndEveryRetryStaysPendingWithoutCompleting()
    {
        // DESIRED: CE (null ITemporalClient) cannot interrupt the in-flight session, so the stop is reported PENDING (RpcException Unavailable ->
        // EmergencyStopReconciliationPendingException -> HTTP 503), never as complete; the database fence is not blocked by the missing client: the
        // latch, the dispatch-stop row and the effective state are already STOPPED, so no new work is dispatched. A retry stays pending until
        // interruption is possible.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: true
        );

        var first = await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() =>
            StopAsync(scope)
        );
        var rpc = Assert.IsType<RpcException>(first.InnerException);
        Assert.Equal(StatusCode.Unavailable, rpc.StatusCode);
        Assert.Equal([scope.Execution.ToString("D")], engine.Requests.Single().ActiveSessionIds);

        Assert.Equal(("LATCHED", (Guid?)null), await LatchAsync(scope));
        Assert.Equal(EmploymentRelationshipState.Active, (await RelationshipAsync(scope)).State);
        Assert.Equal(1, await DispatchStopRowsAsync(scope));
        Assert.Equal(["STOPPED"], await EffectiveStatesAsync(scope));
        Assert.True(
            await scope.Fence.IsLatchedAsync(
                scope.Tenant,
                scope.Relationship,
                CancellationToken.None
            )
        );
        await using (var db = scope.Conversations.CreateDbContext())
            Assert.Contains(
                await db.OperationalSignals.ToListAsync(),
                signal =>
                    signal.Code == "EVIDENCE_RECONCILIATION_PENDING"
                    && signal.Category == "EMERGENCY_STOP"
            );

        await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() =>
            StopAsync(scope)
        );
        Assert.Equal(2, engine.Requests.Count);
        Assert.Equal(EmploymentRelationshipState.Active, (await RelationshipAsync(scope)).State);
        Assert.Equal(("LATCHED", (Guid?)null), await LatchAsync(scope));
        Assert.Equal(1, await DispatchStopRowsAsync(scope));
        Assert.Equal(["STOPPED"], await EffectiveStatesAsync(scope)); // a retry records no second version while the stop is in force
    }

    [Fact]
    public async Task R019_NoTemporalButNothingInFlight_TheStopCompletes()
    {
        // DESIRED: with no in-flight execution there is nothing to interrupt, so the stop completes: latch EVIDENCE_CONFIRMED and StoppedEmergency.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: false
        );
        var stopped = await StopAsync(scope);
        Assert.Equal(EmploymentRelationshipState.StoppedEmergency, stopped!.State);
        Assert.Equal("EVIDENCE_CONFIRMED", (await LatchAsync(scope)).State);
    }

    [Fact]
    public async Task R019_AWorkingTemporalClientLetsTheSameStopCompleteAndAnEarlierPendingStopReconcilesOnRetry()
    {
        // DESIRED: with a working client (no pending sessions) the stop completes; the pending retry reuses the original latch and correlation.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: true
        );
        await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() =>
            StopAsync(scope)
        );
        engine.TemporalPresent = true;
        var stopped = await StopAsync(scope);
        Assert.Equal(EmploymentRelationshipState.StoppedEmergency, stopped!.State);
        var (state, evidence) = await LatchAsync(scope);
        Assert.Equal("EVIDENCE_CONFIRMED", state);
        await using var db = scope.RelationshipFactory.CreateDbContext();
        var transition = await db.RelationshipStateHistory.SingleAsync(value =>
            value.RelationshipId == scope.Relationship
            && value.ToState == EmploymentRelationshipState.StoppedEmergency
        );
        Assert.Equal(evidence, transition.EvidenceId);
    }

    [Fact]
    public async Task R019_ReleaseOfARelationshipWhoseStopIsStillPendingIsRefused_TheFenceStaysInForce()
    {
        // DESIRED: a release needs a COMPLETED stop. From the pending-stop state (Active, latch LATCHED) the explicit-release flag is refused, not
        // accepted as an ordinary transition, and nothing is released: the latch, the dispatch-stop row and the effective state are unchanged.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: true
        );
        await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() =>
            StopAsync(scope)
        );

        await Assert.ThrowsAsync<IllegalRelationshipTransitionException>(() =>
            Transition(scope, EmploymentRelationshipState.Active)
        );
        await Assert.ThrowsAsync<ConstitutionalActionDeniedException>(() =>
            Transition(scope, EmploymentRelationshipState.Paused)
        );
        Assert.Equal(EmploymentRelationshipState.Active, (await RelationshipAsync(scope)).State);

        Assert.Equal("LATCHED", (await LatchAsync(scope)).State);
        Assert.Equal(1, await DispatchStopRowsAsync(scope));
        Assert.Equal(["STOPPED"], await EffectiveStatesAsync(scope));
        await Assert.ThrowsAsync<ConversationStoppedException>(() =>
            scope.Fence.ThrowIfLatchedAsync(
                scope.Tenant,
                scope.Relationship,
                CancellationToken.None
            )
        );
    }

    private async Task<List<string>> EffectiveStatesAsync(Scope scope)
    {
        await using var connection = new NpgsqlConnection(_db.ConnectionFor());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            "SELECT effective_state FROM business.employment_effective_stop_states WHERE tenant_id = @t AND relationship_ref = @r ORDER BY state_version",
            connection
        );
        command.Parameters.AddWithValue("t", scope.Tenant);
        command.Parameters.AddWithValue("r", scope.Relationship.ToString("D"));
        var states = new List<string>();
        await using var reader = await command.ExecuteReaderAsync();
        while (await reader.ReadAsync())
            states.Add(reader.GetString(0));
        return states;
    }

    private static Task<EmploymentRelationship?> Transition(
        Scope scope,
        EmploymentRelationshipState target,
        EmergencyStopReleaseAuthorization? authorization = null
    ) =>
        scope.Relationships.TransitionAsync(
            scope.Tenant,
            scope.Relationship,
            scope.Employer,
            RelationshipParticipantRole.Employer,
            target,
            Guid.NewGuid(),
            true,
            CancellationToken.None,
            authorization
        );

    [Fact]
    public async Task R019_AfterACompletedStopAndAValidRelease_DispatchIsRestoredWithoutReauthorisingHaltedWork_AndARepeatedStopStopsAgain_AndStaleAuthorityIsRefused()
    {
        // DESIRED: the effective stop state is the newest version of an append-only record. Release appends RELEASED (latch, dispatch-stop row and
        // earlier versions are untouched): every consumer (BP ConversationStopFence, StoppedAt, the record read) now admits the relationship again,
        // the in-flight execution that the stop halted stays terminal (it is not re-authorised), a second emergency after the release stops it
        // again (a new STOPPED version), and a release replayed with the first stop's authorisation is refused as stale.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: true);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: true
        );
        var stopped = await StopAsync(scope);
        Assert.Equal(EmploymentRelationshipState.StoppedEmergency, stopped!.State);

        EmergencyStopReleaseAuthorization firstAuthorization;
        await using (var db = scope.RelationshipFactory.CreateDbContext())
        {
            var origin = await db.RelationshipStateHistory.SingleAsync(value =>
                value.RelationshipId == scope.Relationship
                && value.ToState == EmploymentRelationshipState.StoppedEmergency
            );
            firstAuthorization = new EmergencyStopReleaseAuthorization(
                true,
                "TIER_4_PORTAL_FRESH",
                DateTimeOffset.UtcNow,
                origin.EvidenceId,
                origin.CorrelationId,
                "RELEASE_EMERGENCY_STOP",
                "Synthetic release"
            );
            var released = await Transition(
                scope,
                EmploymentRelationshipState.Active,
                firstAuthorization
            );
            Assert.Equal(EmploymentRelationshipState.Active, released!.State);
            Assert.Equal("RELEASE_EMERGENCY_STOP", scope.Evidence.LastActionType);
        }

        var relationship = await RelationshipAsync(scope);
        Assert.Equal(EmploymentRelationshipState.Active, relationship.State);
        Assert.Null(relationship.StoppedAt);
        Assert.Equal(["STOPPED", "RELEASED"], await EffectiveStatesAsync(scope));
        Assert.Equal("EVIDENCE_CONFIRMED", (await LatchAsync(scope)).State); // the insert-only latch is a historical record, not cleared
        Assert.Equal(1, await DispatchStopRowsAsync(scope)); // the fence row is never removed
        Assert.False(
            await scope.Fence.IsLatchedAsync(
                scope.Tenant,
                scope.Relationship,
                CancellationToken.None
            )
        );
        await scope.Fence.ThrowIfLatchedAsync(
            scope.Tenant,
            scope.Relationship,
            CancellationToken.None
        );
        await using (var db = scope.Conversations.CreateDbContext())
            Assert.Equal(
                "QUEUED",
                (
                    await db
                        .Executions.AsNoTracking()
                        .SingleAsync(value => value.ExecutionId == scope.Execution)
                ).ProcessingState
            ); // the release does not complete, cancel or re-dispatch the halted execution

        // A second emergency after the release stops the relationship again.
        var again = await StopAsync(scope);
        Assert.Equal(EmploymentRelationshipState.StoppedEmergency, again!.State);
        Assert.Equal(["STOPPED", "RELEASED", "STOPPED"], await EffectiveStatesAsync(scope));
        Assert.True(
            await scope.Fence.IsLatchedAsync(
                scope.Tenant,
                scope.Relationship,
                CancellationToken.None
            )
        );
        await Assert.ThrowsAsync<ConversationStoppedException>(() =>
            scope.Fence.ThrowIfLatchedAsync(
                scope.Tenant,
                scope.Relationship,
                CancellationToken.None
            )
        );

        // The first stop's authorisation cannot release the second stop (stale), the relationship stays stopped.
        await Assert.ThrowsAsync<ConstitutionalActionDeniedException>(() =>
            Transition(scope, EmploymentRelationshipState.Active, firstAuthorization)
        );
        Assert.Equal(
            EmploymentRelationshipState.StoppedEmergency,
            (await RelationshipAsync(scope)).State
        );
        Assert.Equal(["STOPPED", "RELEASED", "STOPPED"], await EffectiveStatesAsync(scope));
    }

    [Fact]
    public async Task R019_TheRecordFunctionUnderTheApplicationRolesRefusesForeignTenantUnstoppedRelationshipAndStaleOrForeignAuthority()
    {
        // The function binds a mutation to the tenant setting, to that tenant's relationship and to the CURRENT stop's evidence (the latch's evidence
        // id), not to a string alone. Under SET ROLE business_app (the setting is what row-level security reads) and ai_runtime_app (no EXECUTE).
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: true);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: false
        );
        await StopAsync(scope);
        var evidence = (await LatchAsync(scope)).Evidence!.Value.ToString("D");
        var other = Guid.NewGuid();
        var never = Guid.NewGuid();

        Assert.Equal(
            "42501",
            await RecordSqlStateAsync(
                "business_app",
                other,
                scope.Tenant,
                scope.Relationship,
                "RELEASED",
                "r",
                evidence
            )
        );
        Assert.Equal(
            "42501",
            await RecordSqlStateAsync(
                "business_app",
                other,
                other,
                scope.Relationship,
                "RELEASED",
                "r",
                evidence
            )
        );
        Assert.Equal(
            "42501",
            await RecordSqlStateAsync(
                "business_app",
                scope.Tenant,
                scope.Tenant,
                never,
                "STOPPED",
                "made-up",
                null
            )
        );
        Assert.Equal(
            "42501",
            await RecordSqlStateAsync(
                "business_app",
                scope.Tenant,
                scope.Tenant,
                scope.Relationship,
                "STOPPED",
                "made-up",
                null
            )
        );
        Assert.Equal(
            "55000",
            await RecordSqlStateAsync(
                "business_app",
                scope.Tenant,
                scope.Tenant,
                scope.Relationship,
                "RELEASED",
                "r",
                Guid.NewGuid().ToString("D")
            )
        );
        Assert.Equal(
            "42501",
            await RecordSqlStateAsync(
                "ai_runtime_app",
                scope.Tenant,
                scope.Tenant,
                scope.Relationship,
                "RELEASED",
                "r",
                evidence
            )
        );
        Assert.Equal(["STOPPED"], await EffectiveStatesAsync(scope));

        Assert.Equal(
            "OK",
            await RecordSqlStateAsync(
                "business_app",
                scope.Tenant,
                scope.Tenant,
                scope.Relationship,
                "RELEASED",
                "r-ok",
                evidence
            )
        );
        Assert.Equal(
            "55000",
            await RecordSqlStateAsync(
                "business_app",
                scope.Tenant,
                scope.Tenant,
                scope.Relationship,
                "RELEASED",
                "r-2",
                Guid.NewGuid().ToString("D")
            )
        );
        Assert.Equal(["STOPPED", "RELEASED"], await EffectiveStatesAsync(scope));
    }

    // Calls the record function as an application role with the given tenant setting; returns "OK" or the SQLSTATE of the refusal.
    private async Task<string> RecordSqlStateAsync(
        string role,
        Guid setting,
        Guid tenant,
        Guid relationship,
        string state,
        string authority,
        string? origin
    )
    {
        await using var connection = new NpgsqlConnection(_db.ConnectionFor());
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        try
        {
            await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, $"SET LOCAL ROLE {role}");
            await using var command = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @s, true), business.record_employment_stop_state(@t, @r, @st, @a, @o)",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("s", setting.ToString("D"));
            command.Parameters.AddWithValue("t", tenant);
            command.Parameters.AddWithValue("r", relationship.ToString("D"));
            command.Parameters.AddWithValue("st", state);
            command.Parameters.AddWithValue("a", authority);
            command.Parameters.AddWithValue("o", (object?)origin ?? DBNull.Value);
            await command.ExecuteScalarAsync();
            await transaction.CommitAsync();
            return "OK";
        }
        catch (PostgresException exception)
        {
            return exception.SqlState;
        }
    }

    [Fact]
    public async Task R019_TheOutboxAfterAStop_SuppressesUndispatchedWork_KeepsDispatchedWorkUncertainNotResent_AndTheReportSaysWhichIsWhich()
    {
        // Undispatched (PENDING) rows are suppressed by the stop with SUPPRESSED_BY_STOP and never sent; rows already DISPATCHING or UNRESOLVED were
        // handed to the provider: a stop cannot recall them, leaves them as they are (reconciled from provider evidence under the original outbox
        // identity, never resent), and the report counts them apart.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: true);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: false
        );
        var pending = await SeedOutboxAsync(scope, "PENDING", 1);
        var dispatching = await SeedOutboxAsync(scope, "DISPATCHING", 2);
        var unresolved = await SeedOutboxAsync(scope, "UNRESOLVED", 3);
        await StopAsync(scope);
        Assert.Equal(("BLOCKED", "SUPPRESSED_BY_STOP"), await OutboxStateAsync(scope, pending));
        Assert.Equal(("DISPATCHING", null), await OutboxStateAsync(scope, dispatching));
        Assert.Equal(("UNRESOLVED", null), await OutboxStateAsync(scope, unresolved));
        await using var db = scope.Conversations.CreateDbContext();
        var report = await scope.Stop.ApplyStopToOutboxAsync(
            db,
            scope.Tenant,
            scope.Relationship,
            CancellationToken.None
        );
        Assert.Equal(new EmergencyStopOutboxReport(0, 1, 1), report); // idempotent: nothing further to suppress; one dispatching, one uncertain
    }

    private async Task<Guid> SeedOutboxAsync(Scope scope, string state, long sequence)
    {
        // Foreign keys to conversation rows are not the mechanism under test (as for the execution seed above).
        var seedOptions = new NpgsqlConnectionStringBuilder(_db.ConnectionFor(scope.Tenant))
        {
            Options =
                $"-c app.current_tenant_id={scope.Tenant:D} -c session_replication_role=replica",
        };
        await using var seed = new ConversationStoreDbContext(
            new DbContextOptionsBuilder<ConversationStoreDbContext>()
                .UseNpgsql(seedOptions.ConnectionString)
                .Options
        );
        var record = new ConversationOutboxRecord
        {
            Environment = scope.Options.Environment,
            TenantId = scope.Tenant,
            RelationshipId = scope.Relationship,
            ConversationId = Guid.NewGuid(),
            Sequence = sequence,
            AggregateId = Guid.NewGuid().ToString("D"),
            OperationFamily = "SEND",
            IdempotencyKey = Guid.NewGuid(),
            PayloadDigest = new string('a', 64),
            PayloadReference = "ref",
            Purpose = "CONVERSATION",
            RecipientBindingDigest = new string('b', 64),
            State = state,
            AttemptNumber = 1,
        };
        seed.ConversationOutbox.Add(record);
        await seed.SaveChangesAsync();
        return record.OutboxId;
    }

    private async Task<(string State, string? Reason)> OutboxStateAsync(Scope scope, Guid outboxId)
    {
        await using var db = scope.Conversations.CreateDbContext();
        var row = await db
            .ConversationOutbox.AsNoTracking()
            .SingleAsync(value => value.OutboxId == outboxId);
        return (row.State, row.BlockedReason);
    }

    [Fact]
    public async Task R019_TheAirLoginSeesTheStopRowUnderRlsAndNoRuntimeLoginCanUpdateOrDeleteTheFenceOrTheEffectiveStateRecord()
    {
        // DESIRED: employment_dispatch_stops grants INSERT/SELECT only and the effective-state record is append-only for everyone (even its owner:
        // a trigger refuses UPDATE and DELETE); UPDATE and DELETE are granted to no runtime role; latch DELETE is revoked. The only way the stop is
        // lifted is a new RELEASED version, recorded through the release authorisation. The latch CHECK still has no RELEASED state: the latch is
        // a historical record.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: true);
        await using var _ = engine;
        var scope = await SeedAsync(
            EmploymentRelationshipState.Active,
            engine,
            inFlightExecution: false
        );
        await StopAsync(scope);

        await using var connection = new NpgsqlConnection(_db.ConnectionFor());
        await connection.OpenAsync();
        var table = "constitutional.employment_dispatch_stops";
        foreach (
            var role in new[] { "ai_runtime_app", "constitutional_app", "bp_owner", "business_app" }
        )
        {
            foreach (var verb in new[] { "UPDATE", "DELETE" })
            {
                await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, $"SET ROLE {role}");
                var sql =
                    verb == "UPDATE"
                        ? $"UPDATE {table} SET stopped_at = now()"
                        : $"DELETE FROM {table}";
                var denied = await Assert.ThrowsAsync<PostgresException>(() =>
                    Wc236DiagStopReleaseFixture.ExecuteAsync(connection, sql)
                );
                Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, denied.SqlState);
                await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, "RESET ROLE");
            }
        }
        Assert.True(await Privilege(connection, "ce_owner", table, "DELETE"));
        Assert.True(await Privilege(connection, "ce_owner", table, "UPDATE"));
        Assert.False(
            await Privilege(
                connection,
                "business_app",
                "business.relationship_emergency_stop_latches",
                "DELETE"
            )
        );
        Assert.False(
            await Privilege(
                connection,
                "business_app",
                "business.relationship_emergency_stop_latches",
                "UPDATE"
            )
        );
        foreach (var role in new[] { "ai_runtime_app", "constitutional_app", "business_app" })
        {
            Assert.False(
                await Privilege(
                    connection,
                    role,
                    "business.employment_effective_stop_states",
                    "UPDATE"
                )
            );
            Assert.False(
                await Privilege(
                    connection,
                    role,
                    "business.employment_effective_stop_states",
                    "DELETE"
                )
            );
            Assert.False(
                await Privilege(
                    connection,
                    role,
                    "business.employment_effective_stop_states",
                    "INSERT"
                )
            );
            Assert.True(
                await Privilege(
                    connection,
                    role,
                    "business.employment_effective_stop_states",
                    "SELECT"
                )
            );
        }
        var appendOnly = await Assert.ThrowsAsync<PostgresException>(() =>
            Wc236DiagStopReleaseFixture.ExecuteAsync(
                connection,
                "DELETE FROM business.employment_effective_stop_states"
            )
        );
        Assert.Equal("55000", appendOnly.SqlState);

        // AIR's own view: its login sees exactly this tenant's row once the tenant setting is present (row-level security in force for it).
        await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, "BEGIN");
        await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, "SET LOCAL ROLE ai_runtime_app");
        await Wc236DiagStopReleaseFixture.ExecuteAsync(
            connection,
            $"SELECT set_config('app.current_tenant_id', '{scope.Tenant:D}', true)"
        );
        await using (
            var count = new NpgsqlCommand(
                $"SELECT count(*) FROM {table} WHERE relationship_ref = ai_runtime.employment_dispatch_relationship_key('{scope.Relationship.ToString("D").ToUpperInvariant()}')",
                connection
            )
        )
            Assert.Equal(1L, await count.ExecuteScalarAsync());
        await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, "ROLLBACK");

        await using var nonState = new NpgsqlCommand(
            "UPDATE business.relationship_emergency_stop_latches SET state = 'RELEASED'",
            connection
        );
        await Assert.ThrowsAsync<PostgresException>(() => nonState.ExecuteNonQueryAsync());
    }

    private static async Task<bool> Privilege(
        NpgsqlConnection connection,
        string role,
        string table,
        string privilege
    )
    {
        await using var command = new NpgsqlCommand(
            "SELECT has_table_privilege(@r, @t, @p)",
            connection
        );
        command.Parameters.AddWithValue("r", role);
        command.Parameters.AddWithValue("t", table);
        command.Parameters.AddWithValue("p", privilege);
        return (bool)(await command.ExecuteScalarAsync())!;
    }

    [Fact]
    public void R019_ConstitutionalEngineValidateActionReadsTheCurrentEffectiveStopStateWithoutALock_AndNoSourceDeletesTheFence()
    {
        // DESIRED: CE ValidateAction's stop fence reads the fence row through the newest effective-state version (a RELEASED latest version lifts it);
        // the CE stop writers record a STOPPED version beside the fence row; no src file issues DELETE or UPDATE against the fence table.
        var root = RepositoryPaths.Root();
        var ce = File.ReadAllText(
            Path.Combine(root, "src/constitutional-engine/Services/ConstitutionalEngineService.cs")
        );
        Assert.Contains("FROM constitutional.employment_dispatch_stops f", ce);
        Assert.Contains("business.employment_effective_stop_states", ce);
        Assert.Equal(
            2,
            System
                .Text.RegularExpressions.Regex.Matches(ce, "business.record_employment_stop_state")
                .Count
        );
        var offenders = Directory
            .EnumerateFiles(Path.Combine(root, "src"), "*.*", SearchOption.AllDirectories)
            .Where(path => path.EndsWith(".cs") || path.EndsWith(".py") || path.EndsWith(".sql"))
            .Where(path => !path.Contains("/obj/") && !path.Contains("/bin/"))
            .Where(path =>
            {
                var text = File.ReadAllText(path);
                return System.Text.RegularExpressions.Regex.IsMatch(
                    text,
                    @"(DELETE\s+FROM|UPDATE)\s+constitutional\.employment_dispatch_stops",
                    System.Text.RegularExpressions.RegexOptions.IgnoreCase
                );
            })
            .ToArray();
        Assert.Empty(offenders);
    }

    [Fact]
    public void R019_TheControllerMapsEveryStopFailureIncludingPendingReconciliationToHttp503()
    {
        // DESIRED: EmergencyStopReconciliationPendingException reaches the generic catch and becomes 503 'Emergency Stop remains unresolved': a
        // pending stop is never answered as complete.
        // (EmploymentRelationshipsController.StopAsync): only IllegalRelationshipTransition (409) is handled separately.
        var text = File.ReadAllText(
            Path.Combine(
                RepositoryPaths.Root(),
                "src/business-platform/Controllers/EmploymentRelationshipsController.cs"
            )
        );
        var stop = text[
            text.IndexOf("public async Task<IActionResult> StopAsync(", StringComparison.Ordinal)..
        ];
        stop = stop[
            ..stop.IndexOf(
                "[HttpPost(\"{relationshipId:guid}/emergency-stop/release\")]",
                StringComparison.Ordinal
            )
        ];
        Assert.Contains("Emergency Stop remains unresolved", stop);
        Assert.DoesNotContain("EmergencyStopReconciliationPendingException", stop);
        Assert.Contains("statusCode: 503", stop);
    }

    [Fact]
    public void R019_TheWhatsAppProviderAdapterRechecksTheEffectiveFenceAfterBeginDispatchAndBeforeTheHttpSend()
    {
        // DESIRED: the outbox fence is the effective stop state: WhatsAppCloudProviderAdapter.DispatchAsync re-checks ConversationStopFence (which reads
        // the effective state, so a release restores sending and a later stop fences it again) three times after BeginDispatchAsync, the last before the
        // HTTP read for a customer route, and the outbox service's own eligibility check reads the same effective state. The worker has no check of
        // its own. The interval from the last check to the provider response cannot be fenced by Business Platform: it is reported as residual, and
        // a stop landing in it is reconciled from the provider outcome by the existing delivery reconciliation.
        var outbox = File.ReadAllText(
            Path.Combine(
                RepositoryPaths.Root(),
                "src/business-platform/Services/WhatsAppOutboxService.cs"
            )
        );
        Assert.Contains("EmploymentEffectiveStopState.IsStoppedAsync", outbox);
        Assert.DoesNotContain("FROM constitutional.employment_dispatch_stops WHERE", outbox);
        var adapter = File.ReadAllText(
            Path.Combine(
                RepositoryPaths.Root(),
                "src/business-platform/Services/WhatsAppCloudProviderAdapter.cs"
            )
        );
        var dispatch = adapter[
            adapter.IndexOf(
                "public async Task<WhatsAppDispatchObservation> DispatchAsync(",
                StringComparison.Ordinal
            )..
        ];
        dispatch = dispatch[
            ..dispatch.IndexOf(
                "public async Task<WhatsAppDispatchObservation> ReconcileAsync(",
                StringComparison.Ordinal
            )
        ];
        var checks = System
            .Text.RegularExpressions.Regex.Matches(dispatch, "stopFence\\.ThrowIfLatchedAsync")
            .Count;
        var lastCheck = dispatch.LastIndexOf(
            "stopFence.ThrowIfLatchedAsync",
            StringComparison.Ordinal
        );
        var send = dispatch.IndexOf(
            "WhatsAppKeyVaultCredentials.ReadJsonAsync(",
            StringComparison.Ordinal
        );
        Assert.Equal(3, checks);
        Assert.True(lastCheck > 0 && send > lastCheck);
        Assert.DoesNotContain("lock_employment_dispatch", dispatch);
        var worker = File.ReadAllText(
            Path.Combine(
                RepositoryPaths.Root(),
                "src/business-platform/Services/WhatsAppOutboxWorker.cs"
            )
        );
        Assert.DoesNotContain("stopFence", worker);
        // The dispatch decision is one step under the relationship's dispatch lock (the stop's lock), the result is recorded against a re-read of the
        // effective stop, a stop seen before the send is NOT_SENT (suppressed), never UNKNOWN, and an uncertain send is reconciled, never resent.
        var service = File.ReadAllText(
            Path.Combine(
                RepositoryPaths.Root(),
                "src/business-platform/Services/WhatsAppOutboxService.cs"
            )
        );
        var begin = service[
            service.IndexOf(
                "public async Task<bool> BeginDispatchAsync(",
                StringComparison.Ordinal
            )..
        ];
        begin = begin[
            ..begin.IndexOf("public async Task HeartbeatAsync(", StringComparison.Ordinal)
        ];
        var lockAt = begin.IndexOf("LockDispatchAsync", StringComparison.Ordinal);
        Assert.True(
            lockAt > 0 && lockAt < begin.IndexOf("IsLatchedAsync", StringComparison.Ordinal)
        );
        Assert.Contains("StopSuppressedReason", begin);
        Assert.Contains("stoppedAtResult", service);
        Assert.Contains("DispatchedBeforeStopSignal", service);
        Assert.Contains(
            "catch (ConversationStoppedException) when (!lease.ReconciliationRequired)",
            worker
        );
        Assert.Contains("reconciliationRequired =", service); // UNRESOLVED and DISPATCHING leases reconcile; they do not increment the attempt or resend
    }

    // A loopback gRPC server that answers only ConstitutionalService.TriggerEmergencyStop.
    private sealed class FakeConstitutionalEngine : IAsyncDisposable
    {
        private WebApplication _app = default!;
        public string Url { get; private set; } = string.Empty;
        public bool TemporalPresent { get; set; }
        public List<EmergencyStopRequest> Requests { get; } = [];

        public static async Task<FakeConstitutionalEngine> StartAsync(bool temporalPresent)
        {
            var engine = new FakeConstitutionalEngine { TemporalPresent = temporalPresent };
            var builder = WebApplication.CreateBuilder();
            builder.Configuration.Sources.Clear(); // environment, launch and host-level URL settings must not add endpoints
            builder.Configuration.AddInMemoryCollection(
                new Dictionary<string, string?> { ["urls"] = "http://127.0.0.1:0" }
            );
            builder.Logging.ClearProviders();
            builder.WebHost.ConfigureKestrel(kestrel =>
                kestrel.ConfigureEndpointDefaults(listen => listen.Protocols = HttpProtocols.Http2)
            );
            var app = builder.Build();
            app.MapPost(
                "/constitutional.v1.ConstitutionalService/TriggerEmergencyStop",
                async (HttpContext context) =>
                {
                    using var buffer = new MemoryStream();
                    await context.Request.Body.CopyToAsync(buffer);
                    var bytes = buffer.ToArray();
                    var length = (int)BinaryPrimitives.ReadUInt32BigEndian(bytes.AsSpan(1, 4));
                    var request = EmergencyStopRequest.Parser.ParseFrom(bytes, 5, length);
                    engine.Requests.Add(request);
                    var response = new EmergencyStopResponse
                    {
                        EmergencyStopRecordId = $"EMERGENCY_STOP:{Guid.NewGuid():D}",
                        RecordedAt = Timestamp.FromDateTimeOffset(DateTimeOffset.UtcNow),
                    };
                    response.AffectedSessions.AddRange(request.ActiveSessionIds);
                    if (!engine.TemporalPresent)
                        response.PendingSessions.AddRange(request.ActiveSessionIds);
                    var payload = response.ToByteArray();
                    var frame = new byte[5 + payload.Length];
                    BinaryPrimitives.WriteUInt32BigEndian(frame.AsSpan(1, 4), (uint)payload.Length);
                    payload.CopyTo(frame, 5);
                    context.Response.ContentType = "application/grpc";
                    await context.Response.Body.WriteAsync(frame);
                    context.Response.AppendTrailer("grpc-status", "0");
                }
            );
            await app.StartAsync();
            engine._app = app;
            engine.Url = app
                .Services.GetRequiredService<IServer>()
                .Features.Get<IServerAddressesFeature>()!
                .Addresses.First(address => address.Contains("127.0.0.1"));
            // Warm-up so the first measured call is not lost to JIT and connection set-up: the gateway's own deadline is 200 ms.
            using (var channel = Grpc.Net.Client.GrpcChannel.ForAddress(engine.Url))
            {
                var warm = new EmergencyStopRequest
                {
                    ContractId = Guid.NewGuid().ToString("D"),
                    StoppedBy = Guid.NewGuid().ToString("D"),
                };
                await new ConstitutionalService.ConstitutionalServiceClient(
                    channel
                ).TriggerEmergencyStopAsync(warm);
            }
            engine.Requests.Clear();
            return engine;
        }

        public async ValueTask DisposeAsync()
        {
            await _app.StopAsync();
            await _app.DisposeAsync();
        }
    }
}

// Architecture-Asset: as-implemented-reference-architecture.md#12.5 | finding F8 | story S9 | characterisation: convert to desired-behaviour assertions when the story lands
// WC-236 diagnostic batch 1 (Business Platform): emergency stop with in-flight executions, then release. CHARACTERISATION tests.
// Each test asserts the ACTUAL behaviour of the UNCHANGED code and records the PREDICTION (reference architecture sections 8 and 12.5) and the
// INVARIANT it relates to. Select with: dotnet test --filter "FullyQualifiedName~Wc236Diag".
//
// Levels: the REAL RelationshipEmergencyStopService, GrpcRelationshipEmergencyStopGateway, EmploymentRelationshipService and ConversationStopFence
// over REAL PostgreSQL in which the REAL infrastructure/postgres/init/85 dispatch-stop fence script is applied (insert trigger included).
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
        await ExecuteAsync(db, "CREATE SCHEMA IF NOT EXISTS constitutional; CREATE SCHEMA IF NOT EXISTS ai_runtime;");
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
                Options = $"-c app.current_tenant_id={scope.Tenant:D} -c session_replication_role=replica",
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
        var latch = await db.EmergencyStopLatches.AsNoTracking().SingleAsync(value =>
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
        return await db.EmploymentRelationships.AsNoTracking().SingleAsync(value =>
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
    public async Task S1_NoTemporalWithAnInFlightExecution_LatchesAndFencesButTheRelationshipNeverReachesStoppedEmergencyAndEveryRetryStaysPending()
    {
        // PREDICTION: CE (null ITemporalClient) reports the in-flight session pending; the gateway raises RpcException(Unavailable); BP records a
        // reconciliation signal and throws EmergencyStopReconciliationPendingException (the controller maps any such exception to HTTP 503);
        // the latch stays LATCHED, the relationship stays Active, and the database fence is already live (employment_dispatch_stops row).
        // INVARIANT: missing interruption capability is NOT a successful stop completion; the customer fence must not depend on the runtime signal.
        // ACTUAL: CONFIRMED, including that a retry is pending again and again while CE has no client: in this condition the relationship can never
        // reach StoppedEmergency, yet the fence blocks new work (so protection without completion).
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(EmploymentRelationshipState.Active, engine, inFlightExecution: true);

        var first = await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() => StopAsync(scope));
        var rpc = Assert.IsType<RpcException>(first.InnerException);
        Assert.Equal(StatusCode.Unavailable, rpc.StatusCode);
        Assert.Equal([scope.Execution.ToString("D")], engine.Requests.Single().ActiveSessionIds);

        Assert.Equal(("LATCHED", (Guid?)null), await LatchAsync(scope));
        Assert.Equal(EmploymentRelationshipState.Active, (await RelationshipAsync(scope)).State);
        Assert.Equal(1, await DispatchStopRowsAsync(scope));
        Assert.True(await scope.Fence.IsLatchedAsync(scope.Tenant, scope.Relationship, CancellationToken.None));
        await using (var db = scope.Conversations.CreateDbContext())
            Assert.Contains(
                await db.OperationalSignals.ToListAsync(),
                signal => signal.Code == "EVIDENCE_RECONCILIATION_PENDING" && signal.Category == "EMERGENCY_STOP"
            );

        await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() => StopAsync(scope));
        Assert.Equal(2, engine.Requests.Count);
        Assert.Equal(EmploymentRelationshipState.Active, (await RelationshipAsync(scope)).State);
        Assert.Equal(("LATCHED", (Guid?)null), await LatchAsync(scope));
        Assert.Equal(1, await DispatchStopRowsAsync(scope));
    }

    [Fact]
    public async Task S1_NoTemporalButNothingInFlight_TheStopCompletes()
    {
        // PREDICTION (refinement): with no in-flight execution a null client reports nothing pending, so the stop completes.
        // ACTUAL: CONFIRMED: latch EVIDENCE_CONFIRMED and StoppedEmergency. The no-client defect is invisible until an execution exists.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(EmploymentRelationshipState.Active, engine, inFlightExecution: false);
        var stopped = await StopAsync(scope);
        Assert.Equal(EmploymentRelationshipState.StoppedEmergency, stopped!.State);
        Assert.Equal("EVIDENCE_CONFIRMED", (await LatchAsync(scope)).State);
    }

    [Fact]
    public async Task S1_AWorkingTemporalClientLetsTheSameStopCompleteAndAnEarlierPendingStopReconcilesOnRetry()
    {
        // PREDICTION: with a working client (no pending sessions) the stop completes; the pending retry reuses the original latch and correlation.
        // ACTUAL: CONFIRMED: first call pending (latch LATCHED, Active); after CE is 'fixed' the retry by the same participant sets
        // EVIDENCE_CONFIRMED, commits StoppedEmergency with the latch's evidence id and the ORIGINAL correlation id.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(EmploymentRelationshipState.Active, engine, inFlightExecution: true);
        await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() => StopAsync(scope));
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
    public async Task S2_ReleaseOfARelationshipThatNeverReachedStoppedEmergencyIsNotARelease_ItIsAnOrdinaryTransitionAndTheFenceStaysLatched()
    {
        // PREDICTION: release requires StoppedEmergency; from the pending-stop state (Active, latch LATCHED) a release attempt is refused or is an
        // ordinary transition, and nothing clears the latch or the dispatch-stop row.
        // ACTUAL: Active->Active is an IllegalRelationshipTransitionException (release impossible). Active->Paused with the explicit-release flag is
        // ACCEPTED as an ordinary TRANSITION_EMPLOYMENT_RELATIONSHIP (not RELEASE_EMERGENCY_STOP): the flag is ignored and no stop evidence is
        // checked, and Paused->Active then works too. The relationship is Active again while the latch is still LATCHED and the dispatch-stop row
        // still exists: relationship state and fence are independent (a relationship that 'looks Active' cannot dispatch).
        // INVARIANT: a stop must remain effective until an evidenced release; ordinary state transitions do not release it (upheld) but also do
        // not refuse while a stop is pending (relationship lifecycle is not gated by the latch).
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: false);
        await using var _ = engine;
        var scope = await SeedAsync(EmploymentRelationshipState.Active, engine, inFlightExecution: true);
        await Assert.ThrowsAsync<EmergencyStopReconciliationPendingException>(() => StopAsync(scope));

        await Assert.ThrowsAsync<IllegalRelationshipTransitionException>(() => Transition(scope, EmploymentRelationshipState.Active));
        var paused = await Transition(scope, EmploymentRelationshipState.Paused);
        Assert.Equal(EmploymentRelationshipState.Paused, paused!.State);
        Assert.Equal("TRANSITION_EMPLOYMENT_RELATIONSHIP", scope.Evidence.LastActionType);
        var active = await Transition(scope, EmploymentRelationshipState.Active);
        Assert.Equal(EmploymentRelationshipState.Active, active!.State);

        Assert.Equal("LATCHED", (await LatchAsync(scope)).State);
        Assert.Equal(1, await DispatchStopRowsAsync(scope));
        await Assert.ThrowsAsync<ConversationStoppedException>(() =>
            scope.Fence.ThrowIfLatchedAsync(scope.Tenant, scope.Relationship, CancellationToken.None)
        );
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
    public async Task S2_AfterACompletedStopAndAValidRelease_EveryDurableStopIndicatorStillRefuses_NoCodeClearsTheFence_AndAStopRetryIsRejected()
    {
        // PREDICTION: release changes only relationship state; the latch row, employment_dispatch_stops row and StoppedAt persist, so every consumer
        // (BP ConversationStopFence, ingestion, AIR lock/store, CE ValidateAction) keeps refusing; no runtime login can UPDATE/DELETE the
        // dispatch-stop row; a stop retry after release is rejected as evidence reuse.
        // ACTUAL: CONFIRMED for BP (fence, StoppedAt), the database row and privileges. CE ValidateAction and the AIR store read the same row (CE by
        // source inspection below, AIR in the Python twin test_wc236_diag_stop_release_air.py). The owner role ce_owner could delete (has the
        // privilege); no code in src does. Nothing in the repository restores dispatch after a release: the restored relationship is Active but
        // permanently unable to dispatch (operational consequence: a released customer cannot be served until an operator clears rows by hand).
        // INVARIANT VIOLATED (or at least unreconciled): 'Restoration of authority' (release) does not restore authority; the release contract
        // promises an Active/Paused relationship that the fence still forbids.
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: true);
        await using var _ = engine;
        var scope = await SeedAsync(EmploymentRelationshipState.Active, engine, inFlightExecution: true);
        var stopped = await StopAsync(scope);
        Assert.Equal(EmploymentRelationshipState.StoppedEmergency, stopped!.State);

        await using (var db = scope.RelationshipFactory.CreateDbContext())
        {
            var origin = await db.RelationshipStateHistory.SingleAsync(value =>
                value.RelationshipId == scope.Relationship
                && value.ToState == EmploymentRelationshipState.StoppedEmergency
            );
            var released = await Transition(
                scope,
                EmploymentRelationshipState.Active,
                new EmergencyStopReleaseAuthorization(
                    true,
                    "TIER_4_PORTAL_FRESH",
                    DateTimeOffset.UtcNow,
                    origin.EvidenceId,
                    origin.CorrelationId,
                    "RELEASE_EMERGENCY_STOP",
                    "Synthetic diagnostic release"
                )
            );
            Assert.Equal(EmploymentRelationshipState.Active, released!.State);
            Assert.Equal("RELEASE_EMERGENCY_STOP", scope.Evidence.LastActionType);
        }

        var relationship = await RelationshipAsync(scope);
        Assert.Equal(EmploymentRelationshipState.Active, relationship.State);
        Assert.NotNull(relationship.StoppedAt); // ingestion refuses on StoppedAt too (ConversationRuntimeEventIngestion.cs:157-161)
        Assert.Equal("EVIDENCE_CONFIRMED", (await LatchAsync(scope)).State);
        Assert.Equal(1, await DispatchStopRowsAsync(scope));
        Assert.True(await scope.Fence.IsLatchedAsync(scope.Tenant, scope.Relationship, CancellationToken.None));
        await Assert.ThrowsAsync<ConversationStoppedException>(() =>
            scope.Fence.ThrowIfLatchedAsync(scope.Tenant, scope.Relationship, CancellationToken.None)
        );

        // A second stop after release is refused as evidence reuse (the original evidence id is bound to a StoppedEmergency history row).
        await Assert.ThrowsAsync<ConstitutionalActionDeniedException>(() => StopAsync(scope));
        Assert.Equal(EmploymentRelationshipState.Active, (await RelationshipAsync(scope)).State);
    }

    [Fact]
    public async Task S2_TheAirLoginSeesTheStopRowUnderRlsAndNoRuntimeLoginCanUpdateOrDeleteIt_OnlyTheOwnerRoleCould()
    {
        // PREDICTION: employment_dispatch_stops grants INSERT/SELECT only; UPDATE and DELETE are granted to no runtime role; latch DELETE revoked.
        // ACTUAL: CONFIRMED as applied from the real script in this database (SQLSTATE 42501 on UPDATE and DELETE under SET ROLE for every listed
        // role); ce_owner (table owner) holds DELETE and UPDATE by ownership. The latch table: business_app cannot DELETE and can UPDATE only
        // state/evidence columns, and the CHECK admits only LATCHED and EVIDENCE_CONFIRMED (no RELEASED state exists).
        var engine = await FakeConstitutionalEngine.StartAsync(temporalPresent: true);
        await using var _ = engine;
        var scope = await SeedAsync(EmploymentRelationshipState.Active, engine, inFlightExecution: false);
        await StopAsync(scope);

        await using var connection = new NpgsqlConnection(_db.ConnectionFor());
        await connection.OpenAsync();
        var table = "constitutional.employment_dispatch_stops";
        foreach (var role in new[] { "ai_runtime_app", "constitutional_app", "bp_owner", "business_app" })
        {
            foreach (var verb in new[] { "UPDATE", "DELETE" })
            {
                await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, $"SET ROLE {role}");
                var sql = verb == "UPDATE" ? $"UPDATE {table} SET stopped_at = now()" : $"DELETE FROM {table}";
                var denied = await Assert.ThrowsAsync<PostgresException>(() =>
                    Wc236DiagStopReleaseFixture.ExecuteAsync(connection, sql)
                );
                Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, denied.SqlState);
                await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, "RESET ROLE");
            }
        }
        Assert.True(await Privilege(connection, "ce_owner", table, "DELETE"));
        Assert.True(await Privilege(connection, "ce_owner", table, "UPDATE"));
        Assert.False(await Privilege(connection, "business_app", "business.relationship_emergency_stop_latches", "DELETE"));
        Assert.False(await Privilege(connection, "business_app", "business.relationship_emergency_stop_latches", "UPDATE"));

        // AIR's own view: its login sees exactly this tenant's row once the tenant setting is present (row-level security in force for it).
        await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, "BEGIN");
        await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, "SET LOCAL ROLE ai_runtime_app");
        await Wc236DiagStopReleaseFixture.ExecuteAsync(connection, $"SELECT set_config('app.current_tenant_id', '{scope.Tenant:D}', true)");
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

    private static async Task<bool> Privilege(NpgsqlConnection connection, string role, string table, string privilege)
    {
        await using var command = new NpgsqlCommand("SELECT has_table_privilege(@r, @t, @p)", connection);
        command.Parameters.AddWithValue("r", role);
        command.Parameters.AddWithValue("t", table);
        command.Parameters.AddWithValue("p", privilege);
        return (bool)(await command.ExecuteScalarAsync())!;
    }

    [Fact]
    public void S2_ConstitutionalEngineValidateActionReadsTheSameDispatchStopRowWithoutALock_AndNoSourceDeletesIt()
    {
        // PREDICTION: CE ValidateAction's stop fence is a plain SELECT of employment_dispatch_stops (no advisory lock), so release cannot lift it.
        // ACTUAL: CONFIRMED by source inspection. The CE read and the only writers (INSERT ... ON CONFLICT DO NOTHING) are in
        // ConstitutionalEngineService.cs; no src file issues DELETE or UPDATE against the table.
        var root = RepositoryPaths.Root();
        var ce = File.ReadAllText(Path.Combine(root, "src/constitutional-engine/Services/ConstitutionalEngineService.cs"));
        Assert.Contains("SELECT 1 AS \\\"Value\\\" FROM constitutional.employment_dispatch_stops", ce);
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
    public void S5_TheControllerMapsEveryStopFailureIncludingPendingReconciliationToHttp503()
    {
        // PREDICTION: EmergencyStopReconciliationPendingException reaches the generic catch and becomes 503 'Emergency Stop remains unresolved'.
        // ACTUAL: CONFIRMED by source inspection (EmploymentRelationshipsController.StopAsync, lines ~874-915): only IllegalRelationshipTransition
        // (409) is handled separately; the pending exception has no dedicated mapping.
        var text = File.ReadAllText(
            Path.Combine(RepositoryPaths.Root(), "src/business-platform/Controllers/EmploymentRelationshipsController.cs")
        );
        var stop = text[text.IndexOf("public async Task<IActionResult> StopAsync(", StringComparison.Ordinal)..];
        stop = stop[..stop.IndexOf("[HttpPost(\"{relationshipId:guid}/emergency-stop/release\")]", StringComparison.Ordinal)];
        Assert.Contains("Emergency Stop remains unresolved", stop);
        Assert.DoesNotContain("EmergencyStopReconciliationPendingException", stop);
        Assert.Contains("statusCode: 503", stop);
    }

    [Fact]
    public void S6_TheWhatsAppProviderAdapterRechecksTheFenceAfterBeginDispatchAndBeforeTheHttpSend_SoTheWindowIsNarrowerThanPredicted()
    {
        // PREDICTION (reference 12.5 'WhatsApp gap'): BeginDispatchAsync commits DISPATCHING, then the provider send runs with no lock and
        // no re-check, so a stop in that window still sends.
        // ACTUAL: DISPROVED IN PART (source-level; a runtime exercise needs the protected-credential, data-protection and HTTP harness and was not
        // built). The worker (WhatsAppOutboxWorker.ProcessLeaseAsync) calls the provider straight after BeginDispatchAsync with no check of its own, but
        // WhatsAppCloudProviderAdapter.DispatchAsync re-checks ConversationStopFence three times (after recipient/eligibility checks, before the
        // budget reservation's final eligibility check, and - for a customer route - immediately before the lease check and the HTTP read), each
        // BEFORE the HTTP send. So a stop landing between BeginDispatch and those checks blocks the send (recorded UNKNOWN by the adapter's catch
        // or NOT_SENT by the worker). The residual window is from the last check to the HTTP response: no advisory lock, no serialisation
        // with the stop, so a stop landing inside that interval still sends. The guest-discovery (non-customer) route lacks the final check.
        var adapter = File.ReadAllText(
            Path.Combine(RepositoryPaths.Root(), "src/business-platform/Services/WhatsAppCloudProviderAdapter.cs")
        );
        var dispatch = adapter[
            adapter.IndexOf("public async Task<WhatsAppDispatchObservation> DispatchAsync(", StringComparison.Ordinal)..
        ];
        dispatch = dispatch[..dispatch.IndexOf("public async Task<WhatsAppDispatchObservation> ReconcileAsync(", StringComparison.Ordinal)];
        var checks = System.Text.RegularExpressions.Regex.Matches(dispatch, "stopFence\\.ThrowIfLatchedAsync").Count;
        var lastCheck = dispatch.LastIndexOf("stopFence.ThrowIfLatchedAsync", StringComparison.Ordinal);
        var send = dispatch.IndexOf("WhatsAppKeyVaultCredentials.ReadJsonAsync(", StringComparison.Ordinal);
        Assert.Equal(3, checks);
        Assert.True(lastCheck > 0 && send > lastCheck);
        Assert.DoesNotContain("lock_employment_dispatch", dispatch);
        var worker = File.ReadAllText(Path.Combine(RepositoryPaths.Root(), "src/business-platform/Services/WhatsAppOutboxWorker.cs"));
        Assert.DoesNotContain("stopFence", worker);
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
            builder.Configuration.AddInMemoryCollection(new Dictionary<string, string?> { ["urls"] = "http://127.0.0.1:0" });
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
            engine.Url = app.Services
                .GetRequiredService<IServer>()
                .Features.Get<IServerAddressesFeature>()!
                .Addresses.First(address => address.Contains("127.0.0.1"));
            // Warm-up so the first measured call is not lost to JIT and connection set-up: the gateway's own deadline is 200 ms.
            using (var channel = Grpc.Net.Client.GrpcChannel.ForAddress(engine.Url))
            {
                var warm = new EmergencyStopRequest { ContractId = Guid.NewGuid().ToString("D"), StoppedBy = Guid.NewGuid().ToString("D") };
                await new ConstitutionalService.ConstitutionalServiceClient(channel).TriggerEmergencyStopAsync(warm);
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

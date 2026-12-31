// Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md; adr/ADR-066-addendum-2-standing-duty-envelope-autonomous-turns.md (WC-229)
// Constitutional basis: C-001, C-023, C-043, C-059
// Synthetic data only: a throwaway PostgreSQL with the real migrations (replayed once to prove they are idempotent); billing, the Constitutional Engine and the runtime are fakes.

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Autonomous;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229AutonomousDatabase : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc229-03-standing-authority-and-autonomous-dispatch.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("wc229auto")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app; CREATE SCHEMA payload_store;"
        );
        foreach (var migration in Migrations)
        {
            var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(migration));
            await ExecuteAsync(sql);
            await ExecuteAsync(sql);
        }
        App = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }
}

internal sealed class FakeConstitution : IRelationshipConstitutionalGateway
{
    public List<(string Action, string Parameters)> Calls { get; } = [];
    public bool Deny { get; set; }

    public Task<Guid> AuthorizeAndRecordAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        string actionType,
        Guid correlationId,
        object actionParameters,
        CancellationToken cancellationToken
    )
    {
        Calls.Add((actionType, JsonSerializer.Serialize(actionParameters)));
        return Deny
            ? throw new InvalidOperationException("DENIED")
            : Task.FromResult(Guid.NewGuid());
    }
}

internal sealed class FakeStandingMandates(Wc225Mandates stored) : IStandingMandateResolver
{
    public Task<OperationalMandateV1> ResolveStandingAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid dispatchId,
        Guid constitutionalEvidenceId,
        string skillId,
        StandingAuthorityRef authority,
        CancellationToken cancellationToken
    )
    {
        var mandate = Wc225Kit.Mandate(tenantId, relationshipId, Wc225Kit.TypeA, dispatchId) with
        {
            OperationalPurpose = OperationalMandateResolver.StandingEventPurpose,
            ApprovalRefs = [authority.Reference],
        };
        var json = Wc225Kit.MandateJson(mandate);
        json["operationalPurpose"] = mandate.OperationalPurpose;
        stored.ByIdempotency[dispatchId] = json;
        return Task.FromResult(mandate);
    }
}

internal sealed class FakeGate : IAutonomousRelationshipGate
{
    public AutonomousRelationshipFacts? Facts { get; set; } = new(Wc225Kit.TypeA, true, false);

    public Task<AutonomousRelationshipFacts?> ReadAsync(
        AutonomousScope scope,
        CancellationToken ct
    ) => Task.FromResult(Facts);
}

internal sealed class FakeTurns : IAutonomousTurnGateway
{
    public string Conclusion { get; set; } = AutonomousTurnOutcome.Completed;
    public ReasoningSpend? Spend { get; set; } = new(1, 360, 1, "turn-0001");
    public TaskCompletionSource? Hold { get; set; }
    public TaskCompletionSource Started { get; } = new();
    public List<AutonomousTurnEnvelope> Runs { get; } = [];
    public List<Guid> Cancelled { get; } = [];

    public async Task<AutonomousTurnOutcome> RunAsync(
        AutonomousTurnEnvelope envelope,
        CancellationToken ct
    )
    {
        Runs.Add(envelope);
        Started.TrySetResult();
        if (Hold is not null)
            await Hold.Task;
        return new AutonomousTurnOutcome(Conclusion, Spend);
    }

    public Task CancelAsync(Guid dispatchId, CancellationToken ct)
    {
        Cancelled.Add(dispatchId);
        return Task.CompletedTask;
    }
}

internal sealed class UncertainRelease(Wc225Billing inner) : IAuthenticatedOfferingUsageGateway
{
    public Task<OfferingUsageReceipt> ReserveAsync(
        OfferingUsageIdentity identity,
        long maximumUnits,
        CancellationToken ct
    ) => inner.ReserveAsync(identity, maximumUnits, ct);

    public Task<OfferingUsageReceipt> SettleAsync(
        OfferingUsageIdentity identity,
        Guid reservationId,
        long actualUnits,
        Guid evidenceId,
        CancellationToken ct
    ) => inner.SettleAsync(identity, reservationId, actualUnits, evidenceId, ct);

    public Task<OfferingUsageReceipt> ReleaseAsync(
        OfferingUsageIdentity identity,
        Guid reservationId,
        Guid nonDispatchEvidenceId,
        CancellationToken ct
    ) => throw new TimeoutException("the outcome of the release is unknown");

    public Task<OfferingUsageReceipt?> ReconcileAsync(
        OfferingUsageIdentity identity,
        Guid? reservationId,
        CancellationToken ct
    ) => inner.ReconcileAsync(identity, reservationId, ct);
}

public sealed class Wc229AutonomousEventTests(Wc229AutonomousDatabase database)
    : IClassFixture<Wc229AutonomousDatabase>
{
    private static readonly AutonomousCeilings Ceilings = new(3, 100, TimeSpan.FromHours(1));

    private static TriggerRecord Obs(string id) => new("OBSERVATION_RESULT", id);

    private static (Guid Tenant, Guid Relationship, AutonomousScope Scope) NewScope()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        return (tenant, relationship, new AutonomousScope(tenant, relationship));
    }

    private PostgresAutonomousEventStore Store() => new(database.App);

    private static async Task ActivateAsync(IAutonomousEventStore store, AutonomousScope scope) =>
        await store.AppendAuthorityAsync(
            scope,
            "ACTIVE",
            "EMPLOYMENT_ACCEPTANCE",
            "acceptance-0001",
            Guid.NewGuid(),
            default
        );

    [Fact]
    // covers AR-07-02, M05-A03-02: one triggering record is reasoned over by exactly one dispatch
    public async Task ARecordIsConsumedByExactlyOneDispatchEvenWhenManyBatchesRaceForIt()
    {
        var (_, _, scope) = NewScope();
        var store = Store();
        await ActivateAsync(store, scope);
        var results = await Task.WhenAll(
            Enumerable
                .Range(0, 8)
                .Select(i =>
                    Task.Run(() =>
                        store.BeginAsync(
                            scope,
                            "sha256:" + new string("0123456789abcdef"[i], 64),
                            [Obs("obs-shared"), Obs($"obs-own-{i:D2}")],
                            null,
                            Ceilings,
                            default
                        )
                    )
                )
        );
        Assert.Single(results, result => result.Outcome == BeginOutcome.Created);
        Assert.Equal(7, results.Count(result => result.Outcome == BeginOutcome.RecordsConsumed));
        Assert.Contains(
            "obs-shared",
            results.First(result => result.Outcome == BeginOutcome.RecordsConsumed).Consumed!
        );
        Assert.Equal(
            2L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.autonomous_trigger_claims WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
    }

    [Fact]
    // covers AR-07-02, P04-A01-03: concurrent dispatchers of one event identity create one dispatch, so one reasoning and one outcome
    public async Task ConcurrentDispatchersOfOneIdentityCreateOneDispatch()
    {
        var (_, _, scope) = NewScope();
        var store = Store();
        await ActivateAsync(store, scope);
        var results = await Task.WhenAll(
            Enumerable
                .Range(0, 6)
                .Select(_ =>
                    Task.Run(() =>
                        store.BeginAsync(
                            scope,
                            TriggerKinds.Identity(scope.RelationshipId, [Obs("obs-0001")]),
                            [Obs("obs-0001")],
                            null,
                            Ceilings,
                            default
                        )
                    )
                )
        );
        Assert.Single(results, result => result.Outcome == BeginOutcome.Created);
        Assert.Equal(5, results.Count(result => result.Outcome == BeginOutcome.Existing));
        Assert.Equal(
            1L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.autonomous_dispatches WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
    }

    [Fact]
    // covers M05-A04-02, P04-A01-02: with no active (revoked) authority nothing is dispatched, so no new reasoning starts
    public async Task NoActiveAuthorityMeansNoDispatchAndNoClaim()
    {
        var (_, _, scope) = NewScope();
        var store = Store();
        var none = await store.BeginAsync(
            scope,
            "sha256:" + new string('1', 64),
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        Assert.Equal(BeginOutcome.NotAuthorised, none.Outcome);
        await ActivateAsync(store, scope);
        await store.AppendAuthorityAsync(
            scope,
            "PAUSED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        var paused = await store.BeginAsync(
            scope,
            "sha256:" + new string('1', 64),
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        Assert.Equal(BeginOutcome.NotAuthorised, paused.Outcome);
        Assert.Equal(
            0L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.autonomous_trigger_claims WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
        Assert.Equal(2, (await store.CurrentAuthorityAsync(scope, default))!.Revision);
    }

    [Fact]
    public async Task LineageStagesContinueOnNewEvidenceUntilTheLineageCeilingAndTheWindowCeilingBoundsTheRelationship()
    {
        var (_, _, scope) = NewScope();
        var store = Store();
        await ActivateAsync(store, scope);
        var stage0 = await store.BeginAsync(
            scope,
            "sha256:" + new string('2', 64),
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        var stage1 = await store.BeginAsync(
            scope,
            "sha256:" + new string('3', 64),
            [Obs("obs-0002")],
            stage0.Dispatch!.DispatchId,
            Ceilings,
            default
        );
        Assert.Equal(1, stage1.Dispatch!.Stage);
        Assert.Equal(stage0.Dispatch.LineageId, stage1.Dispatch.LineageId);
        var stage2 = await store.BeginAsync(
            scope,
            "sha256:" + new string('4', 64),
            [Obs("obs-0003")],
            stage1.Dispatch.DispatchId,
            Ceilings,
            default
        );
        var stage3 = await store.BeginAsync(
            scope,
            "sha256:" + new string('5', 64),
            [Obs("obs-0004")],
            stage2.Dispatch!.DispatchId,
            Ceilings,
            default
        );
        Assert.Equal(3, stage3.Dispatch!.Stage);
        var stage4 = await store.BeginAsync(
            scope,
            "sha256:" + new string('6', 64),
            [Obs("obs-0005")],
            stage3.Dispatch.DispatchId,
            Ceilings,
            default
        );
        Assert.Equal(
            (BeginOutcome.CeilingReached, "LINEAGE_SAFETY_CEILING"),
            (stage4.Outcome, stage4.Code)
        );
        var unknown = await store.BeginAsync(
            scope,
            "sha256:" + new string('7', 64),
            [Obs("obs-0006")],
            Guid.NewGuid(),
            Ceilings,
            default
        );
        Assert.Equal(BeginOutcome.ParentUnknown, unknown.Outcome);
        // The same facts cannot restart a lineage: their records are already consumed.
        var again = await store.BeginAsync(
            scope,
            "sha256:" + new string('8', 64),
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        Assert.Equal(BeginOutcome.RecordsConsumed, again.Outcome);
        var tight = new AutonomousCeilings(3, 4, TimeSpan.FromHours(1));
        var window = await store.BeginAsync(
            scope,
            "sha256:" + new string('9', 64),
            [Obs("obs-0007")],
            null,
            tight,
            default
        );
        Assert.Equal(
            (BeginOutcome.CeilingReached, "RELATIONSHIP_SAFETY_CEILING"),
            (window.Outcome, window.Code)
        );
    }

    [Fact]
    public async Task ARefusedDispatchIsRetriedAsANewAttemptOnTheSameClaimsAndAFinishedOneIsNeverRerun()
    {
        var (_, _, scope) = NewScope();
        var store = Store();
        await ActivateAsync(store, scope);
        var identity = "sha256:" + new string('a', 64);
        var first = await store.BeginAsync(
            scope,
            identity,
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        await store.MarkAsync(
            scope,
            first.Dispatch!.DispatchId,
            [DispatchStates.Claimed],
            DispatchStates.Refused,
            "NO_RESERVATION",
            null,
            default
        );
        await store.AppendAuthorityAsync(
            scope,
            "PAUSED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        await store.AppendAuthorityAsync(
            scope,
            "ACTIVE",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        var retry = await store.BeginAsync(
            scope,
            identity,
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        Assert.Equal(BeginOutcome.Created, retry.Outcome);
        Assert.Equal(2, retry.Dispatch!.Attempt);
        Assert.Equal(3, retry.Dispatch.AuthorityRevision);
        Assert.NotEqual(first.Dispatch.DispatchId, retry.Dispatch.DispatchId);
        await store.MarkAsync(
            scope,
            retry.Dispatch.DispatchId,
            [DispatchStates.Claimed],
            DispatchStates.Completed,
            null,
            null,
            default
        );
        await store.AppendAuthorityAsync(
            scope,
            "PAUSED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        await store.AppendAuthorityAsync(
            scope,
            "ACTIVE",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        var replay = await store.BeginAsync(
            scope,
            identity,
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        Assert.Equal(BeginOutcome.Existing, replay.Outcome);
        Assert.Equal(DispatchStates.Completed, replay.Dispatch!.State);
        Assert.Equal(
            1L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.autonomous_trigger_claims WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
    }

    [Fact]
    public async Task ClaimsAndAuthorityHistoryAreAppendOnly()
    {
        var (_, _, scope) = NewScope();
        var store = Store();
        await ActivateAsync(store, scope);
        await store.BeginAsync(
            scope,
            "sha256:" + new string('b', 64),
            [Obs("obs-0001")],
            null,
            Ceilings,
            default
        );
        await Assert.ThrowsAnyAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"UPDATE business.autonomous_trigger_claims SET record_id = 'obs-9999' WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
        await Assert.ThrowsAnyAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"DELETE FROM business.standing_authority_events WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
    }

    private sealed class Kit
    {
        public Kit(
            IAutonomousEventStore store,
            bool enabled = true,
            AutonomousCeilings? ceilings = null
        )
        {
            Store = store;
            var configuration = Wc225Kit.BothOn();
            Reservations = new BillingReasoningReservations(
                Billing,
                new InMemoryReasoningReservationLedger(new Wc225Clock(Wc225Kit.Now)),
                configuration,
                new Wc225Clock(Wc225Kit.Now),
                mandates: Stored
            );
            var options = new AutonomousEventOptions
            {
                Enabled = enabled,
                MaxLineageStage = ceilings?.MaxLineageStage ?? 3,
                MaxTurnsInWindow = ceilings?.MaxTurnsInWindow ?? 100,
                WindowSeconds = (int)(ceilings?.Window.TotalSeconds ?? 3600),
            };
            Dispatcher = new AutonomousEventDispatcher(
                store,
                Gate,
                Constitution,
                new FakeStandingMandates(Stored),
                Reservations,
                Turns,
                options
            );
        }

        public IAutonomousEventStore Store { get; }
        public Wc225Billing Billing { get; } = new() { Maximum = 3 };
        public Wc225Mandates Stored { get; } = new();
        public IProfessionalReasoningReservations Reservations { get; set; }
        public FakeConstitution Constitution { get; } = new();
        public FakeGate Gate { get; } = new();
        public FakeTurns Turns { get; } = new();
        public AutonomousEventDispatcher Dispatcher { get; }
    }

    private static AutonomousTriggerRequest Request(
        Guid tenant,
        Guid relationship,
        params string[] ids
    ) => new(tenant, relationship, "CUSTOMER_PROFILING", ids.Select(Obs).ToArray());

    [Fact]
    public async Task AnActiveAuthorityStartsATurnFundedByTheStandingDutyEnvelopeAndSettlesItsSpend()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        await ActivateAsync(kit.Store, scope);
        var result = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0001", "obs-0002"),
            default
        );
        Assert.Equal((AutonomousDispatchResult.Completed, null), (result.Status, result.Code));
        var run = Assert.Single(kit.Turns.Runs);
        Assert.Equal(
            OperationalMandateResolver.StandingEventPurpose,
            run.Mandate.OperationalPurpose
        );
        Assert.Contains($"standing-authority:{relationship:D}:1", run.Mandate.ApprovalRefs);
        var (action, parameters) = Assert.Single(kit.Constitution.Calls);
        Assert.Equal("EMPLOYED_EVENT_TURN", action);
        Assert.Contains("READ_PROPOSE_ONLY", parameters);
        var held = kit.Billing.ByExecution[run.DispatchId];
        Assert.Equal("standing_duty_envelope", held.Identity.ComponentId);
        Assert.Equal(OfferingUsageStates.Settled, held.State);
        Assert.Equal(
            DispatchStates.Completed,
            (await kit.Store.GetAsync(scope, run.DispatchId, default))!.State
        );
        var replay = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0002", "obs-0001"),
            default
        );
        Assert.Equal(
            (AutonomousDispatchResult.Existing, DispatchStates.Completed),
            (replay.Status, replay.Code)
        );
        Assert.Single(kit.Turns.Runs);
        var overlap = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0001", "obs-0003"),
            default
        );
        Assert.Equal("TRIGGER_RECORD_ALREADY_CONSUMED", overlap.Code);
    }

    [Fact]
    // covers M05-A04-03: a stopped relationship claims nothing, so no new reasoning starts
    public async Task ASwitchOffMissingCeilingsInvalidTriggersAndAStoppedRelationshipClaimNothing()
    {
        var (tenant, relationship, scope) = NewScope();
        var off = new Kit(Store(), enabled: false);
        await ActivateAsync(off.Store, scope);
        Assert.Equal(
            "AUTONOMOUS_EVENTS_OFF",
            (
                await off.Dispatcher.DispatchAsync(
                    Request(tenant, relationship, "obs-0001"),
                    default
                )
            ).Code
        );
        var kit = new Kit(Store());
        Assert.Equal(
            "TRIGGER_INVALID",
            (await kit.Dispatcher.DispatchAsync(Request(tenant, relationship, "x"), default)).Code
        );
        Assert.Equal(
            "TRIGGER_INVALID",
            (
                await kit.Dispatcher.DispatchAsync(
                    new(
                        tenant,
                        relationship,
                        "CUSTOMER_PROFILING",
                        [new("OWNER_MESSAGE", "msg-0001")]
                    ),
                    default
                )
            ).Code
        );
        kit.Gate.Facts = new(Wc225Kit.TypeA, true, true);
        Assert.Equal(
            "RELATIONSHIP_NOT_ACTIVE",
            (
                await kit.Dispatcher.DispatchAsync(
                    Request(tenant, relationship, "obs-0001"),
                    default
                )
            ).Code
        );
        Assert.Empty(kit.Turns.Runs);
        Assert.Equal(
            0L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.autonomous_trigger_claims WHERE relationship_id = '{relationship}'"
            )
        );
    }

    [Fact]
    public async Task ADeniedAdmissionOrAMissingReservationRefusesWithoutRunningAndAllowsALaterAttempt()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        await ActivateAsync(kit.Store, scope);
        kit.Constitution.Deny = true;
        Assert.Equal(
            "CONSTITUTIONAL_NOT_ADMITTED",
            (
                await kit.Dispatcher.DispatchAsync(
                    Request(tenant, relationship, "obs-0001"),
                    default
                )
            ).Code
        );
        kit.Constitution.Deny = false;
        kit.Billing.Maximum = 0;
        Assert.Equal(
            "NO_RESERVATION",
            (
                await kit.Dispatcher.DispatchAsync(
                    Request(tenant, relationship, "obs-0001"),
                    default
                )
            ).Code
        );
        Assert.Empty(kit.Turns.Runs);
        kit.Billing.Maximum = 3;
        var later = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0001"),
            default
        );
        Assert.Equal(AutonomousDispatchResult.Completed, later.Status);
        Assert.Equal(
            3,
            (await kit.Store.GetAsync(scope, later.DispatchId!.Value, default))!.Attempt
        );
    }

    [Fact]
    // covers R07-02, M05-A01-03: a no-action conclusion is durably recorded and takes no action
    public async Task ATurnThatConcludesNoActionRequiredIsRecordedAndItsUnusedAllowanceIsReleased()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        await ActivateAsync(kit.Store, scope);
        kit.Turns.Conclusion = AutonomousTurnOutcome.NoActionRequired;
        kit.Turns.Spend = null;
        var result = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0001"),
            default
        );
        Assert.Equal(AutonomousDispatchResult.NoAction, result.Status);
        Assert.Equal(
            OfferingUsageStates.Released,
            kit.Billing.ByExecution[result.DispatchId!.Value].State
        );
    }

    [Fact]
    public async Task RevocationStopsAnInFlightTurnReleasesOnlyUnusedCapacityAndBlocksFurtherEffects()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        await ActivateAsync(kit.Store, scope);
        kit.Turns.Hold = new TaskCompletionSource();
        var running = Task.Run(() =>
            kit.Dispatcher.DispatchAsync(Request(tenant, relationship, "obs-0001"), default)
        );
        await kit.Turns.Started.Task;
        var dispatchId = kit.Turns.Runs[0].DispatchId;
        Assert.True(await kit.Dispatcher.MayContinueAsync(scope, dispatchId, default));
        await kit.Dispatcher.ChangeAuthorityAsync(
            scope,
            "REVOKED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        Assert.False(await kit.Dispatcher.MayContinueAsync(scope, dispatchId, default));
        Assert.Contains(dispatchId, kit.Turns.Cancelled);
        Assert.Equal(
            DispatchStates.Revoked,
            (await kit.Store.GetAsync(scope, dispatchId, default))!.State
        );
        Assert.Equal(OfferingUsageStates.Released, kit.Billing.ByExecution[dispatchId].State);
        kit.Turns.Hold.SetResult();
        var finished = await running;
        Assert.Equal("STANDING_AUTHORITY_REVOKED", finished.Code);
        Assert.Equal(
            DispatchStates.Revoked,
            (await kit.Store.GetAsync(scope, dispatchId, default))!.State
        );
        var after = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0002"),
            default
        );
        Assert.Equal("STANDING_AUTHORITY_NOT_ACTIVE", after.Code);
    }

    [Fact]
    public async Task RevocationDoesNotReleaseExposureItCannotConfirmAsUnused()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        var billing = new Wc225Billing { Maximum = 3 };
        var configuration = Wc225Kit.BothOn();
        var stored = new Wc225Mandates();
        var reservations = new BillingReasoningReservations(
            new UncertainRelease(billing),
            new InMemoryReasoningReservationLedger(new Wc225Clock(Wc225Kit.Now)),
            configuration,
            new Wc225Clock(Wc225Kit.Now),
            mandates: stored
        );
        var turns = new FakeTurns { Hold = new TaskCompletionSource(), Spend = null };
        var dispatcher = new AutonomousEventDispatcher(
            kit.Store,
            new FakeGate(),
            new FakeConstitution(),
            new FakeStandingMandates(stored),
            reservations,
            turns,
            new AutonomousEventOptions
            {
                Enabled = true,
                MaxLineageStage = 3,
                MaxTurnsInWindow = 100,
                WindowSeconds = 3600,
            }
        );
        await ActivateAsync(kit.Store, scope);
        var running = Task.Run(() =>
            dispatcher.DispatchAsync(Request(tenant, relationship, "obs-0001"), default)
        );
        await turns.Started.Task;
        var dispatchId = turns.Runs[0].DispatchId;
        await dispatcher.ChangeAuthorityAsync(
            scope,
            "PAUSED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        Assert.Equal(OfferingUsageStates.Reserved, billing.ByExecution[dispatchId].State);
        turns.Hold.SetResult();
        await running;
        Assert.Equal(OfferingUsageStates.Reserved, billing.ByExecution[dispatchId].State);
    }

    [Fact]
    public async Task TheEffectGateDecidesFromBusinessPlatformRecordsEvenWhenNoCancellationNoticeArrived()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        await ActivateAsync(kit.Store, scope);
        var gate = new StandingEffectGate(kit.Store);
        Assert.Equal(
            StandingEffect.Unknown,
            await gate.EvaluateAsync(scope, Guid.NewGuid(), default)
        );
        kit.Turns.Hold = new TaskCompletionSource();
        var running = Task.Run(() =>
            kit.Dispatcher.DispatchAsync(Request(tenant, relationship, "obs-0001"), default)
        );
        await kit.Turns.Started.Task;
        var dispatchId = kit.Turns.Runs[0].DispatchId;
        Assert.Equal(StandingEffect.Allowed, await gate.EvaluateAsync(scope, dispatchId, default));

        // The authority is paused directly in the record: no runtime notice, no dispatcher involvement.
        await kit.Store.AppendAuthorityAsync(
            scope,
            "PAUSED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        Assert.Empty(kit.Turns.Cancelled);
        Assert.Equal(StandingEffect.Revoked, await gate.EvaluateAsync(scope, dispatchId, default));
        Assert.Equal(
            DispatchStates.Revoked,
            (await kit.Store.GetAsync(scope, dispatchId, default))!.State
        );
        // Resuming does not revive a revoked dispatch: its earlier outputs stay pending re-evaluation.
        await kit.Store.AppendAuthorityAsync(
            scope,
            "ACTIVE",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        Assert.Equal(StandingEffect.Revoked, await gate.EvaluateAsync(scope, dispatchId, default));
        kit.Turns.Hold.SetResult();
        await running;
    }

    [Fact]
    // covers M05-A04-04, P04-A01-02: once revocation is recorded no further registration (delivery of new work) is allowed
    public async Task ARevocationRacingManyRegistrationsLeavesNoneAllowedAfterItIsRecorded()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        await ActivateAsync(kit.Store, scope);
        var gate = new StandingEffectGate(kit.Store);
        kit.Turns.Hold = new TaskCompletionSource();
        var running = Task.Run(() =>
            kit.Dispatcher.DispatchAsync(Request(tenant, relationship, "obs-0001"), default)
        );
        await kit.Turns.Started.Task;
        var dispatchId = kit.Turns.Runs[0].DispatchId;

        var revoked = new TaskCompletionSource();
        var registrations = Enumerable
            .Range(0, 40)
            .Select(_ =>
                Task.Run(async () =>
                {
                    var recordedBefore = revoked.Task.IsCompleted;
                    var effect = await gate.EvaluateAsync(scope, dispatchId, default);
                    return (recordedBefore, effect);
                })
            )
            .ToArray();
        await kit.Dispatcher.ChangeAuthorityAsync(
            scope,
            "REVOKED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        revoked.SetResult();
        var results = await Task.WhenAll(registrations);
        Assert.DoesNotContain(
            results,
            result => result.recordedBefore && result.effect == StandingEffect.Allowed
        );
        Assert.Equal(StandingEffect.Revoked, await gate.EvaluateAsync(scope, dispatchId, default));
        kit.Turns.Hold.SetResult();
        await running;
    }

    [Fact]
    public async Task ADispatchThatEndedUnderValidAuthorityStaysApprovableAndRegistersNothingMore()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        await ActivateAsync(kit.Store, scope);
        var done = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0001"),
            default
        );
        await kit.Store.AppendAuthorityAsync(
            scope,
            "REVOKED",
            "OWNER_SETTING",
            null,
            Guid.NewGuid(),
            default
        );
        Assert.Equal(
            StandingEffect.NotInFlight,
            await new StandingEffectGate(kit.Store).EvaluateAsync(
                scope,
                done.DispatchId!.Value,
                default
            )
        );
    }

    [Fact]
    public async Task DelegationIsGrantedOnlyByAnExplicitChoiceAndTheCustomerControlsItAfterwards()
    {
        var (tenant, relationship, scope) = NewScope();
        var kit = new Kit(Store());
        var delegation = new DelegatedAutonomyService(kit.Store, kit.Dispatcher);
        var owner = Guid.NewGuid();

        var none = await delegation.StatusAsync(scope, default);
        Assert.Equal((DelegatedAutonomyService.NotGranted, 0), (none.State, none.Revision));
        Assert.Equal(["GRANT"], none.Allowed);
        var refused = await kit.Dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0001"),
            default
        );
        Assert.Equal("STANDING_AUTHORITY_NOT_ACTIVE", refused.Code);

        var captured = await delegation.CaptureAtAcceptanceAsync(
            scope,
            owner,
            "contract-acceptance:a1",
            default
        );
        var again = await delegation.CaptureAtAcceptanceAsync(
            scope,
            owner,
            "contract-acceptance:a1",
            default
        );
        Assert.Equal(
            ("ACTIVE", 1, "EMPLOYMENT_ACCEPTANCE"),
            (captured.State, captured.Revision, captured.CapturedVia)
        );
        Assert.Equal(1, again.Revision);

        Assert.Equal(
            "PAUSED",
            (await delegation.ChangeAsync(scope, owner, "PAUSE", default)).State
        );
        Assert.Equal(
            "STANDING_AUTHORITY_NOT_ACTIVE",
            (
                await kit.Dispatcher.DispatchAsync(
                    Request(tenant, relationship, "obs-0001"),
                    default
                )
            ).Code
        );
        Assert.Equal(
            "ACTIVE",
            (await delegation.ChangeAsync(scope, owner, "RESUME", default)).State
        );
        Assert.Equal(
            AutonomousDispatchResult.Completed,
            (
                await kit.Dispatcher.DispatchAsync(
                    Request(tenant, relationship, "obs-0001"),
                    default
                )
            ).Status
        );
        var revoked = await delegation.ChangeAsync(scope, owner, "REVOKE", default);
        Assert.Equal(
            ("REVOKED", 4, "OWNER_SETTING"),
            (revoked.State, revoked.Revision, revoked.CapturedVia)
        );
        foreach (var invalid in new[] { "PAUSE", "RESUME", "REVOKE" })
            await Assert.ThrowsAsync<DelegationConflictException>(() =>
                delegation.ChangeAsync(scope, owner, invalid, default)
            );
        Assert.Equal(
            "ACTIVE",
            (await delegation.ChangeAsync(scope, owner, "GRANT", default)).State
        );
    }

    private sealed class CountingNotice : IAutonomousOwnerNotice
    {
        public List<string> Codes { get; } = [];

        public Task SafetyCeilingReachedAsync(
            AutonomousScope scope,
            string code,
            CancellationToken ct
        )
        {
            Codes.Add(code);
            return Task.CompletedTask;
        }
    }

    [Fact]
    public async Task ReachingASafetyCeilingTellsTheOwnerAndOtherRefusalsDoNot()
    {
        var (tenant, relationship, scope) = NewScope();
        var store = Store();
        await ActivateAsync(store, scope);
        var notice = new CountingNotice();
        var kit = new Kit(store, ceilings: new AutonomousCeilings(3, 1, TimeSpan.FromHours(1)));
        var dispatcher = new AutonomousEventDispatcher(
            store,
            kit.Gate,
            kit.Constitution,
            new FakeStandingMandates(kit.Stored),
            kit.Reservations,
            kit.Turns,
            new AutonomousEventOptions
            {
                Enabled = true,
                MaxLineageStage = 3,
                MaxTurnsInWindow = 1,
                WindowSeconds = 3600,
            },
            notice
        );
        Assert.Equal(
            AutonomousDispatchResult.Completed,
            (
                await dispatcher.DispatchAsync(Request(tenant, relationship, "obs-0001"), default)
            ).Status
        );
        Assert.Empty(notice.Codes);
        var stopped = await dispatcher.DispatchAsync(
            Request(tenant, relationship, "obs-0002"),
            default
        );
        Assert.Equal("RELATIONSHIP_SAFETY_CEILING", stopped.Code);
        Assert.Equal(["RELATIONSHIP_SAFETY_CEILING"], notice.Codes);
    }

    [Fact]
    public void StandingAuthorityCarriesOnlyReadingAndProposingActions()
    {
        Assert.Equal(
            ["PRESENT_STRATEGY_PROPOSAL", "RESEARCH_PUBLIC_SOURCE"],
            OperationalMandateResolver.StandingActions([
                "USE_TOOL",
                "PRESENT_STRATEGY_PROPOSAL",
                "PUBLISH_POST",
                "RESEARCH_PUBLIC_SOURCE",
                "SPEND_BUDGET",
            ])
        );
        Assert.Empty(OperationalMandateResolver.StandingActions(["USE_TOOL", "PUBLISH_POST"]));
    }

    [Fact]
    public void TheTriggerIdentityEqualsTheSharedCrossCoreFixture()
    {
        using var document = JsonDocument.Parse(
            File.ReadAllText(RepositoryPaths.Resolve("tests/fixtures/wc229/trigger-identity.json"))
        );
        var root = document.RootElement;
        var records = root.GetProperty("records")
            .EnumerateArray()
            .Select(item => new TriggerRecord(
                item.GetProperty("kind").GetString()!,
                item.GetProperty("ref").GetString()!
            ))
            .ToArray();
        Assert.Equal(
            root.GetProperty("identity").GetString(),
            TriggerKinds.Identity(
                Guid.Parse(root.GetProperty("relationshipId").GetString()!),
                records
            )
        );
    }
}

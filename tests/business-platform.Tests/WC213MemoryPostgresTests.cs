// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R029, WC213-R030, WC213-R034, WC213-R035, WC213-R036, WC213-R044, WC213-R045
// Constitutional basis: C-023, C-059, C-062, C-063, FD-21, FD-22, ADR-068

using System.Text.Json;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>One PostgreSQL with the real WC-213 migrations, replayed once to prove they are idempotent, and the application role the services really use.</summary>
public sealed class WC213MemoryDatabase : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-05-retention-and-erasure.sql",
        // the ledger erasure now also removes the WC-231 payload, identity and chain rows, so those tables must exist as they do in every real database
        "infrastructure/postgres/init/99zzzzzzzz-wc231-01-lesson-payload-erasure-and-consent-events.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc231-02-lesson-payload-store-erasure-and-consent-gate.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc231-03-match-identity-and-reconciliation-chain.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("memory")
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

    /// <summary>Runs as the owner of the container (a superuser), the way an operator or a migration would.</summary>
    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    /// <summary>Runs as the application role with row security set for one tenant and, optionally, one relationship.</summary>
    public async Task<object?> AsAppAsync(
        Guid tenant,
        Guid? relationship,
        string sql,
        params (string Name, object Value)[] parameters
    )
    {
        await using var connection = new NpgsqlConnection(App);
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var scope = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @t, true), set_config('app.current_relationship_id', @r, true)",
                connection,
                transaction
            )
        )
        {
            scope.Parameters.AddWithValue("t", tenant.ToString("D"));
            scope.Parameters.AddWithValue("r", relationship?.ToString("D") ?? string.Empty);
            await scope.ExecuteNonQueryAsync();
        }
        await using var command = new NpgsqlCommand(sql, connection, transaction);
        foreach (var (name, value) in parameters)
            command.Parameters.AddWithValue(name, value);
        var result = await command.ExecuteScalarAsync();
        await transaction.CommitAsync();
        return result;
    }
}

public sealed class WC213MemoryPostgresTests(WC213MemoryDatabase database)
    : IClassFixture<WC213MemoryDatabase>
{
    private static readonly DateTimeOffset Day0 = new(2026, 12, 1, 9, 0, 0, TimeSpan.Zero);

    private readonly FixedClock _clock = new(Day0);

    private ContextFactWriter Writer() => new(new PostgresContextFactStore(database.App), _clock);

    private PostgresMemoryRetention Retention() => new(database.App, _clock);

    private ImprovementLedgerService Ledger() =>
        new(
            new PostgresLedgerStore(database.App),
            new OperationGoalBaselineSource(new InMemoryAgentOperationStore()),
            new Wc213RecordingDenials(),
            _clock
        );

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    private static long Count(object? value) => Convert.ToInt64(value);

    [Fact]
    public async Task SaidAndObservedAreStoredSideBySide_AndAnotherRelationshipOrTenantSeesNothing()
    {
        var scenario = Wc213Fixtures.Scenario(1, 1);
        var key = scenario.GetProperty("rq").GetProperty("question").GetString()!;
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var scope = new ContextScope(tenant, relationship);
        var store = new PostgresContextFactStore(database.App);

        Assert.True(
            await Writer()
                .RecordAsync(
                    ContextWriter.OwnerChat,
                    scope,
                    key,
                    ContextProvenance.Said,
                    Json("weekly"),
                    "chat:turn_1"
                )
        );
        Assert.True(
            await Writer()
                .RecordAsync(
                    ContextWriter.Platform,
                    scope,
                    key,
                    ContextProvenance.Observed,
                    Json(3),
                    "observation:obs_4c1e"
                )
        );
        Assert.False(
            await Writer()
                .RecordAsync(
                    ContextWriter.OwnerChat,
                    scope,
                    key,
                    ContextProvenance.Said,
                    Json("weekly"),
                    "chat:turn_1"
                )
        );

        var facts = await store.ListAsync(tenant, relationship, Day0, default);
        Assert.Equal(["OBSERVED", "SAID"], facts.Select(fact => fact.Provenance).Order().ToArray());
        Assert.Equal(3, facts.Single(fact => fact.Provenance == "OBSERVED").Value.GetInt32());
        Assert.Empty(await store.ListAsync(tenant, Guid.NewGuid(), Day0, default));
        Assert.Empty(await store.ListAsync(Guid.NewGuid(), relationship, Day0, default));
        const string count = "SELECT count(*) FROM business.context_facts";
        Assert.Equal(2, Count(await database.AsAppAsync(tenant, relationship, count)));
        Assert.Equal(0, Count(await database.AsAppAsync(tenant, null, count)));
        Assert.Equal(0, Count(await database.AsAppAsync(tenant, Guid.NewGuid(), count)));
        Assert.Equal(0, Count(await database.AsAppAsync(Guid.NewGuid(), relationship, count)));
    }

    [Fact]
    public async Task NoAgentWriterExistsInTheDatabase_AndTheApplicationRoleCannotChangeOrRemoveARow()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        await Writer()
            .RecordAsync(
                ContextWriter.Platform,
                new ContextScope(tenant, relationship),
                "city",
                ContextProvenance.Observed,
                Json("Pune"),
                "ev_1"
            );
        const string insert =
            "INSERT INTO business.context_facts (tenant_id, relationship_id, key, provenance, written_by, value_json, evidence_ref) "
            + "VALUES (@t, @r, 'city', @p, @w, '\"Pune\"', 'ev_2')";
        (string, object) T(Guid value) => ("t", value);

        foreach (
            var (provenance, writer) in new[]
            {
                ("OBSERVED", "AGENT"),
                ("OBSERVED", "OWNER_CHAT"),
                ("SAID", "AGENT"),
            }
        )
            await Assert.ThrowsAsync<PostgresException>(() =>
                database.AsAppAsync(
                    tenant,
                    relationship,
                    insert,
                    T(tenant),
                    ("r", relationship),
                    ("p", provenance),
                    ("w", writer)
                )
            );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                tenant,
                relationship,
                "UPDATE business.context_facts SET key = 'other'"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(tenant, relationship, "DELETE FROM business.context_facts")
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"UPDATE business.context_facts SET key = 'other' WHERE tenant_id = '{tenant}'"
            )
        );
        Assert.Equal(
            1,
            Count(
                await database.AsAppAsync(
                    tenant,
                    relationship,
                    "SELECT count(*) FROM business.context_facts"
                )
            )
        );
    }

    [Fact]
    public async Task AnotherRelationshipsLedgerRowsCannotBeReadOrChanged_AndNoRowIsEverRewritten()
    {
        var tenant = Guid.NewGuid();
        var own = new LedgerScope(tenant, Guid.NewGuid());
        var other = new LedgerScope(tenant, Guid.NewGuid());
        var request = Wc213Fixtures.Scenario(2, 5).GetProperty("rq");
        var skill = request.GetProperty("skill").GetString()!;
        var prediction = new PredictionInput(
            skill,
            "1.0.0",
            "ledger.prediction",
            "inv_1",
            request.GetProperty("metric").GetString()!,
            7,
            12,
            "enquiries",
            "low",
            28,
            ["last campaign"]
        );
        await Ledger().RecordPredictionAsync(own, prediction, "p1", default);
        await Ledger()
            .RecordPredictionAsync(other, prediction with { Low = 1, High = 2 }, "p1", default);
        _clock.Now = Day0.AddDays(3);
        var outcome = await Ledger()
            .RecordResultAsync(
                own,
                new ResultInput(
                    "event_1",
                    1,
                    prediction.Metric,
                    14,
                    "enquiries",
                    Day0.AddDays(2),
                    "insights_read",
                    "work_1",
                    "evidence_1",
                    ResultDerivations.Independent
                ),
                default
            );

        var store = new PostgresLedgerStore(database.App);
        var seen = Assert.Single(await store.PredictionsAsync(own, default));
        Assert.Equal((7m, 12m), (seen.Low, seen.High));
        Assert.Equal(1m, Assert.Single(await store.PredictionsAsync(other, default)).Low);
        Assert.Empty(await store.ResultsAsync(other, default));
        Assert.False(outcome.Reconciliation!.InRange);
        Assert.Equal(2m, Assert.Single(await store.ReconciliationsAsync(own, default)).ErrorSize);
        const string results = "SELECT count(*) FROM business.ledger_results";
        Assert.Equal(1, Count(await database.AsAppAsync(tenant, own.RelationshipId, results)));
        Assert.Equal(0, Count(await database.AsAppAsync(tenant, other.RelationshipId, results)));
        Assert.Equal(0, Count(await database.AsAppAsync(tenant, null, results)));
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                tenant,
                own.RelationshipId,
                "UPDATE business.ledger_results SET value = 1"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"UPDATE business.ledger_results SET value = 1 WHERE tenant_id = '{tenant}'"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"DELETE FROM business.ledger_predictions WHERE tenant_id = '{tenant}'"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                tenant,
                other.RelationshipId,
                "INSERT INTO business.ledger_results (result_id, tenant_id, relationship_id, event_id, sequence, metric, value, unit, measured_at, source, work_item_id, evidence_id, derivation) "
                    + $"VALUES ('rs_agentstated1', '{tenant}', '{own.RelationshipId}', 'e', 1, 'm_x', 1, 'u', now(), 's', 'w', 'e', 'INDEPENDENT')"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                tenant,
                own.RelationshipId,
                "INSERT INTO business.ledger_results (result_id, tenant_id, relationship_id, event_id, sequence, metric, value, unit, measured_at, source, work_item_id, evidence_id, derivation) "
                    + $"VALUES ('rs_agentstated2', '{tenant}', '{own.RelationshipId}', 'e', 1, 'm_x', 1, 'u', now(), 's', 'w', 'e', 'AGENT_STATED')"
            )
        );
    }

    [Fact]
    public async Task AnErasureRemovesContextAndLedgerRowsOfTheRelationshipOnlyAndAppendsDeletionRecords()
    {
        var tenant = Guid.NewGuid();
        var erased = new LedgerScope(tenant, Guid.NewGuid());
        var kept = new LedgerScope(tenant, Guid.NewGuid());
        var request = Wc213Fixtures.Scenario(2, 5).GetProperty("rq");
        var metric = request.GetProperty("metric").GetString()!;
        foreach (var scope in new[] { erased, kept })
        {
            _clock.Now = Day0;
            await Ledger()
                .RecordPredictionAsync(
                    scope,
                    new PredictionInput(
                        "11",
                        null,
                        null,
                        null,
                        metric,
                        7,
                        12,
                        "enquiries",
                        "low",
                        28,
                        ["last campaign"]
                    ),
                    "p1",
                    default
                );
            _clock.Now = Day0.AddDays(3);
            var outcome = await Ledger()
                .RecordResultAsync(
                    scope,
                    new ResultInput(
                        "event_1",
                        1,
                        metric,
                        14,
                        "enquiries",
                        Day0.AddDays(2),
                        "insights_read",
                        "work_1",
                        "evidence_1",
                        ResultDerivations.Independent
                    ),
                    default
                );
            await Ledger()
                .RecordLessonAsync(
                    scope,
                    new LessonInput(
                        "11",
                        "Keep the pairing",
                        null,
                        null,
                        outcome.Reconciliation!.ReconciliationId
                    ),
                    "l1",
                    default
                );
            await Writer()
                .RecordAsync(
                    ContextWriter.OwnerChat,
                    new ContextScope(scope.TenantId, scope.RelationshipId),
                    "city",
                    ContextProvenance.Said,
                    Json("Pune"),
                    "chat:turn_1"
                );
        }

        var removed = await Retention()
            .EraseRelationshipAsync(tenant, erased.RelationshipId, "owner_request", default);

        Assert.Equal(5, removed);
        var store = new PostgresLedgerStore(database.App);
        Assert.Empty(await store.PredictionsAsync(erased, default));
        Assert.Empty(await store.ResultsAsync(erased, default));
        Assert.Empty(await store.ReconciliationsAsync(erased, default));
        Assert.Empty(await store.LessonsAsync(erased, default));
        Assert.Empty(
            await new PostgresContextFactStore(database.App).ListAsync(
                tenant,
                erased.RelationshipId,
                _clock.Now,
                default
            )
        );
        Assert.Single(await store.PredictionsAsync(kept, default));
        Assert.Single(await store.LessonsAsync(kept, default));
        Assert.Single(
            await new PostgresContextFactStore(database.App).ListAsync(
                tenant,
                kept.RelationshipId,
                _clock.Now,
                default
            )
        );
        var records = await Retention()
            .DeletionRecordsAsync(tenant, erased.RelationshipId, default);
        Assert.All(
            records,
            record =>
                Assert.Equal(("ERASURE", "owner_request"), (record.Reason, record.RequestedBy))
        );
        Assert.Equal(
            1,
            records.Single(record => record.SourceTable == "ledger_predictions").RowsRemoved
        );
        Assert.Equal(
            1,
            records.Single(record => record.SourceTable == "context_facts").RowsRemoved
        );
        Assert.Empty(await Retention().DeletionRecordsAsync(tenant, kept.RelationshipId, default));
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"UPDATE business.memory_deletion_records SET rows_removed = 0 WHERE tenant_id = '{tenant}'"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"DELETE FROM business.memory_deletion_records WHERE tenant_id = '{tenant}'"
            )
        );
        // A caller set for one tenant cannot erase another tenant's relationship.
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Guid.NewGuid(),
                null,
                "SELECT business.wc213_erase_relationship(@t, @r, 'x')",
                ("t", tenant),
                ("r", kept.RelationshipId)
            )
        );
        Assert.Single(await store.PredictionsAsync(kept, default));
    }

    [Fact]
    public async Task PurgeByGoogleDerivedTagRemovesTaggedRowsAndWritesADeletionRecord()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var scope = new ContextScope(tenant, relationship);
        _clock.Now = Day0;
        await Writer()
            .RecordAsync(
                ContextWriter.Platform,
                scope,
                "place_rating",
                ContextProvenance.Observed,
                Json(4.6),
                "obs_g1",
                googleDerived: true,
                retentionDays: 30
            );
        await Writer()
            .RecordAsync(
                ContextWriter.Platform,
                scope,
                "posts_last_90d",
                ContextProvenance.Observed,
                Json(3),
                "obs_o1"
            );
        var observations = new PostgresObservationStore(database.App, _clock);
        await observations.StoreAsync(
            tenant,
            relationship,
            "obs_ab12cd",
            "google.place_public",
            new string('a', 64),
            "customer_profiling",
            "OWN_PRESENCE",
            "ok",
            0m,
            24,
            [
                new ObservationFact("place_rating", Json(4.6), "places:p#rating", true, 30),
                new ObservationFact("review_count", Json(12), "site:reviews", false, 90),
            ],
            default
        );

        var removed = await Retention().PurgeGoogleDerivedAsync(null, default);

        Assert.True(removed >= 2);
        var facts = await new PostgresContextFactStore(database.App).ListAsync(
            tenant,
            relationship,
            Day0,
            default
        );
        Assert.Equal("posts_last_90d", Assert.Single(facts).Key);
        Assert.Equal(
            0,
            Count(
                await database.ExecuteAsync(
                    $"SELECT count(*) FROM business.observation_facts WHERE tenant_id = '{tenant}' AND google_derived"
                )
            )
        );
        Assert.Equal(
            1,
            Count(
                await database.ExecuteAsync(
                    $"SELECT count(*) FROM business.observation_facts WHERE tenant_id = '{tenant}' AND NOT google_derived"
                )
            )
        );
        var records = await Retention().DeletionRecordsAsync(tenant, relationship, default);
        Assert.Equal(
            ["context_facts", "observation_facts"],
            records.Select(record => record.SourceTable).Order().ToArray()
        );
        Assert.All(
            records,
            record => Assert.Equal(("GOOGLE_DERIVED_PURGE", 1), (record.Reason, record.RowsRemoved))
        );
    }

    [Fact]
    public async Task TheRetentionJobRemovesGoogleDerivedRowsOlderThanThirtyDays_AndDerivedNumbersKeepTheirDateAndSource()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var scope = new ContextScope(tenant, relationship);
        var ledgerScope = new LedgerScope(tenant, relationship);
        _clock.Now = Day0;
        await Writer()
            .RecordAsync(
                ContextWriter.Platform,
                scope,
                "place_rating",
                ContextProvenance.Observed,
                Json(4.6),
                "obs_old",
                googleDerived: true,
                retentionDays: 30
            );
        await Ledger()
            .RecordResultAsync(
                ledgerScope,
                new ResultInput(
                    "event_1",
                    1,
                    "review_count",
                    12,
                    "reviews",
                    Day0,
                    "places_read",
                    "work_1",
                    "evidence_1",
                    ResultDerivations.Independent
                ),
                default
            );
        _clock.Now = Day0.AddDays(10);
        await Writer()
            .RecordAsync(
                ContextWriter.Platform,
                scope,
                "place_rating",
                ContextProvenance.Observed,
                Json(4.7),
                "obs_new",
                googleDerived: true,
                retentionDays: 30
            );

        _clock.Now = Day0.AddDays(29);
        await Retention().RunRetentionAsync(default);
        Assert.Equal(
            2,
            (
                await new PostgresContextFactStore(database.App).ListAsync(
                    tenant,
                    relationship,
                    _clock.Now,
                    default
                )
            ).Count
        );

        _clock.Now = Day0.AddDays(31);
        var removed = await Retention().RunRetentionAsync(default);

        Assert.True(removed >= 1);
        var facts = await new PostgresContextFactStore(database.App).ListAsync(
            tenant,
            relationship,
            _clock.Now,
            default
        );
        Assert.Equal(4.7, Assert.Single(facts).Value.GetDouble());
        var derived = Assert.Single(
            await new PostgresLedgerStore(database.App).ResultsAsync(ledgerScope, default)
        );
        Assert.Equal(
            ("review_count", "places_read", Day0),
            (derived.Metric, derived.Source, derived.MeasuredAt)
        );
        Assert.Equal(
            1,
            Assert
                .Single(await Retention().DeletionRecordsAsync(tenant, relationship, default))
                .RowsRemoved
        );
    }
}

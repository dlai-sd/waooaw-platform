// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.2, §9
// Constitutional basis: C-049, C-059, C-063

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.QualityThresholds;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.QualityThresholds;

/// <summary>One PostgreSQL with the real WC-225 migration, replayed once to prove it is idempotent, and the application role the service uses.</summary>
public sealed class Wc225ThresholdDatabase : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc225-01-quality-thresholds.sql";

    private const string StepUpMigration =
        "infrastructure/postgres/init/99zzzzzzzz-wc225-03-threshold-stepup-record.sql";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("thresholds")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app; GRANT bp_owner TO test_owner;"
        );
        var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration));
        await ExecuteAsync(sql);
        await ExecuteAsync(sql);
        var stepUpSql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(StepUpMigration));
        await ExecuteAsync(stepUpSql);
        await ExecuteAsync(stepUpSql);
        App = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    public async Task<object?> ExecuteAsync(string sql, bool asApp = false)
    {
        await using var connection = new NpgsqlConnection(
            asApp ? App : _postgres.GetConnectionString()
        );
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }
}

public sealed class QualityThresholdPostgresTests(Wc225ThresholdDatabase database)
    : IClassFixture<Wc225ThresholdDatabase>
{
    private static readonly DateTimeOffset At = ThresholdRig.Now;

    private static ThresholdChange Set(
        string key,
        decimal value,
        string type = "*",
        string language = "*",
        Guid? request = null
    ) =>
        new(
            request ?? Guid.NewGuid(),
            type,
            key,
            language,
            ThresholdActions.Set,
            value,
            "the Founder tuned it",
            "founder-1",
            false,
            false,
            At
        );

    [Fact]
    public async Task wc225_qt_30_a_change_writes_the_override_one_event_and_a_replay_writes_nothing()
    {
        var store = new PostgresQualityThresholdStore(database.App);
        var request = Guid.NewGuid();

        var first = await store.ApplyAsync(
            Set("ask_unobservable_share", 85, request: request),
            default
        );
        var replay = await store.ApplyAsync(
            Set("ask_unobservable_share", 85, request: request),
            default
        );
        var conflict = await store.ApplyAsync(
            Set("ask_unobservable_share", 70, request: request),
            default
        );

        Assert.Equal(ThresholdApplyOutcome.Applied, first.Outcome);
        Assert.Null(first.Event.OldValue);
        Assert.Equal(ThresholdApplyOutcome.Replayed, replay.Outcome);
        Assert.Equal(ThresholdApplyOutcome.Conflict, conflict.Outcome);
        Assert.Equal(first.Event.RowHash, replay.Event.RowHash);
        Assert.Equal(
            1L,
            await database.ExecuteAsync(
                "SELECT count(*) FROM business.quality_threshold_events WHERE threshold_key = 'ask_unobservable_share'",
                asApp: true
            )
        );
        var overrides = await store.ListOverridesAsync(default);
        Assert.Equal(85m, overrides.Single(o => o.ThresholdKey == "ask_unobservable_share").Value);
    }

    [Fact]
    public async Task wc225_qt_31_the_chain_extends_without_a_fork_when_writers_race_and_a_clear_removes_the_override()
    {
        var store = new PostgresQualityThresholdStore(database.App);
        var keys = new[]
        {
            "recall_after_gap_share",
            "provider_parity_gap",
            "guard_paraphrase_recall",
            "rubric_scenario_floor",
        };
        var changes = Enumerable
            .Range(0, 12)
            .Select(i =>
                Set(
                    keys[i % keys.Length],
                    keys[i % keys.Length] switch
                    {
                        "recall_after_gap_share" => 85 + i,
                        "provider_parity_gap" => 0.2m + (i % 3) * 0.05m,
                        "guard_paraphrase_recall" => 91 + i,
                        _ => 3,
                    },
                    type: $"racer_{i}"
                )
            );
        await Task.WhenAll(changes.Select(change => store.ApplyAsync(change, default)));

        var events = await store.ListEventsAsync(default);
        Assert.True(ThresholdChain.Verify(events));
        Assert.Equal(events.Count, events.Select(e => e.SetVersion).Distinct().Count());
        Assert.Equal(events.Count, events.Select(e => e.PrevHash).Distinct().Count());

        var cleared = await store.ApplyAsync(
            new ThresholdChange(
                Guid.NewGuid(),
                "racer_0",
                "recall_after_gap_share",
                "*",
                ThresholdActions.Clear,
                null,
                "back to the start",
                "founder-1",
                false,
                false,
                At
            ),
            default
        );
        Assert.Equal(85m, cleared.Event.OldValue);
        Assert.DoesNotContain(
            await store.ListOverridesAsync(default),
            o => o.ProfessionalTypeId == "racer_0"
        );
        Assert.True(ThresholdChain.Verify(await store.ListEventsAsync(default)));
    }

    [Fact]
    public async Task wc225_qt_32_events_and_snapshots_are_append_only_even_for_the_owner_and_the_application_cannot_edit_them()
    {
        var store = new PostgresQualityThresholdStore(database.App);
        var applied = await store.ApplyAsync(Set("gain_over_plain_prompt", 0.6m), default);
        await store.RecordSnapshotAsync(
            new ThresholdSnapshotRecord(
                Guid.NewGuid(),
                applied.Event.SetVersion,
                applied.Event.RowHash,
                new string('a', 64),
                "all",
                "founder-1",
                At
            ),
            default
        );

        foreach (
            var sql in new[]
            {
                "UPDATE business.quality_threshold_events SET reason = 'changed'",
                "DELETE FROM business.quality_threshold_events",
                "UPDATE business.quality_threshold_snapshots SET scope = 'x'",
                "DELETE FROM business.quality_threshold_snapshots",
            }
        )
        {
            await Assert.ThrowsAsync<PostgresException>(() => database.ExecuteAsync(sql));
            await Assert.ThrowsAsync<PostgresException>(() =>
                database.ExecuteAsync(sql, asApp: true)
            );
        }

        var found = await store.FindSnapshotAsync(new string('a', 64), default);
        Assert.Equal(applied.Event.RowHash, found!.ChainHead);
        Assert.Null(await store.FindSnapshotAsync(new string('b', 64), default));
    }

    [Fact]
    public async Task wc225_qt_33_the_service_over_postgres_exports_a_snapshot_the_chain_replays()
    {
        var rig = new ThresholdRig(new PostgresQualityThresholdStore(database.App));
        await rig.Founder()
            .SetAsync("*", "regression_tolerance", null, ThresholdRig.Change(0.2m), default);
        var exported = await rig.Service.ExportAsync("founder-1", default);

        Assert.Matches("^[0-9a-f]{64}$", exported.Digest);
        Assert.True(exported.Events.Count >= 1);
        var receipt = await rig.Service.VerifyAsync(exported.Digest, default);
        Assert.True(receipt.Known);
        Assert.Equal(exported.ChainHead, receipt.ChainHead);
        Assert.Equal(exported.Digest, QualityThresholdService.Digest(exported));
    }

    [Fact]
    public async Task wc225_qt_34_the_migration_is_additive_rejects_bad_rows_and_grants_only_what_the_service_needs()
    {
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                "INSERT INTO business.quality_threshold_overrides (professional_type_id, threshold_key, language, value, changed_by) VALUES ('Bad Type', 'scenario_pass_share', '*', 1, 'x')",
                asApp: true
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                "INSERT INTO business.quality_threshold_overrides (professional_type_id, threshold_key, language, value, changed_by) VALUES ('*', 'scenario_pass_share', 'fr', 1, 'x')",
                asApp: true
            )
        );
        Assert.Equal(
            false,
            await database.ExecuteAsync(
                "SELECT has_table_privilege('business_app', 'business.quality_threshold_events', 'UPDATE')"
            )
        );
        Assert.Equal(
            true,
            await database.ExecuteAsync(
                "SELECT has_table_privilege('business_app', 'business.quality_threshold_overrides', 'DELETE')"
            )
        );
    }
}

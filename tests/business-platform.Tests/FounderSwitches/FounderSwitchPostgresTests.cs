// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the tables and the audit, package F)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.Extensions.Configuration;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderSwitches;

/// <summary>One PostgreSQL with the real WC-219 migration, replayed once to prove it is idempotent, and the application role the service uses.</summary>
public sealed class Wc219SwitchDatabase : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc219-f1-platform-switches.sql";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("switches")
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

public sealed class FounderSwitchPostgresTests(Wc219SwitchDatabase database)
    : IClassFixture<Wc219SwitchDatabase>
{
    private static readonly DateTimeOffset At = SwitchRig.Now;

    [Fact]
    public async Task wc219_fs_21_a_change_writes_the_override_and_one_audit_row_and_a_replay_writes_nothing()
    {
        var store = new PostgresPlatformSwitchStore(database.App);
        var request = Guid.NewGuid();

        var first = await store.ApplyAsync(
            request,
            "dma_policy_checks_enabled",
            "true",
            "turn it on",
            "founder-1",
            false,
            At,
            default
        );
        var replay = await store.ApplyAsync(
            request,
            "dma_policy_checks_enabled",
            "true",
            "turn it on",
            "founder-1",
            false,
            At,
            default
        );
        var conflict = await store.ApplyAsync(
            request,
            "dma_policy_checks_enabled",
            "false",
            "other",
            "founder-1",
            false,
            At,
            default
        );
        var second = await store.ApplyAsync(
            Guid.NewGuid(),
            "dma_policy_checks_enabled",
            "false",
            "turn it off",
            "founder-2",
            true,
            At.AddMinutes(1),
            default
        );

        Assert.Equal(SwitchApplyOutcome.Applied, first.Outcome);
        Assert.Null(first.Change.OldValue);
        Assert.Equal(SwitchApplyOutcome.Replayed, replay.Outcome);
        Assert.Equal(SwitchApplyOutcome.Conflict, conflict.Outcome);
        Assert.Equal("true", conflict.Change.NewValue);
        Assert.Equal("true", second.Change.OldValue);
        Assert.Equal(
            2L,
            await database.ExecuteAsync(
                "SELECT count(*) FROM business.platform_switch_events WHERE switch_key = 'dma_policy_checks_enabled'",
                asApp: true
            )
        );
        var current = (await store.ListOverridesAsync(default)).Single(item =>
            item.Key == "dma_policy_checks_enabled"
        );
        Assert.Equal(("false", "founder-2"), (current.Value, current.ChangedBy));
        Assert.Equal(At.AddMinutes(1), current.ChangedAt);

        var clear = await store.ApplyAsync(
            Guid.NewGuid(),
            "dma_policy_checks_enabled",
            null,
            "back to settings",
            "founder-1",
            false,
            At.AddMinutes(2),
            default
        );
        Assert.Equal("CLEAR", clear.Change.Action);
        Assert.Equal("false", clear.Change.OldValue);
        Assert.DoesNotContain(
            await store.ListOverridesAsync(default),
            item => item.Key == "dma_policy_checks_enabled"
        );
        Assert.Equal(
            3L,
            await database.ExecuteAsync(
                "SELECT count(*) FROM business.platform_switch_events WHERE switch_key = 'dma_policy_checks_enabled'",
                asApp: true
            )
        );
    }

    [Fact]
    public async Task wc219_fs_22_the_audit_is_append_only_and_the_closed_checks_refuse_a_bad_key_or_value()
    {
        var store = new PostgresPlatformSwitchStore(database.App);
        await store.ApplyAsync(
            Guid.NewGuid(),
            "dma_scheduler_enabled",
            "true",
            "turn it on",
            "founder-1",
            true,
            At,
            default
        );

        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                "UPDATE business.platform_switch_events SET reason = 'edited'",
                asApp: true
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync("DELETE FROM business.platform_switch_events", asApp: true)
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync("UPDATE business.platform_switch_events SET reason = 'edited'")
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            store.ApplyAsync(
                Guid.NewGuid(),
                "Bad Key",
                "true",
                "turn it on",
                "founder-1",
                false,
                At,
                default
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            store.ApplyAsync(
                Guid.NewGuid(),
                "dma_scheduler_enabled",
                "a value with spaces",
                "turn it on",
                "founder-1",
                false,
                At,
                default
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            store.ApplyAsync(
                Guid.NewGuid(),
                "dma_scheduler_enabled",
                "true",
                "x",
                "founder-1",
                false,
                At,
                default
            )
        );
    }

    [Fact]
    public async Task wc219_fs_23_the_overlay_reads_the_table_and_a_later_change_reaches_the_configuration()
    {
        var store = new PostgresPlatformSwitchStore(database.App);
        var builder = new ConfigurationBuilder().AddInMemoryCollection(
            new Dictionary<string, string?> { ["Publication:Enabled"] = "false" }
        );
        builder.Add(
            new RuntimeSwitchConfigurationSource(store.ListOverridesAsync, "demo", TimeSpan.Zero)
        );
        var root = builder.Build();
        var provider = root.Providers.OfType<RuntimeSwitchConfigurationProvider>().Single();
        Assert.Equal("false", root["Publication:Enabled"]);

        await store.ApplyAsync(
            Guid.NewGuid(),
            "dma_publication_enabled",
            "true",
            "turn it on",
            "founder-1",
            true,
            At,
            default
        );
        await provider.RefreshAsync();
        Assert.Equal("true", root["Publication:Enabled"]);

        await store.ApplyAsync(
            Guid.NewGuid(),
            "dma_publication_enabled",
            null,
            "back to settings",
            "founder-1",
            false,
            At,
            default
        );
        await provider.RefreshAsync();
        Assert.Equal("false", root["Publication:Enabled"]);
    }
}

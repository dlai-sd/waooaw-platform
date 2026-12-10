// Implements: work-contracts/WC-212-skill-engine.md WC212-R095, WC212-R096, WC212-R097, WC212-R107, WC212-R109 and the kill-switch store
// constitutional_basis: C-023, C-059, C-062, C-063, FD-22

using System.Text.Json;
using FluentAssertions;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Observation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>The observation tables, the read ledger, the Places and connected read services and the kill-switch events against the real migrations as the application role.</summary>
public sealed class WC212ObservationPostgresTests : IAsyncLifetime
{
    private const string Observations =
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql";
    private const string PromptLayers =
        "infrastructure/postgres/init/99zzzzzzzz-wc212-03-prompt-layers.sql";
    private const string KillSwitch =
        "infrastructure/postgres/init/99zzzzzzzz-wc212-05-skill-kill-switch.sql";
    private static readonly DateTimeOffset Now = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("observations")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    private string _app = null!;
    private PostgresObservationStore _store = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app; "
                + "CREATE TABLE business.provider_configs (tenant_id UUID, provider_name TEXT, provider_kind TEXT, source_policy JSONB); "
                + "GRANT SELECT ON business.provider_configs TO business_app;"
        );
        foreach (var migration in new[] { PromptLayers, Observations, KillSwitch })
        {
            var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(migration));
            await ExecuteAsync(sql);
            // Replaying a migration changes nothing (it runs on every deployment).
            await ExecuteAsync(sql);
        }
        _app = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
        _store = Store(Now);
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private PostgresObservationStore Store(DateTimeOffset at)
    {
        var clock = new Moq.Mock<TimeProvider>();
        clock.Setup(value => value.GetUtcNow()).Returns(at);
        return new PostgresObservationStore(_app, clock.Object);
    }

    private async Task ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    private static ObservationFact Fact(
        string key,
        object value,
        bool google = false,
        int? days = null
    ) => new(key, JsonSerializer.SerializeToElement(value), $"places:p#{key}", google, days);

    private static string Hash(string value) =>
        Convert.ToHexStringLower(
            System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(value))
        );

    [Fact]
    public async Task TheReadBudgetRefusesBeforeTheProviderAndRefusalsAreNotCountedAndTheMonthResets()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        (await _store.TryReserveReadAsync(tenant, relationship, "google.place_public", 2, default))
            .Should()
            .BeTrue();
        (await _store.TryReserveReadAsync(tenant, relationship, "google.place_public", 2, default))
            .Should()
            .BeTrue();
        (await _store.TryReserveReadAsync(tenant, relationship, "google.place_public", 2, default))
            .Should()
            .BeFalse();
        (await _store.TryReserveReadAsync(tenant, relationship, "google.place_public", 2, default))
            .Should()
            .BeFalse();
        (
            await _store.TryReserveReadAsync(
                tenant,
                Guid.NewGuid(),
                "google.place_public",
                2,
                default
            )
        )
            .Should()
            .BeTrue();
        (
            await Store(Now.AddMonths(1))
                .TryReserveReadAsync(tenant, relationship, "google.place_public", 2, default)
        )
            .Should()
            .BeTrue();
    }

    [Fact]
    public async Task AnObservationIsReadOnlyByTheRequestingRelationshipAndTenant()
    {
        var tenant = Guid.NewGuid();
        var mine = Guid.NewGuid();
        var other = Guid.NewGuid();
        await _store.StoreAsync(
            tenant,
            mine,
            "obs_aaaa1111",
            "google.place_public",
            Hash("p"),
            "competitive_intelligence",
            ObservationPolicy.OwnerNamedCompetitor,
            "ok",
            0m,
            24,
            [Fact("rating", 4.7, true, 30)],
            default
        );

        var found = await _store.FindAsync(tenant, mine, "google.place_public", Hash("p"), default);
        found!.Facts.Should().ContainSingle().Which.GoogleDerived.Should().BeTrue();
        (await _store.FindAsync(tenant, other, "google.place_public", Hash("p"), default))
            .Should()
            .BeNull();
        (await _store.FindAsync(Guid.NewGuid(), mine, "google.place_public", Hash("p"), default))
            .Should()
            .BeNull();

        // Row security alone, with no relationship filter: a different tenant context sees no row at all.
        await using var connection = new NpgsqlConnection(_app);
        await connection.OpenAsync();
        await using (
            var scope = new NpgsqlCommand(
                $"SELECT set_config('app.current_tenant_id', '{Guid.NewGuid()}', false)",
                connection
            )
        )
            await scope.ExecuteScalarAsync();
        await using var count = new NpgsqlCommand(
            "SELECT count(*) FROM business.observations",
            connection
        );
        (await count.ExecuteScalarAsync()).Should().Be(0L);
    }

    [Fact]
    public async Task AGoogleDerivedFactIsKeptAtMostThirtyDaysThenNotReturnedAndPurged()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var old = Store(new DateTimeOffset(2020, 1, 1, 0, 0, 0, TimeSpan.Zero));
        await old.StoreAsync(
            tenant,
            relationship,
            "obs_bbbb2222",
            "google.place_public",
            Hash("old"),
            "customer_profiling",
            ObservationPolicy.OwnPresence,
            "ok",
            0m,
            24,
            [Fact("rating", 4.1, true, 90)],
            default
        );
        await _store.StoreAsync(
            tenant,
            relationship,
            "obs_cccc3333",
            "google.place_public",
            Hash("new"),
            "customer_profiling",
            ObservationPolicy.OwnPresence,
            "ok",
            0m,
            24,
            [Fact("rating", 4.9, true, 90)],
            default
        );

        (await _store.FindAsync(tenant, relationship, "google.place_public", Hash("old"), default))
            .Should()
            .BeNull();
        (await _store.PurgeExpiredAsync(default)).Should().BeGreaterThanOrEqualTo(2);
        (await _store.FindAsync(tenant, relationship, "google.place_public", Hash("new"), default))!
            .Facts.Single()
            .RetentionDays.Should()
            .Be(30);

        var tooLong = () =>
            ExecuteAsync(
                "INSERT INTO business.observation_facts (observation_id, tenant_id, key, value_json, provenance, evidence_ref, google_derived, retention_days, expires_at) SELECT 'obs_cccc3333', tenant_id, 'bad_key', '1', 'OBSERVED', 'e', true, 90, now() + interval '1 day' FROM business.observations LIMIT 1"
            );
        await tooLong.Should().ThrowAsync<PostgresException>();
    }

    private sealed class Gate(bool enabled) : IObservationSourceGate
    {
        public Task<bool> EnabledAsync(
            string providerName,
            string costComponent,
            CancellationToken ct
        ) => Task.FromResult(enabled);
    }

    private sealed class Places(PlaceRecord? place) : IPlacesClient
    {
        public int Calls { get; private set; }

        public Task<PlaceRecord> ReadPlaceAsync(string placeId, CancellationToken ct)
        {
            Calls++;
            return place is null
                ? Task.FromException<PlaceRecord>(new PlacesUnavailableException("provider_down"))
                : Task.FromResult(place);
        }
    }

    private static readonly PlaceRecord Rupali = new(
        4.8,
        14,
        false,
        false,
        ["Lovely work", "Late once"]
    );

    [Fact]
    public async Task PlacesReadRunsInBusinessPlatformTagsGoogleDataAndStoresItAgainstTheRelationship()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var client = new Places(Rupali);
        var service = new PlacesReadService(new Gate(true), client, _store);

        var result = await service.ReadAsync(
            tenant,
            relationship,
            "ChIJ_rupali",
            ObservationPolicy.OwnPresence,
            5,
            false,
            default
        );

        result.Status.Should().Be("ok");
        result
            .Facts.Select(f => f.Key)
            .Should()
            .Contain(["rating", "review_count", "hours_present", "review_1"]);
        result.Facts.Should().OnlyContain(f => f.GoogleDerived && f.RetentionDays == 30);
        var stored = await _store.FindAsync(
            tenant,
            relationship,
            "google.place_public",
            Hash("ChIJ_rupali"),
            default
        );
        stored!.Facts.Count.Should().Be(result.Facts.Count);
        (
            await _store.FindAsync(
                tenant,
                Guid.NewGuid(),
                "google.place_public",
                Hash("ChIJ_rupali"),
                default
            )
        )
            .Should()
            .BeNull();
    }

    [Fact]
    public async Task PlacesReadRefusesBeforeTheProviderForEveryClosedGate()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var client = new Places(Rupali);
        (
            await new PlacesReadService(new Gate(false), client, _store).ReadAsync(
                tenant,
                relationship,
                "p",
                ObservationPolicy.OwnPresence,
                5,
                false,
                default
            )
        )
            .ErrorCode.Should()
            .Be("source_not_enabled");
        var open = new PlacesReadService(new Gate(true), client, _store);
        (await open.ReadAsync(tenant, relationship, "p", "ANYONE", 5, false, default))
            .ErrorCode.Should()
            .Be("target_forbidden");
        (
            await open.ReadAsync(
                tenant,
                relationship,
                "p",
                ObservationPolicy.OwnerNamedCompetitor,
                5,
                true,
                default
            )
        )
            .ErrorCode.Should()
            .Be("terms_blocked");
        (
            await open.ReadAsync(
                tenant,
                relationship,
                "p",
                ObservationPolicy.OwnPresence,
                0,
                false,
                default
            )
        )
            .ErrorCode.Should()
            .Be("read_budget_reached");
        client.Calls.Should().Be(0);
    }

    [Fact]
    public async Task PlacesReadWithNoKeyOrADownProviderIsUnavailableAndStoresNothing()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var down = await new PlacesReadService(new Gate(true), new Places(null), _store).ReadAsync(
            tenant,
            relationship,
            "p2",
            ObservationPolicy.OwnPresence,
            5,
            false,
            default
        );
        down.ErrorCode.Should().Be("source_unavailable");
        down.Facts.Should().BeEmpty();
        (
            await new PlacesReadService(
                new Gate(true),
                new UnconfiguredPlacesClient(),
                _store
            ).ReadAsync(
                tenant,
                relationship,
                "p3",
                ObservationPolicy.OwnPresence,
                5,
                false,
                default
            )
        )
            .ErrorCode.Should()
            .Be("source_unavailable");
        (await _store.FindAsync(tenant, relationship, "google.place_public", Hash("p2"), default))
            .Should()
            .BeNull();
    }

    private sealed class Family(params ObservationFact[] facts) : IConnectedFamily
    {
        public Task<IReadOnlyList<ObservationFact>> ReadAsync(
            Guid tenantId,
            Guid relationshipId,
            string source,
            CancellationToken ct
        ) => Task.FromResult<IReadOnlyList<ObservationFact>>(facts);
    }

    [Fact]
    public async Task AConnectedReadRunsOnTheFamilyInterfaceTagsGoogleDataAndIsRefusedForAnUnknownOrUnenabledSource()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var service = new ConnectedReadService(
            new Gate(true),
            new Family(Fact("clicks", 120, false, 90)),
            _store
        );

        var google = await service.ReadAsync(tenant, relationship, "search_console", 5, default);
        google
            .Facts.Should()
            .ContainSingle()
            .Which.Should()
            .Match<ObservationFact>(f => f.GoogleDerived && f.RetentionDays == 30);
        var meta = await service.ReadAsync(tenant, relationship, "meta.page_insights", 5, default);
        meta.Facts.Single().GoogleDerived.Should().BeFalse();
        (await service.ReadAsync(tenant, relationship, "instagram.public_profile", 5, default))
            .ErrorCode.Should()
            .Be("source_not_enabled");
        (
            await new ConnectedReadService(new Gate(false), new Family(), _store).ReadAsync(
                tenant,
                relationship,
                "analytics",
                5,
                default
            )
        )
            .ErrorCode.Should()
            .Be("source_not_enabled");
        (await service.ReadAsync(tenant, relationship, "analytics", 0, default))
            .ErrorCode.Should()
            .Be("read_budget_reached");
    }

    [Fact]
    public async Task TheSourceGateReadsTheRegistryRowAndTheKillSwitchLatestEventWinsPerScope()
    {
        await ExecuteAsync(
            "INSERT INTO business.provider_configs VALUES (NULL, 'google-places', 'observation', '{\"costComponent\":\"observation.read.google_place\"}'::jsonb)"
        );
        var gate = new SqlObservationSourceGate(_app);
        (await gate.EnabledAsync("google-places", "observation.read.google_place", default))
            .Should()
            .BeTrue();
        (await gate.EnabledAsync("google-places", "observation.read.other", default))
            .Should()
            .BeFalse();
        (await gate.EnabledAsync("missing", "observation.read.google_place", default))
            .Should()
            .BeFalse();

        var store = new PostgresKillSwitchStore(_app);
        var relationship = Guid.NewGuid();
        var otherRelationship = Guid.NewGuid();
        KillSwitchChange Change(Guid? scope, bool held, int seconds) =>
            new(
                "CUSTOMER_PROFILING",
                scope,
                held,
                "reason",
                "founder-1",
                Guid.NewGuid(),
                Now.AddSeconds(seconds)
            );
        (await store.IsHeldAsync("CUSTOMER_PROFILING", relationship, default)).Should().BeFalse();
        await store.AppendAsync(Change(relationship, true, 1), default);
        (await store.IsHeldAsync("CUSTOMER_PROFILING", relationship, default)).Should().BeTrue();
        (await store.IsHeldAsync("CUSTOMER_PROFILING", otherRelationship, default))
            .Should()
            .BeFalse();
        await store.AppendAsync(Change(relationship, false, 2), default);
        (await store.IsHeldAsync("CUSTOMER_PROFILING", relationship, default)).Should().BeFalse();
        await store.AppendAsync(Change(null, true, 3), default);
        (await store.IsHeldAsync("CUSTOMER_PROFILING", otherRelationship, default))
            .Should()
            .BeTrue();
        (await store.IsHeldAsync("CUSTOMER_PROFILING", relationship, default)).Should().BeTrue();

        var edit = () => ExecuteAsync("UPDATE business.skill_kill_switch_events SET held = false");
        await edit.Should().ThrowAsync<PostgresException>();
        var remove = () => ExecuteAsync("DELETE FROM business.skill_kill_switch_events");
        await remove.Should().ThrowAsync<PostgresException>();
    }

    [Fact]
    public async Task APromptLayerVersionIsAppendOnlyAndOnlyItsStatusMovesForward()
    {
        var digest = "sha256:" + new string('a', 64);
        await ExecuteAsync(
            $"INSERT INTO business.prompt_layers (layer, name, version, text, text_digest, owner) VALUES ('L4', 'skill.profiling', 1, 'text', '{digest}', 'founder-1')"
        );
        await ExecuteAsync(
            "UPDATE business.prompt_layers SET status = 'PUBLISHED', published_at = now() WHERE name = 'skill.profiling'"
        );
        var edit = () =>
            ExecuteAsync(
                "UPDATE business.prompt_layers SET text = 'changed' WHERE name = 'skill.profiling'"
            );
        await edit.Should().ThrowAsync<PostgresException>();
        var backwards = () =>
            ExecuteAsync(
                "UPDATE business.prompt_layers SET status = 'DRAFT' WHERE name = 'skill.profiling'"
            );
        await backwards.Should().ThrowAsync<PostgresException>();
        var remove = () => ExecuteAsync("DELETE FROM business.prompt_layers");
        await remove.Should().ThrowAsync<PostgresException>();
        var duplicate = () =>
            ExecuteAsync(
                $"INSERT INTO business.prompt_layers (layer, name, version, text, text_digest, owner) VALUES ('L4', 'skill.profiling', 1, 'x', '{digest}', 'f')"
            );
        await duplicate.Should().ThrowAsync<PostgresException>();
    }
}

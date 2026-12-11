// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R003, WC217-R004, WC217-R008
// Constitutional basis: C-023, C-026, C-059, C-062, C-063

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>One PostgreSQL with the real WC-217 migration, replayed once to prove it is idempotent, and the application role the services really use.</summary>
public sealed class Wc217PublicationDatabase : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc217-01-publication-intents.sql";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("publication")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app;"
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

    /// <summary>Runs as the owner of the container, the way an operator or a migration would.</summary>
    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    /// <summary>Runs as the application role with no tenant set, so row security shows nothing.</summary>
    public async Task<object?> AsAppUnscopedAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(App);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }
}

public sealed class PublicationPostgresTests(Wc217PublicationDatabase database)
    : IClassFixture<Wc217PublicationDatabase>
{
    private static PostgresPublicationIntentStore Store(Wc217PublicationDatabase database) =>
        new(database.App, new FixedClock(PublicationKit.Now));

    [Fact]
    public async Task TheSamePublishRequestTwiceProducesOnePostAndReturnsTheSameReceiptOnPostgres()
    {
        var rig = new PublicationRig(store: Store(database));
        var request = PublicationKit.Request(
            key: $"pg-key-{Guid.NewGuid():N}",
            requestDigest: new string('1', 64)
        );

        var first = await rig.PublishAsync(request);
        var second = await rig.PublishAsync(request);

        Assert.Equal(PublicationStates.Published, first.Receipt.State);
        Assert.Equal(first.Receipt, second.Receipt);
        Assert.Equal(1, rig.Meta.CreateCalls);
        Assert.Single(rig.Log, entry => entry == "provider.publish");
        Assert.Equal(
            1L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.publication_intents WHERE idempotency_key = '{request.IdempotencyKey}'"
            )
        );
        Assert.True(
            (long)
                (
                    await database.ExecuteAsync(
                        $"SELECT count(*) FROM business.publication_events e JOIN business.publication_intents i ON i.intent_id = e.intent_id WHERE i.idempotency_key = '{request.IdempotencyKey}'"
                    )
                )! >= 5
        );
    }

    [Fact]
    public async Task TheSameKeyWithAnotherRequestHashIsAConflictBeforeAnyProviderCallOnPostgres()
    {
        var store = Store(database);
        var key = $"pg-key-{Guid.NewGuid():N}";
        await store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            key,
            new string('1', 64),
            default
        );
        var rig = new PublicationRig(store: store);

        var outcome = await rig.PublishAsync(
            PublicationKit.Request(key: key, requestDigest: new string('2', 64))
        );

        Assert.Equal(PublicationCodes.IdempotencyConflict, outcome.Receipt.Code);
        Assert.Empty(rig.Log);
        await Assert.ThrowsAsync<IdempotencyConflictException>(() =>
            store.BeginAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                SandboxFamilies.MetaPublish,
                ExecutorOperations.InstagramPostContent,
                key,
                new string('2', 64),
                default
            )
        );
    }

    [Fact]
    public async Task ARowIsVisibleOnlyToItsOwnTenantAndAnUnscopedApplicationSessionSeesNone()
    {
        var store = Store(database);
        var key = $"pg-key-{Guid.NewGuid():N}";
        await store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            key,
            new string('1', 64),
            default
        );

        var own = await store.FindAsync(PublicationKit.Tenant, key, default);
        var other = await store.FindAsync(Guid.NewGuid(), key, default);

        Assert.NotNull(own);
        Assert.Null(other);
        Assert.Equal(
            0L,
            await database.AsAppUnscopedAsync("SELECT count(*) FROM business.publication_intents")
        );
    }

    [Fact]
    public async Task TheWorkerListsWaitingIntentsAcrossTenantsThroughTheDefinerFunctionAndNothingElse()
    {
        var store = Store(database);
        var key = $"pg-key-{Guid.NewGuid():N}";
        var (intent, _) = await store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            key,
            new string('1', 64),
            default
        );
        await store.SaveAsync(
            intent with
            {
                State = PublicationStates.Reconciling,
                Code = "PROVIDER_UNAVAILABLE",
            },
            default
        );

        var waiting = await store.ListReconcilingAsync(SandboxFamilies.MetaPublish, default);
        var otherFamily = await store.ListReconcilingAsync(SandboxFamilies.GoogleProfile, default);

        Assert.Contains(waiting, value => value.IdempotencyKey == key);
        Assert.DoesNotContain(otherFamily, value => value.IdempotencyKey == key);
    }

    [Fact]
    public async Task TheHistoryOfAnIntentIsAppendOnly()
    {
        var store = Store(database);
        await store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            $"pg-key-{Guid.NewGuid():N}",
            new string('1', 64),
            default
        );

        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync("UPDATE business.publication_events SET state = 'PUBLISHED'")
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync("DELETE FROM business.publication_events")
        );
    }
}

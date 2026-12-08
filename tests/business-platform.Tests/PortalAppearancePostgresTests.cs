// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R001, WC203-R002
// constitutional_basis: C-023, C-026, C-059, C-063

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// Applies the real update file the way the update job does (one transaction, twice) and proves the role the application
/// uses sees and writes only the row of the actor it names.
/// </summary>
public sealed class PortalAppearancePostgresTests : IAsyncLifetime
{
    private const string UpdateFile =
        "infrastructure/postgres/init/99zzzzzzzz-wc203-01-person-appearance.sql";
    private const string RowSecurityViolation = "42501";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("appearance_rls")
        .WithUsername("test_owner")
        .WithPassword("synthetic-owner-password")
        .Build();

    private string RuntimeConnectionString =>
        new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "bp_runtime",
            Password = "synthetic-runtime-password",
        }.ConnectionString;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsAdminAsync(
            """
            CREATE ROLE business_app NOLOGIN;
            CREATE ROLE bp_owner NOLOGIN;
            CREATE ROLE bp_runtime LOGIN PASSWORD 'synthetic-runtime-password' IN ROLE business_app;
            GRANT bp_owner TO test_owner;
            CREATE SCHEMA business AUTHORIZATION bp_owner;
            GRANT USAGE ON SCHEMA business TO business_app;
            """
        );
        var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(UpdateFile));
        await ExecuteAsAdminAsync("BEGIN;\n" + sql + "\nCOMMIT;");
        await ExecuteAsAdminAsync("BEGIN;\n" + sql + "\nCOMMIT;");
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private async Task ExecuteAsAdminAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    private PostgresPortalAppearanceStore Store() =>
        new(RuntimeConnectionString, TimeProvider.System);

    [Fact]
    public async Task EachPersonSeesAndReplacesOnlyTheirOwnAppearance()
    {
        var store = Store();
        Assert.Equal("", await store.GetAsync("issuer", "person-a", default));

        await store.SaveAsync("issuer", "person-a", "skin=classic", default);
        await store.SaveAsync("issuer", "person-b", "dock=bottom", default);
        await store.SaveAsync("issuer", "person-a", "skin=sunrise&welcomed=1", default);

        Assert.Equal(
            "skin=sunrise&welcomed=1",
            await store.GetAsync("issuer", "person-a", default)
        );
        Assert.Equal("dock=bottom", await store.GetAsync("issuer", "person-b", default));
        Assert.Equal("", await store.GetAsync("other-issuer", "person-a", default));
    }

    [Fact]
    public async Task WithoutAnActorTheRuntimeRoleSeesNothingAndCannotWrite()
    {
        await Store().SaveAsync("issuer", "person-c", "skin=classic", default);

        await using var connection = new NpgsqlConnection(RuntimeConnectionString);
        await connection.OpenAsync();
        await using var count = new NpgsqlCommand(
            "SELECT count(*) FROM business.person_appearance",
            connection
        );
        Assert.Equal(0L, await count.ExecuteScalarAsync());

        await using var insert = new NpgsqlCommand(
            "INSERT INTO business.person_appearance (actor_issuer, actor_subject, appearance) VALUES ('issuer', 'x', 'skin=classic')",
            connection
        );
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            insert.ExecuteNonQueryAsync()
        );
        Assert.Equal(RowSecurityViolation, refused.SqlState);
    }

    [Fact]
    public async Task AnActorCannotWriteTheRowOfAnotherActor()
    {
        await using var connection = new NpgsqlConnection(RuntimeConnectionString);
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var set = new NpgsqlCommand(
                "SELECT set_config('app.identity_issuer', 'issuer', true), set_config('app.identity_subject', 'person-d', true)",
                connection,
                transaction
            )
        )
            await set.ExecuteNonQueryAsync();
        await using var insert = new NpgsqlCommand(
            "INSERT INTO business.person_appearance (actor_issuer, actor_subject, appearance) VALUES ('issuer', 'person-e', 'skin=classic')",
            connection,
            transaction
        );
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            insert.ExecuteNonQueryAsync()
        );
        Assert.Equal(RowSecurityViolation, refused.SqlState);
    }
}

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R001
// constitutional_basis: C-023, C-026, C-059, C-063

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// Applies the real update file the way the update job does (one transaction, twice) and proves the role the application
/// uses sees and writes only the rows of the tenant it names.
/// </summary>
public sealed class ExpertNamePostgresTests : IAsyncLifetime
{
    private const string UpdateFile =
        "infrastructure/postgres/init/99zzzzzzzz-wc205-01-expert-name.sql";
    private const string RowSecurityViolation = "42501";

    private static readonly Guid TenantA = Guid.NewGuid();
    private static readonly Guid TenantB = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid OtherRelationship = Guid.NewGuid();

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("expert_name_rls")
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
            $"""
            CREATE ROLE business_app NOLOGIN;
            CREATE ROLE bp_owner NOLOGIN;
            CREATE ROLE bp_runtime LOGIN PASSWORD 'synthetic-runtime-password' IN ROLE business_app;
            GRANT bp_owner TO test_owner;
            CREATE SCHEMA business AUTHORIZATION bp_owner;
            GRANT USAGE ON SCHEMA business TO business_app;
            CREATE TABLE business.employment_relationships (
                tenant_id UUID NOT NULL,
                relationship_id UUID NOT NULL,
                UNIQUE (tenant_id, relationship_id)
            );
            ALTER TABLE business.employment_relationships OWNER TO bp_owner;
            INSERT INTO business.employment_relationships VALUES
                ('{TenantA}', '{Relationship}'),
                ('{TenantA}', '{OtherRelationship}'),
                ('{TenantB}', '{Relationship}');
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

    private PostgresExpertNameStore Store() => new(RuntimeConnectionString, TimeProvider.System);

    [Fact]
    public async Task ANameIsAbsentUntilOneIsSavedAndTheLatestReplacesTheEarlier()
    {
        var store = Store();
        Assert.Null(await store.GetAsync(TenantA, OtherRelationship, default));

        await store.SaveAsync(TenantA, OtherRelationship, "Asha", default);
        await store.SaveAsync(TenantA, OtherRelationship, "Asha Rao", default);

        Assert.Equal("Asha Rao", await store.GetAsync(TenantA, OtherRelationship, default));
    }

    [Fact]
    public async Task AnotherTenantCannotReadOrReplaceTheNameOfAHire()
    {
        var store = Store();
        await store.SaveAsync(TenantA, Relationship, "Priya", default);
        await store.SaveAsync(TenantB, Relationship, "Ravi", default);

        Assert.Equal("Priya", await store.GetAsync(TenantA, Relationship, default));
        Assert.Equal("Ravi", await store.GetAsync(TenantB, Relationship, default));
        Assert.Null(await store.GetAsync(Guid.NewGuid(), Relationship, default));
    }

    [Fact]
    public async Task WithoutATenantTheRuntimeRoleSeesNothingAndCannotWrite()
    {
        await Store().SaveAsync(TenantA, Relationship, "Priya", default);

        await using var connection = new NpgsqlConnection(RuntimeConnectionString);
        await connection.OpenAsync();
        await using var count = new NpgsqlCommand(
            "SELECT count(*) FROM business.relationship_expert_name",
            connection
        );
        Assert.Equal(0L, await count.ExecuteScalarAsync());

        await using var insert = new NpgsqlCommand(
            $"INSERT INTO business.relationship_expert_name (tenant_id, relationship_id, expert_name) VALUES ('{TenantA}', '{OtherRelationship}', 'Asha')",
            connection
        );
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            insert.ExecuteNonQueryAsync()
        );
        Assert.Equal(RowSecurityViolation, refused.SqlState);
    }

    [Fact]
    public async Task ATenantCannotWriteARowOfAnotherTenant()
    {
        await using var connection = new NpgsqlConnection(RuntimeConnectionString);
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var set = new NpgsqlCommand(
                $"SELECT set_config('app.current_tenant_id', '{TenantA}', true)",
                connection,
                transaction
            )
        )
            await set.ExecuteNonQueryAsync();
        await using var insert = new NpgsqlCommand(
            $"INSERT INTO business.relationship_expert_name (tenant_id, relationship_id, expert_name) VALUES ('{TenantB}', '{Relationship}', 'Ravi')",
            connection,
            transaction
        );
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            insert.ExecuteNonQueryAsync()
        );
        Assert.Equal(RowSecurityViolation, refused.SqlState);
    }
}

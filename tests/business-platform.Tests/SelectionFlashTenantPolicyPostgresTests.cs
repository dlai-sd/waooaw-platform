// Implements: work-contracts/WC-179-login-defects.md WC179-R021
// Constitutional basis: C-023, C-026, C-059, C-088

using Npgsql;
using Testcontainers.PostgreSql;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// A business table with a tenant column, forced row security and no policy refuses every write. The tenant policy must
/// let the application role write inside its own tenant and nowhere else.
/// </summary>
public sealed class SelectionFlashTenantPolicyPostgresTests : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc179-03-selection-flash-tenant-policy.sql";
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid OtherTenant = Guid.NewGuid();

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("flash_policy")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await RunAsync(
            """
            CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'bp-password';
            CREATE SCHEMA business AUTHORIZATION bp_owner;
            GRANT USAGE ON SCHEMA business TO business_app;
            SET ROLE bp_owner;
            CREATE TABLE business.my_agents_selection_flash (
                selection_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                tenant_id UUID NOT NULL
            );
            GRANT SELECT, INSERT, UPDATE ON business.my_agents_selection_flash TO business_app;
            ALTER TABLE business.my_agents_selection_flash ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.my_agents_selection_flash FORCE ROW LEVEL SECURITY;
            RESET ROLE;
            """,
            null
        );
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private async Task<object?> RunAsync(string sql, Guid? tenant)
    {
        var user = tenant is null ? null : "business_app";
        var connectionString = user is null
            ? _postgres.GetConnectionString()
            : new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
            {
                Username = user,
                Password = "bp-password",
            }.ConnectionString;
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync();
        if (tenant is not null)
        {
            await using var set = new NpgsqlCommand(
                $"SELECT set_config('app.current_tenant_id', '{tenant}', false)",
                connection
            );
            await set.ExecuteNonQueryAsync();
        }
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    private static string Insert(Guid tenant) =>
        $"INSERT INTO business.my_agents_selection_flash (tenant_id) VALUES ('{tenant}')";

    [Fact]
    public async Task TheApplicationRoleCannotWriteBeforeThePolicyAndCanAfterItInsideItsOwnTenant()
    {
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            RunAsync(Insert(Tenant), Tenant)
        );
        Assert.Equal("42501", refused.SqlState);

        var migration = await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration));
        await RunAsync(migration, null);
        await RunAsync(migration, null);

        await RunAsync(Insert(Tenant), Tenant);
        Assert.Equal(
            1L,
            await RunAsync("SELECT count(*) FROM business.my_agents_selection_flash", Tenant)
        );
    }

    [Fact]
    public async Task ThePolicyRefusesAnotherTenantAndHidesItsRows()
    {
        await RunAsync(await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration)), null);
        await RunAsync(Insert(Tenant), Tenant);

        var crossTenant = await Assert.ThrowsAsync<PostgresException>(() =>
            RunAsync(Insert(OtherTenant), Tenant)
        );
        Assert.Equal("42501", crossTenant.SqlState);
        Assert.Equal(
            0L,
            await RunAsync("SELECT count(*) FROM business.my_agents_selection_flash", OtherTenant)
        );
    }
}

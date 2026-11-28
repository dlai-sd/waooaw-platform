// Implements: work-contracts/WC-179-login-defects.md WC179-R016
// Constitutional basis: C-023, C-026, C-059, C-088

using Npgsql;
using Testcontainers.PostgreSql;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The wallet account table as the wallet entity migration grants it to the billing role: SELECT and INSERT only.
/// The billing engine's account lock (SELECT ... FOR UPDATE) needs UPDATE on one column and nothing more.
/// </summary>
public sealed class WalletAccountLockPostgresTests : IAsyncLifetime
{
    private const string LockMigration =
        "infrastructure/postgres/init/99zzzzzzzz-wc179-01-wallet-account-lock.sql";
    private const string Lock =
        "SELECT status FROM business.wallet_accounts WHERE tenant_id = gen_random_uuid() FOR UPDATE";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("wallet_lock")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            """
            CREATE ROLE wbe_owner; CREATE ROLE wbe_app LOGIN PASSWORD 'wbe-password';
            CREATE SCHEMA business AUTHORIZATION wbe_owner;
            GRANT USAGE ON SCHEMA business TO wbe_app;
            SET ROLE wbe_owner;
            CREATE TABLE business.wallet_accounts (
                account_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                tenant_id UUID NOT NULL,
                status TEXT NOT NULL DEFAULT 'ACTIVE'
            );
            GRANT SELECT, INSERT ON business.wallet_accounts TO wbe_app;
            RESET ROLE;
            """
        );
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private async Task ExecuteAsync(string sql, string? user = null, string? password = null)
    {
        var connectionString = user is null
            ? _postgres.GetConnectionString()
            : new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
            {
                Username = user,
                Password = password,
            }.ConnectionString;
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    [Fact]
    public async Task TheBillingRoleCannotLockAnAccountBeforeTheGrantAndCanAfterIt()
    {
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            ExecuteAsync(Lock, "wbe_app", "wbe-password")
        );
        Assert.Equal("42501", refused.SqlState);

        var migration = await File.ReadAllTextAsync(RepositoryPaths.Resolve(LockMigration));
        await ExecuteAsync(migration);
        await ExecuteAsync(migration);

        await ExecuteAsync(Lock, "wbe_app", "wbe-password");
    }

    [Fact]
    public async Task TheGrantDoesNotLetTheBillingRoleChangeAnyOtherColumn()
    {
        await ExecuteAsync(await File.ReadAllTextAsync(RepositoryPaths.Resolve(LockMigration)));

        await ExecuteAsync(
            "UPDATE business.wallet_accounts SET status = 'CLOSED' WHERE tenant_id = gen_random_uuid()",
            "wbe_app",
            "wbe-password"
        );
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            ExecuteAsync(
                "UPDATE business.wallet_accounts SET tenant_id = gen_random_uuid()",
                "wbe_app",
                "wbe-password"
            )
        );
        Assert.Equal("42501", refused.SqlState);
    }
}

// Implements: work-contracts/WC-179-login-defects.md WC179-R021
// Constitutional basis: C-023, C-026, C-059, C-088

using Npgsql;
using Testcontainers.PostgreSql;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The Hire path writes payment, wallet and coupon records as the billing engine's role. Migration 60 forces row
/// security on them; without a policy the first Hire is refused. Every table the migration names must accept the
/// billing role, and no other application role may read them.
/// </summary>
public sealed class HirePathRowSecurityPostgresTests : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc179-04-hire-path-row-security-policies.sql";
    private static readonly string[] BillingTables =
    [
        "bucket_reservations",
        "coupon_reservations",
        "customer_wallets",
        "pacing_preferences",
        "paid_subscriptions",
        "payment_intents",
        "pre_hire_checkout_orders",
        "price_change_notices",
        "razorpay_checkout_orders",
        "topup_orders",
        "zero_price_commercial_outcomes",
    ];
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid OtherTenant = Guid.NewGuid();

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("hire_path")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        var tables = string.Join(
            "\n",
            BillingTables.Select(name =>
                $"""
                    CREATE TABLE business.{name} (id UUID PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id UUID NOT NULL);
                    GRANT SELECT, INSERT ON business.{name} TO wbe_app;
                    GRANT SELECT ON business.{name} TO business_app;
                    ALTER TABLE business.{name} ENABLE ROW LEVEL SECURITY;
                    ALTER TABLE business.{name} FORCE ROW LEVEL SECURITY;
                    """
            )
        );
        await RunAsync(
            $$"""
            CREATE ROLE bp_owner; CREATE ROLE wbe_app LOGIN PASSWORD 'wbe-password';
            CREATE ROLE business_app LOGIN PASSWORD 'bp-password';
            CREATE SCHEMA business AUTHORIZATION bp_owner;
            GRANT USAGE ON SCHEMA business TO wbe_app, business_app;
            SET ROLE bp_owner;
            {{tables}}
            CREATE TABLE business.whatsapp_message_receipts (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id UUID NOT NULL
            );
            GRANT SELECT, INSERT ON business.whatsapp_message_receipts TO business_app;
            ALTER TABLE business.whatsapp_message_receipts ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.whatsapp_message_receipts FORCE ROW LEVEL SECURITY;
            RESET ROLE;
            """,
            null,
            null
        );
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private async Task<object?> RunAsync(string sql, string? user, Guid? tenant)
    {
        var connectionString = user is null
            ? _postgres.GetConnectionString()
            : new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
            {
                Username = user,
                Password = user == "wbe_app" ? "wbe-password" : "bp-password",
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

    private static string Insert(string table, Guid tenant) =>
        $"INSERT INTO business.{table} (tenant_id) VALUES ('{tenant}')";

    [Fact]
    public async Task TheBillingRoleCannotWriteAnyHirePathTableBeforeThePolicyAndCanAfterItWithoutATenantSetting()
    {
        foreach (var table in BillingTables)
        {
            var refused = await Assert.ThrowsAsync<PostgresException>(() =>
                RunAsync(Insert(table, Tenant), "wbe_app", null)
            );
            Assert.Equal("42501", refused.SqlState);
        }

        var migration = await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration));
        await RunAsync(migration, null, null);
        await RunAsync(migration, null, null);

        foreach (var table in BillingTables)
        {
            await RunAsync(Insert(table, Tenant), "wbe_app", null);
            Assert.Equal(
                1L,
                await RunAsync($"SELECT count(*) FROM business.{table}", "wbe_app", null)
            );
        }
    }

    [Fact]
    public async Task OtherApplicationRolesStillSeeNothingInTheBillingTables()
    {
        await RunAsync(await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration)), null, null);
        await RunAsync(Insert("payment_intents", Tenant), "wbe_app", null);

        Assert.Equal(
            0L,
            await RunAsync("SELECT count(*) FROM business.payment_intents", "business_app", Tenant)
        );
    }

    [Fact]
    public async Task WhatsAppReceiptsAreWritableOnlyInsideTheCallersTenant()
    {
        await RunAsync(await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration)), null, null);

        await RunAsync(Insert("whatsapp_message_receipts", Tenant), "business_app", Tenant);
        var crossTenant = await Assert.ThrowsAsync<PostgresException>(() =>
            RunAsync(Insert("whatsapp_message_receipts", OtherTenant), "business_app", Tenant)
        );

        Assert.Equal("42501", crossTenant.SqlState);
        Assert.Equal(
            0L,
            await RunAsync(
                "SELECT count(*) FROM business.whatsapp_message_receipts",
                "business_app",
                OtherTenant
            )
        );
    }
}

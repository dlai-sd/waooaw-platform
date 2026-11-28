// Implements: work-contracts/WC-179-login-defects.md WC179-R019
// Constitutional basis: C-023, C-026, C-059, C-088

using Npgsql;
using Testcontainers.PostgreSql;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The admission table as Demo has it: forced row security keyed on a tenant setting, and a SECURITY DEFINER function
/// owned by the table owner. Without the tenant setting the function must still answer, and no application role may
/// read the table directly.
/// </summary>
public sealed class AgentAdmissionDefinerReadPostgresTests : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc179-02-agent-admission-definer-read.sql";
    private static readonly Guid AdmissionId = Guid.NewGuid();
    private static readonly string Check =
        $"SELECT business.is_active_professional_admission('{AdmissionId}', 'DIGITAL_MARKETING_LOCAL_SERVICE', '1.0.0')";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("admission_read")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            $$"""
            CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'bp-password';
            CREATE SCHEMA business AUTHORIZATION bp_owner;
            GRANT USAGE ON SCHEMA business TO business_app;
            SET ROLE bp_owner;
            CREATE TABLE business.agent_admissions (
                admission_id UUID PRIMARY KEY,
                tenant_id UUID NOT NULL,
                professional_type_id TEXT NOT NULL,
                professional_version TEXT NOT NULL,
                state TEXT NOT NULL
            );
            INSERT INTO business.agent_admissions VALUES
                ('{{AdmissionId}}', gen_random_uuid(), 'DIGITAL_MARKETING_LOCAL_SERVICE', '1.0.0', 'ACTIVE');
            GRANT SELECT ON business.agent_admissions TO business_app;
            ALTER TABLE business.agent_admissions ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.agent_admissions FORCE ROW LEVEL SECURITY;
            CREATE POLICY agent_admissions_tenant_isolation ON business.agent_admissions
                USING (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid);
            CREATE FUNCTION business.is_active_professional_admission(p_id UUID, p_type TEXT, p_version TEXT)
            RETURNS BOOLEAN LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business AS $f$
                SELECT EXISTS (SELECT 1 FROM business.agent_admissions a WHERE a.admission_id = p_id
                    AND a.professional_type_id = p_type AND a.professional_version = p_version AND a.state = 'ACTIVE');
            $f$;
            REVOKE ALL ON FUNCTION business.is_active_professional_admission(UUID, TEXT, TEXT) FROM PUBLIC;
            GRANT EXECUTE ON FUNCTION business.is_active_professional_admission(UUID, TEXT, TEXT) TO business_app;
            RESET ROLE;
            """
        );
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private async Task ExecuteAsync(string sql) => await ScalarAsync(sql, null, null);

    private async Task<object?> ScalarAsync(string sql, string? user, string? password)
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
        return await command.ExecuteScalarAsync();
    }

    [Fact]
    public async Task TheFunctionAnswersWithoutATenantSettingOnlyAfterTheDefinerPolicy()
    {
        Assert.Equal(false, await ScalarAsync(Check, "business_app", "bp-password"));

        var migration = await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration));
        await ExecuteAsync(migration);
        await ExecuteAsync(migration);

        Assert.Equal(true, await ScalarAsync(Check, "business_app", "bp-password"));
    }

    [Fact]
    public async Task NoApplicationRoleCanReadTheTableDirectlyAfterTheDefinerPolicy()
    {
        await ExecuteAsync(await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration)));

        Assert.Equal(
            0L,
            await ScalarAsync(
                "SELECT count(*) FROM business.agent_admissions",
                "business_app",
                "bp-password"
            )
        );
    }
}

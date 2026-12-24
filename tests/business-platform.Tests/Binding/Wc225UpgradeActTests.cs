// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-25
// Constitutional basis: C-059 (Implementation Traceability)
using FluentAssertions;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Binding;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Binding;

/// <summary>
/// The upgrade act on PostgreSQL: the immutable-binding trigger of 31-agent-instance-binding.sql still refuses every other change,
/// the one function is the only way through, an upgrade and its rollback are recorded, and the new tables are append-only and
/// tenant-scoped. Applies the real SQL files to a minimal schema.
/// </summary>
public sealed class Wc225UpgradeActTests : IAsyncLifetime
{
    private const string BindingSql = "infrastructure/postgres/init/31-agent-instance-binding.sql";
    private const string PinsSql =
        "infrastructure/postgres/init/99zzzzzzzz-wc225-02-employment-binding-pins-and-upgrade.sql";
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid OtherTenant = Guid.NewGuid();
    private static readonly Guid AdmissionA = Guid.NewGuid();
    private static readonly Guid AdmissionB = Guid.NewGuid();
    private static readonly Guid RetiredAdmission = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly string Hash = "sha256:" + new string('b', 64);
    private const string Summary = "Newer wording for replies, same price and same limits.";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("wc225_binding")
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
            CREATE TABLE business.employment_relationships (
                relationship_id UUID PRIMARY KEY,
                tenant_id UUID NOT NULL,
                professional_type TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                UNIQUE (tenant_id, relationship_id)
            );
            GRANT SELECT, INSERT, UPDATE ON business.employment_relationships TO business_app;
            GRANT SELECT ON business.agent_admissions TO business_app;
            INSERT INTO business.agent_admissions VALUES
                ('{{AdmissionA}}', '{{Tenant}}', 'DMA_TEST', '1.0.0', 'ACTIVE'),
                ('{{AdmissionB}}', '{{Tenant}}', 'DMA_TEST', '1.1.0', 'ACTIVE'),
                ('{{RetiredAdmission}}', '{{Tenant}}', 'DMA_TEST', '0.9.0', 'RETIRED');
            RESET ROLE;
            """
        );
        await ExecuteAsync(
            "SET ROLE bp_owner;\n"
                + await File.ReadAllTextAsync(RepositoryPaths.Resolve(BindingSql))
                + "\nRESET ROLE;"
        );
        await ApplyPinsAsync();
        await ExecuteAsync(
            $"""
            SET ROLE bp_owner;
            INSERT INTO business.employment_relationships (relationship_id, tenant_id, professional_type, professional_admission_id, professional_version)
            VALUES ('{Relationship}', '{Tenant}', 'DMA_TEST', '{AdmissionA}', '1.0.0');
            INSERT INTO business.employment_relationship_pins (tenant_id, relationship_id, pin_set_id, element, ref, digest, source)
            VALUES ('{Tenant}', '{Relationship}', gen_random_uuid(), 'PROMPT_LAYER', 'house.rules@1', '{Hash}', 'HIRE');
            RESET ROLE;
            """
        );
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private async Task ApplyPinsAsync() =>
        await ExecuteAsync(
            "BEGIN;\n" + await File.ReadAllTextAsync(RepositoryPaths.Resolve(PinsSql)) + "\nCOMMIT;"
        );

    private string ConnectionString(string? user, string? password) =>
        user is null
            ? _postgres.GetConnectionString()
            : new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
            {
                Username = user,
                Password = password,
            }.ConnectionString;

    private async Task ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(ConnectionString(null, null));
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    /// <summary>Runs one statement as the application role inside a transaction scoped to a tenant, as the service does.</summary>
    private async Task<object?> AsAppAsync(
        Guid tenant,
        string sql,
        params (string Name, object Value)[] parameters
    )
    {
        await using var connection = new NpgsqlConnection(
            ConnectionString("business_app", "bp-password")
        );
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var scope = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @t, true)",
                connection,
                transaction
            )
        )
        {
            scope.Parameters.AddWithValue("t", tenant.ToString("D"));
            await scope.ExecuteNonQueryAsync();
        }

        await using var command = new NpgsqlCommand(sql, connection, transaction);
        foreach (var (name, value) in parameters)
            command.Parameters.AddWithValue(name, value);
        object? result = null;
        await using (var reader = await command.ExecuteReaderAsync())
        {
            if (await reader.ReadAsync())
                result = reader.IsDBNull(0) ? null : reader.GetValue(0);
            while (await reader.NextResultAsync()) { }
        }

        await transaction.CommitAsync();
        return result;
    }

    private Task<object?> UpgradeAsync(
        Guid to,
        string kind,
        string approver = "founder-1",
        string summary = Summary,
        DateTimeOffset? until = null,
        Guid? tenant = null
    ) =>
        AsAppAsync(
            tenant ?? Tenant,
            "SELECT business.upgrade_agent_instance_binding(@t, @r, @to, @kind, 'staff-1', @ap, @sum, @until, @pins::jsonb)",
            ("t", tenant ?? Tenant),
            ("r", Relationship),
            ("to", to),
            ("kind", kind),
            ("ap", approver),
            ("sum", summary),
            ("until", until ?? DateTimeOffset.UtcNow.AddDays(14)),
            ("pins", $$"""[{"element":"PROMPT_LAYER","ref":"house.rules@2","digest":"{{Hash}}"}]""")
        );

    private async Task<string> BoundVersionAsync() =>
        (string)
            (
                await AsAppAsync(
                    Tenant,
                    "SELECT professional_version FROM business.employment_relationships WHERE relationship_id = @r",
                    ("r", Relationship)
                )
            )!;

    [Fact]
    public async Task The_Trigger_Still_Refuses_Every_Change_Outside_The_Function()
    {
        foreach (
            var change in new[]
            {
                $"SET professional_admission_id = '{AdmissionB}', professional_version = '1.1.0'",
                "SET professional_version = '1.1.0'",
                "SET professional_type = 'OTHER_TYPE'",
                "SET agent_instance_id = gen_random_uuid()",
                "SET agent_instance_minted_at = now() + interval '1 day'",
            }
        )
        {
            var act = () =>
                AsAppAsync(
                    Tenant,
                    $"UPDATE business.employment_relationships {change} WHERE relationship_id = @r",
                    ("r", Relationship)
                );
            (await act.Should().ThrowAsync<PostgresException>())
                .Which.MessageText.Should()
                .Contain("immutable");
        }

        (await BoundVersionAsync()).Should().Be("1.0.0");
    }

    [Fact]
    public async Task A_Flag_Set_By_Hand_Changes_Nothing_Without_A_Recorded_Upgrade()
    {
        var act = () =>
            AsAppAsync(
                Tenant,
                "SELECT set_config('waooaw.agent_binding_upgrade', 'on', true); "
                    + $"UPDATE business.employment_relationships SET professional_admission_id = '{AdmissionB}', "
                    + "professional_version = '1.1.0' WHERE relationship_id = @r",
                ("r", Relationship)
            );

        (await act.Should().ThrowAsync<PostgresException>())
            .Which.MessageText.Should()
            .Contain("immutable");
        (await BoundVersionAsync()).Should().Be("1.0.0");
    }

    [Fact]
    public async Task An_Upgrade_Then_A_Rollback_Are_Both_Recorded_And_Direct_Change_Stays_Refused()
    {
        await UpgradeAsync(AdmissionB, "UPGRADE");
        (await BoundVersionAsync()).Should().Be("1.1.0");

        var direct = () =>
            AsAppAsync(
                Tenant,
                $"UPDATE business.employment_relationships SET professional_admission_id = '{AdmissionA}', professional_version = '1.0.0' WHERE relationship_id = @r",
                ("r", Relationship)
            );
        await direct.Should().ThrowAsync<PostgresException>();

        await UpgradeAsync(
            AdmissionA,
            "ROLLBACK",
            summary: "Back to the earlier wording, as asked."
        );
        (await BoundVersionAsync()).Should().Be("1.0.0");

        (
            await AsAppAsync(
                Tenant,
                "SELECT string_agg(kind || ':' || approved_by || ':' || (reversible_until > at)::text, ',' ORDER BY at) "
                    + "FROM business.employment_relationship_upgrades WHERE relationship_id = @r",
                ("r", Relationship)
            )
        )
            .Should()
            .Be("UPGRADE:founder-1:true,ROLLBACK:founder-1:true");
        (
            await AsAppAsync(
                Tenant,
                "SELECT string_agg(source, ',' ORDER BY source) FROM business.employment_relationship_pins "
                    + "WHERE relationship_id = @r AND source <> 'HIRE'",
                ("r", Relationship)
            )
        )
            .Should()
            .Be("ROLLBACK,UPGRADE");
    }

    [Fact]
    public async Task The_Function_Refuses_Incomplete_Wrong_Or_Foreign_Requests()
    {
        var refusals = new (Func<Task<object?>> Act, string Message)[]
        {
            (
                () => UpgradeAsync(AdmissionB, "UPGRADE", approver: " "),
                "upgrade_requires_request_and_approval"
            ),
            (
                () => UpgradeAsync(AdmissionB, "UPGRADE", summary: "short"),
                "upgrade_requires_change_summary"
            ),
            (() => UpgradeAsync(AdmissionA, "UPGRADE"), "upgrade_target_not_active_or_same"),
            (() => UpgradeAsync(RetiredAdmission, "UPGRADE"), "upgrade_target_not_active_or_same"),
            (() => UpgradeAsync(AdmissionB, "BULK"), "upgrade_kind_invalid"),
            (
                () => UpgradeAsync(AdmissionB, "UPGRADE", until: DateTimeOffset.UtcNow.AddDays(-1)),
                "upgrade_reversible_until_invalid"
            ),
            (() => UpgradeAsync(AdmissionB, "ROLLBACK"), "rollback_not_available"),
        };
        foreach (var (act, message) in refusals)
            (await FluentActions.Awaiting(act).Should().ThrowAsync<PostgresException>())
                .Which.MessageText.Should()
                .Contain(message);

        var foreign = () => UpgradeAsync(AdmissionB, "UPGRADE", tenant: OtherTenant);
        (await foreign.Should().ThrowAsync<PostgresException>())
            .Which.MessageText.Should()
            .Contain("upgrade_relationship_not_bound");
        var mismatched = () =>
            AsAppAsync(
                Tenant,
                "SELECT business.upgrade_agent_instance_binding(@t, @r, @to, 'UPGRADE', 'staff-1', 'founder-1', @sum, now() + interval '1 day', '[]'::jsonb)",
                ("t", OtherTenant),
                ("r", Relationship),
                ("to", AdmissionB),
                ("sum", Summary)
            );
        (await mismatched.Should().ThrowAsync<PostgresException>())
            .Which.MessageText.Should()
            .Contain("tenant_scope_mismatch");
        (await BoundVersionAsync()).Should().Be("1.0.0");
    }

    [Fact]
    public async Task A_Rollback_Is_Refused_After_The_Upgrade_Is_No_Longer_Reversible()
    {
        await UpgradeAsync(AdmissionB, "UPGRADE", until: DateTimeOffset.UtcNow.AddSeconds(1));
        await Task.Delay(TimeSpan.FromMilliseconds(1500));

        var act = () => UpgradeAsync(AdmissionA, "ROLLBACK");

        (await act.Should().ThrowAsync<PostgresException>())
            .Which.MessageText.Should()
            .Contain("rollback_not_available");
    }

    [Fact]
    public async Task There_Is_One_Upgrade_Function_Taking_One_Relationship_And_No_Bulk_Form()
    {
        (
            await AsAppAsync(
                Tenant,
                "SELECT string_agg(proname || ':' || pronargs || ':' || proargtypes::text, ',') FROM pg_proc p "
                    + "JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'business' AND proname LIKE '%upgrade%'"
            )
        )
            .Should()
            .Be("upgrade_agent_instance_binding:9:2950 2950 2950 25 25 25 25 1184 3802");
        (
            await AsAppAsync(
                Tenant,
                "SELECT NOT EXISTS (SELECT 1 FROM pg_proc AS p, aclexplode(p.proacl) AS acl "
                    + "WHERE p.proname = 'upgrade_agent_instance_binding' AND acl.grantee = 0)"
            )
        )
            .Should()
            .Be(true);
    }

    [Fact]
    public async Task The_New_Tables_Are_Append_Only_Even_For_The_Owner_And_Tenant_Scoped()
    {
        await UpgradeAsync(AdmissionB, "UPGRADE");

        foreach (
            var statement in new[]
            {
                "UPDATE business.employment_relationship_pins SET ref = 'x'",
                "DELETE FROM business.employment_relationship_pins",
                "TRUNCATE business.employment_relationship_pins",
                "UPDATE business.employment_relationship_upgrades SET approved_by = 'x'",
                "DELETE FROM business.employment_relationship_upgrades",
                "TRUNCATE business.employment_relationship_upgrades",
            }
        )
        {
            var asOwner = () => ExecuteAsync("SET ROLE bp_owner; " + statement);
            (await asOwner.Should().ThrowAsync<PostgresException>())
                .Which.MessageText.Should()
                .Contain("append-only");
        }

        var directInsert = () =>
            AsAppAsync(
                Tenant,
                "INSERT INTO business.employment_relationship_upgrades (tenant_id, relationship_id, from_admission_id, to_admission_id, kind, "
                    + $"requested_by, approved_by, change_summary, reversible_until) VALUES (@t, @r, '{AdmissionA}', '{AdmissionB}', 'UPGRADE', "
                    + "'a', 'b', 'a long enough summary', now() + interval '1 day')",
                ("t", Tenant),
                ("r", Relationship)
            );
        (await directInsert.Should().ThrowAsync<PostgresException>())
            .Which.SqlState.Should()
            .Be("42501");

        (
            await AsAppAsync(
                OtherTenant,
                "SELECT (SELECT count(*) FROM business.employment_relationship_pins) "
                    + "+ (SELECT count(*) FROM business.employment_relationship_upgrades)"
            )
        )
            .Should()
            .Be(0L);
    }

    [Fact]
    public async Task The_Migration_Applies_Twice_Without_Error()
    {
        await ApplyPinsAsync();

        (await BoundVersionAsync()).Should().Be("1.0.0");
    }

    [Theory]
    [InlineData("", "founder-1", UpgradeApprover.Founder, "A plain words summary of change")]
    [InlineData(
        "staff-1",
        "customer-1",
        UpgradeApprover.Customer,
        "A plain words summary of change"
    )]
    [InlineData("staff-1", "founder-1", UpgradeApprover.Founder, "short")]
    public async Task The_Service_Refuses_Before_Any_Database_Call(
        string requestedBy,
        string approvedBy,
        UpgradeApprover approver,
        string summary
    )
    {
        var service = new EmploymentUpgradeService("Host=unreachable.invalid");

        var act = () =>
            service.UpgradeAsync(
                new UpgradeRequest(
                    Tenant,
                    Relationship,
                    AdmissionB,
                    requestedBy,
                    approvedBy,
                    approver,
                    summary,
                    []
                ),
                CancellationToken.None
            );

        await act.Should().ThrowAsync<UpgradeRefusedException>();
    }
}

// Implements: work-contracts/WC-191-professional-reply-evidence-recorded-by-the-constitutional-engine.md WC191-R003
// constitutional_basis: C-005, C-023, C-026, C-059
using Npgsql;
using Testcontainers.PostgreSql;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class ConversationReplyEvidencePostgresTests
{
    private const string MigrationFile = "99zzzzzzzz-wc191-01-reply-evidence-work.sql";

    [Fact]
    public async Task TheTriggerListsFinishedPendingRepliesAndClearsThemWhenRecorded()
    {
        await using var fixture = await Fixture.CreateAsync();
        var reply = await fixture.InsertMessageAsync("PROFESSIONAL", "RUNNING");
        var customer = await fixture.InsertMessageAsync("CUSTOMER", "COMPLETED");
        var stopped = await fixture.InsertMessageAsync("PROFESSIONAL", "STOPPED");
        Assert.Equal(0L, await fixture.WorkCountAsync());

        await fixture.ExecuteAsync(
            $"UPDATE business.conversation_messages SET processing_state = 'COMPLETED' WHERE message_id = '{reply}'"
        );
        Assert.Equal(1L, await fixture.WorkCountAsync());
        Assert.Equal(0L, await fixture.WorkCountAsync(customer));
        Assert.Equal(0L, await fixture.WorkCountAsync(stopped));

        await fixture.ExecuteAsync(
            $"UPDATE business.conversation_messages SET evidence_state = 'RECORDED', evidence_record_id = gen_random_uuid() WHERE message_id = '{reply}'"
        );
        Assert.Equal(0L, await fixture.WorkCountAsync());
    }

    [Fact]
    public async Task ClaimingTakesOneEntryWithALeaseThatGrowsAndTheAppRoleCannotReadTheList()
    {
        await using var fixture = await Fixture.CreateAsync();
        var reply = await fixture.InsertMessageAsync("PROFESSIONAL", "COMPLETED");
        await using var app = fixture.App();
        await app.OpenAsync();

        var first = await fixture.ClaimAsync(app);
        Assert.Equal((reply, fixture.Tenant, fixture.Relationship, 1), first);
        Assert.Null(await fixture.ClaimAsync(app));

        await fixture.ExecuteAsync(
            "UPDATE business.conversation_reply_evidence_work SET next_attempt_at = now()"
        );
        Assert.Equal(2, (await fixture.ClaimAsync(app))!.Value.Attempts);
        Assert.True(
            (long)
                (
                    await fixture.ScalarAsync(
                        "SELECT extract(epoch FROM next_attempt_at - now())::bigint FROM business.conversation_reply_evidence_work"
                    )
                )! >= 50
        );

        await using var read = new NpgsqlCommand(
            "SELECT count(*) FROM business.conversation_reply_evidence_work",
            app
        );
        var denied = await Assert.ThrowsAsync<PostgresException>(() => read.ExecuteScalarAsync());
        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, denied.SqlState);
    }

    [Fact]
    public async Task TheDelayDoublesButNeverPassesOneHour()
    {
        await using var fixture = await Fixture.CreateAsync();
        await fixture.InsertMessageAsync("PROFESSIONAL", "COMPLETED");
        await using var app = fixture.App();
        await app.OpenAsync();
        await fixture.ExecuteAsync(
            "UPDATE business.conversation_reply_evidence_work SET attempts = 40"
        );

        await fixture.ClaimAsync(app);

        var seconds = (long)
            (
                await fixture.ScalarAsync(
                    "SELECT extract(epoch FROM next_attempt_at - now())::bigint FROM business.conversation_reply_evidence_work"
                )
            )!;
        Assert.InRange(seconds, 3500, 3600);
    }

    [Fact]
    public async Task OldPendingRepliesAreListedByTheMigrationAndOnlyForTenantsWithConversationWork()
    {
        await using var fixture = await Fixture.CreateAsync(apply: false);
        var old = await fixture.InsertMessageAsync("PROFESSIONAL", "COMPLETED");
        var recorded = await fixture.InsertMessageAsync(
            "PROFESSIONAL",
            "COMPLETED",
            recorded: true
        );
        var otherTenant = Guid.NewGuid();
        await fixture.ExecuteAsync(
            $"""
            INSERT INTO business.conversation_messages
                (message_id, tenant_id, relationship_id, environment, actor, processing_state, evidence_state)
            VALUES (gen_random_uuid(), '{otherTenant}', gen_random_uuid(), 'Demo', 'PROFESSIONAL', 'COMPLETED', 'PENDING')
            """
        );
        await fixture.ApplyAsync();

        Assert.Equal(1L, await fixture.WorkCountAsync(old));
        Assert.Equal(0L, await fixture.WorkCountAsync(recorded));
        Assert.Equal(1L, await fixture.WorkCountAsync());
    }

    [Fact]
    public async Task TheMigrationAppliesTwiceAndDeletingAMessageClearsItsEntry()
    {
        await using var fixture = await Fixture.CreateAsync();
        await fixture.ApplyAsync();
        var reply = await fixture.InsertMessageAsync("PROFESSIONAL", "COMPLETED");
        Assert.Equal(1L, await fixture.WorkCountAsync(reply));

        await fixture.ExecuteAsync(
            $"DELETE FROM business.conversation_messages WHERE message_id = '{reply}'"
        );

        Assert.Equal(0L, await fixture.WorkCountAsync());
    }

    private sealed class Fixture(PostgreSqlContainer postgres, NpgsqlConnection owner)
        : IAsyncDisposable
    {
        public Guid Tenant { get; } = Guid.NewGuid();
        public Guid Relationship { get; } = Guid.NewGuid();

        public NpgsqlConnection App() =>
            new(
                new NpgsqlConnectionStringBuilder(postgres.GetConnectionString())
                {
                    Username = "business_app",
                    Password = "synthetic-reply-evidence",
                    Options = $"-c app.current_tenant_id={Tenant:D}",
                }.ConnectionString
            );

        public static async Task<Fixture> CreateAsync(bool apply = true)
        {
            var postgres = new PostgreSqlBuilder("postgres:16-alpine").Build();
            await postgres.StartAsync();
            var owner = new NpgsqlConnection(postgres.GetConnectionString());
            await owner.OpenAsync();
            var fixture = new Fixture(postgres, owner);
            await fixture.ExecuteAsync(
                """
                CREATE ROLE bp_owner NOBYPASSRLS;
                CREATE ROLE business_app LOGIN PASSWORD 'synthetic-reply-evidence' NOBYPASSRLS;
                CREATE SCHEMA business;
                GRANT USAGE, CREATE ON SCHEMA business TO bp_owner;
                GRANT USAGE ON SCHEMA business TO business_app;
                CREATE TABLE business.conversation_messages (
                    message_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    tenant_id uuid NOT NULL,
                    relationship_id uuid NOT NULL,
                    environment text NOT NULL,
                    actor text NOT NULL,
                    processing_state text NOT NULL,
                    evidence_state text NOT NULL,
                    evidence_record_id uuid
                );
                ALTER TABLE business.conversation_messages OWNER TO bp_owner;
                ALTER TABLE business.conversation_messages ENABLE ROW LEVEL SECURITY;
                ALTER TABLE business.conversation_messages FORCE ROW LEVEL SECURITY;
                CREATE POLICY tenant_isolation ON business.conversation_messages
                    USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid);
                GRANT SELECT, INSERT, UPDATE ON business.conversation_messages TO business_app;
                CREATE TABLE business.conversation_runtime_work (execution_id uuid PRIMARY KEY, tenant_id uuid NOT NULL);
                ALTER TABLE business.conversation_runtime_work OWNER TO bp_owner;
                ALTER TABLE business.conversation_runtime_work ENABLE ROW LEVEL SECURITY;
                ALTER TABLE business.conversation_runtime_work FORCE ROW LEVEL SECURITY;
                CREATE POLICY runtime_work_owner ON business.conversation_runtime_work TO bp_owner USING (true) WITH CHECK (true);
                """
            );
            await fixture.ExecuteAsync(
                $"INSERT INTO business.conversation_runtime_work VALUES (gen_random_uuid(), '{fixture.Tenant}')"
            );
            if (apply)
                await fixture.ApplyAsync();
            return fixture;
        }

        public async Task ApplyAsync()
        {
            var migration = await File.ReadAllTextAsync(
                RepositoryPaths.Resolve($"infrastructure/postgres/init/{MigrationFile}")
            );
            await ExecuteAsync(migration);
            await ExecuteAsync(migration);
        }

        public async Task<Guid> InsertMessageAsync(
            string actor,
            string processingState,
            bool recorded = false
        )
        {
            var id = Guid.NewGuid();
            await ExecuteAsync(
                $"""
                INSERT INTO business.conversation_messages
                    (message_id, tenant_id, relationship_id, environment, actor, processing_state, evidence_state, evidence_record_id)
                VALUES ('{id}', '{Tenant}', '{Relationship}', 'Demo', '{actor}', '{processingState}',
                    '{(recorded ? "RECORDED" : "PENDING")}', {(
                    recorded ? "gen_random_uuid()" : "NULL"
                )})
                """
            );
            return id;
        }

        public async Task<long> WorkCountAsync(Guid? message = null) =>
            (long)
                (
                    await ScalarAsync(
                        message is null
                            ? "SELECT count(*) FROM business.conversation_reply_evidence_work"
                            : $"SELECT count(*) FROM business.conversation_reply_evidence_work WHERE message_id = '{message}'"
                    )
                )!;

        public async Task<(
            Guid MessageId,
            Guid TenantId,
            Guid RelationshipId,
            int Attempts
        )?> ClaimAsync(NpgsqlConnection app)
        {
            await using var command = new NpgsqlCommand(
                "SELECT message_id, tenant_id, relationship_id, attempts FROM business.claim_conversation_reply_evidence_work('Demo')",
                app
            );
            await using var reader = await command.ExecuteReaderAsync();
            return await reader.ReadAsync()
                ? (reader.GetGuid(0), reader.GetGuid(1), reader.GetGuid(2), reader.GetInt32(3))
                : null;
        }

        public async Task ExecuteAsync(string sql)
        {
            await using var command = new NpgsqlCommand(sql, owner);
            await command.ExecuteNonQueryAsync();
        }

        public async Task<object?> ScalarAsync(string sql)
        {
            await using var command = new NpgsqlCommand(sql, owner);
            return await command.ExecuteScalarAsync();
        }

        public async ValueTask DisposeAsync()
        {
            await owner.DisposeAsync();
            await postgres.DisposeAsync();
        }
    }
}

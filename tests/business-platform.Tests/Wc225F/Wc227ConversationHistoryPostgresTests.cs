// Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder direction on H5 (2026-12-25)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Npgsql;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

/// <summary>
/// The history query and the prepared message-references migration against a real PostgreSQL that has the repository's whole init chain applied. They run
/// only when WC227_POSTGRES_CONNECTION is set (the local runner script sets it), and otherwise report themselves as not run, never as passed.
/// </summary>
public sealed class Wc227ConversationHistoryPostgresTests
{
    private static readonly string? Connection = Environment.GetEnvironmentVariable("WC227_POSTGRES_CONNECTION");
    private static readonly string Migration = Path.Combine(
        Environment.GetEnvironmentVariable("GITHUB_WORKSPACE") ?? "/workspace",
        "infrastructure/postgres/prepared/99zzzzzzzz-wc227-06-conversation-message-references.sql"
    );

    private static readonly string? Evidence = Environment.GetEnvironmentVariable("WC227_POSTGRES_EVIDENCE_FILE");

    /// <summary>
    /// xUnit 2 cannot skip at run time, so a test with no database returns at once and says nothing; one that runs appends its name to the evidence file
    /// named by WC227_POSTGRES_EVIDENCE_FILE, and the runner script fails unless all three names are there. "Passed" without a name there means not run.
    /// </summary>
    private static bool Executing(string test)
    {
        if (string.IsNullOrEmpty(Connection))
            return false;
        if (!string.IsNullOrEmpty(Evidence))
            File.AppendAllText(Evidence, test + Environment.NewLine);
        return true;
    }

    private sealed class Factory(string connection) : IDbContextFactory<ConversationStoreDbContext>
    {
        public ConversationStoreDbContext CreateDbContext() =>
            new(new DbContextOptionsBuilder<ConversationStoreDbContext>().UseNpgsql(connection).Options);
    }

    private static async Task<NpgsqlConnection> OpenAsync()
    {
        var connection = new NpgsqlConnection(Connection);
        await connection.OpenAsync();
        return connection;
    }

    private static async Task ExecuteAsync(NpgsqlConnection connection, string sql)
    {
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    private static async Task<bool> HasColumnsAsync(NpgsqlConnection connection)
    {
        await using var command = new NpgsqlCommand(
            "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'business' AND table_name = 'conversation_messages' AND column_name IN ('goal_ref', 'workstream_ref')",
            connection
        );
        return (long)(await command.ExecuteScalarAsync())! == 2;
    }

    private static async Task ApplyMigrationAsync(NpgsqlConnection connection)
    {
        await using var transaction = await connection.BeginTransactionAsync();
        await ExecuteAsync(connection, await File.ReadAllTextAsync(Migration));
        await transaction.CommitAsync();
    }

    private static async Task SeedAsync(Guid tenant, Guid relationship, Guid other, params (long Sequence, string Actor, string Text, Guid Relationship)[] rows)
    {
        var factory = new Factory(Connection!);
        await using var db = factory.CreateDbContext();
        await db.Database.OpenConnectionAsync();
        // The relationship and conversation parents belong to other parts of the schema; this test is about the message rows, so their keys are not enforced here.
        await db.Database.ExecuteSqlRawAsync("SET session_replication_role = replica");
        var conversation = Guid.NewGuid();
        foreach (var row in rows)
            db.Messages.Add(
                new ConversationMessage
                {
                    Environment = "local",
                    TenantId = tenant,
                    RelationshipId = row.Relationship,
                    ConversationId = conversation,
                    Sequence = row.Sequence,
                    Actor = row.Actor,
                    Channel = "WEB",
                    ContentJson = System.Text.Json.JsonSerializer.Serialize(new[] { new { text = row.Text } }),
                    AcceptedAt = DateTimeOffset.UtcNow.AddMinutes(row.Sequence),
                }
            );
        await db.SaveChangesAsync();
    }

    [Fact]
    public async Task TheHistoryQueryRunsAgainstTheRealSchemaWithoutTheMigrationAndTheReferencesSwitchOffByDefault()
    {
        if (!Executing(nameof(TheHistoryQueryRunsAgainstTheRealSchemaWithoutTheMigrationAndTheReferencesSwitchOffByDefault)))
            return;
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var other = Guid.NewGuid();
        await SeedAsync(
            tenant,
            relationship,
            other,
            (1, "CUSTOMER", "Please never discount the signature thali.", relationship),
            (2, "PROFESSIONAL", "Understood, no discount.", relationship),
            (3, "SYSTEM", "a system notice", relationship),
            (4, "CUSTOMER", "someone else's message", other)
        );
        await using var connection = await OpenAsync();
        // The columns are removed first so the first assertions run on the schema as it is today.
        await ExecuteAsync(connection, "ALTER TABLE business.conversation_messages DROP COLUMN IF EXISTS goal_ref, DROP COLUMN IF EXISTS workstream_ref");
        Assert.False(await HasColumnsAsync(connection));

        var withReferencesOn = Wc225Kit.Config((MemorySwitches.ConversationReferences, "true"));
        var before = await new ConversationHistoryReader(new Factory(Connection!), Wc225Kit.Config()).ReadAsync(tenant, relationship, default);
        Assert.Equal(["Please never discount the signature thali.", "Understood, no discount."], before.Select(entry => entry.Text).ToArray());
        Assert.Equal(before[0].Id, before[1].ReplyTo);
        Assert.All(before, entry => Assert.Equal(relationship.ToString(), entry.RelationshipId));

        await Assert.ThrowsAnyAsync<PostgresException>(
            () => new ConversationHistoryReader(new Factory(Connection!), withReferencesOn).ReadAsync(tenant, relationship, default)
        );
    }

    [Fact]
    public async Task TheQuestionLedgerReadsBeyondTheWindowFromTheRealStoreAcrossConversationsWithoutTheMigration()
    {
        if (!Executing(nameof(TheQuestionLedgerReadsBeyondTheWindowFromTheRealStoreAcrossConversationsWithoutTheMigration)))
            return;
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var other = Guid.NewGuid();
        await using (var connection = await OpenAsync())
            await ExecuteAsync(connection, "ALTER TABLE business.conversation_messages DROP COLUMN IF EXISTS goal_ref, DROP COLUMN IF EXISTS workstream_ref");
        await SeedAsync(
            tenant,
            relationship,
            other,
            (1, "PROFESSIONAL", "What monthly budget can you set aside for marketing?", relationship),
            (2, "CUSTOMER", "About 25000 rupees a month.", relationship),
            (3, "PROFESSIONAL", "Another relationship's question?", other)
        );
        var filler = Enumerable
            .Range(4, 120)
            .Select(index => ((long)index, index % 2 == 0 ? "CUSTOMER" : "PROFESSIONAL", $"filler {index}", relationship))
            .ToArray();
        await SeedAsync(tenant, relationship, other, filler);
        var reader = new ConversationHistoryReader(new Factory(Connection!), Wc225Kit.Config());

        var window = await reader.ReadAsync(tenant, relationship, default);
        var ledger = await reader.ReadQuestionsAsync(tenant, relationship, default);

        Assert.DoesNotContain(window, entry => entry.Text.Contains("monthly budget"));
        var question = Assert.Single(ledger.Questions);
        Assert.Equal("What monthly budget can you set aside for marketing?", question.Question);
        Assert.True(question.Answered);
    }

    [Fact]
    public async Task RowsWrittenBeforeTheMigrationReadBackUnchangedWithNoReferencesAfterIt()
    {
        if (!Executing(nameof(RowsWrittenBeforeTheMigrationReadBackUnchangedWithNoReferencesAfterIt)))
            return;
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        await using var connection = await OpenAsync();
        await ExecuteAsync(connection, "ALTER TABLE business.conversation_messages DROP COLUMN IF EXISTS goal_ref, DROP COLUMN IF EXISTS workstream_ref");
        await SeedAsync(tenant, relationship, Guid.NewGuid(), (1, "CUSTOMER", "Written before the upgrade.", relationship), (2, "PROFESSIONAL", "Understood.", relationship));
        var before = await new ConversationHistoryReader(new Factory(Connection!), Wc225Kit.Config()).ReadAsync(tenant, relationship, default);

        await ApplyMigrationAsync(connection);

        var after = await new ConversationHistoryReader(
            new Factory(Connection!),
            Wc225Kit.Config((MemorySwitches.ConversationReferences, "true"))
        ).ReadAsync(tenant, relationship, default);
        Assert.Equal(before.Select(entry => entry.Text), after.Select(entry => entry.Text));
        Assert.All(after, entry => Assert.True(entry.GoalRef is null && entry.WorkstreamRef is null));
    }

    [Fact]
    public async Task ThePreparedMigrationIsReplayableReversibleAndAddsOnlyTwoNullableColumns()
    {
        if (!Executing(nameof(ThePreparedMigrationIsReplayableReversibleAndAddsOnlyTwoNullableColumns)))
            return;
        await using var connection = await OpenAsync();
        await ExecuteAsync(connection, "ALTER TABLE business.conversation_messages DROP COLUMN IF EXISTS goal_ref, DROP COLUMN IF EXISTS workstream_ref");
        await ApplyMigrationAsync(connection);
        await ApplyMigrationAsync(connection);
        Assert.True(await HasColumnsAsync(connection));
        await using var describe = new NpgsqlCommand(
            "SELECT column_name, is_nullable, data_type FROM information_schema.columns WHERE table_schema = 'business' AND table_name = 'conversation_messages' AND column_name IN ('goal_ref', 'workstream_ref') ORDER BY column_name",
            connection
        );
        await using var reader = await describe.ExecuteReaderAsync();
        var found = new List<(string, string, string)>();
        while (await reader.ReadAsync())
            found.Add((reader.GetString(0), reader.GetString(1), reader.GetString(2)));
        Assert.Equal([("goal_ref", "YES", "uuid"), ("workstream_ref", "YES", "character varying")], found);
        await reader.CloseAsync();
        await ExecuteAsync(connection, "ALTER TABLE business.conversation_messages DROP COLUMN goal_ref, DROP COLUMN workstream_ref");
        Assert.False(await HasColumnsAsync(connection));
    }

    [Fact]
    public async Task AfterTheMigrationReferencesAreWrittenOnlyWhereARecordNamesThemAndReadBackAsTheMemoryReadIds()
    {
        if (!Executing(nameof(AfterTheMigrationReferencesAreWrittenOnlyWhereARecordNamesThemAndReadBackAsTheMemoryReadIds)))
            return;
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        await SeedAsync(
            tenant,
            relationship,
            relationship,
            (1, "CUSTOMER", "What should the first month look like?", relationship),
            (2, "PROFESSIONAL", "Start with the profile.", relationship)
        );
        await using var connection = await OpenAsync();
        await ExecuteAsync(connection, "ALTER TABLE business.conversation_messages DROP COLUMN IF EXISTS goal_ref, DROP COLUMN IF EXISTS workstream_ref");
        await ApplyMigrationAsync(connection);

        var factory = new Factory(Connection!);
        await using var db = factory.CreateDbContext();
        var ids = await db.Messages.Where(message => message.TenantId == tenant).Select(message => message.MessageId).ToListAsync();
        var goal = Guid.NewGuid();
        var items = new InMemoryAgentOperationStore();
        await items.InsertAsync(Approved(tenant, relationship, goal, OperationVocabulary.Kinds.Goal, "CUSTOMER_PROFILING"), default);
        var off = new MessageReferenceWriter(items, Wc225Kit.Config());
        Assert.Equal(0, await off.WriteAsync(db, tenant, relationship, "CUSTOMER_PROFILING", ids, default));
        var on = new MessageReferenceWriter(items, Wc225Kit.Config((MemorySwitches.ConversationReferences, "true")));
        Assert.Equal(0, await on.WriteAsync(db, tenant, relationship, "A_SKILL_NO_RECORD_NAMES", ids, default));
        Assert.Equal(2, await on.WriteAsync(db, tenant, relationship, "CUSTOMER_PROFILING", ids, default));
        Assert.Equal(0, await on.WriteAsync(db, tenant, relationship, "CUSTOMER_PROFILING", ids, default));

        var read = await new ConversationHistoryReader(factory, Wc225Kit.Config((MemorySwitches.ConversationReferences, "true"))).ReadAsync(tenant, relationship, default);
        var expected = ContextReadService.IdOf(ContextKinds.Goals, goal.ToString("N"));
        Assert.All(read, entry => Assert.Equal(expected, entry.GoalRef));
        Assert.All(read, entry => Assert.Null(entry.WorkstreamRef));
        var withoutSwitch = await new ConversationHistoryReader(factory, Wc225Kit.Config()).ReadAsync(tenant, relationship, default);
        Assert.All(withoutSwitch, entry => Assert.Null(entry.GoalRef));
        await ExecuteAsync(connection, "ALTER TABLE business.conversation_messages DROP COLUMN goal_ref, DROP COLUMN workstream_ref");
    }

    private static OperationItem Approved(Guid tenant, Guid relationship, Guid id, string kind, string skillId) =>
        new(
            tenant,
            relationship,
            id,
            kind,
            null,
            null,
            null,
            "item",
            null,
            null,
            null,
            OperationVocabulary.States.Approved,
            OperationVocabulary.AuthorStates.ApprovedVersion,
            1,
            1,
            OperationVocabulary.Origins.Customer,
            null,
            null,
            null,
            null,
            null,
            System.Text.Json.JsonSerializer.SerializeToElement(new Dictionary<string, string> { ["skillId"] = skillId }),
            DateTimeOffset.UtcNow,
            DateTimeOffset.UtcNow,
            "test"
        );
}

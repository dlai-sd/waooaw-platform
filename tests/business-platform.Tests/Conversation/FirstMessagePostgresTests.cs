// Implements: work-contracts/WC-182-demo-walk-3-defects.md WC182-D3
// constitutional_basis: C-005, C-023, C-026, C-059

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Infrastructure;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

/// <summary>
/// The Demo defect: a Trial customer's first message failed with 23503 on conversation_events_conversation_fk, because EF
/// did not know that events and messages belong to a conversation and could insert them before it. Unit tests use an
/// in-memory database, which has no foreign keys, so this runs the real init chain.
/// </summary>
public sealed class FirstMessagePostgresTests : IAsyncLifetime
{
    private const string AgentType = "DIGITAL_MARKETING_LOCAL_SERVICE";
    private Testcontainers.PostgreSql.PostgreSqlContainer? _postgres;
    private string _connectionString = string.Empty;

    public async Task InitializeAsync()
    {
        var initDirectory = Path.GetDirectoryName(
            RepositoryPaths.Resolve("infrastructure/postgres/init/01-schemas.sql")
        )!;
        _postgres = new Testcontainers.PostgreSql.PostgreSqlBuilder("pgvector/pgvector:pg16")
            .WithDatabase("waooaw")
            .WithUsername("waooaw")
            .WithPassword(Guid.NewGuid().ToString("N"))
            .WithResourceMapping(new DirectoryInfo(initDirectory), "/docker-entrypoint-initdb.d")
            .Build();
        await _postgres.StartAsync();
        _connectionString = _postgres.GetConnectionString();
    }

    public async Task DisposeAsync()
    {
        if (_postgres is not null)
            await _postgres.DisposeAsync();
    }

    private ConversationStoreDbContext Conversations() =>
        new(
            new DbContextOptionsBuilder<ConversationStoreDbContext>()
                .UseNpgsql(_connectionString)
                .Options
        );

    private async Task<(Guid Tenant, Guid Relationship)> SeedRelationshipAsync()
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        await using var db = new EmploymentRelationshipDbContext(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(_connectionString)
                .Options
        );
        db.EmploymentRelationships.Add(
            new EmploymentRelationship
            {
                TenantId = tenant,
                RelationshipId = relationship,
                AgentInstanceId = Guid.NewGuid(),
                ProfessionalType = AgentType,
                State = EmploymentRelationshipState.TrialActive,
                AuthoritySnapshotId = Guid.NewGuid(),
            }
        );
        await db.SaveChangesAsync();
        return (tenant, relationship);
    }

    private static ConversationEvent AcceptedEvent(
        ConversationProjection conversation,
        Guid message,
        long sequence
    ) =>
        new()
        {
            TenantId = conversation.TenantId,
            ConversationId = conversation.ConversationId,
            RelationshipId = conversation.RelationshipId,
            Sequence = sequence,
            EventType = "message.accepted",
            MessageId = message,
            DataJson = JsonSerializer.Serialize(new { accepted = true }),
        };

    [Fact]
    public async Task AFirstMessageToANewConversationSavesTheConversationBeforeItsMessageAndEvent()
    {
        var (tenant, relationship) = await SeedRelationshipAsync();
        await using var db = Conversations();
        var conversation = new ConversationProjection
        {
            Environment = "demo",
            TenantId = tenant,
            RelationshipId = relationship,
            NextMessageSequence = 2,
            NextEventSequence = 2,
        };
        var message = new ConversationMessage
        {
            Environment = "demo",
            TenantId = tenant,
            RelationshipId = relationship,
            ConversationId = conversation.ConversationId,
            Sequence = 1,
            SkillId = "CUSTOMER_PROFILING",
            ContentJson =
                """[{"schemaVersion":"1.0","blockType":"TEXT","text":"hello","language":"en-IN"}]""",
        };
        // The same order the send path uses: the new conversation first, then what belongs to it.
        db.Conversations.Add(conversation);
        db.Messages.Add(message);
        db.Events.Add(AcceptedEvent(conversation, message.MessageId, 1));

        await db.SaveChangesAsync();

        await using var read = Conversations();
        Assert.Equal(1, await read.Conversations.CountAsync(value => value.TenantId == tenant));
        Assert.Equal(1, await read.Messages.CountAsync(value => value.TenantId == tenant));
        Assert.Equal(1, await read.Events.CountAsync(value => value.TenantId == tenant));
    }

    [Fact]
    public async Task AMessageForAConversationThatDoesNotExistIsStillRefusedByTheDatabase()
    {
        var (tenant, relationship) = await SeedRelationshipAsync();
        await using var db = Conversations();
        db.Messages.Add(
            new ConversationMessage
            {
                Environment = "demo",
                TenantId = tenant,
                RelationshipId = relationship,
                ConversationId = Guid.NewGuid(),
                Sequence = 1,
                SkillId = "CUSTOMER_PROFILING",
                ContentJson = "[]",
            }
        );

        await Assert.ThrowsAsync<DbUpdateException>(() => db.SaveChangesAsync());
    }
}

// Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); finding H1
// Constitutional basis: C-059 (Implementation Traceability)

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc227ConversationHistoryTests
{
    private sealed class FakeReader(Exception? failure = null) : IConversationHistoryReader
    {
        public List<(Guid Tenant, Guid Relationship)> Asked { get; } = [];

        public Task<IReadOnlyList<SnapshotExchange>> ReadAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        )
        {
            Asked.Add((tenantId, relationshipId));
            if (failure is not null)
                throw failure;
            return Task.FromResult<IReadOnlyList<SnapshotExchange>>(
                [
                    new SnapshotExchange(
                        "m1",
                        1,
                        "CUSTOMER",
                        Wc225Kit.Now,
                        "I will not discount the thali",
                        relationshipId.ToString(),
                        null,
                        null,
                        null,
                        null
                    ),
                ]
            );
        }
    }

    private static async Task<ContextSnapshot?> BuildAsync(
        FakeReader reader,
        IConfiguration configuration
    )
    {
        var read = await Wc225Kit.ReaderAsync((Wc225Kit.TenantA, Wc225Kit.Rel1, "a1", Wc225Kit.Now));
        var builder = new ContextSnapshotBuilder(
            read,
            configuration,
            new Wc225Clock(Wc225Kit.Now),
            history: reader
        );
        return await builder.BuildAsync(Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1), default);
    }

    [Fact]
    public async Task TheHistorySwitchIsOffByDefaultSoNoConversationLeavesTheStore()
    {
        var reader = new FakeReader();
        var snapshot = await BuildAsync(reader, Wc225Kit.BothOn());

        Assert.NotNull(snapshot);
        Assert.Null(snapshot.Conversation);
        Assert.Empty(reader.Asked);
    }

    [Fact]
    public async Task WithTheSwitchOnOnlyTheMandatesTenantAndRelationshipAreRead()
    {
        var reader = new FakeReader();
        var snapshot = await BuildAsync(
            reader,
            Wc225Kit.Config(
                (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
                ("SkillEngine:ContextReadEnabled", "true"),
                (MemorySwitches.ConversationHistory, "true")
            )
        );

        Assert.Equal([(Wc225Kit.TenantA, Wc225Kit.Rel1)], reader.Asked);
        Assert.NotNull(snapshot?.Conversation);
        Assert.Equal(Wc225Kit.Now, snapshot.Conversation.GeneratedAt);
        Assert.All(
            snapshot.Conversation.Entries,
            entry => Assert.Equal(Wc225Kit.Rel1.ToString(), entry.RelationshipId)
        );
    }

    [Fact]
    public async Task AFailedHistoryReadLeavesOutTheSectionAndKeepsTheRestOfTheSnapshot()
    {
        var snapshot = await BuildAsync(
            new FakeReader(new InvalidOperationException("store down")),
            Wc225Kit.Config(
                (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
                ("SkillEngine:ContextReadEnabled", "true"),
                (MemorySwitches.ConversationHistory, "true")
            )
        );

        Assert.NotNull(snapshot);
        Assert.Null(snapshot.Conversation);
        Assert.NotEmpty(snapshot.Kinds);
    }

    private static ConversationMessage Row(
        long sequence,
        string actor,
        string text,
        Guid conversation,
        string? conclusion = null
    ) =>
        new()
        {
            Sequence = sequence,
            Actor = actor,
            ConversationId = conversation,
            RelationshipId = Wc225Kit.Rel1,
            TenantId = Wc225Kit.TenantA,
            ContentJson = $"[{{\"text\":{System.Text.Json.JsonSerializer.Serialize(text)}}}]",
            ConclusionJson = conclusion,
            AcceptedAt = Wc225Kit.Now.AddMinutes(sequence),
        };

    [Fact]
    public void MappingKeepsTheOriginalWordingLinksAnAnswerToItsQuestionAndBoundsTheTotal()
    {
        var conversation = Guid.NewGuid();
        var rows = new[]
        {
            Row(1, "CUSTOMER", "Is a free meal for a review fine?", conversation),
            Row(
                2,
                "PROFESSIONAL",
                "I would not offer that.",
                conversation,
                "{\"recommendation\":\"Do not offer a free meal\",\"openItems\":[\"owner view on discounts\"]}"
            ),
            Row(3, "CUSTOMER", new string('x', 5000), conversation),
        };

        var mapped = ConversationHistoryReader.Map(rows);

        Assert.Equal("Is a free meal for a review fine?", mapped[0].Text);
        Assert.Equal(mapped[0].Id, mapped[1].ReplyTo);
        Assert.Null(mapped[0].ReplyTo);
        Assert.Equal("Do not offer a free meal", mapped[1].Conclusion?.Recommendation);
        Assert.Equal("owner view on discounts", mapped[1].Conclusion?.OpenItems);
        Assert.Equal(ConversationHistoryReader.MaximumTextCharacters, mapped[2].Text.Length);
        Assert.True(mapped.Sum(item => item.Text.Length) <= ConversationHistoryReader.MaximumTotalCharacters);
    }

    [Fact]
    public void AMessageWithNoTextIsNotConversation()
    {
        var mapped = ConversationHistoryReader.Map([Row(1, "CUSTOMER", "", Guid.NewGuid())]);

        Assert.Empty(mapped);
    }
}

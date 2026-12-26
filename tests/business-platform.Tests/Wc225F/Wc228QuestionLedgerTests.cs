// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R004 and WC228-R005 (A4 and A5: an answered question stays answered outside the served window)
// Constitutional basis: C-059 (Implementation Traceability)

using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc228QuestionLedgerTests
{
    private static ConversationMessage Stored(
        Guid tenant,
        Guid relationship,
        long sequence,
        string actor,
        string text,
        Guid conversation
    ) =>
        new()
        {
            Sequence = sequence,
            Actor = actor,
            ConversationId = conversation,
            RelationshipId = relationship,
            TenantId = tenant,
            ContentJson = $"[{{\"text\":{System.Text.Json.JsonSerializer.Serialize(text)}}}]",
            AcceptedAt = Wc225Kit.Now.AddMinutes(sequence),
        };

    [Fact]
    public async Task AnAnsweredQuestionOutsideTheRecentWindowIsStillServedAsAnsweredAcrossConversations()
    {
        var factory = new ConversationFitnessDbFactory($"asked-{Guid.NewGuid()}");
        var first = Guid.NewGuid();
        var second = Guid.NewGuid();
        await using (var db = factory.CreateDbContext())
        {
            db.Messages.Add(
                Stored(
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel1,
                    1,
                    "PROFESSIONAL",
                    "What monthly budget can you set aside for marketing?",
                    first
                )
            );
            db.Messages.Add(
                Stored(
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel1,
                    2,
                    "CUSTOMER",
                    "About 25000 rupees a month.",
                    first
                )
            );
            for (var index = 3; index < 130; index++)
                db.Messages.Add(
                    Stored(
                        Wc225Kit.TenantA,
                        Wc225Kit.Rel1,
                        index,
                        index % 2 == 0 ? "CUSTOMER" : "PROFESSIONAL",
                        $"filler {index}",
                        second
                    )
                );
            await db.SaveChangesAsync();
        }
        var reader = new ConversationHistoryReader(factory);

        var window = await reader.ReadAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default);
        var ledger = await reader.ReadQuestionsAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default);

        Assert.DoesNotContain(window, entry => entry.Text.Contains("monthly budget"));
        var question = Assert.Single(ledger.Questions);
        Assert.Equal("What monthly budget can you set aside for marketing?", question.Question);
        Assert.True(question.Answered);
        Assert.Null(ledger.CoveredFrom);
    }

    [Fact]
    public async Task OnlyThisTenantsAndRelationshipsQuestionsAreServed()
    {
        var factory = new ConversationFitnessDbFactory($"asked-{Guid.NewGuid()}");
        await using (var db = factory.CreateDbContext())
        {
            db.Messages.AddRange(
                Stored(
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel1,
                    1,
                    "PROFESSIONAL",
                    "Mine: do you have a website?",
                    Guid.NewGuid()
                ),
                Stored(
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel2,
                    1,
                    "PROFESSIONAL",
                    "Other relationship: what is your secret figure?",
                    Guid.NewGuid()
                ),
                Stored(
                    Wc225Kit.TenantB,
                    Wc225Kit.Rel1,
                    1,
                    "PROFESSIONAL",
                    "Other tenant: what is your brand?",
                    Guid.NewGuid()
                )
            );
            await db.SaveChangesAsync();
        }

        var ledger = await new ConversationHistoryReader(factory).ReadQuestionsAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            default
        );

        var question = Assert.Single(ledger.Questions);
        Assert.Equal("Mine: do you have a website?", question.Question);
        Assert.False(question.Answered);
    }

    [Fact]
    public void AQuestionWithNoOwnerMessageAfterItIsUnansweredAndOnlyQuestionSentencesAreKept()
    {
        var conversation = Guid.NewGuid();
        var rows = new[]
        {
            Stored(Wc225Kit.TenantA, Wc225Kit.Rel1, 1, "CUSTOMER", "Hello", conversation),
            Stored(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                2,
                "PROFESSIONAL",
                "Good start. Which channel do you use today? And your hours?",
                conversation
            ),
            Stored(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                3,
                "PROFESSIONAL",
                "No question here.",
                conversation
            ),
        };

        var ledger = ConversationHistoryReader.QuestionsOf(rows, truncated: false);

        Assert.Equal(
            ["Which channel do you use today?", "And your hours?"],
            ledger.Questions.Select(item => item.Question).ToArray()
        );
        Assert.All(ledger.Questions, item => Assert.False(item.Answered));
    }

    [Fact]
    public void WhenTheScanStopsBeforeTheFirstMessageTheLedgerSaysHowFarBackItReaches()
    {
        var conversation = Guid.NewGuid();
        var rows = new[]
        {
            Stored(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                5,
                "PROFESSIONAL",
                "Any website?",
                conversation
            ),
            Stored(Wc225Kit.TenantA, Wc225Kit.Rel1, 6, "CUSTOMER", "yes", conversation),
        };

        var truncated = ConversationHistoryReader.QuestionsOf(rows, truncated: true);
        var complete = ConversationHistoryReader.QuestionsOf(rows, truncated: false);

        Assert.Equal(Wc225Kit.Now.AddMinutes(5), truncated.CoveredFrom);
        Assert.Null(complete.CoveredFrom);
    }

    [Fact]
    public void TheQuestionsAreBoundedAndTheNewestAreKept()
    {
        var conversation = Guid.NewGuid();
        var rows = Enumerable
            .Range(1, ConversationHistoryReader.MaximumQuestions + 10)
            .Select(index =>
                Stored(
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel1,
                    index,
                    "PROFESSIONAL",
                    $"Question number {index}?",
                    conversation
                )
            )
            .ToArray();

        var ledger = ConversationHistoryReader.QuestionsOf(rows, truncated: false);

        Assert.Equal(ConversationHistoryReader.MaximumQuestions, ledger.Questions.Count);
        Assert.Equal(
            $"Question number {ConversationHistoryReader.MaximumQuestions + 10}?",
            ledger.Questions[^1].Question
        );
    }
}

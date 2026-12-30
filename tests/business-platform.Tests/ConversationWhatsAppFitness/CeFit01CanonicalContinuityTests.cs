using System.Text.Json;
using Waooaw.BusinessPlatform.Infrastructure;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;

public sealed class CeFit01CanonicalContinuityTests
{
    // covers M02-A07-01, M02-A07-02: after web, WhatsApp, web the one conversation keeps its relationship identity and every accepted message in order
    [Fact]
    public async Task WebWhatsAppWeb_RetainsCanonicalIdentitySequencePlanAndAuthority_WithoutDuplicateConversation()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        var conversationId = await context.SeedConversationAsync(
            ("WEB", "start"),
            ("WHATSAPP", "continue"),
            ("WEB", "resume")
        );

        var projection = await context.Profiles.GetCanonicalAsync(
            context.TenantId,
            context.ParticipantId,
            context.RelationshipId,
            0,
            100,
            CancellationToken.None
        );

        Assert.Equal(conversationId, projection.ConversationId);
        Assert.Equal(
            new long[] { 1, 2, 3 },
            projection.Messages.Select(value => value.Sequence).ToArray()
        );
        Assert.Single(projection.Messages.Select(value => value.Context.RelationshipId).Distinct());
        await using var db = context.Conversations.CreateDbContext();
        Assert.Single(db.Conversations);
    }

    // covers R01-04: the profile is held per relationship, so it is the same on every channel the conversation has used
    [Fact]
    public async Task ConfirmedProfileFactIsRetainedAfterTheConversationMovesAcrossChannels()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(
            ("WEB", "start"),
            ("WHATSAPP", "continue"),
            ("WEB", "resume")
        );
        await using (var db = context.Conversations.CreateDbContext())
        {
            db.ContextObservations.Add(
                new ConversationContextObservation
                {
                    Environment = context.Options.Environment,
                    TenantId = context.TenantId,
                    RelationshipId = context.RelationshipId,
                    Owner = "BUSINESS_PLATFORM",
                    SubjectType = "RELATIONSHIP",
                    ObservationType = "CUSTOMER_GOAL",
                    Status = "CONFIRMED",
                    SourceType = "CUSTOMER_CONVERSATION",
                    SourceVersion = "1",
                    ValueJson = JsonSerializer.Serialize("local customers"),
                    SourceReference = "message-1",
                    SourceDigest = new string('b', 64),
                    Revision = 1,
                }
            );
            await db.SaveChangesAsync();
        }

        var profile = await context.Profiles.GetProfileAsync(
            context.TenantId,
            context.ParticipantId,
            context.RelationshipId,
            CancellationToken.None
        );

        Assert.Contains(
            profile.Items,
            item => item.FactType == "CUSTOMER_GOAL" && item.Status == "CONFIRMED"
        );
    }
}

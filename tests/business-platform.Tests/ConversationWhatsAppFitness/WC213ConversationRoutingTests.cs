// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R060, WC213-R061
// Constitutional basis: C-001, C-049, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Tests.Conversation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;

public sealed class Wc213ConversationRoutingTests
{
    private sealed class FakeRouter(bool enabled, string? choice) : IConversationSkillRouter
    {
        public bool Enabled { get; } = enabled;
        public List<ConversationRoutingRequest> Requests { get; } = [];

        public Task<string?> ChooseAsync(
            ConversationRoutingRequest request,
            CancellationToken cancellationToken
        )
        {
            Requests.Add(request);
            return Task.FromResult(choice);
        }
    }

    private static async Task<(
        ConversationService Service,
        Wc120FitnessContext Context
    )> CreateAsync(IConversationSkillRouter? router, params string[] skills)
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await using (var db = context.Relationships.CreateDbContext())
        {
            foreach (var skill in skills)
                db.RelationshipSkillConfigurations.Add(
                    new RelationshipSkillConfiguration
                    {
                        TenantId = context.TenantId,
                        RelationshipId = context.RelationshipId,
                        SkillId = skill,
                        SkillVersion = "1.0",
                        Status = "ACCEPTED",
                        AuthorityState = "GRANTED",
                    }
                );
            await db.SaveChangesAsync();
        }
        var service = new ConversationService(
            context.Conversations,
            context.Relationships,
            new ConversationConstitutionalGatewayStub(),
            new ConversationExecutionGatewayStub(),
            new OperationalMandateResolverStub(),
            new ConversationCursorCodec(
                Microsoft.Extensions.Options.Options.Create(
                    new ConversationCursorOptions
                    {
                        HmacKey = "wc213-routing-test-key-at-least-32-characters", // gitleaks:allow
                    }
                )
            ),
            context.StopFence,
            context.Profiles,
            Microsoft.Extensions.Options.Options.Create(context.Options),
            skillRouter: router
        );
        return (service, context);
    }

    private static Task<string> Resolve(ConversationService service, Wc120FitnessContext context) =>
        service.ResolveChannelSkillAsync(
            context.TenantId,
            context.ParticipantId,
            context.RelationshipId,
            CancellationToken.None
        );

    [Fact]
    public async Task WithTheFlagOffSeveralPinnedSkillsStillRequireASelectionAndNoRouterIsAsked()
    {
        var router = new FakeRouter(enabled: false, choice: "SKILL_TWO");
        var (service, context) = await CreateAsync(router, "SKILL_ONE", "SKILL_TWO");

        var error = await Assert.ThrowsAsync<ConversationContextConflictException>(() =>
            Resolve(service, context)
        );

        Assert.Equal("CONVERSATION_SKILL_SELECTION_REQUIRED", error.Message);
        Assert.Empty(router.Requests);
    }

    [Fact]
    public async Task WithNoRouterRegisteredTheBehaviourIsUnchanged()
    {
        var (service, context) = await CreateAsync(null, "SKILL_ONE", "SKILL_TWO");

        await Assert.ThrowsAsync<ConversationContextConflictException>(() =>
            Resolve(service, context)
        );
    }

    [Fact]
    public async Task WithTheFlagOnSeveralPinnedSkillsUseTheRoutersChoiceAndNeverRaiseASelection()
    {
        var router = new FakeRouter(enabled: true, choice: "SKILL_TWO");
        var (service, context) = await CreateAsync(router, "SKILL_ONE", "SKILL_TWO");

        Assert.Equal("SKILL_TWO", await Resolve(service, context));

        var request = Assert.Single(router.Requests);
        Assert.Equal(new[] { "SKILL_ONE", "SKILL_TWO" }, request.PinnedSkills.Order().ToArray());
    }

    [Fact]
    public async Task ARouterChoiceOutsideThePinnedSetIsNeverUsed()
    {
        var router = new FakeRouter(enabled: true, choice: "SKILL_NOT_IN_THE_PLAN");
        var (service, context) = await CreateAsync(router, "SKILL_ONE", "SKILL_TWO");

        await Assert.ThrowsAsync<ConversationContextConflictException>(() =>
            Resolve(service, context)
        );
    }

    [Fact]
    public async Task ASingleSkillNeedsNoRouter()
    {
        var router = new FakeRouter(enabled: true, choice: "SKILL_TWO");
        var (service, context) = await CreateAsync(router, "SKILL_ONE");

        Assert.Equal("SKILL_ONE", await Resolve(service, context));
        Assert.Empty(router.Requests);
    }

    [Fact]
    public async Task AStoppedRelationshipGetsNoRoutingDecision()
    {
        var router = new FakeRouter(enabled: true, choice: "SKILL_ONE");
        var (service, context) = await CreateAsync(router, "SKILL_ONE", "SKILL_TWO");
        await using (var db = context.Relationships.CreateDbContext())
        {
            var relationship = await db.EmploymentRelationships.SingleAsync();
            relationship.State = EmploymentRelationshipState.StoppedEmergency;
            await db.SaveChangesAsync();
        }

        await Assert.ThrowsAsync<ConversationStoppedException>(() => Resolve(service, context));

        Assert.Empty(router.Requests);
    }

    [Fact]
    public async Task TheDefaultRouterKeepsTheSkillSheLastSpokeToAndOtherwiseTakesTheFirstPinned()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["SkillEngine:ConversationLayerEnabled"] = "true",
                }
            )
            .Build();
        var router = new ConfigurationConversationSkillRouter(configuration);
        var pinned = new[] { "SKILL_ONE", "SKILL_TWO" };

        Assert.True(router.Enabled);
        Assert.Equal(
            "SKILL_TWO",
            await router.ChooseAsync(
                new ConversationRoutingRequest(Guid.NewGuid(), Guid.NewGuid(), pinned, "SKILL_TWO"),
                default
            )
        );
        Assert.Equal(
            "SKILL_ONE",
            await router.ChooseAsync(
                new ConversationRoutingRequest(Guid.NewGuid(), Guid.NewGuid(), pinned, "GONE"),
                default
            )
        );
        Assert.False(
            new ConfigurationConversationSkillRouter(new ConfigurationBuilder().Build()).Enabled
        );
    }
}

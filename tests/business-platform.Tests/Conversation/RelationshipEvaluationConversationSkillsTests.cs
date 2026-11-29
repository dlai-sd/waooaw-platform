// Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md C.3
// constitutional_basis: C-023, C-049, C-059, C-063, ADR-059

using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class RelationshipEvaluationConversationSkillsTests
{
    [Fact]
    public async Task ATrialListsTheDerivedSkillAsAConversationSkillAndKeepsSkillsToCustomerDecisions()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();

        var projection = await Read(fixture, fixture.Catalogue);

        var skill = Assert.Single(projection.ConversationSkills);
        Assert.Equal("CUSTOMER_PROFILING", skill.SkillId);
        Assert.Equal("1.0.0", skill.SkillVersion);
        Assert.Equal("TRIAL_ADVISORY_DEFAULT", skill.Basis);
        Assert.Null(projection.ConversationSkillsReason);
        Assert.Empty(projection.Skills);
    }

    [Fact]
    public async Task ATrialThatCannotTakeMessagesSaysWhyWithAReasonCode()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions { TrialExpiresAt = DateTimeOffset.UtcNow.AddMinutes(-1) }
        );

        var projection = await Read(fixture, fixture.Catalogue);

        Assert.Empty(projection.ConversationSkills);
        Assert.Equal(ConversationSkillReason.TrialExpired, projection.ConversationSkillsReason);
    }

    [Fact]
    public async Task AHireListsOnlySkillsTheCustomerAccepted()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions { State = EmploymentRelationshipState.Active }
        );
        var empty = await Read(fixture, fixture.Catalogue);
        await using (var seed = fixture.Factory.CreateDbContext())
        {
            seed.RelationshipSkillConfigurations.Add(
                new RelationshipSkillConfiguration
                {
                    TenantId = fixture.TenantId,
                    RelationshipId = fixture.RelationshipId,
                    SkillId = "CONTENT_STRATEGY_AND_CALENDAR",
                    SkillVersion = "1.0.0",
                    AuthorityState = "GRANTED",
                    Status = "ACCEPTED",
                }
            );
            await seed.SaveChangesAsync();
        }

        var accepted = await Read(fixture, fixture.Catalogue);

        Assert.Empty(empty.ConversationSkills);
        Assert.Equal(ConversationSkillReason.NoAcceptedSkill, empty.ConversationSkillsReason);
        var skill = Assert.Single(accepted.ConversationSkills);
        Assert.Equal("CONTENT_STRATEGY_AND_CALENDAR", skill.SkillId);
        Assert.Equal("CUSTOMER_ACCEPTED", skill.Basis);
        Assert.Null(accepted.ConversationSkillsReason);
        Assert.Single(accepted.Skills);
    }

    [Fact]
    public async Task WithoutTheCatalogueOnlyCustomerAcceptedSkillsAreListed()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();

        var projection = await Read(fixture, null);

        Assert.Empty(projection.ConversationSkills);
        Assert.Equal(ConversationSkillReason.NoAcceptedSkill, projection.ConversationSkillsReason);
    }

    private static async Task<RelationshipEvaluationProjection> Read(
        TrialConversationFixture fixture,
        ConversationSkillCatalogue? catalogue
    )
    {
        var context = new DefaultHttpContext();
        context.Items[TenantIsolationMiddleware.TenantIdItemKey] = fixture.TenantId.ToString();
        var controller = new RelationshipEvaluationController(fixture.Factory, catalogue)
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };
        var result = Assert.IsType<OkObjectResult>(
            await controller.GetAsync(fixture.RelationshipId, CancellationToken.None)
        );
        return Assert.IsType<RelationshipEvaluationProjection>(result.Value);
    }
}

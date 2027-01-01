// Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md C.4, C.5, fitness F8
// constitutional_basis: C-023, C-049, C-059, C-063, ADR-059

using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class TrialAdvisoryMandateTests
{
    [Fact]
    public async Task ATrialMandateCarriesAdvisoryActionsOnlyAndFabricatesNoCustomerAct()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        var key = Guid.NewGuid();
        var evidenceId = Guid.NewGuid();

        var mandate = await Resolve(fixture, key, evidenceId, "CUSTOMER_PROFILING");

        Assert.Equal("TRIAL", mandate.EngagementMode);
        Assert.Equal("TRIAL_ACTIVE", mandate.RelationshipLifecycle);
        Assert.Equal(new[] { "PRESENT_PROFILE_PROPOSAL" }, mandate.PermittedActions);
        Assert.Equal(new[] { "UNDECLARED_ACTION" }, mandate.Exclusions);
        Assert.Null(mandate.ConversationOperation);
        Assert.False(mandate.Stopped);
        Assert.Equal($"ce-decision:{evidenceId:D}", mandate.ConstitutionalDecisionRef);
        Assert.Equal($"ce-evidence:{evidenceId:D}", mandate.ConstitutionalEvidenceRef);
        Assert.Equal(
            OperationalMandateResolver.TrialAdvisoryProfileDigest,
            mandate.CustomerContractDigest
        );
        Assert.Contains("TRIAL_ADVISORY", mandate.BudgetAllowanceRef, StringComparison.Ordinal);
        Assert.StartsWith(
            "trial-binding:",
            Assert.Single(mandate.ApprovalRefs),
            StringComparison.Ordinal
        );
        Assert.All(
            new[]
            {
                mandate.ContextRevision,
                mandate.ConfigurationRevision,
                mandate.GoalRevision,
                mandate.DecisionSpaceRevision,
            },
            revision =>
                Assert.Equal(OperationalMandateResolver.TrialAdvisoryProfileRevision, revision)
        );

        await using var db = fixture.Factory.CreateDbContext();
        var snapshot = await db.OperationalMandateSnapshots.SingleAsync();
        Assert.Equal(Guid.Empty, snapshot.ContractId);
        Assert.Equal(Guid.Empty, snapshot.DecisionSpaceSnapshotId);
        Assert.Equal(evidenceId, snapshot.ConstitutionalEvidenceId);
        Assert.Empty(await db.ContractAcceptances.ToListAsync());
        Assert.Empty(await db.DecisionSpaceSnapshots.ToListAsync());
        Assert.Empty(await db.RelationshipGoals.ToListAsync());
        Assert.Empty(await db.RelationshipGoalDecisions.ToListAsync());
        Assert.Empty(await db.RelationshipSkillConfigurations.ToListAsync());
        Assert.Empty(await db.RelationshipSkillDecisions.ToListAsync());
    }

    [Fact]
    public async Task AReplayReturnsTheSameMandateAndTheIngestionResolverValidatesItWithoutTheCatalogue()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        var key = Guid.NewGuid();
        var evidenceId = Guid.NewGuid();
        var first = await Resolve(fixture, key, evidenceId, "CUSTOMER_PROFILING");

        var replay = await Resolve(fixture, key, Guid.NewGuid(), "CUSTOMER_PROFILING");
        await using var db = fixture.Factory.CreateDbContext();
        var validated = await new OperationalMandateResolver(fixture.Factory).ValidateExistingAsync(
            db,
            fixture.TenantId,
            fixture.ParticipantId,
            fixture.RelationshipId,
            key,
            evidenceId,
            "CUSTOMER_PROFILING",
            "Tell me about my business",
            CancellationToken.None
        );

        Assert.Equal(first.MandateDigest, replay.MandateDigest);
        Assert.Equal(first.MandateDigest, validated.MandateDigest);
        Assert.Single(await db.OperationalMandateSnapshots.ToListAsync());
    }

    [Fact]
    public async Task TrialCannotTakeEffectASkillWithAToolIsRefusedAndNoMandateExists()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();

        var withTool = await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(
                fixture,
                Guid.NewGuid(),
                Guid.NewGuid(),
                TrialConversationFixture.MarketResearch
            )
        );
        Assert.Equal(ConversationRefusalReason.TrialSkillUnavailable, withTool.Reason);
        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(fixture, Guid.NewGuid(), Guid.NewGuid(), "CONTENT_STRATEGY_AND_CALENDAR")
        );

        await using var db = fixture.Factory.CreateDbContext();
        Assert.Empty(await db.OperationalMandateSnapshots.ToListAsync());
    }

    [Fact]
    public async Task ATrialMandateForASkillThatDeclaresAModelOperationCarriesNoOperation()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();

        var mandate = await Resolve(fixture, Guid.NewGuid(), Guid.NewGuid(), "CUSTOMER_PROFILING");

        Assert.Null(mandate.ConversationOperation);
    }

    [Fact]
    public async Task AMissingConstitutionalDecisionIsRefused()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();

        var failure = await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(fixture, Guid.NewGuid(), Guid.Empty, "CUSTOMER_PROFILING")
        );
        Assert.Equal(ConversationRefusalReason.EvidenceMissing, failure.Reason);

        await using var db = fixture.Factory.CreateDbContext();
        Assert.Empty(await db.OperationalMandateSnapshots.ToListAsync());
    }

    [Fact]
    public async Task R003_AHireWithoutAVerifiedGoalReceivesTheAdviceOnlyProfileForTheProfilingSkillOnly()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions
            {
                State = EmploymentRelationshipState.Active,
                TrialStatus = "CONVERTED",
            }
        );

        var mandate = await Resolve(fixture, Guid.NewGuid(), Guid.NewGuid(), "CUSTOMER_PROFILING");

        Assert.Equal("LIVE", mandate.EngagementMode);
        Assert.Equal("ACTIVE", mandate.RelationshipLifecycle);
        Assert.Equal(new[] { "PRESENT_PROFILE_PROPOSAL" }, mandate.PermittedActions);
        Assert.Contains("CONSEQUENTIAL_EXECUTION", mandate.Exclusions);
        Assert.Null(mandate.ConversationOperation);
        Assert.Equal(
            OperationalMandateResolver.HireAdvisoryProfileDigest,
            mandate.CustomerContractDigest
        );
        Assert.StartsWith(
            OperationalMandateResolver.HireAdvisoryBudgetPrefix,
            mandate.BudgetAllowanceRef,
            StringComparison.Ordinal
        );
        Assert.StartsWith(
            "hire-advisory:",
            Assert.Single(mandate.ApprovalRefs),
            StringComparison.Ordinal
        );

        // Skill identity alone is not the gate: any other skill still needs its accepted contract and verified goal.
        var other = await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(
                fixture,
                Guid.NewGuid(),
                Guid.NewGuid(),
                TrialConversationFixture.MarketResearch
            )
        );
        // A hire with no accepted contract is refused at the first governed prerequisite (the contract); either way the refusal stands.
        Assert.Contains(
            other.Reason,
            new[]
            {
                ConversationRefusalReason.ContractMissing,
                ConversationRefusalReason.NoAcceptedSkill,
            }
        );
    }

    [Fact]
    public async Task R003_AHireThatStillHoldsAnOpenTrialBindingOrIsStoppedGetsNoAdvisoryProfile()
    {
        using var open = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions { State = EmploymentRelationshipState.Active }
        );
        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(open, Guid.NewGuid(), Guid.NewGuid(), "CUSTOMER_PROFILING")
        );
        using var stopped = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions
            {
                State = EmploymentRelationshipState.Active,
                TrialStatus = "CONVERTED",
                Stopped = true,
            }
        );
        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(stopped, Guid.NewGuid(), Guid.NewGuid(), "CUSTOMER_PROFILING")
        );

        await using var db = open.Factory.CreateDbContext();
        Assert.Empty(await db.OperationalMandateSnapshots.ToListAsync());
    }

    [Fact]
    public async Task AnExpiredTrialIsRefused()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions { TrialExpiresAt = DateTimeOffset.UtcNow.AddMinutes(-1) }
        );

        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(fixture, Guid.NewGuid(), Guid.NewGuid(), "CUSTOMER_PROFILING")
        );
    }

    [Fact]
    public async Task AStoppedRelationshipIsRefused()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions { Stopped = true }
        );

        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(fixture, Guid.NewGuid(), Guid.NewGuid(), "CUSTOMER_PROFILING")
        );
    }

    [Fact]
    public async Task AnExistingTrialMandateIsNoLongerValidOnceTheTrialEnds()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        var key = Guid.NewGuid();
        var evidenceId = Guid.NewGuid();
        await Resolve(fixture, key, evidenceId, "CUSTOMER_PROFILING");
        await using (var end = fixture.Factory.CreateDbContext())
        {
            var binding = await end.RelationshipTrialBindings.SingleAsync();
            binding.Status = "ENDED";
            await end.SaveChangesAsync();
        }
        await using var db = fixture.Factory.CreateDbContext();

        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            new OperationalMandateResolver(fixture.Factory).ValidateExistingAsync(
                db,
                fixture.TenantId,
                fixture.ParticipantId,
                fixture.RelationshipId,
                key,
                evidenceId,
                "CUSTOMER_PROFILING",
                "Tell me about my business",
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task WithoutTheCatalogueNoTrialMandateIsIssued()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();

        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            new OperationalMandateResolver(fixture.Factory).ResolveAsync(
                fixture.TenantId,
                fixture.ParticipantId,
                fixture.RelationshipId,
                Guid.NewGuid(),
                Guid.NewGuid(),
                "CUSTOMER_PROFILING",
                "Tell me about my business",
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task ASkillTheCustomerAcceptedStaysOnTheFullProfileAndIsNotRescuedByTheTrialProfile()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        await using (var seed = fixture.Factory.CreateDbContext())
        {
            seed.RelationshipSkillConfigurations.Add(
                new RelationshipSkillConfiguration
                {
                    TenantId = fixture.TenantId,
                    RelationshipId = fixture.RelationshipId,
                    SkillId = "CUSTOMER_PROFILING",
                    SkillVersion = "1.0.0",
                    AuthorityState = "GRANTED",
                    Status = "ACCEPTED",
                }
            );
            await seed.SaveChangesAsync();
        }

        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            Resolve(fixture, Guid.NewGuid(), Guid.NewGuid(), "CUSTOMER_PROFILING")
        );
    }

    [Fact]
    public async Task ASendThatNamesASkillOutsideTheDerivedSetIsRefusedBeforeAnyEvidence()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        var gateway = new ConversationConstitutionalGatewayStub();
        var mandates = new OperationalMandateResolverStub();
        var service = new ConversationService(
            new InMemoryConversationFactory($"conversation-{Guid.NewGuid():N}"),
            fixture.Factory,
            gateway,
            new ConversationExecutionGatewayStub(),
            mandates,
            new ConversationCursorCodec(
                Options.Create(new ConversationCursorOptions { HmacKey = new string('c', 32) })
            ),
            skillCatalogue: fixture.Catalogue
        );

        await Assert.ThrowsAsync<ConversationRequestException>(() =>
            service.SendAsync(
                fixture.TenantId,
                fixture.ParticipantId,
                fixture.RelationshipId,
                Guid.NewGuid(),
                Request(TrialConversationFixture.MarketResearch),
                CancellationToken.None
            )
        );
        Assert.Equal(0, gateway.CallCount);
        Assert.Equal(0, mandates.ResolveCount);

        var sent = await service.SendAsync(
            fixture.TenantId,
            fixture.ParticipantId,
            fixture.RelationshipId,
            Guid.NewGuid(),
            Request("CUSTOMER_PROFILING"),
            CancellationToken.None
        );

        Assert.False(sent.Replayed);
        Assert.Equal(1, gateway.CallCount);
        Assert.Equal(1, mandates.ResolveCount);
    }

    [Fact]
    public async Task TheWhatsAppPathResolvesTheDerivedSkillThroughTheSameCatalogue()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        var service = new ConversationService(
            new InMemoryConversationFactory($"conversation-{Guid.NewGuid():N}"),
            fixture.Factory,
            new ConversationConstitutionalGatewayStub(),
            new ConversationExecutionGatewayStub(),
            new OperationalMandateResolverStub(),
            new ConversationCursorCodec(
                Options.Create(new ConversationCursorOptions { HmacKey = new string('c', 32) })
            ),
            skillCatalogue: fixture.Catalogue
        );

        var skill = await service.ResolveChannelSkillAsync(
            fixture.TenantId,
            fixture.ParticipantId,
            fixture.RelationshipId,
            CancellationToken.None
        );

        Assert.Equal("CUSTOMER_PROFILING", skill);
    }

    private static Task<OperationalMandateV1> Resolve(
        TrialConversationFixture fixture,
        Guid key,
        Guid evidenceId,
        string skillId
    ) =>
        fixture.Resolver.ResolveAsync(
            fixture.TenantId,
            fixture.ParticipantId,
            fixture.RelationshipId,
            key,
            evidenceId,
            skillId,
            "Tell me about my business",
            CancellationToken.None
        );

    private static SendConversationMessageRequestV1 Request(string skillId) =>
        new(
            "1.0",
            Guid.NewGuid(),
            skillId,
            [new ConversationTextBlockV1("1.0", "TEXT", "Tell me about my business", "en")],
            "en-IN"
        );
}

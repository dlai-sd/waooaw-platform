// Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md C.2, C.3, fitness F8
// constitutional_basis: C-023, C-049, C-059, C-063, ADR-059

using System.Text.Json.Nodes;
using Microsoft.EntityFrameworkCore;
using Moq;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class ConversationSkillCatalogueTests
{
    [Fact]
    public async Task DigitalMarketingDerivesExactlyCustomerProfiling()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        await using var db = fixture.Factory.CreateDbContext();

        var derivation = await fixture.Catalogue.DeriveTrialSkillsAsync(
            db,
            await fixture.RelationshipAsync(),
            fixture.Caller,
            CancellationToken.None
        );

        var skill = Assert.Single(derivation.Skills);
        Assert.Equal("CUSTOMER_PROFILING", skill.SkillId);
        Assert.Equal("1.0.0", skill.SkillVersion);
        Assert.Equal(new[] { "PRESENT_PROFILE_PROPOSAL" }, skill.AdvisoryActions);
        Assert.Null(derivation.ReasonCode);
    }

    [Fact]
    public async Task ListLabelsTheDerivedSkillAsADefaultNeverAnAcceptance()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        await using var db = fixture.Factory.CreateDbContext();

        var listed = await fixture.Catalogue.ListAsync(
            db,
            await fixture.RelationshipAsync(),
            fixture.Caller,
            CancellationToken.None
        );

        var skill = Assert.Single(listed.Skills);
        Assert.Equal(
            new ConversationSkill(
                "CUSTOMER_PROFILING",
                "1.0.0",
                ConversationSkillBasis.TrialAdvisoryDefault
            ),
            skill
        );
        Assert.Null(listed.ReasonCode);
        Assert.Empty(await db.RelationshipSkillConfigurations.ToListAsync());
    }

    [Fact]
    public async Task ASkillThatDeclaresAToolIsNeverDerivedEvenWhenTheManifestNamesItForInduction()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions
            {
                AdjustManifest = manifest =>
                    Cadence(manifest)
                        .Add(
                            JsonNode.Parse(
                                """{"skillId":"MARKET_RESEARCH_AND_MATURITY","trigger":"ON_INDUCTION"}"""
                            )
                        ),
            }
        );
        await using var db = fixture.Factory.CreateDbContext();

        var derivation = await fixture.Catalogue.DeriveTrialSkillsAsync(
            db,
            await fixture.RelationshipAsync(),
            fixture.Caller,
            CancellationToken.None
        );

        Assert.Equal(
            new[] { "CUSTOMER_PROFILING" },
            derivation.Skills.Select(value => value.SkillId).ToArray()
        );
        Assert.DoesNotContain(
            derivation.Skills,
            value => value.SkillId == TrialConversationFixture.MarketResearch
        );
    }

    [Fact]
    public async Task ASkillWithoutAnInductionTriggerIsNotDerived()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustManifest = manifest =>
                {
                    foreach (var item in Cadence(manifest))
                        item!["trigger"] = "MONTHLY";
                },
            },
            ConversationSkillReason.NoInductionSkillDeclared
        );
    }

    [Fact]
    public async Task AToolOnTheSkillBlocksIt()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustAdmission = admission =>
                    admission["skillManifest"]![0]!["tools"] = JsonNode.Parse(
                        """[{"toolId":"PUBLIC_RESEARCH","defaultDenied":true}]"""
                    ),
            },
            ConversationSkillReason.SkillDeclaresTool
        );
    }

    [Fact]
    public async Task AMissingToolsDeclarationFailsClosed()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustAdmission = admission =>
                    admission["skillManifest"]![0]!.AsObject().Remove("tools"),
            },
            ConversationSkillReason.SkillToolsUndeclared
        );
    }

    [Fact]
    public async Task AnUnknownConstitutionalActionIsNotAdvisory()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustAdmission = admission =>
                    admission["skillManifest"]![0]!["constitutionalActions"] = JsonNode.Parse(
                        """["PRESENT_PROFILE_PROPOSAL","PUBLISH_POST"]"""
                    ),
            },
            ConversationSkillReason.ActionNotAdvisory
        );
    }

    [Fact]
    public async Task ASkillWithAModelOperationIsStillDerivedAdviceOnly()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        await using var db = fixture.Factory.CreateDbContext();

        var derivation = await fixture.Catalogue.DeriveTrialSkillsAsync(
            db,
            await fixture.RelationshipAsync(),
            fixture.Caller,
            CancellationToken.None
        );

        Assert.Equal("CUSTOMER_PROFILING", Assert.Single(derivation.Skills).SkillId);
        Assert.Null(derivation.ReasonCode);
    }

    [Fact]
    public async Task AMissingConsequenceMapFailsClosed()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustAdmission = admission =>
                    admission["complianceDeclaration"]!.AsObject().Remove("decisionConsequenceMap"),
            },
            ConversationSkillReason.ConsequenceMapUndeclared
        );
    }

    [Fact]
    public async Task AConsequenceMapTheManifestDoesNotReferenceFailsClosed()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustManifest = manifest =>
                    manifest["governance"]!["decisionConsequenceMap"]!["contractDigest"] =
                        new string('f', 64),
            },
            ConversationSkillReason.ConsequenceMapMismatch
        );
    }

    [Fact]
    public async Task ASkillNotListedInTheAdmittedManifestIsNotDerived()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustAdmission = admission => admission["skillManifest"]!.AsArray().RemoveAt(0),
            },
            ConversationSkillReason.SkillNotAdmitted
        );
    }

    [Fact]
    public async Task ASkillWithoutAnActiveRuntimeBindingIsNotDerived()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions { BindCustomerProfiling = false },
            ConversationSkillReason.SkillNotBound
        );
    }

    [Fact]
    public async Task AnExpiredTrialDerivesNothingAndNeverAsksTheManifestOwner()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions { TrialExpiresAt = DateTimeOffset.UtcNow.AddMinutes(-1) }
        );

        await AssertNotDerivedAsync(fixture, ConversationSkillReason.TrialExpired);

        fixture.Manifests.Verify(
            source =>
                source.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>()),
            Times.Never
        );
    }

    [Fact]
    public async Task AnEndedTrialBindingDerivesNothing()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions { TrialStatus = "ENDED" },
            ConversationSkillReason.TrialBindingInactive
        );
    }

    [Fact]
    public async Task AStoppedRelationshipDerivesNothing()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions { Stopped = true },
            ConversationSkillReason.RelationshipStopped
        );
    }

    [Fact]
    public async Task R003_AHireThatStillHoldsAnOpenTrialBindingDerivesNoAdvisorySkills()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions { State = EmploymentRelationshipState.Active }
        );

        await AssertNotDerivedAsync(
            fixture,
            ConversationSkillReason.TrialBindingStillOpen,
            ConversationSkillReason.NoAcceptedSkill
        );

        fixture.Manifests.Verify(
            source =>
                source.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>()),
            Times.Never
        );
    }

    [Fact]
    public async Task R003_AHireWithoutAnOpenTrialBindingDerivesTheAdviceOnlyProfilingSkill()
    {
        using var fixture = await TrialConversationFixture.CreateAsync(
            new TrialConversationOptions
            {
                State = EmploymentRelationshipState.Active,
                TrialStatus = "CONVERTED",
            }
        );
        await using var db = fixture.Factory.CreateDbContext();
        var relationship = await db.EmploymentRelationships.SingleAsync();

        var derivation = await fixture.Catalogue.DeriveTrialSkillsAsync(
            db,
            relationship,
            fixture.Caller,
            CancellationToken.None
        );

        Assert.Null(derivation.ReasonCode);
        Assert.Contains(derivation.Skills, skill => skill.SkillId == "CUSTOMER_PROFILING");
    }

    [Fact]
    public async Task AnUnavailableManifestFailsClosedWithAReason()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions { ManifestAvailable = false },
            ConversationSkillReason.ManifestUnavailable
        );
    }

    [Fact]
    public async Task AManifestSourceThatThrowsFailsClosedWithAReason()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        fixture
            .Manifests.Setup(source =>
                source.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>())
            )
            .ThrowsAsync(new HttpRequestException("owner down"));

        await AssertNotDerivedAsync(fixture, ConversationSkillReason.ManifestUnavailable);
    }

    [Fact]
    public async Task AnAgentVersionWithoutABoundManifestDerivesNothing()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions { ManifestBound = false },
            ConversationSkillReason.ManifestNotBound
        );
    }

    [Fact]
    public async Task AManifestForAnotherVersionIsRefused()
    {
        await AssertNotDerivedAsync(
            new TrialConversationOptions
            {
                AdjustManifest = manifest => manifest["manifestVersion"] = "9.9.9",
            },
            ConversationSkillReason.ManifestIdentityMismatch
        );
    }

    [Fact]
    public async Task CustomerAcceptedSkillsAreListedAlongsideTheDerivedDefault()
    {
        using var fixture = await TrialConversationFixture.CreateAsync();
        await using (var seed = fixture.Factory.CreateDbContext())
        {
            seed.RelationshipSkillConfigurations.AddRange(
                Accepted(fixture, TrialConversationFixture.CustomerProfiling),
                Accepted(fixture, "CONTENT_STRATEGY_AND_CALENDAR")
            );
            await seed.SaveChangesAsync();
        }
        await using var db = fixture.Factory.CreateDbContext();

        var listed = await fixture.Catalogue.ListAsync(
            db,
            await fixture.RelationshipAsync(),
            fixture.Caller,
            CancellationToken.None
        );

        Assert.Equal(2, listed.Skills.Count);
        Assert.All(
            listed.Skills,
            value => Assert.Equal(ConversationSkillBasis.CustomerAccepted, value.Basis)
        );
        Assert.Null(listed.ReasonCode);
    }

    private static RelationshipSkillConfiguration Accepted(
        TrialConversationFixture fixture,
        string skillId
    ) =>
        new()
        {
            TenantId = fixture.TenantId,
            RelationshipId = fixture.RelationshipId,
            SkillId = skillId,
            SkillVersion = "1.0.0",
            AuthorityState = "GRANTED",
            Status = "ACCEPTED",
        };

    private static JsonArray Cadence(JsonNode manifest) =>
        manifest["experience"]!["operate"]!["cadence"]!.AsArray();

    private static async Task AssertNotDerivedAsync(TrialConversationOptions options, string reason)
    {
        using var fixture = await TrialConversationFixture.CreateAsync(options);
        await AssertNotDerivedAsync(fixture, reason);
    }

    private static async Task AssertNotDerivedAsync(
        TrialConversationFixture fixture,
        string derivationReason,
        string? listedReason = null
    )
    {
        await using var db = fixture.Factory.CreateDbContext();
        var relationship = await fixture.RelationshipAsync();

        var derivation = await fixture.Catalogue.DeriveTrialSkillsAsync(
            db,
            relationship,
            fixture.Caller,
            CancellationToken.None
        );
        var listed = await fixture.Catalogue.ListAsync(
            db,
            relationship,
            fixture.Caller,
            CancellationToken.None
        );

        Assert.Empty(derivation.Skills);
        Assert.Equal(derivationReason, derivation.ReasonCode);
        Assert.Empty(listed.Skills);
        Assert.Equal(listedReason ?? derivationReason, listed.ReasonCode);
    }
}

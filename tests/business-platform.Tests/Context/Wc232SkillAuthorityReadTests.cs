// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005, EA-1 gate G1)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Runtime.CompilerServices;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Context;

public sealed class Wc232SkillAuthorityReadTests
{
    private const string Manifest = """
        {"skillManifest":[
          {"skillId":"ENQUIRY_SKILL","skillVersion":"1.0.0","constitutionalActions":["PROPOSE_ENQUIRY_REPLY"]},
          {"skillId":"REVIEW_SKILL","skillVersion":"1.0.0","constitutionalActions":["PROPOSE_REVIEW_REPLY"]},
          {"skillId":"POST_SKILL","skillVersion":"1.0.0","constitutionalActions":["PROPOSE_POST"]}]}
        """;

    private sealed class Rig
    {
        public Guid Tenant { get; } = Guid.NewGuid();
        public Guid Relationship { get; } = Guid.NewGuid();
        public Guid Admission { get; } = Guid.NewGuid();
        public RelationshipFitnessDbFactory Factory { get; } =
            new($"wc232-authority-{Guid.NewGuid():N}");

        public SkillAuthorityReader Reader => new(Factory);

        // The reader reads only tenant and relationship from the mandate.
        public OperationalMandateV1 Mandate(Guid? relationship = null) =>
            (
                (OperationalMandateV1)
                    RuntimeHelpers.GetUninitializedObject(typeof(OperationalMandateV1))
            ) with
            {
                TenantId = Tenant,
                RelationshipId = relationship ?? Relationship,
            };

        public async Task SeedAsync(
            string? manifest = Manifest,
            bool withAdmission = true,
            bool withRevision = true
        )
        {
            await using var db = Factory.CreateDbContext();
            db.EmploymentRelationships.Add(
                new EmploymentRelationship
                {
                    TenantId = Tenant,
                    RelationshipId = Relationship,
                    AgentInstanceId = Guid.NewGuid(),
                    ProfessionalAdmissionId = withAdmission ? Admission : null,
                    ProfessionalType = "DMA",
                    ProfessionalVersion = "1.0.0",
                    State = EmploymentRelationshipState.Active,
                }
            );
            if (withAdmission && manifest is not null)
            {
                db.AgentAdmissions.Add(
                    new AgentAdmission
                    {
                        TenantId = Tenant,
                        AdmissionId = Admission,
                        ProfessionalTypeId = "DMA",
                        ProfessionalVersion = "1.0.0",
                        State = AgentAdmissionState.Active,
                        CurrentRevision = 1,
                    }
                );
                if (withRevision)
                    db.AgentAdmissionRevisions.Add(
                        new AgentAdmissionRevision
                        {
                            TenantId = Tenant,
                            AdmissionId = Admission,
                            Revision = 1,
                            AdmissionContentJson = manifest,
                        }
                    );
            }
            await db.SaveChangesAsync();
        }

        public async Task SkillAsync(
            string id,
            string state = "GRANTED",
            string status = "ACCEPTED",
            string applicability = "APPLICABLE",
            bool goal = true,
            string version = "1.0.0",
            Guid? relationship = null
        )
        {
            await using var db = Factory.CreateDbContext();
            db.RelationshipSkillConfigurations.Add(
                new RelationshipSkillConfiguration
                {
                    TenantId = Tenant,
                    RelationshipId = relationship ?? Relationship,
                    SkillId = id,
                    SkillVersion = version,
                    AuthorityState = state,
                    Status = status,
                    Applicability = applicability,
                    GoalId = goal ? Guid.NewGuid() : null,
                }
            );
            await db.SaveChangesAsync();
        }

        public async Task BindAsync(
            string id,
            string version = "1.0.0",
            bool superseded = false,
            Guid? admission = null
        )
        {
            await using var db = Factory.CreateDbContext();
            db.AgentSkillRuntimeBindings.Add(
                new AgentSkillRuntimeBinding
                {
                    TenantId = Tenant,
                    AdmissionId = admission ?? Admission,
                    SkillId = id,
                    SkillVersion = version,
                    SupersededAt = superseded ? DateTimeOffset.UtcNow : null,
                }
            );
            await db.SaveChangesAsync();
        }
    }

    private sealed class BrokenFactory : IDbContextFactory<EmploymentRelationshipDbContext>
    {
        public EmploymentRelationshipDbContext CreateDbContext() =>
            throw new InvalidOperationException("store down");
    }

    [Fact]
    public async Task GrantedAndConstrainedAreReportedOnlyWhenApplicableGoalBoundAndBoundAtTheSameVersion()
    {
        var rig = new Rig();
        await rig.SeedAsync();
        await rig.SkillAsync("ENQUIRY_SKILL");
        await rig.SkillAsync("REVIEW_SKILL", state: "CONSTRAINED");
        await rig.BindAsync("ENQUIRY_SKILL");
        await rig.BindAsync("REVIEW_SKILL");

        var result = await rig.Reader.ReadAsync(rig.Mandate(), default);

        Assert.NotNull(result);
        Assert.Equal(["ENQUIRY_SKILL", "REVIEW_SKILL"], result.Select(value => value.SkillId));
        Assert.Equal(["GRANTED", "CONSTRAINED"], result.Select(value => value.AuthorityState));
        Assert.Equal(["PROPOSE_ENQUIRY_REPLY"], result[0].PermittedActions);
        Assert.Equal(["PROPOSE_REVIEW_REPLY"], result[1].PermittedActions);
        Assert.All(result, value => Assert.Equal(["UNDECLARED_ACTION"], value.Exclusions));
    }

    [Theory]
    [InlineData("not-applicable")]
    [InlineData("no-goal")]
    [InlineData("no-binding")]
    [InlineData("binding-superseded")]
    [InlineData("binding-other-version")]
    [InlineData("binding-other-admission")]
    [InlineData("authority-not-granted")]
    public async Task EachFailingConditionStatesTheAcceptedSkillNotGranted(string failure)
    {
        var rig = new Rig();
        await rig.SeedAsync();
        await rig.SkillAsync(
            "ENQUIRY_SKILL",
            state: failure == "authority-not-granted" ? "NOT_GRANTED" : "GRANTED",
            applicability: failure == "not-applicable" ? "NOT_APPLICABLE" : "APPLICABLE",
            goal: failure != "no-goal"
        );
        switch (failure)
        {
            case "no-binding":
                break;
            case "binding-superseded":
                await rig.BindAsync("ENQUIRY_SKILL", superseded: true);
                break;
            case "binding-other-version":
                await rig.BindAsync("ENQUIRY_SKILL", version: "2.0.0");
                break;
            case "binding-other-admission":
                await rig.BindAsync("ENQUIRY_SKILL", admission: Guid.NewGuid());
                break;
            default:
                await rig.BindAsync("ENQUIRY_SKILL");
                break;
        }

        var statement = Assert.Single(
            await rig.Reader.ReadAsync(rig.Mandate(), default)
                ?? throw new Xunit.Sdk.XunitException("no list")
        );

        Assert.Equal("NOT_GRANTED", statement.AuthorityState);
        Assert.Equal(["PROPOSE_ENQUIRY_REPLY"], statement.PermittedActions);
    }

    [Fact]
    public async Task OnlyAcceptedConfigurationsOfManifestSkillsAtTheirManifestVersionAreListed()
    {
        var rig = new Rig();
        await rig.SeedAsync();
        await rig.SkillAsync("ENQUIRY_SKILL");
        await rig.SkillAsync("REVIEW_SKILL", status: "PROPOSED");
        await rig.SkillAsync("POST_SKILL", version: "9.9.9");
        await rig.SkillAsync("UNLISTED_SKILL");
        await rig.BindAsync("ENQUIRY_SKILL");
        await rig.BindAsync("UNLISTED_SKILL");

        var result = await rig.Reader.ReadAsync(rig.Mandate(), default);

        Assert.Equal(["ENQUIRY_SKILL"], result!.Select(value => value.SkillId));
    }

    [Fact]
    public async Task AnotherRelationshipsConfigurationsNeverAppearInThisOnesList()
    {
        var rig = new Rig();
        await rig.SeedAsync();
        var foreign = Guid.NewGuid();
        await rig.SkillAsync("ENQUIRY_SKILL", relationship: foreign);
        await rig.SkillAsync("REVIEW_SKILL");
        await rig.BindAsync("ENQUIRY_SKILL");
        await rig.BindAsync("REVIEW_SKILL");

        var result = await rig.Reader.ReadAsync(rig.Mandate(), default);

        Assert.Equal(["REVIEW_SKILL"], result!.Select(value => value.SkillId));
        Assert.Null(await rig.Reader.ReadAsync(rig.Mandate(foreign), default));
    }

    [Fact]
    public async Task AnotherTenantsMandateReadsNothing()
    {
        var rig = new Rig();
        await rig.SeedAsync();
        await rig.SkillAsync("ENQUIRY_SKILL");
        await rig.BindAsync("ENQUIRY_SKILL");
        var other = rig.Mandate() with { TenantId = Guid.NewGuid() };

        Assert.Null(await rig.Reader.ReadAsync(other, default));
    }

    [Fact]
    public async Task ARelationshipWithNoAdmissionYieldsNoListNeverAGrantedDefault()
    {
        var rig = new Rig();
        await rig.SeedAsync(withAdmission: false);
        await rig.SkillAsync("ENQUIRY_SKILL");

        Assert.Null(await rig.Reader.ReadAsync(rig.Mandate(), default));
    }

    [Fact]
    public async Task AnAdmissionWithoutItsCurrentRevisionYieldsNoList()
    {
        var rig = new Rig();
        await rig.SeedAsync(withRevision: false);
        await rig.SkillAsync("ENQUIRY_SKILL");
        await rig.BindAsync("ENQUIRY_SKILL");

        Assert.Null(await rig.Reader.ReadAsync(rig.Mandate(), default));
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("not json")]
    [InlineData("""{"skillManifest":"x"}""")]
    public async Task AnUnreadableManifestYieldsNoList(string manifest)
    {
        var rig = new Rig();
        await rig.SeedAsync(manifest);
        await rig.SkillAsync("ENQUIRY_SKILL");
        await rig.BindAsync("ENQUIRY_SKILL");

        Assert.Null(await rig.Reader.ReadAsync(rig.Mandate(), default));
    }

    [Fact]
    public async Task AnEmptyManifestListsNoSkillEvenWithGrantedConfigurations()
    {
        var rig = new Rig();
        await rig.SeedAsync("""{"skillManifest":[]}""");
        await rig.SkillAsync("ENQUIRY_SKILL");
        await rig.BindAsync("ENQUIRY_SKILL");

        Assert.Empty((await rig.Reader.ReadAsync(rig.Mandate(), default))!);
    }

    [Fact]
    public async Task AnUnreadableStoreYieldsNoListAndACancellationIsNotSwallowed()
    {
        var mandate = new Rig().Mandate();

        Assert.Null(
            await new SkillAuthorityReader(new BrokenFactory()).ReadAsync(mandate, default)
        );
        using var cancelled = new CancellationTokenSource();
        await cancelled.CancelAsync();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() =>
            new Rig().Reader.ReadAsync(mandate, cancelled.Token)
        );
    }
}

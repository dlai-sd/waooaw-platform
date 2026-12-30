// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005, EA-1 gate G1)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Context;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Context;

public sealed class Wc232SkillAuthorityProjectionTests
{
    private const string Manifest = """
        {"skillManifest":[
          {"skillId":"ANCHOR_SKILL","skillVersion":"1.0.0","constitutionalActions":["DRAFT_REPLY"]},
          {"skillId":"ENQUIRY_SKILL","skillVersion":"1.0.0","constitutionalActions":["PROPOSE_ENQUIRY_REPLY"]},
          {"skillId":"REVIEW_SKILL","skillVersion":"1.0.0","constitutionalActions":["PROPOSE_REVIEW_REPLY"]},
          {"skillId":"OTHER_SKILL","skillVersion":"1.0.0","constitutionalActions":["PROPOSE_OTHER"]}]}
        """;

    private static RelationshipSkillConfiguration Skill(
        string id,
        string state = "GRANTED",
        string applicability = "APPLICABLE",
        bool goal = true,
        string version = "1.0.0"
    ) =>
        new()
        {
            SkillId = id,
            SkillVersion = version,
            AuthorityState = state,
            Applicability = applicability,
            Status = "ACCEPTED",
            GoalId = goal ? Guid.NewGuid() : null,
        };

    private static readonly HashSet<(string, string)> Bound =
    [
        ("ANCHOR_SKILL", "1.0.0"),
        ("ENQUIRY_SKILL", "1.0.0"),
        ("REVIEW_SKILL", "1.0.0"),
    ];

    [Fact]
    public void GrantedAndConstrainedSkillsCarryTheirOwnConstitutionalActionsAndTheMandateExclusions()
    {
        var result = SkillAuthorityReader.Project(
            [Skill("ENQUIRY_SKILL"), Skill("REVIEW_SKILL", "CONSTRAINED")],
            Bound,
            Manifest
        );

        Assert.Equal(["ENQUIRY_SKILL", "REVIEW_SKILL"], result.Select(value => value.SkillId));
        Assert.Equal(["GRANTED", "CONSTRAINED"], result.Select(value => value.AuthorityState));
        Assert.Equal(["PROPOSE_ENQUIRY_REPLY"], result[0].PermittedActions);
        Assert.All(result, value => Assert.Equal(["UNDECLARED_ACTION"], value.Exclusions));
    }

    [Fact]
    public void ASkillTheResolverWouldRefuseIsStatedNotGranted()
    {
        var result = SkillAuthorityReader.Project(
            [
                Skill("ENQUIRY_SKILL", "NOT_GRANTED"),
                Skill("REVIEW_SKILL", applicability: "NOT_APPLICABLE"),
                Skill("ANCHOR_SKILL", goal: false),
                Skill("OTHER_SKILL"),
            ],
            Bound,
            Manifest
        );

        Assert.Equal(4, result.Count);
        Assert.All(result, value => Assert.Equal("NOT_GRANTED", value.AuthorityState));
    }

    [Fact]
    public void ASkillOutsideTheAdmissionManifestOrAtAnotherVersionIsNeverStatedGranted()
    {
        var result = SkillAuthorityReader.Project(
            [Skill("UNLISTED_SKILL"), Skill("ENQUIRY_SKILL", version: "2.0.0")],
            Bound,
            Manifest
        );

        Assert.Empty(result);
    }

    [Fact]
    public void AnUnreadableManifestThrowsSoTheEnvelopeCarriesNoStatement()
    {
        Assert.Throws<InvalidOperationException>(() =>
            SkillAuthorityReader.Project([Skill("ENQUIRY_SKILL")], Bound, "{}")
        );
    }

    [Fact]
    public void TheStatementSerializesInTheShapeTheRuntimeReads()
    {
        var statement = SkillAuthorityReader
            .Project([Skill("ENQUIRY_SKILL")], Bound, Manifest)
            .Single();

        var json = JsonSerializer
            .SerializeToElement(statement, new JsonSerializerOptions(JsonSerializerDefaults.Web))
            .EnumerateObject()
            .Select(value => value.Name)
            .ToArray();

        Assert.Equal(
            ["skillId", "skillVersion", "authorityState", "permittedActions", "exclusions"],
            json
        );
    }
}

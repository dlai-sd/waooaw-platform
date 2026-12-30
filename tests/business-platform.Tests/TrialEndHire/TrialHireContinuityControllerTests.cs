// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S04 induction continuity, S08 package suitability)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

public sealed class TrialHireContinuityControllerTests
{
    private static readonly Guid TrialId = Guid.Parse("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb");
    private static readonly Guid TrialRelationship = Guid.Parse(
        "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
    );

    private sealed class Declarations(Guid tenant) : IStoredDeclarationReader
    {
        public Dictionary<Guid, List<StoredDeclarationRef>> ByRelationship { get; } = [];

        public Task<IReadOnlyList<StoredDeclarationRef>> LatestAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        ) =>
            Task.FromResult<IReadOnlyList<StoredDeclarationRef>>(
                tenantId == tenant && ByRelationship.TryGetValue(relationshipId, out var items)
                    ? items.ToArray()
                    : []
            );
    }

    private sealed class Hired(HiredPackage package) : IHiredPackageSource
    {
        public Task<HiredPackage> CurrentAsync(
            CustomerBillingAccess access,
            Guid relationshipId,
            CancellationToken ct
        ) => Task.FromResult(package);
    }

    private static JsonElement Recommendation() =>
        JsonDocument
            .Parse(
                """
                {"recommendedCode":"GROWTH","fits":[
                  {"packageCode":"STARTER","name":"Starter","fitWord":"TIGHT","fitText":"A tight fit"},
                  {"packageCode":"GROWTH","name":"Growth","fitWord":"GOOD","fitText":"A good fit"}],
                 "why":["Growth acts on Local search."]}
                """
            )
            .RootElement.Clone();

    private sealed record Rig(
        Wc120FitnessContext Context,
        MemoryHireLinks Links,
        MemoryCarryOver Carry,
        Declarations Declarations,
        EmploymentRelationshipService Relationships
    );

    private static async Task<Rig> RigAsync(bool linked = true)
    {
        var context = await Wc120FitnessContext.CreateAsync();
        var relationships = new EmploymentRelationshipService(
            context.Relationships,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var links = new MemoryHireLinks();
        if (linked)
            links.Items.Add(
                new TrialHireLink(
                    context.TenantId,
                    context.RelationshipId,
                    TrialId,
                    TrialRelationship,
                    TrialHireLinkKinds.Conversion,
                    Kit.T0
                )
            );
        var carry = new MemoryCarryOver();
        carry.Items.Add(
            (TrialRelationship, context.RelationshipId, CarryOverKinds.Lesson, "lesson-1")
        );
        var declarations = new Declarations(context.TenantId);
        declarations.ByRelationship[TrialRelationship] =
        [
            new StoredDeclarationRef("PLAN", "out-plan", Kit.T0, Recommendation()),
            new StoredDeclarationRef("PROFILE", "out-profile", Kit.T0.AddDays(-3), null),
        ];
        return new Rig(context, links, carry, declarations, relationships);
    }

    private static TrialHireContinuityController Controller(
        Rig rig,
        HiredPackage? hired = null,
        bool switchOn = true,
        bool tenant = true,
        Guid? participant = null,
        bool participantClaim = true,
        Guid? tenantId = null
    )
    {
        var http = new DefaultHttpContext();
        if (tenant)
            http.Items[TenantIsolationMiddleware.TenantIdItemKey] = (
                tenantId ?? rig.Context.TenantId
            ).ToString("D");
        var claims = new List<Claim> { new("sub", "customer-subject") };
        if (participantClaim)
            claims.Add(
                new Claim("participant_id", (participant ?? rig.Context.ParticipantId).ToString())
            );
        http.User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test"));
        return new TrialHireContinuityController(
            rig.Relationships,
            new TrialHireContinuityService(rig.Links, rig.Carry, rig.Declarations),
            new PackageFitService(
                rig.Links,
                rig.Declarations,
                new Hired(hired ?? new HiredPackage("STARTER", HiredPackageBases.BillingCurrent))
            ),
            Kit.Config((TrialEndHireSwitches.EndHireKey, switchOn ? "true" : "false"))
        )
        {
            ControllerContext = new ControllerContext { HttpContext = http },
        };
    }

    private static JsonElement Body(IActionResult result)
    {
        var ok = Assert.IsType<OkObjectResult>(result);
        return JsonSerializer.SerializeToElement(ok.Value);
    }

    private static void AssertRefused(IActionResult result)
    {
        var refused = Assert.IsType<ObjectResult>(result);
        Assert.Equal(404, refused.StatusCode);
        var body = JsonSerializer.SerializeToElement(refused.Value);
        Assert.Equal("TRIAL_END_HIRE_NOT_ACCESSIBLE", body.GetProperty("code").GetString());
        Assert.Equal(
            "https://waooaw.com/problems/trial-end-hire-not-accessible",
            body.GetProperty("type").GetString()
        );
        Assert.Contains("application/problem+json", refused.ContentTypes);
    }

    public static IEnumerable<object[]> Refusals() =>
        [
            ["no-tenant"],
            ["no-participant"],
            ["not-a-participant"],
            ["unknown-relationship"],
            ["foreign-tenant"],
        ];

    private static TrialHireContinuityController Refused(Rig rig, string scenario) =>
        scenario switch
        {
            "no-tenant" => Controller(rig, tenant: false),
            "no-participant" => Controller(rig, participantClaim: false),
            "not-a-participant" => Controller(rig, participant: Guid.NewGuid()),
            "foreign-tenant" => Controller(rig, tenantId: Guid.NewGuid()),
            _ => Controller(rig),
        };

    [Theory]
    [MemberData(nameof(Refusals))]
    public async Task Both_reads_refuse_with_the_same_404_when_the_caller_has_no_standing(
        string scenario
    )
    {
        var rig = await RigAsync();
        var relationshipId =
            scenario == "unknown-relationship" ? Guid.NewGuid() : rig.Context.RelationshipId;

        AssertRefused(await Refused(rig, scenario).GetContinuityAsync(relationshipId, default));
        AssertRefused(await Refused(rig, scenario).GetPackageFitAsync(relationshipId, default));
    }

    [Fact]
    public async Task The_switch_off_answers_switchOn_false_with_no_store_and_reads_nothing()
    {
        var rig = await RigAsync();
        var continuity = Controller(rig, switchOn: false);
        var fit = Controller(rig, switchOn: false);

        var first = Body(await continuity.GetContinuityAsync(rig.Context.RelationshipId, default));
        var second = Body(await fit.GetPackageFitAsync(rig.Context.RelationshipId, default));

        foreach (var body in new[] { first, second })
        {
            Assert.False(body.GetProperty("switchOn").GetBoolean());
            Assert.Equal("1.0", body.GetProperty("schemaVersion").GetString());
            Assert.Equal(rig.Context.RelationshipId, body.GetProperty("relationshipId").GetGuid());
            Assert.False(body.TryGetProperty("link", out _));
            Assert.False(body.TryGetProperty("state", out _));
        }
        Assert.Equal("no-store", continuity.Response.Headers.CacheControl.ToString());
        Assert.Equal("no-store", fit.Response.Headers.CacheControl.ToString());
    }

    [Fact]
    public async Task The_continuity_read_returns_the_link_the_carried_references_and_the_trial_pieces()
    {
        var rig = await RigAsync();
        var controller = Controller(rig);

        var body = Body(await controller.GetContinuityAsync(rig.Context.RelationshipId, default));

        Assert.True(body.GetProperty("switchOn").GetBoolean());
        Assert.True(body.GetProperty("trialHire").GetBoolean());
        var link = body.GetProperty("link");
        Assert.Equal(TrialHireLinkKinds.Conversion, link.GetProperty("kind").GetString());
        Assert.Equal(TrialId, link.GetProperty("sourceTrialId").GetGuid());
        Assert.Equal(TrialRelationship, link.GetProperty("trialRelationshipId").GetGuid());
        var carried = Assert.Single(body.GetProperty("carried").EnumerateArray());
        Assert.Equal("lesson-1", carried.GetProperty("ref").GetString());
        Assert.Equal(TrialId, carried.GetProperty("sourceTrialId").GetGuid());
        var pieces = body.GetProperty("pieces")
            .EnumerateArray()
            .Select(piece => piece.GetProperty("kind").GetString())
            .ToArray();
        Assert.Equal(new[] { "PLAN", "PROFILE" }, pieces);
        Assert.All(
            body.GetProperty("pieces").EnumerateArray(),
            piece => Assert.Equal("REFERENCED_FROM_TRIAL", piece.GetProperty("state").GetString())
        );
        Assert.Equal("no-store", controller.Response.Headers.CacheControl.ToString());
    }

    [Fact]
    public async Task A_hire_without_a_trial_answers_trialHire_false_with_a_null_link()
    {
        var rig = await RigAsync(linked: false);

        var body = Body(
            await Controller(rig).GetContinuityAsync(rig.Context.RelationshipId, default)
        );

        Assert.False(body.GetProperty("trialHire").GetBoolean());
        Assert.Equal(JsonValueKind.Null, body.GetProperty("link").ValueKind);
        Assert.Empty(body.GetProperty("carried").EnumerateArray());
        Assert.Empty(body.GetProperty("pieces").EnumerateArray());
    }

    [Fact]
    public async Task The_package_fit_read_returns_the_state_the_producer_reasons_and_the_trial_source()
    {
        var rig = await RigAsync();

        var body = Body(
            await Controller(rig).GetPackageFitAsync(rig.Context.RelationshipId, default)
        );

        Assert.True(body.GetProperty("switchOn").GetBoolean());
        Assert.Equal(PackageFitStates.Differs, body.GetProperty("state").GetString());
        Assert.Equal("STARTER", body.GetProperty("hiredPackageCode").GetString());
        Assert.Equal(
            "GROWTH",
            body.GetProperty("recommendation").GetProperty("recommendedCode").GetString()
        );
        Assert.Equal("TIGHT", body.GetProperty("hiredFit").GetProperty("fitWord").GetString());
        var source = body.GetProperty("source");
        Assert.Equal("TRIAL", source.GetProperty("relationship").GetString());
        Assert.Equal("PLAN", source.GetProperty("componentKind").GetString());
        Assert.Equal(TrialId, source.GetProperty("sourceTrialId").GetGuid());
        Assert.Equal(
            HiredPackageBases.BillingCurrent,
            body.GetProperty("hiredPackageBasis").GetString()
        );
        Assert.Empty(body.GetProperty("limitations").EnumerateArray());
    }

    [Fact]
    public async Task Only_a_package_quoted_before_billing_carries_the_quoted_at_hire_limitation()
    {
        var rig = await RigAsync();

        var body = Body(
            await Controller(
                    rig,
                    new HiredPackage("STARTER", HiredPackageBases.QuotedBeforeBillingStarts)
                )
                .GetPackageFitAsync(rig.Context.RelationshipId, default)
        );

        Assert.Equal(
            new[] { "HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE" },
            body.GetProperty("limitations")
                .EnumerateArray()
                .Select(item => item.GetString())
                .ToArray()
        );
    }

    [Fact]
    public async Task With_no_recommendation_on_record_the_source_is_null_and_the_state_says_so()
    {
        var rig = await RigAsync();
        rig.Declarations.ByRelationship.Clear();

        var body = Body(
            await Controller(rig).GetPackageFitAsync(rig.Context.RelationshipId, default)
        );

        Assert.Equal(PackageFitStates.NoRecommendation, body.GetProperty("state").GetString());
        Assert.Equal(JsonValueKind.Null, body.GetProperty("source").ValueKind);
        Assert.Equal(JsonValueKind.Null, body.GetProperty("recommendation").ValueKind);
    }
}

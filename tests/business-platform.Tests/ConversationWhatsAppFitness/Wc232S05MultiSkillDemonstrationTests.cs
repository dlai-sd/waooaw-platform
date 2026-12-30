// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005, EA-1 gate G1)
// Constitutional basis: C-001, C-049, C-059, C-063

using System.Security.Claims;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Tests.Conversation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;

// S05 demonstration, server side: one neutral contribution that names no skill, a relationship with several accepted skills and the
// conversation layer on. The server pins the skill; the mandate and the execution gateway receive that exact pin.
public sealed class Wc232S05MultiSkillDemonstrationTests
{
    private static readonly string[] Skills = ["SKILL_ENQUIRY", "SKILL_REVIEW", "SKILL_PLAN"];

    private sealed class Router(string? choice) : IConversationSkillRouter
    {
        public string? Choice { get; set; } = choice;
        public List<ConversationRoutingRequest> Requests { get; } = [];
        public bool Enabled => true;

        public Task<string?> ChooseAsync(
            ConversationRoutingRequest request,
            CancellationToken cancellationToken
        )
        {
            Requests.Add(request);
            return Task.FromResult(Choice);
        }
    }

    private sealed class CapturingResolver : IOperationalMandateResolver
    {
        private readonly OperationalMandateResolverStub _inner = new();
        public List<string> SkillIds { get; } = [];

        public Task<OperationalMandateReadiness> GetReadinessAsync(
            Guid tenantId,
            Guid participantId,
            Guid relationshipId,
            CancellationToken cancellationToken
        ) => _inner.GetReadinessAsync(tenantId, participantId, relationshipId, cancellationToken);

        public Task<OperationalMandateV1> ResolveAsync(
            Guid tenantId,
            Guid participantId,
            Guid relationshipId,
            Guid idempotencyKey,
            Guid constitutionalEvidenceId,
            string skillId,
            string operationalPurpose,
            CancellationToken cancellationToken
        )
        {
            SkillIds.Add(skillId);
            return _inner.ResolveAsync(
                tenantId,
                participantId,
                relationshipId,
                idempotencyKey,
                constitutionalEvidenceId,
                skillId,
                operationalPurpose,
                cancellationToken
            );
        }
    }

    private sealed record Rig(
        Wc120FitnessContext Context,
        Router Router,
        CapturingResolver Resolver,
        ConversationExecutionGatewayStub Gateway,
        ChannelNeutralConversationController Controller
    );

    private static async Task<Rig> CreateAsync(
        string? routed,
        bool foreignCaller = false,
        params string[] skills
    )
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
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
        var router = new Router(routed);
        var resolver = new CapturingResolver();
        var gateway = new ConversationExecutionGatewayStub();
        var conversation = new ConversationService(
            context.Conversations,
            context.Relationships,
            new ConversationConstitutionalGatewayStub(),
            gateway,
            resolver,
            new ConversationCursorCodec(
                Options.Create(
                    new ConversationCursorOptions
                    {
                        HmacKey = "wc232-s05-test-key-at-least-32-characters", // gitleaks:allow
                    }
                )
            ),
            context.StopFence,
            context.Profiles,
            Options.Create(context.Options),
            skillRouter: router
        );
        var controller = new ChannelNeutralConversationController(
            conversation,
            context.Profiles,
            null!,
            context.Employment,
            null!,
            context.StopFence,
            null!,
            Options.Create(context.Options),
            context.Relationships
        );
        var http = new DefaultHttpContext();
        http.Items[TenantIsolationMiddleware.TenantIdItemKey] = context.TenantId.ToString("D");
        http.User = new ClaimsPrincipal(
            new ClaimsIdentity(
                [
                    new Claim(
                        "participant_id",
                        (foreignCaller ? Guid.NewGuid() : context.ParticipantId).ToString("D")
                    ),
                    new Claim("authentication_assurance", "AAL3_FRESH"),
                    new Claim("auth_time", DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString()),
                    new Claim("authentication_reference", "auth-ref"),
                    new Claim("channel", "WEB"),
                    new Claim("conversation_id", Guid.NewGuid().ToString("D")),
                    new Claim("external_subject_hash", new string('a', 64)),
                ],
                "test"
            )
        );
        http.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        http.Request.Headers["X-Correlation-ID"] = Guid.NewGuid().ToString("D");
        controller.ControllerContext = new ControllerContext { HttpContext = http };
        return new Rig(context, router, resolver, gateway, controller);
    }

    // The customer's contribution carries no skill: the context hint is a presentation key only.
    private static Task<IActionResult> Contribute(Rig rig) =>
        rig.Controller.SubmitContributionAsync(
            rig.Context.RelationshipId,
            new ConversationContributionRequestV1(
                "1.0",
                "TEXT",
                "How are my enquiries trending and what should I do next?",
                null,
                new RegisteredContextHintV1("CONVERSATION", null),
                "workspace-1",
                null,
                new string('c', 64)
            ),
            CancellationToken.None
        );

    // covers J05-01 (server half): a contribution naming no skill is resolved to one accepted skill by the server
    [Fact]
    public async Task SeveralAcceptedSkillsAndNoCustomerSelectionProduceOneServerResolvedPinThatTheMandateAndGatewayReceive()
    {
        var rig = await CreateAsync("SKILL_REVIEW", false, Skills);

        var result = await Contribute(rig);

        Assert.IsType<AcceptedResult>(result);
        var asked = Assert.Single(rig.Router.Requests);
        Assert.Equal(Skills.Order(), asked.PinnedSkills.Order());
        Assert.Equal("SKILL_REVIEW", Assert.Single(rig.Resolver.SkillIds));
        Assert.Equal(1, rig.Gateway.StartCount);
        Assert.Equal("SKILL_REVIEW", rig.Gateway.LastMandate!.SkillId);
        await using var db = rig.Context.Conversations.CreateDbContext();
        var stored = db
            .Messages.Where(value => value.Actor == "CUSTOMER")
            .OrderByDescending(value => value.Sequence)
            .First();
        Assert.Equal("SKILL_REVIEW", stored.SkillId);
    }

    // covers R01-I04-02-b: a replayed contribution starts no second piece of work
    [Fact]
    public async Task ReplayReusesTheOriginalSkillEvenWhenTheRouterWouldNowChooseAnother()
    {
        var rig = await CreateAsync("SKILL_ENQUIRY", false, Skills);
        Assert.IsType<AcceptedResult>(await Contribute(rig));

        rig.Router.Choice = "SKILL_PLAN";
        var replay = await Contribute(rig);

        Assert.IsType<OkObjectResult>(replay);
        Assert.Equal(1, rig.Gateway.StartCount);
        Assert.Equal("SKILL_ENQUIRY", Assert.Single(rig.Resolver.SkillIds));
    }

    // covers R01-I01-03, R01-I02-02, R01-I05-02: a capability outside the accepted set starts no work and never falls back to it
    [Fact]
    public async Task ARouterChoiceOutsideTheAcceptedSetStartsNoWork()
    {
        var rig = await CreateAsync("SKILL_NOT_IN_THE_PLAN", false, Skills);

        var result = await Contribute(rig);

        Assert.IsNotType<AcceptedResult>(result);
        Assert.Equal(0, rig.Gateway.StartCount);
        Assert.Empty(rig.Resolver.SkillIds);
    }

    // covers R01-I01-02-a, R01-I01-02-b, R01-I01-02-c: one contribution is persisted once with its governed evidence record and execution starts once
    [Fact]
    public async Task OneContributionIsPersistedOnceWithGovernedEvidenceAndStartsOneExecution()
    {
        var rig = await CreateAsync("SKILL_REVIEW", false, Skills);

        var result = await Contribute(rig);

        Assert.IsType<AcceptedResult>(result);
        await using var db = rig.Context.Conversations.CreateDbContext();
        var stored = db
            .Messages.Where(value => value.Actor == "CUSTOMER")
            .OrderByDescending(value => value.Sequence)
            .First();
        Assert.Equal(2, db.Messages.Count(value => value.Actor == "CUSTOMER")); // the seeded message and this one, once
        Assert.NotNull(stored.EvidenceRecordId);
        Assert.NotEqual(Guid.Empty, stored.EvidenceRecordId!.Value);
        Assert.Equal(1, rig.Gateway.StartCount);
    }

    [Fact]
    public async Task AStoppedRelationshipReachesNeitherTheRouterNorTheMandate()
    {
        var rig = await CreateAsync("SKILL_REVIEW", false, Skills);
        await using (var db = rig.Context.Relationships.CreateDbContext())
        {
            var relationship = await db.EmploymentRelationships.SingleAsync();
            relationship.State = EmploymentRelationshipState.StoppedEmergency;
            await db.SaveChangesAsync();
        }

        var result = await Contribute(rig);

        Assert.IsNotType<AcceptedResult>(result);
        Assert.Empty(rig.Router.Requests);
        Assert.Empty(rig.Resolver.SkillIds);
        Assert.Equal(0, rig.Gateway.StartCount);
    }

    [Fact]
    public async Task AForeignCallerReachesNeitherTheRouterNorTheMandate()
    {
        var rig = await CreateAsync("SKILL_REVIEW", true, Skills);

        var result = await Contribute(rig);

        Assert.IsNotType<AcceptedResult>(result);
        Assert.Empty(rig.Router.Requests);
        Assert.Empty(rig.Resolver.SkillIds);
        Assert.Equal(0, rig.Gateway.StartCount);
    }

    // The mandate pins one skill. The set the runtime reasons over is the admission's skillManifest, read per turn; it always includes the pin.
    [Fact]
    public void TheAdmittedSetTheKillSwitchAndRuntimeAskAboutIncludesEverySkillOfTheAdmissionAndThePin()
    {
        var manifest =
            """{"skillManifest":[{"skillId":"SKILL_ENQUIRY","skillVersion":"1.0.0"},{"skillId":"SKILL_REVIEW","skillVersion":"1.0.0"},{"skillId":"SKILL_PLAN","skillVersion":"1.0.0"}]}""";

        var admitted = AdmittedSkillCandidates.Parse(manifest);

        Assert.Equal(Skills.Order(), admitted.Select(value => value.SkillId).Order());
        Assert.Contains(admitted, value => value.SkillId == "SKILL_REVIEW");
    }
}

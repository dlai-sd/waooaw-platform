// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.3, §5, §9 GI-R012, GI-R022 (WC216-R003, WC216-R024)
// Constitutional basis: C-023, C-049, C-059, C-062, C-063

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.WorkloadIdentity;
using Xunit;
using static Waooaw.BusinessPlatform.Tests.Policy.Wc216P2Kit;

namespace Waooaw.BusinessPlatform.Tests.Policy;

public sealed class RuleSetTests
{
    private static JsonElement Body(string json) => JsonDocument.Parse(json).RootElement.Clone();

    private static RuleSetRepository Repository(InMemoryRuleSetStore store) =>
        new(store, new PolicyOptions(true, RuleSetName, TimeSpan.Zero), new FixedTime(Now));

    // ───────────────────────── R003: counsel status ─────────────────────────

    [Fact]
    public async Task ARuleSetWithoutACounselStatusIsRefusedAtLoadAndTheCheckIsAHold()
    {
        var check = FakeCheck.Returning("ai.label", PolicyVerdict.Allow);
        var rig = new Rig([check], publish: false);
        rig.RuleSets.Seed(Published("v1", counsel: null));

        var refused = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rig.Repository.GetPublishedAsync(Tenant, Relationship, default)
        );
        var result = await rig.Service.CheckAsync(Request(), default);

        Assert.Equal(PolicyCodes.CounselStatusMissing, refused.Code);
        Assert.Equal(PolicyVerdict.HoldForOwner, result.Verdict);
        Assert.True(result.SystemHold);
        Assert.Equal(PolicyCodes.CounselStatusMissing, Assert.Single(result.Checks).Rule);
        Assert.Equal(0, check.Calls);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("MAYBE")]
    [InlineData("reviewed")]
    public void AnUnknownCounselStatusIsRefusedByTheLoader(string? counsel)
    {
        var refused = Assert.Throws<RuleSetRefusedException>(() =>
            RuleSetRepository.Load(Published("v1", counsel) with { CounselStatus = counsel })
        );

        Assert.Equal(PolicyCodes.CounselStatusMissing, refused.Code);
    }

    [Fact]
    public async Task NotReviewedLoadsAndIsHandedToTheChecksSoTheyApplyTheStricterDefaults()
    {
        var notReviewed = FakeCheck.Returning("quiet_hours", PolicyVerdict.Allow);
        var reviewed = FakeCheck.Returning("quiet_hours", PolicyVerdict.Allow);

        await new Rig([notReviewed]).Service.CheckAsync(Request(), default);
        await new Rig([reviewed], counsel: "REVIEWED").Service.CheckAsync(Request(), default);

        Assert.False(notReviewed.LastRuleSet!.Reviewed);
        Assert.Equal("NOT_REVIEWED", notReviewed.LastRuleSet.CounselStatus);
        Assert.True(reviewed.LastRuleSet!.Reviewed);
    }

    // ───────────────────────── R024: append-only, Founder-only, no credential ─────────────────────────

    [Fact]
    public async Task APublishedVersionCannotBeEditedOrRepublishedAndANameAndVersionExistOnce()
    {
        var store = new InMemoryRuleSetStore();
        var rules = Repository(store);
        var draft = await rules.DraftAsync(
            RuleSetName,
            "v1",
            "NOT_REVIEWED",
            Body("""{"a":1}"""),
            "founder-1",
            default
        );

        var duplicate = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.DraftAsync(
                RuleSetName,
                "v1",
                "REVIEWED",
                Body("""{"a":2}"""),
                "founder-1",
                default
            )
        );
        var published = await rules.PublishAsync(draft.RuleSetId, default);
        var again = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.PublishAsync(draft.RuleSetId, default)
        );
        var afterwards = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.DraftAsync(
                RuleSetName,
                "v1",
                "REVIEWED",
                Body("""{"a":3}"""),
                "founder-1",
                default
            )
        );

        Assert.Equal(PolicyCodes.RuleSetVersionExists, duplicate.Code);
        Assert.Equal(PolicyCodes.RuleSetNotDraft, again.Code);
        Assert.Equal(PolicyCodes.RuleSetVersionExists, afterwards.Code);
        Assert.Equal(RuleSetStatuses.Published, published.Status);
        Assert.NotNull(published.PublishedAt);
        Assert.Equal(
            """{"a":1}""",
            (await rules.FindAsync(draft.RuleSetId, default))!.Body.GetRawText()
        );
        Assert.DoesNotContain(
            typeof(PolicyAdminController)
                .GetMethods()
                .SelectMany(method => method.GetCustomAttributes(inherit: false)),
            attribute =>
                attribute is HttpPutAttribute or HttpPatchAttribute or HttpDeleteAttribute
        );
    }

    [Fact]
    public async Task OnlyAPublishedVersionIsReadAtCheckTimeAndAPublishMakesTheNewestVersionTheCurrentOne()
    {
        var store = new InMemoryRuleSetStore();
        var rules = Repository(store);
        var first = await rules.DraftAsync(
            RuleSetName,
            "v1",
            "NOT_REVIEWED",
            Body("{}"),
            "founder-1",
            default
        );

        Assert.Null(await rules.GetPublishedAsync(Tenant, Relationship, default));
        await rules.PublishAsync(first.RuleSetId, default);
        Assert.Equal("v1", (await rules.GetPublishedAsync(Tenant, Relationship, default))!.Version);
        var second = await rules.DraftAsync(
            RuleSetName,
            "v2",
            "REVIEWED",
            Body("{}"),
            "founder-1",
            default
        );
        Assert.Equal("v1", (await rules.GetPublishedAsync(Tenant, Relationship, default))!.Version);
        await rules.PublishAsync(second.RuleSetId, default);
        var current = await rules.GetPublishedAsync(Tenant, Relationship, default);

        Assert.Equal("v2", current!.Version);
        Assert.True(current.Reviewed);
        var retired = await rules.RetireAsync(second.RuleSetId, default);
        Assert.Equal(RuleSetStatuses.Retired, retired.Status);
        Assert.Equal("v1", (await rules.GetPublishedAsync(Tenant, Relationship, default))!.Version);
        var notPublished = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.RetireAsync(second.RuleSetId, default)
        );
        Assert.Equal(PolicyCodes.RuleSetNotPublished, notPublished.Code);
    }

    [Theory]
    [InlineData("""{"note":"password=abcdef123456"}""")]
    [InlineData("""{"vendor":{"api_key":"abcdef123456"}}""")]
    [InlineData("""{"claims":{"beauty":{"rewrites":["sk-abcdefghijklmnopqrstuvwx"]}}}""")]
    [InlineData("""{"token":"abcdef123456"}""")]
    [InlineData("""{"x":"-----BEGIN PRIVATE KEY-----"}""")]
    [InlineData("""{"h":"Bearer abcdefghijklmnopqrstuvwxyz012345"}""")]
    [InlineData("""{"p":"providers/platform/meta/token"}""")]
    public async Task ABodyThatHoldsACredentialLookingValueIsRefused(string body)
    {
        var rules = Repository(new InMemoryRuleSetStore());

        var refused = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.DraftAsync(RuleSetName, "v1", "NOT_REVIEWED", Body(body), "founder-1", default)
        );

        Assert.Equal(PolicyCodes.RuleSetCredentialRefused, refused.Code);
    }

    [Fact]
    public async Task APlainBodyWithClaimsAndWindowsIsAccepted()
    {
        var rules = Repository(new InMemoryRuleSetStore());

        var created = await rules.DraftAsync(
            RuleSetName,
            "v1",
            "NOT_REVIEWED",
            Body(
                """{"claims":{"beauty_artist":{"prohibited":["guaranteed results"],"rewrites":[]}},"pilotAllowList":[]}"""
            ),
            "founder-1",
            default
        );

        Assert.Equal(RuleSetStatuses.Draft, created.Status);
        Assert.Equal(64, created.TextDigest.Length);
    }

    [Theory]
    [InlineData("Bad Name", "v1")]
    [InlineData("platform.policy", "")]
    [InlineData("platform.policy", "v 1")]
    public async Task ANameOrVersionOutsideThePatternIsRefused(string name, string version)
    {
        var rules = Repository(new InMemoryRuleSetStore());

        var refused = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.DraftAsync(name, version, "NOT_REVIEWED", Body("{}"), "founder-1", default)
        );

        Assert.Equal(PolicyCodes.RuleSetInvalid, refused.Code);
    }

    [Fact]
    public async Task ADraftWithoutACounselStatusOrWithANonObjectBodyIsRefused()
    {
        var rules = Repository(new InMemoryRuleSetStore());

        var noCounsel = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.DraftAsync(RuleSetName, "v1", null, Body("{}"), "founder-1", default)
        );
        var noBody = await Assert.ThrowsAsync<RuleSetRefusedException>(() =>
            rules.DraftAsync(RuleSetName, "v1", "NOT_REVIEWED", Body("[]"), "founder-1", default)
        );

        Assert.Equal(PolicyCodes.CounselStatusMissing, noCounsel.Code);
        Assert.Equal(PolicyCodes.RuleSetBodyInvalid, noBody.Code);
    }

    // ───────────────────────── the Founder-only administration ─────────────────────────

    private static ControllerContext Http(string? role, bool stepUp)
    {
        var claims = new List<Claim> { new("participant_id", "founder-1") };
        if (role is not null)
            claims.Add(new("participant_role", role));
        if (stepUp)
        {
            claims.Add(new("amr", "mfa"));
            claims.Add(new("acr", "2"));
            claims.Add(
                new(
                    "auth_time",
                    DateTimeOffset.UtcNow.AddMinutes(-1).ToUnixTimeSeconds().ToString()
                )
            );
        }
        return new ControllerContext
        {
            HttpContext = new DefaultHttpContext
            {
                User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test")),
            },
        };
    }

    private static PolicyAdminController Admin(
        RuleSetRepository rules,
        string? role,
        bool stepUp = true
    ) => new(rules) { ControllerContext = Http(role, stepUp) };

    private static int StatusOf(IActionResult result) =>
        result switch
        {
            ContentResult content => content.StatusCode!.Value,
            StatusCodeResult code => code.StatusCode,
            ObjectResult value => value.StatusCode ?? 200,
            _ => 200,
        };

    private static string CodeOf(IActionResult result) =>
        JsonDocument
            .Parse(((ContentResult)result).Content!)
            .RootElement.GetProperty("code")
            .GetString()!;

    private static DraftRuleSetRequest Draft(
        string version = "v1",
        string? counsel = "NOT_REVIEWED",
        string body = "{}"
    ) => new(RuleSetName, version, counsel, Body(body));

    [Fact]
    public async Task OnlyTheFounderWithAFreshStepUpCanDraftPublishAndRetire()
    {
        var store = new InMemoryRuleSetStore();
        var rules = Repository(store);

        Assert.Equal(403, StatusOf(await Admin(rules, "staff").DraftAsync(Draft(), default)));
        var noStepUp = await Admin(rules, PlatformRoles.Founder, stepUp: false)
            .DraftAsync(Draft(), default);
        Assert.Equal("POLICY_RULE_SET_STEP_UP_REQUIRED", CodeOf(noStepUp));
        Assert.Equal(
            401,
            StatusOf(
                await new PolicyAdminController(rules)
                {
                    ControllerContext = new ControllerContext
                    {
                        HttpContext = new DefaultHttpContext(),
                    },
                }.DraftAsync(Draft(), default)
            )
        );
        Assert.Null(await store.FindVersionAsync(Tenant, Relationship, RuleSetName, "v1", default));

        var founder = Admin(rules, PlatformRoles.Founder);
        var created = Assert.IsType<ObjectResult>(await founder.DraftAsync(Draft(), default));
        Assert.Equal(201, created.StatusCode);
        var id = Guid.Parse(
            JsonSerializer.SerializeToElement(created.Value).GetProperty("ruleSetId").GetString()!
        );

        Assert.Equal(403, StatusOf(await Admin(rules, "staff").PublishAsync(id, default)));
        Assert.Equal(200, StatusOf(await founder.PublishAsync(id, default)));
        Assert.Equal("v1", (await rules.GetPublishedAsync(Tenant, Relationship, default))!.Version);
        Assert.Equal(403, StatusOf(await Admin(rules, "staff").RetireAsync(id, default)));
        Assert.Equal(200, StatusOf(await founder.RetireAsync(id, default)));
        Assert.Null(await rules.GetPublishedAsync(Tenant, Relationship, default));
    }

    [Fact]
    public async Task TheAdministrationRefusalsAreStableProblemCodes()
    {
        var rules = Repository(new InMemoryRuleSetStore());
        var founder = Admin(rules, PlatformRoles.Founder);

        var noCounsel = await founder.DraftAsync(Draft(counsel: null), default);
        var credential = await founder.DraftAsync(
            Draft(body: """{"secret":"abcdef123456"}"""),
            default
        );
        var created = Assert.IsType<ObjectResult>(await founder.DraftAsync(Draft(), default));
        var duplicate = await founder.DraftAsync(Draft(), default);
        var missing = await founder.PublishAsync(Guid.NewGuid(), default);
        var id = Guid.Parse(
            JsonSerializer.SerializeToElement(created.Value).GetProperty("ruleSetId").GetString()!
        );
        var retireDraft = await founder.RetireAsync(id, default);

        Assert.Equal(
            (422, "POLICY_COUNSEL_STATUS_MISSING"),
            (StatusOf(noCounsel), CodeOf(noCounsel))
        );
        Assert.Equal(
            (422, "POLICY_RULE_SET_CREDENTIAL_REFUSED"),
            (StatusOf(credential), CodeOf(credential))
        );
        Assert.Equal(
            (409, "POLICY_RULE_SET_VERSION_EXISTS"),
            (StatusOf(duplicate), CodeOf(duplicate))
        );
        Assert.Equal((404, "POLICY_RULE_SET_NOT_FOUND"), (StatusOf(missing), CodeOf(missing)));
        Assert.Equal(
            (409, "POLICY_RULE_SET_NOT_PUBLISHED"),
            (StatusOf(retireDraft), CodeOf(retireDraft))
        );
    }

    // ───────────────────────── the signed routes ─────────────────────────

    private sealed class Service(bool enabled) : IPolicyCheckService
    {
        public bool Enabled => enabled;

        public int Calls { get; private set; }

        public Task<PolicyCheckResult> CheckAsync(PolicyCheckRequest request, CancellationToken ct)
        {
            Calls++;
            throw new InvalidOperationException("must not be reached without a signed call");
        }

        public Task<PolicyCheckResult> RecheckAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        ) => CheckAsync(request, ct);
    }

    private static PolicyController Routes(IPolicyCheckService service) =>
        new(
            new PolicyWorkloadAuthority(
                new InferenceWorkloadValidator(
                    new ConfigurationBuilder().Build(),
                    TimeProvider.System
                )
            ),
            service,
            new InMemoryPolicyVerdictStore(),
            Microsoft.Extensions.Logging.Abstractions.NullLogger<PolicyController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };

    [Fact]
    public async Task EveryPolicyRouteAnswersAsIfItDidNotExistWhileThePolicySwitchIsOff()
    {
        var service = new Service(enabled: false);
        var routes = Routes(service);
        var body = Body("{}");

        Assert.Equal(404, StatusOf(await routes.CheckAsync(body, default)));
        Assert.Equal(404, StatusOf(await routes.RecheckAsync(body, default)));
        Assert.Equal(404, StatusOf(await routes.ReadVerdictAsync(body, default)));
        Assert.Equal(0, service.Calls);
    }

    [Fact]
    public async Task AnUnsignedCallToAPolicyRouteIsRefusedBeforeAnythingIsChecked()
    {
        var service = new Service(enabled: true);
        var routes = Routes(service);
        var body = Body("""{"relationshipId":"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"}""");

        Assert.Equal(403, StatusOf(await routes.CheckAsync(body, default)));
        Assert.Equal(403, StatusOf(await routes.RecheckAsync(body, default)));
        Assert.Equal(403, StatusOf(await routes.ReadVerdictAsync(body, default)));
        Assert.Equal(0, service.Calls);
    }
}

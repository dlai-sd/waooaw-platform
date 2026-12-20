// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using System.Security.Claims;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderViewAs;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderViewAs;

internal sealed class ViewAsClock(DateTimeOffset now) : TimeProvider
{
    public DateTimeOffset Now { get; set; } = now;

    public override DateTimeOffset GetUtcNow() => Now;
}

internal sealed class CapturingViewAsAudit : IViewAsAudit
{
    public List<ViewAsAuditRecord> Records { get; } = [];

    public bool Fail { get; set; }

    public void Record(ViewAsAuditRecord record)
    {
        if (Fail)
            throw new InvalidOperationException("The audit store is down.");
        Records.Add(record);
    }
}

internal sealed class FakeViewAsResolver : IViewAsCustomerResolver
{
    public CustomerWorkspaceMembership? Membership { get; set; }

    public string ActorIssuer { get; set; } = "https://idp.example/realms/waooaw";

    public string ActorSubject { get; set; } = "customer-actor-subject-9";

    public Exception? Throws { get; set; }

    public List<Guid> Asked { get; } = [];

    public Task<ViewedCustomer?> ResolveAsync(
        ClaimsPrincipal founder,
        Guid registrationId,
        CancellationToken cancellationToken
    )
    {
        Asked.Add(registrationId);
        if (Throws is not null)
            throw Throws;
        return Task.FromResult<ViewedCustomer?>(
            Membership is null ? null : new ViewedCustomer(Membership, ActorIssuer, ActorSubject)
        );
    }
}

/// <summary>One gate over fakes, with the Founder a signed-in web sign-in would be, and the switch off until a test turns it on.</summary>
internal sealed class Wc222ViewAsRig
{
    public const string FounderSubject = "founder-subject-1";
    public static readonly Guid Registration = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid Account = Guid.Parse("22222222-2222-2222-2222-222222222222");
    public static readonly Guid Tenant = Guid.Parse("33333333-3333-3333-3333-333333333333");
    public static readonly DateTimeOffset Start = new(2026, 12, 20, 9, 0, 0, TimeSpan.Zero);

    public Wc222ViewAsRig(bool switchOn = true)
    {
        Configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [FounderViewAsSwitch.ConfigurationKey] = switchOn ? "true" : null,
                }
            )
            .Build();
        Resolver.Membership = new CustomerWorkspaceMembership(
            Account,
            Tenant,
            Guid.NewGuid(),
            ["OWNER"]
        );
        Tickets = new ViewAsTicketService(new EphemeralDataProtectionProvider(), Clock);
        Gate = new FounderViewAsGate(
            Configuration,
            Tickets,
            Resolver,
            Audit,
            Clock,
            NullLogger<FounderViewAsGate>.Instance
        );
    }

    public IConfiguration Configuration { get; }

    public ViewAsClock Clock { get; } = new(Start);

    public CapturingViewAsAudit Audit { get; } = new();

    public FakeViewAsResolver Resolver { get; } = new();

    public ViewAsTicketService Tickets { get; }

    public FounderViewAsGate Gate { get; }

    public string Ticket(string founder = FounderSubject, Guid? registration = null) =>
        Tickets.Issue(founder, registration ?? Registration).Value;

    public static ClaimsPrincipal Principal(string subject, params string[] platformRoles)
    {
        var principal = new ClaimsPrincipal(
            new ClaimsIdentity(
                [
                    new Claim("sub", subject),
                    new Claim("email", $"{subject}@example.org"),
                    new Claim("email_verified", "true"),
                    new Claim("azp", "waooaw-web"),
                ],
                "Bearer"
            )
        );
        if (platformRoles.Length > 0)
        {
            var access = new ClaimsIdentity(PlatformRoles.ClaimSourceMarker, null, ClaimTypes.Role);
            foreach (var role in platformRoles)
                access.AddClaim(new Claim(ClaimTypes.Role, role));
            principal.AddIdentity(access);
        }
        return principal;
    }

    public static ClaimsPrincipal Founder() => Principal(FounderSubject, PlatformRoles.Founder);

    public static DefaultHttpContext Request(
        ClaimsPrincipal user,
        string? ticket,
        string method = "GET",
        string path = "/api/v1/professionals/mine"
    )
    {
        var context = new DefaultHttpContext { User = user };
        context.Request.Method = method;
        context.Request.Path = path;
        context.Request.QueryString = new QueryString("?secret=1");
        if (ticket is not null)
            context.Request.Headers[FounderViewAsSwitch.HeaderName] = ticket;
        return context;
    }
}

public sealed class Wc222ViewAsGateTests
{
    [Fact]
    public async Task ARequestWithoutTheViewHeaderIsTheCallersOwnAndWritesNoAudit()
    {
        var rig = new Wc222ViewAsRig();

        var decision = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), null),
            default
        );

        Assert.Same(ViewAsDecision.NotRequested, decision);
        Assert.Empty(rig.Audit.Records);
        Assert.Empty(rig.Resolver.Asked);
    }

    [Theory]
    [InlineData("GET")]
    [InlineData("HEAD")]
    public async Task AFounderWithTheSwitchOnIsServedAsTheViewedCustomerAndEveryRequestIsAudited(
        string method
    )
    {
        var rig = new Wc222ViewAsRig();
        var context = Wc222ViewAsRig.Request(
            Wc222ViewAsRig.Founder(),
            rig.Ticket(),
            method,
            "/api/v1/employment/relationships"
        );

        var decision = await rig.Gate.EvaluateAsync(context, default);

        Assert.Null(decision.Refusal);
        Assert.Equal(Wc222ViewAsRig.Account, decision.Membership!.AccountId);
        Assert.Equal(Wc222ViewAsRig.Tenant, decision.Membership.TenantId);
        Assert.Equal(
            FounderViewAsSwitch.ReadOnlyMode,
            context.Response.Headers[FounderViewAsSwitch.ModeHeaderName].ToString()
        );
        var record = Assert.Single(rig.Audit.Records);
        Assert.Equal(ViewAsAuditRecord.Request, record.Event);
        Assert.Equal(Wc222ViewAsRig.FounderSubject, record.ActorId);
        Assert.Equal(Wc222ViewAsRig.Registration, record.RegistrationId);
        Assert.Equal(Wc222ViewAsRig.Account, record.AccountId);
        Assert.Equal(method, record.Method);
        Assert.Equal("/api/v1/employment/relationships", record.Route);
    }

    [Theory]
    [InlineData("POST")]
    [InlineData("PUT")]
    [InlineData("PATCH")]
    [InlineData("DELETE")]
    public async Task EveryMethodExceptGetAndHeadIsRefusedWhileViewingAndNeverReachesTheCustomer(
        string method
    )
    {
        var rig = new Wc222ViewAsRig();

        var decision = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), rig.Ticket(), method),
            default
        );

        Assert.Equal(new ViewAsRefusal(403, "VIEW_AS_READ_ONLY"), decision.Refusal);
        Assert.Null(decision.Membership);
        Assert.Empty(rig.Resolver.Asked);
        Assert.Equal(ViewAsAuditRecord.Refused, Assert.Single(rig.Audit.Records).Event);
    }

    [Fact]
    public async Task WithTheSwitchOffTheHeaderIsRefusedAndNotQuietlyServedAsTheFounder()
    {
        var rig = new Wc222ViewAsRig(switchOn: false);

        var decision = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), rig.Ticket()),
            default
        );

        Assert.Equal(new ViewAsRefusal(403, "VIEW_AS_DISABLED"), decision.Refusal);
        Assert.Empty(rig.Resolver.Asked);
    }

    [Fact]
    public async Task OnlyTheStoredFounderGrantCountsNotACustomerAnAdministratorOrARoleTheTokenClaims()
    {
        var rig = new Wc222ViewAsRig();
        var tokenOnly = Wc222ViewAsRig.Principal("customer-subject-1");
        tokenOnly.Identities.First().AddClaim(new Claim("role", "founder"));
        tokenOnly.Identities.First().AddClaim(new Claim(ClaimTypes.Role, "founder"));
        var callers = new[]
        {
            Wc222ViewAsRig.Principal("customer-subject-1"),
            Wc222ViewAsRig.Principal(
                "admin-subject-0001",
                PlatformRoles.PricingAdmin,
                "operations_authority"
            ),
            tokenOnly,
        };

        foreach (var caller in callers)
        {
            var decision = await rig.Gate.EvaluateAsync(
                Wc222ViewAsRig.Request(caller, rig.Ticket(Wc222ViewAsGateKit.SubjectOf(caller))),
                default
            );

            Assert.Equal(new ViewAsRefusal(403, "VIEW_AS_FOUNDER_ONLY"), decision.Refusal);
        }

        Assert.Empty(rig.Resolver.Asked);
        Assert.All(
            rig.Audit.Records,
            record => Assert.Equal(ViewAsAuditRecord.Refused, record.Event)
        );
    }

    [Fact]
    public async Task ATicketIsRefusedWhenItEndedWasChangedOrBelongsToAnotherFounder()
    {
        var rig = new Wc222ViewAsRig();
        var ticket = rig.Ticket();
        var other = rig.Ticket("another-founder-1");
        var founder = Wc222ViewAsRig.Founder();

        var changed = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(founder, ticket[..^2] + (ticket.EndsWith("AA") ? "BB" : "AA")),
            default
        );
        var elsewhere = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(founder, other),
            default
        );
        rig.Clock.Now += FounderViewAsSwitch.Lifetime;
        var ended = await rig.Gate.EvaluateAsync(Wc222ViewAsRig.Request(founder, ticket), default);

        Assert.Equal("VIEW_AS_ENDED", changed.Refusal!.Code);
        Assert.Equal("VIEW_AS_DENIED", elsewhere.Refusal!.Code);
        Assert.Equal("VIEW_AS_ENDED", ended.Refusal!.Code);
        Assert.Empty(rig.Resolver.Asked);
    }

    [Theory]
    [InlineData("/api/v1/identity/login-methods")]
    [InlineData("/api/v1/identity/phone-changes")]
    [InlineData("/api/v1/identity/registrations/11111111-1111-1111-1111-111111111111")]
    [InlineData("/api/v1/customer-data-requests")]
    [InlineData("/api/v1/customer/billing/documents/11111111-1111-1111-1111-111111111111")]
    [InlineData("/api/v1/employment/relationships/1/evidence-export")]
    [InlineData("/api/v1/provider-connections/google/token")]
    public async Task RoutesThatShowSignInPaymentOrOneTimeCodeMaterialNeverShowThroughAView(
        string path
    )
    {
        var rig = new Wc222ViewAsRig();

        var decision = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), rig.Ticket(), "GET", path),
            default
        );

        Assert.Equal("VIEW_AS_ROUTE_NOT_AVAILABLE", decision.Refusal!.Code);
        Assert.Empty(rig.Resolver.Asked);
    }

    [Fact]
    public async Task ACustomerWhoCannotBeResolvedIsRefusedAndADependencyFailureIsUnavailable()
    {
        var rig = new Wc222ViewAsRig();
        rig.Resolver.Membership = null;
        var missing = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), rig.Ticket()),
            default
        );
        rig.Resolver.Throws = new CustomerWorkspaceException(
            CustomerWorkspaceError.DependencyUnavailable
        );
        var down = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), rig.Ticket()),
            default
        );

        Assert.Equal(new ViewAsRefusal(403, "VIEW_AS_CUSTOMER_UNAVAILABLE"), missing.Refusal);
        Assert.Equal(new ViewAsRefusal(503, "VIEW_AS_UNAVAILABLE"), down.Refusal);
        Assert.All(
            rig.Audit.Records,
            record => Assert.Equal(ViewAsAuditRecord.Refused, record.Event)
        );
    }

    [Fact]
    public async Task AViewThatCannotBeAuditedIsNotServed()
    {
        var rig = new Wc222ViewAsRig();
        rig.Audit.Fail = true;

        var decision = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), rig.Ticket()),
            default
        );

        Assert.Null(decision.Membership);
        Assert.Equal(new ViewAsRefusal(503, "VIEW_AS_UNAVAILABLE"), decision.Refusal);
    }

    [Fact]
    public async Task TheAuditHoldsIdentifiersAndThePathOnlyNeverTheQueryATicketOrAName()
    {
        var rig = new Wc222ViewAsRig();
        var ticket = rig.Ticket();

        await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(Wc222ViewAsRig.Founder(), ticket),
            default
        );

        var text = string.Join("|", rig.Audit.Records.Select(record => record.ToString()));
        Assert.DoesNotContain("secret=1", text);
        Assert.DoesNotContain(ticket, text);
        Assert.DoesNotContain("example.org", text);
    }
}

internal static class Wc222ViewAsGateKit
{
    public static string SubjectOf(ClaimsPrincipal principal) => principal.FindFirstValue("sub")!;
}

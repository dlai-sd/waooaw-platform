// Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §7 T7-07 (WC220-R068, WC220-R036, WC220-R039)
// Constitutional basis: C-001, C-059, C-101

using System.Net;
using System.Security.Claims;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

/// <summary>
/// Payback from the package price net of the Founder-entered delivery cost and the measured acquisition cost of real hires, the plain
/// "not entered" state, and the measured cost report the Founder reviews.
/// </summary>
public sealed class TrialMeasuredCostAndPaybackTests
{
    private sealed class FakeSource(MonthlyContribution contribution) : IMonthlyContributionSource
    {
        public Task<long?> MonthlyContributionPaiseAsync(string agentType, CancellationToken ct) =>
            Task.FromResult(contribution.ContributionPaise);

        public Task<MonthlyContribution> ContributionAsync(string agentType, CancellationToken ct) =>
            Task.FromResult(contribution);
    }

    private static TrialEconomicsService Board(FakeBilling billing, IMonthlyContributionSource source) =>
        new(
            billing,
            new MemoryHireLinks(),
            new MemoryFunnel(),
            new MemoryQueue(),
            source,
            new AgentTypeDomainTagResolver(),
            Kit.Config((TrialEndHireSwitches.MinCohortKey, "3")),
            new TestClock(Kit.T0)
        );

    private static TrialCostRow Row(long settled, string outcome, Guid id) =>
        new(id, Kit.ProfessionalType, Kit.T0, 20000, settled, [], outcome);

    private static FakeBilling ThreeTrials(out Guid real, out Guid simulated)
    {
        real = Guid.NewGuid();
        simulated = Guid.NewGuid();
        return new FakeBilling
        {
            Cost = [Row(1000, "CONVERTED", real), Row(3000, "CONVERTED", simulated), Row(2000, "ACTIVE", Guid.NewGuid())],
            Modes = [new TrialHireMode(real, "PROVIDER"), new TrialHireMode(simulated, "SIMULATED")],
        };
    }

    [Fact]
    public async Task R068_payback_is_cost_per_real_hire_over_the_price_net_of_the_entered_delivery_cost_and_shows_its_parts()
    {
        var billing = ThreeTrials(out _, out _);

        var view = await Board(billing, new FakeSource(new MonthlyContribution(1500, 2000, 500, null))).GetAsync("2026-W51", default);

        Assert.Equal(6000, view.CostPerHire.Paise); // 6000 over the one real hire; the simulated hire is counted apart
        Assert.Equal(4.0, view.PaybackMonths.Value);
        Assert.Equal(1, view.SimulatedHires);
        Assert.Equal(new PaybackBasis(2000, 500, 1500), view.PaybackBasis);
    }

    [Fact]
    public async Task R068_without_an_entered_delivery_cost_payback_says_so_and_never_shows_a_number()
    {
        var billing = ThreeTrials(out _, out _);
        var notEntered = new MonthlyContribution(null, 2000, null, "DELIVERY_COST_NOT_ENTERED");

        var view = await Board(billing, new FakeSource(notEntered)).GetAsync("2026-W51", default);

        Assert.True(view.CostPerHire.Readable);
        Assert.False(view.PaybackMonths.Readable);
        Assert.Null(view.PaybackMonths.Value);
        Assert.Equal("DELIVERY_COST_NOT_ENTERED", view.PaybackMonths.Reason);
        Assert.Equal(new PaybackBasis(2000, null, null), view.PaybackBasis);
    }

    [Fact]
    public async Task R068_a_delivery_cost_that_leaves_no_contribution_is_said_plainly()
    {
        var billing = ThreeTrials(out _, out _);

        var view = await Board(billing, new FakeSource(new MonthlyContribution(null, 2000, 2500, "NO_POSITIVE_CONTRIBUTION")))
            .GetAsync("2026-W51", default);

        Assert.Equal("NO_POSITIVE_CONTRIBUTION", view.PaybackMonths.Reason);
    }

    // ----- the contribution is read from billing's pricing source -----

    private sealed class StubHandler(Func<HttpRequestMessage, HttpResponseMessage> respond) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken) =>
            Task.FromResult(respond(request));
    }

    private sealed class StubFactory(HttpMessageHandler handler) : IHttpClientFactory
    {
        public HttpClient CreateClient(string name) =>
            new(handler, disposeHandler: false) { BaseAddress = new Uri("http://billing.test") };
    }

    private static HttpResponseMessage Json(string body, HttpStatusCode status = HttpStatusCode.OK) =>
        new(status) { Content = new StringContent(body, Encoding.UTF8, "application/json") };

    private static BillingMonthlyContributionSource Source(string body, HttpStatusCode status = HttpStatusCode.OK) =>
        new(new StubFactory(new StubHandler(_ => Json(body, status))));

    [Fact]
    public async Task R068_the_contribution_is_the_monthly_price_less_the_delivery_cost_billing_holds()
    {
        var package = """{"agentType":"DMA","packages":[{"monthlyBasePricePaise":84746,"deliveryCostPaisePerMonth":30000}]}""";

        var contribution = await Source(package).ContributionAsync("DMA", default);

        Assert.Equal(new MonthlyContribution(54746, 84746, 30000, null), contribution);
        Assert.Equal(54746, await Source(package).MonthlyContributionPaiseAsync("DMA", default));
    }

    [Theory]
    [InlineData("""{"agentType":"DMA","packages":[{"monthlyBasePricePaise":84746}]}""", "DELIVERY_COST_NOT_ENTERED")]
    [InlineData("""{"agentType":"DMA","packages":[{"monthlyBasePricePaise":84746,"deliveryCostPaisePerMonth":null}]}""", "DELIVERY_COST_NOT_ENTERED")]
    [InlineData("""{"agentType":"DMA","packages":[{"monthlyBasePricePaise":100,"deliveryCostPaisePerMonth":100}]}""", "NO_POSITIVE_CONTRIBUTION")]
    [InlineData("""{"agentType":"DMA","packages":[]}""", "PACKAGE_NOT_FOUND")]
    [InlineData("""{"agentType":"DMA","packages":[{"monthlyBasePricePaise":1},{"monthlyBasePricePaise":2}]}""", "PACKAGE_AMBIGUOUS")]
    [InlineData("""not json""", "CONTRIBUTION_NOT_READ")]
    public async Task R068_the_source_says_why_it_cannot_give_a_contribution_and_never_guesses(string body, string reason)
    {
        var contribution = await Source(body).ContributionAsync("DMA", default);

        Assert.Null(contribution.ContributionPaise);
        Assert.Equal(reason, contribution.Reason);
        Assert.Null(await Source(body).MonthlyContributionPaiseAsync("DMA", default));
    }

    [Fact]
    public async Task R068_an_unreachable_billing_owner_is_not_read_rather_than_guessed()
    {
        var contribution = await Source("{}", HttpStatusCode.ServiceUnavailable).ContributionAsync("DMA", default);

        Assert.Equal("CONTRIBUTION_NOT_READ", contribution.Reason);
    }

    // ----- the measured cost report -----

    private sealed class FakeReport(JsonElement? report) : ITrialCostReportReader
    {
        public (DateTimeOffset? From, DateTimeOffset? To)? Asked { get; private set; }

        public Task<JsonElement?> GetAsync(DateTimeOffset? from, DateTimeOffset? to, CancellationToken ct)
        {
            Asked = (from, to);
            return Task.FromResult(report);
        }
    }

    private static JsonElement Report() =>
        JsonDocument.Parse(
            """{"label":"PROPOSAL_FOUNDER_REVIEWS","minimumSampleCalls":30,"components":[{"component":"observe.read","calls":3,"status":"TOO_FEW_TO_READ","proposedPaisePerUnit":null}]}"""
        ).RootElement.Clone();

    [Fact]
    public async Task R068_the_report_reads_the_cohort_week_or_every_call_and_says_it_is_a_proposal()
    {
        var reader = new FakeReport(Report());
        var service = new TrialCostReportService(reader);

        var week = await service.GetAsync("2026-W51", default);
        var asked = reader.Asked!.Value;
        var all = await service.GetAsync(null, default);

        Assert.Equal(("2026-W51", true, "PROPOSAL_FOUNDER_REVIEWS"), (week.CohortWeek, week.Available, week.Label));
        Assert.Equal(TrialEconomicsService.WeekStart("2026-W51"), asked.From);
        Assert.Equal(TrialEconomicsService.WeekStart("2026-W51")!.Value.AddDays(7), asked.To);
        Assert.Null(all.CohortWeek);
        Assert.Null(reader.Asked!.Value.From);
    }

    [Fact]
    public async Task R068_an_unreadable_billing_owner_gives_no_report_and_no_figure()
    {
        var view = await new TrialCostReportService(new FakeReport(null)).GetAsync(null, default);

        Assert.False(view.Available);
        Assert.Null(view.Report);
    }

    private static FounderTrialCostReportController Controller(ITrialCostReportReader reader, IConfiguration configuration, ClaimsPrincipal user) =>
        new(new TrialCostReportService(reader), configuration, NullLogger<FounderTrialCostReportController>.Instance)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext { User = user } },
        };

    private static ClaimsPrincipal Person(string? role)
    {
        Claim[] claims =
            role is null
                ? []
                : [new Claim("participant_id", Guid.NewGuid().ToString()), new Claim(ClaimTypes.Role, role)];
        return new ClaimsPrincipal(new ClaimsIdentity(claims, role is null ? null : "test"));
    }

    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    [Fact]
    public async Task R068_only_a_signed_in_founder_reads_the_report_and_the_board_switch_gates_it()
    {
        var on = Kit.Config((TrialEndHireSwitches.BoardKey, "true"));
        var reader = new FakeReport(Report());

        var anonymous = await Controller(reader, on, Person(null)).GetAsync(null, default);
        var customer = await Controller(reader, on, Person("customer")).GetAsync(null, default);
        var off = await Controller(reader, Kit.Config(), Person(PlatformRoles.Founder)).GetAsync(null, default);
        var ok = await Controller(reader, on, Person(PlatformRoles.Founder)).GetAsync("2026-W51", default);
        var bad = await Controller(reader, on, Person(PlatformRoles.Founder)).GetAsync("soon", default);

        Assert.Equal(401, Assert.IsType<ContentResult>(anonymous).StatusCode);
        Assert.Equal(403, Assert.IsType<ContentResult>(customer).StatusCode);
        var offBody = JsonSerializer.SerializeToElement(Assert.IsType<OkObjectResult>(off).Value, Web);
        Assert.False(offBody.GetProperty("switchOn").GetBoolean());
        Assert.False(offBody.TryGetProperty("costReport", out _));
        var body = JsonSerializer.SerializeToElement(Assert.IsType<OkObjectResult>(ok).Value, Web);
        Assert.Equal("PROPOSAL_FOUNDER_REVIEWS", body.GetProperty("costReport").GetProperty("label").GetString());
        Assert.Equal(
            "TOO_FEW_TO_READ",
            body.GetProperty("costReport").GetProperty("report").GetProperty("components")[0].GetProperty("status").GetString()
        );
        Assert.Equal(400, Assert.IsType<ContentResult>(bad).StatusCode);
    }
}

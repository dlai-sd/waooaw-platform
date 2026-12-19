// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §7 T6-13 (WC220-R065, WC220-R036, WC220-R051)
// Constitutional basis: C-001, C-059, C-101

using System.Net;
using System.Text;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

/// <summary>
/// The payment confirmation mode as the Business Platform sees it: hire_paid is raised for either mode, the hire start says which mode
/// confirmed it, and the Founder board counts a simulated hire apart and never lets it into conversion, cost per hire or payback.
/// </summary>
public sealed class TrialPaymentModeTests
{
    private static readonly IConfiguration FunnelOn = Kit.Config((TrialEndHireSwitches.FunnelKey, "true"));

    private static HireStartRecord Start(string source, string mode, Guid? trialId = null) =>
        new(Kit.T0, "2026-12-18", source, trialId, null, mode);

    private static (HirePaidSignal Signal, MemoryFunnel Funnel) Signal(FakeBilling billing, IConfiguration? configuration = null)
    {
        var funnel = new MemoryFunnel();
        var service = new TrialFunnelService(funnel, configuration ?? FunnelOn, new TestClock(Kit.T0));
        return (new HirePaidSignal(billing, service, configuration ?? FunnelOn), funnel);
    }

    [Theory]
    [InlineData("PROVIDER", "PROVIDER")]
    [InlineData("SIMULATED", "SIMULATED")]
    public async Task R065_hire_paid_is_raised_once_per_completed_activation_for_either_mode(string source, string mode)
    {
        var (signal, funnel) = Signal(new FakeBilling { Start = Start(source, mode, Guid.NewGuid()) });

        Assert.True(await signal.TryEmitAsync("any_reference", default));

        var item = Assert.Single(funnel.Items);
        Assert.Equal("hire_paid", item.Name);
        Assert.Equal("J7_AFTER_PAYMENT", item.Step);
        Assert.Null(item.Domain);
        Assert.Equal("TRIAL_ENDING", item.Path);
    }

    [Fact]
    public async Task R065_hire_paid_is_not_raised_with_the_funnel_off_or_when_billing_has_no_hire_start_yet()
    {
        var (off, offFunnel) = Signal(new FakeBilling { Start = Start("PROVIDER", "PROVIDER") }, Kit.Config());
        var (unread, unreadFunnel) = Signal(new FakeBilling { Start = null });

        Assert.False(await off.TryEmitAsync("pay_1", default));
        Assert.False(await unread.TryEmitAsync("pay_1", default));
        Assert.Empty(offFunnel.Items);
        Assert.Empty(unreadFunnel.Items);
    }

    [Fact]
    public async Task R065_a_hire_paid_failure_never_breaks_the_activation_that_raised_it()
    {
        var funnel = new TrialFunnelService(new ThrowingFunnel(), FunnelOn, new TestClock(Kit.T0));
        var signal = new HirePaidSignal(new FakeBilling { Start = Start("PROVIDER", "PROVIDER") }, funnel, FunnelOn);

        Assert.False(await signal.TryEmitAsync("pay_1", default));
    }

    private sealed class ThrowingFunnel : ITrialFunnelStore
    {
        public Task AppendAsync(string eventName, string step, string? domainTag, string? pathTag, DateTimeOffset at, CancellationToken ct) =>
            throw new InvalidOperationException("store down");

        public Task<IReadOnlyList<FunnelCount>> CountAsync(DateTimeOffset from, DateTimeOffset to, CancellationToken ct) =>
            Task.FromResult<IReadOnlyList<FunnelCount>>([]);
    }

    // ----- the hire start the owner reads says which mode confirmed it -----

    private sealed class FakePayments(string? reference) : IHirePaymentReferenceLookup
    {
        public Task<string?> ForRelationshipAsync(Guid tenantId, Guid hireRelationshipId, CancellationToken ct) =>
            Task.FromResult(reference);
    }

    [Fact]
    public async Task R065_a_simulated_hire_start_is_labelled_and_says_no_money_was_taken_while_a_provider_start_says_nothing_extra()
    {
        var simulated = await new HireStartService(
            new FakePayments("sim_pay_1"),
            new FakeBilling { Start = Start("SIMULATED", "SIMULATED") }
        ).GetAsync(Kit.Tenant, Guid.NewGuid(), default);
        var real = await new HireStartService(
            new FakePayments("pay_1"),
            new FakeBilling { Start = Start("PROVIDER", "PROVIDER") }
        ).GetAsync(Kit.Tenant, Guid.NewGuid(), default);

        Assert.Equal(("SIMULATED", "SIMULATED"), (simulated.Source, simulated.ConfirmationMode));
        Assert.Contains("No money was taken", simulated.PlainMessage, StringComparison.Ordinal);
        Assert.Equal(("PROVIDER", "PROVIDER"), (real.Source, real.ConfirmationMode));
        Assert.Null(real.PlainMessage);
    }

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

    private static HttpResponseMessage Json(string body) =>
        new(HttpStatusCode.OK) { Content = new StringContent(body, Encoding.UTF8, "application/json") };

    [Fact]
    public async Task R065_the_reader_passes_on_the_mode_and_reads_a_record_from_before_the_mode_as_provider()
    {
        var trial = Guid.NewGuid();
        var reader = new HttpTrialBillingReader(
            new StubFactory(
                new StubHandler(request =>
                    request.RequestUri!.AbsolutePath switch
                    {
                        "/trial/hire-start/sim_pay_1" => Json(
                            """{"hire_started_at":"2026-12-18T09:30:00+00:00","hire_started_on":"2026-12-18","hire_started_at_source":"SIMULATED","confirmation_mode":"SIMULATED","provider_time_basis":null,"trial_id":null,"offer_disclosure":null}"""
                        ),
                        "/trial/hire-start/pay_old" => Json(
                            """{"hire_started_at":"2026-12-18T09:30:00+00:00","hire_started_on":"2026-12-18","hire_started_at_source":"PROVIDER","trial_id":null,"offer_disclosure":null}"""
                        ),
                        "/trial/hire-modes" => Json(
                            $$"""{"hires":[{"trialId":"{{trial}}","confirmationMode":"SIMULATED"}]}"""
                        ),
                        _ => new HttpResponseMessage(HttpStatusCode.NotFound),
                    }
                )
            )
        );

        var simulated = await reader.GetHireStartAsync("sim_pay_1", default);
        var old = await reader.GetHireStartAsync("pay_old", default);
        var modes = await reader.GetHireModesAsync(Kit.T0, Kit.T0.AddDays(7), default);

        Assert.Equal(("SIMULATED", "SIMULATED"), (simulated!.Source, simulated.ConfirmationMode));
        Assert.Equal("PROVIDER", old!.ConfirmationMode);
        Assert.Equal(new TrialHireMode(trial, "SIMULATED"), Assert.Single(modes!));
    }

    // ----- the board never mixes a simulated hire into real payback -----

    private sealed class Rig
    {
        public FakeBilling Billing { get; } = new();
        public MemoryHireLinks Links { get; } = new();
        public MemoryFunnel Funnel { get; } = new();
        public MemoryQueue Queue { get; } = new();

        public TrialEconomicsService Service(long? contribution = null) =>
            new(
                Billing,
                Links,
                Funnel,
                Queue,
                new FakeContribution(contribution),
                new AgentTypeDomainTagResolver(),
                Kit.Config((TrialEndHireSwitches.MinCohortKey, "2")),
                new TestClock(Kit.T0)
            );
    }

    private static TrialCostRow Row(long settled, string outcome, Guid id) =>
        new(id, Kit.ProfessionalType, Kit.T0, 20000, settled, [], outcome);

    [Fact]
    public async Task R065_payback_is_computed_from_real_hires_only_and_the_simulated_hire_is_counted_apart()
    {
        var rig = new Rig();
        var real = Guid.NewGuid();
        var simulated = Guid.NewGuid();
        rig.Billing.Cost = [Row(1000, "CONVERTED", real), Row(3000, "CONVERTED", simulated)];
        rig.Billing.Modes = [new TrialHireMode(real, "PROVIDER"), new TrialHireMode(simulated, "SIMULATED")];

        var view = await rig.Service(contribution: 1000).GetAsync("2026-W51", default);

        Assert.Equal(1, view.SimulatedHires);
        var cut = Assert.Single(view.ByDomain);
        Assert.Equal((1, 1), (cut.Hires, cut.SimulatedHires));
        Assert.Equal(0.5, view.Conversion.Value);
        Assert.Equal(4000, view.CostPerHire.Paise); // 4000 spent over 1 real hire; mixing the simulated hire in would read 2000
        Assert.Equal(4.0, view.PaybackMonths.Value);
        Assert.True(view.HireModesRead);
    }

    [Fact]
    public async Task R065_with_only_simulated_hires_nothing_real_is_claimed()
    {
        var rig = new Rig();
        var first = Guid.NewGuid();
        var second = Guid.NewGuid();
        rig.Billing.Cost = [Row(1000, "CONVERTED", first), Row(3000, "CONVERTED", second)];
        rig.Billing.Modes = [new TrialHireMode(first, "SIMULATED"), new TrialHireMode(second, "SIMULATED")];

        var view = await rig.Service(contribution: 1000).GetAsync("2026-W51", default);

        Assert.Equal(2, view.SimulatedHires);
        Assert.Equal(0.0, view.Conversion.Value);
        Assert.False(view.CostPerHire.Readable);
        Assert.Equal("ONLY_SIMULATED_HIRES", view.CostPerHire.Reason);
        Assert.Equal("ONLY_SIMULATED_HIRES", view.PaybackMonths.Reason);
    }

    [Fact]
    public async Task R065_when_the_hire_modes_cannot_be_read_payback_is_not_guessed()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000, "CONVERTED", Guid.NewGuid()), Row(3000, "CONVERTED", Guid.NewGuid())];
        rig.Billing.Modes = null;

        var view = await rig.Service(contribution: 1000).GetAsync("2026-W51", default);

        Assert.False(view.HireModesRead);
        Assert.False(view.PaybackMonths.Readable);
        Assert.Equal("HIRE_MODE_NOT_READ", view.PaybackMonths.Reason);
    }

    [Fact]
    public async Task R065_with_no_simulated_hire_the_board_is_the_delivered_board()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000, "CONVERTED", Guid.NewGuid()), Row(3000, "CONVERTED", Guid.NewGuid())];

        var view = await rig.Service(contribution: 1000).GetAsync("2026-W51", default);

        Assert.Equal(0, view.SimulatedHires);
        Assert.Equal(1.0, view.Conversion.Value);
        Assert.Equal(2000, view.CostPerHire.Paise);
        Assert.Equal(2.0, view.PaybackMonths.Value);
    }
}

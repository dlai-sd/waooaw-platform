// Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §Story 6 (R051 settle with actual metering)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc225SpendSettlementTests
{
    private sealed class Wired
    {
        public Wc225Billing Billing { get; } = new() { Maximum = 4 };
        public OperationalMandateV1 Mandate { get; } =
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);
        public Guid Execution { get; } = Guid.NewGuid();
        public IProfessionalReasoningReservations Reservations { get; }

        public Wired()
        {
            var mandates = new Wc225Mandates();
            mandates.ByIdempotency[Mandate.IdempotencyIdentity] = Wc225Kit.MandateJson(Mandate);
            Reservations = new BillingReasoningReservations(
                Billing,
                new InMemoryReasoningReservationLedger(new Wc225Clock(Wc225Kit.Now)),
                Wc225Kit.BothOn(),
                new Wc225Clock(Wc225Kit.Now),
                mandates: mandates
            );
        }

        public async Task<Wc225Billing.Held> ReserveAsync()
        {
            Assert.NotNull(await Reservations.ReserveAsync(Mandate, Execution, default));
            return Billing.ByExecution[Execution];
        }

        public Task CloseAsync(ReasoningSpend? spend) =>
            Reservations.CloseAsync(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                Mandate.IdempotencyIdentity,
                Execution,
                spend,
                default
            );
    }

    [Theory]
    [InlineData(1, 1)]
    [InlineData(3, 3)]
    [InlineData(4, 4)]
    public async Task ActualUnitsUpToTheHoldAreSettledAndTheRemainderGoesBack(
        long reported,
        long settled
    )
    {
        var wired = new Wired();
        var held = await wired.ReserveAsync();

        await wired.CloseAsync(new ReasoningSpend(reported, reported * 360, 2, "turn_1"));

        Assert.Equal(OfferingUsageStates.Settled, held.State);
        Assert.Equal(settled, held.ActualUnits);
    }

    [Fact]
    public async Task AZeroSpendReleasesTheWholeHold()
    {
        var wired = new Wired();
        var held = await wired.ReserveAsync();

        await wired.CloseAsync(new ReasoningSpend(0, 0, 0, "turn_1"));

        Assert.Equal(OfferingUsageStates.Released, held.State);
    }

    [Fact]
    public async Task ASpendAboveTheHoldIsClampedAndCountedNeverDropped()
    {
        var wired = new Wired();
        var held = await wired.ReserveAsync();
        var before = ReasoningMeteringAnomalies.Total;

        await wired.CloseAsync(new ReasoningSpend(9, 3240, 9, "turn_1"));

        Assert.Equal(OfferingUsageStates.Settled, held.State);
        Assert.Equal(4, held.ActualUnits);
        Assert.Equal(before + 1, ReasoningMeteringAnomalies.Total);
    }

    [Fact]
    public async Task AReplayedTerminalEventSettlesOnceAndChangesNothing()
    {
        var wired = new Wired();
        await wired.ReserveAsync();

        await wired.CloseAsync(new ReasoningSpend(2, 720, 2, "turn_1"));
        await wired.CloseAsync(new ReasoningSpend(2, 720, 2, "turn_1"));
        await wired.CloseAsync(null);

        Assert.Single(wired.Billing.Calls);
    }

    [Fact]
    public async Task WithoutASpendTodaysBehaviourStandsAndTheHoldIsReleasedWhenNoPassWasUsed()
    {
        var wired = new Wired();
        var held = await wired.ReserveAsync();

        await wired.CloseAsync(null);

        Assert.Equal(OfferingUsageStates.Released, held.State);
    }

    [Theory]
    [InlineData(
        """{"reasoningSpend":{"units":2,"estimatedPaise":720,"modelCalls":2,"turnRef":"turn_1"}}""",
        false,
        2L
    )]
    [InlineData("""{}""", false, -1L)]
    [InlineData("""{"reasoningSpend":null}""", false, -1L)]
    [InlineData(
        """{"reasoningSpend":{"units":-1,"estimatedPaise":0,"modelCalls":0,"turnRef":"t"}}""",
        true,
        -1L
    )]
    [InlineData("""{"reasoningSpend":{"units":"2"}}""", true, -1L)]
    public void TheTerminalEventSpendIsReadStrictly(string data, bool malformed, long units)
    {
        var (spend, bad) = ReasoningSpend.Read(JsonDocument.Parse(data).RootElement);

        Assert.Equal(malformed, bad);
        Assert.Equal(units, spend?.Units ?? -1);
    }
}

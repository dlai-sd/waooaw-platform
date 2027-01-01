// Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R020
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.TrialPlanner;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>The durable per-relationship turn lease: one execution at a time, the same execution again (a retry or a restart), takeover only after expiry.</summary>
public sealed class Wc236TurnLeaseTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private sealed class Clock : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = new(2027, 1, 1, 9, 0, 0, TimeSpan.Zero);

        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class NoKillSwitches : IKillSwitchStore
    {
        public Task AppendAsync(KillSwitchChange change, CancellationToken ct) =>
            Task.CompletedTask;

        public Task<bool> IsHeldAsync(string skillId, Guid relationshipId, CancellationToken ct) =>
            Task.FromResult(false);
    }

    private static JsonElement Body(string holder, bool release = false) =>
        JsonSerializer.SerializeToElement(
            new Dictionary<string, object?>
            {
                ["schemaVersion"] = "1.0",
                ["tenantId"] = Tenant,
                ["relationshipId"] = Relationship,
                ["op"] = TrialPlannerOps.TurnLease,
                ["holder"] = holder,
                ["leaseSeconds"] = release ? null : 60,
                ["release"] = release ? true : null,
            }
                .Where(item => item.Value is not null)
                .ToDictionary(item => item.Key, item => item.Value),
            Json
        );

    private static async Task<JsonElement> Run(TrialPlannerService service, JsonElement body) =>
        JsonSerializer.SerializeToElement(
            await service.RunAsync(TrialPlannerParser.Parse(body), default),
            Json
        );

    [Fact]
    public async Task OneExecutionHoldsTheLeaseAtATimeAndTheSameExecutionMayTakeItAgain()
    {
        var clock = new Clock();
        var service = new TrialPlannerService(
            new InMemoryTrialPlannerStore { Clock = clock },
            new NoKillSwitches()
        );

        Assert.True((await Run(service, Body("x:exec-a"))).GetProperty("granted").GetBoolean());
        Assert.False((await Run(service, Body("x:exec-b"))).GetProperty("granted").GetBoolean());
        Assert.True((await Run(service, Body("x:exec-a"))).GetProperty("granted").GetBoolean());

        await Run(service, Body("x:exec-a", release: true));
        Assert.True((await Run(service, Body("x:exec-b"))).GetProperty("granted").GetBoolean());
    }

    [Fact]
    public async Task AnExecutionThatDiedLosesTheLeaseWhenItExpiresAndOnlyTheHolderCanReleaseIt()
    {
        var clock = new Clock();
        var service = new TrialPlannerService(
            new InMemoryTrialPlannerStore { Clock = clock },
            new NoKillSwitches()
        );
        await Run(service, Body("x:exec-a"));

        await Run(service, Body("x:exec-b", release: true)); // not the holder: nothing is released
        Assert.False((await Run(service, Body("x:exec-b"))).GetProperty("granted").GetBoolean());

        clock.Now = clock.Now.AddSeconds(61);
        Assert.True((await Run(service, Body("x:exec-b"))).GetProperty("granted").GetBoolean());
    }

    [Fact]
    public void ALeaseCallWithNoHolderOrNoLifetimeIsRefused()
    {
        var bad = JsonSerializer.SerializeToElement(
            new Dictionary<string, object?>
            {
                ["schemaVersion"] = "1.0",
                ["tenantId"] = Tenant,
                ["relationshipId"] = Relationship,
                ["op"] = TrialPlannerOps.TurnLease,
            },
            Json
        );

        Assert.Throws<TrialPlannerException>(() => TrialPlannerParser.Parse(bad));
    }
}

/// <summary>The durable message order (WC236-R020): acceptance sequence, the message accepted before, the lease, and the grace.</summary>
public sealed class Wc236TurnOrderTests
{
    private static readonly DateTimeOffset T0 = new(2027, 1, 1, 9, 0, 0, TimeSpan.Zero);
    private static readonly TimeSpan Lifetime = TimeSpan.FromSeconds(60);
    private static readonly TimeSpan Grace = TimeSpan.FromSeconds(120);

    private static TurnGate Take(
        TurnOrderState state,
        string holder,
        long? sequence,
        long? previous,
        double seconds = 0
    ) => state.Acquire(holder, sequence, previous, T0.AddSeconds(seconds), Lifetime, Grace);

    [Fact]
    public void ALaterMessagePickedUpFirstWaitsForTheEarlierOneWhicheverWorkerTookItAndStartsWhenItIsDone()
    {
        var state = new TurnOrderState();

        Assert.Equal(TurnGate.BusyEarlier, Take(state, "x:two", 6, 4));
        Assert.Equal(TurnGate.Granted, Take(state, "x:one", 4, null));
        Assert.Equal(TurnGate.BusyHolder, Take(state, "x:two", 6, 4));
        state.Release("x:one", terminal: true);
        Assert.Equal(TurnGate.Granted, Take(state, "x:two", 6, 4));
        Assert.Equal("DONE", state.Entries.Single(entry => entry.Seq == 4).State);
    }

    [Fact]
    public void ARestartedHolderAndARetryAfterALostResponseResumeTheirOwnPlaceWithoutOvertaking()
    {
        var state = new TurnOrderState();
        Assert.Equal(TurnGate.Granted, Take(state, "x:one", 4, null));
        Assert.Equal(TurnGate.Granted, Take(state, "x:one", 4, null)); // the same execution again
        state.Release("x:one", terminal: true);
        Assert.Equal(TurnGate.Granted, Take(state, "x:two", 6, 4));

        Assert.Equal(TurnGate.BusyHolder, Take(state, "x:one", 4, null)); // the retry waits for the running message
        state.Release("x:two", terminal: true);
        Assert.Equal(TurnGate.Granted, Take(state, "x:one", 4, null)); // and then finds its place DONE: a replay
    }

    [Fact]
    public void AFailedTurnKeepsItsPlaceAndTheNextMessageWaitsForItsRetry()
    {
        var state = new TurnOrderState();
        Take(state, "x:one", 4, null);
        state.Release("x:one", terminal: false);

        Assert.Equal(TurnGate.BusyEarlier, Take(state, "x:two", 6, 4));
        Assert.Equal(TurnGate.Granted, Take(state, "x:one", 4, null));
    }

    [Fact]
    public void AnEarlierTurnWhoseLeaseExpiredIsRecordedAbandonedAndTheNextMessageGoesOn()
    {
        var state = new TurnOrderState();
        Take(state, "x:one", 4, null);

        Assert.Equal(TurnGate.BusyHolder, Take(state, "x:two", 6, 4, seconds: 30));
        Assert.Equal(TurnGate.Granted, Take(state, "x:two", 6, 4, seconds: 61));
        Assert.Equal("ABANDONED", state.Entries.Single(entry => entry.Seq == 4).State);
    }

    [Fact]
    public void AnEarlierMessageThatNeverArrivesIsWaitedForOnlyForTheGrace()
    {
        var state = new TurnOrderState();

        Assert.Equal(TurnGate.BusyEarlier, Take(state, "x:two", 6, 4));
        Assert.Equal(TurnGate.BusyEarlier, Take(state, "x:two", 6, 4, seconds: 119));
        Assert.Equal(TurnGate.Granted, Take(state, "x:two", 6, 4, seconds: 121));
        Assert.Equal("ABANDONED", state.Entries.Single(entry => entry.Seq == 4).State);
    }

    [Fact]
    public async Task TheStateRoundTripsThroughItsOwnJsonAndStaysSmall()
    {
        var state = new TurnOrderState();
        for (long seq = 1; seq <= 40; seq++)
        {
            Take(state, $"x:{seq}", seq, seq - 1 == 0 ? null : seq - 1, seconds: 200 * seq);
            state.Release($"x:{seq}", terminal: true);
        }

        var text = state.ToJson();
        var again = TurnOrderState.Parse(text);

        Assert.True(text.Length < 3000);
        Assert.Equal(TurnOrderState.MaximumEntries, again.Entries.Count);
        Assert.Null(again.Lease);
        await Task.CompletedTask;
    }

    [Fact]
    public async Task TheInMemoryStoreOrdersTwoWorkersByTheSameRules()
    {
        var store = new InMemoryTrialPlannerStore { Clock = new FixedClock(T0) };
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();

        Assert.Equal(
            TurnGate.BusyEarlier,
            await store.AcquireLeaseAsync(
                tenant,
                relationship,
                "x:two",
                Lifetime,
                6,
                4,
                Grace,
                default
            )
        );
        Assert.Equal(
            TurnGate.Granted,
            await store.AcquireLeaseAsync(
                tenant,
                relationship,
                "x:one",
                Lifetime,
                4,
                null,
                Grace,
                default
            )
        );
        await store.ReleaseLeaseAsync(tenant, relationship, "x:one", true, default);
        Assert.Equal(
            TurnGate.Granted,
            await store.AcquireLeaseAsync(
                tenant,
                relationship,
                "x:two",
                Lifetime,
                6,
                4,
                Grace,
                default
            )
        );
    }

    private sealed class FixedClock(DateTimeOffset now) : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => now;
    }
}

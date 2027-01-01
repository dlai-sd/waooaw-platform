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

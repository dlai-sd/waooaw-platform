// Implements: work-contracts/WC-042-wbe-s7-onboarding-payment-renewal-saga.md §WC042-04; work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.6 (WC227-R009)
// constitutional_basis: C-049 (disclosure in degraded mode), C-059, C-090
using FluentAssertions;
using Temporalio.Activities;
using Temporalio.Client;
using Temporalio.Exceptions;
using Temporalio.Worker;
using Waooaw.BusinessPlatform.Workflows;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>Records which renewal-failure activities ran and in what order; the real activities call other services over HTTP.</summary>
internal sealed class RenewalTrackingActivities
{
    public List<string> Order { get; } = [];
    public bool PauseShouldFail { get; set; }

    [Activity]
    public Task SendPaymentFailureAlertAsync(string customerId, string contractId)
    {
        Order.Add("DAY1_ALERT");
        return Task.CompletedTask;
    }

    [Activity]
    public Task SetDegradedModeAsync(string customerId, string contractId, string agentType)
    {
        Order.Add("DAY3_DEGRADED");
        return Task.CompletedTask;
    }

    [Activity]
    public Task PauseCampaignsAsync(string customerId, string agentType)
    {
        Order.Add("DAY7_PAUSE_ATTEMPT");
        if (PauseShouldFail)
            throw new ApplicationFailureException("campaign pause refused");
        Order.Add("DAY7_PAUSED");
        return Task.CompletedTask;
    }

    [Activity]
    public Task SuspendContractAsync(string customerId, string contractId)
    {
        Order.Add("DAY7_SUSPENDED");
        return Task.CompletedTask;
    }

    [Activity]
    public Task TerminateContractAsync(string customerId, string contractId)
    {
        Order.Add("DAY14_TERMINATED");
        return Task.CompletedTask;
    }
}

/// <summary>
/// The renewal-failure saga (day 1, 3, 7, 14) on the pinned Temporal time-skipping server: the real workflow and its real timers run with
/// skipped time, so a two-week sequence is exercised in seconds without bypassing any step.
/// </summary>
public sealed class RenewalFailureSagaTests
{
    private static readonly WorkflowOptions Options = new("renewal-test", taskQueue: "renewal-q");

    private static RenewalFailureInput Input(DateTimeOffset failedAt) =>
        new("contract-1", "customer-1", "DIGITAL_MARKETING", failedAt);

    private static async Task RunAsync(RenewalFailureInput input, RenewalTrackingActivities activities)
    {
        await using var env = await PinnedTemporalTestEnvironment.StartTimeSkippingAsync();
        using var worker = new TemporalWorker(
            env.Client,
            new TemporalWorkerOptions("renewal-q")
                .AddWorkflow<RenewalFailureSaga>()
                .AddAllActivities(activities)
        );
        await worker.ExecuteAsync(async () =>
        {
            var handle = await env.Client.StartWorkflowAsync(
                (RenewalFailureSaga saga) => saga.RunAsync(input),
                Options
            );
            await handle.GetResultAsync();
        });
    }

    [Fact]
    public async Task Saga_RunsTheFourStagesInOrderAcrossFourteenDays()
    {
        var activities = new RenewalTrackingActivities();

        await RunAsync(Input(DateTimeOffset.UtcNow), activities);

        activities
            .Order.Should()
            .Equal(
                "DAY1_ALERT",
                "DAY3_DEGRADED",
                "DAY7_PAUSE_ATTEMPT",
                "DAY7_PAUSED",
                "DAY7_SUSPENDED",
                "DAY14_TERMINATED"
            );
    }

    [Fact]
    public async Task Saga_PausesCampaignsBeforeSuspendingTheContract()
    {
        var activities = new RenewalTrackingActivities();

        await RunAsync(Input(DateTimeOffset.UtcNow), activities);

        activities.Order.IndexOf("DAY7_PAUSED").Should().BeLessThan(activities.Order.IndexOf("DAY7_SUSPENDED"));
    }

    [Fact]
    public async Task Saga_WhenTheCampaignPauseFails_NeverSuspendsOrTerminates()
    {
        var activities = new RenewalTrackingActivities { PauseShouldFail = true };

        var act = () => RunAsync(Input(DateTimeOffset.UtcNow), activities);

        await act.Should().ThrowAsync<WorkflowFailedException>();
        activities.Order.Should().Contain("DAY7_PAUSE_ATTEMPT");
        activities.Order.Should().NotContain("DAY7_SUSPENDED").And.NotContain("DAY14_TERMINATED");
        activities.Order.Count(step => step == "DAY7_PAUSE_ATTEMPT").Should().Be(3, "the retry policy allows three attempts");
    }

    [Fact]
    public async Task Saga_ForAFailureThatIsAlreadyOldRunsEveryStageImmediatelyInOrder()
    {
        var activities = new RenewalTrackingActivities();

        await RunAsync(Input(DateTimeOffset.UtcNow.AddDays(-30)), activities);

        activities.Order.Should().HaveCount(6);
        activities.Order[0].Should().Be("DAY1_ALERT");
        activities.Order[^1].Should().Be("DAY14_TERMINATED");
    }
}

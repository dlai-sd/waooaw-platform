// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R005, WC217-R006, WC217-R008, WC217-R012, WC217-R021
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>The worker and the reconciler it runs: observe the provider, settle what is proven, never publish.</summary>
public sealed class ReconciliationWorkerTests
{
    private static MetaContainerStatus Status(string code) => new(code, null);

    private static Queue<MetaContainerStatus> Script(params string[] codes) =>
        new(codes.Select(Status));

    /// <summary>Leaves an intent waiting in RECONCILING with a container that was never published (three polls in progress).</summary>
    private static async Task<PublicationRig> WaitingAsync(params string[] thenCodes)
    {
        var rig = new PublicationRig();
        rig.Meta.Script["c1"] = Script([
            MetaContainerStatusCodes.InProgress,
            MetaContainerStatusCodes.InProgress,
            MetaContainerStatusCodes.InProgress,
            .. thenCodes,
        ]);
        var waiting = await rig.PublishAsync();
        Assert.Equal(MetaPublishCodes.ContainerInProgress, waiting.Receipt.Code);
        return rig;
    }

    /// <summary>Leaves an intent waiting after a publish timeout: the publish call was made, so it can only ever be read.</summary>
    private static async Task<PublicationRig> TimedOutAsync()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(new MetaPublishException(MetaPublishFailure.Unavailable));
        await rig.PublishAsync();
        return rig;
    }

    private sealed class ExplodingSettler : IPublicationItemSettler
    {
        public Task SettleAsync(PublicationSettlement settlement, CancellationToken ct) =>
            throw new InvalidOperationException("db down");
    }

    private sealed class ExplodingTimeline : IPublicationTimeline
    {
        public Task RecordAsync(PublicationTimelineEntry entry, CancellationToken ct) =>
            throw new InvalidOperationException("ledger down");
    }

    [Fact]
    public async Task AnIntentThatNeverReachedTheProviderIsFailedOnlyAfterTheBoundedTime()
    {
        var rig = new PublicationRig();
        var (intent, _) = await rig.Store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            "no-step-key-1",
            "digest-x",
            default
        );
        await rig.Store.SaveAsync(
            intent with
            {
                State = PublicationStates.Reconciling,
                UpdatedAt = PublicationKit.Now,
            },
            default
        );

        await rig.Reconciler.RunOnceAsync(default);
        var early = await rig.IntentAsync("no-step-key-1");
        rig.Clock.Value = PublicationKit.Now.AddHours(25);
        await rig.Reconciler.RunOnceAsync(default);
        var late = await rig.IntentAsync("no-step-key-1");

        Assert.Equal(PublicationStates.Reconciling, early.State);
        Assert.Equal(
            (PublicationStates.Failed, PublicationCodes.ProviderUnavailable),
            (late.State, late.Code)
        );
        Assert.Empty(rig.Meta.StatusReads);
    }

    [Fact]
    public async Task AContainerThatTheProviderReportsAsErrorFailsTheIntentAndTheItem()
    {
        var rig = await WaitingAsync(MetaContainerStatusCodes.Error);

        await rig.Reconciler.RunOnceAsync(default);
        var intent = await rig.IntentAsync();

        Assert.Equal(
            (PublicationStates.Failed, MetaPublishCodes.ContentRejected),
            (intent.State, intent.Code)
        );
        Assert.Equal(
            PublicationItemStates.PublishFailed,
            Assert.Single(rig.Settler.Settlements).ItemState
        );
        Assert.Contains(rig.Timeline.Entries, entry => entry.State == PublicationStates.Failed);
        Assert.Contains(rig.Media.Settled, key => key == "slot-key-0001");
    }

    [Fact]
    public async Task AnExpiredContainerThatWasPublishedIsOutcomeUnknownAndOneThatWasNotWaitsForARequestToResume()
    {
        var published = await TimedOutAsync();
        published.Meta.Script["c1"] = Script(MetaContainerStatusCodes.Expired);
        var waiting = await WaitingAsync(
            MetaContainerStatusCodes.Expired,
            MetaContainerStatusCodes.Expired
        );

        await published.Reconciler.RunOnceAsync(default);
        await waiting.Reconciler.RunOnceAsync(default);
        var first = await waiting.IntentAsync();
        await waiting.Reconciler.RunOnceAsync(default);
        var second = await waiting.IntentAsync();

        Assert.Equal(
            (PublicationStates.OutcomeUnknown, MetaPublishCodes.ContainerExpired),
            ((await published.IntentAsync()).State, (await published.IntentAsync()).Code)
        );
        Assert.Equal(
            (PublicationStates.Reconciling, MetaPublishCodes.ContainerExpired),
            (first.State, first.Code)
        );
        Assert.Equal(first, second);
        Assert.Empty(waiting.Settler.Settlements);
        Assert.Single(waiting.Log, entry => entry == "provider.create");
    }

    [Fact]
    public async Task AStopStopsAnIntentThatWasNeverPublishedAndTheWorkerNeverPublishesItself()
    {
        var rig = await WaitingAsync(MetaContainerStatusCodes.Finished);
        rig.Stop.State = new PublicationStopState(false, false, true);

        await rig.Reconciler.RunOnceAsync(default);
        var intent = await rig.IntentAsync();

        Assert.Equal(
            (PublicationStates.Stopped, PublicationCodes.Stopped),
            (intent.State, intent.Code)
        );
        Assert.DoesNotContain(rig.Log, entry => entry == "provider.publish");
    }

    [Fact]
    public async Task AFinishedContainerThatWasNeverPublishedKeepsWaitingForTheRequestAndAProviderThatCannotBeReadChangesNothing()
    {
        var rig = await WaitingAsync(MetaContainerStatusCodes.Finished);
        await rig.Reconciler.RunOnceAsync(default);
        rig.Meta.FailStatusOnce(new MetaPublishException(MetaPublishFailure.Unavailable));

        var unchanged = await rig.Reconciler.ReconcileAsync(await rig.IntentAsync(), default);

        Assert.Equal(PublicationStates.Reconciling, (await rig.IntentAsync()).State);
        Assert.Equal(PublicationStates.Reconciling, unchanged.State);
        Assert.DoesNotContain(rig.Log, entry => entry == "provider.publish");
    }

    [Fact]
    public async Task OnlyAnIntentStillWaitingIsReconciled()
    {
        var rig = new PublicationRig();
        await rig.PublishAsync();
        var published = await rig.IntentAsync();

        var same = await rig.Reconciler.ReconcileAsync(published, default);

        Assert.Equal(published, same);
        Assert.Equal(0, await rig.Reconciler.RunOnceAsync(default));
    }

    [Fact]
    public async Task AFailureOnOneIntentIsLoggedAndTheNextPassTriesAgain()
    {
        var rig = await TimedOutAsync();
        rig.Meta.Published.Add("c1");
        var broken = new PublicationReconciler(
            rig.Store,
            rig.Meta,
            rig.Stop,
            new ExplodingSettler(),
            rig.Timeline,
            rig.Media,
            rig.Clock,
            rig.Timing
        );

        var looked = await broken.RunOnceAsync(default);
        var after = await rig.Reconciler.RunOnceAsync(default);

        Assert.Equal(0, looked);
        Assert.Equal(1, after);
    }

    [Fact]
    public async Task ATimelineThatCannotBeWrittenNeverChangesTheSettledReceipt()
    {
        var rig = await TimedOutAsync();
        rig.Meta.Published.Add("c1");
        var reconciler = new PublicationReconciler(
            rig.Store,
            rig.Meta,
            rig.Stop,
            rig.Settler,
            new ExplodingTimeline(),
            rig.Media,
            rig.Clock,
            rig.Timing
        );

        await reconciler.RunOnceAsync(default);

        Assert.Equal(PublicationStates.Published, (await rig.IntentAsync()).State);
        Assert.Single(rig.Settler.Settlements);
    }

    private static async Task<bool> UntilAsync(Func<bool> condition)
    {
        for (var attempt = 0; attempt < 200 && !condition(); attempt++)
            await Task.Delay(25);
        return condition();
    }

    private static ReconciliationWorker Worker(
        Func<IServiceProvider, PublicationReconciler> reconciler,
        bool enabled
    ) =>
        new(
            new ServiceCollection()
                .AddScoped(reconciler)
                .BuildServiceProvider()
                .GetRequiredService<IServiceScopeFactory>(),
            new PublicationOptions(enabled),
            NullLogger<ReconciliationWorker>.Instance
        );

    [Fact]
    public async Task WhileEnabledTheWorkerReconcilesInTheFirstPassAndStopsCleanly()
    {
        var rig = await TimedOutAsync();
        rig.Meta.Published.Add("c1");
        var worker = Worker(_ => rig.Reconciler, true);

        await worker.StartAsync(default);
        var settled = await UntilAsync(() => rig.Settler.Settlements.Count == 1);
        await worker.StopAsync(default);

        Assert.True(settled);
        Assert.Equal(PublicationStates.Published, (await rig.IntentAsync()).State);
    }

    [Fact]
    public async Task WhileDisabledTheWorkerDoesNothingAndAFailingPassIsLoggedNotFatal()
    {
        var rig = await TimedOutAsync();
        var disabled = Worker(_ => rig.Reconciler, false);
        var broken = Worker(_ => throw new InvalidOperationException("no reconciler"), true);

        await disabled.StartAsync(default);
        await disabled.ExecuteTask!;
        await broken.StartAsync(default);
        await Task.Delay(150);
        await broken.StopAsync(default);

        Assert.True(disabled.ExecuteTask!.IsCompletedSuccessfully);
        Assert.Single(rig.Meta.StatusReads);
    }
}

// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R039, WC218-R040, WC218-R041, WC218-R055
// Constitutional basis: C-023, C-043, C-056, C-059, C-063, ADR-069

using System.Reflection;
using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

public sealed class AdsSafeDirectionTests
{
    private static AdsOptions Accepted(bool accepted = true) =>
        new(
            true,
            "development",
            "TEST",
            false,
            accepted,
            0,
            TimeSpan.FromMinutes(5),
            TimeSpan.FromMinutes(1)
        );

    private static readonly Guid Tenant = PublicationKit.Tenant;
    private static readonly Guid Relationship = PublicationKit.Relationship;

    private static async Task<(AdsRig Rig, Guid Campaign)> RunningWithCeDownAsync(
        bool accepted = true
    )
    {
        var rig = new AdsRig(Accepted(accepted));
        var campaign = await rig.RunningAsync();
        rig.Ce.Available = false;
        rig.Stop.State = new PublicationStopState(true, false, false);
        return (rig, campaign);
    }

    private static Task<SafeDirectionOutcome> PauseAsync(
        AdsRig rig,
        Guid campaign,
        string trigger = AdsPauseReasons.KillSwitch
    ) => rig.Safe.PauseBoostAsync(Tenant, Relationship, campaign, trigger, default);

    [Fact]
    public async Task WithoutTheFoundersAcceptanceOfTheDecisionThePathIsAbsentAndNothingIsWrittenOrSent()
    {
        var (rig, campaign) = await RunningWithCeDownAsync(accepted: false);

        var paused = await PauseAsync(rig, campaign);
        var cancelled = await rig.Safe.CancelQueuedSendsAsync(
            Tenant,
            Relationship,
            campaign,
            AdsPauseReasons.KillSwitch,
            default
        );
        var viaMonitor = await rig.Monitor.EvaluateAsync(
            await rig.CampaignAsync(campaign),
            default
        );

        Assert.Equal(AdsCodes.SafeDirectionNotAccepted, paused.Code);
        Assert.Equal(AdsCodes.SafeDirectionNotAccepted, cancelled.Code);
        Assert.True(viaMonitor.Paused);
        Assert.Equal(0, rig.Client.Pauses);
        Assert.Equal(0, rig.Sends.Cancels);
        Assert.Empty(await rig.Journal.ListUnsubmittedAsync(default));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.PauseNotSent));
    }

    [Fact]
    public async Task OnlyATriggerAlreadyLatchedInThePlatformOpensThePathNeverTheOwnersDiscretion()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();

        var owner = await PauseAsync(rig, campaign, AdsPauseReasons.Owner);
        var invented = await PauseAsync(rig, campaign, "because_i_say");
        var notHeld = await PauseAsync(rig, campaign, AdsPauseReasons.EmergencyStop);
        var cap = await PauseAsync(rig, campaign, AdsPauseReasons.StopRuleCap);
        await rig.Campaigns.UpdateAsync(
            Tenant,
            Relationship,
            campaign,
            row => row with { LatchedTrigger = AdsPauseReasons.StopRuleCap },
            rig.Clock,
            default
        );
        var latched = await PauseAsync(rig, campaign, AdsPauseReasons.StopRuleCap);

        Assert.Equal(AdsCodes.DiscretionaryPauseRefused, owner.Code);
        Assert.Equal(AdsCodes.DiscretionaryPauseRefused, invented.Code);
        Assert.Equal(AdsCodes.TriggerNotLatched, notHeld.Code);
        Assert.Equal(AdsCodes.TriggerNotLatched, cap.Code);
        Assert.True(latched.Done, latched.Code);
        Assert.Equal(1, rig.Client.Pauses);
    }

    [Fact]
    public async Task ThePathOpensOnlyWhileTheEngineIsUnavailableAndOnlyForAKnownApprovedCampaign()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        rig.Ce.Available = true;
        var available = await PauseAsync(rig, campaign);
        rig.Ce.Available = false;
        var unknown = await PauseAsync(rig, Guid.NewGuid());
        await rig.Campaigns.UpdateAsync(
            Tenant,
            Relationship,
            campaign,
            row => row with { CreateDecisionId = null },
            rig.Clock,
            default
        );
        var undecided = await PauseAsync(rig, campaign);

        Assert.Equal(AdsCodes.CeAvailable, available.Code);
        Assert.Equal(AdsCodes.CampaignNotFound, unknown.Code);
        Assert.Equal(PublicationCodes.NotApproved, undecided.Code);
        Assert.Equal(0, rig.Client.Pauses);
        Assert.Empty(await rig.Journal.ListUnsubmittedAsync(default));
    }

    [Fact]
    public async Task TheJournalRowIsWrittenBeforeTheProviderCallCitesTheApprovedCreateAndOnlySetsPaused()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        var expectedId = SafeDirectionIds.For(
            Tenant,
            Relationship,
            campaign,
            SafeDirectionActions.PauseBoost,
            AdsPauseReasons.KillSwitch
        );
        SafeDirectionRow? seenByTheProvider = null;
        rig.Client.OnPause = _ =>
            seenByTheProvider = rig
                .Journal.GetAsync(Tenant, Relationship, expectedId, default)
                .GetAwaiter()
                .GetResult();

        var outcome = await PauseAsync(rig, campaign);

        Assert.True(outcome.Done, outcome.Code);
        Assert.Equal(expectedId, outcome.JournalId);
        Assert.NotNull(seenByTheProvider);
        Assert.Null(seenByTheProvider.ProviderCalledAt);
        var authority = Assert.IsType<SafeDirectionPauseAuthority>(
            Assert.Single(rig.Client.PauseAuthorities)
        );
        Assert.Equal(PublicationKit.Decision, authority.ParentDecisionId);
        Assert.Equal(expectedId, authority.JournalId);
        var row = (await rig.Journal.GetAsync(Tenant, Relationship, expectedId, default))!;
        Assert.Equal(PublicationKit.Decision, row.ParentDecisionId);
        Assert.Equal("DONE", row.ProviderOutcome);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
        Assert.Equal(1, rig.Client.Calls.Count(call => call == "pause"));
    }

    [Fact]
    public async Task ARepeatIsTheSameRowAndSendsNothingMore()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();

        var first = await PauseAsync(rig, campaign);
        var again = await PauseAsync(rig, campaign);

        Assert.Equal(first.JournalId, again.JournalId);
        Assert.True(again.Done);
        Assert.Equal(1, rig.Client.Pauses);
        Assert.Single(await rig.Journal.ListUnsubmittedAsync(default));
    }

    [Fact]
    public async Task APauseTheProviderRefusesIsJournaledAlertsTheOwnerAndTheFounderAndIsSentAgainByTheNextCycle()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        rig.Client.PauseFails = new TimeoutException();

        var failed = await PauseAsync(rig, campaign);
        rig.Client.PauseFails = null;
        var retried = await PauseAsync(rig, campaign);

        Assert.False(failed.Done);
        Assert.Equal(PublicationCodes.ProviderUnavailable, failed.Code);
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.PauseNotSent));
        Assert.True(retried.Done);
        Assert.Equal(failed.JournalId, retried.JournalId);
        Assert.Equal(2, rig.Client.Pauses);
    }

    [Fact]
    public async Task APauseTheProviderDoesNotShowAsPausedIsNotDone()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        var stillActive = new StillActiveAfterPause(rig.Client);
        var safe = new SafeDirectionPause(
            rig.Options,
            rig.Journal,
            rig.Campaigns,
            stillActive,
            rig.Stop,
            rig.Ce,
            rig.Evidence,
            rig.Sends,
            rig.Alerts,
            rig.Clock
        );

        var outcome = await safe.PauseBoostAsync(
            Tenant,
            Relationship,
            campaign,
            AdsPauseReasons.KillSwitch,
            default
        );

        Assert.False(outcome.Done);
        Assert.NotEqual(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent));
    }

    [Fact]
    public async Task TheLocalCancellationOfQueuedSendsRunsWithoutAProviderCallAndIsJournaled()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        var callsBefore = rig.Client.Calls.Count;

        var outcome = await rig.Safe.CancelQueuedSendsAsync(
            Tenant,
            Relationship,
            campaign,
            AdsPauseReasons.KillSwitch,
            default
        );

        Assert.True(outcome.Done, outcome.Code);
        Assert.Equal(1, rig.Sends.Cancels);
        Assert.Equal(callsBefore, rig.Client.Calls.Count);
        var row = Assert.Single(await rig.Journal.ListUnsubmittedAsync(default));
        Assert.Equal(SafeDirectionActions.CancelQueuedSends, row.Action);
    }

    [Fact]
    public async Task AStopLatchedByTheMonitorPausesInTheSafeDirectionAndCancelsQueuedSendsWhileTheEngineIsDown()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();

        var cycle = await rig.Monitor.RunCycleAsync(default);

        Assert.Equal(1, cycle.Paused);
        Assert.Equal(1, rig.Client.Pauses);
        Assert.Equal(1, rig.Sends.Cancels);
        Assert.IsType<SafeDirectionPauseAuthority>(Assert.Single(rig.Client.PauseAuthorities));
        Assert.Equal(2, (await rig.Journal.ListUnsubmittedAsync(default)).Count);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task ADiscretionaryOwnerPauseNeedsADecisionSoItIsRefusedWhileTheEngineIsUnavailable()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        rig.Guard.Verdict = new PublishGuardVerdict(false, "CE_UNAVAILABLE");

        var viaExecutor = await rig.PauseAsync(campaign, AdsPauseReasons.Owner);
        await rig.Monitor.PauseAsync(
            await rig.CampaignAsync(campaign),
            AdsPauseReasons.Owner,
            default
        );

        Assert.False(viaExecutor.Succeeded);
        Assert.Equal(0, rig.Client.Pauses);
        Assert.Empty(await rig.Journal.ListUnsubmittedAsync(default));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent));
    }

    [Fact]
    public async Task NoOtherOperationRunsWithoutADecisionWhileTheEngineIsUnavailable()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        rig.Guard.Verdict = new PublishGuardVerdict(false, "CE_UNAVAILABLE");
        await PauseAsync(rig, campaign);
        var calls = rig.Client.Calls.Count;

        var create = await rig.CreateAsync(key: "ads-create-2");
        var activate = await rig.ActivateAsync(campaign, "ads-activate-2");
        var update = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBudgetUpdate,
                AdsKit.Terms(cap: 1200, days: 12),
                "ads-update-2",
                campaign,
                version: 2
            ),
            default
        );

        Assert.All([create, activate, update], result => Assert.False(result.Succeeded));
        Assert.Equal(calls, rig.Client.Calls.Count);
    }

    [Fact]
    public void OnlyThePausePathCanMakeTheAuthorityAndItHasExactlyTwoActions()
    {
        var constructors = typeof(SafeDirectionPauseAuthority).GetConstructors(
            BindingFlags.Public | BindingFlags.Instance
        );
        var actions = typeof(SafeDirectionActions)
            .GetFields()
            .Where(field => field.IsLiteral)
            .Select(field => (string)field.GetRawConstantValue()!)
            .Order();

        Assert.Empty(constructors);
        Assert.Equal(
            [SafeDirectionActions.CancelQueuedSends, SafeDirectionActions.PauseBoost],
            actions
        );
        Assert.False(AdsPauseReasons.IsLatchable(AdsPauseReasons.Owner));
        Assert.False(AdsPauseReasons.IsLatchable(null));
        Assert.True(AdsPauseReasons.IsLatchable(AdsPauseReasons.FailSafeHalt));
    }

    [Fact]
    public async Task OnRecoveryTheHaltIsSubmittedInJournalOrderWithTheDelayAndBeforeAnyOtherOperation()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        await PauseAsync(rig, campaign);
        await rig.Safe.CancelQueuedSendsAsync(
            Tenant,
            Relationship,
            campaign,
            AdsPauseReasons.KillSwitch,
            default
        );
        var rows = await rig.Journal.ListUnsubmittedAsync(default);
        var stillDown = await rig.Safe.RecoverAsync(default);

        rig.Ce.Available = true;
        rig.Stop.State = PublicationStopState.Clear;
        rig.Evidence.Fails.Add(rows[0].JournalId);
        var blocked = await rig.CreateAsync(key: "ads-create-2");
        var createsWhileBlocked = rig.Client.Creates;
        rig.Evidence.Fails.Clear();
        rig.Clock.Advance(TimeSpan.FromMinutes(3));
        var proceeded = await rig.CreateAsync(key: "ads-create-3");

        Assert.False(stillDown);
        Assert.Equal(AdsCodes.SafeDirectionPending, blocked.Receipt.Code);
        Assert.Equal(1, createsWhileBlocked);
        Assert.Equal(
            rows.Select(row => row.JournalId),
            rig.Evidence.Submitted.Select(item => item.Row.JournalId)
        );
        Assert.All(
            rig.Evidence.Submitted,
            item => Assert.Equal(TimeSpan.FromMinutes(3), item.Delay)
        );
        Assert.Empty(await rig.Journal.ListUnsubmittedAsync(default));
        Assert.True(proceeded.Succeeded, proceeded.Receipt.Code);
    }

    [Fact]
    public async Task AnEarlierRowThatCannotBeSubmittedHoldsBackEveryLaterOneSoTheOrderHolds()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        await PauseAsync(rig, campaign);
        await rig.Safe.CancelQueuedSendsAsync(
            Tenant,
            Relationship,
            campaign,
            AdsPauseReasons.KillSwitch,
            default
        );
        var rows = await rig.Journal.ListUnsubmittedAsync(default);
        rig.Ce.Available = true;
        rig.Evidence.Fails.Add(rows[0].JournalId);

        var done = await rig.Safe.RecoverAsync(default);

        Assert.False(done);
        Assert.Empty(rig.Evidence.Submitted);
        Assert.Equal(2, (await rig.Journal.ListUnsubmittedAsync(default)).Count);
    }

    [Fact]
    public async Task ARowWhoseProviderCallNeverRanBeforeAHostRestartIsDrivenOnRecoveryAndThenSubmitted()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        var row = await rig.Journal.AppendAsync(
            new SafeDirectionRow(
                SafeDirectionIds.For(
                    Tenant,
                    Relationship,
                    campaign,
                    SafeDirectionActions.PauseBoost,
                    AdsPauseReasons.KillSwitch
                ),
                0,
                Tenant,
                Relationship,
                campaign,
                SafeDirectionActions.PauseBoost,
                AdsPauseReasons.KillSwitch,
                PublicationKit.Decision,
                rig.Clock.GetUtcNow(),
                null,
                null,
                null,
                null,
                null
            ),
            default
        );
        rig.Ce.Available = true;

        var done = await rig.Safe.RecoverAsync(default);

        Assert.True(done);
        Assert.Equal(1, rig.Client.Pauses);
        Assert.Equal(row.JournalId, Assert.Single(rig.Evidence.Submitted).Row.JournalId);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
        var stored = (await rig.Journal.GetAsync(Tenant, Relationship, row.JournalId, default))!;
        Assert.NotNull(stored.SubmittedAt);
        Assert.Equal(0, stored.SubmitDelaySeconds);
    }

    [Fact]
    public async Task ARowNotSubmittedWithinTheBoundedTimeAlertsThePlatformOwnerOnce()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        await PauseAsync(rig, campaign);

        rig.Clock.Advance(TimeSpan.FromMinutes(4));
        var early = await rig.Safe.AlertOverdueAsync(default);
        rig.Clock.Advance(TimeSpan.FromMinutes(2));
        var late = await rig.Safe.AlertOverdueAsync(default);
        var repeated = await rig.Safe.AlertOverdueAsync(default);

        Assert.Equal(0, early);
        Assert.Equal(1, late);
        Assert.Equal(0, repeated);
        Assert.Equal(
            1,
            rig.Alerts.Sent.Count(alert =>
                alert.Audience == AdsAlertAudiences.PlatformOwner
                && alert.Code == AdsAlertCodes.JournalNotSubmitted
            )
        );
    }

    [Fact]
    public async Task TheSweepRecoversAndAlertsEachCycleWhileTheExecutorIsOn()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        await PauseAsync(rig, campaign);
        rig.Clock.Advance(TimeSpan.FromMinutes(6));

        await rig.Monitor.RunCycleAsync(default);

        Assert.True(
            rig.Alerts.Has(AdsAlertAudiences.PlatformOwner, AdsAlertCodes.JournalNotSubmitted)
        );
        rig.Ce.Available = true;
        await rig.Monitor.RunCycleAsync(default);
        Assert.Empty(await rig.Journal.ListUnsubmittedAsync(default));
        Assert.Single(rig.Evidence.Submitted);
    }

    [Fact]
    public async Task APauseOfAnUncreatedCampaignOrOneTheProviderNeverSawCannotBeDone()
    {
        var (rig, campaign) = await RunningWithCeDownAsync();
        await rig.Campaigns.UpdateAsync(
            Tenant,
            Relationship,
            campaign,
            row => row with { ProviderCampaignRef = null },
            rig.Clock,
            default
        );

        var outcome = await PauseAsync(rig, campaign);

        Assert.False(outcome.Done);
        Assert.Equal(0, rig.Client.Pauses);
    }

    private sealed class StillActiveAfterPause(FakeAdsClient inner) : IMetaAdsClient
    {
        public string Mode => inner.Mode;

        public Task<AdAccountReadiness> GetAccountReadinessAsync(
            Guid tenantId,
            Guid relationshipId,
            string adAccountRef,
            CancellationToken ct
        ) => inner.GetAccountReadinessAsync(tenantId, relationshipId, adAccountRef, ct);

        public Task<BoostEligibility> ReadEligibilityAsync(
            string adAccountRef,
            string objectKind,
            string objectRef,
            CancellationToken ct
        ) => inner.ReadEligibilityAsync(adAccountRef, objectKind, objectRef, ct);

        public Task<AdsProviderCampaign> CreateBoostAsync(
            ExecutorClearance clearance,
            AdsCreateCall call,
            CancellationToken ct
        ) => inner.CreateBoostAsync(clearance, call, ct);

        public Task<AdsProviderCampaign> ActivateBoostAsync(
            ExecutorClearance clearance,
            AdsCampaignCall call,
            CancellationToken ct
        ) => inner.ActivateBoostAsync(clearance, call, ct);

        public Task<AdsProviderCampaign> UpdateBudgetAsync(
            ExecutorClearance clearance,
            AdsBudgetCall call,
            CancellationToken ct
        ) => inner.UpdateBudgetAsync(clearance, call, ct);

        public async Task<AdsProviderCampaign> PauseBoostAsync(
            AdsPauseAuthority authority,
            AdsCampaignCall call,
            CancellationToken ct
        )
        {
            await inner.PauseBoostAsync(authority, call, ct);
            inner.SetState(call.ProviderCampaignRef, AdsProviderStates.Active);
            return inner.Campaigns[call.ProviderCampaignRef];
        }

        public Task<AdsProviderCampaign?> GetCampaignAsync(
            string adAccountRef,
            string providerCampaignRef,
            CancellationToken ct
        ) => inner.GetCampaignAsync(adAccountRef, providerCampaignRef, ct);

        public Task<AdsProviderCampaign?> FindCampaignByRequestAsync(
            string adAccountRef,
            string requestRef,
            CancellationToken ct
        ) => inner.FindCampaignByRequestAsync(adAccountRef, requestRef, ct);
    }
}

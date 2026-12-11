// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R046, WC218-R047, WC218-R048, WC218-R049
// Constitutional basis: C-023, C-043, C-056, C-059, C-063, ADR-069

using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

public sealed class AdsMonitorTests
{
    private static readonly Guid Tenant = PublicationKit.Tenant;
    private static readonly Guid Relationship = PublicationKit.Relationship;

    /// <summary>A running boost whose approval lasts a month, so a stop rule other than the approval's expiry can be reached.</summary>
    private static async Task<(AdsRig Rig, Guid Campaign, string ProviderRef)> RunningAsync(
        BoostTerms? terms = null,
        AdsOptions? options = null
    )
    {
        var rig = new AdsRig(options);
        terms ??= AdsKit.Terms();
        rig.Boost.Approval = AdsKit.Approval(terms, validFor: TimeSpan.FromDays(30));
        var campaign = await rig.RunningAsync(terms);
        var providerRef = (await rig.CampaignAsync(campaign)).ProviderCampaignRef!;
        rig.Ledger.Recorded = _ => rig.Client.Campaigns[providerRef].SpentMinor;
        return (rig, campaign, providerRef);
    }

    [Theory]
    [InlineData("cap", AdsPauseReasons.StopRuleCap)]
    [InlineData("end", AdsPauseReasons.StopRuleEndDate)]
    [InlineData("threshold_enquiries", AdsPauseReasons.StopRuleOwnerThreshold)]
    [InlineData("threshold_none", AdsPauseReasons.StopRuleOwnerThreshold)]
    [InlineData("rejected", AdsPauseReasons.ProviderRejection)]
    public async Task EachStopRuleThatHoldsPausesTheBoostAndRepeatingThePauseIsHarmless(
        string rule,
        string expectedReason
    )
    {
        var (rig, campaign, providerRef) = await RunningAsync(AdsKit.Terms(threshold: 50));
        switch (rule)
        {
            case "cap":
                rig.Client.SetSpend(providerRef, 1000);
                break;
            case "end":
                rig.Clock.Advance(TimeSpan.FromDays(11));
                break;
            case "threshold_enquiries":
                rig.Client.SetSpend(providerRef, 300, 2);
                break;
            case "threshold_none":
                rig.Client.SetSpend(providerRef, 60, 0);
                break;
            default:
                rig.Client.SetState(providerRef, AdsProviderStates.Rejected);
                break;
        }

        var cycle = await rig.Monitor.RunCycleAsync(default);
        var again = await rig.Monitor.RunCycleAsync(default);
        await rig.Monitor.PauseAsync(await rig.CampaignAsync(campaign), expectedReason, default);

        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal(1, cycle.Paused);
        Assert.Equal(0, again.Checked);
        Assert.Equal(expectedReason, stored.LatchedTrigger);
        Assert.Equal(AdsCampaignStates.Paused, stored.State);
        Assert.Equal(1, rig.Client.Pauses);
    }

    [Fact]
    public async Task ABoostInsideEveryStopRuleIsLeftRunning()
    {
        var (rig, campaign, providerRef) = await RunningAsync(AdsKit.Terms(threshold: 50));
        rig.Client.SetSpend(providerRef, 100, 4);

        var cycle = await rig.Monitor.RunCycleAsync(default);

        Assert.Equal(new SpendMonitorSummary(1, 0, 0), cycle);
        Assert.Equal(AdsCampaignStates.Active, (await rig.CampaignAsync(campaign)).State);
        Assert.Equal(0, rig.Client.Pauses);
    }

    [Fact]
    public async Task APauseThatFailedIsSentAgainByTheNextCycleBecauseTheSafeDirectionMayBeRepeated()
    {
        var (rig, campaign, providerRef) = await RunningAsync();
        rig.Client.SetSpend(providerRef, 1000);
        rig.Client.PauseFails = new AdsProviderRejectedException("x");

        await rig.Monitor.RunCycleAsync(default);
        rig.Client.PauseFails = null;
        rig.Clock.Advance(rig.Options.SweepInterval);
        await rig.Monitor.RunCycleAsync(default);

        Assert.Equal(2, rig.Client.Pauses);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent));
    }

    [Fact]
    public async Task ASpendBookedFromTheProviderDrawsTheIncludedGrantOnceForEachAmount()
    {
        var (rig, campaign, providerRef) = await RunningAsync();

        rig.Client.SetSpend(providerRef, 400);
        await rig.Monitor.RunCycleAsync(default);
        await rig.Monitor.RunCycleAsync(default);
        rig.Client.SetSpend(providerRef, 700);
        await rig.Monitor.RunCycleAsync(default);

        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal([400L, 300L], rig.Grants.Draws.Select(draw => draw.Amount).ToArray());
        Assert.Equal(2, rig.Grants.Draws.Select(draw => draw.DrawId).Distinct().Count());
        Assert.Equal(700, stored.SpentMinor);
        Assert.Equal(700, stored.DrawnMinor);
    }

    [Fact]
    public async Task AGrantThatCannotBeDrawnYetLeavesTheSpendRecordedAndIsDrawnNextTime()
    {
        var (rig, campaign, providerRef) = await RunningAsync();
        rig.Grants.DrawFails = true;
        rig.Client.SetSpend(providerRef, 400);
        await rig.Monitor.RunCycleAsync(default);
        var failed = await rig.CampaignAsync(campaign);

        rig.Grants.DrawFails = false;
        rig.Client.SetSpend(providerRef, 450);
        await rig.Monitor.RunCycleAsync(default);

        Assert.Equal((400L, 0L), (failed.SpentMinor, failed.DrawnMinor));
        Assert.Equal(450L, Assert.Single(rig.Grants.Draws).Amount);
        Assert.Equal(450, (await rig.CampaignAsync(campaign)).DrawnMinor);
    }

    [Fact]
    public async Task ADifferenceAboveToleranceBlocksNewSpendAndShowsTheOwnerOnce()
    {
        var (rig, campaign, providerRef) = await RunningAsync();
        rig.Client.SetSpend(providerRef, 500);
        rig.Ledger.Recorded = _ => 300;

        var first = await rig.Monitor.RunCycleAsync(default);
        var again = await rig.Monitor.RunCycleAsync(default);
        var create = await rig.CreateAsync(key: "ads-create-2");

        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal(1, first.Blocked);
        Assert.True(stored.SpendBlocked);
        Assert.Equal(AdsPauseReasons.SpendDiscrepancy, stored.LatchedTrigger);
        Assert.Equal(0, again.Blocked);
        Assert.Equal(
            1,
            rig.Alerts.Sent.Count(alert =>
                alert.Audience == AdsAlertAudiences.Owner
                && alert.Code == AdsAlertCodes.SpendDiscrepancy
            )
        );
        Assert.Equal(AdsCodes.SpendDiscrepancy, create.Receipt.Code);
        Assert.Equal(1, rig.Client.Creates);
    }

    [Theory]
    [InlineData("within_tolerance")]
    [InlineData("ledger_unreadable")]
    public async Task ADifferenceWithinToleranceOrALedgerThatCannotBeReadBlocksNothing(string case_)
    {
        var options = new AdsOptions(
            true,
            "development",
            "TEST",
            false,
            false,
            50,
            TimeSpan.FromMinutes(5),
            TimeSpan.FromMinutes(1)
        );
        var (rig, campaign, providerRef) = await RunningAsync(options: options);
        rig.Client.SetSpend(providerRef, 330);
        rig.Ledger.Recorded = _ => 300;
        rig.Ledger.Throws = case_ == "ledger_unreadable";

        var cycle = await rig.Monitor.RunCycleAsync(default);

        Assert.Equal(new SpendMonitorSummary(1, 0, 0), cycle);
        Assert.False((await rig.CampaignAsync(campaign)).SpendBlocked);
    }

    [Theory]
    [InlineData("kill", AdsPauseReasons.KillSwitch)]
    [InlineData("stop", AdsPauseReasons.EmergencyStop)]
    [InlineData("unreadable", AdsPauseReasons.FailSafeHalt)]
    [InlineData("expired", AdsPauseReasons.ApprovalExpiry)]
    [InlineData("no_approval", AdsPauseReasons.ApprovalExpiry)]
    [InlineData("other_account", AdsPauseReasons.ConnectionRevoked)]
    [InlineData("unbound", AdsPauseReasons.ConnectionRevoked)]
    [InlineData("viewer", AdsPauseReasons.ViewerAccessLost)]
    public async Task AKillSwitchAStopExpiredApprovalRevokedAccessOrLostViewerAccessPausesTheRunningBoost(
        string condition,
        string expectedReason
    )
    {
        var (rig, campaign, _) = await RunningAsync();
        switch (condition)
        {
            case "kill":
                rig.Stop.State = new PublicationStopState(true, false, false);
                break;
            case "stop":
                rig.Stop.State = new PublicationStopState(false, false, true);
                break;
            case "unreadable":
                rig.Stop.Throws = true;
                break;
            case "expired":
                rig.Clock.Advance(TimeSpan.FromDays(31));
                break;
            case "no_approval":
                rig.Boost.Approval = null;
                break;
            case "other_account":
                rig.Bindings.Binding = new AdAccountBinding("act_other", "WAOOAW_MANAGED");
                break;
            case "unbound":
                rig.Bindings.Throws = true;
                break;
            default:
                rig.Client.Readiness = rig.Client.Readiness with { ViewerAccessPresent = false };
                break;
        }

        var cycle = await rig.Monitor.RunCycleAsync(default);

        Assert.Equal(1, cycle.Paused);
        Assert.Equal(expectedReason, (await rig.CampaignAsync(campaign)).LatchedTrigger);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task AnApprovalOrAccessReadThatFailsPausesButAViewerReadThatFailsDoesNot()
    {
        var (rig, campaign, _) = await RunningAsync();
        rig.Client.ReadsFail = true;
        rig.Boost.Throws = true;

        var failedApproval = await rig.Monitor.RunCycleAsync(default);
        var (second, secondCampaign, _) = await RunningAsync();
        second.Client.ReadsFail = true;
        var failedReads = await second.Monitor.RunCycleAsync(default);

        Assert.Equal(1, failedApproval.Paused);
        Assert.Equal(
            AdsPauseReasons.ApprovalExpiry,
            (await rig.CampaignAsync(campaign)).LatchedTrigger
        );
        Assert.Equal(new SpendMonitorSummary(1, 0, 0), failedReads);
        Assert.Equal(AdsCampaignStates.Active, (await second.CampaignAsync(secondCampaign)).State);
    }

    [Fact]
    public async Task APauseTheExecutorRefusesOrCannotSendAlertsTheOwnerAndTheFounder()
    {
        var (rig, _, providerRef) = await RunningAsync();
        rig.Client.SetSpend(providerRef, 1000);
        rig.Guard.Verdict = new PublishGuardVerdict(false, "CE_REFUSED");

        await rig.Monitor.RunCycleAsync(default);

        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.PauseNotSent));
        Assert.Equal(0, rig.Client.Pauses);
    }

    [Fact]
    public async Task TheMonitorDoesNothingWhileTheExecutorIsOffAndSurvivesACampaignItCannotEvaluate()
    {
        var off = new AdsOptions(
            false,
            "development",
            "TEST",
            false,
            false,
            0,
            TimeSpan.FromMinutes(5),
            TimeSpan.FromMinutes(1)
        );
        var rig = new AdsRig(off);
        var idle = await rig.Monitor.RunCycleAsync(default);
        var (running, _, providerRef) = await RunningAsync();
        running.Client.SetSpend(providerRef, 1000);
        running.Ledger.Recorded = _ => throw new InvalidOperationException("down");
        running.Stop.State = new PublicationStopState(true, false, false);
        running.Bindings.Throws = true;

        var cycle = await running.Monitor.RunCycleAsync(default);

        Assert.Equal(new SpendMonitorSummary(0, 0, 0), idle);
        Assert.Equal(1, cycle.Checked);
    }

    [Fact]
    public async Task ACreateThatTimedOutIsSettledFromTheProviderAndNeverCreatedAgain()
    {
        var rig = new AdsRig();
        rig.Client.CreateFails = new TimeoutException();
        rig.Client.CreateLandsBeforeFailing = true;

        var timedOut = await rig.CreateAsync();
        var settled = await rig.Reconciler.RunAsync(default);

        var campaign = await rig.CampaignAsync(timedOut.CampaignId!.Value);
        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal(1, settled);
        Assert.Equal(1, rig.Client.Creates);
        Assert.Contains("find", rig.Client.Calls);
        Assert.Equal(AdsCampaignStates.Paused, campaign.State);
        Assert.NotNull(campaign.ProviderCampaignRef);
        Assert.Empty(await rig.Intents.ListReconcilingAsync(SandboxFamilies.Ads, default));
    }

    [Fact]
    public async Task ACreateTheProviderNeverShowsStaysUnknownUntilTheWaitRunsOutThenTheOwnerAndTheFounderAreTold()
    {
        var rig = new AdsRig();
        rig.Client.CreateFails = new TimeoutException();

        var timedOut = await rig.CreateAsync();
        var early = await rig.Reconciler.RunAsync(default);
        rig.Clock.Advance(AdsReconciler.GiveUpAfter + TimeSpan.FromMinutes(1));
        var late = await rig.Reconciler.RunAsync(default);

        var campaign = await rig.CampaignAsync(timedOut.CampaignId!.Value);
        Assert.Equal(0, early);
        Assert.Equal(1, late);
        Assert.Equal(1, rig.Client.Creates);
        Assert.Equal(AdsCampaignStates.OutcomeUnknown, campaign.State);
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.OutcomeUnknown));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.OutcomeUnknown));
    }

    [Fact]
    public async Task ACreateTheProviderRanLiveIsAdoptedAsLiveAndTheFounderIsTold()
    {
        var rig = new AdsRig();
        rig.Client.CreateFails = new TimeoutException();
        rig.Client.CreateLandsBeforeFailing = true;
        rig.Client.CreateReturnsState = AdsProviderStates.Active;

        var timedOut = await rig.CreateAsync();
        await rig.Reconciler.RunAsync(default);

        Assert.Equal(
            AdsCampaignStates.Active,
            (await rig.CampaignAsync(timedOut.CampaignId!.Value)).State
        );
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.OutcomeUnknown));
    }

    [Fact]
    public async Task AnActivationOrAPauseThatTimedOutIsSettledFromWhatTheProviderShows()
    {
        var rig = new AdsRig();
        var created = await rig.CreateAsync();
        var campaign = created.CampaignId!.Value;
        var providerRef = (await rig.CampaignAsync(campaign)).ProviderCampaignRef!;
        rig.Client.ActivateFails = new TimeoutException();
        var activation = await rig.ActivateAsync(campaign);
        rig.Client.SetState(providerRef, AdsProviderStates.Active);

        var settledActivation = await rig.Reconciler.RunAsync(default);
        var running = await rig.CampaignAsync(campaign);
        rig.Client.PauseFails = new TimeoutException();
        var pause = await rig.PauseAsync(campaign, AdsPauseReasons.StopRuleCap);
        rig.Client.SetState(providerRef, AdsProviderStates.Paused);
        var settledPause = await rig.Reconciler.RunAsync(default);

        Assert.Equal(PublicationStates.Reconciling, activation.Receipt.State);
        Assert.Equal(1, settledActivation);
        Assert.Equal(AdsCampaignStates.Active, running.State);
        Assert.Equal(PublicationStates.Reconciling, pause.Receipt.State);
        Assert.Equal(1, settledPause);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task AnIntentWhoseCampaignIsMissingOrUnreadableIsLeftAlone()
    {
        var rig = new AdsRig();
        var (unshaped, _) = await rig.Intents.BeginAsync(
            Tenant,
            Relationship,
            SandboxFamilies.Ads,
            ExecutorOperations.AdsBoostCreate,
            "orphan",
            "digest",
            default
        );
        await rig.Intents.SaveAsync(
            unshaped with
            {
                State = PublicationStates.Reconciling,
            },
            default
        );
        var (intent, _) = await rig.Intents.BeginAsync(
            Tenant,
            Relationship,
            SandboxFamilies.Ads,
            ExecutorOperations.AdsBoostCreate,
            "orphan-2",
            "digest-2",
            default
        );
        await rig.Intents.SaveAsync(
            intent with
            {
                State = PublicationStates.Reconciling,
                StepRef = Guid.NewGuid().ToString("D"),
            },
            default
        );

        var settled = await rig.Reconciler.RunAsync(default);

        Assert.Equal(0, settled);
    }
}

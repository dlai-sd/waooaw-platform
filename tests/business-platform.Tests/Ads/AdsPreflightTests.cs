// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R049, WC218-R050, WC218-R052, WC218-R054
// Constitutional basis: C-023, C-043, C-056, C-059, C-063

using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

public sealed class AdsPreflightTests
{
    /// <summary>Tries a create, an activation of the paused campaign and a budget change, each through the whole chain; returns the three codes.</summary>
    private static async Task<string?[]> AttemptAllAsync(
        AdsRig rig,
        Guid campaign,
        bool standingRule = false
    )
    {
        var successor = AdsKit.Terms(cap: 1200, days: 12);
        rig.Boost.ByVersion[2] = AdsKit.Approval(
            successor,
            predecessor: campaign,
            standingRule: standingRule
        );
        var create = await rig.CreateAsync(key: "ads-create-9");
        var activate = await rig.ActivateAsync(campaign, "ads-activate-9");
        var facts = rig.Approvals.Facts;
        rig.Approvals.Facts = facts with { ApprovedVersionNo = 2 };
        var update = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBudgetUpdate,
                successor,
                "ads-update-9",
                campaign,
                version: 2
            ),
            default
        );
        rig.Approvals.Facts = facts;
        return [create.Receipt.Code, activate.Receipt.Code, update.Receipt.Code];
    }

    private static async Task<(AdsRig Rig, Guid Campaign)> PausedAsync()
    {
        var rig = new AdsRig();
        var created = await rig.CreateAsync();
        return (rig, created.CampaignId!.Value);
    }

    /// <summary>
    /// The boost is already running when the stop is set: the state is written the way a successful activation left it, because an
    /// activation attempted on a running boost would be refused by the reservation before the stop is even read.
    /// </summary>
    private static async Task MakeRunningAsync(AdsRig rig, Guid campaign)
    {
        var row = await rig.CampaignAsync(campaign);
        rig.Client.SetState(row.ProviderCampaignRef!, AdsProviderStates.Active);
        await rig.Campaigns.UpdateAsync(
            row.TenantId,
            row.RelationshipId,
            campaign,
            current => current with { State = AdsCampaignStates.Active },
            rig.Clock,
            default
        );
    }

    private static void AssertNothingSpent(AdsRig rig)
    {
        Assert.Equal(1, rig.Client.Creates);
        Assert.DoesNotContain("activate", rig.Client.Calls);
        Assert.DoesNotContain("update", rig.Client.Calls);
    }

    [Fact]
    public async Task WithTheKillSwitchSetNoCreateActivateOrUpdateRunsButAPauseStillDoes()
    {
        var (rig, campaign) = await PausedAsync();
        rig.Stop.State = new PublicationStopState(true, false, false);

        var codes = await AttemptAllAsync(rig, campaign);
        await MakeRunningAsync(rig, campaign);
        var pause = await rig.PauseAsync(campaign, AdsPauseReasons.KillSwitch);

        Assert.All(codes, code => Assert.Equal(PublicationCodes.KillSwitch, code));
        Assert.Equal(1, rig.Client.Creates);
        Assert.DoesNotContain("activate", rig.Client.Calls);
        Assert.DoesNotContain("update", rig.Client.Calls);
        Assert.True(pause.Succeeded, pause.Receipt.Code);
        Assert.Equal(1, rig.Client.Pauses);
    }

    [Fact]
    public async Task WithAnEmergencyStopSetNoCreateActivateOrUpdateRunsButAPauseStillDoes()
    {
        var (rig, campaign) = await PausedAsync();
        rig.Stop.State = new PublicationStopState(false, false, true);

        var codes = await AttemptAllAsync(rig, campaign);
        await MakeRunningAsync(rig, campaign);
        var pause = await rig.PauseAsync(campaign, AdsPauseReasons.EmergencyStop);

        Assert.All(codes, code => Assert.Equal(PublicationCodes.Stopped, code));
        Assert.True(pause.Succeeded, pause.Receipt.Code);
    }

    [Fact]
    public async Task AnUnreadableSwitchBlocksCreatesActivationsAndUpdatesButNeverAPause()
    {
        var (rig, campaign) = await PausedAsync();
        rig.Stop.Throws = true;

        var codes = await AttemptAllAsync(rig, campaign);
        await MakeRunningAsync(rig, campaign);
        var pause = await rig.PauseAsync(campaign, AdsPauseReasons.FailSafeHalt);

        Assert.All(codes, code => Assert.Equal(PublicationCodes.KillSwitchUnknown, code));
        Assert.True(pause.Succeeded, pause.Receipt.Code);
    }

    [Fact]
    public async Task AnExpiredApprovalOrExpiredScopeConfirmationRunsNothing()
    {
        var (rig, campaign) = await PausedAsync();
        rig.Approvals.Facts = new PublicationApprovalFacts(
            false,
            1,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );

        var notApproved = await AttemptAllAsync(rig, campaign);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        rig.Guard.Verdict = new PublishGuardVerdict(false, "APPROVAL_EXPIRED");
        var expired = await AttemptAllAsync(rig, campaign);

        Assert.All(notApproved, code => Assert.Equal(PublicationCodes.NotApproved, code));
        Assert.All(expired, code => Assert.Equal("APPROVAL_EXPIRED", code));
        AssertNothingSpent(rig);
    }

    [Fact]
    public async Task RevokedAccessOrALostViewerRunsNothing()
    {
        var (rig, campaign) = await PausedAsync();
        rig.Client.Readiness = rig.Client.Readiness with { ViewerAccessPresent = false };

        var viewer = await AttemptAllAsync(rig, campaign);
        rig.Client.Readiness = rig.Client.Readiness with { ViewerAccessPresent = true };
        rig.Bindings.Binding = null;
        var revoked = await AttemptAllAsync(rig, campaign);

        Assert.All(viewer, code => Assert.Equal(AdsCodes.ReadAccessMissing, code));
        Assert.All(revoked, code => Assert.Equal(PublicationCodes.NeedsConnection, code));
        AssertNothingSpent(rig);
    }

    [Fact]
    public async Task ABoostOrABudgetChangeThroughAStandingRuleIsRefusedAndSpendIsNeverEligibleForOne()
    {
        var (rig, campaign) = await PausedAsync();
        Assert.True(ApprovalClasses.NeverEligibleForStandingRule("SPEND_PLAN"));
        Assert.False(ApprovalClasses.StandingRuleEligible("SPEND_PLAN"));
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), standingRule: true);

        var codes = await AttemptAllAsync(rig, campaign, standingRule: true);

        Assert.Equal(AdsCodes.StandingRuleRefused, codes[0]);
        Assert.Equal(AdsCodes.StandingRuleRefused, codes[1]);
        Assert.Equal(AdsCodes.StandingRuleRefused, codes[2]);
        AssertNothingSpent(rig);
    }

    [Fact]
    public async Task ASuccessorBudgetChangeThroughAStandingRuleOrASystemActorIsRefused()
    {
        var (rig, campaign) = await PausedAsync();
        var successor = AdsKit.Terms(cap: 1200, days: 12);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            2,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        var request = AdsKit.Request(
            ExecutorOperations.AdsBudgetUpdate,
            successor,
            "ads-update-1",
            campaign,
            version: 2
        );
        rig.Boost.ByVersion[2] = AdsKit.Approval(
            successor,
            predecessor: campaign,
            standingRule: true
        );
        var standing = await rig.Executor.UpdateBudgetAsync(request, default);
        rig.Boost.ByVersion[2] = AdsKit.Approval(
            successor,
            predecessor: campaign,
            systemActor: true
        );
        var system = await rig.Executor.UpdateBudgetAsync(
            request with
            {
                IdempotencyKey = "ads-update-2",
            },
            default
        );

        Assert.Equal(AdsCodes.StandingRuleRefused, standing.Receipt.Code);
        Assert.Equal(AdsCodes.SystemActorRefused, system.Receipt.Code);
        Assert.DoesNotContain("update", rig.Client.Calls);
    }

    [Fact]
    public async Task ASystemActorCannotHaveCreatedEitherOwnerRecordAndMissingOwnerActsMeanNotApproved()
    {
        var system = new AdsRig();
        system.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), systemActor: true);
        var none = new AdsRig();
        none.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), ownerActs: false);
        var unreadable = new AdsRig();
        unreadable.Boost.Throws = true;

        var bySystem = await system.CreateAsync();
        var withoutActs = await none.CreateAsync();
        var failed = await unreadable.CreateAsync();

        Assert.Equal(AdsCodes.SystemActorRefused, bySystem.Receipt.Code);
        Assert.Equal(PublicationCodes.NotApproved, withoutActs.Receipt.Code);
        Assert.False(failed.Succeeded);
        Assert.Equal(0, system.Client.Creates + none.Client.Creates + unreadable.Client.Creates);
    }

    [Fact]
    public async Task TheSandboxGuardRunsBeforeAnyClientCallAndAnAccountOutsideTheListIsSandboxOnly()
    {
        var rig = new AdsRig();
        var outside = AdsKit.Terms(account: "act_9999");
        rig.Boost.Approval = AdsKit.Approval(outside);
        rig.Bindings.Binding = new AdAccountBinding("act_9999", AdsAccountModels.WaooawManaged);

        var result = await rig.CreateAsync(outside);

        Assert.Equal(PublicationCodes.SandboxOnly, result.Receipt.Code);
        Assert.Empty(rig.Client.Calls);
        Assert.Contains("sandbox", rig.Log);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("client:", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task AGuardThatCannotAnswerRefusesBeforeAnyClientCall()
    {
        var rig = new AdsRig();
        var preflight = new AdsFamilyPreflight(
            new ThrowingGuard(),
            rig.Bindings,
            rig.Entitlements,
            rig.Boost,
            rig.Client,
            rig.Campaigns,
            rig.Options
        );
        var request = AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms());

        var connection = await preflight.CheckConnectionAsync(request, default);
        var target = await preflight.CheckTargetAsync(request, default);

        Assert.Equal(PublicationCodes.SandboxOnly, connection.Code);
        Assert.Equal(PublicationCodes.SandboxOnly, target.Code);
        Assert.Empty(rig.Client.Calls);
    }

    private sealed class ThrowingGuard : ISandboxGuard
    {
        public Task<SandboxVerdict> CheckAsync(
            string family,
            string targetKind,
            string targetRef,
            CancellationToken ct
        ) => Task.FromException<SandboxVerdict>(new InvalidOperationException("unreadable"));
    }

    [Fact]
    public async Task TheFamilyPartRefusesAnUnshapedRequestAndAChangedTarget()
    {
        var rig = new AdsRig();
        var preflight = new AdsFamilyPreflight(
            new AllowAllGuard(),
            rig.Bindings,
            rig.Entitlements,
            rig.Boost,
            rig.Client,
            rig.Campaigns,
            rig.Options
        );
        var good = AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms());

        var wrongKind = await preflight.CheckTargetAsync(
            good with
            {
                TargetKind = SandboxTargetKinds.Account,
            },
            default
        );
        var blank = await preflight.CheckTargetAsync(good with { TargetRef = " " }, default);
        var unparsable = await preflight.CheckTargetAsync(
            good with
            {
                Rendering = System.Text.Json.JsonSerializer.SerializeToElement(5),
            },
            default
        );
        var elsewhere = await preflight.CheckTargetAsync(
            good with
            {
                TargetRef = "act_2",
            },
            default
        );
        var pause = await preflight.CheckTargetAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostPause, null, campaignId: Guid.NewGuid()),
            default
        );
        var unreadable = new AdsFamilyPreflight(
            new AllowAllGuard(),
            rig.Bindings,
            rig.Entitlements,
            new FakeBoostApprovals { Throws = true },
            rig.Client,
            rig.Campaigns,
            rig.Options
        );
        var noApproval = await unreadable.CheckTargetAsync(good, default);

        Assert.Equal(PublicationCodes.ScopeTargetChanged, wrongKind.Code);
        Assert.Equal(PublicationCodes.ScopeTargetChanged, blank.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, unparsable.Code);
        Assert.Equal(PublicationCodes.ScopeTargetChanged, elsewhere.Code);
        Assert.True(pause.Passed);
        Assert.Equal(PublicationCodes.NotApproved, noApproval.Code);
    }

    private sealed class AllowAllGuard : ISandboxGuard
    {
        public Task<SandboxVerdict> CheckAsync(
            string family,
            string targetKind,
            string targetRef,
            CancellationToken ct
        ) => Task.FromResult(new SandboxVerdict(true, null));
    }

    [Fact]
    public async Task AReadinessThatCannotBeReadOrAnEntitlementThatFailsRefusesAsNeedingAConnection()
    {
        var rig = new AdsRig();
        rig.Bindings.Throws = true;

        var result = await rig.CreateAsync();

        Assert.Equal(PublicationCodes.NeedsConnection, result.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Theory]
    [InlineData("development", "TEST", "TEST", false, null)]
    [InlineData("demo", "TEST", "TEST", false, null)]
    [InlineData("production", "LIVE", "LIVE", true, null)]
    [InlineData("production", "LIVE", "LIVE", false, AdsCodes.LiveNotStarted)]
    [InlineData("production", "TEST", "TEST", false, AdsCodes.ModeMismatch)]
    [InlineData("development", "LIVE", "LIVE", true, AdsCodes.ModeMismatch)]
    [InlineData("development", "TEST", "LIVE", false, AdsCodes.ModeMismatch)]
    [InlineData("development", "TEST", "NONE", false, AdsCodes.ModeMismatch)]
    [InlineData("development", "", "TEST", false, AdsCodes.ModeMismatch)]
    [InlineData("development", "WHATEVER", "TEST", false, AdsCodes.ModeMismatch)]
    public void TheAdsTokenModeMustMatchTheEnvironmentAndLiveNeedsTheFoundersStart(
        string environment,
        string configured,
        string provider,
        bool started,
        string? expected
    )
    {
        Assert.Equal(expected, AdsModeCheck.Evaluate(environment, configured, provider, started));
    }

    [Fact]
    public async Task AMismatchBetweenTheTokenModeAndTheEnvironmentStopsTheHostFromStarting()
    {
        var client = new FakeAdsClient([]) { Mode = "LIVE" };
        var matching = new AdsOptions(
            true,
            "development",
            "TEST",
            false,
            false,
            0,
            default,
            default
        );
        var off = matching with { Enabled = false, Mode = string.Empty };
        var live = matching with { Environment = "production", Mode = "LIVE" };

        var refused = await Assert.ThrowsAsync<AdsModeException>(() =>
            new AdsStartupCheck(matching, client).StartAsync(default)
        );
        await new AdsStartupCheck(off, client).StartAsync(default);
        var notStarted = await Assert.ThrowsAsync<AdsModeException>(() =>
            new AdsStartupCheck(live, client).StartAsync(default)
        );
        await new AdsStartupCheck(live with { LiveStarted = true }, client).StartAsync(default);
        await new AdsStartupCheck(matching, new FakeAdsClient([])).StartAsync(default);
        await new AdsStartupCheck(matching, client).StopAsync(default);

        Assert.Equal(AdsCodes.ModeMismatch, refused.Code);
        Assert.Equal(AdsCodes.LiveNotStarted, notStarted.Code);
    }
}

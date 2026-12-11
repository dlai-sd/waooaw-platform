// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R041, WC218-R042, WC218-R045, WC218-R047, WC218-R051, WC218-R052, WC218-R053
// Constitutional basis: C-023, C-043, C-056, C-059, C-063

using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

public sealed class AdsExecutorTests
{
    [Fact]
    public async Task ACreateRunsTheChainThenReadsEligibilityThenCallsTheProviderOnceAndTheBoostIsPaused()
    {
        var rig = new AdsRig();

        var result = await rig.CreateAsync();

        Assert.True(result.Succeeded, result.Receipt.Code);
        Assert.Equal(AdsCampaignStates.Paused, result.CampaignState);
        Assert.Equal(["readiness", "eligibility", "create"], rig.Client.Calls);
        Assert.Equal([ExecutorOperations.AdsBoostCreate], rig.Guard.Operations);
        var call = Assert.Single(rig.Client.CreateCalls);
        Assert.Equal(BoostTerms.NoSpecialCategory, call.Terms.SpecialAdCategories);
        var campaign = await rig.CampaignAsync(result.CampaignId!.Value);
        Assert.Equal("camp_1", campaign.ProviderCampaignRef);
        Assert.Equal(PublicationKit.Decision, campaign.CreateDecisionId);
        Assert.Equal(result.Receipt.PublicationRef, campaign.CampaignId.ToString("D"));
    }

    [Fact]
    public async Task EveryProviderCallThatCanSpendCarriesTheDecisionOfTheChainAndActivationIsItsOwnIntent()
    {
        var rig = new AdsRig();

        var campaign = await rig.RunningAsync();

        Assert.All(
            rig.Client.Clearances,
            clearance => Assert.Equal(PublicationKit.Decision, clearance.DecisionRef)
        );
        Assert.Equal(
            [ExecutorOperations.AdsBoostCreate, ExecutorOperations.AdsBoostActivate],
            rig.Client.Clearances.Select(clearance => clearance.Operation)
        );
        var create = await rig.Intents.FindAsync(PublicationKit.Tenant, AdsKit.Key, default);
        var activate = await rig.Intents.FindAsync(
            PublicationKit.Tenant,
            "ads-activate-1",
            default
        );
        Assert.Equal(ExecutorOperations.AdsBoostCreate, create!.Operation);
        Assert.Equal(ExecutorOperations.AdsBoostActivate, activate!.Operation);
        Assert.NotEqual(create.IntentId, activate.IntentId);
        Assert.Equal(AdsCampaignStates.Active, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task ARepeatOfAnActivationOrACreateIsAnsweredFromTheStoredReceiptAndCallsNothing()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        var callsBefore = rig.Client.Calls.Count;

        var createAgain = await rig.CreateAsync();
        var activateAgain = await rig.ActivateAsync(campaign);

        Assert.True(createAgain.Succeeded);
        Assert.True(activateAgain.Succeeded);
        Assert.Equal(callsBefore, rig.Client.Calls.Count);
        Assert.Equal(1, rig.Client.Creates);
    }

    [Theory]
    [InlineData("")]
    [InlineData("meta.ads.boost.delete")]
    [InlineData("instagram.post_content")]
    public async Task AMissingOrUnlistedOperationIsDeniedBeforeAnyClientCall(string operation)
    {
        var rig = new AdsRig();
        var request = AdsKit.Request(operation, AdsKit.Terms());

        var result = await rig.Executor.ExecuteAsync(request, default);

        Assert.Equal(PublicationCodes.OperationNotAdmitted, result.Receipt.Code);
        Assert.Empty(rig.Client.Calls);
        Assert.Empty(rig.Guard.Operations);
    }

    [Fact]
    public async Task AnOperationThatIsNotTheMethodCalledIsDeniedAndAFamilyThatIsNotAdsIsDenied()
    {
        var rig = new AdsRig();

        var wrongMethod = await rig.Executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostActivate, AdsKit.Terms()),
            default
        );
        var wrongFamily = await rig.Executor.CreateBoostAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBoostCreate,
                AdsKit.Terms(),
                family: SandboxFamilies.Payment
            ),
            default
        );

        Assert.Equal(PublicationCodes.OperationNotAdmitted, wrongMethod.Receipt.Code);
        Assert.Equal(PublicationCodes.OperationNotAdmitted, wrongFamily.Receipt.Code);
        Assert.Empty(rig.Client.Calls);
    }

    [Fact]
    public async Task WithoutADecisionFromTheEngineNoMarketingCallRuns()
    {
        var rig = new AdsRig();
        rig.Guard.Verdict = new PublishGuardVerdict(false, "SCOPE_CONFIRMATION_MISSING");

        var denied = await rig.CreateAsync();
        rig.Guard.Verdict = new PublishGuardVerdict(true, null);
        var noReference = await rig.CreateAsync(key: "ads-create-2");

        Assert.Equal("SCOPE_CONFIRMATION_MISSING", denied.Receipt.Code);
        Assert.False(noReference.Succeeded);
        Assert.Empty(rig.Client.Calls);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Fact]
    public async Task ADisabledExecutorOrAModeThatDisagreesWithTheEnvironmentRefusesBeforeAnyCall()
    {
        var off = new AdsRig(AdsRigOptions() with { Enabled = false });
        var wrongMode = new AdsRig(AdsRigOptions() with { Environment = "production" });

        var disabled = await off.CreateAsync();
        var mismatched = await wrongMode.CreateAsync();

        Assert.Equal(PublicationCodes.NotConfigured, disabled.Receipt.Code);
        Assert.Equal(AdsCodes.ModeMismatch, mismatched.Receipt.Code);
        Assert.Empty(off.Client.Calls);
        Assert.Empty(wrongMode.Client.Calls);
    }

    private static AdsOptions AdsRigOptions() =>
        new(
            true,
            "development",
            "TEST",
            false,
            false,
            0,
            TimeSpan.FromMinutes(5),
            TimeSpan.FromMinutes(1)
        );

    public static TheoryData<string> ChangedFields =>
        new() { "object", "creative", "budget", "schedule", "targeting", "stopRule" };

    [Theory]
    [MemberData(nameof(ChangedFields))]
    public async Task OnlyTheExactApprovedBoostRunsAnyChangeIsADifferentBoostAndSpendsNothing(
        string field
    )
    {
        var rig = new AdsRig();
        var approved = AdsKit.Terms();
        rig.Boost.Approval = AdsKit.Approval(approved);
        var changed = field switch
        {
            "object" => approved with { ObjectRef = "ig_media_2" },
            "creative" => approved with { CreativeDigest = "other-creative" },
            "budget" => approved with { TotalCapMinor = 1200 },
            "schedule" => approved with { EndsAt = approved.EndsAt.AddDays(1) },
            "targeting" => approved with { TargetingDigest = "other-targeting" },
            _ => approved with { MaxCostPerEnquiryMinor = 50 },
        };

        var result = await rig.CreateAsync(changed);

        Assert.Equal(PublicationCodes.DigestMismatch, result.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
        Assert.Empty(
            await rig.Campaigns.ListAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                default
            )
        );
    }

    [Fact]
    public async Task ABudgetChangeRunsOnlyAsAnApprovedSuccessorOfThisCampaignAndNeverInPlace()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        var successor = AdsKit.Terms(cap: 1200, days: 12);
        rig.Boost.ByVersion[2] = AdsKit.Approval(successor, predecessor: campaign);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            2,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );

        var changed = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBudgetUpdate,
                successor,
                "ads-update-2",
                campaign,
                version: 2
            ),
            default
        );

        Assert.True(changed.Succeeded, changed.Receipt.Code);
        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal(2, stored.ItemVersion);
        Assert.Equal(1200, stored.Terms.TotalCapMinor);
        Assert.Null(stored.PendingTerms);
        Assert.Equal(1200, rig.Client.Campaigns["camp_1"].TotalCapMinor);
    }

    [Fact]
    public async Task AnEditInPlaceOrAChangeOfCreativeOrObjectIsRefusedAsNeedingASuccessor()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        var inPlace = AdsKit.Terms(cap: 1200, days: 12);
        rig.Boost.ByVersion[1] = AdsKit.Approval(inPlace, predecessor: campaign);

        var sameVersion = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(ExecutorOperations.AdsBudgetUpdate, inPlace, "ads-update-1", campaign),
            default
        );
        var other = AdsKit.Terms(cap: 1200, days: 12, creative: "new-creative");
        rig.Boost.ByVersion[2] = AdsKit.Approval(other, predecessor: campaign);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            2,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        var creative = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBudgetUpdate,
                other,
                "ads-update-2",
                campaign,
                version: 2
            ),
            default
        );
        var wrongPredecessor = AdsKit.Terms(cap: 1200, days: 12);
        rig.Boost.ByVersion[2] = AdsKit.Approval(wrongPredecessor, predecessor: Guid.NewGuid());
        var elsewhere = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBudgetUpdate,
                wrongPredecessor,
                "ads-update-3",
                campaign,
                version: 2
            ),
            default
        );

        Assert.Equal(AdsCodes.SuccessorRequired, sameVersion.Receipt.Code);
        Assert.Equal(AdsCodes.SuccessorRequired, creative.Receipt.Code);
        Assert.Equal(AdsCodes.SuccessorRequired, elsewhere.Receipt.Code);
        Assert.DoesNotContain("update", rig.Client.Calls);
        Assert.Null((await rig.CampaignAsync(campaign)).PendingTerms);
    }

    [Fact]
    public async Task ABudgetUpdateOfAnUnknownCampaignOrAFailedUpdateLeavesTheApprovedBoostAsItWas()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        var successor = AdsKit.Terms(cap: 1200, days: 12);
        rig.Boost.ByVersion[2] = AdsKit.Approval(successor, predecessor: campaign);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            2,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        var unknown = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBudgetUpdate,
                successor,
                "ads-update-0",
                Guid.NewGuid(),
                version: 2
            ),
            default
        );
        rig.Client.UpdateFails = new AdsProviderRejectedException(AdsCodes.CapExceeded);

        var rejected = await rig.Executor.UpdateBudgetAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBudgetUpdate,
                successor,
                "ads-update-2",
                campaign,
                version: 2
            ),
            default
        );

        Assert.False(unknown.Succeeded);
        Assert.Equal(AdsCodes.CapExceeded, rejected.Receipt.Code);
        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal(1, stored.ItemVersion);
        Assert.Null(stored.PendingTerms);
    }

    [Fact]
    public async Task AnUpdateThatTimesOutIsNeverRepeatedAndTheReconcilerSettlesItFromTheProvider()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        var successor = AdsKit.Terms(cap: 1200, days: 12);
        rig.Boost.ByVersion[2] = AdsKit.Approval(successor, predecessor: campaign);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            2,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        rig.Client.UpdateFails = new TimeoutException();
        var request = AdsKit.Request(
            ExecutorOperations.AdsBudgetUpdate,
            successor,
            "ads-update-2",
            campaign,
            version: 2
        );

        var timedOut = await rig.Executor.UpdateBudgetAsync(request, default);
        var again = await rig.Executor.UpdateBudgetAsync(request, default);
        // The provider applied the change before the timeout.
        rig.Client.Campaigns["camp_1"] = rig.Client.Campaigns["camp_1"] with
        {
            TotalCapMinor = 1200,
        };
        var settled = await rig.Reconciler.RunAsync(default);

        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal(PublicationStates.Reconciling, again.Receipt.State);
        Assert.Equal(1, rig.Client.Calls.Count(call => call == "update"));
        Assert.Equal(1, settled);
        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal(1200, stored.Terms.TotalCapMinor);
        Assert.Equal(2, stored.ItemVersion);
    }

    [Fact]
    public async Task ACreateThatTimesOutEntersReconcilingIsNeverRetriedAndTheProviderIsReadFirst()
    {
        var rig = new AdsRig();
        rig.Client.CreateFails = new TimeoutException();
        rig.Client.CreateLandsBeforeFailing = true;

        var timedOut = await rig.CreateAsync();
        var again = await rig.CreateAsync();
        var settled = await rig.Reconciler.RunAsync(default);

        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal(PublicationCodes.OutcomeUnknown, timedOut.Receipt.Code);
        Assert.Equal(PublicationStates.Reconciling, again.Receipt.State);
        Assert.Equal(1, rig.Client.Creates);
        Assert.Equal(1, settled);
        Assert.Contains("find", rig.Client.Calls);
        var campaign = (
            await rig.Campaigns.ListAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                default
            )
        ).Single();
        Assert.Equal(AdsCampaignStates.Paused, campaign.State);
        Assert.Equal("camp_1", campaign.ProviderCampaignRef);
        var intent = (await rig.Intents.FindAsync(PublicationKit.Tenant, AdsKit.Key, default))!;
        Assert.Equal(PublicationStates.Published, intent.State);
        Assert.Equal(1, rig.Client.Creates);
    }

    [Fact]
    public async Task ACreateTheProviderCannotBeShownToHaveMadeStaysUnknownAndBlocksAReplacementUntilTheOwnerIsTold()
    {
        var rig = new AdsRig();
        rig.Client.CreateFails = new TimeoutException();

        await rig.CreateAsync();
        var early = await rig.Reconciler.RunAsync(default);
        rig.Clock.Advance(AdsReconciler.GiveUpAfter + TimeSpan.FromMinutes(1));
        var late = await rig.Reconciler.RunAsync(default);
        var replacement = await rig.CreateAsync();

        Assert.Equal(0, early);
        Assert.Equal(1, late);
        Assert.Equal(1, rig.Client.Creates);
        Assert.Equal(PublicationStates.OutcomeUnknown, replacement.Receipt.State);
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.OutcomeUnknown));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.OutcomeUnknown));
    }

    [Fact]
    public async Task ARequestThatWasDispatchingWhenTheHostStoppedIsReconciledAndNotCalledAgain()
    {
        var rig = new AdsRig();
        var created = await rig.CreateAsync();
        var intent = (await rig.Intents.FindAsync(PublicationKit.Tenant, AdsKit.Key, default))!;
        await rig.Intents.SaveAsync(intent with { State = PublicationStates.Dispatching }, default);
        var callsBefore = rig.Client.Creates;

        var resumed = await rig.CreateAsync();

        Assert.True(created.Succeeded);
        Assert.Equal(PublicationStates.Reconciling, resumed.Receipt.State);
        Assert.Equal(callsBefore, rig.Client.Creates);
    }

    [Fact]
    public async Task AProviderRefusalIsAClosedCodeAndReleasesTheReservation()
    {
        var rig = new AdsRig();
        rig.Client.CreateFails = new AdsProviderRejectedException(AdsCodes.AccountCapMismatch);

        var rejected = await rig.CreateAsync();
        rig.Client.CreateFails = new AdsProviderRejectedException(
            "some free text from the provider"
        );
        var other = await rig.CreateAsync(key: "ads-create-2");

        Assert.Equal(AdsCodes.AccountCapMismatch, rejected.Receipt.Code);
        Assert.Equal(PublicationCodes.ProviderUnavailable, other.Receipt.Code);
        var rows = await rig.Campaigns.ListAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            default
        );
        Assert.All(rows, row => Assert.Equal(AdsCampaignStates.Failed, row.State));
        Assert.Equal(0, rows.Sum(row => row.HeldMinor(PublicationKit.Now)));
    }

    [Fact]
    public async Task ABoostTheProviderReturnsAsActiveIsNotPausedSoTheFounderIsToldAndTheMonitorGovernsIt()
    {
        var rig = new AdsRig();
        rig.Client.CreateReturnsState = AdsProviderStates.Active;

        var result = await rig.CreateAsync();

        Assert.Equal(AdsCodes.CreateNotPaused, result.Receipt.Code);
        Assert.Equal(AdsCampaignStates.Active, result.CampaignState);
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.OutcomeUnknown));
        Assert.Single(await rig.Campaigns.ListLiveAsync(default));
    }

    [Fact]
    public async Task EligibilityIsReadFirstAndAnIneligibleObjectSpendsNothing()
    {
        var rig = new AdsRig();
        rig.Client.Eligibility = new BoostEligibility(false, "copyrighted music");

        var result = await rig.CreateAsync();

        Assert.Equal(AdsCodes.BoostIneligible, result.Receipt.Code);
        Assert.Equal(["readiness", "eligibility"], rig.Client.Calls);
        Assert.Equal(0, rig.Client.Creates);
        var row = (
            await rig.Campaigns.ListAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                default
            )
        ).Single();
        Assert.Equal(AdsCampaignStates.Failed, row.State);
    }

    [Fact]
    public async Task AnEligibilityReadThatFailsRefusesWithoutSpending()
    {
        var rig = new AdsRig();
        rig.Client.ReadsFail = true;

        var result = await rig.CreateAsync();

        Assert.False(result.Succeeded);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Fact]
    public async Task SpecialAdCategoriesAreAlwaysNoneAndTheAgeRuleComesFromTheRuleSet()
    {
        var rig = new AdsRig();
        var special = AdsKit.Terms(special: "HOUSING");
        rig.Boost.Approval = AdsKit.Approval(special);
        var health = AdsKit.Terms(domain: "health", minAge: 17);
        var underAge = await rig.CreateAsync(special, "ads-create-1");
        rig.Boost.Approval = AdsKit.Approval(health);
        var young = await rig.CreateAsync(health, "ads-create-2");
        var adult = AdsKit.Terms(domain: "health", minAge: 18);
        rig.Boost.Approval = AdsKit.Approval(adult);
        var allowed = await rig.CreateAsync(adult, "ads-create-3");

        Assert.Equal(PublicationCodes.InvalidRequest, underAge.Receipt.Code);
        Assert.Equal(PublicationCodes.PolicyBlocked, young.Receipt.Code);
        Assert.True(allowed.Succeeded, allowed.Receipt.Code);
        Assert.Equal(1, rig.Client.Creates);
    }

    [Fact]
    public async Task AnAccountBoundToAnotherRelationshipOrNotWaooawManagedIsUnsupportedAndNeverReachesTheProvider()
    {
        var other = new AdsRig();
        other.Bindings.Binding = new AdAccountBinding("act_9999", AdsAccountModels.WaooawManaged);
        var customerOwned = new AdsRig();
        customerOwned.Bindings.Binding = new AdAccountBinding(AdsKit.Account, "CUSTOMER_OWNED");

        var elsewhere = await other.CreateAsync();
        var model = await customerOwned.CreateAsync();

        Assert.Equal(PublicationCodes.AccountUnsupported, elsewhere.Receipt.Code);
        Assert.Equal(PublicationCodes.AccountUnsupported, model.Receipt.Code);
        Assert.Empty(other.Client.Calls);
        Assert.Empty(customerOwned.Client.Calls);
    }

    [Fact]
    public async Task AnAccountTheProviderSaysIsNotBoundToThisRelationshipIsUnsupported()
    {
        var rig = new AdsRig();
        rig.Client.Readiness = rig.Client.Readiness with { AccountBound = false };

        var result = await rig.CreateAsync();

        Assert.Equal(PublicationCodes.AccountUnsupported, result.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
    }

    public static TheoryData<string, string> ReadinessGaps =>
        new()
        {
            { "viewer", AdsCodes.ReadAccessMissing },
            { "funded", AdsCodes.AccountNotFunded },
            { "cap", AdsCodes.AccountCapMismatch },
            { "capmissing", AdsCodes.AccountCapMismatch },
            { "entitlement", AdsCodes.AccountCapMismatch },
            { "page", PublicationCodes.NeedsConnection },
            { "instagram", PublicationCodes.NeedsConnection },
            { "binding", PublicationCodes.NeedsConnection },
            { "unreadable", PublicationCodes.NeedsConnection },
        };

    [Theory]
    [MemberData(nameof(ReadinessGaps))]
    public async Task BeforeABoostEveryReadinessItemMustHoldAndAnyMissingOneDisablesTheBoost(
        string gap,
        string code
    )
    {
        var rig = new AdsRig();
        var readiness = rig.Client.Readiness;
        switch (gap)
        {
            case "viewer":
                rig.Client.Readiness = readiness with { ViewerAccessPresent = false };
                break;
            case "funded":
                rig.Client.Readiness = readiness with { Funded = false };
                break;
            case "cap":
                rig.Client.Readiness = readiness with { SpendCapMinor = 9999 };
                break;
            case "capmissing":
                rig.Client.Readiness = readiness with { SpendCapMinor = null };
                break;
            case "entitlement":
                rig.Entitlements.Cap = null;
                break;
            case "page":
                rig.Client.Readiness = readiness with { PageLinked = false };
                break;
            case "instagram":
                rig.Client.Readiness = readiness with { InstagramLinked = false };
                break;
            case "binding":
                rig.Bindings.Binding = null;
                break;
            default:
                rig.Client.ReadsFail = true;
                break;
        }

        var result = await rig.CreateAsync();

        Assert.Equal(code, result.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Fact]
    public async Task AnOpenSpendDiscrepancyOnTheRelationshipBlocksNewSpend()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        await rig.Campaigns.UpdateAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            campaign,
            row => row with { SpendBlocked = true },
            rig.Clock,
            default
        );

        var another = await rig.CreateAsync(key: "ads-create-2");

        Assert.Equal(AdsCodes.SpendDiscrepancy, another.Receipt.Code);
        Assert.Equal(1, rig.Client.Creates);
    }

    [Fact]
    public async Task ACampaignIsReadBackThroughTheStatusReadOnlyWhileTheExecutorIsOn()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        var off = new AdsRig(AdsRigOptions() with { Enabled = false });

        var status = await rig.Executor.GetCampaignStatusAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            campaign,
            default
        );
        var unknown = await rig.Executor.GetCampaignStatusAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            Guid.NewGuid(),
            default
        );
        var disabled = await off.Executor.GetCampaignStatusAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            campaign,
            default
        );

        Assert.Equal(AdsProviderStates.Active, status!.ProviderState);
        Assert.Null(unknown);
        Assert.Null(disabled);
    }

    [Fact]
    public async Task ActivationNeedsThePausedCampaignTheApprovedVersionAndAnApprovalThatHasNotExpired()
    {
        var rig = new AdsRig();
        var created = await rig.CreateAsync();
        var campaign = created.CampaignId!.Value;

        var unknown = await rig.ActivateAsync(Guid.NewGuid());
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), validFor: TimeSpan.FromSeconds(-1));
        var expired = await rig.ActivateAsync(campaign);
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms(cap: 999));
        var changed = await rig.ActivateAsync(campaign);
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms());
        rig.Clock.Advance(TimeSpan.FromDays(30));
        var ended = await rig.ActivateAsync(campaign);

        Assert.False(unknown.Succeeded);
        Assert.Equal(PublicationCodes.NotApproved, expired.Receipt.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, changed.Receipt.Code);
        Assert.False(ended.Succeeded);
        Assert.DoesNotContain("activate", rig.Client.Calls);
    }

    [Fact]
    public async Task AnActivationThatTheProviderRefusesOrCannotConfirmIsNotRetriedAndLeavesTheBoostPaused()
    {
        var rig = new AdsRig();
        var created = await rig.CreateAsync();
        var campaign = created.CampaignId!.Value;
        rig.Client.ActivateFails = new AdsProviderRejectedException("anything");

        var rejected = await rig.ActivateAsync(campaign, "ads-activate-1");
        rig.Client.ActivateFails = new TimeoutException();
        var timedOut = await rig.ActivateAsync(campaign, "ads-activate-2");

        Assert.Equal(PublicationCodes.ProviderUnavailable, rejected.Receipt.Code);
        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task ABoostActivationTheReadBackDoesNotConfirmIsLeftToReconcile()
    {
        var rig = new AdsRig();
        var created = await rig.CreateAsync();
        var campaign = created.CampaignId!.Value;
        // The provider answers "ok" but reads back as still paused.
        rig.Client.ActivateFails = null;
        rig.Client.Campaigns["camp_1"] = rig.Client.Campaigns["camp_1"] with
        {
            ProviderState = AdsProviderStates.Paused,
        };
        var stubborn = new StubbornActivation(rig.Client);

        var executor = new BoostExecutor(
            rig.Chain,
            rig.Intents,
            rig.Campaigns,
            stubborn,
            rig.Boost,
            new SeedAdsRuleSetSource(),
            rig.Reservations,
            rig.Safe,
            rig.Alerts,
            rig.Options,
            rig.Clock
        );
        var result = await executor.ActivateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostActivate, null, "ads-activate-1", campaign),
            default
        );

        Assert.Equal(PublicationStates.Reconciling, result.Receipt.State);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
    }

    private sealed class StubbornActivation(FakeAdsClient inner) : IMetaAdsClient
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
        ) =>
            Task.FromResult(
                new AdsProviderCampaign(call.ProviderCampaignRef, AdsProviderStates.Paused, 0, 0)
            );

        public Task<AdsProviderCampaign> UpdateBudgetAsync(
            ExecutorClearance clearance,
            AdsBudgetCall call,
            CancellationToken ct
        ) => inner.UpdateBudgetAsync(clearance, call, ct);

        public Task<AdsProviderCampaign> PauseBoostAsync(
            AdsPauseAuthority authority,
            AdsCampaignCall call,
            CancellationToken ct
        ) => inner.PauseBoostAsync(authority, call, ct);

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

    [Fact]
    public async Task APauseThroughTheExecutorCitesTheDecisionAndRepeatingItIsHarmless()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();

        var first = await rig.PauseAsync(campaign, AdsPauseReasons.StopRuleCap);
        var again = await rig.PauseAsync(campaign, AdsPauseReasons.StopRuleCap);
        var other = await rig.PauseAsync(campaign, AdsPauseReasons.Owner, "ads-pause-2");

        Assert.True(first.Succeeded, first.Receipt.Code);
        Assert.True(again.Succeeded);
        Assert.True(other.Succeeded);
        Assert.Equal(1, rig.Client.Pauses);
        var authority = Assert.IsType<DecisionPauseAuthority>(
            Assert.Single(rig.Client.PauseAuthorities)
        );
        Assert.Equal(PublicationKit.Decision, authority.Clearance.DecisionRef);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task APauseNeedsAClosedReasonTheApprovedArtifactAndAKnownCampaign()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();

        var reason = await rig.PauseAsync(campaign, "because", "ads-pause-1");
        var unknown = await rig.PauseAsync(
            Guid.NewGuid(),
            AdsPauseReasons.StopRuleCap,
            "ads-pause-2"
        );
        var request = AdsKit.Request(
            ExecutorOperations.AdsBoostPause,
            null,
            "ads-pause-3",
            campaign,
            AdsPauseReasons.StopRuleCap
        );
        var otherItem = request with { ArtifactDigest = new string('d', 64) };
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            new string('d', 64)
        );
        var digest = await rig.Executor.PauseBoostAsync(otherItem, default);

        Assert.Equal(PublicationCodes.InvalidRequest, reason.Receipt.Code);
        Assert.False(unknown.Succeeded);
        Assert.Equal(PublicationCodes.DigestMismatch, digest.Receipt.Code);
        Assert.Equal(0, rig.Client.Pauses);
    }

    [Fact]
    public async Task APauseThatCannotBeSentAlertsTheOwnerAndTheFounder()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        rig.Client.PauseFails = new AdsProviderRejectedException("x");

        var rejected = await rig.PauseAsync(campaign, AdsPauseReasons.StopRuleCap, "ads-pause-1");
        rig.Client.PauseFails = new TimeoutException();
        var timedOut = await rig.PauseAsync(campaign, AdsPauseReasons.StopRuleCap, "ads-pause-2");

        Assert.Equal(PublicationCodes.ProviderUnavailable, rejected.Receipt.Code);
        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent));
        Assert.True(rig.Alerts.Has(AdsAlertAudiences.Founder, AdsAlertCodes.PauseNotSent));
    }

    [Fact]
    public async Task TheSameKeyWithAnotherRequestIsAnIdempotencyConflictBeforeAnyCall()
    {
        var rig = new AdsRig();
        await rig.CreateAsync();

        var conflict = await rig.Executor.CreateBoostAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBoostCreate,
                AdsKit.Terms(),
                AdsKit.Key,
                digest: "another-request"
            ),
            default
        );

        Assert.Equal(PublicationCodes.IdempotencyConflict, conflict.Receipt.Code);
        Assert.Equal(1, rig.Client.Creates);
        Assert.DoesNotContain("activate", rig.Client.Calls);
        Assert.DoesNotContain("update", rig.Client.Calls);
        Assert.DoesNotContain("pause", rig.Client.Calls);
    }

    [Fact]
    public async Task AReservationForThisKeyMadeWithOtherTermsIsAConflict()
    {
        var rig = new AdsRig();
        await rig.CreateAsync();
        var other = AdsKit.Terms(objectRef: "ig_media_2");

        var conflict = await rig.Reservations.ReserveAsync(
            new SpendReservationRequest(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                AdsKit.Key,
                ExecutorOperations.AdsBoostCreate,
                PublicationKit.Item,
                1,
                PublicationKit.Digest,
                null,
                other
            ),
            default
        );

        Assert.False(conflict.Reserved);
        Assert.Equal(PublicationCodes.IdempotencyConflict, conflict.Code);
        Assert.Equal(1, rig.Client.Creates);
    }
}

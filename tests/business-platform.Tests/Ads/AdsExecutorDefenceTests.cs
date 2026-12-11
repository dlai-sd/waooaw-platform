// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R041, WC218-R042, WC218-R045, WC218-R053
// Constitutional basis: C-023, C-041, C-043, C-056, C-059, C-063, ADR-069

using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

/// <summary>
/// The executor's own defences, driven with a pre-flight that passes everything: a bug or a later change in the chain must not let the
/// executor run an unapproved, changed, expired or ended boost, so each refusal is also the executor's own.
/// </summary>
public sealed class AdsExecutorDefenceTests
{
    private static BoostExecutor Defended(AdsRig rig) =>
        new(
            new PassingPreflight(),
            rig.Intents,
            rig.Campaigns,
            rig.Client,
            rig.Boost,
            new SeedAdsRuleSetSource(),
            rig.Reservations,
            rig.Safe,
            rig.Alerts,
            rig.Options,
            rig.Clock
        );

    private static async Task<(AdsRig Rig, Guid Campaign)> PausedAsync()
    {
        var rig = new AdsRig();
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), validFor: TimeSpan.FromDays(30));
        var created = await rig.CreateAsync();
        return (rig, created.CampaignId!.Value);
    }

    private static ExecutorRequest Activation(Guid campaign, string key = "ads-activate-9") =>
        AdsKit.Request(ExecutorOperations.AdsBoostActivate, null, key, campaign);

    [Fact]
    public async Task TheDispatcherSendsEachOperationToItsOwnMethodAndRefusesAnythingElse()
    {
        var rig = new AdsRig();
        var executor = Defended(rig);
        var unknown = Guid.NewGuid();

        var codes = new[]
        {
            (await executor.ExecuteAsync(AdsKit.Request("meta.ads.boost.delete", null), default))
                .Receipt
                .Code,
            (
                await executor.ExecuteAsync(
                    AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms()),
                    default
                )
            )
                .Receipt
                .Code,
            (await executor.ExecuteAsync(Activation(unknown), default)).Receipt.Code,
            (
                await executor.ExecuteAsync(
                    AdsKit.Request(
                        ExecutorOperations.AdsBoostPause,
                        null,
                        "p",
                        unknown,
                        AdsPauseReasons.StopRuleCap
                    ),
                    default
                )
            )
                .Receipt
                .Code,
            (
                await executor.ExecuteAsync(
                    AdsKit.Request(
                        ExecutorOperations.AdsBudgetUpdate,
                        AdsKit.Terms(cap: 1200, days: 12),
                        "u",
                        unknown,
                        version: 2
                    ),
                    default
                )
            )
                .Receipt
                .Code,
        };

        Assert.Equal(
            new List<string?>
            {
                PublicationCodes.OperationNotAdmitted,
                PublicationCodes.NotConfigured,
                AdsCodes.CampaignNotFound,
                AdsCodes.CampaignNotFound,
                AdsCodes.CampaignNotFound,
            },
            codes.ToList()
        );
        Assert.Empty(rig.Client.Calls);
    }

    [Fact]
    public async Task ACreateWithoutTermsWithoutAnApprovalOrWithTermsThatAreNotWhatWasApprovedNeverReachesTheProvider()
    {
        var rig = new AdsRig();
        var executor = Defended(rig);
        var terms = AdsKit.Terms();
        async Task<string?> Reserve(BoostTerms toReserve, string key)
        {
            rig.Boost.Approval = AdsKit.Approval(toReserve);
            var held = await rig.Reservations.ReserveAsync(
                new SpendReservationRequest(
                    PublicationKit.Tenant,
                    PublicationKit.Relationship,
                    key,
                    ExecutorOperations.AdsBoostCreate,
                    PublicationKit.Item,
                    1,
                    PublicationKit.Digest,
                    null,
                    toReserve
                ),
                default
            );
            return held.Code;
        }

        var noTerms = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, null, "c1"),
            default
        );
        rig.Boost.Approval = null;
        var noApproval = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, terms, "c2"),
            default
        );
        rig.Boost.Approval = AdsKit.Approval(terms with { ObjectRef = "other" });
        var other = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, terms, "c3"),
            default
        );
        rig.Boost.Approval = AdsKit.Approval(terms);
        var digest = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, terms, "c4") with
            {
                ArtifactDigest = new string('f', 64),
            },
            default
        );
        var special = terms with { SpecialAdCategories = "HOUSING" };
        Assert.Null(await Reserve(special, "c5"));
        var housing = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, special, "c5"),
            default
        );
        var underage = terms with { ClaimsDomain = "health", MinimumAudienceAge = 16 };
        Assert.Null(await Reserve(underage, "c6"));
        var young = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, underage, "c6"),
            default
        );
        Assert.Null(await Reserve(terms, "c7"));
        rig.Client.Eligibility = new BoostEligibility(false, "not_a_post");
        var ineligible = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, terms, "c7"),
            default
        );

        Assert.Equal(PublicationCodes.InvalidRequest, noTerms.Receipt.Code);
        Assert.Equal(PublicationCodes.NotApproved, noApproval.Receipt.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, other.Receipt.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, digest.Receipt.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, housing.Receipt.Code);
        Assert.Equal(PublicationCodes.PolicyBlocked, young.Receipt.Code);
        Assert.Equal(AdsCodes.BoostIneligible, ineligible.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Fact]
    public async Task ARepeatedKeyWithAnotherRequestIsAConflictEvenWhenThePreflightPasses()
    {
        var (rig, campaign) = await PausedAsync();
        var executor = Defended(rig);

        var again = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms(), "ads-create-1") with
            {
                CanonicalRequestDigest = "a-new-digest",
            },
            default
        );

        Assert.Equal(PublicationCodes.IdempotencyConflict, again.Receipt.Code);
        Assert.Equal(1, rig.Client.Creates);
        Assert.Equal(AdsCampaignStates.Paused, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task AnActivationOfAnUnapprovedOtherVersionExpiredOrEndedBoostRunsNothing()
    {
        var (rig, campaign) = await PausedAsync();
        var executor = Defended(rig);

        rig.Boost.Approval = null;
        var unapproved = await executor.ActivateBoostAsync(Activation(campaign, "a1"), default);
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), validFor: TimeSpan.FromDays(30));
        var otherVersion = await executor.ActivateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostActivate, null, "a2", campaign, version: 2),
            default
        );
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), validFor: -TimeSpan.FromHours(1));
        var expired = await executor.ActivateBoostAsync(Activation(campaign, "a3"), default);
        rig.Boost.Approval = AdsKit.Approval(AdsKit.Terms(), validFor: TimeSpan.FromDays(30));
        rig.Clock.Advance(TimeSpan.FromDays(11));
        var ended = await executor.ActivateBoostAsync(Activation(campaign, "a4"), default);

        Assert.Equal(PublicationCodes.NotApproved, unapproved.Receipt.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, otherVersion.Receipt.Code);
        Assert.Equal(PublicationCodes.NotApproved, expired.Receipt.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, ended.Receipt.Code);
        Assert.DoesNotContain("activate", rig.Client.Calls);
    }

    [Fact]
    public async Task AnActivationOfARunningBoostIsAnsweredWithoutACallAndOfOneInAnyOtherStateIsFailed()
    {
        var (rig, campaign) = await PausedAsync();
        var executor = Defended(rig);
        var running = await rig.ActivateAsync(campaign);
        Assert.True(running.Succeeded, running.Receipt.Code);

        var again = await executor.ActivateBoostAsync(Activation(campaign, "a-again"), default);
        await rig.Campaigns.UpdateAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            campaign,
            row => row with { State = AdsCampaignStates.Reconciling },
            rig.Clock,
            default
        );
        var reconciling = await executor.ActivateBoostAsync(
            Activation(campaign, "a-state"),
            default
        );

        Assert.True(again.Succeeded);
        Assert.Equal(1, rig.Client.Calls.Count(call => call == "activate"));
        Assert.Equal(PublicationStates.Failed, reconciling.Receipt.State);
        Assert.Equal(PublicationCodes.InvalidRequest, reconciling.Receipt.Code);
    }

    [Fact]
    public async Task ABudgetChangeWithoutTermsWithoutApprovalExpiredOrOnAFailedBoostIsRefusedAndOneTheProviderDoesNotConfirmIsReconciled()
    {
        var (rig, campaign) = await PausedAsync();
        var executor = Defended(rig);
        var successor = AdsKit.Terms(cap: 1200, days: 12);
        rig.Boost.ByVersion[2] = AdsKit.Approval(
            successor,
            predecessor: campaign,
            validFor: TimeSpan.FromDays(30)
        );
        ExecutorRequest Update(string key, BoostTerms? terms) =>
            AdsKit.Request(ExecutorOperations.AdsBudgetUpdate, terms, key, campaign, version: 2);

        var noTerms = await executor.UpdateBudgetAsync(Update("u1", null), default);
        rig.Boost.ByVersion.Remove(2);
        rig.Boost.Approval = null;
        var unapproved = await executor.UpdateBudgetAsync(Update("u2", successor), default);
        rig.Boost.Approval = null;
        rig.Boost.ByVersion[2] = AdsKit.Approval(
            successor,
            predecessor: campaign,
            validFor: -TimeSpan.FromHours(1)
        );
        var expired = await executor.UpdateBudgetAsync(Update("u3", successor), default);
        rig.Boost.ByVersion[2] = AdsKit.Approval(
            successor,
            predecessor: campaign,
            validFor: TimeSpan.FromDays(30)
        );
        rig.Client.UpdateReturnsCap = 999;
        var unconfirmed = await executor.UpdateBudgetAsync(Update("u4", successor), default);
        rig.Client.UpdateReturnsCap = null;
        await rig.Campaigns.UpdateAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            campaign,
            row => row with { State = AdsCampaignStates.Failed },
            rig.Clock,
            default
        );
        var failed = await executor.UpdateBudgetAsync(Update("u5", successor), default);

        Assert.Equal(PublicationCodes.InvalidRequest, noTerms.Receipt.Code);
        Assert.Equal(PublicationCodes.NotApproved, unapproved.Receipt.Code);
        Assert.Equal(PublicationCodes.NotApproved, expired.Receipt.Code);
        Assert.Equal(PublicationStates.Reconciling, unconfirmed.Receipt.State);
        Assert.Equal(PublicationCodes.DigestMismatch, failed.Receipt.Code);
        Assert.Equal(1, rig.Client.Calls.Count(call => call == "update"));
    }

    [Fact]
    public void TheCallRecordsTheClientTakesCompareByValueSoARepeatedCallIsRecognised()
    {
        var (tenant, relationship) = (Guid.NewGuid(), Guid.NewGuid());
        var terms = AdsKit.Terms();
        var create = new AdsCreateCall(tenant, relationship, "r", terms);
        var campaign = new AdsCampaignCall(tenant, relationship, "act", "camp", "r");
        var budget = new AdsBudgetCall(tenant, relationship, "camp", "r", terms);
        var alert = new AdsAlert(tenant, relationship, AdsAlertAudiences.Owner, "X", null);

        Assert.Equal(create, create with { });
        Assert.Equal(campaign, campaign with { });
        Assert.Equal(budget, budget with { });
        Assert.Equal(alert, alert with { });
        Assert.NotEqual(create, create with { RequestRef = "other" });
        Assert.NotEqual(campaign, campaign with { RequestRef = "other" });
        Assert.NotEqual(budget, budget with { RequestRef = "other" });
        Assert.NotEqual(alert, alert with { CampaignId = Guid.NewGuid() });
        Assert.Equal(create.GetHashCode(), (create with { }).GetHashCode());
        Assert.Equal(campaign.GetHashCode(), (campaign with { }).GetHashCode());
        Assert.Equal(budget.GetHashCode(), (budget with { }).GetHashCode());
        Assert.Equal(alert.GetHashCode(), (alert with { }).GetHashCode());
        Assert.Contains("camp", campaign.ToString());
        Assert.Contains("camp", budget.ToString());
        Assert.Contains("OWNER", alert.ToString());
    }

    private sealed class PassingPreflight : IClearingPreflight
    {
        public Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct) =>
            Task.FromResult(PreflightResult.Pass);

        public Task<PreflightOutcome> RunWithClearanceAsync(
            ExecutorRequest request,
            CancellationToken ct
        ) =>
            Task.FromResult(
                new PreflightOutcome(
                    PreflightResult.Pass,
                    new ExecutorClearance(PublicationKit.Decision, request.Operation)
                )
            );
    }
}

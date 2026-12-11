// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R038, WC218-R043, WC218-R044, WC218-R045
// Constitutional basis: C-043, C-051, C-056, C-059, C-063, ADR-066 decision 8

using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

public sealed class AdsSpendChainTests
{
    [Theory]
    [InlineData(
        AdsFunding.CreditTopUp,
        "boost.included_spend",
        AdSpendFunding.TopUpCannotFundBoost
    )]
    [InlineData(AdsFunding.CreditTopUp, "ads.spend", AdSpendFunding.TopUpCannotFundBoost)]
    [InlineData(AdsFunding.AdSpend, "media.image", AdSpendFunding.AdSpendCannotBuyUnits)]
    [InlineData("GRANT_INCLUDED", "media.image", AdSpendFunding.AdSpendCannotBuyUnits)]
    [InlineData(AdsFunding.AdSpend, "boost.included_spend", null)]
    [InlineData("GRANT_INCLUDED", "boost.included_spend", null)]
    [InlineData(AdsFunding.CreditTopUp, "media.image", null)]
    public void AdSpendNeverBuysCreditUnitsAndACreditTopUpNeverFundsAnAdBoost(
        string source,
        string component,
        string? expected
    ) => Assert.Equal(expected, AdSpendFunding.Check(source, component));

    [Fact]
    public async Task OnlyTheAdSpendBucketMayFundABoostAndNothingIsCreatedFromAnyOther()
    {
        var rig = new AdsRig();
        var topUp = AdsKit.Terms(funding: AdsFunding.CreditTopUp);
        rig.Boost.Approval = AdsKit.Approval(topUp);

        var refused = await rig.CreateAsync(topUp);

        Assert.Equal(AdsCodes.FundingSourceNotAllowed, refused.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
        Assert.Empty(
            await rig.Campaigns.ListAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                default
            )
        );
        Assert.True(AdsFunding.IsAdSpend(AdsFunding.AdSpend));
        Assert.False(AdsFunding.IsAdSpend(null));
    }

    [Fact]
    public async Task AMissingThreadCatalogUnitIsPriceUnknownAndNothingRuns()
    {
        var rig = new AdsRig();
        rig.Units.Registered = false;

        var refused = await rig.CreateAsync();

        Assert.Equal(AdsCodes.PriceUnknown, refused.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Theory]
    [InlineData("daily_times_days")]
    [InlineData("grant")]
    [InlineData("ceiling")]
    [InlineData("no_ceiling")]
    public async Task ABoostThatWouldPassTheArtifactCapTheRemainingGrantOrTheApprovedCeilingIsRefused(
        string limit
    )
    {
        var rig = new AdsRig();
        var terms =
            limit == "daily_times_days" ? AdsKit.Terms(cap: 1000, daily: 200) : AdsKit.Terms();
        rig.Boost.Approval = AdsKit.Approval(terms);
        switch (limit)
        {
            case "grant":
                rig.Grants.Remaining = 900;
                break;
            case "ceiling":
                rig.Ceiling.Ceiling = 900;
                break;
            case "no_ceiling":
                rig.Ceiling.Ceiling = null;
                break;
        }

        var refused = await rig.CreateAsync(terms);

        Assert.Equal(AdsCodes.CapExceeded, refused.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Fact]
    public async Task ASecondBoostIsCountedAgainstWhatTheFirstStillHolds()
    {
        var rig = new AdsRig();
        rig.Grants.Remaining = 1500;
        await rig.RunningAsync();
        var second = AdsKit.Terms(objectRef: "ig_media_2");
        rig.Boost.Approval = AdsKit.Approval(second);

        var refused = await rig.CreateAsync(second, "ads-create-2");

        Assert.Equal(AdsCodes.CapExceeded, refused.Receipt.Code);
        Assert.Equal(1, rig.Client.Creates);
        var rows = await rig.Campaigns.ListAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            default
        );
        Assert.DoesNotContain(rows, row => row.IdempotencyKey == "ads-create-2");
        Assert.Single(rows);
    }

    [Fact]
    public async Task ABoostInsideEveryLimitIsReservedOnceAndAReplayTakesNothingMore()
    {
        var rig = new AdsRig();
        var request = new SpendReservationRequest(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            AdsKit.Key,
            ExecutorOperations.AdsBoostCreate,
            PublicationKit.Item,
            1,
            PublicationKit.Digest,
            null,
            AdsKit.Terms()
        );

        var first = await rig.Reservations.ReserveAsync(request, default);
        var replay = await rig.Reservations.ReserveAsync(request, default);

        Assert.True(first.Reserved);
        Assert.Equal(first.CampaignId, replay.CampaignId);
        Assert.Single(
            await rig.Campaigns.ListAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                default
            )
        );
        await rig.Reservations.ReleaseAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            AdsKit.Key,
            null,
            default
        );
        var released = await rig.CampaignAsync(first.CampaignId!.Value);
        Assert.Equal(AdsCampaignStates.Failed, released.State);
    }

    [Fact]
    public async Task AReleaseOfAnUnknownReservationOrOfAHoldAnotherRequestTookChangesNothing()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();

        await rig.Reservations.ReleaseAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            "never-reserved",
            null,
            default
        );
        await rig.Reservations.ReleaseAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            "someone-else",
            campaign,
            default
        );

        Assert.Equal(AdsCampaignStates.Active, (await rig.CampaignAsync(campaign)).State);
    }

    [Fact]
    public async Task AnActivationNeedsTheHoldTheCreateTookAnUnblockedCampaignAndTheApprovedDigest()
    {
        var rig = new AdsRig();
        var created = await rig.CreateAsync();
        var campaign = created.CampaignId!.Value;
        Task<SpendReservationDecision> Verify(Guid id, string digest) =>
            rig.Reservations.VerifyHeldAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                id,
                digest,
                default
            );

        var held = await Verify(campaign, PublicationKit.Digest);
        var otherDigest = await Verify(campaign, new string('e', 64));
        var unknown = await Verify(Guid.NewGuid(), PublicationKit.Digest);
        await rig.Campaigns.UpdateAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            campaign,
            row => row with { SpendBlocked = true },
            rig.Clock,
            default
        );
        var blocked = await Verify(campaign, PublicationKit.Digest);

        Assert.True(held.Reserved);
        Assert.Equal(PublicationCodes.NotApproved, otherDigest.Code);
        Assert.Equal(AdsCodes.CampaignNotFound, unknown.Code);
        Assert.Equal(AdsCodes.SpendDiscrepancy, blocked.Code);
    }

    [Fact]
    public async Task AnEndedBoostHoldsNothingAndTheUnconfiguredReservationRefusesEverything()
    {
        var rig = new AdsRig();
        var campaign = await rig.CampaignAsync((await rig.CreateAsync()).CampaignId!.Value);
        var unconfigured = new UnconfiguredAdSpendReservations();

        Assert.True(campaign.HeldMinor(rig.Clock.GetUtcNow()) > 0);
        Assert.Equal(0, campaign.HeldMinor(campaign.Terms.EndsAt.AddMinutes(1)));
        Assert.Equal(
            PublicationCodes.NotConfigured,
            (
                await unconfigured.ReserveAsync(
                    new SpendReservationRequest(
                        campaign.TenantId,
                        campaign.RelationshipId,
                        "k",
                        ExecutorOperations.AdsBoostCreate,
                        campaign.ItemId,
                        1,
                        "d",
                        null,
                        campaign.Terms
                    ),
                    default
                )
            ).Code
        );
        Assert.Equal(
            PublicationCodes.NotConfigured,
            (
                await unconfigured.VerifyHeldAsync(
                    campaign.TenantId,
                    campaign.RelationshipId,
                    campaign.CampaignId,
                    "d",
                    default
                )
            ).Code
        );
        await unconfigured.ReleaseAsync(
            campaign.TenantId,
            campaign.RelationshipId,
            "k",
            null,
            default
        );
    }

    [Fact]
    public async Task TheReservationPortSpendsNothingForAPauseAndSendsOtherFamiliesToThePortItReplaced()
    {
        var rig = new AdsRig();
        var other = new CountingCost();
        var port = new AdsCostReservationPort(other, rig.Reservations, rig.Boost);
        var campaign = await rig.RunningAsync();

        var pause = await port.CheckAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostPause, null, "p", campaign, "STOP_RULE_CAP"),
            default
        );
        var elsewhere = await port.CheckAsync(
            AdsKit.Request(
                ExecutorOperations.InstagramPostContent,
                null,
                "i",
                family: SandboxFamilies.MetaPublish
            ),
            default
        );
        var unshaped = await port.CheckAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, null, "u"),
            default
        );
        var noCampaign = await port.CheckAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostActivate, null, "a"),
            default
        );
        rig.Boost.Approval = null;
        var unapproved = await port.CheckAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms(), "n"),
            default
        );

        Assert.True(pause.Passed);
        Assert.True(elsewhere.Passed);
        Assert.Equal(1, other.Calls);
        Assert.Equal(PublicationCodes.InvalidRequest, unshaped.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, noCampaign.Code);
        Assert.Equal(PublicationCodes.NotApproved, unapproved.Code);
    }

    private sealed class CountingCost : ICostReservationPort
    {
        public int Calls { get; private set; }

        public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
        {
            Calls++;
            return Task.FromResult(PreflightResult.Pass);
        }
    }
}

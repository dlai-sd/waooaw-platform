// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1: the boost wallet model and the website hosting model)
// Constitutional basis: C-043, C-056, C-059, C-063, ADR-066 decision 8

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.Website;
using Waooaw.BusinessPlatform.Tests.Ads;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc219W;

internal sealed class SettableWalletModel(string value) : IAdsWalletModel
{
    public string Current { get; set; } = value;
}

/// <summary>The advertising executor of the WC-218 tests with a wallet model in the chain: the real reservation, family part, executor and monitor over fakes.</summary>
internal sealed class WalletRig
{
    public List<string> Log { get; } = [];
    public AdsClock Clock { get; } = new(PublicationKit.Now);
    public SettableWalletModel Model { get; }
    public InMemoryBoostCampaignStore Campaigns { get; } = new();
    public FakeAdsClient Client { get; }
    public FakeBoostApprovals Boost { get; } = new();
    public FakeGrants Grants { get; } = new();
    public FakeCeiling Ceiling { get; } = new();
    public FakeUnits Units { get; } = new();
    public FakeLedgerReader Ledger { get; } = new();
    public FakeAdsAlerts Alerts { get; } = new();
    public AdsOptions Options { get; } =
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
    public AdSpendReservations Reservations { get; }
    public AdsFamilyPreflight Family { get; }
    public PreflightChain Chain { get; }
    public BoostExecutor Executor { get; }
    public SpendMonitor Monitor { get; }

    public WalletRig(string model)
    {
        Model = new SettableWalletModel(model);
        var intents = new InMemoryPublicationIntentStore(Clock);
        Client = new FakeAdsClient(Log);
        var guard = new FakeGuard(Log);
        var stop = new FakeStop(Log);
        var bindings = new FakeBindings();
        var entitlements = new FakeEntitlements();
        var ce = new FakeCe();
        Reservations = new AdSpendReservations(Campaigns, Grants, Ceiling, Units, Clock, Model);
        var sandbox = new SandboxGuard(
            new FakeMetaSandbox(),
            new AdsAllowLists(AdsKit.Account),
            new ClosedSandboxLift()
        );
        Family = new AdsFamilyPreflight(
            sandbox,
            bindings,
            entitlements,
            Boost,
            Client,
            Campaigns,
            Options,
            Model
        );
        var families = new FamilyPreflights([Family]);
        Chain = new PreflightChain([
            new ApprovalEvidenceCheck(new FakeApprovals(), guard),
            new PolicyVerdictCheck(new FakePolicy(Log)),
            new CostReservationCheck(
                new AdsCostReservationPort(new FakeCost(Log), Reservations, Boost)
            ),
            new ConnectionReadinessCheck(families),
            new TargetAndAuthorityCheck(families, new FakeAuthority(Log)),
            new StopCheck(stop),
            new IdempotencyCheck(intents),
        ]);
        var safe = new SafeDirectionPause(
            Options,
            new InMemorySafeDirectionJournal(),
            Campaigns,
            Client,
            stop,
            ce,
            new FakeEvidence(),
            new FakeSends(),
            Alerts,
            Clock
        );
        Executor = new BoostExecutor(
            Chain,
            intents,
            Campaigns,
            Client,
            Boost,
            new SeedAdsRuleSetSource(),
            Reservations,
            safe,
            Alerts,
            Options,
            Clock
        );
        Monitor = new SpendMonitor(
            Campaigns,
            Client,
            Grants,
            Ledger,
            stop,
            Boost,
            bindings,
            Executor,
            safe,
            ce,
            Alerts,
            Options,
            Clock
        );
    }

    public static string FundingOf(string model) =>
        AdsWalletModels.FundingSourceOf(model) ?? AdsFunding.AdSpend;

    public BoostTerms Terms() => AdsKit.Terms(funding: FundingOf(Model.Current));

    public Task<AdsExecutorResult> CreateAsync(BoostTerms? terms = null, string key = AdsKit.Key)
    {
        terms ??= Terms();
        Boost.Approval = AdsKit.Approval(terms, validFor: TimeSpan.FromDays(30));
        return Executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, terms, key),
            default
        );
    }

    public Task<AdsExecutorResult> ActivateAsync(Guid campaign, string key = "ads-activate-1") =>
        Executor.ActivateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostActivate, null, key, campaign),
            default
        );

    public async Task<(Guid Campaign, string ProviderRef)> RunningAsync()
    {
        var created = await CreateAsync();
        Assert.True(created.Succeeded, created.Receipt.Code);
        var activated = await ActivateAsync(created.CampaignId!.Value);
        Assert.True(activated.Succeeded, activated.Receipt.Code);
        var stored = await CampaignAsync(created.CampaignId!.Value);
        return (stored.CampaignId, stored.ProviderCampaignRef!);
    }

    public async Task<BoostCampaign> CampaignAsync(Guid id) =>
        (
            await Campaigns.GetAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                id,
                default
            )
        )!;
}

public sealed class Wc219WModelsTests
{
    private static IConfiguration Config(params (string Key, string? Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(values.ToDictionary(item => item.Key, item => item.Value))
            .Build();

    [Theory]
    [InlineData(null, "UNDECIDED")]
    [InlineData("", "UNDECIDED")]
    [InlineData("  ", "UNDECIDED")]
    [InlineData("prepaid", "UNDECIDED")]
    [InlineData("UNDECIDED", "UNDECIDED")]
    [InlineData("PREPAID_BOOST_WALLET", "PREPAID_BOOST_WALLET")]
    [InlineData(" owner_direct_to_meta ", "OWNER_DIRECT_TO_META")]
    public void TheWalletModelIsClosedAndAnythingElseReadsAsUndecided(
        string? configured,
        string expected
    ) =>
        Assert.Equal(
            expected,
            new ConfigurationAdsWalletModel(Config((AdsWalletModels.Key, configured))).Current
        );

    [Fact]
    public void TheWalletModelKeyIsTheClosedKeyAndTheRecommendationIsOnlyAHint()
    {
        Assert.Equal("AdsExecutor:WalletModel", AdsWalletModels.Key);
        Assert.Equal(AdsWalletModels.PrepaidBoostWallet, AdsWalletModels.Recommended);
        Assert.Equal(AdsWalletModels.Undecided, new ConfigurationAdsWalletModel(Config()).Current);
        Assert.Null(AdsWalletModels.FundingSourceOf(AdsWalletModels.Undecided));
        Assert.Equal(3, AdsWalletModels.All.Count);
    }

    [Fact]
    public void AWalletModelChangedAtRuntimeAppliesAtTheNextRead()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?>())
            .Build();
        var model = new ConfigurationAdsWalletModel(configuration);

        Assert.Equal(AdsWalletModels.Undecided, model.Current);
        configuration[AdsWalletModels.Key] = AdsWalletModels.OwnerDirectToMeta;
        Assert.Equal(AdsWalletModels.OwnerDirectToMeta, model.Current);
    }

    [Fact]
    public async Task UndecidedRefusesEveryBoostBeforeAnySpendAnyCallOrAnyReservation()
    {
        var rig = new WalletRig(AdsWalletModels.Undecided);

        var created = await rig.CreateAsync(AdsKit.Terms());

        Assert.False(created.Succeeded);
        Assert.Equal(AdsWalletCodes.ModelUndecided, created.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
        Assert.Empty(rig.Client.Calls);
        Assert.Empty(rig.Grants.Draws);
        Assert.Empty(
            await rig.Campaigns.ListAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                default
            )
        );
    }

    [Fact]
    public async Task UndecidedRefusesAnActivationAndTheFamilyPartRefusesButAPauseNeverWaitsForAModel()
    {
        var rig = new WalletRig(AdsWalletModels.PrepaidBoostWallet);
        var (campaign, _) = await rig.RunningAsync();
        rig.Model.Current = AdsWalletModels.Undecided;

        var activation = await rig.ActivateAsync(campaign, "ads-activate-2");
        var family = await rig.Family.CheckConnectionAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms()),
            default
        );
        var pause = await rig.Family.CheckConnectionAsync(
            AdsKit.Request(
                ExecutorOperations.AdsBoostPause,
                null,
                "ads-pause-1",
                campaign,
                AdsPauseReasons.Owner
            ),
            default
        );
        var verified = await rig.Reservations.VerifyHeldAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            campaign,
            PublicationKit.Digest,
            default
        );

        Assert.Equal(AdsWalletCodes.ModelUndecided, activation.Receipt.Code);
        Assert.Equal(AdsWalletCodes.ModelUndecided, family.Code);
        Assert.True(pause.Passed);
        Assert.Equal(AdsWalletCodes.ModelUndecided, verified.Code);
    }

    [Fact]
    public async Task ThePrepaidWalletModelUsesTheExistingSpendChainAndDrawsTheWallet()
    {
        var rig = new WalletRig(AdsWalletModels.PrepaidBoostWallet);
        var (campaign, providerRef) = await rig.RunningAsync();
        rig.Ledger.Recorded = _ => rig.Client.Campaigns[providerRef].SpentMinor;
        rig.Client.SetSpend(providerRef, 300);

        await rig.Monitor.RunCycleAsync(default);

        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal(300, stored.SpentMinor);
        Assert.Equal(300, stored.DrawnMinor);
        Assert.Equal(300, Assert.Single(rig.Grants.Draws).Amount);
    }

    [Fact]
    public async Task ThePrepaidWalletModelStillRefusesAnOwnerDirectBoostAndNeedsTheUnit()
    {
        var rig = new WalletRig(AdsWalletModels.PrepaidBoostWallet);

        var wrongFunding = await rig.CreateAsync(AdsKit.Terms(funding: AdsFunding.OwnerDirect));
        rig.Units.Registered = false;
        var unpriced = await rig.CreateAsync(null, "ads-create-2");

        Assert.Equal(AdsCodes.FundingSourceNotAllowed, wrongFunding.Receipt.Code);
        Assert.Equal(AdsCodes.PriceUnknown, unpriced.Receipt.Code);
        Assert.Equal(0, rig.Client.Creates);
    }

    [Fact]
    public async Task OwnerDirectRecordsTheSpendAsOwnerPaidAndNeverDrawsOrReadsThePlatformWallet()
    {
        var rig = new WalletRig(AdsWalletModels.OwnerDirectToMeta);
        // Neither the wallet balance nor the included-spend unit exists, and the platform ledger holds nothing: none of it may matter.
        rig.Grants.Remaining = 0;
        rig.Units.Registered = false;
        var (campaign, providerRef) = await rig.RunningAsync();
        rig.Ledger.Recorded = _ => 0;
        rig.Client.SetSpend(providerRef, 300);

        var cycle = await rig.Monitor.RunCycleAsync(default);

        var stored = await rig.CampaignAsync(campaign);
        Assert.Equal(AdsFunding.OwnerDirect, stored.Terms.FundingSource);
        Assert.Equal(300, stored.SpentMinor);
        Assert.Equal(0, stored.DrawnMinor);
        Assert.False(stored.SpendBlocked);
        Assert.Empty(rig.Grants.Draws);
        Assert.Equal(0, cycle.Blocked);
        Assert.Equal(AdsCampaignStates.Active, stored.State);
    }

    [Fact]
    public async Task AnOwnerDirectBoostIsStillStoppedAtItsCapAndRefusesTheWalletBucket()
    {
        var rig = new WalletRig(AdsWalletModels.OwnerDirectToMeta);
        var (campaign, providerRef) = await rig.RunningAsync();
        rig.Client.SetSpend(providerRef, 1000);

        var cycle = await rig.Monitor.RunCycleAsync(default);
        var wallet = await rig.CreateAsync(
            AdsKit.Terms(funding: AdsFunding.AdSpend),
            "ads-create-2"
        );

        Assert.Equal(1, cycle.Paused);
        Assert.Equal(
            AdsPauseReasons.StopRuleCap,
            (await rig.CampaignAsync(campaign)).LatchedTrigger
        );
        Assert.Equal(AdsCodes.FundingSourceNotAllowed, wallet.Receipt.Code);
        Assert.Empty(rig.Grants.Draws);
    }

    [Fact]
    public async Task ABoostReservedUnderOneModelIsNotActivatedUnderAnother()
    {
        var rig = new WalletRig(AdsWalletModels.PrepaidBoostWallet);
        var created = await rig.CreateAsync();
        Assert.True(created.Succeeded, created.Receipt.Code);
        rig.Model.Current = AdsWalletModels.OwnerDirectToMeta;

        var activation = await rig.ActivateAsync(created.CampaignId!.Value);

        Assert.Equal(AdsCodes.FundingSourceNotAllowed, activation.Receipt.Code);
        Assert.DoesNotContain("activate", rig.Client.Calls);
    }

    [Fact]
    public async Task WithNoModelSourceTheReservationKeepsTheModelOfWc218()
    {
        var reservations = new AdSpendReservations(
            new InMemoryBoostCampaignStore(),
            new FakeGrants(),
            new FakeCeiling(),
            new FakeUnits(),
            new AdsClock(PublicationKit.Now)
        );

        var decision = await reservations.ReserveAsync(
            new SpendReservationRequest(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                AdsKit.Key,
                ExecutorOperations.AdsBoostCreate,
                PublicationKit.Item,
                1,
                PublicationKit.Digest,
                null,
                AdsKit.Terms()
            ),
            default
        );

        Assert.True(decision.Reserved);
    }

    [Theory]
    [InlineData(null, "UNDECIDED", false)]
    [InlineData("nonsense", "UNDECIDED", false)]
    [InlineData("WAOOAW_HOSTED_STATIC", "WAOOAW_HOSTED_STATIC", true)]
    [InlineData("owner_domain_static", "OWNER_DOMAIN_STATIC", true)]
    [InlineData("OWNER_BUILDER_HANDOFF", "OWNER_BUILDER_HANDOFF", true)]
    public void TheWebsiteHostingModelIsClosedAndUndecidedRefuses(
        string? configured,
        string expectedModel,
        bool allowed
    )
    {
        var model = new ConfigurationWebsiteHostingModel(
            Config((WebsiteHostingModels.Key, configured))
        );

        var decision = new WebsiteHostingGate(model).Decide();

        Assert.Equal(expectedModel, model.Current);
        Assert.Equal(allowed, decision.Allowed);
        Assert.Equal(allowed ? null : WebsiteHostingCodes.ModelUndecided, decision.Code);
        Assert.Equal(allowed, decision.Contract is not null);
    }

    [Fact]
    public void EachHostingModelStatesWhatTheOwnerMustDoAndNoneProvisionsAnything()
    {
        WebsiteHostingContract Contract(string model) =>
            new WebsiteHostingGate(
                new ConfigurationWebsiteHostingModel(Config((WebsiteHostingModels.Key, model)))
            )
                .Decide()
                .Contract!;

        var hosted = Contract(WebsiteHostingModels.WaooawHostedStatic);
        var domain = Contract(WebsiteHostingModels.OwnerDomainStatic);
        var builder = Contract(WebsiteHostingModels.OwnerBuilderHandoff);

        Assert.True(hosted.WaooawHosts);
        Assert.False(domain.WaooawHosts);
        Assert.False(builder.WaooawHosts);
        Assert.Equal(
            [WebsiteOwnerSteps.ApprovesSitePackage, WebsiteOwnerSteps.ChoosesAddress],
            hosted.OwnerMustDo
        );
        Assert.Contains(WebsiteOwnerSteps.HoldsDomain, domain.OwnerMustDo);
        Assert.Contains(WebsiteOwnerSteps.ProvidesHosting, domain.OwnerMustDo);
        Assert.Contains(WebsiteOwnerSteps.AppliesChangePackage, builder.OwnerMustDo);
        Assert.All(
            new[] { hosted, domain, builder },
            contract => Assert.False(contract.Provisioned)
        );
        Assert.Equal(WebsiteHostingModels.WaooawHostedStatic, WebsiteHostingModels.Recommended);
        Assert.Equal(4, WebsiteHostingModels.All.Count);
    }
}

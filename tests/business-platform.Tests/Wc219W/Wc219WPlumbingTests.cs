// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1: plumbing of the closed settings keys and the registration)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Website;
using Waooaw.BusinessPlatform.Tests.Booking;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc219W;

public sealed class Wc219WPlumbingTests
{
    private const string Prefix = "WC219W_";

    /// <summary>The deployment passes every setting as an environment variable with a double underscore; this builds configuration the way the host does.</summary>
    private static IConfiguration FromEnvironment(params (string Name, string Value)[] values)
    {
        foreach (var (name, value) in values)
            Environment.SetEnvironmentVariable(Prefix + name, value);
        try
        {
            return new ConfigurationBuilder().AddEnvironmentVariables(Prefix).Build();
        }
        finally
        {
            foreach (var (name, _) in values)
                Environment.SetEnvironmentVariable(Prefix + name, null);
        }
    }

    private sealed class Connections(IReadOnlyList<ConnectionFacts> facts)
        : ICustomerConnectionInterface
    {
        public Task<IReadOnlyList<ConnectionFacts>> ListAsync(
            Guid tenantId,
            CancellationToken ct
        ) => Task.FromResult(facts);

        public Task<ConnectedPost> PublishAsync(
            Guid tenantId,
            Guid actorId,
            Guid connectionId,
            string message,
            string approvalNote,
            CancellationToken ct
        ) => throw new NotSupportedException();
    }

    [Fact]
    public async Task EveryClosedKeyOfTheTableReachesTheCodeThatReadsItFromTheEnvironment()
    {
        var configuration = FromEnvironment(
            ("AdsExecutor__Mode", "LIVE"),
            ("AdsExecutor__LiveStarted", "true"),
            ("AdsExecutor__SafeDirectionPause", "true"),
            ("AdsExecutor__SpendToleranceMinor", "25"),
            ("AdsExecutor__WalletModel", "OWNER_DIRECT_TO_META"),
            ("Sandbox__AllowAds", "act_1,act_2"),
            ("Sandbox__AllowEmail", "mail_1"),
            ("Sandbox__AllowMessaging", "wa_1"),
            ("Publication__AssetStoreUrl", "https://store.test/container"),
            ("Publication__CapabilityRulesFile", "/rules/capabilities.json"),
            ("BookingExecutor__PaymentLinkScope", "links.create"),
            ("Website__HostingModel", "OWNER_DOMAIN_STATIC")
        );

        var ads = AdsOptions.From(configuration, "Production");
        var lists = new ConfigurationSandboxAllowLists(configuration);
        var readiness = new ConnectedPaymentAccountReadiness(
            new Connections([
                new ConnectionFacts(
                    Guid.NewGuid(),
                    ConnectedPaymentAccountReadiness.Connector,
                    "CONNECTED",
                    "acct_1",
                    "Shop",
                    ["links.create"],
                    ConnectionHealth.Ok
                ),
            ]),
            configuration
        );

        Assert.Equal("LIVE", ads.Mode);
        Assert.True(ads.LiveStarted);
        Assert.True(ads.SafeDirectionPause);
        Assert.Equal(25, ads.SpendToleranceMinor);
        Assert.Equal(["act_1", "act_2"], lists.For(SandboxFamilies.Ads));
        Assert.Equal(["mail_1"], lists.For(SandboxFamilies.Email));
        Assert.Equal(["wa_1"], lists.For(SandboxFamilies.Messaging));
        Assert.Equal(
            new Uri("https://store.test/container"),
            AssetStoreOptions.From(configuration).ContainerUri
        );
        Assert.Equal("/rules/capabilities.json", configuration[CapabilityRuleSetJson.FileKey]);
        Assert.Equal(
            PaymentAccountStates.Ready,
            await readiness.GetStateAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "acct_1",
                ExecutorOperations.PaymentLinkCreate,
                default
            )
        );
        Assert.Equal(
            AdsWalletModels.OwnerDirectToMeta,
            new ConfigurationAdsWalletModel(configuration).Current
        );
        Assert.Equal(
            WebsiteHostingModels.OwnerDomainStatic,
            new ConfigurationWebsiteHostingModel(configuration).Current
        );
    }

    [Fact]
    public async Task WithNothingSetEveryKeyIsOffEmptyOrUndecidedAndAPaymentLinkReadsScopeMissing()
    {
        var configuration = FromEnvironment();

        var ads = AdsOptions.From(configuration, "production");
        var readiness = new ConnectedPaymentAccountReadiness(
            new Connections([
                new ConnectionFacts(
                    Guid.NewGuid(),
                    ConnectedPaymentAccountReadiness.Connector,
                    "CONNECTED",
                    "acct_1",
                    "Shop",
                    ["links.create"],
                    ConnectionHealth.Ok
                ),
            ]),
            configuration
        );

        Assert.Equal(string.Empty, ads.Mode);
        Assert.False(ads.LiveStarted);
        Assert.False(ads.SafeDirectionPause);
        Assert.Equal(0, ads.SpendToleranceMinor);
        Assert.Empty(new ConfigurationSandboxAllowLists(configuration).For(SandboxFamilies.Ads)!);
        Assert.Null(AssetStoreOptions.From(configuration).ContainerUri);
        Assert.Null(configuration[CapabilityRuleSetJson.FileKey]);
        Assert.Equal(
            PaymentAccountStates.ScopeMissing,
            await readiness.GetStateAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "acct_1",
                ExecutorOperations.PaymentLinkCreate,
                default
            )
        );
        Assert.Equal(
            AdsWalletModels.Undecided,
            new ConfigurationAdsWalletModel(configuration).Current
        );
        Assert.Equal(
            WebsiteHostingModels.Undecided,
            new ConfigurationWebsiteHostingModel(configuration).Current
        );
    }

    [Fact]
    public void TheKeysAreTheClosedKeysOfTheDeploymentTable()
    {
        Assert.Equal("AdsExecutor:Mode", AdsOptions.ModeKey);
        Assert.Equal("AdsExecutor:LiveStarted", AdsOptions.LiveStartedKey);
        Assert.Equal("AdsExecutor:SafeDirectionPause", AdsOptions.SafeDirectionPauseKey);
        Assert.Equal("AdsExecutor:SpendToleranceMinor", AdsOptions.SpendToleranceKey);
        Assert.Equal(
            "Sandbox:AllowAds",
            ConfigurationSandboxAllowLists.KeyFor(SandboxFamilies.Ads)
        );
        Assert.Equal(
            "Sandbox:AllowEmail",
            ConfigurationSandboxAllowLists.KeyFor(SandboxFamilies.Email)
        );
        Assert.Equal(
            "Sandbox:AllowMessaging",
            ConfigurationSandboxAllowLists.KeyFor(SandboxFamilies.Messaging)
        );
        Assert.Equal("Publication:AssetStoreUrl", AssetStoreOptions.ContainerUrlKey);
        Assert.Equal("Publication:CapabilityRulesFile", CapabilityRuleSetJson.FileKey);
        Assert.Equal(
            "BookingExecutor:PaymentLinkScope",
            ConnectedPaymentAccountReadiness.PaymentLinkScopeKey
        );
        Assert.Equal("Website:HostingModel", WebsiteHostingModels.Key);
    }
}

public sealed class Wc219WRegistrationTests
{
    private sealed class StandInUrls : IMediaDeliveryUrlService
    {
        public Task<IssuedMediaUrl> IssueAsync(
            ExecutorRequest request,
            RenderingAsset asset,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public ResolvedMediaAsset? Resolve(string token) => null;

        public void Settle(Guid tenantId, string idempotencyKey) { }
    }

    private static IConfiguration Config(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.ToDictionary(item => item.Key, item => (string?)item.Value)
            )
            .Build();

    // The registration only hands these to the second act; nothing here is called.
    private static RealWorkDecisionService Decisions() =>
        new(new InMemoryRealWorkLedger(), null!, null!, TimeProvider.System);

    private static ApprovalArtifactService Approvals() =>
        new(
            null!,
            Decisions(),
            new InMemoryApprovedArtifactLinkStore(),
            new InMemoryApprovedOfferStore(),
            null!,
            TimeProvider.System,
            new ApprovalArtifactOptions(false)
        );

    private static ServiceProvider Build(
        IConfiguration configuration,
        string standIn = "none",
        FakeAlerts? alerts = null
    )
    {
        var services = new ServiceCollection();
        services.AddLogging();
        if (standIn == "before")
            services.AddSingleton<IMediaDeliveryUrlService, StandInUrls>();
        services.AddSingleton<IBookingHoldStore, InMemoryBookingHoldStore>();
        services.AddSingleton<IBookingOwnerAlerts>(alerts ?? new FakeAlerts());
        services.AddSingleton<BookingSettlement>(provider => new BookingSettlement(
            provider.GetRequiredService<IBookingHoldStore>(),
            provider.GetRequiredService<IBookingOwnerAlerts>(),
            TimeProvider.System
        ));
        services.AddWc219Wiring(configuration);
        // The publish pipeline's own registration adds its default with TryAdd, so it can never take the place of the durable one.
        if (standIn == "after")
            services.TryAddSingleton<IMediaDeliveryUrlService, StandInUrls>();
        return services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true });
    }

    [Theory]
    [InlineData("before")]
    [InlineData("after")]
    [InlineData("none")]
    public void TheDurableUrlServiceWinsWhicheverRegistrationRunsFirst(string standIn)
    {
        using var provider = Build(Config(), standIn);

        Assert.IsType<MediaDeliveryUrlService>(
            provider.GetRequiredService<IMediaDeliveryUrlService>()
        );
        Assert.IsType<PostgresMediaUrlGrantStore>(
            provider.GetRequiredService<IMediaUrlGrantStore>()
        );
    }

    [Fact]
    public void TheModelsAreReadFromConfigurationAtEachUseAndAreUndecidedByDefault()
    {
        var configuration = Config();
        using var provider = Build(configuration);
        var wallet = provider.GetRequiredService<IAdsWalletModel>();
        var gate = provider.GetRequiredService<WebsiteHostingGate>();

        Assert.Equal(AdsWalletModels.Undecided, wallet.Current);
        Assert.False(gate.Decide().Allowed);
        configuration[AdsWalletModels.Key] = AdsWalletModels.PrepaidBoostWallet;
        configuration[WebsiteHostingModels.Key] = WebsiteHostingModels.OwnerBuilderHandoff;
        Assert.Equal(AdsWalletModels.PrepaidBoostWallet, wallet.Current);
        Assert.True(gate.Decide().Allowed);
    }

    [Fact]
    public async Task TheSettlementThatTheWebhookAndTheSweepShareAnnouncesAMatchingCapture()
    {
        var alerts = new FakeAlerts();
        using var provider = Build(Config(), alerts: alerts);
        var holds = provider.GetRequiredService<IBookingHoldStore>();
        var now = DateTimeOffset.UtcNow;
        var hold = new BookingHold(
            Guid.NewGuid(),
            BookingRig.Tenant,
            BookingRig.Relationship,
            "contact",
            null,
            "svc",
            now.AddDays(2),
            now.AddDays(2).AddHours(1),
            BookingStates.Held,
            now.AddHours(1),
            "pay_1",
            PaymentStatuses.LinkIssued,
            100,
            "XTS",
            1,
            now,
            now
        );
        await holds.TryHoldAsync(hold, default);

        await provider
            .GetRequiredService<BookingSettlement>()
            .ApplyAsync(
                new BookingHoldRef(hold.TenantId, hold.RelationshipId, hold.HoldId),
                new PaymentObservation(ProviderPaymentStatuses.Paid, 100, "XTS", now),
                default
            );

        Assert.Equal(BookingAlertCodes.PaidAwaitingConfirm, Assert.Single(alerts.Sent).Code);
    }

    [Fact]
    public void TheOneTapPartsResolveWhenTheBookingRegistrationsSupplyTheRest()
    {
        var configuration = Config(("BookingExecutor:Enabled", "true"));
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton<IBookingHoldStore, InMemoryBookingHoldStore>();
        services.AddSingleton<IBookingOwnerAlerts>(new FakeAlerts());
        services.AddSingleton<IApprovedBookingTermsReader>(new FakeTerms());
        services.AddSingleton<IPaymentProviderClient>(new FakePayments([]));
        services.AddScoped<IBookingPaymentConnection>(_ => new BookingRig().Executor);
        services.AddSingleton(Approvals());
        services.AddSingleton(Decisions());
        services.AddSingleton<IBookingSecondAct>(new FakeSecondAct([]));
        services.AddWc219Wiring(configuration);
        using var provider = services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateScopes = true }
        );
        using var scope = provider.CreateScope();

        var tap = scope.ServiceProvider.GetRequiredService<BookingOneTapConfirm>();

        Assert.NotNull(tap);
        Assert.IsType<PostgresPaidBookingHolds>(provider.GetRequiredService<IPaidBookingHolds>());
        Assert.True(provider.GetRequiredService<BookingOptions>().Enabled);
    }

    [Fact]
    public void WithoutASecondActRegisteredTheRealOneOverTheApprovalRecordsIsUsed()
    {
        var services = new ServiceCollection();
        services.AddSingleton(Approvals());
        services.AddSingleton(Decisions());
        services.AddWc219Wiring(Config());
        using var provider = services.BuildServiceProvider();
        using var scope = provider.CreateScope();

        Assert.IsType<ApprovalBookingSecondAct>(
            scope.ServiceProvider.GetRequiredService<IBookingSecondAct>()
        );
    }
}

// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R041, WC218-R049, WC218-R054
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

public sealed class AdsRegistrationTests
{
    private static IConfiguration Config(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.ToDictionary(item => item.Key, item => (string?)item.Value)
            )
            .Build();

    /// <summary>The services the publish pipeline's registration provides and this one reads, as fakes.</summary>
    private static ServiceProvider Build(IConfiguration configuration, AdsRig? rig = null)
    {
        rig ??= new AdsRig();
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton<IPublicationIntentStore>(rig.Intents);
        services.AddSingleton<ISandboxGuard>(new OpenGuard());
        services.AddSingleton<IPublicationStopReader>(rig.Stop);
        services.AddScoped<ICostReservationPort>(_ => new CountingCost());
        services.AddScoped<IExecutorPreflight>(_ => rig.Chain);
        services.AddWc218Ads(configuration);
        services.AddWc218Ads(configuration);
        return services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = false }
        );
    }

    [Fact]
    public async Task WithNothingConfiguredTheExecutorIsOffTheClientIsDisconnectedAndEveryDefaultFailsClosed()
    {
        using var provider = Build(Config());
        await using var scope = provider.CreateAsyncScope();
        var services = scope.ServiceProvider;

        var options = services.GetRequiredService<AdsOptions>();
        var executor = services.GetRequiredService<IAdsConnection>();
        var refused = await executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms()),
            default
        );
        var summary = await services.GetRequiredService<SpendMonitor>().RunCycleAsync(default);

        Assert.False(options.Enabled);
        Assert.False(options.SafeDirectionPause);
        Assert.False(options.LiveStarted);
        Assert.Equal("NONE", services.GetRequiredService<IMetaAdsClient>().Mode);
        Assert.Equal(PublicationCodes.NotConfigured, refused.Receipt.Code);
        Assert.Equal(new SpendMonitorSummary(0, 0, 0), summary);
        Assert.Null(
            await services
                .GetRequiredService<IAdsConnection>()
                .GetCampaignStatusAsync(
                    PublicationKit.Tenant,
                    PublicationKit.Relationship,
                    Guid.NewGuid(),
                    default
                )
        );
        Assert.Same(executor, services.GetRequiredService<IAdsConnection>());
        Assert.False(
            await services.GetRequiredService<ICeAvailability>().IsAvailableAsync(default)
        );
        Assert.Equal(
            0,
            await services
                .GetRequiredService<IQueuedSendCanceller>()
                .CancelAsync(PublicationKit.Tenant, PublicationKit.Relationship, default)
        );
        Assert.Equal(0, await services.GetRequiredService<AdsReconciler>().RunAsync(default));
    }

    [Fact]
    public async Task TheFamilyPartAndTheSpendReservationAreRegisteredOnceAndOtherFamiliesKeepThePortTheyHad()
    {
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddScoped<ICostReservationPort>(_ => new CountingCost());
        services.AddWc218Ads(Config());
        services.AddWc218Ads(Config());
        services.AddSingleton<ISandboxGuard>(new OpenGuard());
        services.AddSingleton<IPublicationStopReader>(new AdsRig().Stop);

        Assert.Single(services, d => d.ServiceType == typeof(ICostReservationPort));
        Assert.Single(
            services,
            d =>
                d.ServiceType == typeof(IFamilyPreflight)
                && d.ImplementationType == typeof(AdsFamilyPreflight)
        );
        using var provider = services.BuildServiceProvider();
        await using var scope = provider.CreateAsyncScope();
        var port = scope.ServiceProvider.GetRequiredService<ICostReservationPort>();
        var other = await port.CheckAsync(
            AdsKit.Request(
                ExecutorOperations.InstagramPostContent,
                null,
                "x",
                family: SandboxFamilies.MetaPublish
            ),
            default
        );
        var ads = await port.CheckAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, AdsKit.Terms(), "y"),
            default
        );

        Assert.IsType<AdsCostReservationPort>(port);
        Assert.True(other.Passed);
        Assert.False(ads.Passed);
    }

    [Fact]
    public async Task WhenNoPortWasRegisteredBeforeOtherFamiliesAreNotCharged()
    {
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddWc218Ads(Config());
        using var provider = services.BuildServiceProvider();
        await using var scope = provider.CreateAsyncScope();

        var port = scope.ServiceProvider.GetRequiredService<ICostReservationPort>();
        var result = await port.CheckAsync(
            AdsKit.Request(
                ExecutorOperations.InstagramPostContent,
                null,
                "x",
                family: SandboxFamilies.MetaPublish
            ),
            default
        );

        Assert.True(result.Passed);
    }

    [Fact]
    public void TheSettingsAreReadFromTheirKeysAndAnythingMalformedFallsBackToTheSafeValue()
    {
        var set = AdsOptions.From(
            Config(
                (AdsOptions.EnabledKey, "True"),
                (AdsOptions.ModeKey, " live "),
                (AdsOptions.LiveStartedKey, "true"),
                (AdsOptions.SafeDirectionPauseKey, "true"),
                (AdsOptions.SpendToleranceKey, "25"),
                (AdsOptions.JournalSubmitSecondsKey, "90"),
                (AdsOptions.SweepSecondsKey, "15")
            ),
            " Production "
        );
        var bad = AdsOptions.From(
            Config(
                (AdsOptions.EnabledKey, "yes"),
                (AdsOptions.SpendToleranceKey, "-3"),
                (AdsOptions.JournalSubmitSecondsKey, "soon"),
                (AdsOptions.SweepSecondsKey, "0")
            ),
            null
        );

        Assert.Equal(
            new AdsOptions(
                true,
                "production",
                "LIVE",
                true,
                true,
                25,
                TimeSpan.FromSeconds(90),
                TimeSpan.FromSeconds(15)
            ),
            set
        );
        Assert.Equal(
            new AdsOptions(
                false,
                "",
                "",
                false,
                false,
                0,
                TimeSpan.FromSeconds(300),
                TimeSpan.FromSeconds(60)
            ),
            bad
        );
    }

    [Theory]
    [InlineData("production", "LIVE", "LIVE", true, null)]
    [InlineData("production", "LIVE", "LIVE", false, AdsCodes.LiveNotStarted)]
    [InlineData("production", "TEST", "TEST", false, AdsCodes.ModeMismatch)]
    [InlineData("development", "TEST", "TEST", false, null)]
    [InlineData("development", "LIVE", "LIVE", true, AdsCodes.ModeMismatch)]
    [InlineData("development", "TEST", "NONE", false, AdsCodes.ModeMismatch)]
    [InlineData("development", "", "TEST", false, AdsCodes.ModeMismatch)]
    public async Task TheHostRefusesToStartWhenTheAdsTokenModeDisagreesWithTheEnvironmentAndSettingsAndOnlyWhileTheExecutorIsOn(
        string environment,
        string configured,
        string provider,
        bool liveStarted,
        string? expected
    )
    {
        var rig = new AdsRig();
        rig.Client.Mode = provider;
        var options = rig.Options with
        {
            Environment = environment,
            Mode = configured,
            LiveStarted = liveStarted,
        };
        var check = new AdsStartupCheck(options, rig.Client);
        var off = new AdsStartupCheck(options with { Enabled = false }, rig.Client);

        await off.StartAsync(default);
        await check.StopAsync(default);
        if (expected is null)
            await check.StartAsync(default);
        else
            Assert.Equal(
                expected,
                (await Assert.ThrowsAsync<AdsModeException>(() => check.StartAsync(default))).Code
            );
    }

    [Fact]
    public async Task ARegisteredExecutorThatIsOnAndConnectedToNothingStopsTheHostAtStartUp()
    {
        using var provider = Build(
            Config((AdsOptions.EnabledKey, "true"), (AdsOptions.ModeKey, "TEST"))
        );

        var check = provider
            .GetServices<IHostedService>()
            .Single(service => service is AdsStartupCheck);

        await Assert.ThrowsAsync<AdsModeException>(() => check.StartAsync(default));
    }

    [Fact]
    public async Task TheSweepRunsTheMonitorAndTheReconcilerEveryCycleSurvivesAFailureAndIsAbsentWhileOff()
    {
        var rig = new AdsRig();
        var campaign = await rig.RunningAsync();
        var providerRef = (await rig.CampaignAsync(campaign)).ProviderCampaignRef!;
        rig.Client.SetSpend(providerRef, 1000);
        rig.Ledger.Recorded = _ => 1000;
        var services = new ServiceCollection();
        services.AddScoped(_ => rig.Monitor);
        services.AddScoped(_ => rig.Reconciler);
        using var provider = services.BuildServiceProvider();
        var worker = new AdsSweepWorker(
            provider.GetRequiredService<IServiceScopeFactory>(),
            rig.Options with
            {
                SweepInterval = TimeSpan.FromMilliseconds(20),
            }
        );

        await worker.StartAsync(default);
        for (var wait = 0; wait < 250 && rig.Client.Pauses == 0; wait++)
            await Task.Delay(20);
        await worker.StopAsync(default);

        Assert.Equal(1, rig.Client.Pauses);

        using var broken = new ServiceCollection().BuildServiceProvider();
        var failing = new AdsSweepWorker(
            broken.GetRequiredService<IServiceScopeFactory>(),
            rig.Options with
            {
                SweepInterval = TimeSpan.FromMilliseconds(20),
            }
        );
        await failing.StartAsync(default);
        await Task.Delay(60);
        await failing.StopAsync(default);

        var off = new AdsSweepWorker(
            broken.GetRequiredService<IServiceScopeFactory>(),
            rig.Options with
            {
                Enabled = false,
            }
        );
        await off.StartAsync(default);
        await off.StopAsync(default);
        Assert.True(off.ExecuteTask?.IsCompletedSuccessfully ?? true);
    }

    [Fact]
    public async Task EveryPortThatIsNotConnectedYetRefusesOrReadsAsNothing()
    {
        var client = new UnconfiguredMetaAdsClient();
        var clearance = new ExecutorClearance(Guid.NewGuid(), ExecutorOperations.AdsBoostCreate);
        var campaignCall = new AdsCampaignCall(Guid.NewGuid(), Guid.NewGuid(), "act", "camp", "r");
        var terms = AdsKit.Terms();

        Assert.Equal("NONE", client.Mode);
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.GetAccountReadinessAsync(Guid.NewGuid(), Guid.NewGuid(), "act", default)
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.ReadEligibilityAsync("act", "o", "r", default)
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.CreateBoostAsync(
                clearance,
                new AdsCreateCall(Guid.NewGuid(), Guid.NewGuid(), "r", terms),
                default
            )
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.ActivateBoostAsync(clearance, campaignCall, default)
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.UpdateBudgetAsync(
                clearance,
                new AdsBudgetCall(Guid.NewGuid(), Guid.NewGuid(), "c", "r", terms),
                default
            )
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.PauseBoostAsync(new DecisionPauseAuthority(clearance), campaignCall, default)
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.GetCampaignAsync("act", "camp", default)
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            client.FindCampaignByRequestAsync("act", "r", default)
        );
        Assert.Null(
            await new UnconfiguredAdAccountBindingReader().ReadAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                default
            )
        );
        Assert.Null(
            await new UnconfiguredAdAccountEntitlements().SpendCapMinorAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                default
            )
        );
        Assert.Null(
            await new UnconfiguredBoostApprovalReader().ReadAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                1,
                default
            )
        );
        Assert.Null(
            await new UnconfiguredAdMonthlyCeilingReader().CeilingMinorAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                DateTimeOffset.UtcNow,
                default
            )
        );
        Assert.Null(
            await new UnconfiguredAdWalletDirectory().WalletOfAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                default
            )
        );
        Assert.False(
            await new UnregisteredAdThreadCatalogUnits().IsRegisteredAsync(
                AdsUnits.IncludedSpend,
                default
            )
        );
        var grants = new UnconfiguredAdGrantBalance();
        Assert.Equal(
            0,
            await grants.RemainingMinorAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                DateTimeOffset.UtcNow,
                default
            )
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            grants.DrawMinorAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                1,
                "c",
                null,
                DateTimeOffset.UtcNow,
                default
            )
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            new UnconfiguredAdSpendLedgerReader().RecordedSpendMinorAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                default
            )
        );
        await new UnconfiguredAdsAlerts().AlertAsync(
            new AdsAlert(Guid.NewGuid(), Guid.NewGuid(), "OWNER", "X", null),
            default
        );
        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            new UnavailableSpendHaltEvidence().SubmitAsync(null!, TimeSpan.Zero, default)
        );
        Assert.False(await new UnavailableCe().IsAvailableAsync(default));
        Assert.Equal(
            0,
            await new NoQueuedSends().CancelAsync(Guid.NewGuid(), Guid.NewGuid(), default)
        );
        var ledger = new PostgresAdGrantLedger(
            "Host=unreachable",
            new UnconfiguredAdWalletDirectory()
        );
        Assert.Equal(
            0,
            await ledger.RemainingMinorAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                DateTimeOffset.UtcNow,
                default
            )
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            ledger.DrawMinorAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                1,
                "c",
                null,
                DateTimeOffset.UtcNow,
                default
            )
        );
        await Assert.ThrowsAsync<AdsNotConfiguredException>(() =>
            ledger.GrantAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                1,
                DateTimeOffset.UtcNow,
                null,
                null,
                default
            )
        );
    }

    [Fact]
    public void TheSeedRuleSetHoldsTheAgeRuleOfHealthBeautyAndFitnessAndNothingElse()
    {
        var rules = new SeedAdsRuleSetSource().Current;

        Assert.Equal(18, rules.MinimumAgeOf("health"));
        Assert.Equal(18, rules.MinimumAgeOf("beauty"));
        Assert.Equal(18, rules.MinimumAgeOf("fitness"));
        Assert.Null(rules.MinimumAgeOf("general"));
    }

    [Fact]
    public void ARenderedBoostReadsBackEqualAndAnyMalformedBodyIsRefusedAsUnshaped()
    {
        var terms = AdsKit.Terms(threshold: 40);
        var campaign = Guid.NewGuid();

        var read = AdsRendering.TryParse(AdsRendering.Render(terms, campaign, "STOP_RULE_CAP"));

        Assert.NotNull(read);
        Assert.Equal(terms, read.Terms);
        Assert.Equal(campaign, read.CampaignId);
        Assert.Equal("STOP_RULE_CAP", read.Reason);
        Assert.Null(AdsRendering.TryParse(JsonSerializer.SerializeToElement("text")));
        foreach (
            var body in new[]
            {
                """{"terms":"x"}""",
                """{"terms":{"adAccountRef":"a"}}""",
                """{"campaignId":"not-a-guid"}""",
                """{"campaignId":5}""",
                """{"terms":{"adAccountRef":"a","objectKind":"INSTAGRAM_MEDIA","objectRef":"o","creativeDigest":"c","targetingDigest":"t","claimsDomain":"g","currency":"INR","fundingSource":"ad_spend","specialAdCategories":"NONE","minimumAudienceAge":18,"totalCapMinor":1,"dailyBudgetMinor":1,"startsAt":"2030-01-02T00:00:00Z","endsAt":"2030-01-01T00:00:00Z"}}""",
                """{"terms":{"adAccountRef":"a","objectKind":"INSTAGRAM_MEDIA","objectRef":"o","creativeDigest":"c","targetingDigest":"t","claimsDomain":"g","currency":"INR","fundingSource":"ad_spend","specialAdCategories":"NONE","minimumAudienceAge":18,"totalCapMinor":99999999999999999999,"dailyBudgetMinor":1,"startsAt":"2030-01-01T00:00:00Z","endsAt":"2030-01-02T00:00:00Z"}}""",
            }
        )
            Assert.Null(AdsRendering.TryParse(JsonDocument.Parse(body).RootElement));
        Assert.False(AdsExecutorResult.Refused("X").Succeeded);
        Assert.Equal("X", AdsExecutorResult.Refused("X").Receipt.Code);
        Assert.True(AdsCampaignStates.IsLive(AdsCampaignStates.PausePending));
        Assert.False(AdsCampaignStates.IsLive(AdsCampaignStates.Paused));
    }

    private sealed class OpenGuard : ISandboxGuard
    {
        public Task<SandboxVerdict> CheckAsync(
            string family,
            string targetKind,
            string targetRef,
            CancellationToken ct
        ) => Task.FromResult(new SandboxVerdict(true, null));
    }

    private sealed class CountingCost : ICostReservationPort
    {
        public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct) =>
            Task.FromResult(PreflightResult.Pass);
    }
}

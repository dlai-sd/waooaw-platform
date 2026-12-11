// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the runtime overlay, probe and registration, package F)
// Constitutional basis: C-023, C-059, C-063, FD-24

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderSwitches;

public sealed class RuntimeSwitchOverlayTests
{
    private static readonly DateTimeOffset At = SwitchRig.Now;

    private sealed class Source
    {
        public List<SwitchOverride> Rows { get; set; } = [];

        public bool Fail { get; set; }

        public Task<IReadOnlyList<SwitchOverride>> LoadAsync(CancellationToken ct) =>
            Fail
                ? Task.FromException<IReadOnlyList<SwitchOverride>>(
                    new InvalidOperationException("down")
                )
                : Task.FromResult<IReadOnlyList<SwitchOverride>>([.. Rows]);
    }

    private static SwitchOverride Row(string key, string value) => new(key, value, "founder-1", At);

    private static (IConfigurationRoot Root, RuntimeSwitchConfigurationProvider Provider) Build(
        Source source,
        Dictionary<string, string?>? settings = null,
        string environment = "demo"
    )
    {
        var builder = new ConfigurationBuilder().AddInMemoryCollection(settings ?? []);
        builder.Add(
            new RuntimeSwitchConfigurationSource(source.LoadAsync, environment, TimeSpan.Zero)
        );
        var root = builder.Build();
        return (root, root.Providers.OfType<RuntimeSwitchConfigurationProvider>().Single());
    }

    [Fact]
    public async Task wc219_fs_14_a_runtime_value_wins_over_the_settings_value_for_its_keys_and_only_those()
    {
        var source = new Source
        {
            Rows = [Row("dma_policy_checks_enabled", "true"), Row("dma_inbox_enabled", "true")],
        };
        var (root, provider) = Build(
            source,
            new()
            {
                ["Policy:Enabled"] = "false",
                ["Scheduler:Enabled"] = "true",
                ["Publication:Enabled"] = "true",
            }
        );

        Assert.Equal("true", root["Policy:Enabled"]);
        Assert.Equal("true", root["SkillEngine:InboxEnabled"]);
        Assert.Equal("true", root["Inbox:Enabled"]);
        Assert.Equal("true", root["Scheduler:Enabled"]);
        Assert.Equal("true", root["Publication:Enabled"]);

        source.Rows = [Row("dma_scheduler_enabled", "false")];
        var changes = 0;
        using var _ = Microsoft.Extensions.Primitives.ChangeToken.OnChange(
            root.GetReloadToken,
            () => changes++
        );
        await provider.RefreshAsync();

        Assert.Equal("false", root["Scheduler:Enabled"]);
        Assert.Equal("false", root["Policy:Enabled"]);
        Assert.Null(root["Inbox:Enabled"]);
        Assert.Equal(1, changes);
        await provider.RefreshAsync();
        Assert.Equal(1, changes);

        source.Rows = [];
        await provider.RefreshAsync();
        Assert.Equal("true", root["Scheduler:Enabled"]);
    }

    [Fact]
    public async Task wc219_fs_15_the_overlay_never_fails_open_a_failed_reload_keeps_only_off_values()
    {
        var source = new Source
        {
            Rows =
            [
                Row("dma_policy_checks_enabled", "true"),
                Row("dma_scheduler_enabled", "false"),
                Row("dma_boost_wallet_model", "PREPAID_BOOST_WALLET"),
                Row("dma_website_hosting_model", "UNDECIDED"),
            ],
        };
        var (root, provider) = Build(
            source,
            new() { ["Scheduler:Enabled"] = "true", ["Policy:Enabled"] = "false" }
        );
        Assert.Equal("true", root["Policy:Enabled"]);
        Assert.Equal("PREPAID_BOOST_WALLET", root["AdsExecutor:WalletModel"]);

        source.Fail = true;
        await provider.RefreshAsync();

        Assert.Equal("false", root["Scheduler:Enabled"]);
        Assert.Equal("false", root["Policy:Enabled"]);
        Assert.Null(root["AdsExecutor:WalletModel"]);
        Assert.Equal("UNDECIDED", root["Website:HostingModel"]);

        source.Fail = false;
        await provider.RefreshAsync();
        Assert.Equal("true", root["Policy:Enabled"]);

        var (cold, _) = Build(new Source { Fail = true }, new() { ["Policy:Enabled"] = "true" });
        Assert.Equal("true", cold["Policy:Enabled"]);
    }

    [Fact]
    public void wc219_fs_16_a_locked_unknown_invalid_or_production_locked_row_is_ignored()
    {
        var source = new Source
        {
            Rows =
            [
                Row("sandbox_allow_payment", "acct-9"),
                Row("wallet_authority", "WALLET"),
                Row("not_a_switch", "true"),
                Row("dma_policy_checks_enabled", "maybe"),
                Row("dma_ads_executor_enabled", "true"),
                Row("dma_scheduler_enabled", "true"),
            ],
        };
        var (root, _) = Build(source, environment: "production");

        Assert.Null(root["Sandbox:AllowPayment"]);
        Assert.Null(root["Policy:Enabled"]);
        Assert.Null(root["AdsExecutor:Enabled"]);
        Assert.Equal("true", root["Scheduler:Enabled"]);
        var (demo, _) = Build(source);
        Assert.Equal("true", demo["AdsExecutor:Enabled"]);
        Assert.Null(demo["Sandbox:AllowPayment"]);
    }

    [Fact]
    public async Task wc219_fs_17_the_service_reports_the_settings_value_as_base_even_with_the_overlay_on_top()
    {
        var source = new Source { Rows = [Row("dma_policy_checks_enabled", "false")] };
        var (root, _) = Build(
            source,
            new() { ["Policy:Enabled"] = "true", ["FounderSwitches:Environment"] = "demo" }
        );
        var service = new FounderSwitchService(
            new InMemoryPlatformSwitchStore(),
            new FakeSwitchNeedsProbe(),
            root,
            new SwitchClock(At)
        );

        Assert.Equal("false", root["Policy:Enabled"]);
        var policy = (await service.ListAsync(default)).Switches.Single(s =>
            s.Key == "dma_policy_checks_enabled"
        );
        Assert.Equal("true", policy.BaseValue);
        Assert.Equal("settings", policy.Source);
    }

    [Fact]
    public async Task wc219_fs_18_the_timer_reloads_on_its_own_and_dispose_stops_it()
    {
        var source = new Source();
        var builder = new ConfigurationBuilder();
        builder.Add(
            new RuntimeSwitchConfigurationSource(
                source.LoadAsync,
                "demo",
                TimeSpan.FromMilliseconds(30)
            )
        );
        var root = builder.Build();
        source.Rows = [Row("dma_policy_checks_enabled", "true")];

        for (var wait = 0; wait < 100 && root["Policy:Enabled"] is null; wait++)
            await Task.Delay(30);

        Assert.Equal("true", root["Policy:Enabled"]);
        ((IDisposable)root).Dispose();
    }

    [Fact]
    public async Task wc219_fs_19_the_provider_probe_reads_only_the_presence_of_a_credential()
    {
        var probe = new ProviderRegistrySwitchNeedsProbe(new Resolver(known: "gemini-image"));
        Assert.True(await probe.ImageVendorConnectedAsync("GEMINI_IMAGE", default));
        Assert.False(await probe.ImageVendorConnectedAsync("OTHER_VENDOR", default));
        Assert.False(
            await new ProviderRegistrySwitchNeedsProbe(
                new Resolver(known: null)
            ).ImageVendorConnectedAsync("GEMINI_IMAGE", default)
        );
        Assert.False(
            await new ProviderRegistrySwitchNeedsProbe(
                new Resolver(fail: true)
            ).ImageVendorConnectedAsync("GEMINI_IMAGE", default)
        );
        Assert.False(
            await new UnreadableSwitchNeedsProbe().ImageVendorConnectedAsync(
                "GEMINI_IMAGE",
                default
            )
        );
        Assert.All(
            typeof(ISwitchNeedsProbe).GetMethods(),
            m => Assert.Equal(typeof(Task<bool>), m.ReturnType)
        );
    }

    [Fact]
    public void wc219_fs_20_the_registration_builds_the_service_and_the_overlay_without_a_database_is_a_no_op()
    {
        var empty = new ConfigurationManager();
        empty.AddRuntimeSwitchOverlay();
        Assert.DoesNotContain(
            ((IConfigurationBuilder)empty).Sources,
            s => s is RuntimeSwitchConfigurationSource
        );

        var unreachable = new ConfigurationManager();
        unreachable.AddInMemoryCollection(
            new Dictionary<string, string?>
            {
                ["ConnectionStrings:EmploymentRelationship"] =
                    "Host=127.0.0.1;Port=1;Database=x;Username=u;Timeout=1;Command Timeout=1",
                ["Policy:Enabled"] = "true",
                ["EmploymentReadiness:Environment"] = "uat",
            }
        );
        unreachable.AddRuntimeSwitchOverlay();
        Assert.Contains(
            ((IConfigurationBuilder)unreachable).Sources,
            s => s is RuntimeSwitchConfigurationSource
        );
        Assert.Equal("true", unreachable["Policy:Enabled"]);

        var services = new ServiceCollection();
        services.AddSingleton<IConfiguration>(empty);
        services.AddWc219FounderSwitches(empty);
        using var plain = services.BuildServiceProvider();
        Assert.IsType<InMemoryPlatformSwitchStore>(
            plain.GetRequiredService<IPlatformSwitchStore>()
        );
        Assert.IsType<UnreadableSwitchNeedsProbe>(plain.GetRequiredService<ISwitchNeedsProbe>());
        Assert.NotNull(plain.GetRequiredService<FounderSwitchService>());

        var wired = new ServiceCollection();
        wired.AddSingleton<IConfiguration>(unreachable);
        wired.AddSingleton<IProviderCredentialResolver>(new Resolver(known: "gemini-image"));
        wired.AddWc219FounderSwitches(unreachable);
        using var provider = wired.BuildServiceProvider();
        Assert.IsType<PostgresPlatformSwitchStore>(
            provider.GetRequiredService<IPlatformSwitchStore>()
        );
        Assert.IsType<ProviderRegistrySwitchNeedsProbe>(
            provider.GetRequiredService<ISwitchNeedsProbe>()
        );
        unreachable.Dispose();
    }

    private sealed class Resolver(string? known = null, bool fail = false)
        : IProviderCredentialResolver
    {
        public Task<ResolvedProviderCredential?> ResolveAsync(
            string providerName,
            CancellationToken ct
        ) =>
            fail
                ? throw new InvalidOperationException("down")
                : Task.FromResult<ResolvedProviderCredential?>(
                    providerName == known
                        ? new(providerName, "secret-reference", "1", "bearer")
                        : null
                );
    }
}

// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches, package F)
// Constitutional basis: C-023, C-059, C-063, FD-24

using System.Reflection;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Routing;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderSwitches;

public sealed class FounderSwitchApiTests
{
    private static JsonElement Item(JsonElement list, string key) =>
        list.GetProperty("switches")
            .EnumerateArray()
            .Single(s => s.GetProperty("key").GetString() == key);

    [Fact]
    public void wc219_fs_01_the_catalogue_is_closed_and_holds_the_three_models_and_every_locked_row()
    {
        var keys = FounderSwitchCatalogue.All.Select(item => item.Key).ToArray();
        Assert.Equal(keys.Length, keys.Distinct().Count());
        foreach (
            var model in new[]
            {
                "dma_boost_wallet_model",
                "dma_website_hosting_model",
                "dma_media_image_vendor",
            }
        )
        {
            var item = FounderSwitchCatalogue.Find(model)!;
            Assert.Equal("enum", item.Kind);
            Assert.False(item.Locked);
            Assert.True(item.IsOff(item.Options![0]));
            Assert.Contains(item.Recommended, item.Options);
        }

        Assert.Equal(
            ["UNDECIDED", "PREPAID_BOOST_WALLET", "OWNER_DIRECT_TO_META"],
            FounderSwitchCatalogue.Find("dma_boost_wallet_model")!.Options
        );
        Assert.Equal(
            ["NONE", "GEMINI_IMAGE"],
            FounderSwitchCatalogue.Find("dma_media_image_vendor")!.Options
        );
        foreach (
            var locked in new[]
            {
                "sandbox_allow_google_profile",
                "sandbox_allow_payment",
                "sandbox_allow_email",
                "sandbox_allow_messaging",
                "sandbox_allow_ads",
                "publish_sandbox_only",
                "wallet_authority",
                "employment_protocol_rollback_epoch",
                "acceptance_synthetic_tenants_enabled",
                "acceptance_synthetic_whatsapp_messages_per_minute",
                "kill_switch_skills",
                "graph_api_version",
                "platform_access",
                "dma_daily_cap_instagram",
            }
        )
            Assert.True(FounderSwitchCatalogue.Find(locked)!.Locked, locked);
        Assert.Null(FounderSwitchCatalogue.Find("not_a_switch"));
        Assert.Null(FounderSwitchCatalogue.Find(null));
        Assert.False(FounderSwitchCatalogue.IsSafeValue("wallet_authority", "LEGACY"));
        Assert.True(FounderSwitchCatalogue.IsSafeValue("dma_ads_executor_enabled", "false"));
        Assert.False(FounderSwitchCatalogue.IsSafeValue("dma_ads_executor_enabled", "true"));
        Assert.True(FounderSwitchCatalogue.IsSafeValue("dma_boost_wallet_model", "UNDECIDED"));
        Assert.False(FounderSwitchCatalogue.IsSafeValue("nothing", "false"));
        Assert.All(
            FounderSwitchCatalogue.All.Where(item => item.Kind == "bool" && !item.Locked),
            item => Assert.Equal("false", item.DefaultValue)
        );
    }

    [Fact]
    public async Task wc219_fs_02_the_list_answers_the_contract_shape_with_settings_as_the_source()
    {
        var rig = new SwitchRig(
            settings: new() { ["Policy:Enabled"] = "True", ["Sandbox:AllowEmail"] = "acct-1" }
        );

        var ok = await rig.Founder().ListAsync(default);

        Assert.Equal(200, SwitchRig.StatusOf(ok));
        var body = SwitchRig.BodyOf(ok);
        Assert.Equal("demo", body.GetProperty("environment").GetString());
        var policy = Item(body, "dma_policy_checks_enabled");
        Assert.Equal("bool", policy.GetProperty("kind").GetString());
        Assert.Equal("true", policy.GetProperty("effectiveValue").GetString());
        Assert.Equal("true", policy.GetProperty("baseValue").GetString());
        Assert.Equal(JsonValueKind.Null, policy.GetProperty("runtimeValue").ValueKind);
        Assert.Equal("settings", policy.GetProperty("source").GetString());
        Assert.False(policy.GetProperty("locked").GetBoolean());
        Assert.True(policy.GetProperty("appliesLive").GetBoolean());
        Assert.Equal("Skills", policy.GetProperty("group").GetString());
        var vendor = Item(body, "dma_media_image_vendor");
        Assert.Equal("NONE", vendor.GetProperty("effectiveValue").GetString());
        Assert.Equal("GEMINI_IMAGE", vendor.GetProperty("recommended").GetString());
        var need = vendor.GetProperty("needs").EnumerateArray().Single();
        Assert.True(need.GetProperty("hard").GetBoolean());
        Assert.False(need.GetProperty("met").GetBoolean());
        var sandbox = Item(body, "sandbox_allow_email");
        Assert.True(sandbox.GetProperty("locked").GetBoolean());
        Assert.Contains("separate Founder act", sandbox.GetProperty("lockedReason").GetString());
        Assert.Equal("acct-1", sandbox.GetProperty("effectiveValue").GetString());
        Assert.Equal(
            JsonValueKind.Null,
            Item(body, "dma_ads_executor_enabled").GetProperty("changedBy").ValueKind
        );
        Assert.DoesNotContain("secret", body.GetRawText(), StringComparison.OrdinalIgnoreCase);
    }

    [Fact]
    public async Task wc219_fs_03_only_the_founder_reads_and_only_a_step_up_changes_and_nothing_is_written_before()
    {
        var rig = new SwitchRig();

        Assert.Equal(403, SwitchRig.StatusOf(await rig.Controller("staff").ListAsync(default)));
        var noStepUp = rig.Controller(PlatformRoles.Founder, stepUp: false);
        Assert.Equal(200, SwitchRig.StatusOf(await noStepUp.ListAsync(default)));
        var refused = await noStepUp.SetAsync(
            "dma_policy_checks_enabled",
            SwitchRig.Change("true", acknowledge: true),
            default
        );
        Assert.Equal(403, SwitchRig.StatusOf(refused));
        Assert.Equal("step_up_required", SwitchRig.CodeOf(refused));
        var staffChange = await rig.Controller("staff")
            .SetAsync("dma_policy_checks_enabled", SwitchRig.Change("true"), default);
        Assert.Equal(403, SwitchRig.StatusOf(staffChange));
        var clearRefused = await noStepUp.ClearAsync(
            "dma_policy_checks_enabled",
            new FounderSwitchClearRequest("reset it", Guid.NewGuid()),
            default
        );
        Assert.Equal("step_up_required", SwitchRig.CodeOf(clearRefused));
        Assert.Empty(rig.Memory.Events);
        Assert.Empty(await rig.Store.ListOverridesAsync(default));
    }

    [Fact]
    public async Task wc219_fs_04_turning_on_needs_the_soft_needs_acknowledged_and_writes_one_audit_row()
    {
        var rig = new SwitchRig();
        var controller = rig.Founder();

        var open = await controller.SetAsync(
            "dma_scheduler_enabled",
            SwitchRig.Change("true"),
            default
        );
        Assert.Equal(422, SwitchRig.StatusOf(open));
        Assert.Equal("acknowledge_needs", SwitchRig.CodeOf(open));
        Assert.Empty(rig.Memory.Events);

        var done = await controller.SetAsync(
            "dma_scheduler_enabled",
            SwitchRig.Change("true", acknowledge: true),
            default
        );
        Assert.Equal(200, SwitchRig.StatusOf(done));
        var view = SwitchRig.BodyOf(done).GetProperty("switch");
        Assert.Equal("true", view.GetProperty("effectiveValue").GetString());
        Assert.Equal("false", view.GetProperty("baseValue").GetString());
        Assert.Equal("runtime", view.GetProperty("source").GetString());
        Assert.Equal("founder-1", view.GetProperty("changedBy").GetString());
        Assert.Contains(
            "fifteen seconds",
            SwitchRig.BodyOf(done).GetProperty("message").GetString()
        );
        var audit = Assert.Single(rig.Memory.Events);
        Assert.Equal("dma_scheduler_enabled", audit.Key);
        Assert.Null(audit.OldValue);
        Assert.Equal("true", audit.NewValue);
        Assert.Equal("SET", audit.Action);
        Assert.Equal("founder-1", audit.ChangedBy);
        Assert.True(audit.NeedsAcknowledged);
        Assert.Equal(SwitchRig.Now, audit.ChangedAt);

        var plain = await controller.SetAsync(
            "dma_policy_checks_enabled",
            SwitchRig.Change("true"),
            default
        );
        Assert.Equal(200, SwitchRig.StatusOf(plain));
        var next = await controller.SetAsync(
            "workbench_enabled",
            SwitchRig.Change("true"),
            default
        );
        Assert.Contains(
            "next deployment",
            SwitchRig.BodyOf(next).GetProperty("message").GetString()
        );
    }

    [Fact]
    public async Task wc223_the_model_pass_cannot_be_switched_on_until_the_environments_model_settings_are_complete()
    {
        var rig = new SwitchRig(
            settings: new Dictionary<string, string?> { ["TrialPlanner:Enabled"] = "true" }
        );
        var controller = rig.Founder();

        var unmet = await controller.SetAsync(
            "trial_model_pass_enabled",
            SwitchRig.Change("true", acknowledge: true),
            default
        );
        Assert.Equal(409, SwitchRig.StatusOf(unmet));
        Assert.Equal("needs_not_met", SwitchRig.CodeOf(unmet));
        var needs = SwitchRig.BodyOf(unmet).GetProperty("needs").EnumerateArray().ToArray();
        Assert.Contains(
            needs,
            need => need.GetProperty("text").GetString()!.Contains("model settings")
        );
        Assert.Empty(rig.Memory.Events);

        var complete = new SwitchRig(
            settings: new Dictionary<string, string?>
            {
                ["TrialPlanner:Enabled"] = "true",
                ["TrialModelPass:ProviderName"] = "google",
                ["TrialModelPass:Model"] = "gemini-flash-lite-latest",
                ["TrialModelPass:InputPaisePerMillion"] = "2600",
                ["TrialModelPass:OutputPaisePerMillion"] = "21200",
            }
        );
        var met = await complete
            .Founder()
            .SetAsync("trial_model_pass_enabled", SwitchRig.Change("true"), default);
        Assert.Equal(200, SwitchRig.StatusOf(met));
    }

    [Fact]
    public async Task wc236_r021_purchase_readiness_is_a_live_founder_switch_that_is_off_until_the_founder_sets_it()
    {
        var definition = FounderSwitchCatalogue.All.Single(item =>
            item.Key == PurchaseReadinessService.SwitchKey
        );
        Assert.True(definition.AppliesLive);
        Assert.Equal("false", definition.DefaultValue);
        Assert.Equal([PurchaseReadinessService.EnabledKey], definition.BpConfigKeys);

        var switched = await new SwitchRig()
            .Founder()
            .SetAsync(
                PurchaseReadinessService.SwitchKey,
                SwitchRig.Change("true", acknowledge: true),
                default
            );
        Assert.Equal(200, SwitchRig.StatusOf(switched));
    }

    [Fact]
    public async Task wc235_the_daily_ceiling_cannot_be_switched_on_until_its_amounts_are_set()
    {
        var unmet = await new SwitchRig()
            .Founder()
            .SetAsync(
                "trial_daily_ceiling_enabled",
                SwitchRig.Change("true", acknowledge: true),
                default
            );
        Assert.Equal(409, SwitchRig.StatusOf(unmet));
        Assert.Equal("needs_not_met", SwitchRig.CodeOf(unmet));

        var met = await new SwitchRig(
            settings: new Dictionary<string, string?>
            {
                ["TrialCeiling:DailyPaise"] = "10000",
                ["TrialCeiling:FirstSlicePaise"] = "2000",
            }
        )
            .Founder()
            .SetAsync("trial_daily_ceiling_enabled", SwitchRig.Change("true"), default);
        Assert.Equal(200, SwitchRig.StatusOf(met));
    }

    [Fact]
    public async Task wc219_fs_05_a_hard_need_that_is_unmet_refuses_with_the_list_until_the_credential_is_connected()
    {
        var rig = new SwitchRig();
        var controller = rig.Founder();

        var unmet = await controller.SetAsync(
            "dma_media_image_vendor",
            SwitchRig.Change("GEMINI_IMAGE", acknowledge: true),
            default
        );
        Assert.Equal(409, SwitchRig.StatusOf(unmet));
        Assert.Equal("needs_not_met", SwitchRig.CodeOf(unmet));
        var needs = SwitchRig.BodyOf(unmet).GetProperty("needs").EnumerateArray().ToArray();
        Assert.Single(needs);
        Assert.Contains("Admin > Providers", needs[0].GetProperty("text").GetString());
        Assert.Empty(rig.Memory.Events);

        rig.Probe.Connected = true;
        var met = await controller.SetAsync(
            "dma_media_image_vendor",
            SwitchRig.Change("GEMINI_IMAGE"),
            default
        );
        Assert.Equal(200, SwitchRig.StatusOf(met));
        Assert.Equal(
            "GEMINI_IMAGE",
            SwitchRig.BodyOf(met).GetProperty("switch").GetProperty("effectiveValue").GetString()
        );

        var chain = new SwitchRig();
        var needsPublication = await chain
            .Founder()
            .SetAsync(
                "dma_gbp_executor_enabled",
                SwitchRig.Change("true", acknowledge: true),
                default
            );
        Assert.Equal(409, SwitchRig.StatusOf(needsPublication));
        Assert.Equal(2, SwitchRig.BodyOf(needsPublication).GetProperty("needs").GetArrayLength());
        var settings = new SwitchRig(
            settings: new() { ["Publication:Enabled"] = "true", ["Google:CustodyDecided"] = "true" }
        );
        Assert.Equal(
            200,
            SwitchRig.StatusOf(
                await settings
                    .Founder()
                    .SetAsync(
                        "dma_gbp_executor_enabled",
                        SwitchRig.Change("true", acknowledge: true),
                        default
                    )
            )
        );
        var ads = new SwitchRig();
        Assert.Equal(
            "needs_not_met",
            SwitchRig.CodeOf(
                await ads.Founder()
                    .SetAsync(
                        "dma_ads_executor_enabled",
                        SwitchRig.Change("true", acknowledge: true),
                        default
                    )
            )
        );
        await ads.Founder()
            .SetAsync(
                "dma_boost_wallet_model",
                SwitchRig.Change("PREPAID_BOOST_WALLET", acknowledge: true),
                default
            );
        Assert.Equal(
            200,
            SwitchRig.StatusOf(
                await ads.Founder()
                    .SetAsync(
                        "dma_ads_executor_enabled",
                        SwitchRig.Change("true", acknowledge: true),
                        default
                    )
            )
        );
    }

    [Fact]
    public async Task wc219_fs_06_a_locked_unknown_or_wrong_value_never_changes_anything()
    {
        var rig = new SwitchRig();
        var controller = rig.Founder();

        var locked = await controller.SetAsync(
            "sandbox_allow_payment",
            SwitchRig.Change("acct-9"),
            default
        );
        Assert.Equal(403, SwitchRig.StatusOf(locked));
        Assert.Equal("switch_locked", SwitchRig.CodeOf(locked));
        Assert.Equal(
            "switch_locked",
            SwitchRig.CodeOf(
                await controller.SetAsync("wallet_authority", SwitchRig.Change("WALLET"), default)
            )
        );
        Assert.Equal(
            "switch_locked",
            SwitchRig.CodeOf(
                await controller.SetAsync("kill_switch_skills", SwitchRig.Change("true"), default)
            )
        );
        var clearLocked = await controller.ClearAsync(
            "graph_api_version",
            new FounderSwitchClearRequest("reset it", Guid.NewGuid()),
            default
        );
        Assert.Equal("switch_locked", SwitchRig.CodeOf(clearLocked));
        var unknown = await controller.SetAsync("invented", SwitchRig.Change("true"), default);
        Assert.Equal(404, SwitchRig.StatusOf(unknown));
        Assert.Equal(
            "switch_unknown",
            SwitchRig.CodeOf(
                await controller.ClearAsync(
                    "invented",
                    new FounderSwitchClearRequest("reset it", Guid.NewGuid()),
                    default
                )
            )
        );
        var notAllowed = await controller.SetAsync(
            "dma_boost_wallet_model",
            SwitchRig.Change("MAYBE"),
            default
        );
        Assert.Equal(422, SwitchRig.StatusOf(notAllowed));
        Assert.Equal("value_not_allowed", SwitchRig.CodeOf(notAllowed));
        Assert.Equal(
            "value_not_allowed",
            SwitchRig.CodeOf(
                await controller.SetAsync(
                    "dma_policy_checks_enabled",
                    SwitchRig.Change("yes"),
                    default
                )
            )
        );
        Assert.Equal(
            "value_not_allowed",
            SwitchRig.CodeOf(
                await controller.SetAsync(
                    "dma_policy_checks_enabled",
                    new FounderSwitchChangeRequest(null, "ok reason", Guid.NewGuid(), false),
                    default
                )
            )
        );
        var noReason = await controller.SetAsync(
            "dma_policy_checks_enabled",
            new("true", " ", Guid.NewGuid(), false),
            default
        );
        Assert.Equal("request_invalid", SwitchRig.CodeOf(noReason));
        Assert.Equal(
            "request_invalid",
            SwitchRig.CodeOf(
                await controller.SetAsync(
                    "dma_policy_checks_enabled",
                    new("true", "ok reason", null, false),
                    default
                )
            )
        );
        Assert.Equal(
            "request_invalid",
            SwitchRig.CodeOf(await controller.SetAsync("dma_policy_checks_enabled", null, default))
        );
        Assert.Equal(
            "request_invalid",
            SwitchRig.CodeOf(
                await controller.ClearAsync("dma_policy_checks_enabled", null, default)
            )
        );
        Assert.Equal(
            "request_invalid",
            SwitchRig.CodeOf(
                await controller.ClearAsync(
                    "dma_policy_checks_enabled",
                    new("x", Guid.NewGuid()),
                    default
                )
            )
        );
        Assert.Empty(rig.Memory.Events);
    }

    [Fact]
    public async Task wc219_fs_07_the_same_request_id_replays_once_and_a_different_change_with_it_conflicts()
    {
        var rig = new SwitchRig();
        var controller = rig.Founder();
        var request = Guid.NewGuid();

        var first = await controller.SetAsync(
            "dma_policy_checks_enabled",
            SwitchRig.Change("true", request),
            default
        );
        var again = await controller.SetAsync(
            "dma_policy_checks_enabled",
            SwitchRig.Change("true", request),
            default
        );

        Assert.Equal(200, SwitchRig.StatusOf(first));
        Assert.Equal(200, SwitchRig.StatusOf(again));
        Assert.Single(rig.Memory.Events);
        var conflict = await controller.SetAsync(
            "dma_policy_checks_enabled",
            SwitchRig.Change("false", request),
            default
        );
        Assert.Equal(409, SwitchRig.StatusOf(conflict));
        Assert.Equal("request_conflict", SwitchRig.CodeOf(conflict));
        var otherKey = await controller.SetAsync(
            "workbench_enabled",
            SwitchRig.Change("true", request),
            default
        );
        Assert.Equal("request_conflict", SwitchRig.CodeOf(otherKey));
        Assert.Single(rig.Memory.Events);

        var clear = Guid.NewGuid();
        var cleared = await controller.ClearAsync(
            "dma_policy_checks_enabled",
            new("clean up", clear),
            default
        );
        var clearedAgain = await controller.ClearAsync(
            "dma_policy_checks_enabled",
            new("clean up", clear),
            default
        );
        Assert.Equal(200, SwitchRig.StatusOf(cleared));
        Assert.Equal(200, SwitchRig.StatusOf(clearedAgain));
        Assert.Equal(2, rig.Memory.Events.Count);
        var clashing = await controller.SetAsync(
            "dma_policy_checks_enabled",
            SwitchRig.Change("true", clear),
            default
        );
        Assert.Equal("request_conflict", SwitchRig.CodeOf(clashing));
        var setAgain = await controller.SetAsync(
            "dma_policy_checks_enabled",
            SwitchRig.Change("true"),
            default
        );
        Assert.Equal(200, SwitchRig.StatusOf(setAgain));
        var clearClash = await controller.ClearAsync(
            "dma_policy_checks_enabled",
            new("clean up", request),
            default
        );
        Assert.Equal("request_conflict", SwitchRig.CodeOf(clearClash));
    }

    [Fact]
    public async Task wc219_fs_08_turning_off_is_always_allowed_even_with_unmet_needs_and_clearing_restores_the_settings_value()
    {
        var rig = new SwitchRig(
            settings: new()
            {
                ["AdsExecutor:Enabled"] = "true",
                ["AdsExecutor:WalletModel"] = "UNDECIDED",
            }
        );
        var controller = rig.Founder();

        var off = await controller.SetAsync(
            "dma_ads_executor_enabled",
            SwitchRig.Change("false"),
            default
        );
        Assert.Equal(200, SwitchRig.StatusOf(off));
        var view = SwitchRig.BodyOf(off).GetProperty("switch");
        Assert.Equal("false", view.GetProperty("effectiveValue").GetString());
        Assert.Equal("true", view.GetProperty("baseValue").GetString());
        Assert.Equal("runtime", view.GetProperty("source").GetString());

        var cleared = await controller.ClearAsync(
            "dma_ads_executor_enabled",
            new("back to settings", Guid.NewGuid()),
            default
        );
        var restored = SwitchRig.BodyOf(cleared).GetProperty("switch");
        Assert.Equal("true", restored.GetProperty("effectiveValue").GetString());
        Assert.Equal("settings", restored.GetProperty("source").GetString());
        Assert.Equal(JsonValueKind.Null, restored.GetProperty("runtimeValue").ValueKind);
        Assert.Equal(2, rig.Memory.Events.Count);
        Assert.Equal("CLEAR", rig.Memory.Events.Last().Action);
        Assert.Equal("false", rig.Memory.Events.Last().OldValue);

        var nothing = await controller.ClearAsync(
            "dma_ads_executor_enabled",
            new("again", Guid.NewGuid()),
            default
        );
        Assert.Equal(200, SwitchRig.StatusOf(nothing));
        Assert.Equal(2, rig.Memory.Events.Count);
    }

    [Fact]
    public async Task wc219_fs_09_in_production_every_spending_or_sending_switch_stays_read_only()
    {
        var rig = new SwitchRig("prod");
        var controller = rig.Founder();

        foreach (
            var key in new[]
            {
                "dma_media_uploads_enabled",
                "dma_ads_executor_enabled",
                "dma_boost_wallet_model",
                "dma_media_image_vendor",
                "dma_email_executor_enabled",
                "dma_messaging_executor_enabled",
                "dma_booking_executor_enabled",
                "dma_media_images_enabled",
            }
        )
        {
            var result = await controller.SetAsync(
                key,
                SwitchRig.Change(
                    key.EndsWith("model", StringComparison.Ordinal)
                        ? "PREPAID_BOOST_WALLET"
                        : "true",
                    acknowledge: true
                ),
                default
            );
            Assert.Equal("switch_locked", SwitchRig.CodeOf(result));
            Assert.Equal(
                "switch_locked",
                SwitchRig.CodeOf(
                    await controller.ClearAsync(key, new("reset it", Guid.NewGuid()), default)
                )
            );
        }

        var list = SwitchRig.BodyOf(await controller.ListAsync(default));
        Assert.True(Item(list, "dma_media_uploads_enabled").GetProperty("locked").GetBoolean());
        Assert.Contains(
            "Production",
            Item(list, "dma_ads_executor_enabled").GetProperty("lockedReason").GetString()
        );
        Assert.False(Item(list, "dma_policy_checks_enabled").GetProperty("locked").GetBoolean());
        Assert.Equal(
            200,
            SwitchRig.StatusOf(
                await controller.SetAsync(
                    "dma_policy_checks_enabled",
                    SwitchRig.Change("true"),
                    default
                )
            )
        );
        Assert.True(FounderSwitchService.IsProduction("Production"));
        Assert.False(FounderSwitchService.IsProduction("demo"));
        Assert.Equal("unknown", new SwitchRig(environment: "").Service.Environment);
    }

    [Fact]
    public async Task wc219_fs_10_the_internal_values_hold_only_runtime_values_for_the_other_runtimes()
    {
        var rig = new SwitchRig();
        var controller = rig.Founder();
        rig.Probe.Connected = true;
        await controller.SetAsync(
            "dma_scheduler_enabled",
            SwitchRig.Change("true", acknowledge: true),
            default
        );
        await controller.SetAsync(
            "dma_media_image_vendor",
            SwitchRig.Change("GEMINI_IMAGE"),
            default
        );
        await controller.SetAsync("dma_policy_checks_enabled", SwitchRig.Change("false"), default);
        await controller.SetAsync("workbench_enabled", SwitchRig.Change("true"), default);
        await controller.SetAsync(
            "dma_boost_wallet_model",
            SwitchRig.Change("PREPAID_BOOST_WALLET", acknowledge: true),
            default
        );

        var values = await rig.Service.RuntimeValuesAsync(default);

        Assert.Equal(
            new Dictionary<string, string>
            {
                ["dma_media_image_vendor"] = "GEMINI_IMAGE",
                ["dma_policy_checks_enabled"] = "false",
                ["dma_scheduler_enabled"] = "true",
            },
            values
        );
        await controller.ClearAsync(
            "dma_scheduler_enabled",
            new("reset it", Guid.NewGuid()),
            default
        );
        Assert.DoesNotContain(
            "dma_scheduler_enabled",
            (await rig.Service.RuntimeValuesAsync(default)).Keys
        );
    }

    [Fact]
    public void wc219_fs_11_the_internal_route_is_one_signed_post_and_the_founder_routes_are_staff_only()
    {
        var read = typeof(PlatformSwitchesInternalController).GetMethod(
            nameof(PlatformSwitchesInternalController.ReadAsync)
        )!;
        Assert.Single(read.GetCustomAttributes<HttpMethodAttribute>());
        Assert.IsType<HttpPostAttribute>(read.GetCustomAttributes<HttpMethodAttribute>().Single());
        Assert.Equal("/internal/v1/switches", PlatformSwitchesInternalController.ReadRoute);
        Assert.Equal("PLATFORM_SWITCHES_READ", PlatformSwitchesInternalController.ReadPurpose);
        var founder = typeof(FounderSwitchesController);
        Assert.NotNull(
            founder.GetCustomAttribute<Microsoft.AspNetCore.Authorization.AuthorizeAttribute>()
        );
        Assert.NotNull(
            founder.GetCustomAttribute<Waooaw.BusinessPlatform.Infrastructure.StaffIdentityRouteAttribute>()
        );
        Assert.Equal(
            "api/v1/founder/switches",
            founder.GetCustomAttribute<RouteAttribute>()!.Template
        );
        var verbs = founder
            .GetMethods()
            .SelectMany(m => m.GetCustomAttributes<HttpMethodAttribute>())
            .Select(a => a.HttpMethods.Single())
            .Order()
            .ToArray();
        Assert.Equal(["DELETE", "GET", "PUT"], verbs);
    }

    [Fact]
    public async Task wc236_r009_b4_an_override_of_the_model_pass_is_the_effective_value_and_the_environment_value_is_labelled_superseded()
    {
        var rig = new SwitchRig(
            settings: new Dictionary<string, string?>
            {
                ["TrialPlanner:Enabled"] = "true",
                ["TrialModelPass:Enabled"] = "true",
            }
        );
        await rig.Store.ApplyAsync(
            Guid.NewGuid(),
            "trial_model_pass_enabled",
            "false",
            "stop the pass",
            "founder-1",
            false,
            SwitchRig.Now,
            default
        );

        var body = SwitchRig.BodyOf(await rig.Founder().ListAsync(default));
        var pass = Item(body, "trial_model_pass_enabled");
        var planner = Item(body, "trial_planner_enabled");

        Assert.Equal("false", pass.GetProperty("effectiveValue").GetString());
        Assert.Equal("founder_override", pass.GetProperty("effectiveSource").GetString());
        Assert.Equal("true", pass.GetProperty("baseValue").GetString());
        Assert.Equal("superseded", pass.GetProperty("staticValueStatus").GetString());
        Assert.True(pass.GetProperty("conflict").GetBoolean());
        Assert.False(pass.GetProperty("invalid").GetBoolean());
        Assert.Contains("superseded", pass.GetProperty("note").GetString());
        Assert.Contains(
            "pr",
            pass.GetProperty("consumers").EnumerateArray().Select(c => c.GetString())
        );
        Assert.Equal("environment", planner.GetProperty("effectiveSource").GetString());
        Assert.Equal("in_force", planner.GetProperty("staticValueStatus").GetString());
        Assert.False(planner.GetProperty("conflict").GetBoolean());
        Assert.StartsWith("sha256:", body.GetProperty("catalogueDigest").GetString());
        Assert.Contains("Founder override", body.GetProperty("precedence").GetString());
    }

    [Fact]
    public async Task wc236_r009_an_unset_switch_reads_the_default_source()
    {
        var rig = new SwitchRig();

        var body = SwitchRig.BodyOf(await rig.Founder().ListAsync(default));
        var untouched = Item(body, "trial_spend_enabled");

        Assert.Equal("default", untouched.GetProperty("effectiveSource").GetString());
        Assert.Equal("false", untouched.GetProperty("effectiveValue").GetString());
        Assert.False(untouched.GetProperty("invalid").GetBoolean());
    }
}

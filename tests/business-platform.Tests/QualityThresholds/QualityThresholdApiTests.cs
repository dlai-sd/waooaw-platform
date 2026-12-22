// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §9
// Constitutional basis: C-049, C-059, C-063

using System.Reflection;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.QualityThresholds;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.QualityThresholds;

public sealed class QualityThresholdApiTests
{
    private static JsonElement Value(
        JsonElement list,
        string type,
        string key,
        string language = "*"
    ) =>
        list.GetProperty("types")
            .EnumerateArray()
            .Single(t => t.GetProperty("professionalTypeId").GetString() == type)
            .GetProperty("values")
            .EnumerateArray()
            .Single(v =>
                v.GetProperty("key").GetString() == key
                && v.GetProperty("language").GetString() == language
            );

    [Fact]
    public async Task wc225_qt_10_the_list_shows_every_type_every_value_with_source_range_and_floors()
    {
        var rig = new ThresholdRig();
        var list = ThresholdRig.BodyOf(await rig.Founder().ListAsync(default));

        Assert.Equal(
            ["*", "alpha_professional", "beta_professional"],
            list.GetProperty("types")
                .EnumerateArray()
                .Select(t => t.GetProperty("professionalTypeId").GetString())
        );
        var share = Value(list, "*", "scenario_pass_share");
        Assert.Equal(90m, share.GetProperty("value").GetDecimal());
        Assert.Equal("initial", share.GetProperty("source").GetString());
        Assert.True(share.GetProperty("provisional").GetBoolean());
        Assert.Equal(80m, share.GetProperty("min").GetDecimal());
        Assert.Equal(7, list.GetProperty("floors").GetArrayLength());
        foreach (var language in new[] { "en", "hi", "mr" })
            Assert.Equal(
                40m,
                Value(list, "alpha_professional", "turn_cost_paise_mean", language)
                    .GetProperty("value")
                    .GetDecimal()
            );
        Assert.Equal(
            0,
            list.GetProperty("types")
                .EnumerateArray()
                .First()
                .GetProperty("values")
                .EnumerateArray()
                .Count(v =>
                    v.GetProperty("language").GetString() != "*"
                    && !v.GetProperty("perLanguage").GetBoolean()
                )
        );
    }

    [Fact]
    public async Task wc225_qt_11_a_change_inside_range_and_step_applies_and_appears_with_its_source_and_last_change()
    {
        var rig = new ThresholdRig();
        var answer = await rig.Founder()
            .SetAsync(
                "alpha_professional",
                "scenario_pass_share",
                null,
                ThresholdRig.Change(95),
                default
            );
        Assert.Equal(200, ThresholdRig.StatusOf(answer));

        var list = ThresholdRig.BodyOf(await rig.Founder().ListAsync(default));
        var changed = Value(list, "alpha_professional", "scenario_pass_share");
        Assert.Equal(95m, changed.GetProperty("value").GetDecimal());
        Assert.Equal("override", changed.GetProperty("source").GetString());
        Assert.Equal(
            "the Founder tuned it",
            changed.GetProperty("lastChange").GetProperty("reason").GetString()
        );
        Assert.Equal(
            90m,
            Value(list, "beta_professional", "scenario_pass_share")
                .GetProperty("value")
                .GetDecimal()
        );
        Assert.Equal(1, list.GetProperty("setVersion").GetInt64());
    }

    [Fact]
    public async Task wc225_qt_12_the_value_must_be_inside_the_range_and_on_the_step()
    {
        var rig = new ThresholdRig();
        foreach (var bad in new[] { 79m, 101m, 90.5m })
            Assert.Equal(
                "value_not_allowed",
                ThresholdRig.CodeOf(
                    await rig.Founder()
                        .SetAsync(
                            "*",
                            "scenario_pass_share",
                            null,
                            ThresholdRig.Change(bad),
                            default
                        )
                )
            );
        Assert.Equal(
            200,
            ThresholdRig.StatusOf(
                await rig.Founder()
                    .SetAsync(
                        "*",
                        "ordinary_pass_fraction",
                        null,
                        ThresholdRig.Change(0.85m),
                        default
                    )
            )
        );
        Assert.Single(await rig.Store.ListEventsAsync(default));
    }

    [Fact]
    public async Task wc225_qt_13_a_floor_a_key_a_type_or_a_language_that_does_not_exist_is_refused_without_an_event()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        Assert.Equal(
            403,
            ThresholdRig.StatusOf(
                await controller.SetAsync(
                    "*",
                    "critical_failures",
                    null,
                    ThresholdRig.Change(1),
                    default
                )
            )
        );
        Assert.Equal(
            "threshold_locked",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "*",
                    "critical_failures",
                    null,
                    ThresholdRig.Change(1),
                    default
                )
            )
        );
        Assert.Equal(
            "threshold_unknown",
            ThresholdRig.CodeOf(
                await controller.SetAsync("*", "no_such_key", null, ThresholdRig.Change(1), default)
            )
        );
        Assert.Equal(
            "threshold_unknown",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "gamma_professional",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(95),
                    default
                )
            )
        );
        Assert.Equal(
            "threshold_unknown",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    "mr",
                    ThresholdRig.Change(95),
                    default
                )
            )
        );
        Assert.Equal(
            "threshold_unknown",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "*",
                    "turn_cost_paise_mean",
                    "fr",
                    ThresholdRig.Change(50),
                    default
                )
            )
        );
        Assert.Equal(
            200,
            ThresholdRig.StatusOf(
                await controller.SetAsync(
                    "*",
                    "turn_cost_paise_mean",
                    "mr",
                    ThresholdRig.Change(30),
                    default
                )
            )
        );
        Assert.Single(await rig.Store.ListEventsAsync(default));
    }

    [Fact]
    public async Task wc225_qt_14_the_reason_and_the_request_id_are_required()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        foreach (
            var body in new QualityThresholdChangeRequest[]
            {
                new(95, "no", Guid.NewGuid(), false),
                new(95, new string('x', 301), Guid.NewGuid(), false),
                new(95, "a good reason", null, false),
                new(95, "a good reason", Guid.Empty, false),
                new(95, null, Guid.NewGuid(), false),
            }
        )
            Assert.Equal(
                "request_invalid",
                ThresholdRig.CodeOf(
                    await controller.SetAsync("*", "scenario_pass_share", null, body, default)
                )
            );
        Assert.Equal(
            400,
            ThresholdRig.StatusOf(
                await controller.SetAsync("*", "scenario_pass_share", null, null, default)
            )
        );
        Assert.Empty(await rig.Store.ListEventsAsync(default));
    }

    [Fact]
    public async Task wc225_qt_15_a_request_id_replays_its_answer_and_conflicts_when_reused_for_another_change()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        var request = Guid.NewGuid();
        Assert.Equal(
            200,
            ThresholdRig.StatusOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(95, request),
                    default
                )
            )
        );
        Assert.Equal(
            200,
            ThresholdRig.StatusOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(95, request),
                    default
                )
            )
        );
        Assert.Equal(
            "request_conflict",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(96, request),
                    default
                )
            )
        );
        Assert.Single(await rig.Store.ListEventsAsync(default));
    }

    [Fact]
    public async Task wc225_qt_16_loosening_needs_an_acknowledgement_and_is_recorded_as_a_loosening()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        Assert.Equal(
            "acknowledge_loosening",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(85),
                    default
                )
            )
        );
        Assert.Equal(
            200,
            ThresholdRig.StatusOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(95),
                    default
                )
            )
        );
        Assert.Equal(
            "acknowledge_loosening",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(92),
                    default
                )
            )
        );
        Assert.Equal(
            200,
            ThresholdRig.StatusOf(
                await controller.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(85, acknowledge: true),
                    default
                )
            )
        );
        Assert.Equal(
            "acknowledge_loosening",
            ThresholdRig.CodeOf(
                await controller.SetAsync(
                    "*",
                    "turn_latency_p95_seconds",
                    null,
                    ThresholdRig.Change(8),
                    default
                )
            )
        );

        var events = await rig.Store.ListEventsAsync(default);
        Assert.Equal([false, true], events.Select(e => e.Loosening));
        Assert.Equal([false, true], events.Select(e => e.LooseningAcknowledged));
    }

    [Fact]
    public async Task wc225_qt_17_clear_returns_a_value_to_its_initial_and_accept_leaves_provisional()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        await controller.SetAsync(
            "*",
            "scenario_pass_share",
            null,
            ThresholdRig.Change(95),
            default
        );
        var cleared = ThresholdRig.BodyOf(
            await controller.ClearAsync(
                "*",
                "scenario_pass_share",
                null,
                ThresholdRig.Reason(),
                default
            )
        );
        Assert.Equal(90m, cleared.GetProperty("value").GetProperty("value").GetDecimal());
        Assert.Equal("initial", cleared.GetProperty("value").GetProperty("source").GetString());

        var accepted = ThresholdRig.BodyOf(
            await controller.AcceptAsync(
                "*",
                "scenario_pass_share",
                null,
                ThresholdRig.Reason(),
                default
            )
        );
        Assert.False(accepted.GetProperty("value").GetProperty("provisional").GetBoolean());
        Assert.True(accepted.GetProperty("value").GetProperty("accepted").GetBoolean());
        Assert.Equal(
            ["SET", "CLEAR", "ACCEPT"],
            (await rig.Store.ListEventsAsync(default)).Select(e => e.Action)
        );
    }

    [Fact]
    public async Task wc225_qt_18_language_then_type_then_default_decide_the_effective_value()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        await controller.SetAsync(
            "*",
            "turn_cost_paise_mean",
            null,
            ThresholdRig.Change(50, acknowledge: true),
            default
        );
        await controller.SetAsync(
            "alpha_professional",
            "turn_cost_paise_mean",
            "mr",
            ThresholdRig.Change(70, acknowledge: true),
            default
        );
        var list = ThresholdRig.BodyOf(await controller.ListAsync(default));

        Assert.Equal(
            70m,
            Value(list, "alpha_professional", "turn_cost_paise_mean", "mr")
                .GetProperty("value")
                .GetDecimal()
        );
        Assert.Equal(
            50m,
            Value(list, "alpha_professional", "turn_cost_paise_mean", "hi")
                .GetProperty("value")
                .GetDecimal()
        );
        Assert.Equal(
            50m,
            Value(list, "beta_professional", "turn_cost_paise_mean", "mr")
                .GetProperty("value")
                .GetDecimal()
        );
    }

    [Fact]
    public async Task wc225_qt_19_every_mutation_and_the_export_need_a_fresh_step_up_and_a_non_founder_is_refused_everywhere()
    {
        var rig = new ThresholdRig();
        var noStepUp = rig.Controller(PlatformRoles.Founder, stepUp: false);
        Assert.Equal(
            "step_up_required",
            ThresholdRig.CodeOf(
                await noStepUp.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(95),
                    default
                )
            )
        );
        Assert.Equal(
            "step_up_required",
            ThresholdRig.CodeOf(
                await noStepUp.ClearAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Reason(),
                    default
                )
            )
        );
        Assert.Equal(
            "step_up_required",
            ThresholdRig.CodeOf(
                await noStepUp.AcceptAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Reason(),
                    default
                )
            )
        );
        Assert.Equal("step_up_required", ThresholdRig.CodeOf(await noStepUp.ExportAsync(default)));
        Assert.Equal(200, ThresholdRig.StatusOf(await noStepUp.ListAsync(default)));

        var outsider = rig.Controller(role: null);
        Assert.Equal(403, ThresholdRig.StatusOf(await outsider.ListAsync(default)));
        Assert.Equal(
            403,
            ThresholdRig.StatusOf(
                await outsider.SetAsync(
                    "*",
                    "scenario_pass_share",
                    null,
                    ThresholdRig.Change(95),
                    default
                )
            )
        );
        Assert.Equal(403, ThresholdRig.StatusOf(await outsider.ExportAsync(default)));
        Assert.Equal(
            403,
            ThresholdRig.StatusOf(
                await outsider.VerifyAsync(new QualityThresholdVerifyRequest("0"), default)
            )
        );
        Assert.Empty(await rig.Store.ListEventsAsync(default));
    }

    [Fact]
    public async Task wc225_qt_20_the_export_carries_events_values_chain_head_and_a_digest_the_verify_route_knows()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        await controller.SetAsync(
            "*",
            "runs_per_scenario",
            null,
            ThresholdRig.Change(4, acknowledge: true),
            default
        );
        await controller.SetAsync(
            "alpha_professional",
            "turn_cost_paise_mean",
            "mr",
            ThresholdRig.Change(55, acknowledge: true),
            default
        );
        await controller.AcceptAsync(
            "alpha_professional",
            "turn_cost_paise_mean",
            "mr",
            ThresholdRig.Reason(),
            default
        );

        var exported = ThresholdRig.BodyOf(await controller.ExportAsync(default));
        var digest = exported.GetProperty("digest").GetString()!;
        Assert.Equal(3, exported.GetProperty("events").GetArrayLength());
        Assert.Equal(3, exported.GetProperty("setVersion").GetInt64());
        Assert.Matches("^[0-9a-f]{64}$", exported.GetProperty("chainHead").GetString()!);
        Assert.Equal(JsonValueKind.Null, exported.GetProperty("signature").ValueKind);
        Assert.Equal(rig.Catalogue.Digest, exported.GetProperty("catalogueDigest").GetString());
        Assert.True(ThresholdChain.Verify(await rig.Store.ListEventsAsync(default)));

        var known = ThresholdRig.BodyOf(
            await controller.VerifyAsync(new QualityThresholdVerifyRequest(digest), default)
        );
        Assert.True(known.GetProperty("known").GetBoolean());
        Assert.Equal(
            exported.GetProperty("chainHead").GetString(),
            known.GetProperty("chainHead").GetString()
        );
        var unknown = ThresholdRig.BodyOf(
            await controller.VerifyAsync(
                new QualityThresholdVerifyRequest(new string('0', 64)),
                default
            )
        );
        Assert.False(unknown.GetProperty("known").GetBoolean());
        Assert.False(
            ThresholdRig
                .BodyOf(await controller.VerifyAsync(null, default))
                .GetProperty("known")
                .GetBoolean()
        );
    }

    [Fact]
    public async Task wc225_qt_21_a_changed_historical_event_breaks_the_chain()
    {
        var rig = new ThresholdRig();
        await rig.Founder()
            .SetAsync(
                "*",
                "runs_per_scenario",
                null,
                ThresholdRig.Change(4, acknowledge: true),
                default
            );
        await rig.Founder()
            .SetAsync("*", "scenario_pass_share", null, ThresholdRig.Change(95), default);
        var events = (await rig.Store.ListEventsAsync(default)).ToList();
        Assert.True(ThresholdChain.Verify(events));

        events[0] = events[0] with { NewValue = 3m };
        Assert.False(ThresholdChain.Verify(events));
        events[0] = events[0] with { NewValue = 4m };
        events.RemoveAt(0);
        Assert.False(ThresholdChain.Verify(events));
    }

    [Fact]
    public void wc225_qt_22_the_controller_is_a_founder_staff_route_with_a_small_body_and_no_participant_lookup()
    {
        var type = typeof(FounderQualityThresholdsController);
        Assert.NotNull(type.GetCustomAttribute<AuthorizeAttribute>());
        Assert.NotNull(type.GetCustomAttribute<StaffIdentityRouteAttribute>());
        Assert.NotNull(type.GetCustomAttribute<RequestSizeLimitAttribute>());
        Assert.Equal(
            "api/v1/founder/quality-thresholds",
            type.GetCustomAttribute<RouteAttribute>()!.Template
        );
        var source = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Controllers/FounderQualityThresholdsController.cs"
            )
        );
        Assert.DoesNotContain("FindFirstValue(\"participant_id\")", source);
    }
}

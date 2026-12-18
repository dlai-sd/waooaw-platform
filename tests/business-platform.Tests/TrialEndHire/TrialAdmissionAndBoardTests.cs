// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §7 T1-07, T1-08, T1-09 and architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §7 T7-07, T7-08 (WC220-R036, WC220-R048, WC220-R055, WC220-R056)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Claims;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

public sealed class TrialAdmissionTests
{
    private static IConfiguration CeilingOn(bool paused = false, string ceiling = "10000", string slice = "3000") =>
        Kit.Config(
            (TrialEndHireSwitches.DailyCeilingKey, "true"),
            (TrialEndHireSwitches.DailyPaiseKey, ceiling),
            (TrialEndHireSwitches.FirstSlicePaiseKey, slice),
            (TrialEndHireSwitches.AdmissionPausedKey, paused ? "true" : "false")
        );

    private sealed class Rig
    {
        public MemoryQueue Queue { get; } = new();
        public FakeBilling Billing { get; } = new();
        public MemoryFunnel Funnel { get; } = new();
        public TestClock Clock { get; } = new(Kit.T0);

        public TrialFunnelService FunnelService() =>
            new(Funnel, Kit.Config((TrialEndHireSwitches.FunnelKey, "true")), Clock);

        public TrialAdmissionGate Gate(IConfiguration configuration) =>
            new(Queue, Billing, configuration, Clock, FunnelService());

        public TrialQueueService Drain(IConfiguration configuration) =>
            new(Queue, Gate(configuration), configuration, Clock, FunnelService());

        public Task<TrialAdmissionDecision> Start(IConfiguration configuration, Guid intent) =>
            Gate(configuration).DecideAsync(Kit.Tenant, intent, Kit.ProfessionalType, default);
    }

    [Fact]
    public async Task R056_with_the_ceiling_switch_off_every_start_is_admitted_and_billing_is_not_asked()
    {
        var rig = new Rig();
        rig.Billing.RemainingPaise = 0;

        var plain = await rig.Start(Kit.Config(), Guid.NewGuid());
        var pausedFlagAlone = await rig.Start(Kit.Config((TrialEndHireSwitches.AdmissionPausedKey, "true")), Guid.NewGuid());
        var explicitlyOff = await rig.Start(Kit.Config((TrialEndHireSwitches.DailyCeilingKey, "false")), Guid.NewGuid());

        Assert.True(plain.Admit && pausedFlagAlone.Admit && explicitlyOff.Admit);
        Assert.Equal(0, rig.Billing.CeilingCalls);
        Assert.Empty(rig.Queue.Items);
    }

    [Fact]
    public async Task T1_07_a_start_is_admitted_while_one_first_slice_fits_and_queued_above_the_ceiling()
    {
        var rig = new Rig();
        var configuration = CeilingOn();

        rig.Billing.RemainingPaise = 3000;
        Assert.True((await rig.Start(configuration, Guid.NewGuid())).Admit);

        rig.Billing.RemainingPaise = 2999;
        var first = await rig.Start(configuration, Guid.NewGuid());
        rig.Clock.Now = Kit.T0.AddMinutes(1);
        var second = await rig.Start(configuration, Guid.NewGuid());

        Assert.False(first.Admit);
        Assert.Equal(TrialQueueReasons.CeilingReached, first.Queued!.Reason);
        Assert.Equal(TrialQueueStatuses.Queued, first.Queued.Status);
        Assert.Equal(1, first.Queued.Position);
        Assert.Equal(2, second.Queued!.Position);
        Assert.Equal(TrialQueueWords.MessageKey, first.Queued.MessageKey);
        Assert.Equal(Kit.T0.AddHours(72), first.Queued.ExpiresAt);
        Assert.Equal(2, rig.Funnel.Items.Count(item => item.Name == "trial_queued"));
    }

    [Fact]
    public async Task T1_08_the_pause_queues_new_starts_even_when_there_is_room()
    {
        var rig = new Rig();
        rig.Billing.RemainingPaise = 1_000_000;

        var decision = await rig.Start(CeilingOn(paused: true), Guid.NewGuid());

        Assert.False(decision.Admit);
        Assert.Equal(TrialQueueReasons.Paused, decision.Queued!.Reason);
        Assert.Contains("paused new trial starts", decision.Queued.PlainMessage, StringComparison.Ordinal);
    }

    [Fact]
    public async Task T1_07_a_start_is_queued_when_billing_or_the_first_slice_cannot_be_read_never_admitted_blind()
    {
        var rig = new Rig();
        rig.Billing.RemainingPaise = null;
        var unreadable = await rig.Start(CeilingOn(), Guid.NewGuid());
        rig.Billing.RemainingPaise = 1_000_000;
        var noSlice = await rig.Start(CeilingOn(slice: "0"), Guid.NewGuid());

        Assert.Equal(TrialQueueReasons.CeilingUnreadable, unreadable.Queued!.Reason);
        Assert.Equal(TrialQueueReasons.CeilingUnreadable, noSlice.Queued!.Reason);
    }

    [Fact]
    public async Task T1_08_a_newcomer_waits_behind_older_waiting_starts_even_when_there_is_room_again()
    {
        var rig = new Rig();
        var configuration = CeilingOn();
        rig.Billing.RemainingPaise = 0;
        await rig.Start(configuration, Guid.NewGuid());
        rig.Billing.RemainingPaise = 9000;
        rig.Clock.Now = Kit.T0.AddMinutes(1);

        var newcomer = await rig.Start(configuration, Guid.NewGuid());

        Assert.False(newcomer.Admit);
        Assert.Equal(2, newcomer.Queued!.Position);
    }

    [Fact]
    public async Task T1_08_releasing_the_pause_drains_the_queue_oldest_first_within_the_room_and_each_release_holds_a_slice()
    {
        var rig = new Rig();
        var paused = CeilingOn(paused: true);
        var intents = new[] { Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid() };
        foreach (var intent in intents)
        {
            await rig.Start(paused, intent);
            rig.Clock.Now = rig.Clock.Now.AddMinutes(1);
        }
        rig.Billing.RemainingPaise = 6000; // two first slices of 3000

        Assert.Equal(0, await rig.Drain(paused).DrainAsync(default)); // still paused: nothing starts

        var open = CeilingOn();
        Assert.Equal(2, await rig.Drain(open).DrainAsync(default));
        Assert.Equal(
            [TrialQueueStatuses.Ready, TrialQueueStatuses.Ready, TrialQueueStatuses.Queued],
            intents.Select(intent => rig.Queue.Items.Single(item => item.IntentId == intent).Status)
        );
        Assert.Equal(0, await rig.Drain(open).DrainAsync(default)); // released starts hold the room until their owners begin

        var begun = await rig.Start(open, intents[0]);
        Assert.True(begun.Admit);
        Assert.Equal(TrialQueueStatuses.Admitted, rig.Queue.Items.Single(item => item.IntentId == intents[0]).Status);
        Assert.Equal(1, await rig.Drain(open).DrainAsync(default));
        Assert.Equal(TrialQueueStatuses.Ready, rig.Queue.Items.Single(item => item.IntentId == intents[2]).Status);
        Assert.Equal(3, rig.Funnel.Items.Count(item => item.Name == "trial_queue_released"));
    }

    [Fact]
    public async Task T1_07_a_start_that_was_released_or_admitted_is_never_cut_by_the_ceiling_or_the_pause()
    {
        var rig = new Rig();
        var intent = Guid.NewGuid();
        rig.Billing.RemainingPaise = 0;
        await rig.Start(CeilingOn(), intent);
        var entry = rig.Queue.Items.Single();
        rig.Queue.Items[0] = entry with { Status = TrialQueueStatuses.Ready };

        var released = await rig.Start(CeilingOn(paused: true), intent);
        var replay = await rig.Start(CeilingOn(paused: true), intent);

        Assert.True(released.Admit);
        Assert.True(replay.Admit);
    }

    [Fact]
    public async Task T1_08_the_owner_who_returns_is_admitted_as_soon_as_there_is_room_but_only_in_order()
    {
        var rig = new Rig();
        var configuration = CeilingOn();
        var first = Guid.NewGuid();
        var second = Guid.NewGuid();
        rig.Billing.RemainingPaise = 0;
        await rig.Start(configuration, first);
        rig.Clock.Now = Kit.T0.AddMinutes(1);
        await rig.Start(configuration, second);

        rig.Billing.RemainingPaise = 3000;
        var notYet = await rig.Start(configuration, second);
        var inOrder = await rig.Start(configuration, first);

        Assert.False(notYet.Admit);
        Assert.Equal(2, notYet.Queued!.Position);
        Assert.True(inOrder.Admit);
    }

    [Fact]
    public async Task T1_08_a_start_that_waited_past_its_limit_ends_with_a_kind_message_and_an_open_invitation()
    {
        var rig = new Rig();
        var intent = Guid.NewGuid();
        rig.Billing.RemainingPaise = 0;
        await rig.Start(CeilingOn(), intent);
        rig.Clock.Now = Kit.T0.AddHours(73);

        await rig.Drain(CeilingOn()).DrainAsync(default);
        var later = await rig.Start(CeilingOn(), intent);

        Assert.Equal(TrialQueueStatuses.Ended, rig.Queue.Items.Single().Status);
        Assert.False(later.Admit);
        Assert.Contains("welcome to ask again", later.Queued!.PlainMessage, StringComparison.Ordinal);
    }

    [Fact]
    public async Task T1_08_the_place_in_line_is_read_only_by_the_tenant_that_queued()
    {
        var rig = new Rig();
        var intent = Guid.NewGuid();
        rig.Billing.RemainingPaise = 0;
        await rig.Start(CeilingOn(), intent);

        Assert.NotNull(await rig.Gate(CeilingOn()).StateAsync(Kit.Tenant, intent, default));
        Assert.Null(await rig.Gate(CeilingOn()).StateAsync(Kit.OtherTenant, intent, default));
        Assert.Null(await rig.Gate(CeilingOn()).StateAsync(Kit.Tenant, Guid.NewGuid(), default));
    }

    [Fact]
    public void T1_09_the_queue_words_hold_no_countdown_or_scarcity_claim()
    {
        foreach (var reason in new[] { TrialQueueReasons.CeilingReached, TrialQueueReasons.Paused, TrialQueueReasons.CeilingUnreadable })
            foreach (var status in new[] { TrialQueueStatuses.Queued, TrialQueueStatuses.Ended })
                Assert.Empty(TrialPressurePatterns.Scan(TrialQueueWords.For(reason, status)));
        Assert.Contains(
            "We start a limited number of trials a day so each one gets our full attention.",
            TrialQueueWords.For(TrialQueueReasons.CeilingReached, TrialQueueStatuses.Queued),
            StringComparison.Ordinal
        );
    }
}

public sealed class TrialFunnelAndSwitchTests
{
    private sealed class ThrowingFunnel : ITrialFunnelStore
    {
        public Task AppendAsync(string eventName, string step, string? domainTag, string? pathTag, DateTimeOffset at, CancellationToken ct) =>
            throw new InvalidOperationException("the store is down");

        public Task<IReadOnlyList<FunnelCount>> CountAsync(DateTimeOffset from, DateTimeOffset to, CancellationToken ct) =>
            throw new InvalidOperationException("the store is down");
    }

    private static TrialFunnelService Service(MemoryFunnel store, bool on = true) =>
        new(store, Kit.Config((TrialEndHireSwitches.FunnelKey, on ? "true" : "false")), new TestClock(Kit.T0));

    [Fact]
    public async Task R055_with_the_switch_off_nothing_is_recorded()
    {
        var store = new MemoryFunnel();

        Assert.False(await Service(store, on: false).RecordAsync("trial_started", null, null, default));
        Assert.False(await new TrialFunnelService(store, Kit.Config(), new TestClock(Kit.T0)).RecordAsync("trial_started", null, null, default));
        Assert.Empty(store.Items);
    }

    [Fact]
    public async Task R055_an_event_in_the_vocabulary_is_recorded_with_its_step_and_bounded_tags_only()
    {
        var store = new MemoryFunnel();
        var service = Service(store);

        Assert.True(await service.RecordAsync("hire_paid", "dental_clinic", "THIN_EVIDENCE", default));
        Assert.True(await service.RecordAsync("trial_queued", null, null, default));

        Assert.Equal(("hire_paid", "J7_AFTER_PAYMENT", "dental_clinic", "THIN_EVIDENCE"), store.Items[0]);
        Assert.Equal("J2_QUEUED", store.Items[1].Step);
    }

    [Theory]
    [InlineData("a_name_nobody_defined", null, null)]
    [InlineData("hire_paid", "Dental Clinic!", null)]
    [InlineData("hire_paid", "name@example.com", null)]
    [InlineData("hire_paid", null, "FREE_TEXT_PATH")]
    [InlineData("hire_paid", null, "thin_evidence")]
    public async Task R055_an_unknown_name_or_a_tag_outside_its_closed_shape_is_refused_and_nothing_is_stored(
        string name,
        string? domain,
        string? path
    )
    {
        var store = new MemoryFunnel();

        Assert.False(await Service(store).RecordAsync(name, domain, path, default));
        Assert.Empty(store.Items);
    }

    [Fact]
    public void R055_the_vocabulary_covers_every_step_and_matches_the_shape_the_table_enforces()
    {
        var steps = TrialFunnelVocabulary.StepByEvent.Values.Select(step => step.Split('_')[0]).Distinct().Order().ToArray();

        Assert.Equal(["J0", "J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8"], steps);
        foreach (var (name, step) in TrialFunnelVocabulary.StepByEvent)
        {
            Assert.Matches(new Regex("^[a-z][a-z0-9_]{2,47}$"), name);
            Assert.Matches(new Regex("^J[0-8]_[A-Z_]{3,20}$"), step);
        }
        Assert.Equal(10, TrialFunnelVocabulary.PathTags.Count);
    }

    [Fact]
    public async Task R055_losing_an_event_never_breaks_the_step_that_raised_it()
    {
        var service = new TrialFunnelService(
            new ThrowingFunnel(),
            Kit.Config((TrialEndHireSwitches.FunnelKey, "true")),
            new TestClock(Kit.T0)
        );

        await service.TryRecordAsync("trial_started", null, null, default);
        await Assert.ThrowsAsync<InvalidOperationException>(() => service.RecordAsync("trial_started", null, null, default));
    }

    [Fact]
    public void R056_every_switch_is_off_unless_the_value_is_exactly_true_and_is_a_closed_off_by_default_founder_switch()
    {
        var keys = new[]
        {
            (TrialEndHireSwitches.EndHire, TrialEndHireSwitches.EndHireKey),
            (TrialEndHireSwitches.DailyCeiling, TrialEndHireSwitches.DailyCeilingKey),
            (TrialEndHireSwitches.AdmissionPaused, TrialEndHireSwitches.AdmissionPausedKey),
            (TrialEndHireSwitches.Funnel, TrialEndHireSwitches.FunnelKey),
            (TrialEndHireSwitches.Board, TrialEndHireSwitches.BoardKey),
        };
        foreach (var (switchKey, configurationKey) in keys)
        {
            var definition = FounderSwitchCatalogue.Find(switchKey);
            Assert.NotNull(definition);
            Assert.Equal("bool", definition.Kind);
            Assert.Equal("false", definition.DefaultValue);
            Assert.False(definition.Locked);
            Assert.True(definition.AppliesLive);
            Assert.Contains(configurationKey, definition.BpConfigKeys);
            Assert.False(TrialEndHireSwitches.On(null, configurationKey));
            Assert.False(TrialEndHireSwitches.On(Kit.Config(), configurationKey));
            Assert.False(TrialEndHireSwitches.On(Kit.Config((configurationKey, "yes")), configurationKey));
            Assert.False(TrialEndHireSwitches.On(Kit.Config((configurationKey, "false")), configurationKey));
            Assert.True(TrialEndHireSwitches.On(Kit.Config((configurationKey, "TRUE")), configurationKey));
        }
    }

    [Fact]
    public void R056_a_setting_that_is_not_a_whole_number_falls_back()
    {
        Assert.Equal(7, TrialEndHireSwitches.Number(Kit.Config(("k", "oops")), "k", 7));
        Assert.Equal(7, TrialEndHireSwitches.Number(Kit.Config(("k", "-1")), "k", 7));
        Assert.Equal(7, TrialEndHireSwitches.Number(null, "k", 7));
        Assert.Equal(42, TrialEndHireSwitches.Number(Kit.Config(("k", "42")), "k", 7));
    }
}

public sealed class TrialEconomicsTests
{
    private static readonly string[] Forbidden =
    [
        "agencyMoney",
        "credentials",
        "perCustomerAdSpend",
        "customerText",
        "token",
        "password",
        "secret",
        "email",
        "phone",
        "tenantId",
        "customerId",
        "businessName",
    ];

    private sealed class Rig
    {
        public FakeBilling Billing { get; } = new();
        public MemoryHireLinks Links { get; } = new();
        public MemoryFunnel Funnel { get; } = new();
        public MemoryQueue Queue { get; } = new();
        public TestClock Clock { get; } = new(Kit.T0);

        public TrialEconomicsService Service(IConfiguration? configuration = null, long? contribution = null) =>
            new(
                Billing,
                Links,
                Funnel,
                Queue,
                new FakeContribution(contribution),
                new AgentTypeDomainTagResolver(),
                configuration ?? Kit.Config(),
                Clock
            );
    }

    private static TrialCostRow Row(
        long settled,
        string outcome = "ACTIVE",
        string type = Kit.ProfessionalType,
        Guid? id = null,
        params (string Tranche, long Paise)[] tranches
    ) =>
        new(
            id ?? Guid.NewGuid(),
            type,
            Kit.T0,
            20000,
            settled,
            tranches.Select(item => new TrancheSpend(item.Tranche, item.Paise)).ToArray(),
            outcome
        );

    private static IConfiguration Min(int count) => Kit.Config((TrialEndHireSwitches.MinCohortKey, count.ToString()));

    [Fact]
    public void T7_07_the_cohort_is_one_india_time_iso_week()
    {
        Assert.Equal("2026-W51", TrialEconomicsService.WeekOf(Kit.T0));
        Assert.Equal(
            new DateTimeOffset(2026, 12, 14, 0, 0, 0, TimeSpan.FromHours(5.5)),
            TrialEconomicsService.WeekStart("2026-W51")
        );
        Assert.Equal("2026-W52", TrialEconomicsService.WeekOf(new DateTimeOffset(2026, 12, 20, 19, 0, 0, TimeSpan.Zero))); // 00:30 Monday in India
        foreach (var bad in new[] { null, "", "garbage", "2026-W00", "2026-W54", "2026-51", "1999-W10" })
            Assert.Null(TrialEconomicsService.WeekStart(bad));
    }

    [Fact]
    public async Task T7_07_a_cohort_smaller_than_the_first_review_count_is_marked_too_few_to_read_and_shows_no_figure()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000, "CONVERTED"), Row(3000), Row(2000)];

        var view = await rig.Service().GetAsync("2026-W51", default);

        Assert.Equal(3, view.TrialsStarted);
        Assert.Equal(50, view.MinimumToRead);
        foreach (var metric in new[] { view.AcquisitionCostPerTrial, view.Conversion, view.CostPerHire, view.PaybackMonths })
        {
            Assert.False(metric.Readable);
            Assert.Null(metric.Value);
            Assert.Null(metric.Paise);
            Assert.Equal("TOO_FEW_TO_READ", metric.Reason);
        }
        Assert.All(view.ByDomain, cut => Assert.False(cut.EnoughToRead));
    }

    [Fact]
    public async Task T7_07_the_metrics_are_computed_as_defined_from_the_cost_view_and_the_hire_records()
    {
        var rig = new Rig();
        var returning = Guid.NewGuid();
        rig.Billing.Cost =
        [
            Row(1000, "CONVERTED", tranches: [("T1", 1000)]),
            Row(3000, "EXPIRED", id: returning, tranches: [("T1", 2000), ("T2", 1000)]),
        ];
        rig.Links.Items.Add(
            new TrialHireLink(Kit.Tenant, Guid.NewGuid(), returning, Guid.NewGuid(), TrialHireLinkKinds.Return, Kit.T0.AddDays(20))
        );

        var view = await rig.Service(Min(2), contribution: 1000).GetAsync("2026-W51", default);

        Assert.Equal(2, view.TrialsStarted);
        Assert.Equal(2000, view.AcquisitionCostPerTrial.Paise);
        Assert.Equal(1000, view.AcquisitionCostSpreadMin.Paise);
        Assert.Equal(3000, view.AcquisitionCostSpreadMax.Paise);
        Assert.Equal(1.0, view.Conversion.Value);
        Assert.Equal(2000, view.CostPerHire.Paise);
        Assert.Equal(2.0, view.PaybackMonths.Value);
        Assert.Equal(
            [("T1", 3000L, 2), ("T2", 1000L, 1)],
            view.SpendByTranche.Select(item => (item.Tranche, item.SettledPaise, item.Trials))
        );
        Assert.Equal(Kit.ProfessionalType.ToLowerInvariant(), Assert.Single(view.ByDomain).Key);
    }

    [Fact]
    public async Task T7_07_payback_is_not_guessed_when_pricing_and_delivery_cost_cannot_be_read()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000, "CONVERTED"), Row(3000, "CONVERTED")];

        var view = await rig.Service(Min(2)).GetAsync("2026-W51", default);

        Assert.True(view.CostPerHire.Readable);
        Assert.False(view.PaybackMonths.Readable);
        Assert.Equal("CONTRIBUTION_NOT_READ", view.PaybackMonths.Reason);
    }

    [Fact]
    public async Task T7_07_no_hires_yet_and_an_unavailable_cost_view_are_said_plainly()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000), Row(3000)];
        var noHires = await rig.Service(Min(2)).GetAsync("2026-W51", default);

        rig.Billing.Cost = null;
        var unavailable = await rig.Service(Min(2)).GetAsync("2026-W51", default);

        Assert.Equal("NO_HIRES_YET", noHires.CostPerHire.Reason);
        Assert.Equal(0.0, noHires.Conversion.Value);
        Assert.False(unavailable.CostViewAvailable);
        Assert.Equal("COST_VIEW_UNAVAILABLE", unavailable.AcquisitionCostSpreadMin.Reason);
    }

    [Fact]
    public async Task T7_07_the_board_carries_no_agency_money_credential_per_customer_ad_spend_or_customer_text()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000, "CONVERTED", tranches: [("T1", 1000)])];
        rig.Funnel.Items.Add(("hire_paid", "J7_AFTER_PAYMENT", null, "THIN_EVIDENCE"));

        var view = await rig.Service(Min(1)).GetAsync("2026-W51", default);
        var names = Kit.PropertyNames(view);

        Assert.DoesNotContain(names, name => Forbidden.Contains(name, StringComparer.OrdinalIgnoreCase));
        Assert.Equal(["agencyMoney", "credentials", "perCustomerAdSpend", "customerText"], view.Redaction);
        Assert.Equal("hire_paid", Assert.Single(view.Funnel).Event);
    }

    [Fact]
    public async Task T7_08_the_board_shows_the_ceiling_its_use_the_queue_and_the_pause()
    {
        var rig = new Rig();
        rig.Billing.RemainingPaise = 4000;
        rig.Queue.Items.Add(new TrialQueueEntry(Guid.NewGuid(), Kit.Tenant, Guid.NewGuid(), Kit.ProfessionalType, "CEILING_REACHED", TrialQueueStatuses.Queued, Kit.T0, Kit.T0.AddHours(72)));
        rig.Queue.Items.Add(new TrialQueueEntry(Guid.NewGuid(), Kit.Tenant, Guid.NewGuid(), Kit.ProfessionalType, "CEILING_REACHED", TrialQueueStatuses.Queued, Kit.T0, Kit.T0.AddHours(72)));
        rig.Queue.Items.Add(new TrialQueueEntry(Guid.NewGuid(), Kit.Tenant, Guid.NewGuid(), Kit.ProfessionalType, "PAUSED", TrialQueueStatuses.Ready, Kit.T0, Kit.T0.AddHours(72)));
        var on = Kit.Config(
            (TrialEndHireSwitches.DailyCeilingKey, "true"),
            (TrialEndHireSwitches.AdmissionPausedKey, "true"),
            (TrialEndHireSwitches.DailyPaiseKey, "10000"),
            (TrialEndHireSwitches.FirstSlicePaiseKey, "3000")
        );

        var shown = (await rig.Service(on).GetAsync("2026-W51", default)).Ceiling;
        var off = (await rig.Service().GetAsync("2026-W51", default)).Ceiling;

        Assert.Equal(new CeilingBoard(true, true, 10000, 4000, 3000, 2, 1), shown);
        Assert.False(off.Enabled);
        Assert.Null(off.CeilingPaise);
        Assert.Null(off.RemainingTodayPaise);
    }

    // ----- the Founder route -----

    private static FounderTrialEconomicsController Controller(Rig rig, IConfiguration configuration, ClaimsPrincipal user) =>
        new(rig.Service(configuration), configuration, NullLogger<FounderTrialEconomicsController>.Instance)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext { User = user } },
        };

    private static ClaimsPrincipal Person(string? role)
    {
        Claim[] claims =
            role is null
                ? []
                : [new Claim("participant_id", Guid.NewGuid().ToString()), new Claim(ClaimTypes.Role, role)];
        return new ClaimsPrincipal(new ClaimsIdentity(claims, role is null ? null : "test"));
    }

    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    [Fact]
    public async Task T7_07_only_a_signed_in_founder_reads_the_board()
    {
        var rig = new Rig();
        var on = Kit.Config((TrialEndHireSwitches.BoardKey, "true"));

        var anonymous = await Controller(rig, on, Person(null)).GetAsync("2026-W51", default);
        var customer = await Controller(rig, on, Person("customer")).GetAsync("2026-W51", default);

        Assert.Equal(401, Assert.IsType<ContentResult>(anonymous).StatusCode);
        Assert.Equal(403, Assert.IsType<ContentResult>(customer).StatusCode);
    }

    [Fact]
    public async Task R056_with_the_board_switch_off_the_route_answers_switch_off_and_nothing_else()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000)];

        var result = await Controller(rig, Kit.Config(), Person(PlatformRoles.Founder)).GetAsync("2026-W51", default);

        var body = JsonSerializer.SerializeToElement(Assert.IsType<OkObjectResult>(result).Value, Web);
        Assert.False(body.GetProperty("switchOn").GetBoolean());
        Assert.False(body.TryGetProperty("trialEconomics", out _));
    }

    [Fact]
    public async Task T7_07_the_founder_reads_the_economics_of_a_cohort_week_and_a_bad_week_is_refused()
    {
        var rig = new Rig();
        rig.Billing.Cost = [Row(1000)];
        var on = Kit.Config((TrialEndHireSwitches.BoardKey, "true"));

        var ok = await Controller(rig, on, Person(PlatformRoles.Founder)).GetAsync("2026-W51", default);
        var bad = await Controller(rig, on, Person(PlatformRoles.Founder)).GetAsync("next week", default);

        var body = JsonSerializer.SerializeToElement(Assert.IsType<OkObjectResult>(ok).Value, Web);
        Assert.True(body.GetProperty("switchOn").GetBoolean());
        Assert.Equal("2026-W51", body.GetProperty("trialEconomics").GetProperty("cohortWeek").GetString());
        Assert.Equal(400, Assert.IsType<ContentResult>(bad).StatusCode);
    }
}

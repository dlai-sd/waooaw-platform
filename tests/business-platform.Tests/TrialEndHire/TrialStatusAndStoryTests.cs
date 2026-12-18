// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §7 T6-01, T6-03, T6-07, T6-12 (WC220-R031, WC220-R032, WC220-R035, WC220-R051, WC220-R056)
// Constitutional basis: C-001, C-059, C-101

using System.Net;
using System.Text;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

public sealed class TrialStatusAndStoryTests
{
    private static readonly Guid TrialId = Guid.Parse("2b9d7e3a-0000-4000-8000-000000000002");
    private static readonly Guid RelationshipId = Guid.Parse("b1f0c9a2-0000-4000-8000-000000000001");

    private sealed class Rig
    {
        public FakeBilling Billing { get; } = new();
        public FakeBindings Bindings { get; } = new();
        public MemoryRetentionStore Retention { get; } = new();
        public TestClock Clock { get; } = new(Kit.T0);
        public MemoryFunnel Funnel { get; } = new();

        public Rig()
        {
            Bindings.Items.Add(Kit.Binding(TrialId, RelationshipId));
        }

        public TrialStatusService Status(int retentionDays = 90) =>
            new(Bindings, Billing, Retention, Kit.Retention(retentionDays), Clock);

        public TrialFunnelService FunnelService(bool on = true) =>
            new(
                Funnel,
                Kit.Config((TrialEndHireSwitches.FunnelKey, on ? "true" : "false")),
                Clock
            );
    }

    [Fact]
    public async Task T6_01_days_left_and_the_end_date_are_billings_own_and_never_computed_here()
    {
        var rig = new Rig();
        rig.Billing.Status = Kit.Status(TrialId, "ACTIVE", Kit.T0.AddDays(12), daysLeft: 12);
        rig.Clock.Now = Kit.T0.AddYears(3); // a clock far from the trial changes nothing: no component derives a date

        var view = await rig.Status().GetAsync(Kit.Tenant, RelationshipId, default);

        Assert.NotNull(view);
        Assert.True(view.BillingReadable);
        Assert.Equal(12, view.DaysLeft);
        Assert.Equal(Kit.T0.AddDays(12), view.EndsAt);
        Assert.Equal(Kit.T0.AddDays(12).ToString("yyyy-MM-dd"), view.EndsOn);
    }

    [Fact]
    public async Task T6_01_a_trial_billing_cannot_read_shows_no_date_and_no_hire_step()
    {
        var rig = new Rig();
        rig.Billing.Status = null;

        var view = await rig.Status().GetAsync(Kit.Tenant, RelationshipId, default);

        Assert.NotNull(view);
        Assert.False(view.BillingReadable);
        Assert.Null(view.DaysLeft);
        Assert.Null(view.EndsAt);
        Assert.False(view.HireStep.Offered);
        Assert.Equal(HireStepReasons.StatusUnreadable, view.HireStep.Reason);
    }

    [Fact]
    public async Task T6_01_a_relationship_without_a_trial_has_no_status()
    {
        var rig = new Rig();

        Assert.Null(await rig.Status().GetAsync(Kit.Tenant, Guid.NewGuid(), default));
        Assert.Null(await rig.Status().GetAsync(Kit.OtherTenant, RelationshipId, default));
    }

    [Fact]
    public async Task T6_07_the_hire_step_is_offered_only_while_the_billing_profile_can_activate()
    {
        var rig = new Rig();
        rig.Billing.Status = Kit.Status(TrialId, "ACTIVE", Kit.T0.AddDays(3), 3);

        var open = await rig.Status().GetAsync(Kit.Tenant, RelationshipId, default);
        Assert.True(open!.HireStep.Offered);
        Assert.Equal(TrialId, open.HireStep.FromTrialId);

        rig.Billing.Readiness = new HireReadiness(false, "BILLING_PROFILE_NOT_AUTHORIZED");
        var closed = await rig.Status().GetAsync(Kit.Tenant, RelationshipId, default);
        Assert.False(closed!.HireStep.Offered);
        Assert.Equal(HireStepReasons.HiringNotOpen, closed.HireStep.Reason);
        Assert.Equal("Hiring is not open yet. We will tell you the moment it is.", closed.HireStep.PlainMessage);

        rig.Billing.Readiness = null;
        var unreadable = await rig.Status().GetAsync(Kit.Tenant, RelationshipId, default);
        Assert.False(unreadable!.HireStep.Offered);
        Assert.Equal(HireStepReasons.StatusUnreadable, unreadable.HireStep.Reason);
    }

    [Fact]
    public async Task T6_07_a_trial_that_became_a_hire_offers_no_second_hire()
    {
        var rig = new Rig();
        rig.Billing.Status = Kit.Status(TrialId, "CONVERTED", Kit.T0.AddDays(-2), 0);

        var view = await rig.Status().GetAsync(Kit.Tenant, RelationshipId, default);

        Assert.False(view!.HireStep.Offered);
        Assert.Equal(HireStepReasons.AlreadyHired, view.HireStep.Reason);
        Assert.Null(view.Retention);
    }

    [Fact]
    public async Task T6_12_an_ended_trial_is_kept_for_the_retention_setting_and_can_be_hired_later_until_then()
    {
        var rig = new Rig();
        var endsAt = Kit.T0.AddDays(-1);
        rig.Billing.Status = Kit.Status(TrialId, "EXPIRED", endsAt, 0);

        var view = await rig.Status(retentionDays: 45).GetAsync(Kit.Tenant, RelationshipId, default);

        Assert.Equal(45, view!.Retention!.RetentionDays);
        Assert.Equal(endsAt.AddDays(45), view.Retention.RetainUntil);
        Assert.True(view.Retention.CanReturn);
        Assert.False(view.Retention.OfferApplies); // no trial offer after the end
        Assert.True(view.HireStep.Offered);
        Assert.Contains("until " + endsAt.AddDays(45).ToString("yyyy-MM-dd"), view.Retention.PlainMessage);

        rig.Clock.Now = endsAt.AddDays(46);
        var later = await rig.Status(retentionDays: 45).GetAsync(Kit.Tenant, RelationshipId, default);
        Assert.False(later!.Retention!.CanReturn);
        Assert.False(later.HireStep.Offered);
        Assert.Equal(HireStepReasons.RetentionEnded, later.HireStep.Reason);
    }

    // ----- T6-03 the story -----

    private static StoryEvidence Evidence() =>
        new(
            [
                new ObservedItem("google reviews", "patients praise how painless we are", "obs_g1", Kit.T0.AddDays(-3)),
                new ObservedItem("website", null, "obs_w1", Kit.T0.AddDays(-5)),
                new ObservedItem("a claim with no source", "unsourced", "", Kit.T0.AddDays(-1)),
            ],
            [
                new PreparedItem("WEEK_PREVIEW", "a calendar and three posts", "out_01J8Z3K9", Kit.T0.AddDays(-2)),
                new PreparedItem("POST_PREVIEW", null, " ", Kit.T0.AddDays(-2)),
            ],
            ["getting_us_found", "reviews"]
        );

    [Fact]
    public void T6_03_every_story_line_carries_an_evidence_reference_and_a_line_without_one_is_refused()
    {
        var story = TrialStoryBuilder.Build(Evidence(), TrialStoryService.PhaseDayTen);

        Assert.NotEmpty(story.Lines);
        Assert.All(story.Lines, line => Assert.False(string.IsNullOrWhiteSpace(line.EvidenceRef)));
        Assert.DoesNotContain(story.Lines, line => line.Text.Contains("unsourced", StringComparison.Ordinal));
        Assert.Equal(3, story.Lines.Count); // two sourced observations and one sourced preview
        Assert.Equal(["SAW", "SAW", "PREPARED"], story.Lines.Select(line => line.Kind));
        Assert.All(story.Sources, source => Assert.False(string.IsNullOrWhiteSpace(source.EvidenceRef)));
        Assert.Equal(TrialStoryBuilder.PlainLimits, story.Limits);
    }

    [Fact]
    public void T6_03_the_next_steps_are_in_stage_names_and_the_story_speaks_as_one_team()
    {
        var story = TrialStoryBuilder.Build(Evidence(), TrialStoryService.PhaseEnd);

        Assert.Equal(
            [
                "In our first month I would start with getting us found and watch the rest.",
                "After that I would work on reviews.",
            ],
            story.Next
        );
        Assert.All(story.Lines, line => Assert.StartsWith("I ", line.Text, StringComparison.Ordinal));
    }

    [Fact]
    public void T6_03_the_story_the_end_alert_the_queue_and_the_hire_step_hold_no_pressure_pattern()
    {
        var story = TrialStoryBuilder.Build(Evidence(), TrialStoryService.PhaseDayTen);
        var texts = story
            .Lines.Select(line => line.Text)
            .Concat(story.Next)
            .Concat(story.Limits)
            .Append(TrialEndService.EndAlertMeaning(90, Kit.T0.AddDays(90)))
            .Append(TrialQueueWords.For(TrialQueueReasons.CeilingReached, TrialQueueStatuses.Queued))
            .Append(TrialQueueWords.For(TrialQueueReasons.Paused, TrialQueueStatuses.Queued))
            .Append(TrialQueueWords.For(TrialQueueReasons.CeilingUnreadable, TrialQueueStatuses.Queued))
            .Append(TrialQueueWords.For(TrialQueueReasons.CeilingReached, TrialQueueStatuses.Ended))
            .Append("Hiring is not open yet. We will tell you the moment it is.")
            .Append("Our trial has ended and what we prepared is no longer kept. You can start a new hire any time.");

        foreach (var text in texts)
            Assert.Empty(TrialPressurePatterns.Scan(text));
    }

    [Fact]
    public void T6_03_the_pressure_pattern_scan_finds_countdowns_scarcity_and_loss_framing()
    {
        Assert.NotEmpty(TrialPressurePatterns.Scan("Hurry, last chance to hire me"));
        Assert.NotEmpty(TrialPressurePatterns.Scan("Only 2 hours left"));
        Assert.NotEmpty(TrialPressurePatterns.Scan("You will lose everything we prepared"));
        Assert.NotEmpty(TrialPressurePatterns.Scan("Thousands of owners already hired us"));
        Assert.Empty(TrialPressurePatterns.Scan("We keep what we prepared until the date we told you."));
    }

    [Fact]
    public void T6_03_the_new_end_alert_names_what_is_kept_and_until_when_and_speaks_as_one_team()
    {
        var text = TrialEndService.EndAlertMeaning(90, new DateTimeOffset(2027, 3, 18, 0, 0, 0, TimeSpan.Zero));

        Assert.Contains("90 days", text, StringComparison.Ordinal);
        Assert.Contains("2027-03-18", text, StringComparison.Ordinal);
        Assert.StartsWith("Our free trial has ended", text, StringComparison.Ordinal);
        Assert.DoesNotContain("Your ", text, StringComparison.Ordinal);
    }

    private TrialStoryService StoryService(Rig rig) =>
        new(rig.Status(), new FakeEvidence(Evidence()), rig.FunnelService());

    [Theory]
    [InlineData("ACTIVE", 12, false, null)]
    [InlineData("ACTIVE", 5, false, null)]
    [InlineData("ACTIVE", 4, true, "DAY_10")]
    [InlineData("ACTIVE", 1, true, "DAY_10")]
    [InlineData("EXPIRED", 0, true, "END")]
    [InlineData("CONVERTED", 0, true, "END")]
    public async Task T6_02_the_story_is_made_at_about_day_ten_and_at_the_end_and_not_before(
        string billingStatus,
        int daysLeft,
        bool available,
        string? phase
    )
    {
        var rig = new Rig();
        rig.Billing.Status = Kit.Status(TrialId, billingStatus, Kit.T0.AddDays(billingStatus == "ACTIVE" ? daysLeft : -1), daysLeft);

        var view = await StoryService(rig).GetAsync(Kit.Tenant, RelationshipId, default);

        Assert.Equal(available, view!.Available);
        Assert.Equal(phase, view.Phase);
        Assert.Equal(available, view.Story is not null);
        Assert.Equal(available ? 1 : 0, rig.Funnel.Items.Count(item => item.Name == "trial_story_shown"));
    }

    [Fact]
    public async Task T6_02_at_expiry_the_one_step_to_hire_comes_with_the_story_when_hiring_is_open()
    {
        var rig = new Rig();
        rig.Billing.Status = Kit.Status(TrialId, "EXPIRED", Kit.T0.AddHours(-1), 0);

        var view = await StoryService(rig).GetAsync(Kit.Tenant, RelationshipId, default);

        Assert.True(view!.HireStep.Offered);
        Assert.Equal(1, rig.Funnel.Items.Count(item => item.Name == "hire_step_shown"));
    }

    // ----- T6-12 retention and purge -----

    private sealed class RetentionRig
    {
        public MemoryRetentionStore Store { get; } = new();
        public MemoryHireLinks Links { get; } = new();
        public FakeErasure Erasure { get; } = new();
        public MemoryFunnel Funnel { get; } = new();
        public TestClock Clock { get; } = new(Kit.T0);

        public TrialRetentionService Service(int days = 45) =>
            new(
                Store,
                Links,
                Erasure,
                new TrialFunnelService(Funnel, Kit.Config((TrialEndHireSwitches.FunnelKey, "true")), Clock),
                Kit.Retention(days),
                Clock,
                NullLogger<TrialRetentionService>.Instance
            );
    }

    [Fact]
    public async Task T6_12_a_trial_that_ends_is_marked_once_with_the_retention_setting_and_one_event()
    {
        var rig = new RetentionRig();
        var trialRelationship = Guid.NewGuid();
        var endsAt = Kit.T0.AddDays(-1);

        var first = await rig.Service(45).MarkEndedAsync(Kit.Tenant, trialRelationship, TrialId, endsAt, default);
        await rig.Service(10).MarkEndedAsync(Kit.Tenant, trialRelationship, TrialId, endsAt, default);

        Assert.Single(rig.Store.Items);
        Assert.Equal(endsAt.AddDays(45), first.RetainUntil);
        Assert.Equal(TrialRetentionStates.Retained, first.State);
        Assert.Equal(1, rig.Funnel.Items.Count(item => item.Name == "trial_ended_no_hire"));
    }

    [Fact]
    public async Task T6_12_the_purge_erases_the_trial_scope_only_after_the_retention_ends_and_only_once()
    {
        var rig = new RetentionRig();
        var trialRelationship = Guid.NewGuid();
        await rig.Service(45).MarkEndedAsync(Kit.Tenant, trialRelationship, TrialId, Kit.T0, default);

        Assert.Equal(0, await rig.Service().PurgeDueAsync(default));
        Assert.Empty(rig.Erasure.Calls);

        rig.Clock.Now = Kit.T0.AddDays(45).AddMinutes(1);
        Assert.Equal(1, await rig.Service().PurgeDueAsync(default));
        Assert.Equal(0, await rig.Service().PurgeDueAsync(default));

        var call = Assert.Single(rig.Erasure.Calls);
        Assert.Equal((Kit.Tenant, trialRelationship, TrialRetentionService.PurgeRequester), call);
        var mark = Assert.Single(rig.Store.Items);
        Assert.Equal(TrialRetentionStates.Purged, mark.State);
        Assert.NotNull(mark.PurgedAt);
    }

    [Fact]
    public async Task T6_12_a_trial_hired_within_its_retention_is_never_purged()
    {
        var rig = new RetentionRig();
        var trialRelationship = Guid.NewGuid();
        await rig.Service(45).MarkEndedAsync(Kit.Tenant, trialRelationship, TrialId, Kit.T0, default);
        await rig.Links.AddAsync(
            new TrialHireLink(Kit.Tenant, Guid.NewGuid(), TrialId, trialRelationship, TrialHireLinkKinds.Return, Kit.T0.AddDays(10)),
            default
        );
        rig.Clock.Now = Kit.T0.AddDays(60);

        Assert.Equal(0, await rig.Service().PurgeDueAsync(default));

        Assert.Empty(rig.Erasure.Calls);
        Assert.Equal(TrialRetentionStates.Hired, Assert.Single(rig.Store.Items).State);
    }

    // ----- T6-01 the billing reader parses what billing reports -----

    private sealed class StubHandler(Func<HttpRequestMessage, HttpResponseMessage> respond) : HttpMessageHandler
    {
        public List<string> Paths { get; } = [];

        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            Paths.Add(request.RequestUri!.PathAndQuery);
            return Task.FromResult(respond(request));
        }
    }

    private sealed class StubFactory(StubHandler handler) : IHttpClientFactory
    {
        public HttpClient CreateClient(string name) =>
            new(handler, disposeHandler: false) { BaseAddress = new Uri("http://billing.test") };
    }

    private static HttpResponseMessage Json(string body, HttpStatusCode code = HttpStatusCode.OK) =>
        new(code) { Content = new StringContent(body, Encoding.UTF8, "application/json") };

    [Fact]
    public async Task T6_01_the_reader_passes_on_billings_end_date_days_left_hire_start_and_ceiling_exactly()
    {
        var handler = new StubHandler(request =>
            request.RequestUri!.AbsolutePath switch
            {
                var path when path.StartsWith("/trial/status/", StringComparison.Ordinal) =>
                    Json(
                        $$"""{"trial_id":"{{TrialId}}","status":"ACTIVE","started_at":"2026-12-17T09:30:00+00:00","expires_at":"2026-12-31T09:30:00+00:00","ends_on":"2026-12-31","days_left":12}"""
                    ),
                "/trial/hire-readiness" => Json("""{"agent_type":"X","open":false,"code":"BILLING_PROFILE_NOT_AUTHORIZED"}"""),
                var path when path.StartsWith("/trial/hire-start/", StringComparison.Ordinal) =>
                    Json(
                        """{"payment_reference":"pay_1","hire_started_at":"2026-12-30T18:21:07+00:00","hire_started_on":"2026-12-30","hire_started_at_source":"PROVIDER","trial_id":null,"offer_disclosure":null}"""
                    ),
                "/trial/ceiling" =>
                    Json(
                        """{"dayStart":"2026-12-17T18:30:00+00:00","ceilingPaise":10000,"spentTodayPaise":1000,"unspentFirstSlicesPaise":2000,"remainingTodayPaise":7000,"firstSlicePaise":3000}"""
                    ),
                _ => Json("{}", HttpStatusCode.NotFound),
            }
        );
        var reader = new HttpTrialBillingReader(new StubFactory(handler));

        var status = await reader.GetStatusAsync(Kit.Tenant, TrialId, default);
        var readiness = await reader.GetHireReadinessAsync("X", default);
        var start = await reader.GetHireStartAsync("pay_1", default);
        var ceiling = await reader.GetCeilingAsync(10000, 3000, default);

        Assert.Equal(12, status!.DaysLeft);
        Assert.Equal(new DateTimeOffset(2026, 12, 31, 9, 30, 0, TimeSpan.Zero), status.EndsAt);
        Assert.Equal("2026-12-31", status.EndsOn);
        Assert.False(readiness!.Open);
        Assert.Equal("PROVIDER", start!.Source);
        Assert.Null(start.TrialId);
        Assert.Equal(7000, ceiling!.RemainingTodayPaise);
        Assert.Contains($"/trial/status/{Kit.Tenant}?trial_id={TrialId}", handler.Paths);
    }

    [Fact]
    public async Task T6_01_a_reader_that_cannot_reach_billing_answers_null_never_a_guess()
    {
        var reader = new HttpTrialBillingReader(new StubFactory(new StubHandler(_ => Json("{}", HttpStatusCode.ServiceUnavailable))));
        var broken = new HttpTrialBillingReader(new StubFactory(new StubHandler(_ => Json("not json"))));

        Assert.Null(await reader.GetStatusAsync(Kit.Tenant, TrialId, default));
        Assert.Null(await reader.GetCeilingAsync(1, 1, default));
        Assert.Null(await reader.GetAcquisitionCostAsync(Kit.T0, Kit.T0.AddDays(7), default));
        Assert.Null(await broken.GetStatusAsync(Kit.Tenant, TrialId, default));
    }
}

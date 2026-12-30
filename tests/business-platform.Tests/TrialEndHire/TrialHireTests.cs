// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §7 T6-09, T6-10, T6-11 (WC220-R033, WC220-R034, WC220-R051, WC220-R057)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

public sealed class TrialHireTests
{
    private static readonly Guid TrialId = Guid.Parse("2b9d7e3a-0000-4000-8000-000000000002");
    private static readonly Guid TrialRelationship = Guid.Parse(
        "b1f0c9a2-0000-4000-8000-000000000001"
    );
    private static readonly Guid HireRelationship = Guid.Parse(
        "c3a1d4f6-0000-4000-8000-000000000003"
    );

    private sealed class Rig
    {
        public FakeBilling Billing { get; } = new();
        public FakeBindings Bindings { get; } = new();
        public MemoryRetentionStore Retention { get; } = new();
        public MemoryHireLinks Links { get; } = new();
        public MemoryCarryOver Carry { get; } = new();
        public InMemoryContextFactStore Facts { get; } = new();
        public InMemoryLedgerStore Ledger { get; } = new();
        public MemoryFunnel Funnel { get; } = new();
        public TestClock Clock { get; } = new(Kit.T0);

        public Rig()
        {
            Bindings.Items.Add(Kit.Binding(TrialId, TrialRelationship));
            Billing.Status = Kit.Status(TrialId, "ACTIVE", Kit.T0.AddDays(5), 5);
        }

        public TrialHireLinkService Service(int retentionDays = 90) =>
            new(
                Bindings,
                Billing,
                Retention,
                Links,
                Carry,
                Facts,
                Ledger,
                new FakePreviews("out_p1", "out_p2"),
                new TrialFunnelService(
                    Funnel,
                    Kit.Config((TrialEndHireSwitches.FunnelKey, "true")),
                    Clock
                ),
                Kit.Retention(retentionDays),
                Kit.Config(),
                Clock
            );

        public Task<FromTrialCheck> Check(
            Guid? tenant = null,
            string type = Kit.ProfessionalType,
            string version = "1.0.0"
        ) => Service().ValidateAsync(tenant ?? Kit.Tenant, TrialId, type, version, default);
    }

    // ----- T6-09 fromTrialId validation -----

    [Fact]
    public async Task T6_09_a_trial_of_another_customer_or_an_unknown_trial_is_simply_not_found()
    {
        var rig = new Rig();

        Assert.Equal(FromTrialCodes.NotFound, (await rig.Check(tenant: Kit.OtherTenant)).Code);
        Assert.Equal(
            FromTrialCodes.NotFound,
            (
                await rig.Service()
                    .ValidateAsync(
                        Kit.Tenant,
                        Guid.NewGuid(),
                        Kit.ProfessionalType,
                        "1.0.0",
                        default
                    )
            ).Code
        );
    }

    [Fact]
    // covers M06-A15-02: a hire from a trial must be the same professional type and version as the trial
    public async Task T6_09_a_trial_of_another_professional_type_or_version_is_refused()
    {
        var rig = new Rig();

        Assert.Equal(
            FromTrialCodes.OtherProfessional,
            (await rig.Check(type: "DIGITAL_OTHER")).Code
        );
        Assert.Equal(FromTrialCodes.OtherProfessional, (await rig.Check(version: "2.0.0")).Code);
    }

    [Fact]
    public async Task T6_09_a_trial_already_converted_or_already_linked_is_refused()
    {
        var rig = new Rig();
        rig.Billing.Status = Kit.Status(TrialId, "CONVERTED", Kit.T0.AddDays(-2), 0);
        Assert.Equal(FromTrialCodes.AlreadyConverted, (await rig.Check()).Code);

        var linked = new Rig();
        await linked.Links.AddAsync(
            new TrialHireLink(
                Kit.Tenant,
                HireRelationship,
                TrialId,
                TrialRelationship,
                TrialHireLinkKinds.Conversion,
                Kit.T0
            ),
            default
        );
        Assert.Equal(FromTrialCodes.AlreadyConverted, (await linked.Check()).Code);
    }

    [Fact]
    public async Task T6_09_an_expired_trial_is_accepted_within_its_retention_and_refused_after_it()
    {
        var rig = new Rig();
        var endsAt = Kit.T0.AddDays(-10);
        rig.Billing.Status = Kit.Status(TrialId, "EXPIRED", endsAt, 0);

        var within = await rig.Check();
        Assert.True(within.Ok);
        Assert.Equal("EXPIRED", within.TrialStatus);

        rig.Clock.Now = endsAt.AddDays(91);
        Assert.Equal(FromTrialCodes.RetentionEnded, (await rig.Check()).Code);

        rig.Clock.Now = Kit.T0;
        rig.Retention.Items.Add(
            new TrialRetentionMark(
                Kit.Tenant,
                TrialRelationship,
                TrialId,
                endsAt,
                endsAt.AddDays(90),
                TrialRetentionStates.Purged,
                Kit.T0
            )
        );
        Assert.Equal(FromTrialCodes.RetentionEnded, (await rig.Check()).Code);
    }

    [Fact]
    public async Task T6_09_billing_that_cannot_be_read_or_a_profile_that_cannot_activate_refuses_the_hire_before_any_charge()
    {
        var closed = new Rig();
        closed.Billing.Readiness = new HireReadiness(false, "BILLING_PROFILE_NOT_AUTHORIZED");
        Assert.Equal(FromTrialCodes.HiringNotOpen, (await closed.Check()).Code);

        var noReadiness = new Rig();
        noReadiness.Billing.Readiness = null;
        Assert.Equal(FromTrialCodes.Unreadable, (await noReadiness.Check()).Code);

        var noStatus = new Rig();
        noStatus.Billing.Status = null;
        Assert.Equal(FromTrialCodes.Unreadable, (await noStatus.Check()).Code);
    }

    [Fact]
    public async Task T6_09_an_active_trial_of_the_same_customer_type_and_version_is_accepted()
    {
        var check = await new Rig().Check();

        Assert.True(check.Ok);
        Assert.Null(check.Code);
        Assert.Equal(TrialRelationship, check.Binding!.RelationshipId);
        Assert.Equal("ACTIVE", check.TrialStatus);
    }

    // ----- T6-11 carry-over -----

    private static ContextFact MakeFact(
        string key,
        string provenance,
        string json,
        string evidence,
        DateTimeOffset observed,
        bool google = false
    ) =>
        new(
            key,
            provenance,
            JsonSerializer.SerializeToElement(JsonDocument.Parse(json).RootElement),
            evidence,
            observed,
            google,
            google ? 30 : null,
            google ? Kit.T0.AddDays(29) : null
        );

    private static async Task SeedTrialAsync(Rig rig)
    {
        foreach (
            var fact in new[]
            {
                MakeFact(
                    "business.name",
                    "SAID",
                    "\"Smile Dental\"",
                    "owner_turn_3",
                    Kit.T0.AddDays(-10)
                ),
                MakeFact(
                    "reviews.summary",
                    "OBSERVED",
                    """{"summary":"patients praise how painless we are"}""",
                    "obs_g1",
                    Kit.T0.AddDays(-3)
                ),
                MakeFact(
                    "site.summary",
                    "OBSERVED",
                    """{"summary":"an old page"}""",
                    "obs_old",
                    Kit.T0.AddDays(-60)
                ),
                MakeFact(
                    "google.profile",
                    "OBSERVED",
                    """{"summary":"profile"}""",
                    "obs_gp",
                    Kit.T0.AddDays(-1),
                    google: true
                ),
                MakeFact(
                    "ask.said_once.reviews",
                    "SAID",
                    """{"asked":true}""",
                    "ask_1",
                    Kit.T0.AddDays(-8)
                ),
            }
        )
            await rig.Facts.AppendAsync(
                Kit.Tenant,
                TrialRelationship,
                fact,
                "PLATFORM",
                Kit.T0,
                default
            );
        await rig.Ledger.AddLessonAsync(
            new LedgerScope(Kit.Tenant, TrialRelationship),
            new LessonRecord("ls_1234abcd", "SKILL", "what we learned", null, null, null, Kit.T0),
            default
        );
    }

    [Fact]
    // covers M02-A05-02, R01-02, R01-03, J03-03, P02-A02-03, J04-03, M03-A10-03 (the trial scope stays until retention ends, so an interrupted payment loses nothing)
    public async Task T6_11_the_trial_picture_is_carried_by_reference_with_provenance_and_dates_and_nothing_raw()
    {
        var rig = new Rig();
        await SeedTrialAsync(rig);
        var service = rig.Service();
        var check = await service.ValidateAsync(
            Kit.Tenant,
            TrialId,
            Kit.ProfessionalType,
            "1.0.0",
            default
        );

        var report = await service.LinkAndCarryOverAsync(
            Kit.Tenant,
            HireRelationship,
            check,
            default
        );

        Assert.Equal(new CarryOverReport(3, 2, 1, 1), report);
        var carried = (
            await rig.Facts.ListAsync(Kit.Tenant, HireRelationship, Kit.T0, default)
        ).ToDictionary(fact => fact.Key);
        Assert.Equal(
            ["ask.said_once.reviews", "business.name", "reviews.summary"],
            carried.Keys.Order()
        );
        var source = (
            await rig.Facts.ListAsync(Kit.Tenant, TrialRelationship, Kit.T0, default)
        ).ToDictionary(fact => fact.Key);
        foreach (var (key, fact) in carried)
        {
            Assert.Equal(source[key].Provenance, fact.Provenance);
            Assert.Equal(source[key].EvidenceRef, fact.EvidenceRef);
            Assert.Equal(source[key].ObservedAt, fact.ObservedAt);
            Assert.Equal(source[key].Value.GetRawText(), fact.Value.GetRawText());
            Assert.False(fact.GoogleDerived);
        }
        Assert.DoesNotContain("site.summary", carried.Keys); // observed too long ago: re-read, not copied
        Assert.DoesNotContain("google.profile", carried.Keys); // a Google-derived fact keeps its own 30-day rule
        Assert.Equal(5, source.Count); // the trial scope stays until retention ends
        Assert.Contains(
            rig.Carry.Items,
            item => item.Kind == CarryOverKinds.Preview && item.Ref == "out_p1"
        );
        Assert.Contains(
            rig.Carry.Items,
            item => item.Kind == CarryOverKinds.Lesson && item.Ref == "ls_1234abcd"
        );
    }

    [Fact]
    // covers M03-A10-03: a retry after an interrupted hire re-carries the same profile once
    public async Task T6_11_the_carry_over_is_idempotent_so_a_retry_copies_nothing_twice()
    {
        var rig = new Rig();
        await SeedTrialAsync(rig);
        var service = rig.Service();
        var check = await service.ValidateAsync(
            Kit.Tenant,
            TrialId,
            Kit.ProfessionalType,
            "1.0.0",
            default
        );

        await service.LinkAndCarryOverAsync(Kit.Tenant, HireRelationship, check, default);
        var itemsAfterFirst = rig.Carry.Items.Count;
        var again = await service.LinkAndCarryOverAsync(
            Kit.Tenant,
            HireRelationship,
            check,
            default
        );

        Assert.Equal(new CarryOverReport(0, 0, 0, 1), again);
        Assert.Equal(itemsAfterFirst, rig.Carry.Items.Count);
        Assert.Equal(
            3,
            (await rig.Facts.ListAsync(Kit.Tenant, HireRelationship, Kit.T0, default)).Count
        );
        Assert.Single(rig.Links.Items);
        Assert.Equal(1, rig.Funnel.Items.Count(item => item.Name == "hire_intent_created"));
        Assert.Equal(1, rig.Funnel.Items.Count(item => item.Name == "carry_over_done"));
    }

    [Fact]
    // covers P02-A02-04, D03-05, J03-04, M03-A06-02
    public async Task T6_11_an_answered_ask_is_in_the_hire_scope_so_it_is_not_asked_again()
    {
        var rig = new Rig();
        await SeedTrialAsync(rig);
        var service = rig.Service();

        await service.LinkAndCarryOverAsync(
            Kit.Tenant,
            HireRelationship,
            await service.ValidateAsync(
                Kit.Tenant,
                TrialId,
                Kit.ProfessionalType,
                "1.0.0",
                default
            ),
            default
        );

        var hire = await rig.Facts.ListAsync(Kit.Tenant, HireRelationship, Kit.T0, default);
        var ask = Assert.Single(
            hire,
            fact => fact.Key.StartsWith("ask.said_once.", StringComparison.Ordinal)
        );
        Assert.Equal("SAID", ask.Provenance);
    }

    [Fact]
    public async Task T6_12_a_return_within_retention_is_a_normal_hire_linked_to_the_retained_trial()
    {
        var rig = new Rig();
        await SeedTrialAsync(rig);
        rig.Billing.Status = Kit.Status(TrialId, "EXPIRED", Kit.T0.AddDays(-10), 0);
        var service = rig.Service();
        var check = await service.ValidateAsync(
            Kit.Tenant,
            TrialId,
            Kit.ProfessionalType,
            "1.0.0",
            default
        );

        await service.LinkAndCarryOverAsync(Kit.Tenant, HireRelationship, check, default);

        var link = Assert.Single(rig.Links.Items);
        Assert.Equal(TrialHireLinkKinds.Return, link.LinkKind);
        Assert.Equal(TrialId, link.TrialId);
        Assert.Equal(1, rig.Funnel.Items.Count(item => item.Name == "trial_returned"));
        Assert.True(await service.IsTrialHireAsync(Kit.Tenant, HireRelationship, default));
        Assert.False(await service.IsTrialHireAsync(Kit.Tenant, Guid.NewGuid(), default));
    }

    [Fact]
    public async Task T6_11_an_active_trial_converting_links_as_a_conversion_and_a_refused_check_cannot_be_linked()
    {
        var rig = new Rig();
        var service = rig.Service();
        var ok = await service.ValidateAsync(
            Kit.Tenant,
            TrialId,
            Kit.ProfessionalType,
            "1.0.0",
            default
        );
        await service.LinkAndCarryOverAsync(Kit.Tenant, HireRelationship, ok, default);

        Assert.Equal(TrialHireLinkKinds.Conversion, Assert.Single(rig.Links.Items).LinkKind);
        await Assert.ThrowsAsync<ArgumentException>(() =>
            service.LinkAndCarryOverAsync(
                Kit.Tenant,
                Guid.NewGuid(),
                new FromTrialCheck(false, FromTrialCodes.NotFound, null, null),
                default
            )
        );
    }

    // ----- T6-10 goal confirmed only after payment -----

    private static readonly Guid GoalId = Guid.Parse("a1a1a1a1-0000-4000-8000-0000000000a1");

    private static HirePlanGoal ProposedGoal(string goal = "Get 20 more patients a month") =>
        new(GoalId, goal, null, "new patient bookings", "PROPOSED", "goal-123", false);

    private sealed class GoalRig
    {
        public FakeGoalPort Port { get; } = new();
        public MemoryHireLinks Links { get; } = new();
        public MemoryFunnel Funnel { get; } = new();

        public GoalRig(bool trialHire = true)
        {
            Port.Goals.Add(ProposedGoal());
            if (trialHire)
                Links.Items.Add(
                    new TrialHireLink(
                        Kit.Tenant,
                        HireRelationship,
                        TrialId,
                        TrialRelationship,
                        TrialHireLinkKinds.Conversion,
                        Kit.T0
                    )
                );
        }

        public HireGoalConfirmationService Service() =>
            new(
                Port,
                Links,
                new TrialFunnelService(
                    Funnel,
                    Kit.Config((TrialEndHireSwitches.FunnelKey, "true")),
                    new TestClock(Kit.T0)
                )
            );

        public Task<GoalConfirmationResult> Confirm(string? digest, string? phrase) =>
            Service()
                .ConfirmAsync(
                    Kit.Tenant,
                    HireRelationship,
                    Guid.NewGuid(),
                    digest,
                    phrase,
                    default
                );
    }

    [Fact]
    public void T6_10_a_trial_originated_hire_setup_keeps_the_goal_proposed_and_every_other_hire_is_as_delivered()
    {
        Assert.Equal(
            ("INFERRED_PENDING_CONFIRMATION", "PROPOSED"),
            HirePlanDigest.SetupGoalMarks(true)
        );
        Assert.Equal(("CUSTOMER_CONFIRMED", "ACCEPTED"), HirePlanDigest.SetupGoalMarks(false));
    }

    [Fact]
    public async Task T6_10_a_casual_ok_or_a_missing_phrase_does_not_confirm_the_goal()
    {
        var rig = new GoalRig();
        var digest = HirePlanDigest.Of(ProposedGoal());

        foreach (var phrase in new string?[] { "ok", "yes", "OK", "confirm", null, "" })
        {
            var result = await rig.Confirm(digest, phrase);
            Assert.Equal(GoalConfirmationOutcomes.ConfirmationInvalid, result.Outcome);
            Assert.False(result.Confirmed);
        }
        Assert.Empty(rig.Port.Verified);
    }

    [Fact]
    // covers P02-A06-02
    public async Task T6_10_the_confirmation_must_name_the_plan_by_its_digest_and_a_changed_plan_changes_the_digest()
    {
        var rig = new GoalRig();

        Assert.Equal(
            GoalConfirmationOutcomes.DigestMismatch,
            (await rig.Confirm("sha256:not-the-plan", HirePlanDigest.ConfirmationPhrase)).Outcome
        );
        Assert.Equal(
            GoalConfirmationOutcomes.DigestMismatch,
            (await rig.Confirm(null, HirePlanDigest.ConfirmationPhrase)).Outcome
        );
        Assert.NotEqual(
            HirePlanDigest.Of(ProposedGoal()),
            HirePlanDigest.Of(ProposedGoal("Get 40 more patients a month"))
        );
        Assert.StartsWith("sha256:", HirePlanDigest.Of(ProposedGoal()), StringComparison.Ordinal);
        Assert.Empty(rig.Port.Verified);
    }

    [Fact]
    public async Task T6_10_the_goal_is_confirmed_only_after_payment_when_the_relationship_is_active()
    {
        var rig = new GoalRig();
        var digest = HirePlanDigest.Of(ProposedGoal());

        rig.Port.State = "ActivationPending";
        var early = await rig.Confirm(digest, HirePlanDigest.ConfirmationPhrase);
        Assert.Equal(GoalConfirmationOutcomes.PaymentNotConfirmedYet, early.Outcome);
        Assert.Empty(rig.Port.Verified);

        rig.Port.State = "Active";
        var done = await rig.Confirm(digest, HirePlanDigest.ConfirmationPhrase);
        Assert.Equal(GoalConfirmationOutcomes.Confirmed, done.Outcome);
        Assert.True(done.Confirmed);
        var verified = Assert.Single(rig.Port.Verified);
        Assert.Equal("relationship-7", verified.WorkspaceVersion);
        Assert.Equal(GoalId, verified.GoalId);
        Assert.Equal(1, rig.Funnel.Items.Count(item => item.Name == "goal_confirmed"));
    }

    [Fact]
    public async Task T6_10_a_replayed_confirmation_confirms_once_and_says_so()
    {
        var rig = new GoalRig();
        var digest = HirePlanDigest.Of(ProposedGoal());

        await rig.Confirm(digest, HirePlanDigest.ConfirmationPhrase);
        var again = await rig.Confirm(digest, HirePlanDigest.ConfirmationPhrase);

        Assert.Equal(GoalConfirmationOutcomes.AlreadyConfirmed, again.Outcome);
        Assert.True(again.Confirmed);
        Assert.Single(rig.Port.Verified);
        Assert.Equal(
            HirePlanDigest.KeyOf(HireRelationship, digest),
            HirePlanDigest.KeyOf(HireRelationship, digest)
        );
        Assert.NotEqual(
            HirePlanDigest.KeyOf(HireRelationship, digest),
            HirePlanDigest.KeyOf(Guid.NewGuid(), digest)
        );
    }

    [Fact]
    public async Task T6_10_a_hire_that_did_not_come_from_a_trial_is_left_to_the_delivered_confirmation()
    {
        var rig = new GoalRig(trialHire: false);

        var result = await rig.Confirm(
            HirePlanDigest.Of(ProposedGoal()),
            HirePlanDigest.ConfirmationPhrase
        );
        var plan = await rig.Service().PlanAsync(Kit.Tenant, HireRelationship, default);

        Assert.Equal(GoalConfirmationOutcomes.NotATrialHire, result.Outcome);
        Assert.False(plan.TrialHire);
        Assert.False(plan.ReadyToConfirm);
        Assert.Null(plan.Goal);
        Assert.Empty(rig.Port.Verified);
    }

    [Fact]
    // covers M03-A12-01, M03-A12-02, P02-A06-05, J04-04: payment alone records no approval; only the explicit confirmation does
    public async Task T6_10_the_plan_is_ready_to_approve_only_when_active_and_not_yet_confirmed()
    {
        var rig = new GoalRig();

        rig.Port.State = "ActivationPending";
        var waiting = await rig.Service().PlanAsync(Kit.Tenant, HireRelationship, default);
        Assert.False(waiting.ReadyToConfirm);
        Assert.Contains(
            "as soon as your payment is confirmed",
            waiting.PlainMessage,
            StringComparison.Ordinal
        );

        rig.Port.State = "Active";
        var ready = await rig.Service().PlanAsync(Kit.Tenant, HireRelationship, default);
        Assert.True(ready.ReadyToConfirm);
        Assert.False(ready.Confirmed);
        Assert.Equal(HirePlanDigest.Of(ProposedGoal()), ready.PlanDigest);
        Assert.Empty(TrialPressurePatterns.Scan(ready.PlainMessage));
        Assert.Empty(rig.Port.Verified);
        Assert.DoesNotContain(rig.Funnel.Items, item => item.Name == "goal_confirmed");

        await rig.Confirm(ready.PlanDigest, HirePlanDigest.ConfirmationPhrase);
        var confirmed = await rig.Service().PlanAsync(Kit.Tenant, HireRelationship, default);
        Assert.True(confirmed.Confirmed);
        Assert.False(confirmed.ReadyToConfirm);
    }

    // ----- T6-04 the hire start the owner reads is the provider's confirmation time -----

    private sealed class FakePayments(string? reference) : IHirePaymentReferenceLookup
    {
        public Task<string?> ForRelationshipAsync(
            Guid tenantId,
            Guid hireRelationshipId,
            CancellationToken ct
        ) => Task.FromResult(reference);
    }

    [Fact]
    public async Task T6_04_the_hire_start_is_billings_provider_time_and_a_later_clock_does_not_move_it()
    {
        var billing = new FakeBilling
        {
            Start = new HireStartRecord(
                new DateTimeOffset(2026, 12, 30, 18, 21, 7, TimeSpan.Zero),
                "2026-12-30",
                "PROVIDER",
                TrialId,
                JsonSerializer.SerializeToElement(new { applies = true })
            ),
        };

        var view = await new HireStartService(new FakePayments("pay_1"), billing).GetAsync(
            Kit.Tenant,
            HireRelationship,
            default
        );

        Assert.True(view.Available);
        Assert.Equal(
            new DateTimeOffset(2026, 12, 30, 18, 21, 7, TimeSpan.Zero),
            view.HireStartedAt
        );
        Assert.Equal("PROVIDER", view.Source);
        Assert.True(view.FromTrial);
        Assert.Null(view.PlainMessage);
    }

    [Fact]
    public async Task T6_04_a_start_billing_could_only_stamp_with_its_own_clock_says_so_plainly()
    {
        var billing = new FakeBilling
        {
            Start = new HireStartRecord(Kit.T0, "2026-12-18", "SERVER_FALLBACK", null, null),
        };

        var view = await new HireStartService(new FakePayments("pay_2"), billing).GetAsync(
            Kit.Tenant,
            HireRelationship,
            default
        );

        Assert.Equal("SERVER_FALLBACK", view.Source);
        Assert.False(view.FromTrial);
        Assert.NotNull(view.PlainMessage);
        Assert.Contains(
            "could not read the exact time",
            view.PlainMessage,
            StringComparison.Ordinal
        );
    }

    [Fact]
    public async Task T6_04_no_payment_or_no_record_means_no_date_is_shown()
    {
        var withoutPayment = await new HireStartService(
            new FakePayments(null),
            new FakeBilling()
        ).GetAsync(Kit.Tenant, HireRelationship, default);
        var withoutRecord = await new HireStartService(
            new FakePayments("pay_3"),
            new FakeBilling()
        ).GetAsync(Kit.Tenant, HireRelationship, default);

        Assert.False(withoutPayment.Available);
        Assert.False(withoutRecord.Available);
        Assert.Null(withoutRecord.HireStartedAt);
    }
}

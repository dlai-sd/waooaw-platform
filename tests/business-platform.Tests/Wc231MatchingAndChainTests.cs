// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R007, WC231-R008, WC231-R010
// Constitutional basis: C-049, C-059, C-063, FD-22
// Synthetic data only. Runs on the in-memory ledger store, which keeps the same rules as the Postgres store.

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Ledger;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

public sealed class Wc231MatchingAndChainTests
{
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;
    private static readonly DateTimeOffset T0 = new(2026, 12, 1, 9, 0, 0, TimeSpan.Zero);
    private static readonly LedgerScope Scope = new(Tenant, Relationship);
    private static readonly DateTimeOffset W0 = T0.AddDays(1);
    private static readonly DateTimeOffset W1 = T0.AddDays(8);
    private const string Metric = "weekly_enquiries";

    private readonly Wc213FixedClock _clock = new(T0);
    private readonly InMemoryLedgerStore _store = new();

    private ImprovementLedgerService Ledger(IGovernedComparisonSource? comparisons = null) =>
        new(
            _store,
            new OperationGoalBaselineSource(new InMemoryAgentOperationStore()),
            new Wc213RecordingDenials(),
            _clock,
            new LedgerOptions(StrictMatching: true),
            comparisons
        );

    private static MatchIdentity Identity(
        int revision = 1,
        string population = "all customers",
        string work = "wk_1",
        DateTimeOffset? start = null,
        DateTimeOffset? end = null
    ) => new("goal_a", revision, population, work, start ?? W0, end ?? W1);

    private static PredictionInput Prediction(MatchIdentity? identity, string unit = "enquiries") =>
        new(
            "marketing.plan",
            "1.0.0",
            "ledger.prediction",
            "inv_1",
            Metric,
            10m,
            20m,
            unit,
            "low",
            28,
            ["last month"],
            identity
        );

    private static ResultInput Result(
        string eventId,
        decimal value,
        MatchIdentity? identity,
        string unit = "enquiries",
        long sequence = 1
    ) =>
        new(
            eventId,
            sequence,
            Metric,
            value,
            unit,
            W1,
            "platform.observation",
            "wk_1",
            "ev_" + eventId,
            ResultDerivations.Independent,
            identity
        );

    [Fact]
    public async Task A_result_pairs_only_on_equal_goal_revision_population_metric_unit_work_and_window()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);

        foreach (
            var (name, identity, unit) in new (string, MatchIdentity, string)[]
            {
                ("revision", Identity(revision: 2), "enquiries"),
                ("population", Identity(population: "new customers"), "enquiries"),
                ("work", Identity(work: "wk_2"), "enquiries"),
                ("window", Identity(end: W1.AddDays(1)), "enquiries"),
                ("unit", Identity(), "visits"),
            }
        )
        {
            var outcome = await ledger.RecordResultAsync(
                Scope,
                Result("miss_" + name, 15m, identity, unit),
                default
            );
            Assert.True(outcome.PredictionMissing, name);
            Assert.Null(outcome.Reconciliation);
        }

        var paired = await ledger.RecordResultAsync(
            Scope,
            Result("match", 15m, Identity()),
            default
        );
        Assert.False(paired.PredictionMissing);
        Assert.True(paired.Reconciliation!.InRange);
    }

    private static readonly ComparisonApprover Owner = new(
        Tenant,
        Relationship,
        "owner_1",
        "owner"
    );

    [Fact]
    public async Task A_measured_value_the_platform_publishes_keeps_its_window_and_population_through_to_the_served_reconciliation()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        var published = await new ResultEventPublisher(ledger).PublishAsync(
            Scope,
            new PlatformResultEvent(
                "ev_measured",
                1,
                ResultEventKinds.Measured,
                W1,
                "platform.observation",
                "wk_1",
                "ev_measured_evidence",
                Metric: Metric,
                Value: 15m,
                Unit: "enquiries",
                Identity: Identity()
            ),
            default
        );
        Assert.False(published.PredictionMissing);
        var served = (await ledger.ContextAsync(Scope, Relationship, "marketing.plan", default)).Reconciliations.Single();
        Assert.Equal("all customers", served.Population);
        Assert.Equal(W0, served.WindowStart);
        Assert.Equal(W1, served.WindowEnd);
    }

    [Fact]
    public async Task The_served_reconciliation_carries_the_population_and_window_of_its_result_and_omits_them_for_a_legacy_result()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        await ledger.RecordResultAsync(Scope, Result("windowed", 15m, Identity()), default);
        var served = (
            await ledger.ContextAsync(Scope, Relationship, "marketing.plan", default)
        ).Reconciliations.Single();
        Assert.Equal("all customers", served.Population);
        Assert.Equal(W0, served.WindowStart);
        Assert.Equal(W1, served.WindowEnd);
        Assert.Equal(W1, served.MeasuredAt);
        Assert.Contains(
            "windowStart",
            System.Text.Json.JsonSerializer.Serialize(
                served,
                System.Text.Json.JsonSerializerOptions.Web
            )
        );
        var contract = System
            .Text.Json.JsonDocument.Parse(
                File.ReadAllText(
                    RepositoryPaths.Resolve(
                        "tests/fixtures/wc229/ledger-served-reconciliation.json"
                    )
                )
            )
            .RootElement;
        var promised = contract
            .GetProperty("members")
            .EnumerateArray()
            .Select(member => member.GetString()!)
            .Order()
            .ToArray();
        var actual = System
            .Text.Json.JsonDocument.Parse(
                System.Text.Json.JsonSerializer.Serialize(
                    served,
                    System.Text.Json.JsonSerializerOptions.Web
                )
            )
            .RootElement.EnumerateObject()
            .Select(member => member.Name)
            .Order()
            .ToArray();
        Assert.Equal(promised, actual);

        var store = new InMemoryLedgerStore();
        var plain = new ImprovementLedgerService(
            store,
            new OperationGoalBaselineSource(new InMemoryAgentOperationStore()),
            new Wc213RecordingDenials(),
            _clock,
            new LedgerOptions(StrictMatching: false)
        );
        await plain.RecordPredictionAsync(Scope, Prediction(null), "k1", default);
        await plain.RecordResultAsync(Scope, Result("legacy", 15m, null), default);
        var bare = (
            await plain.ContextAsync(Scope, Relationship, "marketing.plan", default)
        ).Reconciliations.Single();
        Assert.Null(bare.WindowStart);
        Assert.DoesNotContain(
            "windowStart",
            System.Text.Json.JsonSerializer.Serialize(
                bare,
                System.Text.Json.JsonSerializerOptions.Web
            )
        );
    }

    [Fact]
    public async Task A_difference_of_revision_is_bridged_only_by_a_persisted_governed_comparison_record()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity(revision: 1)), "k1", default);
        Assert.True(
            (
                await ledger.RecordResultAsync(
                    Scope,
                    Result("rev2_a", 15m, Identity(revision: 2)),
                    default
                )
            ).PredictionMissing
        );

        var comparison = await ledger.RecordGovernedComparisonAsync(
            Scope,
            Relationship,
            "goal_a",
            1,
            2,
            "target reworded, same meaning",
            Owner,
            default
        );
        Assert.Equal("owner:owner_1", comparison.GovernedBy);
        Assert.Single(await _store.GovernedComparisonsAsync(Scope, default));
        await ledger.RecordGovernedComparisonAsync(
            Scope,
            Relationship,
            "goal_a",
            1,
            2,
            "target reworded, same meaning",
            Owner,
            default
        ); // replay
        Assert.Single(await _store.GovernedComparisonsAsync(Scope, default));

        var bridged = await ledger.RecordResultAsync(
            Scope,
            Result("rev2_b", 15m, Identity(revision: 2)),
            default
        );
        Assert.False(bridged.PredictionMissing);
    }

    [Fact]
    public async Task A_governed_comparison_needs_the_owner_of_this_relationship_and_revisions_that_exist_on_the_goal()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity(revision: 1)), "k1", default);
        await ledger.RecordResultAsync(Scope, Result("rev2", 15m, Identity(revision: 2)), default);

        foreach (
            var approver in new[]
            {
                new ComparisonApprover(Tenant, Relationship, "delegate_1", "delegate"),
                new ComparisonApprover(Tenant, Relationship, "agent_1", "agent"),
                new ComparisonApprover(Tenant, Guid.NewGuid(), "owner_1", "owner"),
                new ComparisonApprover(Guid.NewGuid(), Relationship, "owner_1", "owner"),
            }
        )
            await Assert.ThrowsAsync<LedgerException>(() =>
                ledger.RecordGovernedComparisonAsync(
                    Scope,
                    Relationship,
                    "goal_a",
                    1,
                    2,
                    "same meaning",
                    approver,
                    default
                )
            );

        // revision 3 has no result on this goal, and goal_b has no records at all
        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.RecordGovernedComparisonAsync(
                Scope,
                Relationship,
                "goal_a",
                1,
                3,
                "same meaning",
                Owner,
                default
            )
        );
        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.RecordGovernedComparisonAsync(
                Scope,
                Relationship,
                "goal_b",
                1,
                2,
                "same meaning",
                Owner,
                default
            )
        );
        Assert.Empty(await _store.GovernedComparisonsAsync(Scope, default));
    }

    [Fact]
    public async Task Prediction_selection_is_deterministic_when_two_predictions_tie()
    {
        var ledger = Ledger();
        var first = await ledger.RecordPredictionAsync(
            Scope,
            Prediction(Identity()),
            "tie_a",
            default
        );
        var second = await ledger.RecordPredictionAsync(
            Scope,
            Prediction(Identity()),
            "tie_b",
            default
        );
        var outcome = await ledger.RecordResultAsync(
            Scope,
            Result("tie", 15m, Identity()),
            default
        );
        var lowest =
            string.CompareOrdinal(first.PredictionId, second.PredictionId) < 0 ? first : second;
        Assert.Equal(lowest.PredictionId, outcome.Reconciliation!.PredictionId);
    }

    [Fact]
    public async Task A_governed_successor_keeps_the_original_forbids_a_fork_and_replaces_the_figure_that_is_counted()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        var original = (
            await ledger.RecordResultAsync(Scope, Result("first", 25m, Identity()), default)
        ).Reconciliation!;
        Assert.False(original.InRange);
        var correctedResult = await ledger.RecordResultAsync(
            Scope,
            Result("second", 15m, Identity()),
            default
        );
        Assert.True(correctedResult.PredictionMissing); // the prediction is already answered; the corrected figure is stored, not paired

        var successor = await ledger.SupersedeReconciliationAsync(
            Scope,
            Relationship,
            original.ReconciliationId,
            correctedResult.ResultId!,
            "measurement window was wrong",
            Owner,
            default
        );
        Assert.True(successor.InRange);
        Assert.Equal(original.PredictionId, successor.PredictionId);

        var all = await _store.ReconciliationsAsync(Scope, default);
        Assert.Contains(
            all,
            row => row.ReconciliationId == original.ReconciliationId && !row.InRange
        ); // the original is unchanged
        var again = await ledger.SupersedeReconciliationAsync(
            Scope,
            Relationship,
            original.ReconciliationId,
            correctedResult.ResultId!,
            "measurement window was wrong",
            Owner,
            default
        );
        Assert.Equal(successor.ReconciliationId, again.ReconciliationId); // replay adds nothing
        Assert.Single(await _store.ChainLinksAsync(Scope, default));

        var third = await ledger.RecordResultAsync(
            Scope,
            Result("third", 12m, Identity()),
            default
        );
        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.SupersedeReconciliationAsync(
                Scope,
                Relationship,
                original.ReconciliationId,
                third.ResultId!,
                "another correction",
                Owner,
                default
            )
        );
        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.SupersedeReconciliationAsync(
                Scope,
                Relationship,
                original.ReconciliationId,
                third.ResultId!,
                "another correction",
                new ComparisonApprover(Tenant, Relationship, "agent_1", "agent"),
                default
            )
        );
    }

    [Fact]
    public async Task A_corrected_result_for_another_population_cannot_supersede_a_reconciliation()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        var original = (
            await ledger.RecordResultAsync(Scope, Result("first", 25m, Identity()), default)
        ).Reconciliation!;
        var other = await ledger.RecordResultAsync(
            Scope,
            Result("second", 15m, Identity(population: "new customers")),
            default
        );
        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.SupersedeReconciliationAsync(
                Scope,
                Relationship,
                original.ReconciliationId,
                other.ResultId!,
                "x",
                Owner,
                default
            )
        );
    }

    [Fact]
    public async Task The_independent_lessons_are_served_with_the_identity_they_were_learned_under_and_a_lesson_without_one_has_none()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        var recorded = await ledger.RecordResultAsync(Scope, Result("ind", 15m, Identity()), default);
        var reconciliation = recorded.Reconciliation!.ReconciliationId;
        var learned = new MatchIdentity("goal_a", 1, "all customers", null, null, null, Metric, "enquiries");
        await ledger.RecordLessonAsync(Scope, new LessonInput("marketing.plan", "Reels on weekdays worked", null, null, reconciliation, learned), "l1", default);
        await ledger.RecordLessonAsync(Scope, new LessonInput("marketing.plan", "An older note with no identity", null, null, reconciliation), "l2", default);

        var served = await ledger.IndependentLessonsWithIdentityAsync(Scope, Relationship, 10, default);

        Assert.Equal(2, served.Count);
        Assert.Equal("goal_a", served.Single(pair => pair.Lesson.Text.StartsWith("Reels", StringComparison.Ordinal)).Identity!.GoalId);
        Assert.Null(served.Single(pair => pair.Lesson.Text.StartsWith("An older", StringComparison.Ordinal)).Identity);
    }

    [Fact]
    public async Task A_lesson_applies_only_to_the_goal_revision_population_metric_and_unit_it_was_learned_on()
    {
        var ledger = Ledger();
        var learned = new MatchIdentity(
            "goal_a",
            1,
            "all customers",
            null,
            null,
            null,
            Metric,
            "enquiries"
        );
        await ledger.RecordLessonAsync(
            Scope,
            new LessonInput(
                "marketing.plan",
                "Reels on weekdays worked",
                null,
                null,
                null,
                learned
            ),
            "l1",
            default
        );
        await ledger.RecordLessonAsync(
            Scope,
            new LessonInput("marketing.plan", "An older note with no identity", null, null, null),
            "l2",
            default
        );

        Assert.Single(
            await ledger.ApplicableLessonsAsync(
                Scope,
                Relationship,
                "marketing.plan",
                learned,
                10,
                default
            )
        );
        Assert.Empty(
            await ledger.ApplicableLessonsAsync(
                Scope,
                Relationship,
                "marketing.plan",
                learned with
                {
                    GoalRevision = 2,
                },
                10,
                default
            )
        );
        Assert.Empty(
            await ledger.ApplicableLessonsAsync(
                Scope,
                Relationship,
                "marketing.plan",
                learned with
                {
                    Population = "new customers",
                },
                10,
                default
            )
        );
        Assert.Empty(
            await ledger.ApplicableLessonsAsync(
                Scope,
                Relationship,
                "marketing.plan",
                learned with
                {
                    Unit = "visits",
                },
                10,
                default
            )
        );
    }

    [Fact]
    public async Task A_corrected_figure_that_was_shown_is_owed_once_with_its_reason_and_a_figure_never_shown_is_not()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        var original = (
            await ledger.RecordResultAsync(Scope, Result("first", 25m, Identity()), default)
        ).Reconciliation!;
        var corrected = await ledger.RecordResultAsync(
            Scope,
            Result("second", 15m, Identity()),
            default
        );
        await ledger.SupersedeReconciliationAsync(
            Scope,
            Relationship,
            original.ReconciliationId,
            corrected.ResultId!,
            "the measurement window was wrong",
            Owner,
            default
        );

        Assert.Empty(await ledger.PendingCorrectionsAsync(Scope, Relationship, default)); // never shown: nothing owed
        Assert.Equal(
            0,
            await ledger.RecordFiguresShownAsync(Scope, Relationship, ["rc_notaknownid"], default)
        ); // unknown id is not recorded
        Assert.Equal(
            1,
            await ledger.RecordFiguresShownAsync(
                Scope,
                Relationship,
                [original.ReconciliationId],
                default
            )
        );

        var due = Assert.Single(await ledger.PendingCorrectionsAsync(Scope, Relationship, default));
        Assert.Equal(
            (25m, 15m, "the measurement window was wrong"),
            (due.Was, due.Now, due.Reason)
        );
        Assert.Single(await _store.CorrectionObligationsAsync(Scope, default)); // recorded as an obligation before any attempt

        var (text, language) = CorrectionNotice.Compose(due, "hi-IN");
        Assert.Equal("hi-IN", language);
        Assert.True(text.Length <= CorrectionNotice.MaximumLength);
        Assert.Contains("25", text);
        Assert.Contains("15", text);
        var (english, _) = CorrectionNotice.Compose(
            due with
            {
                Reason = new string('x', 400),
            },
            null
        );
        Assert.True(english.Length <= CorrectionNotice.MaximumLength);
        Assert.Contains("was 25", english);
        Assert.Contains("now 15", english);
        Assert.Contains(
            "a correction you approved",
            CorrectionNotice.Compose(due with { Reason = "see www.example.com" }, null).Text
        );

        var clock = new MutableClock(T0);
        var silent = new CorrectionDisclosureService(ledger, _store, clock, null);
        Assert.Equal(0, await silent.DeliverPendingAsync(Scope, Relationship, default));
        Assert.Single(await ledger.PendingCorrectionsAsync(Scope, Relationship, default)); // no sink: still owed, not marked told
        Assert.Empty(await _store.CorrectionAttemptsAsync(Scope, default));

        // a failing sink: the obligation survives, the attempt is logged, no retry before the wait, a retry after it
        var sink = new ScriptedSink(
            CorrectionDelivery.Failed("ALERT_DECLARE_FAILED"),
            CorrectionDelivery.Declined("NOTICE_NOT_STORED"),
            CorrectionDelivery.Done("alert_1")
        );
        var service = new CorrectionDisclosureService(ledger, _store, clock, sink);
        Assert.Equal(0, await service.DeliverPendingAsync(Scope, Relationship, default));
        Assert.Equal(0, await service.DeliverPendingAsync(Scope, Relationship, default)); // inside the wait: not retried
        Assert.Equal(1, sink.Calls);
        Assert.Single(await ledger.PendingCorrectionsAsync(Scope, Relationship, default));

        clock.Advance(TimeSpan.FromMinutes(2));
        Assert.Equal(0, await service.DeliverPendingAsync(Scope, Relationship, default)); // refused: still pending, longer wait
        Assert.Equal(2, sink.Calls);
        clock.Advance(TimeSpan.FromMinutes(1));
        Assert.Equal(0, await service.DeliverPendingAsync(Scope, Relationship, default)); // the wait after two attempts is two minutes
        Assert.Equal(2, sink.Calls);

        // a restart: a new service instance over the same records carries on and delivers only when the sink says the notice exists
        clock.Advance(TimeSpan.FromMinutes(2));
        var restarted = new CorrectionDisclosureService(ledger, _store, clock, sink);
        Assert.Equal(1, await restarted.DeliverPendingAsync(Scope, Relationship, default));
        Assert.Equal(3, sink.Calls);
        clock.Advance(TimeSpan.FromHours(7));
        Assert.Equal(0, await restarted.DeliverPendingAsync(Scope, Relationship, default)); // once: nothing more is sent
        Assert.Equal(3, sink.Calls);
        Assert.Empty(await ledger.PendingCorrectionsAsync(Scope, Relationship, default));
        var attempts = await _store.CorrectionAttemptsAsync(Scope, default);
        Assert.Equal(
            new[]
            {
                CorrectionOutcomes.Failed,
                CorrectionOutcomes.Refused,
                CorrectionOutcomes.Delivered,
            },
            attempts.Select(a => a.Outcome)
        );
        // the database rule behind it: a second DELIVERED for the same logical notice is refused
        Assert.False(
            await _store.AddCorrectionAttemptAsync(
                Scope,
                new CorrectionAttempt(
                    due.SuccessorReconciliationId,
                    CorrectionOutcomes.Delivered,
                    null,
                    "x",
                    T0
                ),
                default
            )
        );
    }

    [Fact]
    public async Task A_sink_that_throws_is_a_failed_attempt_and_the_worker_pass_finds_what_is_still_owed_across_relationships()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        var original = (
            await ledger.RecordResultAsync(Scope, Result("first", 25m, Identity()), default)
        ).Reconciliation!;
        var corrected = await ledger.RecordResultAsync(
            Scope,
            Result("second", 15m, Identity()),
            default
        );
        await ledger.SupersedeReconciliationAsync(
            Scope,
            Relationship,
            original.ReconciliationId,
            corrected.ResultId!,
            "the measurement window was wrong",
            Owner,
            default
        );
        await ledger.RecordFiguresShownAsync(
            Scope,
            Relationship,
            [original.ReconciliationId],
            default
        );
        await ledger.PendingCorrectionsAsync(Scope, Relationship, default); // records the obligation

        var clock = new MutableClock(T0);
        var throwing = new CorrectionDisclosureService(ledger, _store, clock, new ThrowingSink());
        Assert.Equal(0, await throwing.RunPassAsync(_store, 10, default));
        var attempt = Assert.Single(await _store.CorrectionAttemptsAsync(Scope, default));
        Assert.Equal(
            (CorrectionOutcomes.Failed, "SINK_EXCEPTION"),
            (attempt.Outcome, attempt.ErrorCode)
        );
        Assert.Single(await _store.PendingAsync(10, TimeSpan.Zero, clock.GetUtcNow(), default)); // still owed

        clock.Advance(TimeSpan.FromMinutes(5));
        var sink = new ScriptedSink(CorrectionDelivery.Done("alert_9"));
        Assert.Equal(
            1,
            await new CorrectionDisclosureService(ledger, _store, clock, sink).RunPassAsync(
                _store,
                10,
                default
            )
        );
        Assert.Empty(await _store.PendingAsync(10, TimeSpan.Zero, clock.GetUtcNow(), default));
    }

    [Fact]
    public async Task The_shown_figures_are_recorded_from_the_stored_turn_record_and_a_failure_fails_the_request_so_the_runtime_retries_it()
    {
        var ledger = Ledger();
        await ledger.RecordPredictionAsync(Scope, Prediction(Identity()), "k1", default);
        var original = (
            await ledger.RecordResultAsync(Scope, Result("first", 25m, Identity()), default)
        ).Reconciliation!;
        var lesson = await ledger.RecordLessonAsync(
            Scope,
            new LessonInput(
                "marketing.plan",
                "Reels on weekdays worked",
                null,
                null,
                original.ReconciliationId
            ),
            "l1",
            default
        );
        var corrected = await ledger.RecordResultAsync(
            Scope,
            Result("second", 15m, Identity()),
            default
        );

        var on = new Microsoft.Extensions.Configuration.ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [MemorySwitches.ImprovementLedger] = "true",
                    [Waooaw.BusinessPlatform.Services.Alerts.CorrectionDeliverySwitches.Enabled] =
                        "true",
                }
            )
            .Build();
        var recorder = new LedgerTurnCitationRecorder(ledger, _store, on);
        var record = System
            .Text.Json.JsonDocument.Parse(
                $"{{\"learnedFrom\":[\"{lesson.LessonId}\",\"correction:goal.target\",\"bogus\"]}}"
            )
            .RootElement;

        // the correction is made BEFORE the showing is recorded: recording the showing still creates the obligation
        await ledger.SupersedeReconciliationAsync(
            Scope,
            Relationship,
            original.ReconciliationId,
            corrected.ResultId!,
            "the measurement window was wrong",
            Owner,
            default
        );
        Assert.Empty(await _store.CorrectionObligationsAsync(Scope, default));
        await recorder.RecordAsync(Tenant, Relationship, record, default);
        await recorder.RecordAsync(Tenant, Relationship, record, default); // a retried or replayed record changes nothing
        Assert.Equal(
            new[] { original.ReconciliationId },
            (await _store.FiguresShownAsync(Scope, default)).ToArray()
        );
        Assert.Single(await _store.CorrectionObligationsAsync(Scope, default));

        Assert.Equal(
            new HashSet<string> { lesson.LessonId },
            LedgerTurnCitationRecorder.LessonIds(record).ToHashSet()
        );
        var off = new LedgerTurnCitationRecorder(
            ledger,
            new InMemoryLedgerStore(),
            new Microsoft.Extensions.Configuration.ConfigurationBuilder().Build()
        );
        await off.RecordAsync(Tenant, Relationship, record, default); // switched off: nothing is recorded and nothing can fail the turn record
    }

    [Fact]
    public void A_correction_cannot_be_muted_snoozed_or_silenced_by_a_standing_mute()
    {
        var category = Waooaw
            .BusinessPlatform
            .Services
            .Alerts
            .AlertPolicy
            .DeclaredSignals[Waooaw.BusinessPlatform.Services.Alerts.AlertSignals.FigureCorrected]
            .Category;
        Assert.True(
            Waooaw.BusinessPlatform.Services.Alerts.AlertPolicy.IsMaterialCategory(category)
        );
        Assert.True(Waooaw.BusinessPlatform.Services.Alerts.AlertPolicy.IsValidCategory(category));
        Assert.False(
            Waooaw.BusinessPlatform.Services.Alerts.AlertPolicy.IsMaterialCategory("WEEKLY_NOTE")
        );
        // the body is always composed in the owner's language, with the figures and the reason, whatever the owner's mutes
        var correction = new CorrectionDisclosure(
            "rc_2",
            "rc_1",
            "weekly_enquiries",
            "enquiries",
            25m,
            15m,
            "the measurement window was wrong"
        );
        var body = Waooaw.BusinessPlatform.Services.Alerts.AlertBodyComposer.Compose(
            new Waooaw.BusinessPlatform.Services.Alerts.AlertBodyInput(
                Waooaw.BusinessPlatform.Services.Alerts.AlertSignals.FigureCorrected,
                "mr-IN",
                Correction: correction
            )
        );
        Assert.Equal("mr-IN", body.Language);
        Assert.Contains("25", body.Text);
        Assert.Contains("15", body.Text);
    }

    private sealed class MutableClock(DateTimeOffset start) : TimeProvider
    {
        private DateTimeOffset _now = start;

        public override DateTimeOffset GetUtcNow() => _now;

        public void Advance(TimeSpan by) => _now += by;
    }

    private sealed class ScriptedSink(params CorrectionDelivery[] script) : ICorrectionNoticeSink
    {
        public int Calls { get; private set; }

        public Task<CorrectionDelivery> DeliverAsync(
            LedgerScope scope,
            CorrectionDisclosure correction,
            CancellationToken ct
        ) => Task.FromResult(script[Math.Min(Calls++, script.Length - 1)]);
    }

    private sealed class ThrowingSink : ICorrectionNoticeSink
    {
        public Task<CorrectionDelivery> DeliverAsync(
            LedgerScope scope,
            CorrectionDisclosure correction,
            CancellationToken ct
        ) => throw new InvalidOperationException("alert machinery down");
    }

    [Fact]
    public async Task A_result_stored_without_its_reconciliation_is_repaired_exactly_once_on_replay()
    {
        var ledger = Ledger();
        var prediction = await ledger.RecordPredictionAsync(
            Scope,
            Prediction(Identity()),
            "k1",
            default
        );
        var input = Result("repair", 15m, Identity());
        var stored = new ResultRecord(
            "rs_repair0001",
            input.EventId,
            input.Sequence,
            input.Metric,
            input.Value,
            input.Unit,
            input.MeasuredAt,
            input.Source,
            input.WorkItemId,
            input.EvidenceId,
            input.Derivation,
            false,
            T0
        );
        await _store.AddResultAsync(Scope, stored, default);
        await _store.AddIdentityAsync(Scope, "result", stored.ResultId, Identity(), default);

        var repaired = await ledger.RecordResultAsync(Scope, input, default);
        Assert.Equal(prediction.PredictionId, repaired.Reconciliation!.PredictionId);
        var replay = await ledger.RecordResultAsync(Scope, input, default);
        Assert.Null(replay.Reconciliation);
        Assert.Single(await _store.ReconciliationsAsync(Scope, default));
    }
}

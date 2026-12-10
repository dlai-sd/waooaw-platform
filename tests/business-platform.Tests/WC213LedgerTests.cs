// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R034, WC213-R037, WC213-R038, WC213-R039, WC213-R040, WC213-R041, WC213-R042, WC213-R043, WC213-R047
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

using System.Reflection;
using System.Text.Json;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

public sealed class WC213LedgerTests
{
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;
    private static readonly Guid OtherRelationship = Guid.Parse(
        "33333333-3333-3333-3333-333333333333"
    );
    private static readonly DateTimeOffset T0 = new(2026, 12, 1, 9, 0, 0, TimeSpan.Zero);
    private static readonly LedgerScope Scope = new(Tenant, Relationship);

    private readonly FixedClock _clock = new(T0);
    private readonly InMemoryLedgerStore _store = new();
    private readonly InMemoryAgentOperationStore _items = new();
    private readonly Wc213RecordingDenials _denials = new();
    private readonly ImprovementLedgerService _ledger;
    private readonly ResultEventPublisher _publisher;

    public WC213LedgerTests()
    {
        _ledger = new ImprovementLedgerService(
            _store,
            new OperationGoalBaselineSource(_items),
            _denials,
            _clock
        );
        _publisher = new ResultEventPublisher(_ledger);
    }

    private static JsonElement Prediction => Wc213Fixtures.Scenario(2, 5).GetProperty("rq");

    private static PredictionInput Range(
        decimal? low,
        decimal? high,
        string confidence = "low",
        int horizon = 28,
        string? metric = null
    ) =>
        new(
            Prediction.GetProperty("skill").GetString()!,
            "1.0.0",
            "ledger.prediction",
            "inv_1",
            metric ?? Prediction.GetProperty("metric").GetString()!,
            low,
            high,
            "enquiries",
            confidence,
            horizon,
            Prediction
                .GetProperty("basis")
                .EnumerateArray()
                .Select(item => item.GetString()!)
                .ToArray()
        );

    private static ResultInput Result(
        string eventId,
        long sequence,
        decimal value,
        DateTimeOffset at,
        string? metric = null,
        string derivation = ResultDerivations.Independent,
        string evidence = "evidence_1"
    ) =>
        new(
            eventId,
            sequence,
            metric ?? Prediction.GetProperty("metric").GetString()!,
            value,
            "enquiries",
            at,
            "insights_read",
            "work_1",
            evidence,
            derivation
        );

    private async Task<PredictionRecord> PredictAsync(
        string key = "p1",
        PredictionInput? input = null
    ) =>
        await _ledger.RecordPredictionAsync(
            Scope,
            input
                ?? Range(
                    Prediction.GetProperty("low").GetDecimal(),
                    Prediction.GetProperty("high").GetDecimal()
                ),
            key,
            default
        );

    private static OperationItem GoalItem(
        string skill,
        string measure,
        object baseline,
        string? direction = null
    ) =>
        new(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            "GOAL",
            null,
            null,
            null,
            "A goal",
            null,
            null,
            null,
            "CONFIRMED",
            "CUSTOMER_EDITED",
            1,
            0,
            "AGENT",
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(
                new
                {
                    skillId = skill,
                    measure,
                    baseline,
                    direction,
                }
            ),
            T0,
            T0,
            "agent"
        );

    [Fact]
    public async Task APredictionIsARangeWithAConfidenceAndAHorizon_AndASingleNumberIsRefused()
    {
        var recorded = await PredictAsync();
        var replay = await PredictAsync();

        Assert.Equal(
            (7m, 12m, "low", 28),
            (recorded.Low, recorded.High, recorded.Confidence, recorded.HorizonDays)
        );
        Assert.Equal(recorded.PredictionId, replay.PredictionId);
        Assert.Single(await _store.PredictionsAsync(Scope, default));
        foreach (var single in new[] { Range(null, 12), Range(7, null), Range(9, 9), Range(12, 7) })
            Assert.Equal(
                LedgerErrors.RangeRequired,
                (await Assert.ThrowsAsync<LedgerException>(() => PredictAsync("p2", single))).Code
            );
        foreach (
            var invalid in new[]
            {
                Range(7, 12, "certain"),
                Range(7, 12, horizon: 0),
                Range(7, 12, horizon: 400),
                Range(7, 12, metric: "Bad Metric"),
            }
        )
            Assert.Equal(
                LedgerErrors.PredictionInvalid,
                (await Assert.ThrowsAsync<LedgerException>(() => PredictAsync("p3", invalid))).Code
            );
        Assert.Single(await _store.PredictionsAsync(Scope, default));
    }

    [Fact]
    public async Task AResultOutsideTheRangeIsReconciledAsNotInRangeWithTheErrorSize_AndALessonIsRecorded()
    {
        var scenario = Wc213Fixtures.Scenario(2, 5);
        var later = scenario.GetProperty("rs").GetProperty("later");
        var prediction = await PredictAsync();
        _clock.Value = T0.AddDays(10);

        var outcome = await _publisher.PublishAsync(
            Scope,
            new PlatformResultEvent(
                "event_1",
                1,
                ResultEventKinds.Measured,
                T0.AddDays(9),
                "insights_read",
                "work_1",
                "evidence_1",
                Metric: prediction.Metric,
                Value: later.GetProperty("actual").GetDecimal(),
                Unit: "enquiries"
            ),
            default
        );

        var reconciliation = outcome.Reconciliation!;
        Assert.Equal(later.GetProperty("inRange").GetBoolean(), reconciliation.InRange);
        Assert.Equal(2m, reconciliation.ErrorSize);
        Assert.Equal(prediction.PredictionId, reconciliation.PredictionId);
        var lesson = await _ledger.RecordLessonAsync(
            Scope,
            new LessonInput(
                prediction.SkillId,
                later.GetProperty("lesson").GetProperty("proposed").GetString()!,
                "Offer plus carousel",
                "Beat the range",
                reconciliation.ReconciliationId
            ),
            "l1",
            default
        );
        var context = await _ledger.ContextAsync(Scope, Relationship, prediction.SkillId, default);
        Assert.Equal(lesson.LessonId, Assert.Single(context.Lessons).LessonId);
        Assert.Equal((1, 0), (context.Calibration.Reconciled, context.Calibration.InRange));
        var seen = Assert.Single(context.Reconciliations);
        Assert.Equal(
            (7m, 12m, 14m, false, 2m),
            (seen.Low, seen.High, seen.Actual, seen.InRange, seen.ErrorSize)
        );
        Assert.Equal(
            LedgerErrors.ReconciliationNotFound,
            (
                await Assert.ThrowsAsync<LedgerException>(() =>
                    _ledger.RecordLessonAsync(
                        Scope,
                        new LessonInput(prediction.SkillId, "A lesson", null, null, "rc_missing"),
                        "l2",
                        default
                    )
                )
            ).Code
        );
    }

    [Fact]
    public async Task AResultInsideOrBelowTheRangeIsReconciledWithTheRightSignOfTheError()
    {
        await PredictAsync("p1", Range(7, 12, metric: "metric_a"));
        await PredictAsync("p2", Range(7, 12, metric: "metric_b"));
        _clock.Value = T0.AddDays(5);

        var inside = await _ledger.RecordResultAsync(
            Scope,
            Result("e1", 1, 9, T0.AddDays(4), "metric_a"),
            default
        );
        var below = await _ledger.RecordResultAsync(
            Scope,
            Result("e2", 1, 5, T0.AddDays(4), "metric_b"),
            default
        );

        Assert.Equal((true, 0m), (inside.Reconciliation!.InRange, inside.Reconciliation.ErrorSize));
        Assert.Equal((false, -2m), (below.Reconciliation!.InRange, below.Reconciliation.ErrorSize));
    }

    [Fact]
    public async Task AScoreWithThreeWeeksOfDataIsNotEnoughData_AndNoScoreIsInvented()
    {
        var scenario = Wc213Fixtures.Scenario(2, 6);
        var skill = scenario.GetProperty("rq").GetProperty("skill").GetString()!;
        var have = scenario.GetProperty("rs").GetProperty("have");
        await _items.InsertAsync(GoalItem(skill, "posts_published", 3), default);
        for (var index = 0; index < have.GetProperty("posts").GetInt32(); index++)
            await _ledger.RecordResultAsync(
                Scope,
                Result(
                    $"post_{index}",
                    1,
                    1,
                    T0.AddDays(-(have.GetProperty("days").GetInt32() - 2 * index)),
                    "posts_published"
                ),
                default
            );

        var score = await _ledger.ScoreAsync(
            Scope,
            Relationship,
            skill,
            scenario.GetProperty("rq").GetProperty("days").GetInt32(),
            default
        );

        Assert.Equal("not_enough_data", score.Status);
        Assert.Equal(
            (have.GetProperty("days").GetInt32(), have.GetProperty("posts").GetInt32()),
            (score.Have.Days, score.Have.Samples)
        );
        Assert.Equal(
            scenario.GetProperty("rs").GetProperty("need").GetProperty("days").GetInt32(),
            score.Need.Days
        );
        Assert.Null(score.Current);
        Assert.Null(score.ImprovementPercent);
    }

    [Fact]
    public async Task AScoreIsShownOnlyWithABaselineAndEnoughMeasuredDays()
    {
        await _items.InsertAsync(GoalItem("SKILL_UP", "posts_published", 4), default);
        await _items.InsertAsync(GoalItem("SKILL_DOWN", "cost_per_lead", "10", "down"), default);
        await _items.InsertAsync(GoalItem("SKILL_WORDS", "reach", "about five a week"), default);
        var values = new (int DaysAgo, decimal Value)[]
        {
            (70, 5),
            (60, 5),
            (50, 5),
            (40, 5),
            (30, 6),
            (20, 6),
            (10, 6),
            (5, 6),
        };
        foreach (var (daysAgo, value) in values)
        {
            await _ledger.RecordResultAsync(
                Scope,
                Result($"up_{daysAgo}", 1, value, T0.AddDays(-daysAgo), "posts_published"),
                default
            );
            await _ledger.RecordResultAsync(
                Scope,
                Result($"down_{daysAgo}", 1, value, T0.AddDays(-daysAgo), "cost_per_lead"),
                default
            );
            await _ledger.RecordResultAsync(
                Scope,
                Result($"words_{daysAgo}", 1, value, T0.AddDays(-daysAgo), "reach"),
                default
            );
        }

        var up = await _ledger.ScoreAsync(Scope, Relationship, "SKILL_UP", null, default);
        var down = await _ledger.ScoreAsync(Scope, Relationship, "SKILL_DOWN", 90, default);
        var words = await _ledger.ScoreAsync(Scope, Relationship, "SKILL_WORDS", 90, default);
        var none = await _ledger.ScoreAsync(Scope, Relationship, "SKILL_NONE", 90, default);

        Assert.Equal("ok", up.Status);
        Assert.Equal(6m, up.Current);
        Assert.Equal(2m, up.Change);
        Assert.Equal(50m, up.ImprovementPercent);
        Assert.Equal("low", up.Confidence);
        Assert.Equal(70, up.Have.Days);
        Assert.Equal(40m, down.ImprovementPercent);
        Assert.All(new[] { words, none }, score => Assert.Equal("not_enough_data", score.Status));
        Assert.All(new[] { words, none }, score => Assert.Null(score.Current));
        await Assert.ThrowsAsync<LedgerException>(() =>
            _ledger.ScoreAsync(Scope, Relationship, "SKILL_UP", 0, default)
        );
    }

    [Fact]
    public async Task OnlyPlatformEventsBecomeResults_AnAgentStatedValueNeverReconciles()
    {
        await PredictAsync();
        _clock.Value = T0.AddDays(3);

        var agent = await _ledger.RecordResultAsync(
            Scope,
            Result("e1", 1, 9, T0.AddDays(2), derivation: ResultDerivations.AgentStated),
            default
        );
        var noEvidence = await _ledger.RecordResultAsync(
            Scope,
            Result("e2", 1, 9, T0.AddDays(2), evidence: " "),
            default
        );
        var unmapped = await _publisher.PublishAsync(
            Scope,
            new PlatformResultEvent(
                "e3",
                1,
                "liked",
                T0.AddDays(2),
                "timeline",
                "work_1",
                "evidence_1"
            ),
            default
        );
        var counted = await _publisher.PublishAsync(
            Scope,
            new PlatformResultEvent(
                "e4",
                1,
                ResultEventKinds.Published,
                T0.AddDays(2),
                "timeline",
                "work_1",
                "evidence_1"
            ),
            default
        );
        var claimed = await _publisher.PublishAsync(
            Scope,
            new PlatformResultEvent(
                "e5",
                1,
                ResultEventKinds.Booked,
                T0.AddDays(2),
                "timeline",
                "work_1",
                "evidence_1",
                ResultDerivations.AgentStated
            ),
            default
        );

        Assert.Equal(LedgerErrors.AgentStatedNotReconciled, agent.RefusalCode);
        Assert.Equal(LedgerErrors.EvidenceRequired, noEvidence.RefusalCode);
        Assert.Equal("event_not_mapped", unmapped.RefusalCode);
        Assert.Equal(LedgerErrors.AgentStatedNotReconciled, claimed.RefusalCode);
        var stored = Assert.Single(await _store.ResultsAsync(Scope, default));
        Assert.Equal(
            ("posts_published", 1m, "INDEPENDENT"),
            (stored.Metric, stored.Value, stored.Derivation)
        );
        Assert.Empty(await _store.ReconciliationsAsync(Scope, default));
        Assert.Equal(counted.ResultId, stored.ResultId);
        // The memory read routes only read: no route accepts a result, so a skill has no way to write one.
        Assert.Equal(
            [
                "ReadBenchmarksAsync",
                "ReadContextAsync",
                "ReadLedgerContextAsync",
                "ReadLedgerScoreAsync",
            ],
            typeof(MemoryReadController)
                .GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
                .Select(method => method.Name)
                .Order()
                .ToArray()
        );
    }

    [Fact]
    public async Task AResultWithNoPriorPredictionIsStoredFlaggedAndMakesNoLearningClaim()
    {
        var prediction = await PredictAsync();
        _clock.Value = T0.AddDays(3);

        var early = await _ledger.RecordResultAsync(
            Scope,
            Result("e_early", 1, 9, T0.AddDays(-1)),
            default
        );
        var other = await _ledger.RecordResultAsync(
            Scope,
            Result("e_other", 1, 4, T0.AddDays(1), "unpredicted_metric"),
            default
        );

        Assert.All(new[] { early, other }, outcome => Assert.True(outcome.PredictionMissing));
        Assert.All(
            await _store.ResultsAsync(Scope, default),
            row => Assert.True(row.PredictionMissing)
        );
        Assert.Empty(await _store.ReconciliationsAsync(Scope, default));
        var context = await _ledger.ContextAsync(Scope, Relationship, prediction.SkillId, default);
        Assert.Equal(2, context.ResultsWithoutPrediction);
        Assert.Empty(context.Lessons);
        Assert.Equal(0, context.Calibration.Reconciled);
    }

    [Fact]
    public async Task ReplayAndReorderOfAnEventResolveToOneLogicalResultByEventIdAndSequence()
    {
        await PredictAsync();
        _clock.Value = T0.AddDays(3);

        var first = await _ledger.RecordResultAsync(
            Scope,
            Result("e1", 2, 14, T0.AddDays(2)),
            default
        );
        var replay = await _ledger.RecordResultAsync(
            Scope,
            Result("e1", 2, 14, T0.AddDays(2)),
            default
        );
        var older = await _ledger.RecordResultAsync(
            Scope,
            Result("e1", 1, 9, T0.AddDays(2)),
            default
        );

        Assert.False(first.Duplicate);
        Assert.True(replay.Duplicate);
        Assert.Equal(first.ResultId, replay.ResultId);
        Assert.True(older.Superseded);
        Assert.Null(older.Reconciliation);
        Assert.Equal(2, (await _store.ResultsAsync(Scope, default)).Count);
        Assert.Single(await _store.ReconciliationsAsync(Scope, default));
        var context = await _ledger.ContextAsync(
            Scope,
            Relationship,
            Prediction.GetProperty("skill").GetString()!,
            default
        );
        var logical = Assert.Single(context.Reconciliations);
        Assert.Equal((14m, false), (logical.Actual, logical.InRange));

        var corrected = await _ledger.RecordResultAsync(
            Scope,
            Result("e1", 3, 10, T0.AddDays(2)),
            default
        );
        Assert.Equal(first.Reconciliation!.PredictionId, corrected.Reconciliation!.PredictionId);
        var after = await _ledger.ContextAsync(
            Scope,
            Relationship,
            Prediction.GetProperty("skill").GetString()!,
            default
        );
        var current = Assert.Single(after.Reconciliations);
        Assert.Equal((10m, true), (current.Actual, current.InRange));
    }

    [Fact]
    public async Task BenchmarksCarrySourceAndDateAndNeverContainAnotherCustomersData()
    {
        var scenario = Wc213Fixtures.Scenario(2, 8);
        var request = scenario.GetProperty("rq");
        var metric = request.GetProperty("metric").GetString()!;
        var publicRow = scenario.GetProperty("rs").GetProperty("public")[0];
        _store.AddBenchmark(
            new BenchmarkRow(
                request.GetProperty("domain").GetString()!,
                request.GetProperty("city").GetString(),
                metric,
                3m,
                6m,
                "about 3 to 6 percent",
                publicRow.GetProperty("source").GetString()!,
                new DateOnly(2026, 9, 1),
                T0
            )
        );
        var other = new LedgerScope(Tenant, OtherRelationship);
        await _ledger.RecordResultAsync(
            other,
            Result("other_1", 1, 777.77m, T0.AddDays(-5), metric),
            default
        );
        await _ledger.RecordResultAsync(
            Scope,
            Result("own_1", 1, 4.1m, T0.AddDays(-5), metric),
            default
        );

        var view = await new BenchmarkService(_store, _ledger).ReadAsync(
            Scope,
            Relationship,
            request.GetProperty("domain").GetString()!,
            request.GetProperty("city").GetString(),
            metric,
            default
        );

        Assert.False(view.PooledFromOtherCustomers);
        Assert.Equal(
            scenario.GetProperty("rs").GetProperty("pooledFromOtherCustomers").GetBoolean(),
            view.PooledFromOtherCustomers
        );
        var row = Assert.Single(view.Public);
        Assert.False(string.IsNullOrWhiteSpace(row.Source));
        Assert.Equal(new DateOnly(2026, 9, 1), row.SourceDate);
        Assert.Equal(4.1m, view.Own.Last90Days);
        Assert.Equal(1, view.Own.Samples);
        // The pooling detector: no figure, identifier or evidence of another relationship appears in the answer.
        var serialized = JsonSerializer.Serialize(view);
        Assert.DoesNotContain("777", serialized);
        Assert.DoesNotContain(OtherRelationship.ToString(), serialized);
        Assert.DoesNotContain("other_1", serialized);
        Assert.Empty(
            (
                await new BenchmarkService(_store, _ledger).ReadAsync(
                    Scope,
                    Relationship,
                    "unknown_domain",
                    null,
                    metric,
                    default
                )
            ).Public
        );
    }

    [Fact]
    public async Task AnotherCustomersLedgerIsScopeDeniedAndLogged_AndEachRelationshipSeesOnlyItsOwnRows()
    {
        var scenario = Wc213Fixtures.Scenario(2, 7);
        var skill = scenario.GetProperty("rq").GetProperty("skill").GetString()!;
        await PredictAsync();
        await _ledger.RecordPredictionAsync(
            new LedgerScope(Tenant, OtherRelationship),
            Range(1, 2),
            "p1",
            default
        );

        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            _ledger.ContextAsync(Scope, OtherRelationship, skill, default)
        );
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            _ledger.ScoreAsync(Scope, OtherRelationship, skill, 90, default)
        );
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            new BenchmarkService(_store, _ledger).ReadAsync(
                Scope,
                OtherRelationship,
                "beauty_artist",
                null,
                "reach",
                default
            )
        );

        Assert.Equal(
            scenario.GetProperty("rs").GetProperty("error").GetProperty("code").GetString(),
            LedgerErrors.ScopeDenied
        );
        Assert.True(scenario.GetProperty("rs").GetProperty("logged").GetBoolean());
        Assert.Equal(3, _denials.Calls.Count);
        Assert.All(
            _denials.Calls,
            call => Assert.Equal((Relationship, OtherRelationship), (call.Token, call.Requested))
        );
        Assert.Equal(7m, Assert.Single(await _store.PredictionsAsync(Scope, default)).Low);
        Assert.Equal(
            1m,
            Assert
                .Single(
                    await _store.PredictionsAsync(
                        new LedgerScope(Tenant, OtherRelationship),
                        default
                    )
                )
                .Low
        );
    }

    [Fact]
    public async Task ProfilingAndContentReplay_PredictionBeforeActing_ResultByEvent_ReconciliationComputed_LessonReadAtTheNextRun()
    {
        var rig = new Wc213Rig(provenance: true, ledger: true);
        var scenario = Wc213Fixtures.Scenario(2, 5);
        var request = scenario.GetProperty("rq");
        var later = scenario.GetProperty("rs").GetProperty("later");
        var skill = request.GetProperty("skill").GetString()!;
        var metric = request.GetProperty("metric").GetString()!;

        // 1. The skill states what it expects before it acts.
        var predicted = await rig.ProposeAsync(
            Wc213Rig.Proposal(
                "p1",
                "PREDICTION",
                new
                {
                    skillId = skill,
                    metric,
                    low = request.GetProperty("low").GetDecimal(),
                    high = request.GetProperty("high").GetDecimal(),
                    unit = "enquiries",
                    confidence = request.GetProperty("confidence").GetString(),
                    horizonDays = request.GetProperty("horizonDays").GetInt32(),
                    basis = request
                        .GetProperty("basis")
                        .EnumerateArray()
                        .Select(item => item.GetString())
                        .ToArray(),
                },
                title: "Prediction"
            )
        );
        // 2. The platform records what happened, from its own event.
        rig.H.Clock.Value = Harness.Now.AddDays(12);
        var outcome = await new ResultEventPublisher(rig.LedgerService).PublishAsync(
            rig.Scope,
            new PlatformResultEvent(
                "event_1",
                1,
                ResultEventKinds.Measured,
                Harness.Now.AddDays(11),
                "insights_read",
                "work_1",
                "evidence_1",
                Metric: metric,
                Value: later.GetProperty("actual").GetDecimal(),
                Unit: "enquiries"
            ),
            default
        );
        // 3. The reconciliation is computed, and the skill proposes the lesson that answers it.
        var reconciled = outcome.Reconciliation!;
        var lesson = await rig.ProposeAsync(
            Wc213Rig.Proposal(
                "l1",
                "LESSON",
                new { skillId = skill, reconciliationId = reconciled.ReconciliationId },
                title: "Lesson",
                body: later.GetProperty("lesson").GetProperty("proposed").GetString()
            )
        );
        // 4. At the next run the skill reads it.
        var next = await rig.LedgerService.ContextAsync(
            rig.Scope,
            Harness.Relationship,
            skill,
            default
        );

        Assert.Equal((1, 1), (predicted.Stored, lesson.Stored));
        Assert.False(reconciled.InRange);
        Assert.Equal(
            later.GetProperty("lesson").GetProperty("proposed").GetString(),
            Assert.Single(next.Lessons).Text
        );
        Assert.Equal(reconciled.ReconciliationId, next.Lessons[0].CreatedFromReconciliationId);
        Assert.Equal(14m, Assert.Single(next.Reconciliations).Actual);
        Assert.Empty(await rig.H.Store.ListAsync(Harness.Tenant, Harness.Relationship, default));
    }
}

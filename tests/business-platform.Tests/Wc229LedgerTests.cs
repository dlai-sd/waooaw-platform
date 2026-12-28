// Implements: work-contracts/WC-229-dma-professional-competency.md P4.7 (WC229-R047; CT-L01 to CT-L05)
// Constitutional basis: C-023, C-059, C-063, FD-22
// Synthetic data only: the real ledger store over a throwaway PostgreSQL with the real migrations.

using System.Reflection;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229LedgerTests(Wc231Database database) : IClassFixture<Wc231Database>
{
    private static readonly DateTimeOffset At = new(2026, 12, 1, 0, 0, 0, TimeSpan.Zero);
    private static readonly MatchIdentity Identity = new(
        "goal_a",
        1,
        "all customers",
        "wk_1",
        At,
        At.AddDays(7)
    );

    private static LedgerScope NewScope() => new(Guid.NewGuid(), Guid.NewGuid());

    private ImprovementLedgerService Service(ILedgerStore? store = null) =>
        new(
            store ?? new PostgresLedgerStore(database.App, lessonPayloadStore: true),
            new OperationGoalBaselineSource(new InMemoryAgentOperationStore()),
            new Wc213RecordingDenials(),
            TimeProvider.System,
            new LedgerOptions(StrictMatching: true)
        );

    private static Task<PredictionRecord> Predict(
        ImprovementLedgerService ledger,
        LedgerScope scope,
        string key,
        MatchIdentity? identity = null,
        string unit = "enquiries"
    ) =>
        ledger.RecordPredictionAsync(
            scope,
            new PredictionInput(
                "marketing.plan",
                "1.0.0",
                "ledger.prediction",
                "inv_" + key,
                "weekly_enquiries",
                10m,
                20m,
                unit,
                "low",
                28,
                ["last month"],
                identity ?? Identity
            ),
            key,
            default
        );

    private static Task<ResultOutcome> Result(
        ImprovementLedgerService ledger,
        LedgerScope scope,
        string eventId,
        long sequence = 1,
        decimal value = 25m,
        MatchIdentity? identity = null,
        string unit = "enquiries"
    ) =>
        ledger.RecordResultAsync(
            scope,
            new ResultInput(
                eventId,
                sequence,
                "weekly_enquiries",
                value,
                unit,
                At.AddDays(7),
                "platform.observation",
                "wk_1",
                "ev_" + eventId,
                ResultDerivations.Independent,
                identity ?? Identity
            ),
            default
        );

    private Task<object?> Count(LedgerScope scope, string table) =>
        database.AsAppAsync(
            scope.TenantId,
            scope.RelationshipId,
            $"SELECT count(*) FROM business.{table} WHERE relationship_id = '{scope.RelationshipId}'"
        );

    [Fact]
    public async Task ExactlyOneOriginalReconciliationExistsEvenWhenResultsRaceForOnePrediction()
    {
        var scope = NewScope();
        var ledger = Service();
        await Predict(ledger, scope, "k1");

        var outcomes = await Task.WhenAll(
            Enumerable.Range(0, 6).Select(i => Task.Run(() => Result(ledger, scope, $"race-{i}")))
        );

        Assert.Single(outcomes, outcome => outcome.Reconciliation is not null);
        Assert.Equal(5, outcomes.Count(outcome => outcome.PredictionMissing));
        Assert.Equal(1L, await Count(scope, "ledger_reconciliations"));
    }

    [Fact]
    public async Task AnEventRacingForOneUnansweredPredictionIsPairedWithTheNextOneOrFlagged()
    {
        var scope = NewScope();
        var ledger = Service();
        await Predict(ledger, scope, "k1");
        await Predict(ledger, scope, "k2");

        var outcomes = await Task.WhenAll(
            Enumerable.Range(0, 2).Select(i => Task.Run(() => Result(ledger, scope, $"pair-{i}")))
        );
        var third = await Result(ledger, scope, "pair-extra");

        Assert.All(outcomes, outcome => Assert.NotNull(outcome.Reconciliation));
        Assert.NotEqual(
            outcomes[0].Reconciliation!.PredictionId,
            outcomes[1].Reconciliation!.PredictionId
        );
        Assert.True(third.PredictionMissing);
        Assert.Null(third.Reconciliation);
        Assert.Equal(2L, await Count(scope, "ledger_reconciliations"));
    }

    [Fact]
    public async Task ACorrectedResultSupersedesTheOriginalInALinearChainAndAForkIsRefused()
    {
        var scope = NewScope();
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var ledger = Service(store);
        await Predict(ledger, scope, "k1");
        var first = await Result(ledger, scope, "e1");
        var corrected = await Result(ledger, scope, "e2", value: 15m);
        var owner = new ComparisonApprover(
            scope.TenantId,
            scope.RelationshipId,
            "owner_1",
            "owner"
        );

        var successor = await ledger.SupersedeReconciliationAsync(
            scope,
            scope.RelationshipId,
            first.Reconciliation!.ReconciliationId,
            corrected.ResultId!,
            "measurement window was wrong",
            owner,
            default
        );

        Assert.Equal(first.Reconciliation.PredictionId, successor.PredictionId);
        Assert.Equal(
            "FORK",
            await store.AddChainLinkAsync(
                scope,
                successor with
                {
                    ReconciliationId = "rc_forkfork0002",
                },
                new ChainLink(
                    "rc_forkfork0002",
                    first.Reconciliation.ReconciliationId,
                    "x",
                    "y",
                    At
                ),
                default
            )
        );
        var original = (await store.ReconciliationsAsync(scope, default)).Single(row =>
            row.ReconciliationId == first.Reconciliation.ReconciliationId
        );
        Assert.Equal(first.Reconciliation.ErrorSize, original.ErrorSize);
    }

    [Theory]
    [InlineData("goal")]
    [InlineData("population")]
    [InlineData("window")]
    [InlineData("revision")]
    [InlineData("unit")]
    public async Task OnlyAnExactKeyMatchReconcilesAndEveryMismatchIsStoredAsUnpaired(
        string differs
    )
    {
        var scope = NewScope();
        var ledger = Service();
        await Predict(ledger, scope, "k1");
        var observed = differs switch
        {
            "goal" => Identity with { GoalId = "goal_b" },
            "population" => Identity with { Population = "new customers" },
            "window" => Identity with { WindowEnd = At.AddDays(14) },
            "revision" => Identity with { GoalRevision = 2 },
            _ => Identity,
        };

        var outcome = await Result(
            ledger,
            scope,
            "mismatch-" + differs,
            identity: observed,
            unit: differs == "unit" ? "calls" : "enquiries"
        );

        Assert.True(outcome.PredictionMissing);
        Assert.Null(outcome.Reconciliation);
        Assert.NotNull(outcome.ResultId);
        Assert.Equal(0L, await Count(scope, "ledger_reconciliations"));
        Assert.Equal(1L, await Count(scope, "ledger_results"));
    }

    [Fact]
    public async Task AFaultInTheAtomicWriteStoresNothingAndTheReplayCompletesItExactlyOnce()
    {
        var scope = NewScope();
        var ledger = Service(
            FaultingStore.Wrap(new PostgresLedgerStore(database.App, lessonPayloadStore: true))
        );
        await Predict(ledger, scope, "k1");

        await Assert.ThrowsAsync<InvalidOperationException>(() => Result(ledger, scope, "e-fault"));
        Assert.Equal(0L, await Count(scope, "ledger_results"));
        Assert.Equal(0L, await Count(scope, "ledger_reconciliations"));

        var replay = await Result(ledger, scope, "e-fault");
        var again = await Result(ledger, scope, "e-fault");

        Assert.False(replay.Duplicate);
        Assert.NotNull(replay.Reconciliation);
        Assert.True(again.Duplicate);
        Assert.Equal(1L, await Count(scope, "ledger_results"));
        Assert.Equal(1L, await Count(scope, "ledger_reconciliations"));
    }

    [Fact]
    public async Task AResultStoredWithoutItsReconciliationIsRepairedExactlyOnceByAnIdenticalReplay()
    {
        var scope = NewScope();
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var ledger = Service(store);
        await Predict(ledger, scope, "k1");
        await store.AddResultAsync(
            scope,
            new ResultRecord(
                "rs_legacy0000001",
                "e-legacy",
                1,
                "weekly_enquiries",
                25m,
                "enquiries",
                At.AddDays(7),
                "platform.observation",
                "wk_1",
                "ev_e-legacy",
                ResultDerivations.Independent,
                false,
                At.AddDays(7)
            ),
            default
        );

        var repaired = await Result(ledger, scope, "e-legacy");
        var again = await Result(ledger, scope, "e-legacy");

        Assert.True(repaired.Duplicate);
        Assert.NotNull(repaired.Reconciliation);
        Assert.Null(again.Reconciliation);
        Assert.Equal(1L, await Count(scope, "ledger_results"));
        Assert.Equal(1L, await Count(scope, "ledger_reconciliations"));
    }

    private static LessonRecord Lesson() =>
        new(
            "ls_" + Guid.NewGuid().ToString("N")[..12],
            "marketing.plan",
            "Reels at 7pm got more saves",
            "timing matters",
            "saves up",
            null,
            DateTimeOffset.UtcNow
        );

    [Fact]
    public async Task ExecutionIsRecordedOnlyForWorkWithAnApplicationInThisRelationshipAndOnceFromTheFirstReceipt()
    {
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var mine = NewScope();
        var other = NewScope();
        var own = Lesson();
        Assert.True(await store.AddLessonAsync(mine, own, default));
        await store.AddLessonApplicationsAsync(mine, [own.LessonId], "run-9:1", At, default);

        Assert.False(
            await store.AddApplicationExecutionAsync(mine, "run-9:2", "receipt-x", At, default)
        ); // no application for that work
        Assert.False(
            await store.AddApplicationExecutionAsync(other, "run-9:1", "receipt-x", At, default)
        ); // another relationship's work
        Assert.True(
            await store.AddApplicationExecutionAsync(mine, "run-9:1", "receipt-a", At, default)
        );
        Assert.False(
            await store.AddApplicationExecutionAsync(mine, "run-9:1", "receipt-b", At, default)
        ); // the first receipt stands

        var executed = await store.ApplicationExecutionsAsync(mine, default);
        Assert.Equal("receipt-a", Assert.Single(executed).Value);
        Assert.Empty(await store.ApplicationExecutionsAsync(other, default));
    }

    [Fact]
    public async Task ACauseClaimIsRecordedByTheWriterAndServedAndAbsentStaysAbsent()
    {
        var scope = NewScope();
        var ledger = Service(new PostgresLedgerStore(database.App, lessonPayloadStore: true));
        await Predict(ledger, scope, "cc1");
        var baseline = await Result(ledger, scope, "ccbase", value: 11m);
        var identity = Identity with { Metric = "weekly_enquiries", Unit = "enquiries" };
        LessonInput Input(string text, bool? claims = null) =>
            new(
                "marketing.plan",
                text,
                null,
                null,
                baseline.Reconciliation!.ReconciliationId,
                identity,
                ClaimsCause: claims
            );
        var plain = await ledger.RecordLessonAsync(scope, Input("a plain lesson"), "cc-p", default);
        var claim = await ledger.RecordLessonAsync(
            scope,
            Input("a lesson that states a cause", true),
            "cc-c",
            default
        );

        var served = (
            await ledger.ContextAsync(scope, scope.RelationshipId, "marketing.plan", default)
        ).Lessons;

        Assert.True(served.Single(row => row.LessonId == claim.LessonId).ClaimsCause);
        Assert.Null(served.Single(row => row.LessonId == plain.LessonId).ClaimsCause); // absent is absent, never defaulted
    }

    [Fact]
    public async Task ALessonAppliedToWorkIsRecordedOnceAtProposalTimeAndAnotherRelationshipsLessonNever()
    {
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var mine = NewScope();
        var other = NewScope();
        var own = Lesson();
        var foreign = Lesson();
        Assert.True(await store.AddLessonAsync(mine, own, default));
        Assert.True(await store.AddLessonAsync(other, foreign, default));

        var first = await store.AddLessonApplicationsAsync(
            mine,
            [own.LessonId, foreign.LessonId, "ls_unknown00001"],
            "run-1:2",
            At,
            default
        );
        var replay = await store.AddLessonApplicationsAsync(
            mine,
            [own.LessonId],
            "run-1:2",
            At,
            default
        );
        var next = await store.AddLessonApplicationsAsync(
            mine,
            [own.LessonId],
            "run-1:3",
            At,
            default
        );

        Assert.Equal(1, first);
        Assert.Equal(0, replay);
        Assert.Equal(1, next);
        Assert.Equal(
            ["run-1:2", "run-1:3"],
            (await store.LessonApplicationsAsync(mine, default)).Select(row => row.WorkRef)
        );
        Assert.Empty(await store.LessonApplicationsAsync(other, default));
        Assert.Equal(0L, await Count(other, "ledger_lesson_applications"));
    }

    [Fact]
    public async Task AnApplicationRecordCannotBeChangedOrRemovedByTheApplication()
    {
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var scope = NewScope();
        var lesson = Lesson();
        await store.AddLessonAsync(scope, lesson, default);
        await store.AddLessonApplicationsAsync(scope, [lesson.LessonId], "run-1:1", At, default);

        await Assert.ThrowsAnyAsync<Exception>(() =>
            database.AsAppAsync(
                scope.TenantId,
                scope.RelationshipId,
                $"DELETE FROM business.ledger_lesson_applications WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
        await Assert.ThrowsAnyAsync<Exception>(() =>
            database.AsAppAsync(
                scope.TenantId,
                scope.RelationshipId,
                $"UPDATE business.ledger_lesson_applications SET work_ref = 'x' WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
        Assert.Equal(1L, await Count(scope, "ledger_lesson_applications"));
    }

    [Fact]
    public async Task ApplicationFactsCarryTheBaselineTheEarlierSpreadAndOnlyLaterComparableResults()
    {
        var scope = NewScope();
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var ledger = Service(store);
        var prediction = await Predict(ledger, scope, "k1");
        var baseline = await Result(ledger, scope, "base", value: 11m);
        var lesson = await ledger.RecordLessonAsync(
            scope,
            new LessonInput(
                "marketing.plan",
                "Reels at 7pm got more saves",
                "timing matters",
                "saves up",
                baseline.Reconciliation!.ReconciliationId,
                Identity with
                {
                    Metric = "weekly_enquiries",
                    Unit = "enquiries",
                }
            ),
            "lk1",
            default
        );
        await Window(ledger, scope, "earlier", -14, 10m);
        var applied = At.AddDays(8);
        await store.AddLessonApplicationsAsync(
            scope,
            [lesson.LessonId],
            "run-9:1",
            applied,
            default
        );
        await Window(ledger, scope, "later-1", 14, 18m);
        await Window(ledger, scope, "later-2", 21, 19m);
        await Window(ledger, scope, "other-population", 28, 99m, "new customers");

        var evidence = await ledger.LessonApplicationEvidenceAsync(
            scope,
            scope.RelationshipId,
            [lesson],
            default
        );

        var item = Assert.Single(evidence[lesson.LessonId]);
        Assert.Equal("run-9:1", item.WorkRef);
        Assert.Equal(11m, item.Baseline.Value);
        Assert.Equal("all customers", item.Population);
        Assert.Equal([10m], item.History.Select(window => window.Value));
        Assert.Equal([18m, 19m], item.Later.Select(window => window.Value));
        var stranger = NewScope();
        Assert.Empty(
            await ledger.LessonApplicationEvidenceAsync(
                stranger,
                stranger.RelationshipId,
                [lesson],
                default
            )
        );
    }

    private static async Task<ResultOutcome> Window(
        ImprovementLedgerService ledger,
        LedgerScope scope,
        string eventId,
        int offsetDays,
        decimal value,
        string population = "all customers"
    )
    {
        var start = At.AddDays(offsetDays);
        return await ledger.RecordResultAsync(
            scope,
            new ResultInput(
                eventId,
                1,
                "weekly_enquiries",
                value,
                "enquiries",
                start.AddDays(7),
                "platform.observation",
                "wk_" + eventId,
                "ev_" + eventId,
                ResultDerivations.Independent,
                Identity with
                {
                    Population = population,
                    WorkItemId = "wk_" + eventId,
                    WindowStart = start,
                    WindowEnd = start.AddDays(7),
                }
            ),
            default
        );
    }

    /// <summary>Fails the first atomic result-and-reconciliation write, as a crash during it would.</summary>
    private class FaultingStore : DispatchProxy
    {
        private ILedgerStore _inner = null!;
        private int _faulted;

        public static ILedgerStore Wrap(ILedgerStore inner)
        {
            var proxy = Create<ILedgerStore, FaultingStore>();
            ((FaultingStore)(object)proxy)._inner = inner;
            return proxy;
        }

        protected override object? Invoke(MethodInfo? method, object?[]? args)
        {
            if (
                method!.Name == nameof(ILedgerStore.AddResultWithReconciliationAsync)
                && Interlocked.Exchange(ref _faulted, 1) == 0
            )
                throw new InvalidOperationException("injected fault");
            try
            {
                return method.Invoke(_inner, args);
            }
            catch (TargetInvocationException error) when (error.InnerException is not null)
            {
                throw error.InnerException;
            }
        }
    }

    [Fact]
    public async Task LessonMetadataIsServedOnlyWhenRecordedAndALaterLessonCanSupersedeOrContradict()
    {
        // Authored with the implementation; executed in the consolidated verification phase (WC229-R046).
        var scope = NewScope();
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var ledger = Service(store);
        await Predict(ledger, scope, "k1");
        var baseline = await Result(ledger, scope, "base", value: 11m);
        var identity = Identity with { Metric = "weekly_enquiries", Unit = "enquiries" };
        LessonInput Input(
            string text,
            string? kind = null,
            string? basis = null,
            DateTimeOffset? until = null
        ) =>
            new(
                "marketing.plan",
                text,
                null,
                null,
                baseline.Reconciliation!.ReconciliationId,
                identity,
                kind,
                until,
                basis
            );
        var plain = await ledger.RecordLessonAsync(scope, Input("a plain lesson"), "p1", default);
        var rich = await ledger.RecordLessonAsync(
            scope,
            Input(
                "a described lesson",
                "PERFORMANCE_HYPOTHESIS",
                "CONTROLLED_COMPARISON",
                At.AddDays(90)
            ),
            "r1",
            default
        );
        var later = await ledger.RecordLessonAsync(scope, Input("a later lesson"), "l1", default);
        Assert.True(
            await ledger.RelateLessonsAsync(
                scope,
                scope.RelationshipId,
                rich.LessonId,
                LessonAssertions.ContradictedBy,
                later.LessonId,
                default
            )
        );
        Assert.False(
            await ledger.RelateLessonsAsync(
                scope,
                scope.RelationshipId,
                rich.LessonId,
                LessonAssertions.ContradictedBy,
                later.LessonId,
                default
            )
        );

        var served = (
            await ledger.ContextAsync(scope, scope.RelationshipId, "marketing.plan", default)
        ).Lessons;

        var unmarked = served.Single(row => row.LessonId == plain.LessonId);
        Assert.Null(unmarked.Kind); // an absent assertion is absent, never a default
        Assert.Null(unmarked.ValidUntil);
        Assert.Null(unmarked.ContradictedBy);
        var described = served.Single(row => row.LessonId == rich.LessonId);
        Assert.Equal("PERFORMANCE_HYPOTHESIS", described.Kind);
        Assert.Equal("CONTROLLED_COMPARISON", described.CausalBasis);
        Assert.Equal(At.AddDays(90), described.ValidUntil);
        Assert.Equal([later.LessonId], described.ContradictedBy);

        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.RecordLessonAsync(scope, Input("bad kind", "not a token"), "b1", default)
        );
        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.RelateLessonsAsync(
                scope,
                scope.RelationshipId,
                rich.LessonId,
                LessonAssertions.ContradictedBy,
                "ls_unknown000001",
                default
            )
        );
        await Assert.ThrowsAsync<LedgerException>(() =>
            ledger.RelateLessonsAsync(
                scope,
                scope.RelationshipId,
                rich.LessonId,
                LessonAssertions.SupersededBy,
                rich.LessonId,
                default
            )
        );
        var other = NewScope();
        Assert.False(
            await store.AddLessonAssertionAsync(
                other,
                rich.LessonId,
                LessonAssertions.Kind,
                "FOREIGN",
                At,
                default
            )
        ); // another relationship's lesson is never asserted about
    }

    [Fact]
    public async Task TheCorrectionHistoryListsOnlyCorrectionsOfFiguresTheOwnerWasShownWithTheirReasonAndWhetherTheyWereTold()
    {
        // Authored with the implementation; executed in the consolidated verification phase (WC231-R009).
        var scope = NewScope();
        var store = new PostgresLedgerStore(database.App, lessonPayloadStore: true);
        var ledger = Service(store);
        await Predict(ledger, scope, "k1");
        var first = await Result(ledger, scope, "e1");
        var corrected = await Result(ledger, scope, "e2", value: 15m);
        var owner = new ComparisonApprover(
            scope.TenantId,
            scope.RelationshipId,
            "owner_1",
            "owner"
        );
        await ledger.SupersedeReconciliationAsync(
            scope,
            scope.RelationshipId,
            first.Reconciliation!.ReconciliationId,
            corrected.ResultId!,
            "the measurement window was wrong",
            owner,
            default
        );

        Assert.Empty(await ledger.CorrectionHistoryAsync(scope, scope.RelationshipId, default)); // never shown: never listed

        await store.AddFiguresShownAsync(scope, [first.Reconciliation.ReconciliationId], default);
        var history = await ledger.CorrectionHistoryAsync(scope, scope.RelationshipId, default);

        var entry = Assert.Single(history);
        Assert.Equal("the measurement window was wrong", entry.Correction.Reason);
        Assert.False(entry.Told);
        await Assert.ThrowsAsync<Waooaw.BusinessPlatform.Services.Context.MemoryScopeDeniedException>(
            () =>
                ledger.CorrectionHistoryAsync(scope, Guid.NewGuid(), default)
        );
    }
}

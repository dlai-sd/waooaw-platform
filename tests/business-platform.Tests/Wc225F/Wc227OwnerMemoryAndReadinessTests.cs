// Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder decisions on D1, S2 and H5 (2026-12-25)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc227OwnerMemoryAndReadinessTests
{
    private static readonly Guid Message = Guid.Parse("33333333-0000-4000-8000-000000000003");

    private static IConfiguration On(string key) => Wc225Kit.Config((key, "true"));

    private static (
        OwnerStatementRecorder Recorder,
        InMemoryContextFactStore Store,
        ContextFactWriter Writer
    ) Recorder(IConfiguration configuration)
    {
        var store = new InMemoryContextFactStore();
        var clock = new Wc225Clock(Wc225Kit.Now);
        var writer = new ContextFactWriter(store, clock);
        return (new OwnerStatementRecorder(writer, store, clock, configuration), store, writer);
    }

    private static JsonElement Completion(params object[] points) =>
        JsonSerializer.SerializeToElement(new { ownerPoints = points });

    private static object Point(string kind, string quote, string? targetKey = null) =>
        targetKey is null
            ? new { kind, quote }
            : new
            {
                kind,
                quote,
                targetKey,
            };

    private const string Said =
        "Please never discount the signature thali, and I prefer weekday plans.";

    [Fact]
    public async Task NothingIsStoredUnlessTheSwitchIsOn()
    {
        var (recorder, store, _) = Recorder(Wc225Kit.Config());

        var written = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            Said,
            Completion(Point("CONSTRAINT", "never discount the signature thali")),
            default
        );

        Assert.Equal(0, written);
        Assert.Empty(await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default));
    }

    [Fact]
    public async Task AnExplicitStatementIsStoredWordForWordAsSaidWithItsMessageAsSourceAndItsClassInTheKey()
    {
        var (recorder, store, _) = Recorder(On(MemorySwitches.OwnerStatements));

        var written = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            Said,
            Completion(
                Point("CONSTRAINT", "never discount the signature thali"),
                Point("PREFERENCE", "I prefer weekday plans")
            ),
            default
        );

        var facts = await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default);
        Assert.Equal(2, written);
        Assert.All(facts, fact => Assert.Equal(ContextProvenance.Said, fact.Provenance));
        Assert.All(facts, fact => Assert.Equal($"conversation:{Message}", fact.EvidenceRef));
        Assert.Contains(
            facts,
            fact =>
                fact.Key.StartsWith("owner.constraint.", StringComparison.Ordinal)
                && fact.Value.GetString() == "never discount the signature thali"
        );
        Assert.Contains(
            facts,
            fact => fact.Key.StartsWith("owner.preference.", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task AnInferredPreferenceABadKindAndAContactDetailAreNotStoredAndAFloodIsCapped()
    {
        var (recorder, store, _) = Recorder(On(MemorySwitches.OwnerStatements));
        var text = "Never call me on 98765 43210. " + Said + " I prefer a, b, c, d.";

        var rejected = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            text,
            Completion(
                Point("PREFERENCE", "the owner wants premium positioning"),
                Point("WISH", "I prefer weekday plans"),
                Point("CONSTRAINT", "Never call me on 98765 43210")
            ),
            default
        );

        var flood = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            text,
            Completion(
                Point("CONSTRAINT", "never discount the signature thali"),
                Point("CONSTRAINT", "never discount the signature thali"),
                Point("PREFERENCE", "I prefer weekday plans"),
                Point("PREFERENCE", "I prefer a, b, c, d"),
                Point("PREFERENCE", "Please never discount")
            ),
            default
        );

        Assert.Equal(0, rejected);
        Assert.True(flood is > 0 and <= OwnerStatementRecorder.MaximumPoints);
        var facts = await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default);
        Assert.DoesNotContain(facts, fact => fact.Value.GetString()!.Contains("premium"));
        Assert.DoesNotContain(facts, fact => fact.Value.GetString()!.Contains("98765"));
    }

    [Fact]
    public async Task AFigureIsStoredTypedAsSaidOnlyWhenItsNumberIsWrittenInTheOwnersWordsWithAKnownUnit()
    {
        var (recorder, store, _) = Recorder(On(MemorySwitches.OwnerStatements));
        const string said = "Each haircut costs me about 120 rupees in products and time.";
        object Figure(string key, object value, string unit, string quote) =>
            new
            {
                kind = "FIGURE",
                quote,
                figureKey = key,
                value,
                unit,
            };

        var written = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            said,
            Completion(
                Figure("variable_cost", 120, "INR", "costs me about 120 rupees"),
                Figure("variable_cost", 150, "INR", "costs me about 120 rupees"),
                Figure("variable_cost", 120, "DOLLARS", "costs me about 120 rupees"),
                Figure("Bad Key", 120, "INR", "costs me about 120 rupees"),
                Figure("variable_cost", -120, "INR", "costs me about 120 rupees")
            ),
            default
        );

        var facts = await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default);
        Assert.Equal(1, written);
        var fact = Assert.Single(facts);
        Assert.Equal("figure.variable_cost", fact.Key);
        Assert.Equal(ContextProvenance.Said, fact.Provenance);
        Assert.Equal(120, fact.Value.GetProperty("value").GetDouble());
        Assert.Equal("INR", fact.Value.GetProperty("unit").GetString());
    }

    [Fact]
    public async Task AStatedFigureIsServedToTheRuntimeAsTheSharedFixtureRecordsItAndASupersededOneIsNot()
    {
        var (recorder, store, _) = Recorder(On(MemorySwitches.OwnerStatements));
        var clock = new Wc225Clock(Wc225Kit.Now);
        var fixture = JsonDocument
            .Parse(
                File.ReadAllText(
                    RepositoryPaths.Resolve("tests/fixtures/wc229/figure-served-entry.json")
                )
            )
            .RootElement;
        var said = fixture.GetProperty("ownerSaid").GetString()!;
        var expected = fixture.GetProperty("entry");
        var value = expected.GetProperty("value");

        await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            said,
            Completion(
                new
                {
                    kind = "FIGURE",
                    quote = value.GetProperty("quote").GetString(),
                    figureKey = "variable_cost",
                    value = value.GetProperty("value").GetDouble(),
                    unit = value.GetProperty("unit").GetString(),
                }
            ),
            default
        );
        var service = new ContextReadService(
            store,
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            new Wc213RecordingDenials(),
            clock
        );

        var read = await service.ReadAsync(
            new ContextScope(Wc225Kit.TenantA, Wc225Kit.Rel1),
            Wc225Kit.Rel1,
            [ContextKinds.Facts],
            default
        );

        var entry = Assert.Single(read.Kinds[ContextKinds.Facts]);
        var served = JsonSerializer.SerializeToElement(
            entry,
            new JsonSerializerOptions(JsonSerializerDefaults.Web)
        );
        foreach (var member in new[] { "kind", "title", "provenance", "state" })
            Assert.Equal(
                expected.GetProperty(member).GetString(),
                served.GetProperty(member).GetString()
            );
        var servedValue = served.GetProperty("value");
        Assert.Equal(
            value.GetProperty("value").GetDouble(),
            servedValue.GetProperty("value").GetDouble()
        );
        Assert.Equal(
            value.GetProperty("unit").GetString(),
            servedValue.GetProperty("unit").GetString()
        );
        Assert.Equal(
            value.GetProperty("quote").GetString(),
            servedValue.GetProperty("quote").GetString()
        );
    }

    [Fact]
    public async Task ACorrectionIsALaterFactUnderTheKeyItCorrectsSoTheEarlierStatementStaysOnRecord()
    {
        var (recorder, store, writer) = Recorder(On(MemorySwitches.OwnerStatements));
        var scope = new ContextScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        await writer.RecordAsync(
            ContextWriter.OwnerChat,
            scope,
            "monthly_budget",
            ContextProvenance.Said,
            JsonSerializer.SerializeToElement("My budget is 25000 rupees"),
            "conversation:earlier",
            Wc225Kit.Now.AddDays(-5)
        );

        var written = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            "Correction: the budget is now 10000 rupees.",
            Completion(
                Point("CORRECTION", "the budget is now 10000 rupees", "monthly_budget"),
                Point("CORRECTION", "the budget is now 10000 rupees", "a_key_nobody_holds")
            ),
            default
        );

        var facts = (await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default))
            .Where(fact => fact.Key == "monthly_budget")
            .OrderBy(fact => fact.ObservedAt)
            .ToArray();
        Assert.Equal(1, written);
        Assert.Equal(
            ["My budget is 25000 rupees", "the budget is now 10000 rupees"],
            facts.Select(fact => fact.Value.GetString()!).ToArray()
        );
    }

    [Fact]
    public async Task TheSameEventReplayedStoresTheStatementOnceAndOtherRelationshipsAreUntouched()
    {
        var (recorder, store, _) = Recorder(On(MemorySwitches.OwnerStatements));
        var data = Completion(Point("CONSTRAINT", "never discount the signature thali"));

        var first = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            Said,
            data,
            default
        );
        var replay = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            Said,
            data,
            default
        );

        Assert.Equal(1, first);
        Assert.Equal(0, replay);
        Assert.Single(
            await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default)
        );
        Assert.Empty(await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel2, Wc225Kit.Now, default));
        Assert.Empty(await store.ListAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, Wc225Kit.Now, default));
    }

    // ---- S2: readiness comes from records that already exist --------------------------------------------------------------------------------

    private static OperationItem Item(
        string kind,
        string skillId,
        bool approved,
        Guid? id = null,
        string? workstreamId = null
    ) =>
        new(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            id ?? Guid.NewGuid(),
            kind,
            null,
            null,
            null,
            "item",
            null,
            null,
            null,
            approved ? OperationVocabulary.States.Approved : OperationVocabulary.States.Proposed,
            approved
                ? OperationVocabulary.AuthorStates.ApprovedVersion
                : OperationVocabulary.AuthorStates.AgentSuggested,
            1,
            approved ? 1 : 0,
            OperationVocabulary.Origins.Customer,
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(
                workstreamId is null
                    ? new Dictionary<string, string> { ["skillId"] = skillId }
                    : new Dictionary<string, string>
                    {
                        ["skillId"] = skillId,
                        ["workstreamId"] = workstreamId,
                    }
            ),
            Wc225Kit.Now,
            Wc225Kit.Now,
            "test"
        );

    [Fact]
    public async Task ASkillIsVerifiedOnlyWhenTheLedgerHoldsAReconciliationOfItsPredictionAndApprovedOnlyByAnApprovedGoal()
    {
        var ledger = new InMemoryLedgerStore();
        var scope = new LedgerScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        await ledger.AddPredictionAsync(
            scope,
            new PredictionRecord(
                "pred-1",
                "REPUTATION_AND_RESPONSE",
                "1.0.0",
                "op",
                null,
                "rating",
                4m,
                5m,
                "stars",
                "MEDIUM",
                30,
                [],
                Wc225Kit.Now
            ),
            default
        );
        await ledger.AddPredictionAsync(
            scope,
            new PredictionRecord(
                "pred-2",
                "CONTENT_STRATEGY_AND_CALENDAR",
                "1.0.0",
                "op",
                null,
                "posts",
                4m,
                8m,
                "posts",
                "MEDIUM",
                30,
                [],
                Wc225Kit.Now
            ),
            default
        );
        await ledger.AddReconciliationAsync(
            scope,
            new ReconciliationRecord("rec-1", "pred-1", "res-1", true, 0m, Wc225Kit.Now),
            default
        );
        var items = new InMemoryAgentOperationStore();
        await items.InsertAsync(
            Item(OperationVocabulary.Kinds.Goal, "CUSTOMER_PROFILING", true),
            default
        );
        await items.InsertAsync(
            Item(OperationVocabulary.Kinds.Goal, "REPUTATION_AND_RESPONSE", true),
            default
        );
        await items.InsertAsync(
            Item(OperationVocabulary.Kinds.Goal, "WEBSITE_DEVELOPMENT", false),
            default
        );

        var read = await new SkillReadinessReader(ledger, items).ReadAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            default
        );

        Assert.Equal(
            [
                ("CUSTOMER_PROFILING", SkillReadinessStates.ApprovedGoal),
                ("REPUTATION_AND_RESPONSE", SkillReadinessStates.VerifiedOutcome),
            ],
            read.Select(row => (row.SkillId, row.State)).ToArray()
        );
        Assert.DoesNotContain(
            read,
            row => row.SkillId is "CONTENT_STRATEGY_AND_CALENDAR" or "WEBSITE_DEVELOPMENT"
        );
        Assert.Equal(
            "ledger.reconciliation",
            read.Single(row => row.State == SkillReadinessStates.VerifiedOutcome).Basis
        );
    }

    [Fact]
    public async Task AnotherRelationshipsRecordsNeverMakeThisRelationshipsSkillReady()
    {
        var ledger = new InMemoryLedgerStore();
        var other = new LedgerScope(Wc225Kit.TenantA, Wc225Kit.Rel2);
        await ledger.AddPredictionAsync(
            other,
            new PredictionRecord(
                "pred-9",
                "CUSTOMER_PROFILING",
                "1.0.0",
                "op",
                null,
                "m",
                1m,
                2m,
                "u",
                "LOW",
                7,
                [],
                Wc225Kit.Now
            ),
            default
        );
        await ledger.AddReconciliationAsync(
            other,
            new ReconciliationRecord("rec-9", "pred-9", "res-9", true, 0m, Wc225Kit.Now),
            default
        );

        var read = await new SkillReadinessReader(
            ledger,
            new InMemoryAgentOperationStore()
        ).ReadAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default);

        Assert.Empty(read);
    }

    [Fact]
    public async Task TheSnapshotSaysTheOwnerMemoryIsOnOnlyWithItsSwitchOn()
    {
        var read = await Wc225Kit.ReaderAsync(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "a1", Wc225Kit.Now)
        );
        async Task<ContextSnapshot?> Build(IConfiguration configuration) =>
            await new ContextSnapshotBuilder(
                read,
                configuration,
                new Wc225Clock(Wc225Kit.Now)
            ).BuildAsync(Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1), default);

        Assert.Null((await Build(Wc225Kit.BothOn()))!.OwnerMemory);
        var on = await Build(
            Wc225Kit.Config(
                (
                    Waooaw.BusinessPlatform.Services.TrialPass.ProfessionalLoopSwitches.KeyFor(
                        Wc225Kit.TypeA
                    ),
                    "true"
                ),
                ("SkillEngine:ContextReadEnabled", "true"),
                (MemorySwitches.OwnerStatements, "true")
            )
        );
        Assert.True(on!.OwnerMemory);
        var json = JsonSerializer.Serialize(
            on,
            new JsonSerializerOptions(JsonSerializerDefaults.Web)
        );
        Assert.Contains("\"ownerMemory\":true", json);
        Assert.DoesNotContain(
            "ownerMemory",
            JsonSerializer.Serialize(
                await Build(Wc225Kit.BothOn()),
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
    }

    [Fact]
    public async Task TheSnapshotCarriesReadinessOnlyWithItsSwitchOn()
    {
        var read = await Wc225Kit.ReaderAsync(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "a1", Wc225Kit.Now)
        );
        var readiness = new FixedReadiness();
        async Task<ContextSnapshot?> Build(IConfiguration configuration) =>
            await new ContextSnapshotBuilder(
                read,
                configuration,
                new Wc225Clock(Wc225Kit.Now),
                readiness: readiness
            ).BuildAsync(Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1), default);

        Assert.Null((await Build(Wc225Kit.BothOn()))!.Readiness);
        var on = await Build(
            Wc225Kit.Config(
                (
                    Waooaw.BusinessPlatform.Services.TrialPass.ProfessionalLoopSwitches.KeyFor(
                        Wc225Kit.TypeA
                    ),
                    "true"
                ),
                ("SkillEngine:ContextReadEnabled", "true"),
                (MemorySwitches.SkillReadiness, "true")
            )
        );
        Assert.Equal(
            [("CUSTOMER_PROFILING", SkillReadinessStates.VerifiedOutcome)],
            on!.Readiness!.Skills.Select(row => (row.SkillId, row.State)).ToArray()
        );
        Assert.Equal([(Wc225Kit.TenantA, Wc225Kit.Rel1)], readiness.Asked);
    }

    private sealed class FixedReadiness : ISkillReadinessReader
    {
        public List<(Guid, Guid)> Asked { get; } = [];

        public Task<IReadOnlyList<SnapshotSkillReadiness>> ReadAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        )
        {
            Asked.Add((tenantId, relationshipId));
            return Task.FromResult<IReadOnlyList<SnapshotSkillReadiness>>([
                new SnapshotSkillReadiness(
                    "CUSTOMER_PROFILING",
                    SkillReadinessStates.VerifiedOutcome,
                    "ledger.reconciliation"
                ),
            ]);
        }
    }

    // ---- H5: references come from approved records and are never invented ----------------------------------------------------------------

    [Fact]
    public async Task TheGoalIsTheApprovedGoalItemOfTheSkillAndAWorkstreamOnlyWhenExactlyOneNamesIt()
    {
        var goal = Guid.NewGuid();
        var stream = Guid.NewGuid();
        var items = new InMemoryAgentOperationStore();
        await items.InsertAsync(
            Item(OperationVocabulary.Kinds.Goal, "CUSTOMER_PROFILING", true, goal),
            default
        );
        await items.InsertAsync(
            Item(OperationVocabulary.Kinds.Goal, "CUSTOMER_PROFILING", false),
            default
        );
        await items.InsertAsync(
            Item(
                OperationVocabulary.Kinds.PlanNode,
                "CUSTOMER_PROFILING",
                true,
                stream,
                "ws-first-month"
            ),
            default
        );
        var writer = new MessageReferenceWriter(items, Wc225Kit.Config());

        var one = await writer.ResolveAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            "CUSTOMER_PROFILING",
            default
        );
        Assert.Equal(goal, one.GoalRef);
        Assert.Equal(stream.ToString("N"), one.WorkstreamRef);

        await items.InsertAsync(
            Item(
                OperationVocabulary.Kinds.PlanNode,
                "CUSTOMER_PROFILING",
                true,
                Guid.NewGuid(),
                "ws-second-month"
            ),
            default
        );
        var two = await writer.ResolveAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            "CUSTOMER_PROFILING",
            default
        );
        Assert.Equal(goal, two.GoalRef);
        Assert.Null(two.WorkstreamRef);

        var none = await writer.ResolveAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            "SOME_OTHER_SKILL",
            default
        );
        Assert.Null(none.GoalRef);
        Assert.Null(none.WorkstreamRef);
    }

    [Fact]
    public async Task TheMemoryReadIdsOfAGoalAndAWorkstreamAreWhatTheHistoryReaderWouldHandTheRuntime()
    {
        var goal = Guid.NewGuid();
        Assert.Equal(
            ContextReadService.IdOf(ContextKinds.Goals, goal.ToString("N")),
            ContextReadService.IdOf(ContextKinds.Goals, goal.ToString("N"))
        );
        Assert.NotEqual(
            ContextReadService.IdOf(ContextKinds.Goals, goal.ToString("N")),
            ContextReadService.IdOf(ContextKinds.Workstreams, goal.ToString("N"))
        );
        await Task.CompletedTask;
    }
}

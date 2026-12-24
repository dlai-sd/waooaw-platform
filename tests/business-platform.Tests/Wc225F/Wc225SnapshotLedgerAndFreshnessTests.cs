// Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §Story 6 (complete authorised context: lessons, corrections, freshness)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc225SnapshotLedgerAndFreshnessTests
{
    private sealed class NoGoals : IGoalBaselineSource
    {
        public Task<GoalBaseline?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            string skillId,
            CancellationToken ct
        ) => Task.FromResult<GoalBaseline?>(null);
    }

    private static async Task SeedLessonAsync(
        InMemoryLedgerStore store,
        Guid tenant,
        Guid relationship,
        string name,
        string derivation,
        DateTimeOffset at
    )
    {
        var scope = new LedgerScope(tenant, relationship);
        await store.AddResultAsync(
            scope,
            new ResultRecord(
                $"rs_{name}",
                $"ev_{name}",
                1,
                "m",
                1m,
                "u",
                at,
                "platform",
                "w",
                "e",
                derivation,
                false,
                at
            ),
            default
        );
        await store.AddReconciliationAsync(
            scope,
            new ReconciliationRecord($"rc_{name}", "pr", $"rs_{name}", true, 0m, at),
            default
        );
        await store.AddLessonAsync(
            scope,
            new LessonRecord(
                $"ls_{name}",
                "SKILL_ONE",
                $"line {name}",
                null,
                null,
                $"rc_{name}",
                at
            ),
            default
        );
    }

    private static async Task<ContextSnapshotBuilder> BuilderAsync(
        InMemoryLedgerStore store,
        bool ledgerOn
    )
    {
        var read = await Wc225Kit.ReaderAsync(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "fact_a", Wc225Kit.Now)
        );
        var ledger = new ImprovementLedgerService(
            store,
            new NoGoals(),
            new Wc225SilentDenials(),
            new Wc225Clock(Wc225Kit.Now)
        );
        var configuration = Wc225Kit.Config(
            (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
            ("SkillEngine:ContextReadEnabled", "true"),
            ("SkillEngine:ImprovementLedgerEnabled", ledgerOn ? "true" : "false")
        );
        return new ContextSnapshotBuilder(
            read,
            configuration,
            new Wc225Clock(Wc225Kit.Now),
            null,
            ledger
        );
    }

    [Fact]
    public async Task LessonsAreIncludedOnlyWithTheLedgerSwitchOn()
    {
        var store = new InMemoryLedgerStore();
        await SeedLessonAsync(
            store,
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            "one",
            ResultDerivations.Independent,
            Wc225Kit.Now
        );
        var mandate = Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);

        Assert.Null(
            (await (await BuilderAsync(store, false)).BuildAsync(mandate, default))!.Ledger
        );
        var on = (await (await BuilderAsync(store, true)).BuildAsync(mandate, default))!.Ledger;

        var lesson = Assert.Single(on!.Lessons);
        Assert.Equal(
            ("ls_one", "line one", "SKILL_ONE", "rc_one", "INDEPENDENT"),
            (lesson.LessonId, lesson.Line, lesson.Skill, lesson.EvidenceRef, lesson.Derivation)
        );
        Assert.Equal(Wc225Kit.Now, on.GeneratedAt);
    }

    [Fact]
    public async Task OnlyIndependentLessonsOfThisRelationshipAreIncluded()
    {
        var store = new InMemoryLedgerStore();
        await SeedLessonAsync(
            store,
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            "mine",
            ResultDerivations.Independent,
            Wc225Kit.Now
        );
        await SeedLessonAsync(
            store,
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            "stated",
            ResultDerivations.AgentStated,
            Wc225Kit.Now
        );
        await SeedLessonAsync(
            store,
            Wc225Kit.TenantA,
            Wc225Kit.Rel2,
            "other",
            ResultDerivations.Independent,
            Wc225Kit.Now
        );
        await SeedLessonAsync(
            store,
            Wc225Kit.TenantB,
            Wc225Kit.Rel1,
            "foreign",
            ResultDerivations.Independent,
            Wc225Kit.Now
        );

        var snapshot = await (await BuilderAsync(store, true)).BuildAsync(
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
            default
        );

        Assert.Equal(["ls_mine"], snapshot!.Ledger!.Lessons.Select(lesson => lesson.LessonId));
    }

    private static ContextEntry SizedFact(
        string id,
        string title,
        string provenance,
        string text,
        DateTimeOffset at
    ) =>
        new(
            id,
            "facts",
            title,
            JsonSerializer.SerializeToElement(new { text }),
            provenance,
            "src",
            null,
            "RECORDED",
            at,
            new ContextRetention(null, "r")
        );

    private static ContextReadResult Facts(params ContextEntry[] entries) =>
        new(new Dictionary<string, IReadOnlyList<ContextEntry>> { ["facts"] = entries }, 0);

    [Fact]
    public void TheSizeBoundCoversTheWholeSnapshotIncludingTheLedger()
    {
        var lessons = Enumerable
            .Range(0, ContextSnapshotBuilder.MaximumLessons)
            .Select(index => new SnapshotLesson(
                $"ls_{index}",
                new string('l', 900),
                "skill",
                $"rec_{index}",
                ResultDerivations.Independent
            ))
            .ToArray();
        var ledger = new SnapshotLedger(lessons, Wc225Kit.Now);
        var facts = Enumerable
            .Range(0, 40)
            .Select(index =>
                SizedFact(
                    $"f{index}",
                    $"k{index:D2}",
                    ContextProvenance.Said,
                    new string('v', 300),
                    Wc225Kit.Now.AddMinutes(-index)
                )
            )
            .ToArray();

        var snapshot = ContextSnapshotBuilder.Bound(Facts(facts), Wc225Kit.Now, ledger);

        Assert.True(snapshot.Truncated);
        Assert.True(
            JsonSerializer
                .SerializeToUtf8Bytes(
                    snapshot,
                    new JsonSerializerOptions(JsonSerializerDefaults.Web)
                )
                .Length <= ContextSnapshotBuilder.MaximumBytes
        );
        Assert.NotNull(snapshot.Ledger);
    }

    [Fact]
    public void ALedgerThatAloneExceedsTheBoundLosesItsOldestLessonsNotTheBound()
    {
        var lessons = Enumerable
            .Range(0, ContextSnapshotBuilder.MaximumLessons)
            .Select(index => new SnapshotLesson(
                $"ls_{index}",
                new string('l', 2000),
                "skill",
                null,
                ResultDerivations.Independent
            ))
            .ToArray();

        var snapshot = ContextSnapshotBuilder.Bound(
            Facts(),
            Wc225Kit.Now,
            new SnapshotLedger(lessons, Wc225Kit.Now)
        );

        Assert.True(
            JsonSerializer
                .SerializeToUtf8Bytes(
                    snapshot,
                    new JsonSerializerOptions(JsonSerializerDefaults.Web)
                )
                .Length <= ContextSnapshotBuilder.MaximumBytes
        );
        Assert.Equal("ls_0", snapshot.Ledger!.Lessons[0].LessonId);
    }

    [Fact]
    public void ProvenancePrecedenceFollowsSd17OwnerSaidObservedInferred()
    {
        var at = Wc225Kit.Now.AddDays(-2);
        var later = Wc225Kit.Now.AddDays(-1);
        var snapshot = ContextSnapshotBuilder.Bound(
            Facts(
                SizedFact("said", "a", ContextProvenance.Said, "1", at),
                SizedFact("observed", "a", ContextProvenance.Observed, "2", later),
                SizedFact("observed-first", "b", ContextProvenance.Observed, "1", at),
                SizedFact("said-later", "b", ContextProvenance.Said, "2", later),
                SizedFact("inferred", "c", "INFERRED", "1", at),
                SizedFact("observed-over", "c", ContextProvenance.Observed, "2", later)
            ),
            Wc225Kit.Now
        );

        var facts = snapshot.Kinds["facts"].ToDictionary(entry => entry.Id);
        Assert.Equal("RECORDED", facts["said"].State); // a later Observed does not supersede an earlier Said
        Assert.Equal("SUPERSEDED", facts["observed-first"].State); // a later Said does supersede an earlier Observed
        Assert.Equal("SUPERSEDED", facts["inferred"].State);
    }

    [Fact]
    public void AnOwnerCorrectionKeepsTheEarlierValueFlaggedAndThePairSurvivesTruncation()
    {
        JsonElement Value(string text) => JsonSerializer.SerializeToElement(new { text });
        ContextEntry Fact(
            string id,
            string title,
            string provenance,
            string text,
            DateTimeOffset at
        ) =>
            new(
                id,
                "facts",
                title,
                Value(text),
                provenance,
                "src",
                null,
                "RECORDED",
                at,
                new ContextRetention(null, "r")
            );
        var old = Wc225Kit.Now.AddDays(-30);
        var entries = new List<ContextEntry>
        {
            Fact("said", "opening_hours", ContextProvenance.Said, "9 to 5", old),
            Fact(
                "owner",
                "opening_hours",
                ContextProvenance.Owner,
                "10 to 6",
                Wc225Kit.Now.AddDays(-1)
            ),
        };
        entries.AddRange(
            Enumerable
                .Range(0, ContextSnapshotBuilder.MaximumEntries)
                .Select(index =>
                    Fact(
                        $"f{index}",
                        $"other_{index:D3}",
                        ContextProvenance.Said,
                        "x",
                        Wc225Kit.Now.AddMinutes(-index)
                    )
                )
        );
        var result = new ContextReadResult(
            new Dictionary<string, IReadOnlyList<ContextEntry>> { ["facts"] = entries },
            0
        );

        var snapshot = ContextSnapshotBuilder.Bound(result, Wc225Kit.Now);

        Assert.True(snapshot.Truncated);
        var facts = snapshot.Kinds["facts"];
        Assert.Equal("SUPERSEDED", facts.Single(entry => entry.Id == "said").State);
        Assert.Equal("RECORDED", facts.Single(entry => entry.Id == "owner").State);
        Assert.All(facts, entry => Assert.NotNull(entry.ObservedAt));
    }

    [Fact]
    public async Task TheSnapshotCarriesItsFreshnessWindow()
    {
        var snapshot = await (await BuilderAsync(new InMemoryLedgerStore(), false)).BuildAsync(
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
            default
        );

        Assert.Equal(Wc225Kit.Now, snapshot!.GeneratedAt);
        Assert.Equal(
            (int)BillingReasoningReservations.Lifetime.TotalSeconds,
            snapshot.MaxAgeSeconds
        );
        Assert.Contains(
            "\"maxAgeSeconds\":300",
            JsonSerializer.Serialize(
                snapshot,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
        Assert.All(
            snapshot.Kinds.Values.SelectMany(list => list),
            entry => Assert.NotNull(entry.ObservedAt)
        );
    }
}

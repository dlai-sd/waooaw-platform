// Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §Story 6 (dispatch context snapshot, inherited gap 1)
// Constitutional basis: C-059 (Implementation Traceability)

using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc225ContextSnapshotTests
{
    private static ContextSnapshotBuilder Builder(
        ContextReadService read,
        params (string Key, string Value)[] switches
    ) => new(read, Wc225Kit.Config(switches), new Wc225Clock(Wc225Kit.Now));

    [Theory]
    [InlineData(false, true)]
    [InlineData(true, false)]
    [InlineData(false, false)]
    public async Task EitherSwitchOffMeansNoSnapshot(bool loop, bool context)
    {
        var read = await Wc225Kit.ReaderAsync(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "a1", Wc225Kit.Now)
        );
        var builder = Builder(
            read,
            (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), loop ? "true" : "false"),
            ("SkillEngine:ContextReadEnabled", context ? "true" : "false")
        );

        Assert.Null(
            await builder.BuildAsync(Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1), default)
        );
    }

    [Fact]
    public async Task BothSwitchesOnGivesAScopedSnapshotOfTheFiveKinds()
    {
        var read = await Wc225Kit.ReaderAsync(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "mine", Wc225Kit.Now),
            (Wc225Kit.TenantA, Wc225Kit.Rel2, "other", Wc225Kit.Now)
        );
        var builder = new ContextSnapshotBuilder(
            read,
            Wc225Kit.BothOn(),
            new Wc225Clock(Wc225Kit.Now)
        );

        var snapshot = await builder.BuildAsync(
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
            default
        );

        Assert.NotNull(snapshot);
        Assert.False(snapshot.Truncated);
        Assert.Equal(Wc225Kit.Now, snapshot.GeneratedAt);
        Assert.Equal(
            new[] { "facts", "profile", "goals", "approved_offers", "workstreams" }.OrderBy(kind =>
                kind
            ),
            snapshot.Kinds.Keys.OrderBy(kind => kind)
        );
        Assert.Equal(["mine"], snapshot.Kinds["facts"].Select(entry => entry.Title));
    }

    [Fact]
    public async Task AnOversizedSnapshotDropsTheOldestEntriesFirstAndSaysSo()
    {
        var facts = Enumerable
            .Range(0, ContextSnapshotBuilder.MaximumEntries + 10)
            .Select(index =>
                (
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel1,
                    $"fact_{index:D3}",
                    Wc225Kit.Now.AddMinutes(-index)
                )
            )
            .ToArray();
        var read = await Wc225Kit.ReaderAsync(facts);
        var builder = new ContextSnapshotBuilder(
            read,
            Wc225Kit.BothOn(),
            new Wc225Clock(Wc225Kit.Now)
        );

        var snapshot = await builder.BuildAsync(
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
            default
        );

        Assert.True(snapshot!.Truncated);
        var kept = snapshot.Kinds["facts"].Select(entry => entry.Title).ToArray();
        Assert.True(kept.Length <= ContextSnapshotBuilder.MaximumEntries);
        Assert.Contains("fact_000", kept);
        Assert.DoesNotContain($"fact_{ContextSnapshotBuilder.MaximumEntries + 9:D3}", kept);
    }
}

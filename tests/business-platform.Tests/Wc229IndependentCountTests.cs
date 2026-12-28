// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6 (WC229-R046)
// Authored with the implementation; executed in the consolidated verification phase.

using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229IndependentCountTests
{
    private static readonly DateTimeOffset T = new(2026, 12, 1, 0, 0, 0, TimeSpan.Zero);

    private static AppliedWindow Window(int startDay, int endDay, int? revision = 1) =>
        new(10m, T.AddDays(startDay), T.AddDays(endDay), revision);

    private static LessonApplicationEvidence Application(
        string? population,
        params AppliedWindow[] later
    ) =>
        new(
            "run-1:1",
            T,
            "goal_a",
            1,
            "weekly_enquiries",
            "enquiries",
            population!,
            Window(0, 7),
            [],
            later
        );

    [Fact]
    public void OnlyNonOverlappingWindowsOfTheSameRevisionCountAndOverlapCountsOnce()
    {
        var count = ContextSnapshotBuilder.IndependentCount([
            Application("all customers", Window(7, 14), Window(10, 17), Window(14, 21)),
        ]);

        Assert.Equal(3, count); // baseline 0-7, 7-14, 14-21; the 10-17 window observes the same weeks as 7-14
    }

    [Fact]
    public void AnApplicationThatCannotEstablishIndependenceGivesNoCountNeverZeroOrOne()
    {
        Assert.Null(ContextSnapshotBuilder.IndependentCount([Application(null, Window(7, 14))]));
        Assert.Null(ContextSnapshotBuilder.IndependentCount([]));
        Assert.Equal(
            1,
            ContextSnapshotBuilder.IndependentCount([
                Application("all customers", Window(7, 14, revision: 2)),
            ]) // a window of another goal revision is not evidence for this one
        );
    }
}

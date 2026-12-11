// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §4 K6, §11 (WC216-R041)
// Constitutional basis: C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>The two scheduler events are closed reasons with their own plain sentence in all three languages.</summary>
public sealed class Wc216TimelineReasonsTests
{
    [Theory]
    [InlineData(TimelineStates.Approved, TimelineReasons.ScheduleMoved)]
    [InlineData(TimelineStates.Failed, TimelineReasons.ExecutionSlipped)]
    public void TheSchedulerReasonsAreClosedAndSpokenInHindiAndMarathi(string state, string reason)
    {
        Assert.Contains(reason, TimelineReasons.All);
        var generic = RealWorkSentences.Compose(AlertBodyComposer.Hindi, state, null);
        var hindi = RealWorkSentences.Compose(AlertBodyComposer.Hindi, state, reason);
        var marathi = RealWorkSentences.Compose(AlertBodyComposer.Marathi, state, reason);

        Assert.NotEqual(generic, hindi);
        Assert.NotEqual(hindi, marathi);
        Assert.DoesNotContain(reason, hindi);
        Assert.DoesNotContain(reason, marathi);
    }
}

// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.6, P6.9 (WC229-R044, R051; CT-F29, EM1-P6.9-7: unavailable capabilities are disclosed in plain words before hire)
// Authored with the implementation; executed in the consolidated verification phase.

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229CapabilityDisclosureTests
{
    private static ProfessionalDisclosure Disclosure(string? executors)
    {
        var environment = new Mock<IHostEnvironment>();
        environment.SetupGet(item => item.ContentRootPath).Returns(AppContext.BaseDirectory);
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                executors is null
                    ? []
                    :
                    [
                        new KeyValuePair<string, string?>(
                            "Capabilities:AvailableExecutors",
                            executors
                        ),
                    ]
            )
            .Build();
        var catalog = new ProfessionalCatalog(environment.Object, null, configuration);
        return catalog.Browse(null, null).First(item => item.Skills.Count > 0);
    }

    [Fact]
    public void ACapabilityWithoutItsExecutorIsDisclosedAsNotAvailableYetWithWhatExistsAndNoPriceOrDate()
    {
        var lines = Disclosure(null)
            .Limitations.Where(line => line.Contains("not available yet"))
            .ToArray();

        Assert.Contains(lines, line => line.StartsWith("Short video production"));
        Assert.All(lines, line => Assert.DoesNotContain("₹", line));
        Assert.All(
            lines,
            line => Assert.DoesNotContain("soon", line, StringComparison.OrdinalIgnoreCase)
        );
    }

    [Fact]
    public void WhenTheExecutorActuallyExistsTheCapabilityIsNoLongerDisclosedAsUnavailable()
    {
        var lines = Disclosure("short_video").Limitations;

        Assert.DoesNotContain(lines, line => line.StartsWith("Short video production"));
        Assert.Contains(lines, line => line.StartsWith("Voice-over production"));
    }
}

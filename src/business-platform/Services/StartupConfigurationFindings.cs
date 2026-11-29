// Implements: work-contracts/WC-181 draft R004 (an unconfigured dependency is never silent)
// constitutional_basis: C-005, C-049, C-059, ADR-058

using Microsoft.Extensions.DependencyInjection;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// Finds the dependencies that fell back to their "unconfigured" implementation, so an environment that is missing a
/// setting says so at startup instead of answering "nothing" to every request (WC-181 R001 hid this for a whole release).
/// </summary>
public static class StartupConfigurationFindings
{
    private const string UnconfiguredPrefix = "Unconfigured";

    public static IReadOnlyList<string> UnconfiguredDependencies(IServiceCollection services) =>
        services
            .Where(descriptor =>
                descriptor.ImplementationType?.Name.StartsWith(
                    UnconfiguredPrefix,
                    StringComparison.Ordinal
                ) == true
            )
            .Select(descriptor => descriptor.ServiceType.Name)
            .Distinct(StringComparer.Ordinal)
            .Order(StringComparer.Ordinal)
            .ToList();

    public static void Log(IReadOnlyList<string> dependencies, ILogger logger)
    {
        foreach (var dependency in dependencies)
            logger.LogWarning(
                "configuration_gap dependency={Dependency} state=unconfigured; its setting is missing in this environment and it answers nothing until it is set",
                dependency
            );
    }
}

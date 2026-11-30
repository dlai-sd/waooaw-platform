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

    public const string EmploymentBaseUrlSetting = "AgentAdapters:EmploymentBaseUrl";

    /// <summary>
    /// ADR-059 A.8: a cloud environment offers Trial and Hire, so a missing or malformed employment address is a
    /// deterministic configuration error and stops start-up. It names the setting, never a value. An address whose
    /// peer is down is a runtime state (the owner link reads Unavailable) and never reaches this check.
    /// </summary>
    public static void RequireEmploymentAddress(bool offersTrialOrHire, string? employmentBaseUrl)
    {
        // Private owner clients require HTTPS, so any other scheme can never work in a cloud environment.
        if (
            !offersTrialOrHire
            || (
                Uri.TryCreate(employmentBaseUrl, UriKind.Absolute, out var address)
                && address.Scheme == Uri.UriSchemeHttps
            )
        )
            return;
        throw new InvalidOperationException(
            $"configuration_error: the required setting {EmploymentBaseUrlSetting} (environment variable AgentAdapters__EmploymentBaseUrl) is missing or is not an absolute https URI. "
                + "This environment offers Trial and Hire, which need the domain adapter's employment address, so start-up is refused."
        );
    }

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

    // ADR-058: voice is an optional modality; its absence disables only voice, so it is reported but never as a warning.
    private static readonly HashSet<string> OptionalDependencies =
    [
        "IVoiceMediaGateway",
        "IVoiceTranscriptionGateway",
    ];

    public static void Log(IReadOnlyList<string> dependencies, ILogger logger)
    {
        foreach (var dependency in dependencies)
            logger.Log(
                OptionalDependencies.Contains(dependency) ? LogLevel.Information : LogLevel.Warning,
                "configuration_gap dependency={Dependency} state=unconfigured; its setting is missing in this environment and it answers nothing until it is set",
                dependency
            );
    }
}

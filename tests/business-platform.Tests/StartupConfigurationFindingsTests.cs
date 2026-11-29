// Implements: work-contracts/WC-181 draft R004
// constitutional_basis: C-005, C-049, C-059

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class StartupConfigurationFindingsTests
{
    [Fact]
    public void ADependencyThatFellBackToItsUnconfiguredVersionIsNamedAtStartup()
    {
        // The Demo case: no employment base URL, so the manifest source is the unconfigured one.
        var services = new ServiceCollection();
        services.AddSingleton<
            IAdmittedExperienceManifestSource,
            UnconfiguredAdmittedExperienceManifestSource
        >();
        services.AddSingleton<IWorkbenchCommercialReader, UnconfiguredWorkbenchCommercialReader>();

        var found = StartupConfigurationFindings.UnconfiguredDependencies(services);

        Assert.Equal(["IAdmittedExperienceManifestSource", "IWorkbenchCommercialReader"], found);
    }

    [Fact]
    public void AConfiguredDependencyIsNotReportedAndEachGapIsLoggedOnceAsAWarning()
    {
        var services = new ServiceCollection();
        services.AddSingleton<IAdmittedExperienceManifestSource, ConfiguredSource>();
        var logger = new Capture();

        StartupConfigurationFindings.Log(
            StartupConfigurationFindings.UnconfiguredDependencies(services),
            logger
        );
        Assert.Empty(logger.Warnings);

        StartupConfigurationFindings.Log(["IAdmittedExperienceManifestSource"], logger);
        var warning = Assert.Single(logger.Warnings);
        Assert.Contains("configuration_gap", warning);
        Assert.Contains("IAdmittedExperienceManifestSource", warning);
    }

    private sealed class ConfiguredSource : IAdmittedExperienceManifestSource
    {
        public Task<System.Text.Json.JsonDocument?> GetAsync(
            AdmittedManifestRequest request,
            CancellationToken ct
        ) => Task.FromResult<System.Text.Json.JsonDocument?>(null);
    }

    private sealed class Capture : ILogger
    {
        public List<string> Warnings { get; } = [];

        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => true;

        public void Log<TState>(
            LogLevel logLevel,
            EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        )
        {
            if (logLevel == LogLevel.Warning)
                Warnings.Add(formatter(state, exception));
        }
    }
}

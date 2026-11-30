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

    [Fact]
    public void AnOptionalVoiceGatewayIsReportedAtInformationNotAsAWarning()
    {
        // WC-182 D5: Demo has no voice address by design (ADR-058), so these two must not appear as warnings.
        var logger = new Capture();

        StartupConfigurationFindings.Log(
            [
                "IVoiceMediaGateway",
                "IVoiceTranscriptionGateway",
                "IAdmittedExperienceManifestSource",
            ],
            logger
        );

        Assert.Equal(2, logger.Informations.Count);
        Assert.All(logger.Informations, line => Assert.Contains("Voice", line));
        var warning = Assert.Single(logger.Warnings);
        Assert.Contains("IAdmittedExperienceManifestSource", warning);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("not-a-uri-leaked-value")]
    [InlineData("/relative/leaked-value")]
    [InlineData("http://ca-demo-dma:8444")]
    public void ACloudEnvironmentWithoutAUsableEmploymentAddressStopsStartupNamingTheSettingNotAValue(
        string? configured
    )
    {
        var error = Assert.Throws<InvalidOperationException>(() =>
            StartupConfigurationFindings.RequireEmploymentAddress(true, configured)
        );

        Assert.Contains("AgentAdapters:EmploymentBaseUrl", error.Message);
        Assert.Contains("AgentAdapters__EmploymentBaseUrl", error.Message);
        Assert.DoesNotContain("leaked-value", error.Message);
        Assert.DoesNotContain("ca-demo-dma", error.Message);
    }

    [Theory]
    [InlineData(true, "https://ca-demo-dma:8444")]
    [InlineData(false, null)]
    [InlineData(false, "")]
    [InlineData(false, "http://localhost:8444")]
    public void AnAddressThatIsPresentOrAnEnvironmentThatOffersNoTrialStartsAsBefore(
        bool cloud,
        string? configured
    )
    {
        // Whether the peer answers is a runtime state (the owner link reads Unavailable), never a startup check.
        StartupConfigurationFindings.RequireEmploymentAddress(cloud, configured);
    }

    [Fact]
    public void ASourceRegisteredThroughAFactoryIsNotMistakenForAnUnconfiguredOne()
    {
        var services = new ServiceCollection();
        services.AddSingleton<IAdmittedExperienceManifestSource>(_ => new ConfiguredSource());

        Assert.Empty(StartupConfigurationFindings.UnconfiguredDependencies(services));
    }

    private sealed class ConfiguredSource : IAdmittedExperienceManifestSource
    {
        public Task<System.Text.Json.JsonDocument?> GetAsync(
            AdmittedManifestRequest request,
            CancellationToken ct
        ) => Task.FromResult<System.Text.Json.JsonDocument?>(null);

        public Task<AdmittedManifestResult> ReadAsync(
            AdmittedManifestRequest request,
            CancellationToken ct
        ) => Task.FromResult(AdmittedManifestResult.Unavailable);
    }

    private sealed class Capture : ILogger
    {
        public List<string> Warnings { get; } = [];
        public List<string> Informations { get; } = [];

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
            else if (logLevel == LogLevel.Information)
                Informations.Add(formatter(state, exception));
        }
    }
}

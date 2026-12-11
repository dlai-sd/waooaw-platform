// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: registration and the configuration overlay, package F)
// Constitutional basis: C-023, C-059, C-063, FD-24

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services;

namespace Waooaw.BusinessPlatform.Services.FounderSwitches;

/// <summary>
/// Wires the Founder's runtime switches. The overlay changes nothing until a Founder writes a value: with no row the settings value
/// applies, so every switch stays at its default (off) and a failed read leaves the settings values in place.
/// </summary>
public static class Wc219FRegistration
{
    public const string ConnectionName = "EmploymentRelationship";

    /// <summary>The connection string both the overlay and the store use; null when none is configured (nothing is overlaid).</summary>
    public static string? ConnectionOf(IConfiguration configuration) =>
        configuration.GetConnectionString(ConnectionName)
        ?? configuration.GetConnectionString("DefaultConnection");

    /// <summary>
    /// Adds the runtime overlay above every other configuration source, so a Founder value wins over the settings value for the keys it
    /// maps to and reloads every fifteen seconds. Call it after the other sources are added (right after <c>CreateBuilder</c>).
    /// </summary>
    public static ConfigurationManager AddRuntimeSwitchOverlay(
        this ConfigurationManager configuration,
        ILogger? logger = null
    )
    {
        if (ConnectionOf(configuration) is not { } connection)
            return configuration;
        var store = new PostgresPlatformSwitchStore(connection);
        var environment =
            configuration["FounderSwitches:Environment"]
            ?? configuration["EmploymentReadiness:Environment"]
            ?? configuration["ASPNETCORE_ENVIRONMENT"]
            ?? string.Empty;
        ((IConfigurationBuilder)configuration).Add(
            new RuntimeSwitchConfigurationSource(
                store.ListOverridesAsync,
                environment,
                RuntimeSwitchConfigurationSource.DefaultInterval,
                logger
            )
        );
        return configuration;
    }

    public static IServiceCollection AddWc219FounderSwitches(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton<IPlatformSwitchStore>(_ =>
            ConnectionOf(configuration) is { } connection
                ? new PostgresPlatformSwitchStore(connection)
                : new InMemoryPlatformSwitchStore()
        );
        services.TryAddSingleton<ISwitchNeedsProbe>(provider =>
            provider.GetService<IProviderCredentialResolver>() is { } resolver
                ? new ProviderRegistrySwitchNeedsProbe(resolver)
                : new UnreadableSwitchNeedsProbe()
        );
        services.TryAddSingleton(provider => new FounderSwitchService(
            provider.GetRequiredService<IPlatformSwitchStore>(),
            provider.GetRequiredService<ISwitchNeedsProbe>(),
            provider.GetRequiredService<IConfiguration>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System
        ));
        return services;
    }
}

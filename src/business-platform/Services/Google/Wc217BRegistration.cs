// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H7 and architecture/reference/components/dma-executors-pack.md §3 (WC217-R027 to WC217-R045)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Google;

public static class Wc217BRegistration
{
    /// <summary>
    /// Registers the Google connector family and the Business Profile executor. Every behaviour is off by default
    /// (<c>Google:CustodyDecided</c>, <c>Publication:Enabled</c>, <c>GbpExecutor:Enabled</c>), the live Google clients are not wired, and
    /// the owner acts default to none, so nothing reaches Google until each is supplied. The pre-flight chain, intent store and sandbox
    /// guard come from the publication registration.
    /// </summary>
    public static IServiceCollection AddWc217B(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(GoogleOptions.From(configuration));
        services.TryAddSingleton(TimeProvider.System);
        services.TryAddSingleton<IGoogleConnectionStore, InMemoryGoogleConnectionStore>();
        services.TryAddSingleton<IGoogleOAuthClient, UnconfiguredGoogleOAuthClient>();
        services.TryAddSingleton<IGoogleBusinessClient, UnconfiguredGoogleBusinessClient>();
        services.TryAddSingleton<IGoogleBusinessReader>(provider =>
            provider.GetRequiredService<IGoogleBusinessClient>()
        );
        services.TryAddSingleton<IGbpOwnerActs, DenyAllGbpOwnerActs>();
        services.TryAddSingleton<IGbpOwnerNotifier, LoggingGbpOwnerNotifier>();
        services.TryAddSingleton<IGoogleDerivedStore, InMemoryGoogleDerivedStore>();
        services.TryAddSingleton<IGbpDelay, TimeProviderGbpDelay>();
        services.TryAddSingleton<GbpWritePacer>();
        services.TryAddSingleton<GoogleConnectionService>();
        services.TryAddSingleton<IGoogleConnectionService>(provider =>
            provider.GetRequiredService<GoogleConnectionService>()
        );
        services.TryAddSingleton<IGoogleProfileConnection>(provider =>
            provider.GetRequiredService<GoogleConnectionService>()
        );
        services.TryAddSingleton<IGoogleProviderConnections, GoogleProviderConnections>();
        services.TryAddEnumerable(
            ServiceDescriptor.Singleton<IFamilyPreflight, GbpFamilyPreflight>()
        );
        services.TryAddScoped<GbpExecutor>();
        services.TryAddSingleton<GbpReconciler>();
        return services;
    }
}

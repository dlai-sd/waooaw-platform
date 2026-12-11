// Implements: architecture/reference/components/dma-executors-pack.md §3.4, §3.6 and dma-group-n-owner-notifications-build-pack.md §5 N1 (WC-218 package I: the real owner acts, opt-in and owner notices of the Business Profile executor)
// Constitutional basis: C-001, C-023, C-041, C-059, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Google;

public static class Wc218IGoogleRegistration
{
    /// <summary>
    /// Replaces the fail-closed defaults of <c>AddWc217B</c> with the readers of the platform's own records. <c>Replace</c> makes these win
    /// whichever registration runs first. Nothing here switches anything on: the executor, the publication pipeline and the owner-alert
    /// declare path each keep their own off-by-default switch, and a source that is missing still reads as no act and no opt-in.
    /// </summary>
    public static IServiceCollection AddWc218Google(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton<IApprovedArtifactLinks, UnlinkedApprovedArtifactLinks>();
        services.Replace(
            ServiceDescriptor.Singleton<IActionPermissionReader>(provider =>
                provider.GetService<IRealWorkLedger>() is { } ledger
                    ? new LedgerActionPermissionReader(ledger)
                    : new UnavailableActionPermissionReader()
            )
        );
        services.TryAddScoped<ExecutorPermissionService>();
        services.TryAddSingleton<IOwnerAlertDeclarer, ScopedOwnerAlertDeclarer>();
        services.Replace(
            ServiceDescriptor.Singleton<IGbpOwnerActs>(provider => new LedgerGbpOwnerActs(
                provider.GetRequiredService<IServiceScopeFactory>(),
                provider.GetRequiredService<IApprovedArtifactLinks>(),
                provider.GetRequiredService<IActionPermissionReader>(),
                provider.GetService<ILogger<LedgerGbpOwnerActs>>()
            ))
        );
        services.Replace(
            ServiceDescriptor.Singleton<IGbpOwnerNotifier>(provider => new DeclaredGbpOwnerNotifier(
                provider.GetRequiredService<IOwnerAlertDeclarer>(),
                provider.GetService<ILogger<DeclaredGbpOwnerNotifier>>()
            ))
        );
        return services;
    }
}

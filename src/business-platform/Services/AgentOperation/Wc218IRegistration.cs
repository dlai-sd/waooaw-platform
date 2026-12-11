// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a (WC-218 package I: the registration of the run-context read)
// Constitutional basis: C-001, C-023, C-059, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>The scheduler's run-context read. The route answers only while <c>Scheduler:Enabled</c> is on (default off).</summary>
public static class Wc218IRunContextRegistration
{
    public static IServiceCollection AddWc218RunContext(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(SchedulerOptions.From(configuration));
        services.TryAddScoped<ISchedulerRunContext, SchedulerRunContext>();
        return services;
    }
}

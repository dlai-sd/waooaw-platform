// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9 (registration of the item-facts read; WC217-R200)
// Constitutional basis: C-001, C-023, C-059, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>The scheduler's item-facts read. The route answers only while <c>Scheduler:Enabled</c> is on (default off).</summary>
public static class Wc217GRegistration
{
    public static IServiceCollection AddWc217SchedulerItemFacts(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(SchedulerOptions.From(configuration));
        services.TryAddScoped<ISchedulerItemFacts, SchedulerItemFacts>();
        return services;
    }
}

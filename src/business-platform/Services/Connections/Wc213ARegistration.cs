// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4, §8 (WC213-R011, R017, R023)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Connections;

public static class Wc213ARegistration
{
    /// <summary>
    /// Registers the connection facts route, the connection events outbox and the termination purge. The events are written and
    /// delivered only while `SkillEngine:ConnectionEventsEnabled` is true; the transport to Professional Runtime is an
    /// <see cref="IConnectionEventSink"/> that is registered separately, and without one the rows wait in the outbox.
    /// </summary>
    public static IServiceCollection AddWc213A(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.AddSingleton(ConnectionEventOptions.From(configuration));
        services.AddSingleton<IProviderConnectionPurge>(provider =>
            (ProviderConnectionService)provider.GetRequiredService<IProviderConnectionService>()
        );
        // The transport is optional: without one the rows wait in the outbox, so it is resolved as an optional service.
        services.AddSingleton(provider => new ConnectionEventDispatcher(
            provider.GetRequiredService<IDbContextFactory<CustomerConnectionsDbContext>>(),
            provider.GetService<IConnectionEventSink>(),
            provider.GetRequiredService<ConnectionEventOptions>(),
            provider.GetRequiredService<ILogger<ConnectionEventDispatcher>>()
        ));
        services.AddHostedService<ConnectionEventDispatcherHostedService>();
        services.AddSingleton<IRelationshipConnectionsGate, WorkloadRelationshipConnectionsGate>();
        services.AddScoped<IRelationshipTenantCheck, EmploymentRelationshipTenantCheck>();
        services.AddScoped<RelationshipConnectionsService>();
        return services;
    }
}

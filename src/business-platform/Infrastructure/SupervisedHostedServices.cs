// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R006
// Constitutional basis: C-001, C-059

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace Waooaw.BusinessPlatform.Infrastructure;

/// <summary>
/// Runs a hosted service that may fail while a dependency is restarting, and starts it again after a pause. The host is configured to stop
/// when a background service throws; for the Temporal worker that turned a Temporal restart into a crash loop of the whole platform
/// (WC-221 R2-13 and the 2026-12-20 deployments), leaving customers' sends unresolved. This service never throws.
/// </summary>
public sealed class SupervisedHostedService(
    Func<IServiceProvider, IHostedService> create,
    IServiceProvider services,
    ILogger<SupervisedHostedService> logger,
    TimeSpan retryDelay
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        while (!stoppingToken.IsCancellationRequested)
        {
            IHostedService? inner = null;
            try
            {
                inner = create(services);
                await inner.StartAsync(stoppingToken);
                if (inner is BackgroundService { ExecuteTask: { } running })
                    await running;
                else
                    await Task.Delay(Timeout.Infinite, stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception error)
            {
                logger.LogWarning(
                    "Supervised service {Service} stopped with {Error}; starting it again in {Seconds} seconds",
                    inner?.GetType().Name ?? "(not created)",
                    error.GetType().Name,
                    retryDelay.TotalSeconds
                );
            }
            finally
            {
                if (inner is not null)
                {
                    try
                    {
                        await inner.StopAsync(CancellationToken.None);
                    }
                    catch (Exception)
                    {
                        // A service that never started has nothing to stop.
                    }
                }
            }
            try
            {
                await Task.Delay(retryDelay, stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
        }
    }
}

public static class SupervisedHostedServices
{
    private const string TemporalNamespace = "Temporalio.";

    /// <summary>Replaces each hosted service that Temporal's hosting package registered with a supervised one.</summary>
    public static IServiceCollection SuperviseTemporalWorkers(this IServiceCollection services) =>
        services.Supervise(
            descriptor =>
                (
                    descriptor.ImplementationType ?? descriptor.ImplementationInstance?.GetType()
                )?.FullName?.StartsWith(TemporalNamespace, StringComparison.Ordinal) == true,
            TimeSpan.FromSeconds(10)
        );

    public static IServiceCollection Supervise(
        this IServiceCollection services,
        Func<ServiceDescriptor, bool> select,
        TimeSpan retryDelay
    )
    {
        var chosen = services
            .Where(descriptor =>
                descriptor.ServiceType == typeof(IHostedService) && select(descriptor)
            )
            .ToList();
        foreach (var descriptor in chosen)
        {
            services.Remove(descriptor);
            var original = descriptor;
            services.AddSingleton<IHostedService>(provider => new SupervisedHostedService(
                scope =>
                    original.ImplementationInstance as IHostedService
                    ?? (
                        original.ImplementationFactory is { } factory
                            ? (IHostedService)factory(scope)
                            : (IHostedService)
                                ActivatorUtilities.CreateInstance(
                                    scope,
                                    original.ImplementationType!
                                )
                    ),
                provider,
                provider.GetRequiredService<ILogger<SupervisedHostedService>>(),
                retryDelay
            ));
        }
        return services;
    }
}

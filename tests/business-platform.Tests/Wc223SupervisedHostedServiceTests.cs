// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R006
// Constitutional basis: C-001, C-059

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Infrastructure;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>A worker that fails while Temporal restarts must be started again, and must never stop the host.</summary>
public sealed class Wc223SupervisedHostedServiceTests
{
    private sealed class FlakyWorker(int failures, Counter counter) : BackgroundService
    {
        protected override Task ExecuteAsync(CancellationToken stoppingToken)
        {
            counter.Starts++;
            if (counter.Starts <= failures)
                throw new InvalidOperationException("Temporal is restarting");
            counter.Running.TrySetResult();
            return Task.Delay(Timeout.Infinite, stoppingToken);
        }
    }

    private sealed class Counter
    {
        public int Starts;
        public TaskCompletionSource Running { get; } =
            new(TaskCreationOptions.RunContinuationsAsynchronously);
    }

    [Fact]
    public async Task A_worker_that_fails_twice_is_started_again_and_the_supervisor_never_throws()
    {
        var counter = new Counter();
        var supervisor = new SupervisedHostedService(
            _ => new FlakyWorker(2, counter),
            new ServiceCollection().BuildServiceProvider(),
            NullLogger<SupervisedHostedService>.Instance,
            TimeSpan.FromMilliseconds(10)
        );

        await supervisor.StartAsync(CancellationToken.None);
        await counter.Running.Task.WaitAsync(TimeSpan.FromSeconds(10));
        await supervisor.StopAsync(CancellationToken.None);

        Assert.Equal(3, counter.Starts);
        Assert.Null(supervisor.ExecuteTask?.Exception);
    }

    [Fact]
    public void Only_the_selected_hosted_services_are_replaced()
    {
        var services = new ServiceCollection();
        services.AddSingleton<IHostedService>(new FlakyWorker(0, new Counter()));
        services.AddSingleton<IHostedService, KeptService>();
        services.AddLogging();

        services.Supervise(
            descriptor => descriptor.ImplementationInstance is FlakyWorker,
            TimeSpan.FromSeconds(1)
        );

        var hosted = services.Where(d => d.ServiceType == typeof(IHostedService)).ToList();
        Assert.Equal(2, hosted.Count);
        Assert.Contains(hosted, d => d.ImplementationType == typeof(KeptService));
        Assert.DoesNotContain(hosted, d => d.ImplementationInstance is FlakyWorker);
    }

    private sealed class KeptService : IHostedService
    {
        public Task StartAsync(CancellationToken cancellationToken) => Task.CompletedTask;

        public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;
    }
}

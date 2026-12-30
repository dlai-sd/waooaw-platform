// Implements: work-contracts/WC-232-native-ai-customer-experience.md (owner notice for a standing finding)
// Constitutional basis: C-001, C-059

using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Services.Alerts;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class ScopedOwnerAlertDeclarerTests
{
    private sealed class Scopes(Func<IServiceScope> create) : IServiceScopeFactory
    {
        public int Created { get; private set; }

        public IServiceScope CreateScope()
        {
            Created++;
            return create();
        }
    }

    private static Task Declare(ScopedOwnerAlertDeclarer declarer, string signal) =>
        declarer.DeclareAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            signal,
            "standing:abc",
            Guid.NewGuid().ToString("D"),
            null,
            CancellationToken.None
        );

    [Fact]
    public async Task A_signal_the_policy_does_not_know_is_dropped_before_any_scope_is_opened()
    {
        var scopes = new Scopes(() => throw new InvalidOperationException("must not open"));

        await Declare(new ScopedOwnerAlertDeclarer(scopes), "NOT_A_SIGNAL");

        Assert.Equal(0, scopes.Created);
    }

    [Fact]
    public async Task A_notice_that_cannot_be_declared_never_stops_the_caller()
    {
        // The declare service is not registered, so resolving it fails inside the try: the notice is lost, the executor continues.
        var provider = new ServiceCollection().BuildServiceProvider();
        var scopes = new Scopes(() => provider.CreateScope());

        await Declare(new ScopedOwnerAlertDeclarer(scopes), AlertSignals.ApprovalsWaiting);

        Assert.Equal(1, scopes.Created);
    }

    [Fact]
    public async Task A_cancellation_is_never_swallowed_as_a_failed_notice()
    {
        var scopes = new Scopes(() => throw new OperationCanceledException());

        await Assert.ThrowsAsync<OperationCanceledException>(() =>
            Declare(new ScopedOwnerAlertDeclarer(scopes), AlertSignals.ApprovalsWaiting)
        );
    }
}

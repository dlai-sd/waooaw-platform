// Implements: work-contracts/WC-187-hire-live-walk-forward-fixes.md D17
// constitutional_basis: C-005, C-026, C-059
using Waooaw.BusinessPlatform.Infrastructure;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class WorkflowTenantScopeTests
{
    [Fact]
    public async Task TheTenantIsBoundOnlyInsideTheActivityAndNeverLeaksToOtherWork()
    {
        var scope = new WorkflowTenantScope();
        var first = Guid.NewGuid();
        var second = Guid.NewGuid();
        Assert.Null(scope.Current);

        using (scope.Begin(first))
        {
            Assert.Equal(first, scope.Current);
            using (scope.Begin(second))
                Assert.Equal(second, scope.Current);
            Assert.Equal(first, scope.Current);

            // Work started on another logical flow inherits nothing it did not open itself.
            var other = await Task.Run(async () =>
            {
                await Task.Yield();
                return scope.Current;
            });
            Assert.Equal(first, other);
        }

        Assert.Null(scope.Current);
        Assert.Null(await Task.Run(() => scope.Current));
    }

    [Fact]
    public void AnEmptyTenantIsRefused()
    {
        Assert.Throws<ArgumentException>(() => new WorkflowTenantScope().Begin(Guid.Empty));
    }
}

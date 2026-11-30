// Implements: work-contracts/WC-187-hire-live-walk-forward-fixes.md D17
// Constitutional basis: C-005, C-026, C-059
namespace Waooaw.BusinessPlatform.Infrastructure;

/// <summary>
/// A workflow activity runs on a worker thread with no HTTP request, so the tenant that row security needs cannot come
/// from the request. The activity opens this scope with the tenant of the exact work it was started for (the id is
/// part of the workflow's own signed input), and the database interceptor binds that tenant for the commands inside it.
/// Nothing outside the scope sees it, and it never overrides a tenant set by an HTTP request.
/// </summary>
public sealed class WorkflowTenantScope
{
    private readonly AsyncLocal<Guid?> _current = new();

    public Guid? Current => _current.Value;

    public IDisposable Begin(Guid tenantId)
    {
        if (tenantId == Guid.Empty)
            throw new ArgumentException("A workflow tenant is required.", nameof(tenantId));
        var previous = _current.Value;
        _current.Value = tenantId;
        return new Scope(this, previous);
    }

    private sealed class Scope(WorkflowTenantScope owner, Guid? previous) : IDisposable
    {
        public void Dispose() => owner._current.Value = previous;
    }
}

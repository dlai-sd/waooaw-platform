// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H7, §9 (WC217-R027, WC217-R029, WC217-R030)
// Constitutional basis: C-023, C-059, C-063

using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// The non-secret record of the one Google connection of a tenant. The refresh token is never here: it lives only in the vault under
/// <see cref="SecretName"/>.
/// </summary>
public sealed record GoogleConnectionRecord(
    Guid ConnectionId,
    Guid TenantId,
    string AccountId,
    string AccountName,
    IReadOnlyList<string> ScopeGroups,
    string Status,
    string SecretName,
    string SecretVersion,
    DateTimeOffset ConnectedAt,
    DateTimeOffset? LastVerifiedAt,
    DateTimeOffset? ExpiresAt,
    string? LastFailureCode,
    IReadOnlyList<GoogleLocationRef> Locations,
    Guid CreatedBy
);

/// <summary>One owner-started consent attempt: the state is kept as a hash and is consumed once.</summary>
public sealed record GoogleOAuthState(
    string StateHash,
    Guid TenantId,
    Guid ActorId,
    string ScopeGroup,
    DateTimeOffset CreatedAt,
    DateTimeOffset ExpiresAt
);

public interface IGoogleConnectionStore
{
    /// <summary>The tenant's Google connection that is not revoked, or null.</summary>
    Task<GoogleConnectionRecord?> FindActiveAsync(Guid tenantId, CancellationToken ct);

    Task SaveAsync(GoogleConnectionRecord record, CancellationToken ct);

    Task AddStateAsync(GoogleOAuthState state, CancellationToken ct);

    Task<int> CountLiveStatesAsync(
        Guid tenantId,
        Guid actorId,
        DateTimeOffset now,
        CancellationToken ct
    );

    /// <summary>Consumes the state once for the same tenant and actor; null for a replay, a wrong tenant, a wrong actor or an expired state.</summary>
    Task<GoogleOAuthState?> ConsumeStateAsync(
        string stateHash,
        Guid tenantId,
        Guid actorId,
        DateTimeOffset now,
        CancellationToken ct
    );
}

/// <summary>
/// In-memory store. It is the registered default: the live setting stays off until the custody decision, so no connection is kept in
/// it in production, and a durable store is a separate step (reported by the package).
/// </summary>
public sealed class InMemoryGoogleConnectionStore : IGoogleConnectionStore
{
    private readonly object _gate = new();
    private readonly Dictionary<Guid, GoogleConnectionRecord> _connections = [];
    private readonly Dictionary<string, (GoogleOAuthState State, bool Consumed)> _states = [];

    public Task<GoogleConnectionRecord?> FindActiveAsync(Guid tenantId, CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult(
                _connections
                    .Values.Where(c =>
                        c.TenantId == tenantId && c.Status != CustomerConnectionStatuses.Revoked
                    )
                    .OrderByDescending(c => c.ConnectedAt)
                    .FirstOrDefault()
            );
    }

    public Task SaveAsync(GoogleConnectionRecord record, CancellationToken ct)
    {
        lock (_gate)
            _connections[record.ConnectionId] = record;
        return Task.CompletedTask;
    }

    public Task AddStateAsync(GoogleOAuthState state, CancellationToken ct)
    {
        lock (_gate)
            _states[state.StateHash] = (state, false);
        return Task.CompletedTask;
    }

    public Task<int> CountLiveStatesAsync(
        Guid tenantId,
        Guid actorId,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(
                _states.Values.Count(s =>
                    !s.Consumed
                    && s.State.TenantId == tenantId
                    && s.State.ActorId == actorId
                    && s.State.ExpiresAt > now
                )
            );
    }

    public Task<GoogleOAuthState?> ConsumeStateAsync(
        string stateHash,
        Guid tenantId,
        Guid actorId,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            if (
                _states.TryGetValue(stateHash, out var entry)
                && !entry.Consumed
                && entry.State.TenantId == tenantId
                && entry.State.ActorId == actorId
                && entry.State.ExpiresAt > now
            )
            {
                _states[stateHash] = (entry.State, true);
                return Task.FromResult<GoogleOAuthState?>(entry.State);
            }
            return Task.FromResult<GoogleOAuthState?>(null);
        }
    }
}

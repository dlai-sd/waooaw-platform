// Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decision 10 (WC-229)
// Constitutional basis: C-001, C-023, C-043

namespace Waooaw.BusinessPlatform.Services.Autonomous;

public enum StandingEffect
{
    /// <summary>The dispatch is in flight under an authority that is still active at the revision it started under: an effect may be registered.</summary>
    Allowed,

    /// <summary>The authority was paused or revoked (or the dispatch was stopped): nothing it produced may be approved without a fresh, authorised turn.</summary>
    Revoked,

    /// <summary>The dispatch already ended; its earlier outputs stand, and it can register nothing more.</summary>
    NotInFlight,

    /// <summary>No such dispatch in this relationship: fail closed.</summary>
    Unknown,
}

/// <summary>
/// The authoritative effect-boundary recheck (ADR-074 Amendment 2 decision 10). Business Platform decides from its own records, never from the runtime's word or from
/// a cancellation notice that may have been missed: it is asked at every registration of an effect and again at approval of an earlier output.
/// </summary>
public interface IStandingEffectGate
{
    Task<StandingEffect> EvaluateAsync(
        AutonomousScope scope,
        Guid dispatchId,
        CancellationToken ct
    );
}

public sealed class StandingEffectGate(IAutonomousEventStore store) : IStandingEffectGate
{
    public async Task<StandingEffect> EvaluateAsync(
        AutonomousScope scope,
        Guid dispatchId,
        CancellationToken ct
    )
    {
        var row = await store.GetAsync(scope, dispatchId, ct);
        if (row is null)
            return StandingEffect.Unknown;
        if (row.State == DispatchStates.Revoked)
            return StandingEffect.Revoked;
        if (!DispatchStates.InFlight(row.State))
            return StandingEffect.NotInFlight;
        var authority = await store.CurrentAuthorityAsync(scope, ct);
        if (authority is { State: "ACTIVE" } && authority.Revision == row.AuthorityRevision)
            return StandingEffect.Allowed;
        // Moved only from an in-flight state, so a concurrent completion is never turned into a revocation.
        await store.MarkAsync(
            scope,
            dispatchId,
            [DispatchStates.Claimed, DispatchStates.Dispatched],
            DispatchStates.Revoked,
            "STANDING_AUTHORITY_REVOKED",
            null,
            ct
        );
        return StandingEffect.Revoked;
    }
}

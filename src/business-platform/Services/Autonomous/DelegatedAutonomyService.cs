// Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decision 2 and Founder decision WD-56 (WC-229)
// Constitutional basis: C-001, C-023, C-034

namespace Waooaw.BusinessPlatform.Services.Autonomous;

public static class DelegationActions
{
    public const string Grant = "GRANT";
    public const string Pause = "PAUSE";
    public const string Resume = "RESUME";
    public const string Revoke = "REVOKE";
}

public sealed record DelegationStatus(
    string State,
    int Revision,
    string? CapturedVia,
    string[] Allowed
);

public sealed class DelegationConflictException(string code) : InvalidOperationException(code)
{
    public string Code { get; } = code;
}

/// <summary>
/// The customer's control of delegated autonomy for one employment relationship (Founder WD-56). It is captured only by an explicit choice at employment acceptance,
/// and afterwards the customer may pause, resume, revoke or grant again. Every change is a new revision of the append-only history; revocation also stops work in
/// flight by the rules of <see cref="AutonomousEventDispatcher"/>. Safety, security and lifecycle processing never reads this.
/// </summary>
public sealed class DelegatedAutonomyService(
    IAutonomousEventStore store,
    AutonomousEventDispatcher dispatcher
)
{
    public const string NotGranted = "NOT_GRANTED";

    private static string[] AllowedFrom(string state) =>
        state switch
        {
            "ACTIVE" => [DelegationActions.Pause, DelegationActions.Revoke],
            "PAUSED" => [DelegationActions.Resume, DelegationActions.Revoke],
            _ => [DelegationActions.Grant],
        };

    public async Task<DelegationStatus> StatusAsync(AutonomousScope scope, CancellationToken ct)
    {
        var current = await store.CurrentAuthorityAsync(scope, ct);
        return current is null
            ? new DelegationStatus(NotGranted, 0, null, AllowedFrom(NotGranted))
            : new DelegationStatus(
                current.State,
                current.Revision,
                current.CapturedVia,
                AllowedFrom(current.State)
            );
    }

    /// <summary>The explicit choice made while accepting the contract. A retried acceptance never records a second grant.</summary>
    public async Task<DelegationStatus> CaptureAtAcceptanceAsync(
        AutonomousScope scope,
        Guid actorId,
        string acceptanceRef,
        CancellationToken ct
    )
    {
        if (await store.CurrentAuthorityAsync(scope, ct) is null)
            await dispatcher.ChangeAuthorityAsync(
                scope,
                "ACTIVE",
                "EMPLOYMENT_ACCEPTANCE",
                acceptanceRef,
                actorId,
                ct
            );
        return await StatusAsync(scope, ct);
    }

    public async Task<DelegationStatus> ChangeAsync(
        AutonomousScope scope,
        Guid actorId,
        string action,
        CancellationToken ct
    )
    {
        var status = await StatusAsync(scope, ct);
        if (!status.Allowed.Contains(action, StringComparer.Ordinal))
            throw new DelegationConflictException("DELEGATION_STATE_CONFLICT");
        var target = action switch
        {
            DelegationActions.Grant or DelegationActions.Resume => "ACTIVE",
            DelegationActions.Pause => "PAUSED",
            _ => "REVOKED",
        };
        await dispatcher.ChangeAuthorityAsync(scope, target, "OWNER_SETTING", null, actorId, ct);
        return await StatusAsync(scope, ct);
    }
}

// Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md and adr/ADR-066-addendum-2-standing-duty-envelope-autonomous-turns.md (WC-229)
// Constitutional basis: C-001, C-023, C-041, C-043, C-049, C-051

using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.TrialPass;

namespace Waooaw.BusinessPlatform.Services.Autonomous;

/// <summary>The closed trigger kinds, equal to the Professional Runtime's <c>TRIGGER_KINDS</c> (a shared fixture proves the identity both sides compute).</summary>
public static class TriggerKinds
{
    public static readonly IReadOnlySet<string> All = new HashSet<string>(StringComparer.Ordinal)
    {
        "OBSERVATION_RESULT",
        "EXECUTION_RESULT",
        "BUSINESS_EVENT",
        "LEARNED_EVIDENCE",
        "SCHEDULER_TICK",
    };

    public static readonly Regex Reference = new(
        "^[A-Za-z0-9][A-Za-z0-9_.:-]{3,63}$",
        RegexOptions.Compiled
    );

    /// <summary>One identity for a consolidated set: order and repeats do not matter and the authority revision is not part of it.</summary>
    public static string Identity(Guid relationshipId, IEnumerable<TriggerRecord> records)
    {
        var pairs = records
            .Select(record => $"{record.Kind}:{record.Id}")
            .Distinct(StringComparer.Ordinal)
            .OrderBy(value => value, StringComparer.Ordinal)
            .ToArray();
        // The runtime sorts (kind, ref) pairs; ordinal order of "kind:ref" is the same because a kind never contains a character below ':'.
        var text = string.Join('\n', new[] { relationshipId.ToString("D") }.Concat(pairs));
        return "sha256:" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
    }
}

public sealed record AutonomousTriggerRequest(
    Guid TenantId,
    Guid RelationshipId,
    string SkillId,
    IReadOnlyList<TriggerRecord> Records,
    Guid? ParentDispatchId = null
);

public sealed record AutonomousDispatchResult(string Status, string? Code, Guid? DispatchId)
{
    public const string Dispatched = "DISPATCHED";
    public const string Completed = "COMPLETED";
    public const string NoAction = "NO_ACTION";
    public const string Existing = "EXISTING";
    public const string Refused = "REFUSED";
}

public sealed record AutonomousRelationshipFacts(
    string ProfessionalType,
    bool Active,
    bool Stopped
);

public interface IAutonomousRelationshipGate
{
    Task<AutonomousRelationshipFacts?> ReadAsync(AutonomousScope scope, CancellationToken ct);
}

public sealed record AutonomousTurnEnvelope(
    Guid DispatchId,
    OperationalMandateV1 Mandate,
    ReasoningReservation Reservation,
    IReadOnlyList<TriggerRecord> Records,
    string TriggerIdentity,
    string LineageId,
    int Stage,
    int AuthorityRevision
);

public sealed record AutonomousTurnOutcome(string Conclusion, ReasoningSpend? Spend)
{
    public const string Completed = "COMPLETED";
    public const string NoActionRequired = "NO_ACTION_REQUIRED";
    public const string Failed = "FAILED";
}

/// <summary>The Business Platform's one way to start an autonomous turn in the Professional Runtime through the existing dispatch route. Fails closed when no route is configured.</summary>
/// <summary>Tells the owner something about autonomous work through the platform's own governed channels (consent and mute apply). It carries no authority.</summary>
public interface IAutonomousOwnerNotice
{
    Task SafetyCeilingReachedAsync(AutonomousScope scope, string code, CancellationToken ct);
}

public interface IAutonomousTurnGateway
{
    Task<AutonomousTurnOutcome> RunAsync(AutonomousTurnEnvelope envelope, CancellationToken ct);

    Task CancelAsync(Guid dispatchId, CancellationToken ct);
}

public sealed class UnavailableAutonomousTurnGateway : IAutonomousTurnGateway
{
    public Task<AutonomousTurnOutcome> RunAsync(
        AutonomousTurnEnvelope envelope,
        CancellationToken ct
    ) => Task.FromResult(new AutonomousTurnOutcome(AutonomousTurnOutcome.Failed, null));

    public Task CancelAsync(Guid dispatchId, CancellationToken ct) => Task.CompletedTask;
}

/// <summary>The Founder-set switch and the two technical safety ceilings. Nothing is dispatched without both ceilings configured: their values come from measured qualification, never from a default.</summary>
public sealed class AutonomousEventOptions
{
    public const string Section = "AutonomousEvents";

    public bool Enabled { get; set; }
    public int? MaxLineageStage { get; set; }
    public int? MaxTurnsInWindow { get; set; }
    public int? WindowSeconds { get; set; }

    public AutonomousCeilings? Ceilings() =>
        MaxLineageStage is >= 0 && MaxTurnsInWindow is >= 1 && WindowSeconds is >= 1
            ? new AutonomousCeilings(
                MaxLineageStage.Value,
                MaxTurnsInWindow.Value,
                TimeSpan.FromSeconds(WindowSeconds.Value)
            )
            : null;
}

/// <summary>
/// Starts an autonomous reasoning turn under the customer's standing authority (ADR-074 Amendment 2). It reads authority, claims every trigger record once, asks the
/// Constitutional Engine to admit EMPLOYED_EVENT_TURN, resolves a mandate that cites the authority revision, reserves the turn allowance from the standing-duty
/// envelope, and only then dispatches. It never grants publishing, spending or approval, and it never reuses a mandate across authority revisions.
/// </summary>
public sealed class AutonomousEventDispatcher(
    IAutonomousEventStore store,
    IAutonomousRelationshipGate relationships,
    IRelationshipConstitutionalGateway constitutional,
    IStandingMandateResolver mandates,
    IProfessionalReasoningReservations reservations,
    IAutonomousTurnGateway gateway,
    AutonomousEventOptions options,
    IAutonomousOwnerNotice? notice = null
)
{
    private const int MaximumRecords = 50;

    public async Task<AutonomousDispatchResult> DispatchAsync(
        AutonomousTriggerRequest request,
        CancellationToken ct
    )
    {
        var scope = new AutonomousScope(request.TenantId, request.RelationshipId);
        if (!options.Enabled)
            return Refused("AUTONOMOUS_EVENTS_OFF");
        if (options.Ceilings() is not { } ceilings)
            return Refused("SAFETY_CEILINGS_NOT_CONFIGURED");
        if (
            request.Records.Count is 0 or > MaximumRecords
            || request.Records.Any(record =>
                !TriggerKinds.All.Contains(record.Kind)
                || !TriggerKinds.Reference.IsMatch(record.Id)
            )
            || string.IsNullOrWhiteSpace(request.SkillId)
        )
            return Refused("TRIGGER_INVALID");

        var facts = await relationships.ReadAsync(scope, ct);
        if (facts is null || !facts.Active || facts.Stopped)
            return Refused("RELATIONSHIP_NOT_ACTIVE");

        var identity = TriggerKinds.Identity(request.RelationshipId, request.Records);
        var begin = await store.BeginAsync(
            scope,
            identity,
            request.Records,
            request.ParentDispatchId,
            ceilings,
            ct
        );
        switch (begin.Outcome)
        {
            case BeginOutcome.Existing:
                return new(
                    AutonomousDispatchResult.Existing,
                    begin.Dispatch!.State,
                    begin.Dispatch.DispatchId
                );
            case BeginOutcome.CeilingReached:
                // ADR-074 Amendment 2 decision 5: reaching a safety ceiling is never silent. The owner is told once per day, in the app, under their own mute.
                if (notice is not null)
                    await notice.SafetyCeilingReachedAsync(scope, begin.Code!, ct);
                return Refused(begin.Code!);
            case not BeginOutcome.Created:
                return Refused(begin.Code ?? "REFUSED");
        }

        var dispatch = begin.Dispatch!;
        var authority = await store.CurrentAuthorityAsync(scope, ct);
        if (
            authority is not { State: "ACTIVE" }
            || authority.Revision != dispatch.AuthorityRevision
        )
            return await EndAsync(
                scope,
                dispatch,
                "STANDING_AUTHORITY_CHANGED",
                DispatchStates.Revoked,
                ct
            );

        Guid evidence;
        try
        {
            evidence = await constitutional.AuthorizeAndRecordAsync(
                request.TenantId,
                request.RelationshipId,
                facts.ProfessionalType,
                "EMPLOYED_EVENT_TURN",
                dispatch.DispatchId,
                new
                {
                    dispatch_id = dispatch.DispatchId,
                    trigger_identity = identity,
                    standing_authority_state = "ACTIVE",
                    standing_authority_revision = dispatch.AuthorityRevision,
                    lineage_stage = dispatch.Stage,
                    scope = "READ_PROPOSE_ONLY",
                },
                ct
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            return await EndAsync(
                scope,
                dispatch,
                "CONSTITUTIONAL_NOT_ADMITTED",
                DispatchStates.Refused,
                ct
            );
        }

        OperationalMandateV1 mandate;
        try
        {
            mandate = await mandates.ResolveStandingAsync(
                request.TenantId,
                authority.ActorId,
                request.RelationshipId,
                dispatch.DispatchId,
                evidence,
                request.SkillId,
                new StandingAuthorityRef(request.RelationshipId, dispatch.AuthorityRevision),
                ct
            );
        }
        catch (OperationalMandateUnavailableException)
        {
            return await EndAsync(
                scope,
                dispatch,
                "MANDATE_UNAVAILABLE",
                DispatchStates.Refused,
                ct
            );
        }

        var reservation = await reservations.ReserveAsync(mandate, dispatch.DispatchId, ct);
        if (reservation is null)
            return await EndAsync(scope, dispatch, "NO_RESERVATION", DispatchStates.Refused, ct);

        // Authority is read again after the reservation: a revocation between the first read and here is caught before any work starts.
        var again = await store.CurrentAuthorityAsync(scope, ct);
        if (again is not { State: "ACTIVE" } || again.Revision != dispatch.AuthorityRevision)
        {
            await CloseAsync(mandate, dispatch, null, ct);
            return await EndAsync(
                scope,
                dispatch,
                "STANDING_AUTHORITY_CHANGED",
                DispatchStates.Revoked,
                ct
            );
        }
        if (
            !await store.MarkAsync(
                scope,
                dispatch.DispatchId,
                [DispatchStates.Claimed],
                DispatchStates.Dispatched,
                null,
                reservation.Id,
                ct
            )
        )
        {
            await CloseAsync(mandate, dispatch, null, ct);
            return Refused("STANDING_AUTHORITY_CHANGED");
        }

        AutonomousTurnOutcome outcome;
        try
        {
            outcome = await gateway.RunAsync(
                new AutonomousTurnEnvelope(
                    dispatch.DispatchId,
                    mandate,
                    reservation,
                    request.Records,
                    identity,
                    dispatch.LineageId,
                    dispatch.Stage,
                    dispatch.AuthorityRevision
                ),
                ct
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            outcome = new AutonomousTurnOutcome(AutonomousTurnOutcome.Failed, null);
        }

        // Settlement is the existing one: a reported spend settles, an unused allowance is released, and an unknown result stays held.
        await CloseAsync(mandate, dispatch, outcome.Spend, ct);
        var (state, code) = outcome.Conclusion switch
        {
            AutonomousTurnOutcome.Completed => (DispatchStates.Completed, (string?)null),
            AutonomousTurnOutcome.NoActionRequired => (DispatchStates.NoAction, null),
            _ => (DispatchStates.Refused, "TURN_FAILED"),
        };
        var moved = await store.MarkAsync(
            scope,
            dispatch.DispatchId,
            [DispatchStates.Dispatched],
            state,
            code,
            null,
            ct
        );
        if (!moved)
            return new(
                AutonomousDispatchResult.Refused,
                "STANDING_AUTHORITY_REVOKED",
                dispatch.DispatchId
            );
        return new(
            state switch
            {
                DispatchStates.Completed => AutonomousDispatchResult.Completed,
                DispatchStates.NoAction => AutonomousDispatchResult.NoAction,
                _ => AutonomousDispatchResult.Refused,
            },
            code,
            dispatch.DispatchId
        );
    }

    /// <summary>
    /// The customer pauses or revokes delegation. The decision is recorded first, under the same relationship lock as a dispatch, so no new turn can start after it.
    /// Work in flight is stopped, and its allowance is closed by the existing rule: spend that happened is settled, only unused capacity is released, and a result
    /// that cannot be confirmed stays held. Mandatory safety, security and lifecycle processing does not pass through here and is unaffected.
    /// </summary>
    public async Task<StandingAuthority> ChangeAuthorityAsync(
        AutonomousScope scope,
        string state,
        string capturedVia,
        string? acceptanceRef,
        Guid actorId,
        CancellationToken ct
    )
    {
        var recorded = await store.AppendAuthorityAsync(
            scope,
            state,
            capturedVia,
            acceptanceRef,
            actorId,
            ct
        );
        if (state == "ACTIVE")
            return recorded;
        foreach (var row in await store.InFlightAsync(scope, ct))
        {
            if (
                !await store.MarkAsync(
                    scope,
                    row.DispatchId,
                    [DispatchStates.Claimed, DispatchStates.Dispatched],
                    DispatchStates.Revoked,
                    "STANDING_AUTHORITY_REVOKED",
                    null,
                    ct
                )
            )
                continue;
            if (row.State == DispatchStates.Dispatched)
            {
                try
                {
                    await gateway.CancelAsync(row.DispatchId, ct);
                }
                catch (Exception error) when (error is not OperationCanceledException) { }
            }
            await reservations.CloseAsync(
                scope.TenantId,
                scope.RelationshipId,
                row.DispatchId,
                row.DispatchId,
                null,
                ct
            );
        }
        return recorded;
    }

    /// <summary>
    /// The check at every effect boundary of a running turn (a proposal commit, a settlement). True only while the dispatch is still in flight under an active
    /// authority; otherwise the output is <c>PENDING_RECHECK</c> and cannot be approved until it is re-evaluated.
    /// </summary>
    public async Task<bool> MayContinueAsync(
        AutonomousScope scope,
        Guid dispatchId,
        CancellationToken ct
    ) =>
        await new StandingEffectGate(store).EvaluateAsync(scope, dispatchId, ct)
        == StandingEffect.Allowed;

    private Task CloseAsync(
        OperationalMandateV1 mandate,
        DispatchRow dispatch,
        ReasoningSpend? spend,
        CancellationToken ct
    ) =>
        reservations.CloseAsync(
            mandate.TenantId,
            mandate.RelationshipId,
            dispatch.DispatchId,
            dispatch.DispatchId,
            spend,
            ct
        );

    private async Task<AutonomousDispatchResult> EndAsync(
        AutonomousScope scope,
        DispatchRow dispatch,
        string code,
        string state,
        CancellationToken ct
    )
    {
        await store.MarkAsync(
            scope,
            dispatch.DispatchId,
            [DispatchStates.Claimed, DispatchStates.Dispatched],
            state,
            code,
            null,
            ct
        );
        return new(AutonomousDispatchResult.Refused, code, dispatch.DispatchId);
    }

    private static AutonomousDispatchResult Refused(string code) =>
        new(AutonomousDispatchResult.Refused, code, null);
}

public sealed class DbAutonomousRelationshipGate(
    IDbContextFactory<EmploymentRelationshipDbContext> factory,
    ConversationStopFence stopFence
) : IAutonomousRelationshipGate
{
    public async Task<AutonomousRelationshipFacts?> ReadAsync(
        AutonomousScope scope,
        CancellationToken ct
    )
    {
        await using var db = await factory.CreateDbContextAsync(ct);
        var relationship = await db
            .EmploymentRelationships.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == scope.TenantId
                    && value.RelationshipId == scope.RelationshipId,
                ct
            );
        if (relationship is null)
            return null;
        return new AutonomousRelationshipFacts(
            relationship.ProfessionalType,
            relationship.State == EmploymentRelationshipState.Active,
            relationship.StoppedAt.HasValue
                || await stopFence.IsLatchedAsync(scope.TenantId, scope.RelationshipId, ct)
        );
    }
}

public static class AutonomousEventRegistration
{
    public static IServiceCollection AddAutonomousEvents(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.AddSingleton<IAutonomousEventStore>(_ => new PostgresAutonomousEventStore(
            connection
        ));
        services.AddSingleton(
            configuration.GetSection(AutonomousEventOptions.Section).Get<AutonomousEventOptions>()
                ?? new AutonomousEventOptions()
        );
        services.AddScoped<IAutonomousRelationshipGate, DbAutonomousRelationshipGate>();
        services.TryAddSingleton<IAutonomousTurnGateway, UnavailableAutonomousTurnGateway>();
        services.AddScoped<IStandingMandateResolver>(provider =>
            provider.GetRequiredService<OperationalMandateResolver>()
        );
        services.AddSingleton<IStandingEffectGate>(provider => new StandingEffectGate(
            provider.GetRequiredService<IAutonomousEventStore>()
        ));
        services.AddScoped<AutonomousEventDispatcher>();
        services.AddScoped<DelegatedAutonomyService>();
        services.AddScoped<IAutonomousOwnerNotice, AlertAutonomousOwnerNotice>();
        return services;
    }
}

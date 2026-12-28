// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §3 (WC217-R001, WC217-R012, WC217-R017, WC217-R018, WC217-R024)
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>What the checks share inside one run: the Constitutional Engine reference check 1 obtains for the provider call.</summary>
public sealed class PreflightScratch
{
    public Guid? DecisionRef { get; set; }
}

/// <summary>One of the seven checks. <see cref="Position"/> is its place in the order of pack G section 3.</summary>
public interface IPreflightCheck
{
    int Position { get; }

    Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    );
}

/// <summary>
/// The seven checks, in order, the first failure stopping the action with its code (WC217-R001). A check that throws refuses: the stop
/// check with <c>kill_switch_unknown</c>, any other with <c>NOT_CONFIGURED</c>. Passing also needs the engine reference of check 1.
/// </summary>
public sealed class PreflightChain : IClearingPreflight
{
    public const int CheckCount = 7;

    private readonly IReadOnlyList<IPreflightCheck> _checks;

    public PreflightChain(IEnumerable<IPreflightCheck> checks)
    {
        var ordered = checks.OrderBy(check => check.Position).ToArray();
        if (!ordered.Select(check => check.Position).SequenceEqual(Enumerable.Range(1, CheckCount)))
            throw new ArgumentException(
                "The pre-flight needs the seven checks, once each, in order.",
                nameof(checks)
            );
        _checks = ordered;
    }

    public async Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct) =>
        (await RunWithClearanceAsync(request, ct)).Result;

    public async Task<PreflightOutcome> RunWithClearanceAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var scratch = new PreflightScratch();
        foreach (var check in _checks)
        {
            PreflightResult result;
            try
            {
                result = await check.RunAsync(request, scratch, ct);
            }
            catch (Exception) when (!ct.IsCancellationRequested)
            {
                result = PreflightResult.Refuse(
                    check.Position == StopCheck.CheckPosition
                        ? PublicationCodes.KillSwitchUnknown
                        : PublicationCodes.NotConfigured
                );
            }
            if (!result.Passed)
                return new PreflightOutcome(result, null);
        }
        return scratch.DecisionRef is { } decision
            ? new PreflightOutcome(
                PreflightResult.Pass,
                new ExecutorClearance(decision, request.Operation)
            )
            : new PreflightOutcome(
                PreflightResult.Refuse(MetaPublishCodes.EvidenceVerificationRequired),
                null
            );
    }
}

/// <summary>
/// Check 1: the operation is admitted, the item version is the approved version and equals the digest approved, and the Constitutional
/// Engine accepts <c>REAL_WORK_EXECUTE_STEP</c> with the closed <c>operation</c> and both evidence ids (the approval and the scope
/// confirmation). With the guard off nothing verifies the evidence, so the check refuses (REQ-12 C7).
/// </summary>
public sealed partial class ApprovalEvidenceCheck(
    IPublicationApprovalReader approvals,
    IPublishEvidenceGuard guard
) : IPreflightCheck
{
    public const int CheckPosition = 1;

    public int Position => CheckPosition;

    [GeneratedRegex("^[A-Za-z0-9_]{1,64}$")]
    private static partial Regex ReasonPattern();

    public async Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    )
    {
        if (!ExecutorOperations.IsAdmitted(request.Operation))
            return PreflightResult.Refuse(PublicationCodes.OperationNotAdmitted);
        var facts = await approvals.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.ItemId,
            request.ItemVersion,
            ct
        );
        if (
            !facts.IsApproved
            || facts.ApprovedVersionNo != request.ItemVersion
            || facts.ArtifactDigest is null
        )
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        if (!string.Equals(facts.ArtifactDigest, request.ArtifactDigest, StringComparison.Ordinal))
            return PreflightResult.Refuse(PublicationCodes.DigestMismatch);
        if (!guard.Enabled)
            return PreflightResult.Refuse(MetaPublishCodes.EvidenceVerificationRequired);
        var verdict = await guard.VerifyAsync(
            request.TenantId,
            request.RelationshipId,
            request.ItemId,
            request.ItemVersion,
            null,
            request.Operation,
            ct
        );
        if (!verdict.Allowed || verdict.DecisionRef is not { } decision)
            return PreflightResult.Refuse(
                verdict.Reason is { } reason && ReasonPattern().IsMatch(reason)
                    ? reason
                    : PublishGuardCodes.EvidenceRefused
            );
        scratch.DecisionRef = decision;
        return PreflightResult.Pass;
    }
}

/// <summary>Check 2: a current policy verdict <c>ALLOW</c> for the digest, and the dynamic checks pass now.</summary>
public sealed class PolicyVerdictCheck(IPublicationPolicyPort policy) : IPreflightCheck
{
    public const int CheckPosition = 2;

    public int Position => CheckPosition;

    public Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    ) => policy.CheckAsync(request, ct);
}

/// <summary>Check 3: any cost has a valid reservation.</summary>
public sealed class CostReservationCheck(ICostReservationPort costs) : IPreflightCheck
{
    public const int CheckPosition = 3;

    public int Position => CheckPosition;

    public Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    ) => costs.CheckAsync(request, ct);
}

/// <summary>Resolves the family part of checks 4 and 5. A family with no registration is not configured.</summary>
public sealed class FamilyPreflights
{
    private readonly IReadOnlyDictionary<string, IFamilyPreflight> _families;

    public FamilyPreflights(IEnumerable<IFamilyPreflight> families) =>
        _families = families.ToDictionary(family => family.Family, StringComparer.Ordinal);

    public IFamilyPreflight? Find(string family) => _families.GetValueOrDefault(family);
}

/// <summary>Check 4: the connection is ready for this operation with the scopes it needs, through the family's own part.</summary>
public sealed class ConnectionReadinessCheck(
    FamilyPreflights families,
    IFormatConstraintSource? formats = null,
    TimeProvider? clock = null
) : IPreflightCheck
{
    public const int CheckPosition = 4;

    public int Position => CheckPosition;

    public async Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    )
    {
        if (families.Find(request.Family) is not { } family)
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);
        var connection = await family.CheckConnectionAsync(request, ct);
        if (!connection.Passed || formats is null)
            return connection;
        // The generic format check (WC229-R045): the versioned definitions of the integration decide, never this code. It runs here, at dispatch, before any provider call.
        var evaluation = FormatConstraintEngine.Evaluate(
            formats.Current,
            request.Family,
            request.Operation,
            request.Rendering,
            DateOnly.FromDateTime((clock ?? TimeProvider.System).GetUtcNow().UtcDateTime)
        );
        return evaluation.Passed ? PreflightResult.Pass : PreflightResult.Refuse(evaluation.Code!);
    }
}

/// <summary>
/// Check 5: the family's own part (the <c>SandboxGuard</c> and the scope target, C5) and then <c>PublishAuthority</c>, read again at
/// dispatch (C8).
/// </summary>
public sealed class TargetAndAuthorityCheck(
    FamilyPreflights families,
    IPublishAuthorityReader authority
) : IPreflightCheck
{
    public const int CheckPosition = 5;

    public int Position => CheckPosition;

    public async Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    )
    {
        if (families.Find(request.Family) is not { } family)
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);
        var target = await family.CheckTargetAsync(request, ct);
        if (!target.Passed)
            return target;
        return await authority.IsGrantedAsync(request.TenantId, request.RelationshipId, ct)
            ? PreflightResult.Pass
            : PreflightResult.Refuse(PublicationCodes.PublishAuthorityMissing);
    }
}

/// <summary>
/// Check 6: no kill switch for this skill or relationship (an unreadable switch counts as set) and no emergency stop. A pause of a boost
/// is the safe direction: the switch and the stop are the reasons to pause, so they never block it (executors pack 5.6, check 6).
/// </summary>
public sealed class StopCheck(IPublicationStopReader stop) : IPreflightCheck
{
    public const int CheckPosition = 6;

    public int Position => CheckPosition;

    public async Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    )
    {
        if (request.Operation == ExecutorOperations.AdsBoostPause)
            return PreflightResult.Pass;
        var state = await stop.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.Family,
            request.Operation,
            ct
        );
        if (state.KillSwitchUnknown)
            return PreflightResult.Refuse(PublicationCodes.KillSwitchUnknown);
        if (state.KillSwitchHeld)
            return PreflightResult.Refuse(PublicationCodes.KillSwitch);
        return state.EmergencyStop
            ? PreflightResult.Refuse(PublicationCodes.Stopped)
            : PreflightResult.Pass;
    }
}

/// <summary>Check 7: the idempotency key is not held by another request. A repeat of the same request is answered by the service from the stored receipt.</summary>
public sealed class IdempotencyCheck(IPublicationIntentStore intents) : IPreflightCheck
{
    public const int CheckPosition = 7;

    public int Position => CheckPosition;

    public async Task<PreflightResult> RunAsync(
        ExecutorRequest request,
        PreflightScratch scratch,
        CancellationToken ct
    )
    {
        var held = await intents.FindAsync(request.TenantId, request.IdempotencyKey, ct);
        return
            held is not null
            && !string.Equals(
                held.RequestDigest,
                request.CanonicalRequestDigest,
                StringComparison.Ordinal
            )
            ? PreflightResult.Refuse(PublicationCodes.IdempotencyConflict)
            : PreflightResult.Pass;
    }
}

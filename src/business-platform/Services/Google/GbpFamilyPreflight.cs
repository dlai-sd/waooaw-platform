// Implements: architecture/reference/components/dma-executors-pack.md §3.6 (pre-flight 4 and 5 for E1) (WC217-R037, WC217-R039, WC217-R044, WC217-R045)
// Constitutional basis: C-023, C-041, C-059, C-063

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// The Google part of pre-flight checks 4 and 5. Check 4 reads the Google connection facts of pack H: the Business Profile scope group
/// granted, its review status, the API access and the per-action-type opt-in. Check 5 runs <c>SandboxGuard.Check(GOOGLE_PROFILE,
/// GBP_LOCATION, LocationRef)</c>, then confirms the location is one of the connection's and that the owner confirmed it.
/// </summary>
public sealed class GbpFamilyPreflight(
    IGoogleProfileConnection connection,
    IGbpOwnerActs ownerActs,
    ISandboxGuard guard
) : IFamilyPreflight
{
    public string Family => SandboxFamilies.GoogleProfile;

    public async Task<PreflightResult> CheckConnectionAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (!GbpOperations.IsGbp(request.Operation))
            return PreflightResult.Refuse(PublicationCodes.OperationNotAdmitted);
        var acts = await ownerActs.ReadAsync(request, ct);
        if (!acts.ApprovalRecorded)
            return PreflightResult.Refuse(PublicationCodes.NotApproved);

        var facts = await connection.GetFactsAsync(request.TenantId, ct);
        var readiness = GoogleReadinessEvaluator.Evaluate(facts, GoogleScopeGroups.BusinessProfile);
        if (readiness.State != GoogleReadinessStates.Ready)
            return PreflightResult.Refuse(readiness.State);

        // The review status must be one of the closed values; an unknown value is stale, not a pass.
        if (
            !facts!.ReviewStatus.TryGetValue(GoogleScopeGroups.BusinessProfile, out var review)
            || !GoogleReviewStatuses.IsKnown(review)
            || !GoogleApiAccess.IsKnown(facts.ApiAccess)
        )
            return PreflightResult.Refuse(PublicationCodes.CapabilityStale);
        if (facts.ApiAccess != GoogleApiAccess.Approved)
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);

        // The opt-in is a permission gate re-read at dispatch; it never replaces either owner act.
        return acts.OptedInOperations.Contains(request.Operation)
            ? PreflightResult.Pass
            : PreflightResult.Refuse(GoogleCodes.ActionOptInMissing);
    }

    public async Task<PreflightResult> CheckTargetAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (
            request.TargetKind != SandboxTargetKinds.GbpLocation
            || !GbpRenderingParser.IsValidRef(request.TargetRef)
        )
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);

        // Absent or unreadable means the guard is on, so a failure of the guard is a refusal, never a pass.
        SandboxVerdict verdict;
        try
        {
            verdict = await guard.CheckAsync(
                SandboxFamilies.GoogleProfile,
                SandboxTargetKinds.GbpLocation,
                request.TargetRef,
                ct
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return PreflightResult.Refuse(PublicationCodes.SandboxOnly);
        }
        if (!verdict.Allowed)
            return PreflightResult.Refuse(verdict.Code ?? PublicationCodes.SandboxOnly);

        var facts = await connection.GetFactsAsync(request.TenantId, ct);
        var known = facts?.Locations.Any(l =>
            string.Equals(l.Ref, request.TargetRef, StringComparison.Ordinal)
        );
        if (known != true)
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);

        var acts = await ownerActs.ReadAsync(request, ct);
        return acts.ScopeConfirmed
            ? PreflightResult.Pass
            : PreflightResult.Refuse(GoogleCodes.ScopeConfirmationMissing);
    }
}

// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §2 (FD-17: the stricter verdict wins), §4.4, §9 GI-R011, GI-R014, GI-R021 (WC216-R002, WC216-R023, WC216-R026)
// Constitutional basis: C-001, C-005, C-023, C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>
/// The execution-time answer. <c>Reason</c> is the policy reason when the policy refused, otherwise the Constitutional Engine's.
/// </summary>
public sealed record ExecutionGateVerdict(
    bool Allowed,
    string? Reason,
    PolicyVerdict Policy,
    bool ConstitutionalAllowed,
    PolicyCheckResult? Recheck
);

/// <summary>
/// Order and authority are fixed by FD-17: the policy runs before the owner sees an item and again, for its dynamic checks, at
/// dispatch; the Constitutional Engine is final at execution; the stricter of the two blocks. The engine is always asked, so a policy
/// refusal never hides an engine one. Only <c>ALLOW</c> executes: an <c>ALLOW_WITH_CHANGES</c> at execution time goes back for a
/// changed proposal. Off (<c>Policy:Enabled</c> absent) the policy half is skipped and the engine answers alone, as it does today.
/// </summary>
public sealed class PolicyExecutionGate(
    IPolicyCheckService policy,
    IPublishEvidenceGuard constitutional
)
{
    public async Task<ExecutionGateVerdict> VerifyAsync(
        PolicyCheckRequest request,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        CancellationToken ct
    )
    {
        PolicyCheckResult? recheck = null;
        var verdict = PolicyVerdict.Allow;
        string? policyReason = null;
        if (policy.Enabled)
        {
            try
            {
                recheck = await policy.RecheckAsync(request, ct);
                verdict = recheck.Verdict;
                policyReason = ReasonOf(recheck);
            }
            catch (PolicyArtifactNotFoundException)
            {
                verdict = PolicyVerdict.HoldForOwner;
                policyReason = PolicyCodes.PolicyVerdictMissing;
            }
            catch (Exception) when (!ct.IsCancellationRequested)
            {
                verdict = PolicyVerdict.HoldForOwner;
                policyReason = PolicyCodes.PolicyHoldSystem;
            }
        }

        PublishGuardVerdict engine;
        try
        {
            engine = await constitutional.VerifyAsync(
                request.TenantId,
                request.RelationshipId,
                itemId,
                approvedVersionNo,
                decisionSpaceVersion,
                ct
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            engine = new PublishGuardVerdict(false, PublishGuardReasons.EngineUnavailable);
        }

        var allowed = verdict == PolicyVerdict.Allow && engine.Allowed;
        return new ExecutionGateVerdict(
            allowed,
            allowed ? null : policyReason ?? engine.Reason,
            verdict,
            engine.Allowed,
            recheck
        );
    }

    private static string? ReasonOf(PolicyCheckResult result) =>
        result.Verdict switch
        {
            PolicyVerdict.Allow => null,
            PolicyVerdict.AllowWithChanges => PolicyCodes.PolicyAllowWithChangesNotExecutable,
            PolicyVerdict.HoldForOwner => result.SystemHold
                ? PolicyCodes.PolicyHoldSystem
                : PolicyCodes.PolicyHoldForOwner,
            _ => PolicyCodes.PolicyBlock,
        };
}

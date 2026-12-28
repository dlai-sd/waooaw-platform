// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §5.2, §7 (WC216-R014)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>
/// The answer of section 5.2. <c>StoredWith</c> is the id (hex) of the verdict row that holds it for this digest; it is null when the
/// verdict could not be stored, and then the verdict is never <c>Allow</c>.
/// </summary>
public sealed record PolicyCheckResult(
    PolicyVerdict Verdict,
    string RuleSetVersion,
    string ArtifactDigest,
    IReadOnlyList<PolicyFinding> Checks,
    IReadOnlyList<RequiredChange> RequiredChanges,
    IReadOnlyList<PolicyAlternative> Alternatives,
    PolicyHandover? Handover,
    string? StoredWith
)
{
    /// <summary>
    /// A hold the owner cannot approve away (ADR-067, state <c>HOLD_SYSTEM</c>): a check, its source of truth or the rule set could not
    /// answer. The system retries; the owner is not asked to decide on a rule nobody could run.
    /// </summary>
    public bool SystemHold =>
        Verdict == PolicyVerdict.HoldForOwner
        && Checks.Any(finding =>
            finding.Result == "unavailable"
            && finding.Code is not (PolicyCodes.ModelUnavailable or PolicyCodes.ModelResultRejected)
        );
}

/// <summary>
/// What the restriction check says about an artifact as it stands now, asked when the owner is about to approve it (WC229). Nothing is stored or rewritten:
/// the artifact, its first verdict and its evidence stay as they were. Only an <c>Allow</c> can ever execute, so an approval of an artifact that is held or
/// blocked now would approve something that cannot run; the owner is told instead and the artifact stays proposed.
/// </summary>
public sealed record ApprovalPolicyVerdict(
    PolicyVerdict Verdict,
    IReadOnlyList<PolicyFinding> Findings
);

public interface IApprovalPolicyRecheck
{
    Task<ApprovalPolicyVerdict> RecheckRestrictionsAsync(
        PolicyCheckRequest request,
        CancellationToken ct
    );
}

/// <summary>The default where the policy service is not the real one: nothing is re-checked at approval, as before.</summary>
public sealed class NoApprovalPolicyRecheck : IApprovalPolicyRecheck
{
    public Task<ApprovalPolicyVerdict> RecheckRestrictionsAsync(
        PolicyCheckRequest request,
        CancellationToken ct
    ) => Task.FromResult(new ApprovalPolicyVerdict(PolicyVerdict.Allow, []));
}

public interface IPolicyCheckService
{
    /// <summary>Configuration key <c>Policy:Enabled</c>; absent means off.</summary>
    bool Enabled { get; }

    /// <summary>Runs the static and the dynamic checks, merges them by strictness and stores the verdict against the digest.</summary>
    Task<PolicyCheckResult> CheckAsync(PolicyCheckRequest request, CancellationToken ct);

    /// <summary>Runs the dynamic checks again, at dispatch, for a digest that was checked before.</summary>
    Task<PolicyCheckResult> RecheckAsync(PolicyCheckRequest request, CancellationToken ct);
}

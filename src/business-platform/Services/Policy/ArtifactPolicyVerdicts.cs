// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §6, §9 GI-R020, GI-R021 (WC216-R001, WC216-R022)
// Constitutional basis: C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.RealWork;
using RealWorkPolicyVerdict = Waooaw.BusinessPlatform.Services.RealWork.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>
/// The seam of WC-215: what the policy check said about one exact digest, read from the verdict store. Off (<c>Policy:Enabled</c> absent)
/// it says nothing, so the approval path is unchanged. On, a verdict that is a system hold, or that cannot be read, is
/// <c>HOLD_SYSTEM</c>, which the approval path refuses: the owner cannot approve away a rule nobody could run.
/// </summary>
public sealed class ArtifactPolicyVerdicts(IPolicyVerdictStore store, PolicyOptions options)
    : IArtifactPolicyVerdicts
{
    public RealWorkPolicyVerdict? For(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string digest
    )
    {
        if (!options.Enabled)
            return null;
        try
        {
            var stored = store.Latest(tenantId, relationshipId, digest);
            if (stored is null)
                return null;
            var systemHold =
                PolicyVerdictWire.Parse(stored.Verdict) == PolicyVerdict.HoldForOwner
                && PolicyVerdictBody
                    .Parse(stored.ChecksJson)
                    .Checks.Any(finding =>
                        finding.Result == "unavailable"
                        && finding.Code
                            is not (PolicyCodes.ModelUnavailable or PolicyCodes.ModelResultRejected)
                    );
            return new RealWorkPolicyVerdict(
                systemHold ? PolicyOutcomes.HoldSystem : stored.Verdict,
                stored.RuleSetVersion
            );
        }
        catch (Exception)
        {
            return new RealWorkPolicyVerdict(PolicyOutcomes.HoldSystem, PolicyCodes.NoRuleSet);
        }
    }
}

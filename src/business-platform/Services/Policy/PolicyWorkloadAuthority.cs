// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §5, §8 (signed workload calls, Professional Runtime the only caller)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Services.Policy;

public sealed class PolicyAuthorityDeniedException : Exception;

/// <summary>
/// Authenticates the Professional Runtime workload for the policy routes (ADR-046: mTLS, route grant, signed envelope bound to the
/// request digest). The signed envelope names the tenant and relationship the runtime acts for; that pair is the scope of the call and
/// no value in the body can widen it. The routes are fixed paths and POST only, as the workload validator requires.
/// </summary>
public sealed class PolicyWorkloadAuthority(InferenceWorkloadValidator validator)
{
    public const string ActorSource = "PR_RUNTIME";
    public const string ChecksRoute = "/internal/v1/policy/checks";
    public const string RechecksRoute = "/internal/v1/policy/rechecks";
    public const string VerdictReadRoute = "/internal/v1/policy/verdicts/read";

    public static string PurposeOf(string route) =>
        route switch
        {
            ChecksRoute => "POLICY_CHECK",
            RechecksRoute => "POLICY_RECHECK",
            _ => "POLICY_VERDICT_READ",
        };

    public static string OperationOf(string route) =>
        route switch
        {
            ChecksRoute => "checkPolicy",
            RechecksRoute => "recheckPolicy",
            _ => "readPolicyVerdict",
        };

    public async Task<ContextScope> RequireAsync(
        HttpContext http,
        JsonElement body,
        string route,
        CancellationToken ct
    )
    {
        try
        {
            RuntimeEventStreamReader.ValidateUniqueProperties(body);
            var digest = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            );
            var envelope = await validator.RequirePlatformAsync(
                http,
                "professional-runtime",
                "business-platform",
                PurposeOf(route),
                route,
                OperationOf(route),
                digest,
                ct,
                ActorSource
            );
            if (
                !Guid.TryParse(envelope.TenantId, out var tenant)
                || !Guid.TryParse(envelope.RelationshipId, out var relationship)
                || tenant == Guid.Empty
                || relationship == Guid.Empty
            )
                throw new PolicyAuthorityDeniedException();
            return new ContextScope(tenant, relationship);
        }
        catch (Exception error) when (error is InferenceWorkloadRejectedException or JsonException)
        {
            throw new PolicyAuthorityDeniedException();
        }
    }
}

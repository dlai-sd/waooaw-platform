// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §7, §9 GF-R009 (WC213-R064)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The runtime withdraws a PROPOSED artifact (for example after a later policy refusal). A signed workload call; the signed
/// envelope names the tenant and relationship, so a runtime fault can never reach another tenant's artifact.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/real-work/artifacts/withdraw")]
public sealed class RealWorkWithdrawController(
    InferenceWorkloadValidator validator,
    RealWorkWithdrawalService withdrawals
) : ControllerBase
{
    public const string Route = "internal/v1/real-work/artifacts/withdraw";
    public const string Purpose = "REAL_WORK_ARTIFACT_WITHDRAW";
    public const string Operation = "withdrawRealWorkArtifact";
    public const string ActorSource = "PR_RUNTIME";

    [HttpPost]
    [RequestSizeLimit(4096)]
    public async Task<IActionResult> WithdrawAsync(
        [FromBody] JsonElement body,
        CancellationToken cancellationToken
    )
    {
        PlatformWorkloadContext envelope;
        try
        {
            RuntimeEventStreamReader.ValidateUniqueProperties(body);
            var digest = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            );
            envelope = await validator.RequirePlatformAsync(
                HttpContext,
                "professional-runtime",
                "business-platform",
                Purpose,
                "/" + Route,
                Operation,
                digest,
                cancellationToken,
                ActorSource
            );
        }
        catch (Exception error) when (error is InferenceWorkloadRejectedException or JsonException)
        {
            return StatusCode(403, new { code = "REAL_WORK_AUTHORITY_DENIED" });
        }

        if (
            body.ValueKind != JsonValueKind.Object
            || !TryGuid(body, "tenantId", out var tenantId)
            || !TryGuid(body, "relationshipId", out var relationshipId)
            || !TryGuid(body, "artifactId", out var artifactId)
            || body.EnumerateObject().Count() != 3
        )
            return StatusCode(400, new { code = "REAL_WORK_INVALID_REQUEST" });
        if (
            !Guid.TryParse(envelope.TenantId, out var signedTenant)
            || !Guid.TryParse(envelope.RelationshipId, out var signedRelationship)
            || signedTenant != tenantId
            || signedRelationship != relationshipId
        )
            return StatusCode(403, new { code = "REAL_WORK_AUTHORITY_DENIED" });
        try
        {
            var view = withdrawals.Withdraw(tenantId, relationshipId, artifactId);
            return Ok(new { artifactId = view.ArtifactId, status = view.Status });
        }
        catch (RealWorkConflictException error)
        {
            return StatusCode(
                error.Code == "REAL_WORK_ARTIFACT_NOT_FOUND" ? 404 : 409,
                new { code = error.Code }
            );
        }
    }

    private static bool TryGuid(JsonElement body, string name, out Guid value)
    {
        value = Guid.Empty;
        return body.TryGetProperty(name, out var property)
            && property.ValueKind == JsonValueKind.String
            && Guid.TryParse(property.GetString(), out value)
            && value != Guid.Empty;
    }
}

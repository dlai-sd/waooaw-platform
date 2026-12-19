// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.10, 6.13 (WC220-R023, WC220-R054)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The runtime tells the platform that a relationship was stopped, so the chase digests of its trial are closed. The call is an ADR-046 signed workload
/// call whose envelope names the one tenant and relationship the body names. It takes no class and no channel, closes only unread agent-declared nudges
/// and sends nothing.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/alerts/cancel-nudges")]
public sealed class AlertCancelNudgesController(
    InferenceWorkloadValidator validator,
    AgentDeclaredAlertService alerts,
    ILogger<AlertCancelNudgesController> logger
) : ControllerBase
{
    public const string Route = "internal/v1/alerts/cancel-nudges";
    public const string Purpose = "ALERT_CANCEL_NUDGES";
    public const string Operation = "cancelNudges";
    public const string ActorSource = "PR_RUNTIME";

    [HttpPost]
    [RequestSizeLimit(2048)]
    public async Task<IActionResult> CancelAsync(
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
            return StatusCode(403, new { code = "ALERT_AUTHORITY_DENIED" });
        }

        if (
            body.ValueKind != JsonValueKind.Object
            || body.EnumerateObject()
                .Any(property =>
                    property.Name is not ("schemaVersion" or "tenantId" or "relationshipId")
                )
            || !body.TryGetProperty("schemaVersion", out var version)
            || version.ValueKind != JsonValueKind.String
            || version.GetString() != "1.0"
            || !Guid.TryParse(Text(body, "tenantId"), out var tenantId)
            || !Guid.TryParse(Text(body, "relationshipId"), out var relationshipId)
            || tenantId == Guid.Empty
            || relationshipId == Guid.Empty
        )
            return StatusCode(400, new { code = "ALERT_REQUEST_INVALID" });
        if (
            !Guid.TryParse(envelope.TenantId, out var signedTenant)
            || !Guid.TryParse(envelope.RelationshipId, out var signedRelationship)
            || signedTenant != tenantId
            || signedRelationship != relationshipId
        )
            return StatusCode(403, new { code = "ALERT_AUTHORITY_DENIED" });
        var cancelled = await alerts.CancelNudgesAsync(tenantId, relationshipId, cancellationToken);
        logger.LogInformation("The trial chase was cancelled: {Count} nudge(s) closed.", cancelled);
        Response.Headers.CacheControl = "no-store";
        return Ok(new { cancelled });
    }

    private static string? Text(JsonElement body, string name) =>
        body.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

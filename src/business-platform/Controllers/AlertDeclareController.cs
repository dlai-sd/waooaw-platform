// Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §5 N1, §6, §9 (WC213-R049, WC213-R057, WC213-R059)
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
/// The runtime declares what happened; the policy answers class, channels and the WhatsApp decision. The call is an ADR-046
/// signed workload call and the signed envelope must name the same tenant and relationship as the body. A body that names a
/// class or a channel is refused, so no producer can choose either.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/alerts/declare")]
public sealed class AlertDeclareController(
    InferenceWorkloadValidator validator,
    AgentDeclaredAlertService alerts,
    ILogger<AlertDeclareController> logger
) : ControllerBase
{
    public const string Route = "internal/v1/alerts/declare";
    public const string Purpose = "ALERT_DECLARE";
    public const string Operation = "declareAlert";
    public const string ActorSource = "PR_RUNTIME";

    [HttpPost]
    [RequestSizeLimit(16384)]
    public async Task<IActionResult> DeclareAsync(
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

        try
        {
            if (GoalEngagementParser.IsGoalEngagement(body))
            {
                var engagement = GoalEngagementParser.Parse(body);
                if (
                    !Guid.TryParse(envelope.TenantId, out var engagementTenant)
                    || !Guid.TryParse(envelope.RelationshipId, out var engagementRelationship)
                    || engagementTenant != engagement.TenantId
                    || engagementRelationship != engagement.RelationshipId
                )
                    return StatusCode(403, new { code = "ALERT_AUTHORITY_DENIED" });
                var raised = await alerts.DeclareGoalEngagementAsync(engagement, cancellationToken);
                Response.Headers.CacheControl = "no-store";
                return Ok(
                    new
                    {
                        alertId = raised.AlertId,
                        @class = raised.Class,
                        channels = raised.Channels,
                        whatsappDecision = raised.WhatsAppDecision,
                        deduplicated = raised.Deduplicated,
                    }
                );
            }
            var request = AlertDeclarationParser.Parse(body);
            if (
                !Guid.TryParse(envelope.TenantId, out var signedTenant)
                || !Guid.TryParse(envelope.RelationshipId, out var signedRelationship)
                || signedTenant != request.TenantId
                || signedRelationship != request.RelationshipId
            )
                return StatusCode(403, new { code = "ALERT_AUTHORITY_DENIED" });
            var result = await alerts.DeclareAsync(request, cancellationToken);
            Response.Headers.CacheControl = "no-store";
            return Ok(
                new
                {
                    alertId = result.AlertId,
                    @class = result.Class,
                    channels = result.Channels,
                    whatsappDecision = result.WhatsAppDecision,
                    deduplicated = result.Deduplicated,
                }
            );
        }
        catch (AlertDeclarationException error)
        {
            logger.LogInformation("An alert declaration was refused with {Code}.", error.Code);
            return error.Code switch
            {
                "ALERT_DECLARATIONS_DISABLED" or "not_enabled" => StatusCode(
                    404,
                    new { code = error.Code }
                ),
                "ALERT_NOTHING_WAITING" => StatusCode(409, new { code = error.Code }),
                _ => StatusCode(400, new { code = error.Code }),
            };
        }
    }
}

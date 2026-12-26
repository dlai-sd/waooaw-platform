// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 2 (S2: the engagement-context route of the scheduler)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record EngagementContextRequest(Guid RequestId);

/// <summary>
/// The scheduler of the Professional Runtime reads one relationship's engagement context to decide whether to start a conversation about a goal. An ADR-046 signed
/// workload call: the tenant and relationship come from the signed envelope only and the body is closed to a request id. Off (<c>ProactiveEngagement:Enabled</c>,
/// which also needs <c>Scheduler:Enabled</c>) the route answers as if it did not exist. It reads and writes nothing.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/agent-operation")]
public sealed class EngagementContextController(
    InferenceWorkloadValidator validator,
    EngagementContextService context,
    IConfiguration configuration
) : ControllerBase
{
    public const string ContextRoute = "/internal/v1/agent-operation/engagement-context";
    public const string ContextPurpose = "ENGAGEMENT_CONTEXT_READ";
    public const string ContextOperation = "readEngagementContext";

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpPost("engagement-context")]
    [RequestSizeLimit(1024)]
    public async Task<IActionResult> ReadAsync([FromBody] JsonElement body, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (!EngagementSwitches.On(configuration))
            return NotFound(new { code = "not_enabled" });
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
                ContextPurpose,
                ContextRoute,
                ContextOperation,
                digest,
                ct,
                SchedulerInternalController.ActorSource
            );
        }
        catch (Exception error) when (error is InferenceWorkloadRejectedException or JsonException)
        {
            return StatusCode(403, new { code = "SCHEDULER_AUTHORITY_DENIED" });
        }
        if (
            !Guid.TryParse(envelope.TenantId, out var tenantId)
            || !Guid.TryParse(envelope.RelationshipId, out var relationshipId)
            || tenantId == Guid.Empty
            || relationshipId == Guid.Empty
        )
            return StatusCode(403, new { code = "SCHEDULER_AUTHORITY_DENIED" });
        EngagementContextRequest request;
        try
        {
            request = body.Deserialize<EngagementContextRequest>(Json) ?? throw new JsonException();
        }
        catch (JsonException)
        {
            return StatusCode(400, new { code = "request_invalid" });
        }
        if (request.RequestId == Guid.Empty)
            return StatusCode(400, new { code = "request_invalid" });
        var view = await context.ReadAsync(tenantId, relationshipId, ct);
        return view is null ? NotFound(new { code = "context_unavailable" }) : Ok(view);
    }
}

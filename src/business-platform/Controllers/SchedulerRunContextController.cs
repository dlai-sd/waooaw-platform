// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §12 GK-R009 (the run-context route of the scheduler; WC-218 package I)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record SchedulerRunContextRequest(Guid RequestId);

/// <summary>
/// The scheduler of the Professional Runtime asks for the run context of one relationship when its own memory of it is gone (a restart),
/// so the stop barrier still asks the engine instead of failing closed. An ADR-046 signed workload call for one relationship; it reads and
/// writes nothing else. Off (<c>Scheduler:Enabled</c>) the route answers as if it did not exist.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/agent-operation")]
public sealed class SchedulerRunContextController(
    InferenceWorkloadValidator validator,
    ISchedulerRunContext runContext,
    IConfiguration configuration
) : ControllerBase
{
    public const string RunContextRoute = "/internal/v1/agent-operation/run-context";
    public const string RunContextPurpose = "RUN_CONTEXT_READ";
    public const string RunContextOperation = "readRunContext";

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpPost("run-context")]
    [RequestSizeLimit(1024)]
    public async Task<IActionResult> ReadRunContextAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (!SchedulerOptions.From(configuration).Enabled)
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
                RunContextPurpose,
                RunContextRoute,
                RunContextOperation,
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
        SchedulerRunContextRequest request;
        try
        {
            request =
                body.Deserialize<SchedulerRunContextRequest>(Json) ?? throw new JsonException();
        }
        catch (JsonException)
        {
            return StatusCode(400, new { code = "request_invalid" });
        }
        if (request.RequestId == Guid.Empty)
            return StatusCode(400, new { code = "request_invalid" });
        var view = await runContext.ReadAsync(tenantId, relationshipId, ct);
        return view is null ? NotFound(new { code = "run_context_unavailable" }) : Ok(view);
    }
}

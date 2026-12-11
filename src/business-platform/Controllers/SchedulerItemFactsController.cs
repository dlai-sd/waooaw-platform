// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9, §12 GK-R006 (the item-facts route of the scheduler; WC217-R200)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046, FD-22

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record SchedulerItemFactsRequest(Guid ItemId, int Version, Guid RequestId);

/// <summary>
/// The scheduler of the Professional Runtime reads what the calendar holds about one item before it plans or publishes, so it never
/// trusts a digest or a readiness flag its caller sent. An ADR-046 signed workload call for one relationship, run as the system actor
/// <c>SCHEDULER</c>; it reads and writes nothing else. Off (<c>Scheduler:Enabled</c>) the route answers as if it did not exist.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/agent-operation/items")]
public sealed class SchedulerItemFactsController(
    InferenceWorkloadValidator validator,
    ISchedulerItemFacts facts,
    IConfiguration configuration,
    ILogger<SchedulerItemFactsController> logger
) : ControllerBase
{
    public const string FactsRoute = "/internal/v1/agent-operation/items/facts";
    public const string FactsPurpose = "ITEM_FACTS_READ";
    public const string FactsOperation = "readItemFacts";

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpPost("facts")]
    [RequestSizeLimit(4096)]
    public async Task<IActionResult> ReadFactsAsync(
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
                FactsPurpose,
                FactsRoute,
                FactsOperation,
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
        SchedulerItemFactsRequest request;
        try
        {
            request =
                body.Deserialize<SchedulerItemFactsRequest>(Json) ?? throw new JsonException();
        }
        catch (JsonException)
        {
            return StatusCode(400, new { code = "request_invalid" });
        }
        if (request.ItemId == Guid.Empty || request.Version < 1 || request.RequestId == Guid.Empty)
            return StatusCode(400, new { code = "request_invalid" });
        var context = new WorkbenchContext(
            tenantId,
            relationshipId,
            SchedulerInternalController.ActorSource,
            Guid.Empty,
            RelationshipParticipantRole.RelationshipManager,
            WorkbenchAudiences.FromRole(RelationshipParticipantRole.RelationshipManager),
            HttpContext.TraceIdentifier
        );
        var caller = new OperationCaller(
            tenantId,
            relationshipId,
            Guid.Empty,
            SchedulerActor.Name,
            context.Audience,
            context
        );
        try
        {
            return Ok(await facts.ReadAsync(caller, request.ItemId, request.Version, ct));
        }
        catch (AgentOperationException failure)
        {
            logger.LogInformation("An item-facts call was refused with {Code}.", failure.Code);
            return StatusCode(failure.Status, new { code = failure.Code });
        }
    }
}

// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9, §12 GK-R014, GK-R015 (WC216-R046, WC216-R047)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046, FD-22, FD-23, FD-24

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

/// <summary>The item is the slot, or the approved item that has one scheduled slot for <c>Version</c>; the route may carry the id instead.</summary>
[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record PublishDueRequest(Guid? ItemId, int Version, Guid RequestId);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record SlotProposalRequest(
    Guid ContentId,
    int Version,
    string PlatformId,
    DateOnly Date,
    string? PlannerReason,
    Guid RequestId
);

/// <summary>
/// The scheduler of the Professional Runtime calls the calendar here: it proposes a slot for an approved version and, at the slot,
/// triggers the publish. Every call is an ADR-046 signed workload call whose envelope names the one relationship it is for, and it runs
/// as the system actor <c>SCHEDULER</c>, which can neither approve nor confirm. Off (<c>Scheduler:Enabled</c>) the routes answer as if
/// they did not exist. The workload validator accepts a fixed path only, so the workflow uses the two fixed routes; the
/// <c>{itemId}:publish-due</c> form of the contract is served for the same call.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/agent-operation/items")]
public sealed class SchedulerInternalController(
    InferenceWorkloadValidator validator,
    AgentOperationService operation,
    IConfiguration configuration,
    ILogger<SchedulerInternalController> logger
) : ControllerBase
{
    public const string PublishDueRoute = "/internal/v1/agent-operation/items/publish-due";
    public const string PublishDuePurpose = "PUBLISH_DUE";
    public const string PublishDueOperation = "publishDue";
    public const string SlotProposalRoute = "/internal/v1/agent-operation/items/slot-proposals";
    public const string SlotProposalPurpose = "SLOT_PROPOSE";
    public const string SlotProposalOperation = "proposeSlot";
    public const string ActorSource = "PR_RUNTIME";

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpPost("publish-due")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> PublishDueAsync([FromBody] JsonElement body, CancellationToken ct) =>
        RunAsync<PublishDueRequest>(
            body,
            PublishDueRoute,
            PublishDuePurpose,
            PublishDueOperation,
            (caller, request) =>
                request.ItemId is { } itemId && request.Version >= 1
                    ? PublishDueResultAsync(caller, itemId, request, ct)
                    : Task.FromResult<object?>(null),
            ct
        );

    [HttpPost("{itemId:guid}:publish-due")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> PublishDueForItemAsync(
        Guid itemId,
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<PublishDueRequest>(
            body,
            HttpContext.Request.Path.Value ?? "",
            PublishDuePurpose,
            PublishDueOperation,
            (caller, request) =>
                request.ItemId is null || request.ItemId == itemId
                    ? PublishDueResultAsync(caller, itemId, request, ct)
                    : Task.FromResult<object?>(null),
            ct
        );

    [HttpPost("slot-proposals")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> ProposeSlotAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<SlotProposalRequest>(
            body,
            SlotProposalRoute,
            SlotProposalPurpose,
            SlotProposalOperation,
            async (caller, request) =>
            {
                if (request.Version < 1 || request.RequestId == Guid.Empty)
                    return null;
                var slot = await operation.ProposeSlotAsync(
                    caller,
                    new SlotProposal(
                        request.ContentId,
                        request.Version,
                        request.PlatformId,
                        request.Date,
                        request.PlannerReason
                    ),
                    ct
                );
                return new
                {
                    itemId = slot.ItemId,
                    state = slot.State,
                    date = slot.StartDate,
                    proposal = true,
                };
            },
            ct
        );

    private async Task<object?> PublishDueResultAsync(
        OperationCaller caller,
        Guid itemId,
        PublishDueRequest request,
        CancellationToken ct
    )
    {
        if (request.RequestId == Guid.Empty)
            return null;
        var result = await operation.PublishDueAsync(caller, itemId, request.Version, ct);
        logger.LogInformation(
            "Publish-due {RequestId} answered {State} {Code}.",
            request.RequestId,
            result.State,
            result.Code
        );
        return new
        {
            state = result.State,
            code = result.Code,
            receiptRef = result.ReceiptRef,
        };
    }

    /// <summary>A <c>null</c> answer from the action means the body was not a valid request.</summary>
    private async Task<IActionResult> RunAsync<TRequest>(
        JsonElement body,
        string route,
        string purpose,
        string operationName,
        Func<OperationCaller, TRequest, Task<object?>> act,
        CancellationToken ct
    )
        where TRequest : class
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
                purpose,
                route,
                operationName,
                digest,
                ct,
                ActorSource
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
        TRequest request;
        try
        {
            request = body.Deserialize<TRequest>(Json) ?? throw new JsonException();
        }
        catch (JsonException)
        {
            return StatusCode(400, new { code = "request_invalid" });
        }
        // The same system caller as the runtime's proposal intake: no participant, so no person's authority is borrowed.
        var context = new WorkbenchContext(
            tenantId,
            relationshipId,
            ActorSource,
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
            var answer = await act(caller, request);
            return answer is null ? StatusCode(400, new { code = "request_invalid" }) : Ok(answer);
        }
        catch (AgentOperationException failure)
        {
            logger.LogInformation("A scheduler call was refused with {Code}.", failure.Code);
            return StatusCode(failure.Status, new { code = failure.Code });
        }
    }
}

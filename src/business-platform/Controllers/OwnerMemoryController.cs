// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6: the owner's controls over what the platform remembers of what they said)
// Constitutional basis: C-001, C-023, C-059, C-062, C-063, FD-22

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record OwnerMemoryCorrectionRequest(string Key, string Text);

public sealed record OwnerMemoryRetractionRequest(string Key);

/// <summary>
/// The owner lists, corrects and retracts what the platform remembers of what they said. The owner is a signed-in participant of the relationship in the
/// route; anyone else gets <c>not found</c>. Only the relationship in the route is ever read or written. It is on only while owner statements are.
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/employment/relationships/{relationshipId:guid}/owner-memory")]
public sealed class OwnerMemoryController(
    IConfiguration configuration,
    IInboxOwnerAccess access,
    IOwnerMemoryService memory,
    EngagementPreferenceService preferences
) : ControllerBase
{
    [HttpGet("engagement-preferences")]
    public Task<IActionResult> GetPreferencesAsync(Guid relationshipId, CancellationToken ct) =>
        RunAsync(
            relationshipId,
            async tenantId => (object)await preferences.ReadAsync(tenantId, relationshipId, ct),
            ct,
            requireEngagement: true
        );

    [HttpPut("engagement-preferences")]
    [RequestSizeLimit(1024)]
    public Task<IActionResult> SetPreferencesAsync(
        Guid relationshipId,
        [FromBody] System.Text.Json.JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async tenantId =>
                (object)await preferences.SetAsync(tenantId, relationshipId, body, ct),
            ct,
            requireEngagement: true
        );

    [HttpGet]
    public Task<IActionResult> ListAsync(Guid relationshipId, CancellationToken ct) =>
        RunAsync(
            relationshipId,
            async tenantId => new { items = await memory.ListAsync(tenantId, relationshipId, ct) },
            ct
        );

    [HttpPost("corrections")]
    public Task<IActionResult> CorrectAsync(
        Guid relationshipId,
        [FromBody] OwnerMemoryCorrectionRequest request,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async tenantId =>
            {
                await memory.CorrectAsync(tenantId, relationshipId, request.Key, request.Text, ct);
                return new { corrected = request.Key };
            },
            ct
        );

    [HttpPost("retractions")]
    public Task<IActionResult> RetractAsync(
        Guid relationshipId,
        [FromBody] OwnerMemoryRetractionRequest request,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async tenantId =>
            {
                await memory.RetractAsync(tenantId, relationshipId, request.Key, ct);
                return new { retracted = request.Key };
            },
            ct
        );

    private async Task<IActionResult> RunAsync(
        Guid relationshipId,
        Func<Guid, Task<object>> work,
        CancellationToken ct,
        bool requireEngagement = false
    )
    {
        if (!MemorySwitches.On(configuration, MemorySwitches.OwnerStatements))
            return NotFound(new { code = "owner_memory_not_enabled" });
        if (
            requireEngagement
            && !string.Equals(
                configuration[Waooaw.BusinessPlatform.Services.Alerts.EngagementSwitches.Enabled],
                "true",
                StringComparison.OrdinalIgnoreCase
            )
        )
            return NotFound(new { code = "not_enabled" });
        if (
            HttpContext.Items[CustomerMembershipMiddleware.MembershipItem]
                is not CustomerWorkspaceMembership membership
            || !await access.IsActiveParticipantAsync(
                membership.TenantId,
                membership.AccountId,
                relationshipId,
                ct
            )
        )
            return NotFound(new { code = "relationship_not_accessible" });
        try
        {
            return Ok(await work(membership.TenantId));
        }
        catch (ContextRequestException error)
        {
            return error.Message switch
            {
                "owner_memory_not_found" => NotFound(new { code = error.Message }),
                "owner_memory_retracted" => Conflict(new { code = error.Message }),
                _ => BadRequest(new { code = error.Message }),
            };
        }
    }
}

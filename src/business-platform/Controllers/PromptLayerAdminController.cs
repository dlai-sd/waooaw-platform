// Implements: architecture/reference/components/dma-group-d-inference-build-pack.md §6 (prompt layer publish, retire, replay gate)
// Constitutional basis: C-023, C-059, C-062, C-063
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record DraftPromptLayerRequest(string Layer, string Name, string Text);

public sealed record PublishPromptLayerRequest(string ReportDigest, bool Passed);

/// <summary>Founder-only prompt layer registry. Drafts and publishes are writes and need a fresh step-up.</summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/admin/prompt-layers")]
public sealed class PromptLayerAdminController(PromptLayerService layers, IPromptLayerStore store)
    : ControllerBase
{
    private static readonly JsonSerializerOptions BodyOptions = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpGet("{name}/{version:int}")]
    public async Task<IActionResult> GetAsync(string name, int version, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, "PROMPT_LAYER") is { } refused)
            return refused;
        var found = await store.FindAsync(name, version, ct);
        return found is null
            ? FounderAdminGate.Problem(
                404,
                "PROMPT_LAYER_NOT_FOUND",
                "That layer version does not exist."
            )
            : Ok(found);
    }

    [HttpPost]
    public async Task<IActionResult> DraftAsync(
        [FromBody] DraftPromptLayerRequest request,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, true, "PROMPT_LAYER") is { } refused)
            return refused;
        if (
            request.Layer is not ("L1" or "L2" or "L3" or "L4")
            || string.IsNullOrWhiteSpace(request.Text)
        )
            return FounderAdminGate.Problem(
                400,
                "PROMPT_LAYER_INVALID",
                "A layer of L1 to L4 and its text are required."
            );
        try
        {
            var created = await layers.DraftAsync(
                request.Layer,
                request.Name,
                request.Text,
                FounderAdminGate.Subject(User)!,
                ct
            );
            return StatusCode(201, created);
        }
        catch (PromptLayerException problem)
        {
            return FounderAdminGate.Problem(
                422,
                problem.Code.ToUpperInvariant(),
                "The layer was refused."
            );
        }
    }

    [HttpPost("{layerId:guid}/publish")]
    public async Task<IActionResult> PublishAsync(
        Guid layerId,
        [FromBody] PublishPromptLayerRequest request,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, true, "PROMPT_LAYER") is { } refused)
            return refused;
        if (await store.FindByIdAsync(layerId, ct) is not { Status: "DRAFT" })
            return FounderAdminGate.Problem(
                409,
                "PROMPT_LAYER_NOT_DRAFT",
                "Only a draft layer can be published."
            );
        try
        {
            return Ok(
                await layers.PublishAsync(
                    layerId,
                    new ReplayReport(request.ReportDigest, request.Passed),
                    ct
                )
            );
        }
        catch (PromptLayerException problem)
        {
            return FounderAdminGate.Problem(
                422,
                problem.Code.ToUpperInvariant(),
                "The layer was refused."
            );
        }
    }

    [HttpPost("{layerId:guid}/retire")]
    public async Task<IActionResult> RetireAsync(Guid layerId, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, true, "PROMPT_LAYER") is { } refused)
            return refused;
        await layers.RetireAsync(layerId, ct);
        return NoContent();
    }
}

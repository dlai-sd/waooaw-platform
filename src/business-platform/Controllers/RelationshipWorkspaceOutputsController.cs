// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R061, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AiNativeTrial;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The latest output declarations of one relationship and its tab states. With the Founder switch <c>ai_native_trial_ui</c> off it answers
/// <c>switchOn: false</c> with no outputs and the closed tab states, so nothing of the delivered behaviour changes (WC220-R056).
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/relationships/{relationshipId:guid}/workspace/outputs")]
[Route("api/v1/employment/relationships/{relationshipId:guid}/workspace/outputs")]
public sealed class RelationshipWorkspaceOutputsController(
    EmploymentRelationshipService relationships,
    WorkspaceOutputsService outputs,
    IConfiguration configuration
) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetOutputsAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var capabilities = ChannelCapabilities.Parse(
            Request.Headers[ChannelCapabilities.HeaderName].FirstOrDefault()
        );
        if (capabilities is null)
            return OutputsProblem(400, "RELATIONSHIP_WORKSPACE_REQUEST_INVALID");
        if (
            !HttpContext.Items.TryGetValue(TenantIsolationMiddleware.TenantIdItemKey, out var value)
            || value is not string text
            || !Guid.TryParse(text, out var tenantId)
            || !CustomerParticipant.TryGetId(HttpContext, out var participantId)
            || !await relationships.IsActiveParticipantAsync(
                tenantId,
                relationshipId,
                participantId,
                cancellationToken
            )
            || await relationships.GetAsync(tenantId, relationshipId, cancellationToken) is null
        )
            return OutputsProblem(404, "RELATIONSHIP_WORKSPACE_NOT_ACCESSIBLE");
        var switchOn = AiNativeTrialSwitch.IsOn(configuration);
        var view = switchOn
            ? await outputs.ReadAsync(tenantId, relationshipId, capabilities, cancellationToken)
            : outputs.Closed();
        Response.Headers.CacheControl = "no-store";
        return Ok(
            new
            {
                schemaVersion = "1.0",
                relationshipId,
                switchOn,
                outputs = view.Outputs,
                fallback = view.Fallback,
                tabs = new
                {
                    induct = view.Tabs.Induct,
                    goals = view.Tabs.Goals,
                    operations = view.Tabs.Operations,
                },
                asOf = view.AsOf,
                sources = view.Sources?.Select(source => new
                {
                    sourceId = source.SourceId,
                    label = source.Label,
                    state = source.State,
                    asOf = source.AsOf,
                }),
                offerConnection = view.OfferConnection,
            }
        );
    }

    private ObjectResult OutputsProblem(int status, string code)
    {
        var problem = StatusCode(
            status,
            new
            {
                type = $"https://waooaw.com/problems/{code.ToLowerInvariant().Replace('_', '-')}",
                title = "The relationship workspace request could not be completed",
                status,
                code,
                correlationId = User.FindFirstValue("correlation_id") ?? Guid.NewGuid().ToString(),
            }
        );
        problem.ContentTypes.Add("application/problem+json");
        return problem;
    }
}

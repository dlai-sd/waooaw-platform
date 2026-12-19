// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.1 to §6.8 (WC220-R031 to WC220-R035, WC220-R048, WC220-R055, WC220-R057)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Claims;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.TrialEndHire;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record ConfirmHirePlanRequest(string? PlanDigest, string? Confirmation);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record TrialFunnelEventRequest(string? Event, string? DomainTag, string? PathTag);

/// <summary>
/// The end of a trial and the hire, for the owner: days left and the one step to hire, the "what we did together" story, the hire start date,
/// the plan to approve after payment, and the place of a waiting trial start. With the Founder switch <c>trial_end_hire_enabled</c> off every
/// read answers <c>switchOn: false</c> with nothing else and the confirmation is unavailable, so the delivered behaviour is unchanged
/// (WC220-R056). Dates and days are billing's; nothing here computes a trial date.
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1")]
public sealed class TrialEndHireController(
    EmploymentRelationshipService relationships,
    TrialStatusService status,
    TrialStoryService story,
    HireStartService hireStart,
    HireGoalConfirmationService goalConfirmation,
    TrialAdmissionGate gate,
    TrialFunnelService funnel,
    IConfiguration configuration
) : ControllerBase
{
    [HttpGet("employment/relationships/{relationshipId:guid}/trial-status")]
    public async Task<IActionResult> GetStatusAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, _, refused) = await AccessAsync(relationshipId, cancellationToken);
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Off(relationshipId);
        var view = await status.GetAsync(tenantId, relationshipId, cancellationToken);
        return view is null
            ? Problem404()
            : Answer(
                new
                {
                    relationshipId,
                    switchOn = true,
                    trial = view,
                }
            );
    }

    [HttpGet("employment/relationships/{relationshipId:guid}/trial-story")]
    public async Task<IActionResult> GetStoryAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, _, refused) = await AccessAsync(relationshipId, cancellationToken);
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Off(relationshipId);
        var view = await story.GetAsync(tenantId, relationshipId, cancellationToken);
        return view is null
            ? Problem404()
            : Answer(
                new
                {
                    relationshipId,
                    switchOn = true,
                    available = view.Available,
                    phase = view.Phase,
                    daysLeft = view.DaysLeft,
                    endsAt = view.EndsAt,
                    hireStep = view.HireStep,
                    story = view.Story is null
                        ? null
                        : new
                        {
                            componentKind = "STORY",
                            state = "WAITING_ON_YOU",
                            data = new
                            {
                                lines = view.Story.Lines.Select(line => new
                                {
                                    kind = line.Kind,
                                    text = line.Text,
                                    evidenceRef = line.EvidenceRef,
                                }),
                                next = view.Story.Next.Select(text => new { text }),
                                limits = view.Story.Limits,
                            },
                            sources = view.Story.Sources,
                        },
                }
            );
    }

    [HttpGet("employment/relationships/{relationshipId:guid}/hire-start")]
    public async Task<IActionResult> GetHireStartAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, _, refused) = await AccessAsync(relationshipId, cancellationToken);
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Off(relationshipId);
        return Answer(
            new
            {
                relationshipId,
                switchOn = true,
                hireStart = await hireStart.GetAsync(tenantId, relationshipId, cancellationToken),
            }
        );
    }

    [HttpGet("employment/relationships/{relationshipId:guid}/hire-plan")]
    public async Task<IActionResult> GetHirePlanAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, _, refused) = await AccessAsync(relationshipId, cancellationToken);
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Off(relationshipId);
        return Answer(
            new
            {
                relationshipId,
                switchOn = true,
                plan = await goalConfirmation.PlanAsync(
                    tenantId,
                    relationshipId,
                    cancellationToken
                ),
            }
        );
    }

    [HttpPost("employment/relationships/{relationshipId:guid}/hire-plan/confirm")]
    public async Task<IActionResult> ConfirmHirePlanAsync(
        Guid relationshipId,
        [FromBody] ConfirmHirePlanRequest? request,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, participantId, refused) = await AccessAsync(
            relationshipId,
            cancellationToken
        );
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Refusal(404, "TRIAL_END_HIRE_NOT_AVAILABLE");
        if (request is null)
            return Refusal(400, "HIRE_PLAN_REQUEST_INVALID");
        var result = await goalConfirmation.ConfirmAsync(
            tenantId,
            relationshipId,
            participantId,
            request.PlanDigest,
            request.Confirmation,
            cancellationToken
        );
        var code = result.Outcome switch
        {
            GoalConfirmationOutcomes.Confirmed or GoalConfirmationOutcomes.AlreadyConfirmed => 200,
            GoalConfirmationOutcomes.NotATrialHire => 404,
            _ => 409,
        };
        Response.Headers.CacheControl = "no-store";
        return StatusCode(code, new { relationshipId, result });
    }

    [HttpGet("employment/relationships/{relationshipId:guid}/trial-retention")]
    public async Task<IActionResult> GetRetentionAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, _, refused) = await AccessAsync(relationshipId, cancellationToken);
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Off(relationshipId);
        var view = await status.GetAsync(tenantId, relationshipId, cancellationToken);
        return view is null
            ? Problem404()
            : Answer(
                new
                {
                    relationshipId,
                    switchOn = true,
                    trialId = view.TrialId,
                    status = view.Status,
                    retention = view.Retention,
                    hireStep = view.HireStep,
                }
            );
    }

    /// <summary>The place of a trial start that is waiting for room or for the Founder to reopen starts.</summary>
    [HttpGet("acquisition/queue/{intentId:guid}")]
    public async Task<IActionResult> GetQueueAsync(
        Guid intentId,
        CancellationToken cancellationToken
    )
    {
        if (!TryTenant(out var tenantId))
            return Refusal(404, "TRIAL_QUEUE_NOT_ACCESSIBLE");
        if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.DailyCeilingKey))
            return Answer(new { intentId, switchOn = false });
        var state = await gate.StateAsync(tenantId, intentId, cancellationToken);
        return state is null
            ? Refusal(404, "TRIAL_QUEUE_NOT_FOUND")
            : Answer(
                new
                {
                    intentId,
                    switchOn = true,
                    queuedAdmission = state,
                }
            );
    }

    /// <summary>One bounded funnel event of a journey step. A name outside the vocabulary or a tag outside its shape is refused; nothing personal is stored.</summary>
    [HttpPost("analytics/trial-funnel-events")]
    public async Task<IActionResult> RecordFunnelEventAsync(
        [FromBody] TrialFunnelEventRequest? request,
        CancellationToken cancellationToken
    )
    {
        if (request?.Event is null)
            return Refusal(400, "TRIAL_FUNNEL_EVENT_INVALID");
        if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.FunnelKey))
            return Accepted(new { recorded = false, switchOn = false });
        var recorded = await funnel.RecordAsync(
            request.Event,
            request.DomainTag,
            request.PathTag,
            cancellationToken
        );
        return recorded
            ? Accepted(new { recorded = true, switchOn = true })
            : Refusal(400, "TRIAL_FUNNEL_EVENT_INVALID");
    }

    private bool EndHireOn() =>
        TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.EndHireKey);

    private bool TryTenant(out Guid tenantId)
    {
        tenantId = Guid.Empty;
        return HttpContext.Items.TryGetValue(
                TenantIsolationMiddleware.TenantIdItemKey,
                out var value
            )
            && value is string text
            && Guid.TryParse(text, out tenantId);
    }

    private async Task<(Guid TenantId, Guid ParticipantId, IActionResult? Refused)> AccessAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (
            !TryTenant(out var tenantId)
            || !CustomerParticipant.TryGetId(HttpContext, out var participantId)
            || !await relationships.IsActiveParticipantAsync(
                tenantId,
                relationshipId,
                participantId,
                cancellationToken
            )
            || await relationships.GetAsync(tenantId, relationshipId, cancellationToken) is null
        )
            return (Guid.Empty, Guid.Empty, Problem404());
        return (tenantId, participantId, null);
    }

    private IActionResult Off(Guid relationshipId) =>
        Answer(new { relationshipId, switchOn = false });

    private IActionResult Answer(object body)
    {
        Response.Headers.CacheControl = "no-store";
        return Ok(body);
    }

    private ObjectResult Problem404() => Refusal(404, "TRIAL_END_HIRE_NOT_ACCESSIBLE");

    private ObjectResult Refusal(int statusCode, string code)
    {
        var problem = StatusCode(
            statusCode,
            new
            {
                type = $"https://waooaw.com/problems/{code.ToLowerInvariant().Replace('_', '-')}",
                title = "The trial request could not be completed",
                status = statusCode,
                code,
                correlationId = User.FindFirstValue("correlation_id") ?? Guid.NewGuid().ToString(),
            }
        );
        problem.ContentTypes.Add("application/problem+json");
        return problem;
    }
}

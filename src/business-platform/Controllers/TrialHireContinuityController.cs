// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S04 induction continuity, S08 package suitability); validation/evidence/wc232/offices/EA-1-determination.md §4 (API05)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialEndHire;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// Two read-only projections over records that already exist: what a hire carries over from its trial, and whether the hired package agrees with the
/// producer's recommendation. Same identity, membership, tenant scope and Founder switch as the trial and hire reads next to it. GET only, nothing is
/// written, so a repeat answers the same.
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1")]
public sealed class TrialHireContinuityController(
    EmploymentRelationshipService relationships,
    TrialHireContinuityService continuity,
    PackageFitService packageFit,
    IConfiguration configuration
) : ControllerBase
{
    private const string SchemaVersion = "1.0";

    [HttpGet("employment/relationships/{relationshipId:guid}/trial-hire-continuity")]
    public async Task<IActionResult> GetContinuityAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, refused) = await AccessAsync(relationshipId, cancellationToken);
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Answer(
                new
                {
                    schemaVersion = SchemaVersion,
                    relationshipId,
                    switchOn = false,
                }
            );
        var view = await continuity.ReadAsync(tenantId, relationshipId, cancellationToken);
        return Answer(
            new
            {
                schemaVersion = SchemaVersion,
                relationshipId,
                switchOn = true,
                trialHire = view.TrialHire,
                link = view.Link is null
                    ? null
                    : new
                    {
                        kind = view.Link.Kind,
                        linkedAt = view.Link.LinkedAt,
                        sourceTrialId = view.Link.SourceTrialId,
                        trialRelationshipId = view.Link.TrialRelationshipId,
                    },
                carried = view.Carried.Select(item => new
                {
                    kind = item.Kind,
                    @ref = item.Ref,
                    sourceTrialId = item.SourceTrialId,
                }),
                pieces = view.Pieces.Select(piece => new
                {
                    kind = piece.Kind,
                    state = piece.State,
                    outputId = piece.OutputId,
                    declaredAt = piece.DeclaredAt,
                    sourceTrialId = piece.SourceTrialId,
                    sourceRelationshipId = piece.SourceRelationshipId,
                }),
            }
        );
    }

    [HttpGet("employment/relationships/{relationshipId:guid}/package-fit")]
    public async Task<IActionResult> GetPackageFitAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var (tenantId, refused) = await AccessAsync(relationshipId, cancellationToken);
        if (refused is not null)
            return refused;
        if (!EndHireOn())
            return Answer(
                new
                {
                    schemaVersion = SchemaVersion,
                    relationshipId,
                    switchOn = false,
                }
            );
        CustomerParticipant.TryGetId(HttpContext, out var participantId);
        var correlation = User.FindFirstValue("correlation_id") ?? Guid.NewGuid().ToString("D");
        var access = new CustomerBillingAccess(
            tenantId,
            participantId,
            User.FindFirstValue("sub") ?? participantId.ToString("D"),
            correlation
        );
        var view = await packageFit.ReadAsync(access, relationshipId, cancellationToken);
        return Answer(
            new
            {
                schemaVersion = SchemaVersion,
                relationshipId,
                switchOn = true,
                state = view.State,
                hiredPackageCode = view.HiredPackageCode,
                recommendation = view.Recommendation,
                hiredFit = view.HiredFit,
                source = view.Source is null
                    ? null
                    : new
                    {
                        componentKind = view.Source.ComponentKind,
                        outputId = view.Source.OutputId,
                        declaredAt = view.Source.DeclaredAt,
                        relationship = view.Source.Relationship,
                        sourceTrialId = view.Source.SourceTrialId,
                    },
                hiredPackageBasis = view.HiredPackageBasis,
                limitations = view.HiredPackageBasis == HiredPackageBases.QuotedBeforeBillingStarts
                    ? new[] { "HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE" }
                    : Array.Empty<string>(),
            }
        );
    }

    private bool EndHireOn() =>
        TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.EndHireKey);

    private async Task<(Guid TenantId, IActionResult? Refused)> AccessAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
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
            return (Guid.Empty, Refusal(404, "TRIAL_END_HIRE_NOT_ACCESSIBLE"));
        return (tenantId, null);
    }

    private IActionResult Answer(object body)
    {
        Response.Headers.CacheControl = "no-store";
        return Ok(body);
    }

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

// Implements: work-contracts/WC-134-runtime-generation-and-reconciliation-policy.md §3, §9.1
// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md D1, D9
// Constitutional basis: C-023, C-059, C-063, C-088

using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// Founder approval of the model that answers one relationship's chat for one admitted skill. Reading needs the Founder;
/// approving also needs a fresh strong sign-in. Every approval is recorded with who approved it, when, and its digests.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/admin/relationships/{tenantId:guid}/{relationshipId:guid}/inference-bindings")]
public sealed class ConversationInferenceApprovalsController(
    ConversationInferenceBindingApprovalService approvals,
    TimeProvider clock,
    ILogger<ConversationInferenceApprovalsController> logger
) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        IsFounder()
            ? Ok(new { items = await approvals.ListAsync(tenantId, relationshipId, ct) })
            : Denied();

    [HttpPost]
    public async Task<IActionResult> ApproveAsync(
        Guid tenantId,
        Guid relationshipId,
        [FromBody] ConversationInferenceApprovalRequest? body,
        CancellationToken ct
    )
    {
        if (!IsFounder())
            return Denied();
        if (!PlatformRoles.HasStepUp(User, clock.GetUtcNow()))
            return StatusCode(403, new { code = "INFERENCE_APPROVAL_STEP_UP_REQUIRED" });
        if (body is null)
            return StatusCode(422, new { code = "INVALID_APPROVAL" });
        try
        {
            var actor =
                User.FindFirstValue("sub")
                ?? User.FindFirstValue(ClaimTypes.NameIdentifier)
                ?? "founder";
            var result = await approvals.ApproveAsync(tenantId, relationshipId, body, actor, ct);
            logger.LogInformation(
                "Inference binding {Outcome} for skill {SkillId} binding {BindingId}.",
                result.Outcome,
                result.SkillId,
                result.BindingId
            );
            return Ok(result);
        }
        catch (ConversationInferenceApprovalException failure)
        {
            return StatusCode(
                failure.Status,
                new { code = failure.Code, detail = failure.Message }
            );
        }
    }

    private bool IsFounder()
    {
        Response.Headers.CacheControl = "no-store";
        return User.Identity?.IsAuthenticated == true
            && (
                User.IsInRole(PlatformRoles.Founder)
                || User.Claims.Where(claim =>
                        claim.Type is ClaimTypes.Role or "role" or "participant_role"
                    )
                    .Any(claim =>
                        string.Equals(
                            claim.Value,
                            PlatformRoles.Founder,
                            StringComparison.OrdinalIgnoreCase
                        )
                    )
            );
    }

    private ObjectResult Denied() => StatusCode(403, new { code = "INFERENCE_APPROVAL_FORBIDDEN" });
}

// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.9 (WC229-R051; CT-K03 and CT-F11)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.PlatformNotices;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The customer's explicit request for help from the portal. The caller is a signed-in participant of the relationship in the route; anyone else gets
/// <c>not found</c>. It raises the existing floor-class alert and nothing else: no model, no professional capacity, no ceiling lifted, no work authorised, and no
/// promise of a person. It exists only where escalation is switched on (<c>Escalation:Enabled</c>); otherwise the route is not found.
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/employment/relationships/{relationshipId:guid}/escalation")]
public sealed class OwnerEscalationController(
    IInboxOwnerAccess access,
    IOwnerEscalation? escalation = null
) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> RequestAsync(Guid relationshipId, CancellationToken ct)
    {
        if (escalation is null)
            return NotFound(new { code = "escalation_not_enabled" });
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
        var receipt = await escalation.RequestAsync(membership.TenantId, relationshipId, ct);
        return Ok(new { raised = receipt.Raised });
    }
}

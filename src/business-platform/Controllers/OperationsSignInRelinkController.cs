// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R001
// Constitutional basis: C-005, C-023, C-026, C-059, C-063

using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Operations;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Founder re-links a registered customer whose sign-in changed (their Keycloak user was deleted and created again)
/// to the new sign-in. Founder only, with a fresh step-up; the answer names the outcome and nothing else.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/operations/customers")]
public sealed class OperationsSignInRelinkController(ISignInRelink relink, TimeProvider clock)
    : ControllerBase
{
    [HttpPost("{registrationId:guid}/relink-sign-in")]
    public async Task<IActionResult> RelinkAsync(Guid registrationId, CancellationToken ct)
    {
        if (!IsFounder())
            return StatusCode(403, new { code = "OPERATIONS_FORBIDDEN" });
        if (!PlatformRoles.HasStepUp(User, clock.GetUtcNow()))
            return StatusCode(403, new { code = "OPERATIONS_STEP_UP_REQUIRED" });
        var outcome = await relink.RelinkAsync(registrationId, ct);
        var code = outcome switch
        {
            SignInRelinkOutcome.Relinked => "RELINKED",
            SignInRelinkOutcome.Restored => "RESTORED",
            SignInRelinkOutcome.AlreadyCurrent => "ALREADY_CURRENT",
            SignInRelinkOutcome.NoNewSignIn => "NO_NEW_SIGN_IN",
            SignInRelinkOutcome.Ambiguous => "AMBIGUOUS_SIGN_IN",
            SignInRelinkOutcome.NewSignInAlreadyBound => "NEW_SIGN_IN_ALREADY_BOUND",
            SignInRelinkOutcome.Unavailable => "SIGN_IN_LOOKUP_UNAVAILABLE",
            _ => "NOT_ELIGIBLE",
        };
        return outcome switch
        {
            SignInRelinkOutcome.Relinked
                or SignInRelinkOutcome.Restored
                or SignInRelinkOutcome.AlreadyCurrent => Ok(
                new { schemaVersion = "1.0.0", outcome = code }
            ),
            SignInRelinkOutcome.Unavailable => StatusCode(503, new { code }),
            _ => Conflict(new { code }),
        };
    }

    private bool IsFounder() =>
        User.IsInRole(PlatformRoles.Founder)
        || User.Claims.Where(claim => claim.Type is ClaimTypes.Role or "role" or "participant_role")
            .Any(claim =>
                string.Equals(
                    claim.Value,
                    PlatformRoles.Founder,
                    StringComparison.OrdinalIgnoreCase
                )
            );
}

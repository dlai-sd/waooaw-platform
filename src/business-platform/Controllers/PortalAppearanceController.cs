// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R001, WC203-R004
// Constitutional basis: C-023, C-026, C-059, C-063

using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record ReplacePortalAppearanceRequest(string SchemaVersion, string Appearance);

/// <summary>
/// The look and layout a person keeps on the account, so they follow the person across devices. It belongs to the
/// signed-in person, not to a customer workspace, so a Founder or a staff member with no customer record has it too. It
/// is cosmetic only and is checked against the known choices, so it can carry no free text.
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute]
[Route("api/v1/identity/settings/appearance")]
public sealed class PortalAppearanceController(IPortalAppearanceStore store) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetAsync(CancellationToken ct)
    {
        if (!TryGetActor(out var issuer, out var subject))
            return Unauthorized();
        return Ok(Reply(await store.GetAsync(issuer, subject, ct)));
    }

    [HttpPut]
    public async Task<IActionResult> ReplaceAsync(
        [FromBody] ReplacePortalAppearanceRequest request,
        CancellationToken ct
    )
    {
        if (!TryGetActor(out var issuer, out var subject))
            return Unauthorized();
        if (request.SchemaVersion != "1" || !PortalAppearance.IsValid(request.Appearance))
            return Problem(statusCode: 400, title: "Invalid appearance");
        await store.SaveAsync(issuer, subject, request.Appearance ?? string.Empty, ct);
        return Ok(Reply(request.Appearance ?? string.Empty));
    }

    private static object Reply(string appearance) => new { schemaVersion = "1", appearance };

    private bool TryGetActor(out string issuer, out string subject)
    {
        issuer = User.FindFirstValue("iss") ?? "keycloak-local";
        subject =
            User.FindFirstValue(ClaimTypes.NameIdentifier)
            ?? User.FindFirstValue("sub")
            ?? string.Empty;
        return subject.Length > 0;
    }
}

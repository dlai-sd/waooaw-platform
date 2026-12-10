// Implements: work-contracts/WC-212-skill-engine.md WC212-R051 (publish) and the Founder-only kill switch story
// Constitutional basis: C-023, C-059, C-063
using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc;

namespace Waooaw.BusinessPlatform.Services.PlatformAccess;

/// <summary>Founder-only gate and RFC 7807 problems shared by the WC-212 admin controllers (prompt layers, kill switch).</summary>
public static class FounderAdminGate
{
    /// <summary>Returns a problem result when the caller may not act, or null when the Founder is signed in (and stepped up for a write).</summary>
    public static IActionResult? Refuse(ClaimsPrincipal user, bool write, string codePrefix)
    {
        var subject = Subject(user);
        if (user.Identity?.IsAuthenticated != true || string.IsNullOrWhiteSpace(subject))
            return Problem(
                401,
                $"{codePrefix}_FORBIDDEN",
                "A signed-in administrator is required."
            );
        if (!IsFounder(user))
            return Problem(
                403,
                $"{codePrefix}_FORBIDDEN",
                "Only the Founder may use this operation."
            );
        if (write && !PlatformRoles.HasStepUp(user, DateTimeOffset.UtcNow))
            return Problem(
                403,
                $"{codePrefix}_STEP_UP_REQUIRED",
                "This operation needs a fresh step-up authentication."
            );
        return null;
    }

    public static string? Subject(ClaimsPrincipal user) =>
        user.FindFirstValue("participant_id")
        ?? user.FindFirstValue(ClaimTypes.NameIdentifier)
        ?? user.FindFirstValue("sub");

    private static bool IsFounder(ClaimsPrincipal user) =>
        user.IsInRole(PlatformRoles.Founder)
        || user.Claims.Where(claim => claim.Type is ClaimTypes.Role or "role" or "participant_role")
            .Any(claim =>
                string.Equals(
                    claim.Value,
                    PlatformRoles.Founder,
                    StringComparison.OrdinalIgnoreCase
                )
            );

    public static IActionResult Problem(int status, string code, string detail)
    {
        var words = code.ToLowerInvariant().Replace('_', ' ');
        var content = new SortedDictionary<string, object?>(StringComparer.Ordinal)
        {
            ["type"] = $"https://waooaw.com/problems/{code.ToLowerInvariant().Replace('_', '-')}",
            ["title"] = char.ToUpperInvariant(words[0]) + words[1..],
            ["status"] = status,
            ["code"] = code,
            ["correlationId"] = Guid.NewGuid().ToString("D"),
            ["detail"] = detail,
        };
        return new ContentResult
        {
            StatusCode = status,
            ContentType = "application/problem+json",
            Content = JsonSerializer.Serialize(content),
        };
    }
}

// Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.8 (WC220-R036, WC220-R048)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.TrialEndHire;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Founder trial economics board: acquisition cost per trial, spend by tranche, trial-to-hire conversion, cost per hire and payback by
/// domain, the funnel, and the ceiling with its use. Reading needs the Founder (a read needs no step-up; the two settings it links to do).
/// It shows no agency money, credentials, tokens, per-customer ad spend or customer text, and the read is audited. With the Founder switch
/// <c>trial_founder_board_enabled</c> off it answers <c>switchOn: false</c> and nothing else (WC220-R056).
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/founder/trial-economics")]
public sealed class FounderTrialEconomicsController(
    TrialEconomicsService economics,
    IConfiguration configuration,
    ILogger<FounderTrialEconomicsController> logger
) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetAsync(
        [FromQuery] string? cohort,
        CancellationToken cancellationToken
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, "FOUNDER_TRIAL_ECONOMICS") is { } refused)
            return refused;
        if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.BoardKey))
            return Ok(new { schemaVersion = "1.0", switchOn = false });
        if (cohort is not null && TrialEconomicsService.WeekStart(cohort) is null)
            return FounderAdminGate.Problem(
                400,
                "FOUNDER_TRIAL_ECONOMICS_COHORT_INVALID",
                "Send a cohort week such as 2026-W52."
            );
        var view = await economics.GetAsync(cohort, cancellationToken);
        logger.LogInformation(
            "The Founder trial economics board was read: {Subject} {Cohort}",
            FounderAdminGate.Subject(User),
            view.CohortWeek
        );
        return Ok(
            new
            {
                schemaVersion = "1.0",
                switchOn = true,
                trialEconomics = view,
            }
        );
    }
}

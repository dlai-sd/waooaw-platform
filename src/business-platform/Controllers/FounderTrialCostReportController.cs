// Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.8 (WC220-R068)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.TrialEndHire;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Founder's measured cost report: per component calls, mean, p50 and p90 measured paise of the trial's planner calls and observation
/// reads, with the replacement rates and tranche shares the measurements propose. It is a proposal the Founder reviews and changes no rate;
/// a component with too few calls reads "too few to read". Reading needs the Founder, shows no customer text, credential or agency money,
/// and is audited. With <c>trial_founder_board_enabled</c> off it answers <c>switchOn: false</c> and nothing else.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/founder/trial-cost-report")]
public sealed class FounderTrialCostReportController(
    TrialCostReportService service,
    IConfiguration configuration,
    ILogger<FounderTrialCostReportController> logger
) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetAsync(
        [FromQuery] string? cohort,
        CancellationToken cancellationToken
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, "FOUNDER_TRIAL_COST_REPORT") is { } refused)
            return refused;
        if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.BoardKey))
            return Ok(new { schemaVersion = "1.0", switchOn = false });
        if (cohort is not null && TrialEconomicsService.WeekStart(cohort) is null)
            return FounderAdminGate.Problem(
                400,
                "FOUNDER_TRIAL_COST_REPORT_COHORT_INVALID",
                "Send a cohort week such as 2026-W52, or no cohort for every settled call to date."
            );
        var view = await service.GetAsync(cohort, cancellationToken);
        logger.LogInformation(
            "The Founder trial cost report was read: {Subject} {Cohort}",
            FounderAdminGate.Subject(User),
            view.CohortWeek ?? "ALL"
        );
        return Ok(
            new
            {
                schemaVersion = "1.0",
                switchOn = true,
                costReport = view,
            }
        );
    }
}

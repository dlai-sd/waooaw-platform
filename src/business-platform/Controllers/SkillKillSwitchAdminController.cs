// Implements: adr/ADR-063-skill-tool-surface-and-fetch-worker.md section 5 (the Founder's kill switch)
// Constitutional basis: C-023, C-059, C-063
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record SetKillSwitchRequest(
    string SkillId,
    Guid? RelationshipId,
    bool Held,
    string Reason
);

/// <summary>Founder-only. Every toggle is a write: it needs a fresh step-up and records constitutional evidence before it changes anything.</summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/admin/skill-kill-switch")]
public sealed class SkillKillSwitchAdminController(
    KillSwitchService service,
    ILogger<SkillKillSwitchAdminController> logger
) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> SetAsync(
        [FromBody] SetKillSwitchRequest request,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, true, "KILL_SWITCH") is { } refused)
            return refused;
        try
        {
            var change = await service.SetAsync(
                FounderAdminGate.Subject(User)!,
                request.SkillId,
                request.RelationshipId,
                request.Held,
                request.Reason,
                ct
            );
            return Ok(
                new
                {
                    change.SkillId,
                    change.RelationshipId,
                    change.Held,
                    change.EvidenceId,
                    change.ChangedAt,
                }
            );
        }
        catch (ArgumentException)
        {
            return FounderAdminGate.Problem(
                400,
                "KILL_SWITCH_INVALID",
                "A skill id and a short reason are required."
            );
        }
        catch (KillSwitchEvidenceUnavailableException)
        {
            // Nothing changed: the switch is not moved without its evidence.
            logger.LogWarning("Kill switch toggle refused: evidence unavailable");
            return FounderAdminGate.Problem(
                503,
                "KILL_SWITCH_EVIDENCE_UNAVAILABLE",
                "The decision could not be recorded, so the switch was not changed."
            );
        }
    }

    [HttpGet("{skillId}/{relationshipId:guid}")]
    public async Task<IActionResult> GetAsync(
        string skillId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, "KILL_SWITCH") is { } refused)
            return refused;
        return Ok(
            new
            {
                skillId,
                relationshipId,
                held = await service.HeldAsync(skillId, relationshipId, ct),
            }
        );
    }
}

// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R005, WC231-R006
// Constitutional basis: C-001, C-023, C-059, C-062, C-063, FD-22

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The owner exports what the learning ledger and the platform's memory hold of the relationship, and asks for one lesson's text to be erased. The owner is a signed-in
/// participant of the relationship in the route; anyone else gets <c>not found</c>, and only that relationship is ever read or erased. It is off unless
/// <c>Ledger:OwnerEvidence:Enabled</c> is true (activation stays a separate decision). Erasing one lesson is selective erasure of its text; it is not the
/// whole-relationship erasure, which is a different operation. Proposal and operation-item text is not covered (gate G-28).
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/employment/relationships/{relationshipId:guid}/learning-ledger")]
public sealed class LearningLedgerOwnerController(
    IConfiguration configuration,
    IInboxOwnerAccess access,
    LedgerEvidenceExport export,
    ILedgerStore ledger,
    ImprovementLedgerService? improvements = null
) : ControllerBase
{
    public const string EnabledKey = "Ledger:OwnerEvidence:Enabled";

    [HttpGet("export")]
    public Task<IActionResult> ExportAsync(Guid relationshipId, CancellationToken ct) =>
        RunAsync(
            relationshipId,
            async (membership, _) =>
                Ok(await export.ExportAsync(membership.TenantId, relationshipId, ct)),
            ct
        );

    [HttpGet("corrections")]
    public Task<IActionResult> CorrectionsAsync(Guid relationshipId, CancellationToken ct) =>
        RunAsync(
            relationshipId,
            async (membership, _) =>
            {
                if (improvements is null)
                    return NotFound(new { code = "ledger_not_enabled" });
                var history = await improvements.CorrectionHistoryAsync(
                    new LedgerScope(membership.TenantId, relationshipId),
                    relationshipId,
                    ct
                );
                return Ok(
                    new
                    {
                        items = history.Select(entry => new
                        {
                            metric = entry.Correction.Metric,
                            unit = entry.Correction.Unit,
                            was = entry.Correction.Was,
                            now = entry.Correction.Now,
                            reason = entry.Correction.Reason,
                            told = entry.Told,
                        }),
                    }
                );
            },
            ct
        );

    [HttpPost("lessons/{lessonId}/erasure")]
    public Task<IActionResult> EraseLessonAsync(
        Guid relationshipId,
        string lessonId,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async (membership, _) =>
            {
                var outcome = await ledger.EraseLessonAsync(
                    new LedgerScope(membership.TenantId, relationshipId),
                    lessonId,
                    "CUSTOMER_REQUEST",
                    membership.AccountId.ToString("N"),
                    ct
                );
                return outcome switch
                {
                    "ERASED" or "ALREADY_ERASED" => Ok(new { lessonId, outcome }),
                    "NOT_FOUND" => NotFound(new { code = "lesson_not_found" }),
                    _ => Conflict(new { code = "lesson_text_not_erasable", outcome }),
                };
            },
            ct
        );

    private async Task<IActionResult> RunAsync(
        Guid relationshipId,
        Func<CustomerWorkspaceMembership, CancellationToken, Task<IActionResult>> work,
        CancellationToken ct
    )
    {
        if (!string.Equals(configuration[EnabledKey], "true", StringComparison.OrdinalIgnoreCase))
            return NotFound(new { code = "owner_evidence_not_enabled" });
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
        return await work(membership, ct);
    }
}

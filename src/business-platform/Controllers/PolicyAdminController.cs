// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.3, §5 (rule-set administration), §9 GI-R012, GI-R022 (WC216-R003, WC216-R024)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>A new rule-set version. <c>counselStatus</c> is required: a rule set without it is refused.</summary>
[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record DraftRuleSetRequest(
    string Name,
    string Version,
    string? CounselStatus,
    JsonElement Body
);

/// <summary>
/// Founder-only rule-set administration. Rule sets are append-only: there is no edit, a change is a new version, and a published
/// version never changes. Every write needs a fresh step-up. A body that holds a credential-looking value is refused.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/admin/policy/rule-sets")]
public sealed class PolicyAdminController(RuleSetRepository ruleSets) : ControllerBase
{
    private const string Prefix = "POLICY_RULE_SET";

    [HttpGet("{ruleSetId:guid}")]
    public async Task<IActionResult> GetAsync(Guid ruleSetId, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, Prefix) is { } refused)
            return refused;
        var found = await ruleSets.FindAsync(ruleSetId, ct);
        return found is null
            ? FounderAdminGate.Problem(
                404,
                "POLICY_RULE_SET_NOT_FOUND",
                "That rule set does not exist."
            )
            : Ok(Present(found));
    }

    [HttpPost]
    public async Task<IActionResult> DraftAsync(
        [FromBody] DraftRuleSetRequest request,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, true, Prefix) is { } refused)
            return refused;
        try
        {
            var created = await ruleSets.DraftAsync(
                request.Name,
                request.Version,
                request.CounselStatus,
                request.Body,
                FounderAdminGate.Subject(User)!,
                ct
            );
            return StatusCode(201, Present(created));
        }
        catch (RuleSetRefusedException problem)
        {
            return Refuse(problem);
        }
    }

    [HttpPost("{ruleSetId:guid}:publish")]
    public async Task<IActionResult> PublishAsync(Guid ruleSetId, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, true, Prefix) is { } refused)
            return refused;
        try
        {
            return Ok(Present(await ruleSets.PublishAsync(ruleSetId, ct)));
        }
        catch (RuleSetRefusedException problem)
        {
            return Refuse(problem);
        }
    }

    [HttpPost("{ruleSetId:guid}:retire")]
    public async Task<IActionResult> RetireAsync(Guid ruleSetId, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, true, Prefix) is { } refused)
            return refused;
        try
        {
            return Ok(Present(await ruleSets.RetireAsync(ruleSetId, ct)));
        }
        catch (RuleSetRefusedException problem)
        {
            return Refuse(problem);
        }
    }

    private static IActionResult Refuse(RuleSetRefusedException problem) =>
        FounderAdminGate.Problem(
            problem.Code switch
            {
                PolicyCodes.RuleSetNotFound => 404,
                PolicyCodes.RuleSetVersionExists
                or PolicyCodes.RuleSetNotDraft
                or PolicyCodes.RuleSetNotPublished => 409,
                _ => 422,
            },
            $"POLICY_{problem.Code.ToUpperInvariant()}",
            "The rule set was refused."
        );

    private static object Present(StoredRuleSet row) =>
        new
        {
            ruleSetId = row.RuleSetId,
            name = row.Name,
            version = row.Version,
            status = row.Status,
            counselStatus = row.CounselStatus,
            owner = row.Owner,
            publishedAt = row.PublishedAt,
            textDigest = row.TextDigest,
            createdAt = row.CreatedAt,
            body = row.Body,
        };
}

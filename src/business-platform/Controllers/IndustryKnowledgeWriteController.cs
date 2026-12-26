// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 (S4) and WC228-R020 (B7: verified industry knowledge is stored only at the level its risk requires)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-046

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Professional Runtime submits one claim of verified public industry knowledge. An ADR-046 signed workload call: the signed envelope names the tenant
/// and relationship, the body names neither, and the claim is stored in that relationship only. Off (answers as if the route did not exist) until
/// SkillEngine:IndustryKnowledgeWriteEnabled is true.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1")]
public sealed class IndustryKnowledgeWriteController(
    MemoryWorkloadAuthority authority,
    IndustryKnowledgeSubmissionService submissions,
    IConfiguration configuration,
    ILogger<IndustryKnowledgeWriteController> logger
) : ControllerBase
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpPost("knowledge/industry")]
    [RequestSizeLimit(4096)]
    public async Task<IActionResult> WriteAsync([FromBody] JsonElement body, CancellationToken ct)
    {
        if (!MemorySwitches.On(configuration, MemorySwitches.IndustryKnowledgeWrite))
            return NotFound(new { code = "not_enabled" });
        ContextScope scope;
        try
        {
            scope = await authority.RequireAsync(
                HttpContext,
                body,
                MemoryWorkloadAuthority.KnowledgeRoute,
                ct
            );
        }
        catch (MemoryAuthorityDeniedException)
        {
            return StatusCode(403, new { code = "MEMORY_AUTHORITY_DENIED" });
        }
        try
        {
            var submission =
                body.ValueKind == JsonValueKind.Object
                    ? body.Deserialize<IndustryKnowledgeSubmission>(Json)
                    : null;
            if (submission is null)
                throw new ContextRequestException("request_invalid");
            Response.Headers.CacheControl = "no-store";
            return Ok(await submissions.SubmitAsync(scope, submission, ct));
        }
        catch (KnowledgeKeyConflictException)
        {
            return StatusCode(409, new { code = "idempotency_conflict" });
        }
        catch (Exception error) when (error is ContextRequestException or JsonException)
        {
            var code = (error as ContextRequestException)?.Code ?? "request_invalid";
            logger.LogWarning("Industry knowledge refused: {Code}", code);
            return StatusCode(400, new { code });
        }
    }
}

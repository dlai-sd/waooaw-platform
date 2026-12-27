// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4.3 and §5.4 (context read, ledger context, score, benchmarks)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R034, WC213-R039, WC213-R042
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record ContextReadRequest(Guid RelationshipId, IReadOnlyList<string> Kinds);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record LedgerContextRequest(Guid RelationshipId, string Skill);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record LedgerScoreRequest(Guid RelationshipId, string Skill, int? Days = null);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record FiguresShownRequest(Guid RelationshipId, IReadOnlyList<string> ReconciliationIds);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record BenchmarkRequest(
    Guid RelationshipId,
    string Domain,
    string Metric,
    string? City = null
);

/// <summary>
/// The Professional Runtime reads a relationship's context, ledger, improvement score and benchmarks here. Every call is an ADR-046
/// signed workload call whose envelope names the one relationship it is for; a request for another relationship is `scope_denied`
/// and is logged. Both switches are off until the Founder turns them on, and an off route answers as if it did not exist.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1")]
public sealed class MemoryReadController(
    MemoryWorkloadAuthority authority,
    ContextReadService context,
    ImprovementLedgerService ledger,
    BenchmarkService benchmarks,
    IConfiguration configuration,
    ILogger<MemoryReadController> logger
) : ControllerBase
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpPost("context/read")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> ReadContextAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<ContextReadRequest>(
            body,
            MemoryWorkloadAuthority.ContextRoute,
            MemorySwitches.ContextRead,
            async (scope, request) =>
                (await context.ReadAsync(scope, request.RelationshipId, request.Kinds, ct)).Kinds,
            ct
        );

    [HttpPost("ledger/context")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> ReadLedgerContextAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<LedgerContextRequest>(
            body,
            MemoryWorkloadAuthority.LedgerContextRoute,
            MemorySwitches.ImprovementLedger,
            async (scope, request) =>
                await ledger.ContextAsync(
                    new LedgerScope(scope.TenantId, scope.RelationshipId),
                    request.RelationshipId,
                    request.Skill,
                    ct
                ),
            ct
        );

    [HttpPost("ledger/score")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> ReadLedgerScoreAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<LedgerScoreRequest>(
            body,
            MemoryWorkloadAuthority.LedgerScoreRoute,
            MemorySwitches.ImprovementLedger,
            async (scope, request) =>
                await ledger.ScoreAsync(
                    new LedgerScope(scope.TenantId, scope.RelationshipId),
                    request.RelationshipId,
                    request.Skill,
                    request.Days,
                    ct
                ),
            ct
        );

    [HttpPost("ledger/figures-shown")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> RecordFiguresShownAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<FiguresShownRequest>(
            body,
            MemoryWorkloadAuthority.FiguresShownRoute,
            MemorySwitches.ImprovementLedger,
            async (scope, request) =>
                new
                {
                    recorded = await ledger.RecordFiguresShownAsync(
                        new LedgerScope(scope.TenantId, scope.RelationshipId),
                        request.RelationshipId,
                        request.ReconciliationIds,
                        ct
                    ),
                },
            ct
        );

    [HttpPost("benchmarks/read")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> ReadBenchmarksAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<BenchmarkRequest>(
            body,
            MemoryWorkloadAuthority.BenchmarkRoute,
            MemorySwitches.ImprovementLedger,
            async (scope, request) =>
                await benchmarks.ReadAsync(
                    new LedgerScope(scope.TenantId, scope.RelationshipId),
                    request.RelationshipId,
                    request.Domain,
                    request.City,
                    request.Metric,
                    ct
                ),
            ct
        );

    private async Task<IActionResult> RunAsync<TRequest>(
        JsonElement body,
        string route,
        string switchKey,
        Func<ContextScope, TRequest, Task<object>> read,
        CancellationToken ct
    )
        where TRequest : class
    {
        if (!MemorySwitches.On(configuration, switchKey))
            return NotFound(new { code = "not_enabled" });
        ContextScope scope;
        try
        {
            scope = await authority.RequireAsync(HttpContext, body, route, ct);
        }
        catch (MemoryAuthorityDeniedException)
        {
            return StatusCode(403, new { code = "MEMORY_AUTHORITY_DENIED" });
        }
        try
        {
            var request =
                body.Deserialize<TRequest>(Json)
                ?? throw new ContextRequestException("request_invalid");
            Response.Headers.CacheControl = "no-store";
            return Ok(await read(scope, request));
        }
        catch (MemoryScopeDeniedException)
        {
            return StatusCode(403, new { code = LedgerErrors.ScopeDenied });
        }
        catch (Exception error)
            when (error is ContextRequestException or LedgerException or JsonException)
        {
            var code =
                (error as ContextRequestException)?.Code
                ?? (error as LedgerException)?.Code
                ?? "request_invalid";
            logger.LogWarning("Memory read refused: {Code}", code);
            return StatusCode(400, new { code });
        }
    }
}

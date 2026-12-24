// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.3
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R019, WC225-R020, WC225-R021, WC225-R024
// Constitutional basis: C-049, C-059, C-063

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.QualityThresholds;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record QualityThresholdChangeRequest(
    decimal? Value,
    string? Reason,
    Guid? RequestId,
    bool AcknowledgeLoosening
);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record QualityThresholdReasonRequest(string? Reason, Guid? RequestId);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record QualityThresholdVerifyRequest(string? Digest);

/// <summary>
/// The Founder's quality thresholds. Reading needs the Founder; every change, accept and export needs the Founder and a fresh step-up (the
/// same rule as the Founder switches). Floors never change here. Nothing returned or stored is a secret.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[RequestSizeLimit(4096)]
[Route("api/v1/founder/quality-thresholds")]
public sealed class FounderQualityThresholdsController(
    QualityThresholdService thresholds,
    ILogger<FounderQualityThresholdsController> logger
) : ControllerBase
{
    private const string Gate = "FOUNDER_QUALITY_THRESHOLDS";

    [HttpGet]
    public async Task<IActionResult> ListAsync(CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, Gate) is { } refused)
            return refused;
        return Ok(await thresholds.ListAsync(ct));
    }

    [HttpPut("{professionalTypeId}/{key}")]
    public async Task<IActionResult> SetAsync(
        string professionalTypeId,
        string key,
        [FromQuery] string? language,
        [FromBody] QualityThresholdChangeRequest? body,
        CancellationToken ct
    )
    {
        if (Refuse() is { } refused)
            return refused;
        if (body is null)
            return Problem(400, "request_invalid", "Send a value, a reason and a request id.");
        var result = await thresholds.SetAsync(
            FounderAdminGate.Subject(User)!,
            professionalTypeId,
            key,
            language ?? QualityThresholdCatalogue.AllLanguages,
            body.Value,
            body.Reason,
            body.RequestId,
            body.AcknowledgeLoosening,
            StepUp(),
            ct
        );
        return Answer(result, key, "changed");
    }

    [HttpDelete("{professionalTypeId}/{key}")]
    public async Task<IActionResult> ClearAsync(
        string professionalTypeId,
        string key,
        [FromQuery] string? language,
        [FromBody] QualityThresholdReasonRequest? body,
        CancellationToken ct
    )
    {
        if (Refuse() is { } refused)
            return refused;
        if (body is null)
            return Problem(400, "request_invalid", "Send a reason and a request id.");
        var result = await thresholds.ClearAsync(
            FounderAdminGate.Subject(User)!,
            professionalTypeId,
            key,
            language ?? QualityThresholdCatalogue.AllLanguages,
            body.Reason,
            body.RequestId,
            StepUp(),
            ct
        );
        return Answer(result, key, "cleared");
    }

    [HttpPost("{professionalTypeId}/{key}/accept")]
    public async Task<IActionResult> AcceptAsync(
        string professionalTypeId,
        string key,
        [FromQuery] string? language,
        [FromBody] QualityThresholdReasonRequest? body,
        CancellationToken ct
    )
    {
        if (Refuse() is { } refused)
            return refused;
        if (body is null)
            return Problem(400, "request_invalid", "Send a reason and a request id.");
        var result = await thresholds.AcceptAsync(
            FounderAdminGate.Subject(User)!,
            professionalTypeId,
            key,
            language ?? QualityThresholdCatalogue.AllLanguages,
            body.Reason,
            body.RequestId,
            StepUp(),
            ct
        );
        return Answer(result, key, "kept");
    }

    [HttpPost("snapshots")]
    public async Task<IActionResult> ExportAsync(CancellationToken ct)
    {
        if (Refuse() is { } refused)
            return refused;
        var snapshot = await thresholds.ExportAsync(FounderAdminGate.Subject(User)!, ct);
        logger.LogInformation(
            "A Founder quality threshold snapshot was exported at set version {SetVersion}",
            snapshot.SetVersion
        );
        return Ok(snapshot);
    }

    [HttpPost("snapshots/verify")]
    public async Task<IActionResult> VerifyAsync(
        [FromBody] QualityThresholdVerifyRequest? body,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, Gate) is { } refused)
            return refused;
        return Ok(await thresholds.VerifyAsync(body?.Digest, ct));
    }

    private ThresholdStepUp? StepUp() => ThresholdStepUp.From(User, DateTimeOffset.UtcNow);

    private IActionResult? Refuse()
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, Gate) is { } refused)
            return refused;
        return PlatformRoles.HasStepUp(User, DateTimeOffset.UtcNow)
            ? null
            : Problem(403, "step_up_required", "This change needs a fresh step-up sign-in.");
    }

    private IActionResult Answer(ThresholdSetResult result, string key, string verb)
    {
        if (result.Status is ThresholdSetStatus.Applied)
            logger.LogInformation("A Founder quality threshold was {Verb}: {Key}", verb, key);
        return result.Status switch
        {
            ThresholdSetStatus.Applied or ThresholdSetStatus.Replayed => Ok(new { result.Value }),
            ThresholdSetStatus.Unknown => Problem(
                404,
                "threshold_unknown",
                "There is no such value."
            ),
            ThresholdSetStatus.Locked => Problem(
                403,
                "threshold_locked",
                result.Message ?? "This value is read-only."
            ),
            ThresholdSetStatus.ValueNotAllowed => Problem(
                422,
                "value_not_allowed",
                "That value is outside the range or step of this threshold."
            ),
            ThresholdSetStatus.RequestInvalid => Problem(
                422,
                "request_invalid",
                "Give a reason of 3 to 300 characters and a request id."
            ),
            ThresholdSetStatus.AcknowledgeLoosening => Problem(
                422,
                "acknowledge_loosening",
                "This asks for less than before. Confirm that you mean to loosen it."
            ),
            ThresholdSetStatus.StepUpRequired => Problem(
                403,
                "step_up_required",
                "This change needs a fresh step-up sign-in."
            ),
            _ => Problem(
                409,
                "request_conflict",
                "That request id was already used for a different change."
            ),
        };
    }

    private IActionResult Problem(int status, string code, string detail)
    {
        var words = code.Replace('_', ' ');
        var content = new SortedDictionary<string, object?>(StringComparer.Ordinal)
        {
            ["type"] = $"https://waooaw.com/problems/{code.Replace('_', '-')}",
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
            Content = JsonSerializer.Serialize(
                content,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            ),
        };
    }
}

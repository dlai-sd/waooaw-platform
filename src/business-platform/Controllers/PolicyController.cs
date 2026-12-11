// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §5, §5.1, §5.2, §8, §9 (WC216-R001, WC216-R015, WC216-R023, WC216-R027)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-046

using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record PolicyContextBody(
    string? Domain,
    string? Campaign,
    string? Purpose,
    string? Operation
);

/// <summary>Section 5.1, plus the <c>requestId</c> a classifier answer is bound to and the optional purpose and operation of the check.</summary>
[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record PolicyCheckBody(
    string SchemaVersion,
    Guid RelationshipId,
    Guid ArtifactId,
    string ArtifactDigest,
    string RequestId,
    string Kind,
    string Channel,
    string? ContactId,
    JsonElement Content,
    PolicyContextBody? Context,
    DateTimeOffset When
);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record PolicyVerdictReadBody(Guid RelationshipId, string ArtifactDigest);

/// <summary>
/// The Professional Runtime asks for a policy check of a draft artifact, a recheck of its dynamic checks at dispatch, and the verdict
/// that stands for a digest. Every call is an ADR-046 signed workload call whose envelope names the one tenant and relationship it is for;
/// a body that names another relationship is <c>scope_denied</c>. The routes are fixed POST paths (the workload validator accepts nothing
/// else), so the verdict read is a POST. A service that cannot answer is a 200 with a hold, never a 5xx, so the loop proceeds honestly.
/// Off (<c>Policy:Enabled</c> absent) every route answers as if it did not exist.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/policy")]
public sealed partial class PolicyController(
    PolicyWorkloadAuthority authority,
    IPolicyCheckService policy,
    IPolicyVerdictStore verdicts,
    ILogger<PolicyController> logger
) : ControllerBase
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [GeneratedRegex("^[0-9a-f]{64}$")]
    private static partial Regex DigestPattern();

    [HttpPost("checks")]
    [RequestSizeLimit(65536)]
    public Task<IActionResult> CheckAsync([FromBody] JsonElement body, CancellationToken ct) =>
        RunAsync(
            body,
            PolicyWorkloadAuthority.ChecksRoute,
            (request, token) => policy.CheckAsync(request, token),
            ct
        );

    [HttpPost("rechecks")]
    [RequestSizeLimit(65536)]
    public Task<IActionResult> RecheckAsync([FromBody] JsonElement body, CancellationToken ct) =>
        RunAsync(
            body,
            PolicyWorkloadAuthority.RechecksRoute,
            (request, token) => policy.RecheckAsync(request, token),
            ct
        );

    [HttpPost("verdicts/read")]
    [RequestSizeLimit(4096)]
    public async Task<IActionResult> ReadVerdictAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    )
    {
        if (!policy.Enabled)
            return NotFound(new { code = "not_enabled" });
        ContextScope scope;
        try
        {
            scope = await authority.RequireAsync(
                HttpContext,
                body,
                PolicyWorkloadAuthority.VerdictReadRoute,
                ct
            );
        }
        catch (PolicyAuthorityDeniedException)
        {
            return StatusCode(403, new { code = "POLICY_AUTHORITY_DENIED" });
        }
        PolicyVerdictReadBody? request;
        try
        {
            request = body.Deserialize<PolicyVerdictReadBody>(Json);
        }
        catch (JsonException)
        {
            request = null;
        }
        if (
            request is null
            || request.RelationshipId == Guid.Empty
            || !DigestPattern().IsMatch(request.ArtifactDigest ?? string.Empty)
        )
            return StatusCode(400, new { code = "request_invalid" });
        if (request.RelationshipId != scope.RelationshipId)
            return StatusCode(403, new { code = "scope_denied" });
        try
        {
            var stored = await verdicts.LatestAsync(
                scope.TenantId,
                scope.RelationshipId,
                request.ArtifactDigest!,
                ct
            );
            if (stored is null)
                return StatusCode(404, new { code = PolicyCodes.ArtifactNotFound });
            var parsed = PolicyVerdictBody.Parse(stored.ChecksJson);
            Response.Headers.CacheControl = "no-store";
            return Ok(
                new
                {
                    verdict = stored.Verdict,
                    ruleSetVersion = stored.RuleSetVersion,
                    artifactDigest = stored.ArtifactDigest,
                    checks = parsed.Checks.Select(PresentFinding),
                    storedWith = stored.VerdictId.ToString("N"),
                    createdAt = stored.CreatedAt,
                }
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger.LogWarning("Policy verdict read failed: {Type}", error.GetType().Name);
            return Ok(Present(Unavailable(request.ArtifactDigest!)));
        }
    }

    private async Task<IActionResult> RunAsync(
        JsonElement body,
        string route,
        Func<PolicyCheckRequest, CancellationToken, Task<PolicyCheckResult>> run,
        CancellationToken ct
    )
    {
        if (!policy.Enabled)
            return NotFound(new { code = "not_enabled" });
        ContextScope scope;
        try
        {
            scope = await authority.RequireAsync(HttpContext, body, route, ct);
        }
        catch (PolicyAuthorityDeniedException)
        {
            return StatusCode(403, new { code = "POLICY_AUTHORITY_DENIED" });
        }
        PolicyCheckBody? request;
        try
        {
            request = body.Deserialize<PolicyCheckBody>(Json);
        }
        catch (JsonException)
        {
            request = null;
        }
        if (Map(request, scope) is not { } mapped)
            return StatusCode(400, new { code = "request_invalid" });
        if (request!.RelationshipId != scope.RelationshipId)
            return StatusCode(403, new { code = "scope_denied" });
        try
        {
            var result = await run(mapped, ct);
            Response.Headers.CacheControl = "no-store";
            return Ok(Present(result));
        }
        catch (PolicyArtifactNotFoundException)
        {
            return StatusCode(404, new { code = PolicyCodes.ArtifactNotFound });
        }
        catch (PolicyDigestMismatchException)
        {
            return StatusCode(409, new { code = PolicyCodes.DigestMismatch });
        }
    }

    private static PolicyCheckRequest? Map(PolicyCheckBody? body, ContextScope scope)
    {
        if (
            body is null
            || body.SchemaVersion != "1.0.0"
            || body.When == default
            || body.RelationshipId == Guid.Empty
            || body.ArtifactId == Guid.Empty
            || !DigestPattern().IsMatch(body.ArtifactDigest ?? string.Empty)
            || string.IsNullOrWhiteSpace(body.RequestId)
            || body.RequestId.Length > 128
            || string.IsNullOrWhiteSpace(body.Kind)
            || string.IsNullOrWhiteSpace(body.Channel)
            || body.Content.ValueKind != JsonValueKind.Object
        )
            return null;
        var text =
            body.Content.TryGetProperty("text", out var textValue)
            && textValue.ValueKind == JsonValueKind.String
                ? textValue.GetString() ?? string.Empty
                : string.Empty;
        var language =
            body.Content.TryGetProperty("language", out var languageValue)
            && languageValue.ValueKind == JsonValueKind.String
                ? languageValue.GetString() ?? "und"
                : "und";
        return new PolicyCheckRequest(
            scope.TenantId,
            body.RelationshipId,
            body.ArtifactId,
            body.ArtifactDigest!,
            body.RequestId,
            body.Kind,
            body.Channel.ToLowerInvariant(),
            body.ContactId,
            language,
            text,
            body.Context?.Domain,
            body.Context?.Purpose,
            body.Context?.Operation,
            body.When,
            body.Content.Clone()
        );
    }

    private static PolicyCheckResult Unavailable(string digest) =>
        new(
            PolicyVerdict.HoldForOwner,
            PolicyCodes.NoRuleSet,
            digest,
            [
                new PolicyFinding(
                    PolicyCodes.ServiceCheckId,
                    "unavailable",
                    null,
                    null,
                    PolicyCodes.ServiceUnavailable
                ),
            ],
            [],
            [],
            null,
            null
        );

    private static object PresentFinding(PolicyFinding finding) =>
        new
        {
            id = finding.CheckId,
            result = finding.Result,
            rule = finding.Rule,
            suggestion = finding.Suggestion,
            code = finding.Code,
        };

    private static object Present(PolicyCheckResult result) =>
        new
        {
            verdict = PolicyVerdicts.Wire(result.Verdict),
            ruleSetVersion = result.RuleSetVersion,
            artifactDigest = result.ArtifactDigest,
            checks = result.Checks.Select(PresentFinding),
            requiredChanges = result.RequiredChanges.Select(change => new
            {
                from = change.From,
                to = change.To,
            }),
            alternatives = result.Alternatives.Select(alternative => new
            {
                type = alternative.Type,
                templateId = alternative.TemplateId,
            }),
            handover = result.Handover is null
                ? null
                : new { summary = result.Handover.Summary, actions = result.Handover.Actions },
            ownerNote = (string?)null,
            storedWith = result.StoredWith,
            systemHold = result.SystemHold,
        };
}

// Implements: architecture/reference/components/ai-native-trial-trial-pass-proposal.md (WC220-R016, WC220-R018, WC220-R067)
// Constitutional basis: C-001, C-059, C-063, C-101, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The trial model pass. The Professional Runtime asks for one pass for one turn (mint); AI Runtime asks whether a presented pass is in force before it
/// reserves and again as it dispatches (verify). Both are ADR-046 signed workload calls whose envelope names the same tenant and relationship as the body.
/// While the Founder switches trial_planner_enabled and trial_model_pass_enabled are not both true, both routes answer as if they did not exist.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/trial-model-pass")]
public sealed class TrialModelPassController(
    InferenceWorkloadValidator validator,
    TrialModelPassService service,
    Func<TrialModelPassOptions> options,
    ILogger<TrialModelPassController> logger
) : ControllerBase
{
    public const string MintRoute = "internal/v1/trial-model-pass/mint";
    public const string MintPurpose = "TRIAL_MODEL_PASS_MINT";
    public const string MintOperation = "mintTrialModelPass";
    public const string VerifyRoute = "internal/v1/trial-model-pass/verify";
    public const string VerifyPurpose = "TRIAL_MODEL_PASS_VERIFY";
    public const string VerifyOperation = "verifyTrialModelPass";

    private static readonly IReadOnlySet<string> MintFields = new HashSet<string>(
        [
            "schemaVersion",
            "tenantId",
            "relationshipId",
            "parentMandateId",
            "parentMandateDigest",
            "turnId",
            "invocationId",
            "stepNumber",
            "toolRequestId",
            "reservationId",
            "reservedPaise",
            "layer",
            "engagementKind",
            "executionRef",
        ],
        StringComparer.Ordinal
    );

    private static readonly IReadOnlySet<string> VerifyFields = new HashSet<string>(
        ["schemaVersion", "tenantId", "relationshipId", "mandate", "requestedPaise", "consume"],
        StringComparer.Ordinal
    );

    [HttpPost("mint")]
    [RequestSizeLimit(8192)]
    public Task<IActionResult> MintAsync([FromBody] JsonElement body, CancellationToken ct) =>
        RunAsync(
            body,
            MintRoute,
            MintPurpose,
            MintOperation,
            "professional-runtime",
            MintFields,
            async (tenant, relationship) =>
            {
                var request = new TrialModelPassRequest(
                    tenant,
                    relationship,
                    GuidOf(body, "parentMandateId"),
                    Text(body, "parentMandateDigest"),
                    Text(body, "turnId", 96),
                    GuidOf(body, "invocationId"),
                    Int(body, "stepNumber"),
                    Text(body, "toolRequestId", 36),
                    GuidOf(body, "reservationId"),
                    Long(body, "reservedPaise"),
                    Text(body, "layer", 64),
                    body.TryGetProperty("engagementKind", out _)
                        ? Text(body, "engagementKind", 16)
                        : TrialModelPassService.TrialKind,
                    body.TryGetProperty("executionRef", out _) ? GuidOf(body, "executionRef") : null
                );
                var issued = await service.MintAsync(request, ct);
                return Ok(
                    new
                    {
                        status = "MINTED",
                        passId = issued.PassId,
                        ceilingPaise = issued.CeilingPaise,
                        expiresAt = issued.ExpiresAt,
                        mandate = issued.Mandate,
                    }
                );
            },
            ct
        );

    [HttpPost("verify")]
    [RequestSizeLimit(32768)]
    public Task<IActionResult> VerifyAsync([FromBody] JsonElement body, CancellationToken ct) =>
        RunAsync(
            body,
            VerifyRoute,
            VerifyPurpose,
            VerifyOperation,
            "ai-runtime",
            VerifyFields,
            async (tenant, relationship) =>
            {
                if (
                    !body.TryGetProperty("mandate", out var mandate)
                    || mandate.ValueKind != JsonValueKind.Object
                    || JsonNode.Parse(mandate.GetRawText()) is not JsonObject presented
                )
                    throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);
                var consume =
                    body.TryGetProperty("consume", out var flag)
                    && flag.ValueKind == JsonValueKind.True;
                await service.VerifyAsync(
                    tenant,
                    relationship,
                    presented,
                    Long(body, "requestedPaise"),
                    consume,
                    ct
                );
                return Ok(new { status = "IN_FORCE" });
            },
            ct
        );

    private async Task<IActionResult> RunAsync(
        JsonElement body,
        string route,
        string purpose,
        string operation,
        string caller,
        IReadOnlySet<string> fields,
        Func<Guid, Guid, Task<IActionResult>> action,
        CancellationToken ct
    )
    {
        if (!options().Enabled)
            return NotFound();
        PlatformWorkloadContext envelope;
        try
        {
            RuntimeEventStreamReader.ValidateUniqueProperties(body);
            var digest = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            );
            envelope = await validator.RequirePlatformAsync(
                HttpContext,
                caller,
                "business-platform",
                purpose,
                "/" + route,
                operation,
                digest,
                ct,
                "PR_RUNTIME"
            );
        }
        catch (Exception error) when (error is InferenceWorkloadRejectedException or JsonException)
        {
            return StatusCode(403, new { code = "TRIAL_PASS_AUTHORITY_DENIED" });
        }
        try
        {
            if (
                body.ValueKind != JsonValueKind.Object
                || body.EnumerateObject().Any(property => !fields.Contains(property.Name))
                || Text(body, "schemaVersion") != "1.0"
            )
                throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);
            if (
                !Guid.TryParse(envelope.TenantId, out var signedTenant)
                || !Guid.TryParse(envelope.RelationshipId, out var signedRelationship)
                || signedTenant != GuidOf(body, "tenantId")
                || signedRelationship != GuidOf(body, "relationshipId")
            )
                return StatusCode(403, new { code = "TRIAL_PASS_AUTHORITY_DENIED" });
            Response.Headers.CacheControl = "no-store";
            return await action(signedTenant, signedRelationship);
        }
        catch (TrialModelPassException error)
        {
            logger.LogInformation("A trial model pass call was refused with {Code}.", error.Code);
            return StatusCode(409, new { status = "REFUSED", code = error.Code });
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger.LogWarning("A trial model pass call failed: {Type}.", error.GetType().Name);
            return StatusCode(503, new { code = "TRIAL_PASS_UNAVAILABLE" });
        }
    }

    private static string Text(JsonElement body, string name, int maximum = 128) =>
        body.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
        && value.GetString() is { Length: > 0 } text
        && text.Length <= maximum
            ? text
            : throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);

    private static Guid GuidOf(JsonElement body, string name) =>
        Guid.TryParse(Text(body, name), out var value) && value != Guid.Empty
            ? value
            : throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);

    private static int Int(JsonElement body, string name) =>
        body.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Number
        && value.TryGetInt32(out var number)
            ? number
            : throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);

    private static long Long(JsonElement body, string name) =>
        body.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Number
        && value.TryGetInt64(out var number)
            ? number
            : throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);
}

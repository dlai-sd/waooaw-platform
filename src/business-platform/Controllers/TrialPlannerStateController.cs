// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.4, 6.5, 6.7, 6.11, 6.13 (WC220-R016, R020, R025, R052, R054)
// Constitutional basis: C-001, C-059, C-101, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.TrialPlanner;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Professional Runtime keeps the trial planner's state and trajectory here and reads the skill kill switch. The call is an ADR-046 signed workload
/// call and the signed envelope must name the same tenant and relationship as the body, so one relationship can never read or write another's. The route
/// answers as if it did not exist until the Founder switch trial_planner_enabled is true.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/trial-planner/state")]
public sealed class TrialPlannerStateController(
    InferenceWorkloadValidator validator,
    TrialPlannerService service,
    IConfiguration configuration,
    ILogger<TrialPlannerStateController> logger
) : ControllerBase
{
    public const string Route = "internal/v1/trial-planner/state";
    public const string Purpose = "TRIAL_PLANNER_STATE";
    public const string Operation = "trialPlannerState";
    public const string ActorSource = "PR_RUNTIME";

    private static bool IsStopStateRead(JsonElement body) =>
        body.ValueKind == JsonValueKind.Object
        && body.TryGetProperty("op", out var op)
        && op.ValueKind == JsonValueKind.String
        && op.GetString() == TrialPlannerOps.StopState;

    [HttpPost]
    [RequestSizeLimit(32768)]
    public async Task<IActionResult> RunAsync(
        [FromBody] JsonElement body,
        CancellationToken cancellationToken
    )
    {
        // The effective stop state is a safety read every runtime turn needs, so it is served whatever the planner switch says.
        if (!TrialPlannerSwitches.PlannerOn(configuration) && !IsStopStateRead(body))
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
                "professional-runtime",
                "business-platform",
                Purpose,
                "/" + Route,
                Operation,
                digest,
                cancellationToken,
                ActorSource
            );
        }
        catch (Exception error) when (error is InferenceWorkloadRejectedException or JsonException)
        {
            logger.LogWarning(error, "A trial planner call was refused by the workload check.");
            return StatusCode(403, new { code = "TRIAL_PLANNER_AUTHORITY_DENIED" });
        }

        try
        {
            var call = TrialPlannerParser.Parse(body);
            if (
                !Guid.TryParse(envelope.TenantId, out var signedTenant)
                || !Guid.TryParse(envelope.RelationshipId, out var signedRelationship)
                || signedTenant != call.TenantId
                || signedRelationship != call.RelationshipId
            )
                return StatusCode(403, new { code = "TRIAL_PLANNER_AUTHORITY_DENIED" });
            var result = await service.RunAsync(call, cancellationToken);
            Response.Headers.CacheControl = "no-store";
            return Ok(result);
        }
        catch (TrialPlannerException error)
        {
            logger.LogInformation("A trial planner call was refused with {Code}.", error.Code);
            return StatusCode(400, new { code = error.Code });
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            // An unreadable store or kill switch is a 503 the runtime treats as a stop; it is never read as "nothing is held".
            logger.LogWarning(error, "The trial planner state could not be read or written.");
            return StatusCode(503, new { code = "TRIAL_PLANNER_UNAVAILABLE" });
        }
    }
}

// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R067, WC220-R058)
// Constitutional basis: C-001, C-059, C-063, C-101, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.TrialObservation;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Professional Runtime reads the owner's own Google page, a public Google place or a public video channel here, for one relationship. The call is
/// an ADR-046 signed workload call and the signed envelope must name the same tenant and relationship as the body, so one relationship can never read
/// for another. The route answers as if it did not exist until the Founder switches trial_planner_enabled and trial_observation_enabled are both true.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/trial-observation/read")]
public sealed class TrialObservationController(
    InferenceWorkloadValidator validator,
    TrialObservationReadService service,
    IConfiguration configuration,
    ILogger<TrialObservationController> logger
) : ControllerBase
{
    public const string Route = "internal/v1/trial-observation/read";
    public const string Purpose = "TRIAL_OBSERVATION_READ";
    public const string Operation = "trialObservationRead";
    public const string ActorSource = "PR_RUNTIME";

    [HttpPost]
    [RequestSizeLimit(8192)]
    public async Task<IActionResult> ReadAsync(
        [FromBody] JsonElement body,
        CancellationToken cancellationToken
    )
    {
        if (
            !TrialPlannerSwitches.PlannerOn(configuration)
            || !TrialPlannerSwitches.On(configuration, TrialPlannerSwitches.ObservationKey)
        )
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
            return StatusCode(403, new { code = "TRIAL_OBSERVATION_AUTHORITY_DENIED" });
        }

        try
        {
            var call = TrialObservationParser.Parse(body);
            if (
                !Guid.TryParse(envelope.TenantId, out var signedTenant)
                || !Guid.TryParse(envelope.RelationshipId, out var signedRelationship)
                || signedTenant != call.TenantId
                || signedRelationship != call.RelationshipId
            )
                return StatusCode(403, new { code = "TRIAL_OBSERVATION_AUTHORITY_DENIED" });
            var result = await service.ReadAsync(call, cancellationToken);
            Response.Headers.CacheControl = "no-store";
            return Ok(result);
        }
        catch (TrialObservationException error)
        {
            logger.LogInformation("A trial observation call was refused with {Code}.", error.Code);
            return StatusCode(400, new { code = error.Code });
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            // Never the provider's text: only the closed code, so the runtime says it could not read.
            logger.LogWarning("A trial observation read failed: {Type}.", error.GetType().Name);
            return StatusCode(503, new { code = "TRIAL_OBSERVATION_UNAVAILABLE" });
        }
    }
}

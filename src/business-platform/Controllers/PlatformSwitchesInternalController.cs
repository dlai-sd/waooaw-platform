// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the internal read for Professional Runtime and AI Runtime, package F)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The runtime switch values the other runtimes apply. An ADR-046 signed workload call (the shared validator accepts POST only, so this is
/// a POST with an empty object); the answer holds only closed keys and closed values for the keys that carry a runtime value, never a
/// secret. A key that is absent means the caller keeps its own environment value, which is also what a failed call means.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/switches")]
public sealed class PlatformSwitchesInternalController(
    InferenceWorkloadValidator validator,
    FounderSwitchService switches,
    ILogger<PlatformSwitchesInternalController> logger
) : ControllerBase
{
    public const string ReadRoute = "/internal/v1/switches";
    public const string ReadPurpose = "PLATFORM_SWITCHES_READ";
    public const string ReadOperation = "readSwitches";
    public const string ActorSource = "WORKLOAD";

    private static readonly string[] Callers = ["professional-runtime", "ai-runtime"];

    [HttpPost]
    [RequestSizeLimit(1024)]
    public async Task<IActionResult> ReadAsync([FromBody] JsonElement body, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        try
        {
            RuntimeEventStreamReader.ValidateUniqueProperties(body);
            if (body.ValueKind != JsonValueKind.Object || body.EnumerateObject().Any())
                return StatusCode(400, new { code = "request_invalid" });
            var digest = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            );
            if (!await AuthorizedAsync(digest, ct))
                return StatusCode(403, new { code = "PLATFORM_SWITCHES_AUTHORITY_DENIED" });
        }
        catch (JsonException)
        {
            return StatusCode(400, new { code = "request_invalid" });
        }

        try
        {
            return Ok(new { values = await switches.RuntimeValuesAsync(ct) });
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            logger.LogWarning("Platform switch values could not be read.");
            return StatusCode(503, new { code = "switches_unavailable" });
        }
    }

    private async Task<bool> AuthorizedAsync(string digest, CancellationToken ct)
    {
        foreach (var caller in Callers)
        {
            try
            {
                await validator.RequirePlatformAsync(
                    HttpContext,
                    caller,
                    "business-platform",
                    ReadPurpose,
                    ReadRoute,
                    ReadOperation,
                    digest,
                    ct,
                    ActorSource
                );
                return true;
            }
            catch (Exception error)
                when (error
                        is InferenceWorkloadRejectedException
                            or KeyNotFoundException
                            or InvalidOperationException
                            or FormatException
                            or IOException
                )
            {
                // Try the other runtime; both failing is a refusal.
            }
        }

        return false;
    }
}

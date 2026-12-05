// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R002, WC198-R003
// Constitutional basis: C-023, C-051, C-059, C-063

using System.Security.Claims;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Founder's list of language models. Reading needs the founder role; changing the list also needs a fresh step-up.
/// The list holds no secret: the key stays in Key Vault under the provider's credential. Failures are RFC 7807 problems.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/admin/models")]
public sealed class LlmModelAdminController(ILlmModelAdminService models) : ControllerBase
{
    private const int MaximumBodyBytes = 16_384;

    private static readonly JsonSerializerOptions BodyOptions = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpGet]
    public Task<IActionResult> ListAsync(CancellationToken ct) =>
        RunAsync(false, async () => Ok(await models.ListAsync(ct)));

    [HttpPost]
    public Task<IActionResult> CreateAsync(CancellationToken ct) =>
        RunAsync(
            true,
            async () =>
                StatusCode(201, await models.CreateAsync(await ReadBodyAsync(ct), Subject()!, ct))
        );

    [HttpPatch("{id:guid}")]
    public Task<IActionResult> UpdateAsync(Guid id, CancellationToken ct) =>
        RunAsync(
            true,
            async () => Ok(await models.UpdateAsync(id, await ReadBodyAsync(ct), Subject()!, ct))
        );

    [HttpDelete("{id:guid}")]
    public Task<IActionResult> DeleteAsync(Guid id, CancellationToken ct) =>
        RunAsync(
            true,
            async () =>
            {
                await models.DeleteAsync(id, ct);
                return NoContent();
            }
        );

    private async Task<IActionResult> RunAsync(bool write, Func<Task<IActionResult>> operation)
    {
        Response.Headers.CacheControl = "no-store";
        try
        {
            Authorize(write);
            return await operation();
        }
        catch (ProviderAdminException problem)
        {
            return ProblemResult(problem);
        }
    }

    private void Authorize(bool write)
    {
        if (User.Identity?.IsAuthenticated != true || string.IsNullOrWhiteSpace(Subject()))
            throw new ProviderAdminException(
                401,
                "MODEL_FORBIDDEN",
                "A signed-in administrator is required."
            );
        if (!IsRole(PlatformRoles.Founder))
            throw new ProviderAdminException(
                403,
                "MODEL_FORBIDDEN",
                "Only the Founder may manage the list of models."
            );
        if (write && !PlatformRoles.HasStepUp(User, DateTimeOffset.UtcNow))
            throw new ProviderAdminException(
                403,
                "MODEL_STEP_UP_REQUIRED",
                "This operation needs a fresh step-up authentication."
            );
    }

    private string? Subject() =>
        User.FindFirstValue("participant_id")
        ?? User.FindFirstValue(ClaimTypes.NameIdentifier)
        ?? User.FindFirstValue("sub");

    private bool IsRole(string role) =>
        User.IsInRole(role)
        || User.Claims.Where(claim => claim.Type is ClaimTypes.Role or "role" or "participant_role")
            .Any(claim => string.Equals(claim.Value, role, StringComparison.OrdinalIgnoreCase));

    private async Task<LlmModelRequest> ReadBodyAsync(CancellationToken ct)
    {
        using var buffer = new MemoryStream();
        var chunk = new byte[4096];
        int read;
        while ((read = await Request.Body.ReadAsync(chunk, ct)) > 0)
        {
            buffer.Write(chunk, 0, read);
            if (buffer.Length > MaximumBodyBytes)
                throw new ProviderAdminException(
                    400,
                    "MODEL_INVALID",
                    "The request body is too large."
                );
        }
        try
        {
            return JsonSerializer.Deserialize<LlmModelRequest>(buffer.ToArray(), BodyOptions)
                ?? throw new ProviderAdminException(
                    400,
                    "MODEL_INVALID",
                    "A JSON object body is required."
                );
        }
        catch (JsonException)
        {
            throw new ProviderAdminException(
                400,
                "MODEL_INVALID",
                "The body is not valid JSON for this operation."
            );
        }
    }

    private static IActionResult ProblemResult(ProviderAdminException problem)
    {
        var words = problem.Code.ToLowerInvariant().Replace('_', ' ');
        var content = new SortedDictionary<string, object?>(StringComparer.Ordinal)
        {
            ["type"] =
                $"https://waooaw.com/problems/{problem.Code.ToLowerInvariant().Replace('_', '-')}",
            ["title"] = char.ToUpperInvariant(words[0]) + words[1..],
            ["status"] = problem.Status,
            ["code"] = problem.Code,
            ["correlationId"] = Guid.NewGuid().ToString("D"),
            ["detail"] = problem.Message,
        };
        return new ContentResult
        {
            StatusCode = problem.Status,
            ContentType = "application/problem+json",
            Content = JsonSerializer.Serialize(content),
        };
    }
}

/// <summary>The models the Founder has switched on, as a signed-in customer may see them: no endpoint, no provider.</summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/models")]
public sealed class CustomerModelsController(ILlmModelAdminService models) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> ListAsync(CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        return Ok(await models.ListEnabledAsync(ct));
    }
}

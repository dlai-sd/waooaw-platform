// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the Founder routes, package F)
// Constitutional basis: C-023, C-059, C-063, FD-24

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record FounderSwitchChangeRequest(
    string? Value,
    string? Reason,
    Guid? RequestId,
    bool AcknowledgeNeeds
);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record FounderSwitchClearRequest(string? Reason, Guid? RequestId);

/// <summary>
/// The Founder's runtime switches: every feature switch, what it needs and whether it is on. Reading needs the Founder; a change needs the
/// Founder and a fresh step-up (the same rule as approving access). A switch turns on only when its hard needs are met and its soft needs
/// are acknowledged; turning off is always allowed. Locked switches never change here. Nothing returned or stored is a secret.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[RequestSizeLimit(4096)]
[Route("api/v1/founder/switches")]
public sealed class FounderSwitchesController(
    FounderSwitchService switches,
    ILogger<FounderSwitchesController> logger
) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> ListAsync(CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, "FOUNDER_SWITCHES") is { } refused)
            return refused;
        return Ok(await switches.ListAsync(ct));
    }

    [HttpPut("{key}")]
    public async Task<IActionResult> SetAsync(
        string key,
        [FromBody] FounderSwitchChangeRequest? body,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (Refuse() is { } refused)
            return refused;
        if (body is null)
            return Problem(400, "request_invalid", "Send a value, a reason and a request id.");
        var result = await switches.SetAsync(
            FounderAdminGate.Subject(User)!,
            key,
            body.Value,
            body.Reason,
            body.RequestId,
            body.AcknowledgeNeeds,
            ct
        );
        if (result.Status is SwitchSetStatus.Applied)
            logger.LogInformation("A Founder switch was changed: {Key}", key);
        return Answer(result);
    }

    [HttpDelete("{key}")]
    public async Task<IActionResult> ClearAsync(
        string key,
        [FromBody] FounderSwitchClearRequest? body,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (Refuse() is { } refused)
            return refused;
        if (body is null)
            return Problem(400, "request_invalid", "Send a reason and a request id.");
        var result = await switches.ClearAsync(
            FounderAdminGate.Subject(User)!,
            key,
            body.Reason,
            body.RequestId,
            ct
        );
        if (result.Status is SwitchSetStatus.Applied)
            logger.LogInformation("A Founder switch was cleared: {Key}", key);
        return Answer(result);
    }

    private IActionResult? Refuse()
    {
        if (FounderAdminGate.Refuse(User, false, "FOUNDER_SWITCHES") is { } refused)
            return refused;
        return PlatformRoles.HasStepUp(User, DateTimeOffset.UtcNow)
            ? null
            : Problem(403, "step_up_required", "This change needs a fresh step-up sign-in.");
    }

    private IActionResult Answer(SwitchSetResult result) =>
        result.Status switch
        {
            SwitchSetStatus.Applied or SwitchSetStatus.Replayed or SwitchSetStatus.Unchanged => Ok(
                new { result.Switch, result.Message }
            ),
            SwitchSetStatus.Unknown => Problem(404, "switch_unknown", "There is no such switch."),
            SwitchSetStatus.Locked => Problem(
                403,
                "switch_locked",
                result.Message ?? "This switch is read-only."
            ),
            SwitchSetStatus.ValueNotAllowed => Problem(
                422,
                "value_not_allowed",
                "That value is not one of the choices for this switch."
            ),
            SwitchSetStatus.RequestInvalid => Problem(
                422,
                "request_invalid",
                "Give a reason of 3 to 300 characters and a request id."
            ),
            SwitchSetStatus.NeedsNotMet => Problem(
                409,
                "needs_not_met",
                "A hard need is not met yet, so this switch cannot be turned on.",
                result.UnmetNeeds
            ),
            SwitchSetStatus.AcknowledgeNeeds => Problem(
                422,
                "acknowledge_needs",
                "Confirm that you have read the needs of this switch.",
                result.UnmetNeeds
            ),
            _ => Problem(
                409,
                "request_conflict",
                "That request id was already used for a different change."
            ),
        };

    private IActionResult Problem(
        int status,
        string code,
        string detail,
        IReadOnlyList<SwitchNeedView>? needs = null
    )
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
        if (needs is not null)
            content["needs"] = needs;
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

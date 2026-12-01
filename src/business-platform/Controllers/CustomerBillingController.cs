// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R007, WC186-R008, WC186-R014
// Constitutional basis: C-001, C-005, C-023, C-026, C-059, C-063

using System.Security.Claims;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record CustomerBillingChangeRequest(
    [property: JsonPropertyName("kind")] string Kind,
    [property: JsonPropertyName("targetPackageCode")] string? TargetPackageCode,
    [property: JsonPropertyName("componentIds")] IReadOnlyList<string>? ComponentIds,
    [property: JsonPropertyName("acknowledged")] bool Acknowledged
);

public sealed record CustomerBillingExportRequest(
    [property: JsonPropertyName("purpose")] string? Purpose
);

public sealed record CustomerBillingProfileRequest(
    [property: JsonPropertyName("legalName")] string? LegalName,
    [property: JsonPropertyName("gstin")] string? Gstin,
    [property: JsonPropertyName("address")] string? Address,
    [property: JsonPropertyName("stateCode")] string? StateCode
);

[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[RequestSizeLimit(16384)]
[Route("api/v1/customer/billing")]
public sealed class CustomerBillingController(
    CustomerBillingService service,
    ILogger<CustomerBillingController> logger
) : ControllerBase
{
    private const string ProblemTitle = "The billing request could not be completed";

    [HttpGet]
    public Task<IActionResult> OverviewAsync(CancellationToken ct) =>
        RunAsync(access => service.OverviewAsync(access, ct));

    [HttpGet("documents/{documentId:guid}")]
    public Task<IActionResult> DocumentAsync(Guid documentId, CancellationToken ct) =>
        RunAsync(access => service.DocumentAsync(access, documentId, ct));

    [HttpGet("profile")]
    public Task<IActionResult> ProfileAsync(CancellationToken ct) =>
        RunAsync(access => service.ProfileAsync(access, ct));

    [HttpPut("profile")]
    public Task<IActionResult> SaveProfileAsync(
        [FromBody] CustomerBillingProfileRequest request,
        CancellationToken ct
    ) =>
        RunAsync(access =>
            service.SaveProfileAsync(
                access,
                new CustomerBillingProfileInput(
                    request.LegalName,
                    request.Gstin,
                    request.Address,
                    request.StateCode
                ),
                ct
            )
        );

    [HttpGet("relationships/{relationshipId:guid}/plans")]
    public Task<IActionResult> PlansAsync(Guid relationshipId, CancellationToken ct) =>
        RunAsync(access => service.PlansAsync(access, relationshipId, ct));

    [HttpPost("relationships/{relationshipId:guid}/consequence")]
    public Task<IActionResult> ConsequenceAsync(
        Guid relationshipId,
        [FromBody] CustomerBillingChangeRequest request,
        CancellationToken ct
    ) =>
        RunAsync(access => service.ConsequenceAsync(access, relationshipId, ChangeOf(request), ct));

    [HttpPost("relationships/{relationshipId:guid}/changes")]
    public Task<IActionResult> ChangeAsync(
        Guid relationshipId,
        [FromHeader(Name = "Idempotency-Key")] string? idempotencyKey,
        [FromBody] CustomerBillingChangeRequest request,
        CancellationToken ct
    )
    {
        if (!Guid.TryParse(idempotencyKey, out var key))
            return Task.FromResult<IActionResult>(
                Failure(400, "IDEMPOTENCY_KEY_REQUIRED", "Idempotency-Key must be a UUID.")
            );
        return RunAsync(access =>
            service.ChangeAsync(
                access,
                relationshipId,
                key,
                ChangeOf(request),
                request.Acknowledged,
                ct
            )
        );
    }

    [HttpGet("relationships/{relationshipId:guid}/evidence-exports/{exportId:guid}")]
    public Task<IActionResult> ExportDocumentAsync(
        Guid relationshipId,
        Guid exportId,
        CancellationToken ct
    ) => RunAsync(access => service.GetExportAsync(access, relationshipId, exportId, ct));

    [HttpPost("relationships/{relationshipId:guid}/evidence-export")]
    public Task<IActionResult> ExportAsync(
        Guid relationshipId,
        [FromHeader(Name = "Idempotency-Key")] string? idempotencyKey,
        [FromBody] CustomerBillingExportRequest? request,
        CancellationToken ct
    )
    {
        if (!Guid.TryParse(idempotencyKey, out var key))
            return Task.FromResult<IActionResult>(
                Failure(400, "IDEMPOTENCY_KEY_REQUIRED", "Idempotency-Key must be a UUID.")
            );
        var purpose = string.IsNullOrWhiteSpace(request?.Purpose)
            ? "customer evidence export after the Hire ended"
            : request.Purpose.Trim();
        return RunAsync(access => service.ExportAsync(access, relationshipId, key, purpose, ct));
    }

    private static CustomerBillingChange ChangeOf(CustomerBillingChangeRequest request) =>
        new(request.Kind ?? string.Empty, request.TargetPackageCode, request.ComponentIds);

    private async Task<IActionResult> RunAsync(Func<CustomerBillingAccess, Task<JsonObject>> action)
    {
        if (
            !HttpContext.Items.TryGetValue(
                TenantIsolationMiddleware.TenantIdItemKey,
                out var tenant
            )
            || tenant is not string tenantText
            || !Guid.TryParse(tenantText, out var tenantId)
            || !CustomerParticipant.TryGetId(HttpContext, out var participantId)
        )
            return Failure(403, "NOT_ACCESSIBLE", "Your billing is not accessible.");
        var correlation = Guid.TryParse(
            Request.Headers["X-Correlation-ID"].FirstOrDefault(),
            out var supplied
        )
            ? supplied.ToString("D")
            : Guid.NewGuid().ToString("D");
        Response.Headers["X-Correlation-ID"] = correlation;
        Response.Headers.CacheControl = "no-store";
        var subject = User.FindFirstValue("sub") ?? participantId.ToString("D");
        try
        {
            var body = await action(
                new CustomerBillingAccess(tenantId, participantId, subject, correlation)
            );
            return Ok(body);
        }
        catch (CustomerBillingException failure)
        {
            return Failure(failure.Status, failure.Code, failure.Detail);
        }
        catch (ArgumentException)
        {
            return Failure(400, "REQUEST_INVALID", "The request could not be understood.");
        }
        catch (ChannelContinuityConflictException)
        {
            return Failure(
                409,
                "IDEMPOTENCY_CONFLICT",
                "That request was already made with different details."
            );
        }
        catch (ConstitutionalActionDeniedException)
        {
            return Failure(403, "NOT_PERMITTED", "This action is not permitted for your account.");
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or TaskCanceledException
                        or InvalidOperationException
                        or KeyNotFoundException
            )
        {
            logger.LogWarning(
                exception,
                "Customer billing request failed; correlation {Correlation}",
                correlation
            );
            return Failure(
                503,
                "BILLING_UNAVAILABLE",
                "Billing did not answer. Nothing was changed; please try again in a moment."
            );
        }
    }

    private ObjectResult Failure(int status, string code, string detail)
    {
        var result = StatusCode(
            status,
            new
            {
                type = $"https://waooaw.com/problems/{code.ToLowerInvariant().Replace('_', '-')}",
                title = ProblemTitle,
                status,
                code,
                detail,
            }
        );
        result.ContentTypes.Add("application/problem+json");
        return result;
    }
}

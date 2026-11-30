// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R013
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R014
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R015
// Constitutional basis: C-007, C-023, C-059, C-063, C-088

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Founder's Hire screens (founder-sales-money-business-platform.openapi.yaml): sales, money, the real-money switch,
/// the alerts raised for money events, and what closing a package does to hired customers. A staff route, never a
/// customer route: only realm role founder is accepted (a customer, or a pricing administrator without the Founder role,
/// is refused every route, read or write), and a write that turns money on or resolves a discrepancy needs a step-up.
/// Every failure is an RFC 7807 problem with a published code.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route(FounderService.PublicRoutePrefix)]
public sealed class FounderController(FounderService founder, FounderAlertService alerts)
    : ControllerBase
{
    private const int MaximumBodyBytes = 16_384;

    [HttpGet("sales")]
    public Task<IActionResult> ListSalesAsync(CancellationToken ct) =>
        RunAsync("listSales", null, ct);

    [HttpGet("sales/{relationshipId}")]
    public Task<IActionResult> GetSaleAsync(string relationshipId, CancellationToken ct) =>
        RunAsync("getSale", Path("relationshipId", relationshipId), ct);

    [HttpGet("money")]
    public Task<IActionResult> MoneyOverviewAsync(CancellationToken ct) =>
        RunAsync("moneyOverview", null, ct);

    [HttpGet("money/tax-documents")]
    public Task<IActionResult> TaxDocumentsAsync(CancellationToken ct) =>
        RunAsync("taxDocuments", null, ct);

    [HttpGet("money/discrepancies")]
    public Task<IActionResult> DiscrepanciesAsync(CancellationToken ct) =>
        RunAsync("moneyDiscrepancies", null, ct);

    [HttpPost("money/gate")]
    public Task<IActionResult> SetMoneyGateAsync(CancellationToken ct) =>
        RunAsync("setMoneyGate", null, ct);

    [HttpPost("money/discrepancies/{discrepancyId}/resolve")]
    public Task<IActionResult> ResolveDiscrepancyAsync(
        string discrepancyId,
        CancellationToken ct
    ) => RunAsync("resolveMoneyDiscrepancy", Path("discrepancyId", discrepancyId), ct);

    [HttpGet("packages/{versionId}/hire-impact")]
    public Task<IActionResult> PackageHireImpactAsync(string versionId, CancellationToken ct) =>
        RunAsync("packageHireImpact", Path("versionId", versionId), ct);

    [HttpGet("alerts")]
    public async Task<IActionResult> AlertsAsync(CancellationToken ct)
    {
        try
        {
            var actor = Actor();
            FounderService.RequireFounder(actor);
            var items = await alerts.EvaluateAsync(actor, ct);
            return new JsonResult(
                new { schemaVersion = FounderService.SchemaVersion, alerts = items }
            );
        }
        catch (PricingAdminProblemException problem)
        {
            return ProblemResult(problem, null);
        }
    }

    private static IReadOnlyDictionary<string, string> Path(string name, string value) =>
        new Dictionary<string, string> { [name] = value };

    private async Task<IActionResult> RunAsync(
        string operation,
        IReadOnlyDictionary<string, string>? pathValues,
        CancellationToken ct
    )
    {
        Guid? correlation = null;
        try
        {
            var actor = Actor();
            FounderService.RequireFounder(actor);
            correlation = HeaderGuid("X-Correlation-ID");
            var body = FounderService.Operations[operation].Writes ? await ReadBodyAsync(ct) : null;
            var result = await founder.ExecuteAsync(
                actor,
                new FounderCommand(
                    operation,
                    pathValues ?? new Dictionary<string, string>(),
                    Request
                        .Query.SelectMany(pair =>
                            pair.Value.Select(value => new KeyValuePair<string, string>(
                                pair.Key,
                                value ?? ""
                            ))
                        )
                        .ToList(),
                    body,
                    HeaderGuid("Idempotency-Key"),
                    correlation
                ),
                ct
            );
            return new ContentResult
            {
                StatusCode = result.Status,
                ContentType = "application/json",
                Content = result.Body?.GetRawText() ?? "{}",
            };
        }
        catch (PricingAdminProblemException problem)
        {
            return ProblemResult(problem, correlation);
        }
    }

    private PricingAdminActor Actor()
    {
        var subject =
            User.FindFirstValue("participant_id")
            ?? User.FindFirstValue(ClaimTypes.NameIdentifier)
            ?? User.FindFirstValue("sub");
        if (User.Identity?.IsAuthenticated != true || string.IsNullOrWhiteSpace(subject))
            throw new PricingAdminProblemException(
                401,
                "FOUNDER_FORBIDDEN",
                "A signed-in Founder is required."
            );
        var tenant =
            HttpContext.Items.TryGetValue(TenantIsolationMiddleware.TenantIdItemKey, out var value)
            && value is string text
            && Guid.TryParse(text, out var parsed)
                ? parsed
                : Guid.Empty;
        return new PricingAdminActor(
            subject,
            tenant,
            IsRole(PlatformRoles.PricingAdmin),
            IsRole(PlatformRoles.Founder),
            PlatformRoles.HasStepUp(User, DateTimeOffset.UtcNow)
        );
    }

    private Guid? HeaderGuid(string name)
    {
        if (!Request.Headers.TryGetValue(name, out var values) || values.Count == 0)
            return null;
        if (values.Count == 1 && Guid.TryParse(values[0], out var parsed) && parsed != Guid.Empty)
            return parsed;
        throw new PricingAdminProblemException(
            400,
            "FOUNDER_REQUEST_INVALID",
            $"{name} must be a UUID."
        );
    }

    private async Task<JsonElement?> ReadBodyAsync(CancellationToken ct)
    {
        using var buffer = new MemoryStream();
        var chunk = new byte[4096];
        int read;
        while ((read = await Request.Body.ReadAsync(chunk, ct)) > 0)
        {
            buffer.Write(chunk, 0, read);
            if (buffer.Length > MaximumBodyBytes)
                throw new PricingAdminProblemException(
                    400,
                    "FOUNDER_REQUEST_INVALID",
                    "The request body is too large."
                );
        }
        if (buffer.Length == 0)
            return null;
        try
        {
            using var document = JsonDocument.Parse(buffer.ToArray());
            return document.RootElement.Clone();
        }
        catch (JsonException)
        {
            throw new PricingAdminProblemException(
                400,
                "FOUNDER_REQUEST_INVALID",
                "The body is not valid JSON."
            );
        }
    }

    private ContentResult ProblemResult(PricingAdminProblemException problem, Guid? correlation)
    {
        var content = new SortedDictionary<string, object?>(StringComparer.Ordinal)
        {
            ["type"] =
                $"https://waooaw.com/problems/{problem.Code.ToLowerInvariant().Replace('_', '-')}",
            ["title"] = problem.Code.Replace('_', ' '),
            ["status"] = problem.Status,
            ["code"] = problem.Code,
            ["correlationId"] = (correlation ?? Guid.NewGuid()).ToString("D"),
            ["detail"] = problem.Detail,
        };
        return new ContentResult
        {
            StatusCode = problem.Status,
            ContentType = "application/problem+json",
            Content = JsonSerializer.Serialize(content),
        };
    }

    private bool IsRole(string role) =>
        User.IsInRole(role)
        || User.Claims.Where(claim => claim.Type is ClaimTypes.Role or "role" or "participant_role")
            .Any(claim => string.Equals(claim.Value, role, StringComparison.OrdinalIgnoreCase));
}

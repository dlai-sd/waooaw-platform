// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R014
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R015
// Constitutional basis: C-007, C-023, C-059, C-063, C-088
using System.Text.Json;
using Microsoft.Extensions.Logging;

namespace Waooaw.BusinessPlatform.Services;

public sealed record FounderOperation(
    string Id,
    string WbeOperation,
    string Method,
    string WbeRoute,
    bool Writes,
    IReadOnlyList<string> QueryNames
);

public sealed record FounderCommand(
    string Operation,
    IReadOnlyDictionary<string, string> PathValues,
    IReadOnlyList<KeyValuePair<string, string>> Query,
    JsonElement? Body,
    Guid? IdempotencyKey,
    Guid? CorrelationId
);

/// <summary>
/// The Business Platform facade of the Founder's Hire screens: every hire, one hire, the money overview, tax documents
/// and discrepancies, the real-money switch, and what closing a package does to hired customers. Only the Founder may
/// use it. A write needs the Founder's fresh sign-in through <see cref="PricingAdminActor.HasStepUp"/>, which is decided
/// once by <c>PlatformRoles.HasStepUp</c>; turning real money off needs none, so it is instant. The platform signs the
/// call to the Billing Engine, which keeps every rule about money (production only, LIVE only, a reason, an audit).
/// </summary>
public sealed class FounderService(
    IPricingAdminGateway gateway,
    PricingAdminWriteLimiter limiter,
    ILogger<FounderService> logger
)
{
    public const string PublicRoutePrefix = "api/v1/founder";
    public const string SchemaVersion = "1.0";
    private const string Founder = "/internal/v1/founder";
    private const string Money = "/internal/v1/money";

    private static readonly string[] NoQuery = [];
    private static readonly string[] LimitQuery = ["limit"];

    private static readonly HashSet<string> PublishedCodes =
    [
        "FOUNDER_FORBIDDEN",
        "FOUNDER_STEP_UP_REQUIRED",
        "FOUNDER_REQUEST_INVALID",
        "FOUNDER_RATE_LIMITED",
        "FOUNDER_NOT_FOUND",
        "FOUNDER_UNAVAILABLE",
        "MONEY_FORBIDDEN",
        "MONEY_NOT_FOUND",
        "MONEY_UNAVAILABLE",
        "MONEY_GATE_STEP_UP_REQUIRED",
        "MONEY_GATE_REASON_REQUIRED",
        "MONEY_GATE_NOT_PRODUCTION",
        "MONEY_RESOLUTION_EVIDENCE_REQUIRED",
        "MONEY_DISCREPANCY_NOT_OPEN",
        "PRICING_REQUEST_INVALID",
    ];

    private static readonly HashSet<int> PassThroughStatuses = [400, 403, 404, 409, 422, 429, 503];

    public static IReadOnlyDictionary<string, FounderOperation> Operations { get; } =
        new FounderOperation[]
        {
            new("listSales", "wbeFounderListHires", "GET", $"{Founder}/hires", false, LimitQuery),
            new(
                "getSale",
                "wbeFounderGetHire",
                "GET",
                $"{Founder}/hires/{{relationshipId}}",
                false,
                NoQuery
            ),
            new(
                "moneyOverview",
                "wbeFounderMoneyOverview",
                "GET",
                $"{Founder}/money/overview",
                false,
                NoQuery
            ),
            new("alertFeed", "wbeFounderAlertFeed", "GET", $"{Founder}/alert-feed", false, NoQuery),
            new(
                "packageHireImpact",
                "wbeFounderPackageHireImpact",
                "GET",
                $"{Founder}/packages/{{versionId}}/hire-impact",
                false,
                NoQuery
            ),
            new(
                "taxDocuments",
                "wbeFounderListTaxDocuments",
                "GET",
                $"{Money}/tax-documents",
                false,
                LimitQuery
            ),
            new(
                "moneyDiscrepancies",
                "wbeListMoneyDiscrepancies",
                "GET",
                $"{Money}/discrepancies",
                false,
                NoQuery
            ),
            new("setMoneyGate", "wbeSetMoneyGate", "POST", $"{Money}/gate", true, NoQuery),
            new(
                "resolveMoneyDiscrepancy",
                "wbeResolveMoneyDiscrepancy",
                "POST",
                $"{Money}/discrepancies/{{discrepancyId}}/resolve",
                true,
                NoQuery
            ),
        }.ToDictionary(operation => operation.Id, StringComparer.Ordinal);

    public static void RequireFounder(PricingAdminActor actor)
    {
        if (!actor.IsFounder)
            throw Problem(403, "FOUNDER_FORBIDDEN", "Only the Founder may do this.");
    }

    public async Task<PricingAdminResult> ExecuteAsync(
        PricingAdminActor actor,
        FounderCommand command,
        CancellationToken ct
    )
    {
        if (!Operations.TryGetValue(command.Operation, out var operation))
            throw Problem(404, "FOUNDER_NOT_FOUND", "The operation does not exist.");
        RequireFounder(actor);
        var correlation = command.CorrelationId ?? Guid.NewGuid();
        Dictionary<string, JsonElement>? body = null;
        if (operation.Writes)
        {
            if (command.IdempotencyKey is null || command.CorrelationId is null)
                throw Problem(
                    400,
                    "FOUNDER_REQUEST_INVALID",
                    "Idempotency-Key and X-Correlation-ID are required."
                );
            body = PrepareBody(operation, command.Body);
            RequireStepUp(actor, operation, body);
            if (!limiter.TryAcquire(actor.Subject))
                throw Problem(429, "FOUNDER_RATE_LIMITED", "Too many changes; retry shortly.");
        }
        var path = BuildPath(operation, command.PathValues);
        var subject = command.PathValues.Values.FirstOrDefault() ?? "founder";
        var bytes = body is null
            ? Array.Empty<byte>()
            : JsonSerializer.SerializeToUtf8Bytes(
                new SortedDictionary<string, JsonElement>(body, StringComparer.Ordinal)
            );
        PricingGatewayResponse response;
        try
        {
            response = await gateway.SendAsync(
                new PricingGatewayRequest(
                    operation.WbeOperation,
                    operation.Method,
                    operation.WbeRoute,
                    path,
                    BuildQuery(operation, command.Query),
                    bytes,
                    actor.Subject,
                    "FOUNDER",
                    actor.HasStepUp,
                    actor.TenantId,
                    subject,
                    correlation,
                    operation.Writes ? command.IdempotencyKey : null
                ),
                ct
            );
        }
        catch (PricingAdminOwnerUnavailableException exception)
        {
            logger.LogWarning(
                exception,
                "founder owner unavailable operation={Operation}",
                operation.Id
            );
            throw Problem(
                503,
                "FOUNDER_UNAVAILABLE",
                "The billing owner is unavailable; retry shortly."
            );
        }
        if (response.Status is < 200 or >= 300)
            throw MapFailure(response);
        return new PricingAdminResult(response.Status, response.Body, null);
    }

    private static void RequireStepUp(
        PricingAdminActor actor,
        FounderOperation operation,
        Dictionary<string, JsonElement> body
    )
    {
        // Real money going OFF is the safe direction and is never held up by a sign-in.
        var needed =
            operation.Id == "resolveMoneyDiscrepancy"
            || (
                operation.Id == "setMoneyGate"
                && body.TryGetValue("enabled", out var enabled)
                && enabled.ValueKind == JsonValueKind.True
            );
        if (needed && !actor.HasStepUp)
            throw Problem(
                403,
                "FOUNDER_STEP_UP_REQUIRED",
                "This needs a fresh sign-in. Sign in again, then retry."
            );
    }

    private static Dictionary<string, JsonElement> PrepareBody(
        FounderOperation operation,
        JsonElement? body
    )
    {
        if (body is not { ValueKind: JsonValueKind.Object } element)
            throw Problem(400, "FOUNDER_REQUEST_INVALID", "The body must be a JSON object.");
        var members = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        foreach (var property in element.EnumerateObject())
            members[property.Name] = property.Value.Clone();
        if (
            !members.TryGetValue("schemaVersion", out var version)
            || version.ValueKind != JsonValueKind.String
            || version.GetString() != SchemaVersion
        )
            throw Problem(400, "FOUNDER_REQUEST_INVALID", "schemaVersion must be 1.0.");
        string[] allowed;
        if (operation.Id == "setMoneyGate")
        {
            if (
                !members.TryGetValue("enabled", out var enabled)
                || enabled.ValueKind is not (JsonValueKind.True or JsonValueKind.False)
                || !members.TryGetValue("reason", out var reason)
                || reason.ValueKind != JsonValueKind.String
                || string.IsNullOrWhiteSpace(reason.GetString())
                || reason.GetString()!.Length > 500
            )
                throw Problem(400, "FOUNDER_REQUEST_INVALID", "enabled and a reason are required.");
            allowed = ["schemaVersion", "enabled", "reason"];
        }
        else
        {
            if (
                !members.TryGetValue("evidenceId", out var evidence)
                || evidence.ValueKind != JsonValueKind.String
                || !Guid.TryParse(evidence.GetString(), out _)
            )
                throw Problem(400, "FOUNDER_REQUEST_INVALID", "evidenceId must be a UUID.");
            allowed = ["schemaVersion", "evidenceId"];
        }
        return members
            .Where(pair => allowed.Contains(pair.Key))
            .ToDictionary(pair => pair.Key, pair => pair.Value);
    }

    private static string BuildPath(
        FounderOperation operation,
        IReadOnlyDictionary<string, string> values
    )
    {
        var path = operation.WbeRoute;
        foreach (var name in new[] { "relationshipId", "versionId", "discrepancyId" })
        {
            var token = "{" + name + "}";
            if (!path.Contains(token, StringComparison.Ordinal))
                continue;
            if (!values.TryGetValue(name, out var raw) || !Guid.TryParse(raw, out var id))
                throw Problem(400, "FOUNDER_REQUEST_INVALID", $"{name} must be a UUID.");
            path = path.Replace(token, id.ToString("D"), StringComparison.Ordinal);
        }
        return path;
    }

    private static string? BuildQuery(
        FounderOperation operation,
        IReadOnlyList<KeyValuePair<string, string>> query
    )
    {
        if (query.Count == 0)
            return null;
        var parts = new List<string>();
        foreach (var (name, value) in query)
        {
            if (
                !operation.QueryNames.Contains(name)
                || !int.TryParse(value, out var number)
                || number is < 1 or > 200
            )
                throw Problem(
                    400,
                    "FOUNDER_REQUEST_INVALID",
                    $"The query parameter {name} is not accepted."
                );
            parts.Add($"{Uri.EscapeDataString(name)}={number}");
        }
        return string.Join('&', parts);
    }

    private static PricingAdminProblemException MapFailure(PricingGatewayResponse response)
    {
        string? code = null;
        if (
            response.Body is { ValueKind: JsonValueKind.Object } problem
            && problem.TryGetProperty("code", out var value)
            && value.ValueKind == JsonValueKind.String
        )
            code = value.GetString();
        if (
            code is null
            || !PublishedCodes.Contains(code)
            || !PassThroughStatuses.Contains(response.Status)
        )
            return Problem(
                503,
                "FOUNDER_UNAVAILABLE",
                "The billing owner could not complete the request."
            );
        return new PricingAdminProblemException(response.Status, code, DetailFor(code));
    }

    private static string DetailFor(string code) =>
        code switch
        {
            "FOUNDER_FORBIDDEN" or "MONEY_FORBIDDEN" => "Only the Founder may do this.",
            "MONEY_GATE_STEP_UP_REQUIRED" => "Turning real money on needs a fresh sign-in.",
            "MONEY_GATE_REASON_REQUIRED" => "A reason is required.",
            "MONEY_GATE_NOT_PRODUCTION" =>
                "Real money can be turned on only in Production, in LIVE mode.",
            "MONEY_RESOLUTION_EVIDENCE_REQUIRED" => "Resolving a discrepancy needs an evidence id.",
            "MONEY_DISCREPANCY_NOT_OPEN" => "That discrepancy is not open.",
            "FOUNDER_NOT_FOUND" or "MONEY_NOT_FOUND" => "It does not exist.",
            "FOUNDER_REQUEST_INVALID" or "PRICING_REQUEST_INVALID" => "The request is not valid.",
            _ => "The billing owner could not complete the request.",
        };

    private static PricingAdminProblemException Problem(int status, string code, string detail) =>
        new(status, code, detail);
}

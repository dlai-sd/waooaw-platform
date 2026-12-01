// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Constitutional basis: C-023, C-026, C-059, C-063, C-088

using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>The signed caller of one customer billing call: the tenant and relationship come from the session and the membership, never the request body.</summary>
public sealed record CustomerBillingCaller(
    Guid TenantId,
    Guid RelationshipId,
    string ActorSubject,
    string EffectiveRole,
    string CorrelationId,
    string? SubjectReference = null
);

/// <summary>What the billing owner answered to a profile write: its status, body and the refusal code if it refused.</summary>
public sealed record CustomerBillingProfileWrite(
    int Status,
    JsonElement? Body,
    string? ProblemCode
);

public sealed record CustomerBillingCommandResult(
    string Status,
    Guid CommandId,
    bool Replayed,
    string? ProblemCode,
    JsonElement? Outcome
);

/// <summary>The billing owner's customer-facing reads and lifecycle commands, called with the signed workload identity and never with a customer token.</summary>
public interface ICustomerBillingGateway
{
    Task<JsonElement?> GetBillingAsync(CustomerBillingCaller caller, CancellationToken ct);

    Task<JsonElement?> GetProjectionAsync(CustomerBillingCaller caller, CancellationToken ct);

    Task<JsonElement?> PreviewAsync(
        CustomerBillingCaller caller,
        string commandKind,
        string? targetPackageCode,
        IReadOnlyList<string>? componentIds,
        CancellationToken ct
    );

    Task<CustomerBillingCommandResult?> SubmitAsync(
        CustomerBillingCaller caller,
        Guid idempotencyKey,
        string expectedProjectionVersion,
        string commandKind,
        string? targetPackageCode,
        IReadOnlyList<string>? componentIds,
        CancellationToken ct
    );

    Task<JsonElement?> ListDocumentsAsync(
        Guid tenantId,
        string actorSubject,
        string correlationId,
        CancellationToken ct
    );

    Task<JsonElement?> GetDocumentAsync(
        Guid tenantId,
        string actorSubject,
        string correlationId,
        Guid documentId,
        CancellationToken ct
    );

    Task<JsonElement?> GetProfileAsync(
        Guid tenantId,
        Guid customerId,
        string actorSubject,
        string correlationId,
        CancellationToken ct
    );

    Task<CustomerBillingProfileWrite?> PutProfileAsync(
        Guid tenantId,
        Guid customerId,
        string actorSubject,
        string correlationId,
        string bodyJson,
        CancellationToken ct
    );
}

public sealed class UnconfiguredCustomerBillingGateway : ICustomerBillingGateway
{
    public Task<JsonElement?> GetBillingAsync(CustomerBillingCaller caller, CancellationToken ct) =>
        Task.FromResult<JsonElement?>(null);

    public Task<JsonElement?> GetProjectionAsync(
        CustomerBillingCaller caller,
        CancellationToken ct
    ) => Task.FromResult<JsonElement?>(null);

    public Task<JsonElement?> PreviewAsync(
        CustomerBillingCaller caller,
        string commandKind,
        string? targetPackageCode,
        IReadOnlyList<string>? componentIds,
        CancellationToken ct
    ) => Task.FromResult<JsonElement?>(null);

    public Task<CustomerBillingCommandResult?> SubmitAsync(
        CustomerBillingCaller caller,
        Guid idempotencyKey,
        string expectedProjectionVersion,
        string commandKind,
        string? targetPackageCode,
        IReadOnlyList<string>? componentIds,
        CancellationToken ct
    ) => Task.FromResult<CustomerBillingCommandResult?>(null);

    public Task<JsonElement?> ListDocumentsAsync(
        Guid tenantId,
        string actorSubject,
        string correlationId,
        CancellationToken ct
    ) => Task.FromResult<JsonElement?>(null);

    public Task<JsonElement?> GetDocumentAsync(
        Guid tenantId,
        string actorSubject,
        string correlationId,
        Guid documentId,
        CancellationToken ct
    ) => Task.FromResult<JsonElement?>(null);

    public Task<JsonElement?> GetProfileAsync(
        Guid tenantId,
        Guid customerId,
        string actorSubject,
        string correlationId,
        CancellationToken ct
    ) => Task.FromResult<JsonElement?>(null);

    public Task<CustomerBillingProfileWrite?> PutProfileAsync(
        Guid tenantId,
        Guid customerId,
        string actorSubject,
        string correlationId,
        string bodyJson,
        CancellationToken ct
    ) => Task.FromResult<CustomerBillingProfileWrite?>(null);
}

public sealed class AuthenticatedCustomerBillingGateway : ICustomerBillingGateway, IDisposable
{
    public const string NilRelationshipId = "00000000-0000-0000-0000-000000000000";
    internal const string ProfileRoute = "/internal/v1/billing-profile";
    internal const string GetProfileOperation = "wbeGetBillingProfile";
    internal const string PutProfileOperation = "wbePutBillingProfile";
    internal const string SummaryRoute =
        "/internal/v1/customer-billing/relationships/{relationshipId}";
    internal const string SummaryOperation = "wbeGetCustomerBilling";
    internal const string ConsequenceRoute =
        "/internal/v1/customer-billing/relationships/{relationshipId}/consequence";
    internal const string ConsequenceOperation = "wbePreviewCustomerLifecycle";
    internal const string ProjectionRoute =
        "/internal/v1/relationships/{relationshipId}/commercial-projection";
    internal const string ProjectionOperation = "getRelationshipCommercialProjection";
    internal const string CommandRoute =
        "/internal/v1/relationships/{relationshipId}/commercial-commands";
    internal const string CommandOperation = "submitRelationshipCommercialCommand";
    internal const string OutcomeRoute =
        "/internal/v1/relationships/{relationshipId}/commercial-commands/{commandId}";
    internal const string OutcomeOperation = "getRelationshipCommercialCommand";
    internal const string DocumentsRoute = "/internal/v1/tax-documents";
    internal const string DocumentsOperation = "wbeListTaxDocuments";
    internal const string DocumentRoute = "/internal/v1/tax-documents/{documentId}";
    internal const string DocumentOperation = "wbeGetTaxDocument";
    private const string EmptyDigest =
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
    private const int MaximumDocuments = 100;

    private readonly WorkloadIdentityClient _identity;
    private readonly HttpClient _client;

    public AuthenticatedCustomerBillingGateway(WorkloadIdentityClient identity, Uri endpoint)
    {
        _identity = identity;
        _client = identity.CreateClient(endpoint, "billing-engine");
    }

    public Task<JsonElement?> GetBillingAsync(CustomerBillingCaller caller, CancellationToken ct) =>
        ReadAsync(
            caller,
            SummaryRoute,
            SummaryOperation,
            RelationshipPath(SummaryRoute, caller.RelationshipId),
            ct
        );

    public Task<JsonElement?> GetProjectionAsync(
        CustomerBillingCaller caller,
        CancellationToken ct
    ) =>
        ReadAsync(
            caller,
            ProjectionRoute,
            ProjectionOperation,
            RelationshipPath(ProjectionRoute, caller.RelationshipId),
            ct
        );

    public async Task<JsonElement?> PreviewAsync(
        CustomerBillingCaller caller,
        string commandKind,
        string? targetPackageCode,
        IReadOnlyList<string>? componentIds,
        CancellationToken ct
    )
    {
        // The billing owner signs the body as its sorted request with absent fields as null; the bytes sent are the bytes signed.
        var body = new JsonObject
        {
            ["commandKind"] = commandKind,
            ["componentIds"] = ComponentArray(componentIds),
            ["targetPackageCode"] = targetPackageCode,
        }.ToJsonString();
        using var response = await SendAsync(
            caller,
            HttpMethod.Post,
            ConsequenceRoute,
            ConsequenceOperation,
            RelationshipPath(ConsequenceRoute, caller.RelationshipId),
            Encoding.UTF8.GetBytes(body),
            null,
            ct
        );
        return await ReadBodyAsync(response, ct);
    }

    public async Task<CustomerBillingCommandResult?> SubmitAsync(
        CustomerBillingCaller caller,
        Guid idempotencyKey,
        string expectedProjectionVersion,
        string commandKind,
        string? targetPackageCode,
        IReadOnlyList<string>? componentIds,
        CancellationToken ct
    )
    {
        var body = new JsonObject
        {
            ["expectedProjectionVersion"] = expectedProjectionVersion,
            ["payload"] = new JsonObject
            {
                ["amountInrPaise"] = null,
                ["commandKind"] = commandKind,
                ["componentIds"] = ComponentArray(componentIds),
                ["pacingChoice"] = null,
                ["targetPackageCode"] = targetPackageCode,
            },
            ["schemaVersion"] = "1.0",
        }.ToJsonString();
        using var response = await SendAsync(
            caller,
            HttpMethod.Post,
            CommandRoute,
            CommandOperation,
            RelationshipPath(CommandRoute, caller.RelationshipId),
            Encoding.UTF8.GetBytes(body),
            idempotencyKey.ToString("D"),
            ct
        );
        if (response is null)
            return null;
        var root = await ReadBodyAsync(response, ct);
        if (root is not { ValueKind: JsonValueKind.Object } receipt)
            return null;
        if (response.StatusCode is HttpStatusCode.OK or HttpStatusCode.Accepted)
        {
            var commandId =
                receipt.TryGetProperty("commandId", out var id) && id.TryGetGuid(out var parsed)
                    ? parsed
                    : Guid.Empty;
            var status =
                receipt.TryGetProperty("status", out var state)
                && state.ValueKind == JsonValueKind.String
                    ? state.GetString()!
                    : "UNKNOWN";
            var replayed =
                receipt.TryGetProperty("replayed", out var replay)
                && replay.ValueKind == JsonValueKind.True;
            var outcome =
                commandId == Guid.Empty ? null : await OutcomeAsync(caller, commandId, ct);
            if (
                outcome is { } resolved
                && resolved.TryGetProperty("status", out var final)
                && final.ValueKind == JsonValueKind.String
            )
                status = final.GetString()!;
            return new CustomerBillingCommandResult(status, commandId, replayed, null, outcome);
        }
        return new CustomerBillingCommandResult(
            response.StatusCode == HttpStatusCode.Conflict ? "CONFLICT" : "REJECTED",
            Guid.Empty,
            false,
            ProblemCode(receipt) ?? $"HTTP_{(int)response.StatusCode}",
            null
        );
    }

    public Task<JsonElement?> ListDocumentsAsync(
        Guid tenantId,
        string actorSubject,
        string correlationId,
        CancellationToken ct
    ) =>
        ReadAsync(
            TenantCaller(tenantId, actorSubject, correlationId),
            DocumentsRoute,
            DocumentsOperation,
            $"{DocumentsRoute}?tenantId={tenantId:D}&limit={MaximumDocuments}",
            ct
        );

    public Task<JsonElement?> GetDocumentAsync(
        Guid tenantId,
        string actorSubject,
        string correlationId,
        Guid documentId,
        CancellationToken ct
    ) =>
        ReadAsync(
            TenantCaller(tenantId, actorSubject, correlationId),
            DocumentRoute,
            DocumentOperation,
            $"{DocumentsRoute}/{documentId:D}?tenantId={tenantId:D}",
            ct
        );

    public Task<JsonElement?> GetProfileAsync(
        Guid tenantId,
        Guid customerId,
        string actorSubject,
        string correlationId,
        CancellationToken ct
    ) =>
        ReadAsync(
            ProfileCaller(tenantId, customerId, actorSubject, correlationId),
            ProfileRoute,
            GetProfileOperation,
            $"{ProfileRoute}?tenantId={tenantId:D}&customerId={customerId:D}",
            ct
        );

    public async Task<CustomerBillingProfileWrite?> PutProfileAsync(
        Guid tenantId,
        Guid customerId,
        string actorSubject,
        string correlationId,
        string bodyJson,
        CancellationToken ct
    )
    {
        using var response = await SendAsync(
            ProfileCaller(tenantId, customerId, actorSubject, correlationId),
            HttpMethod.Put,
            ProfileRoute,
            PutProfileOperation,
            $"{ProfileRoute}?tenantId={tenantId:D}&customerId={customerId:D}",
            Encoding.UTF8.GetBytes(bodyJson),
            null,
            ct
        );
        if (response is null)
            return null;
        var root = await ReadBodyAsync(response, ct);
        return new CustomerBillingProfileWrite(
            (int)response.StatusCode,
            root,
            response.IsSuccessStatusCode || root is null ? null : ProblemCode(root.Value)
        );
    }

    public void Dispose() => _client.Dispose();

    private static CustomerBillingCaller ProfileCaller(
        Guid tenantId,
        Guid customerId,
        string actorSubject,
        string correlationId
    ) =>
        new(
            tenantId,
            Guid.Empty,
            actorSubject,
            "EMPLOYER",
            correlationId,
            customerId.ToString("D")
        );

    private static CustomerBillingCaller TenantCaller(
        Guid tenantId,
        string actorSubject,
        string correlationId
    ) => new(tenantId, Guid.Empty, actorSubject, "EMPLOYER", correlationId);

    private static string RelationshipPath(string route, Guid relationshipId) =>
        route.Replace("{relationshipId}", relationshipId.ToString("D"));

    private static JsonNode? ComponentArray(IReadOnlyList<string>? componentIds) =>
        componentIds is null
            ? null
            : new JsonArray(
                componentIds.Select(item => (JsonNode?)JsonValue.Create(item)).ToArray()
            );

    private async Task<JsonElement?> OutcomeAsync(
        CustomerBillingCaller caller,
        Guid commandId,
        CancellationToken ct
    )
    {
        var path = RelationshipPath(OutcomeRoute, caller.RelationshipId)
            .Replace("{commandId}", commandId.ToString("D"));
        var root = await ReadAsync(caller, OutcomeRoute, OutcomeOperation, path, ct);
        return
            root is { ValueKind: JsonValueKind.Object } outcome
            && outcome.TryGetProperty("commandId", out var echoed)
            && echoed.TryGetGuid(out var parsed)
            && parsed == commandId
            ? root
            : null;
    }

    private async Task<JsonElement?> ReadAsync(
        CustomerBillingCaller caller,
        string route,
        string operation,
        string path,
        CancellationToken ct
    )
    {
        using var response = await SendAsync(
            caller,
            HttpMethod.Get,
            route,
            operation,
            path,
            null,
            null,
            ct
        );
        return response is { IsSuccessStatusCode: true } ? await ReadBodyAsync(response, ct) : null;
    }

    private static async Task<JsonElement?> ReadBodyAsync(
        HttpResponseMessage? response,
        CancellationToken ct
    )
    {
        if (response is null)
            return null;
        try
        {
            using var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(ct),
                cancellationToken: ct
            );
            return document.RootElement.Clone();
        }
        catch (Exception exception) when (exception is JsonException or InvalidOperationException)
        {
            return null;
        }
    }

    private async Task<HttpResponseMessage?> SendAsync(
        CustomerBillingCaller caller,
        HttpMethod method,
        string route,
        string operation,
        string path,
        byte[]? body,
        string? idempotencyKey,
        CancellationToken ct
    )
    {
        var digest = body is null ? EmptyDigest : Convert.ToHexStringLower(SHA256.HashData(body));
        var envelope = _identity.Sign(
            new DelegatedRequestContext(
                caller.ActorSubject,
                caller.EffectiveRole,
                caller.TenantId.ToString("D"),
                caller.RelationshipId == Guid.Empty
                    ? NilRelationshipId
                    : caller.RelationshipId.ToString("D"),
                operation,
                caller.SubjectReference ?? caller.RelationshipId.ToString("D"),
                Guid.NewGuid().ToString("D"),
                idempotencyKey,
                new Dictionary<string, string>(),
                caller.CorrelationId
            ),
            _identity.GetAudience("billing-engine"),
            method.Method,
            route,
            operation,
            1,
            digest,
            DateTimeOffset.UtcNow
        );
        using var request = new HttpRequestMessage(method, path);
        if (body is not null)
        {
            request.Content = new ByteArrayContent(body);
            request.Content.Headers.ContentType = new("application/json");
        }
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", envelope);
        request.Headers.Add("X-Correlation-ID", caller.CorrelationId);
        if (idempotencyKey is not null)
            request.Headers.Add("Idempotency-Key", idempotencyKey);
        try
        {
            return await _client.SendAsync(request, HttpCompletionOption.ResponseContentRead, ct);
        }
        catch (Exception exception)
            when (exception is HttpRequestException or TaskCanceledException)
        {
            return null;
        }
    }

    /// <summary>The billing owner reports a refusal as <c>{"detail": "CODE"}</c> or <c>{"detail": {"code": "CODE"}}</c>.</summary>
    internal static string? ProblemCode(JsonElement root)
    {
        if (
            root.ValueKind != JsonValueKind.Object
            || !root.TryGetProperty("detail", out var detail)
        )
            return null;
        if (detail.ValueKind == JsonValueKind.String)
            return detail.GetString();
        return
            detail.ValueKind == JsonValueKind.Object
            && detail.TryGetProperty("code", out var nested)
            && nested.ValueKind == JsonValueKind.String
            ? nested.GetString()
            : null;
    }
}

// Implements: architecture/reference/api-specs/professional-runtime.openapi.yaml startStandingEventTurn, cancelStandingEventTurn (WC-229, ADR-074 Amendment 2)
// Constitutional basis: C-001, C-023, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.TrialPass;

namespace Waooaw.BusinessPlatform.Services.Autonomous;

/// <summary>
/// Business Platform's signed call to the Professional Runtime for one autonomous turn, over the same workload identity and service bearer as the other relationship
/// routes. The body carries the mandate, reservation and trigger references Business Platform already holds; the runtime issues none of them. Any failure to reach
/// or read the runtime is a failed turn (never a completed one), and the dispatcher closes the allowance by the existing rules.
/// </summary>
public sealed class HttpAutonomousTurnGateway : IAutonomousTurnGateway, IDisposable
{
    private const string StartRoute =
        "/api/v1/internal/relationships/{relationshipId}/standing-event-turns";
    private const string CancelRoute =
        "/api/v1/internal/relationships/{relationshipId}/standing-event-turns/{dispatchId}";
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private readonly WorkloadIdentityClient _identity;
    private readonly HttpClient _runtime;
    private readonly Dictionary<
        Guid,
        (Guid Tenant, Guid Relationship, string Actor, string Role)
    > _running = [];

    public HttpAutonomousTurnGateway(
        WorkloadIdentityClient identity,
        Uri professionalRuntimeBaseAddress
    )
    {
        _identity = identity;
        _runtime = identity.CreateClient(professionalRuntimeBaseAddress, "professional-runtime");
    }

    private HttpRequestMessage Signed(
        HttpMethod method,
        string route,
        string path,
        string operation,
        Guid tenant,
        Guid relationship,
        string actor,
        string role,
        Guid correlation,
        string body
    )
    {
        var context = new DelegatedRequestContext(
            ActorSubject: actor,
            EffectiveRole: role,
            TenantId: tenant.ToString(),
            RelationshipId: relationship.ToString(),
            Purpose: operation,
            SubjectReference: relationship.ToString(),
            CommandId: correlation.ToString(),
            IdempotencyKey: null,
            ExpectedVersions: new Dictionary<string, string>(),
            CorrelationId: correlation.ToString()
        );
        var digest = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(body)));
        var bearer = _identity.Sign(
            context,
            _identity.GetAudience("professional-runtime"),
            method.Method,
            route,
            operation,
            1,
            digest,
            DateTimeOffset.UtcNow
        );
        var request = new HttpRequestMessage(method, path);
        if (method == HttpMethod.Post)
            request.Content = new StringContent(body, Encoding.UTF8, "application/json");
        request.Headers.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue(
            "Bearer",
            bearer
        );
        request.Headers.Add("X-Correlation-ID", correlation.ToString());
        return request;
    }

    /// <summary>The exact request body of the runtime route; a shared fixture proves the runtime accepts it.</summary>
    internal static string BuildBody(AutonomousTurnEnvelope envelope) =>
        JsonSerializer.Serialize(
            new SortedDictionary<string, object?>
            {
                ["schemaVersion"] = "1.0",
                ["dispatchId"] = envelope.DispatchId,
                ["mandate"] = envelope.Mandate,
                ["reservation"] = new SortedDictionary<string, object?>
                {
                    ["id"] = envelope.Reservation.Id,
                    ["paise"] = envelope.Reservation.Paise,
                    ["expiresAt"] = envelope.Reservation.ExpiresAt,
                    ["executionRef"] = envelope.Reservation.ExecutionRef,
                },
                ["triggerIdentity"] = envelope.TriggerIdentity,
                ["records"] = envelope.Records.Select(record => new SortedDictionary<
                    string,
                    object?
                >
                {
                    ["kind"] = record.Kind,
                    ["ref"] = record.Id,
                }),
                ["lineageId"] = envelope.LineageId,
                ["stage"] = envelope.Stage,
                ["authorityRevision"] = envelope.AuthorityRevision,
            },
            Json
        );

    public async Task<AutonomousTurnOutcome> RunAsync(
        AutonomousTurnEnvelope envelope,
        CancellationToken ct
    )
    {
        var mandate = envelope.Mandate;
        var body = BuildBody(envelope);
        lock (_running)
            _running[envelope.DispatchId] = (
                mandate.TenantId,
                mandate.RelationshipId,
                mandate.ActorId.ToString(),
                mandate.ActorRole
            );
        try
        {
            using var request = Signed(
                HttpMethod.Post,
                StartRoute,
                StartRoute.Replace("{relationshipId}", mandate.RelationshipId.ToString()),
                "startStandingEventTurn",
                mandate.TenantId,
                mandate.RelationshipId,
                mandate.ActorId.ToString(),
                mandate.ActorRole,
                envelope.DispatchId,
                body
            );
            using var response = await _runtime.SendAsync(request, ct);
            if (!response.IsSuccessStatusCode)
                return new AutonomousTurnOutcome(AutonomousTurnOutcome.Failed, null);
            using var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(ct),
                cancellationToken: ct
            );
            var root = document.RootElement;
            var conclusion = root.GetProperty("conclusion").GetString();
            var (spend, _) = ReasoningSpend.Read(root);
            return
                conclusion
                    is AutonomousTurnOutcome.Completed
                        or AutonomousTurnOutcome.NoActionRequired
                ? new AutonomousTurnOutcome(conclusion, spend)
                : new AutonomousTurnOutcome(AutonomousTurnOutcome.Failed, spend);
        }
        catch (Exception error)
            when (error
                    is HttpRequestException
                        or TaskCanceledException
                        or JsonException
                        or InvalidOperationException
                        or KeyNotFoundException
                        or WorkloadCredentialsUnavailableException
            )
        {
            return new AutonomousTurnOutcome(AutonomousTurnOutcome.Failed, null);
        }
        finally
        {
            lock (_running)
                _running.Remove(envelope.DispatchId);
        }
    }

    public async Task CancelAsync(Guid dispatchId, CancellationToken ct)
    {
        (Guid Tenant, Guid Relationship, string Actor, string Role) known;
        lock (_running)
            if (!_running.TryGetValue(dispatchId, out known))
                return;
        using var request = Signed(
            HttpMethod.Delete,
            CancelRoute,
            CancelRoute
                .Replace("{relationshipId}", known.Relationship.ToString())
                .Replace("{dispatchId}", dispatchId.ToString()),
            "cancelStandingEventTurn",
            known.Tenant,
            known.Relationship,
            known.Actor,
            known.Role,
            dispatchId,
            string.Empty
        );
        using var response = await _runtime.SendAsync(request, ct);
    }

    public void Dispose() => _runtime.Dispose();
}

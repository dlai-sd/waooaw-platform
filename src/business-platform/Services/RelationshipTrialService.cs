// Implements: work-contracts/WC-058-goal005-ae01-discover-trial-configure.md §WC058-04
// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-04
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R005
// constitutional_basis: C-023, C-026, C-049, C-059, C-088

using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed record WbeTrialEntitlement(
    Guid TrialId,
    DateTimeOffset StartsAt,
    DateTimeOffset ExpiresAt
);

public sealed record WbeTrialStatus(Guid TrialId, string Status);

/// <summary>What the wallet owner needs to credit the trial grant and bind the verified identity.</summary>
public sealed record TrialIdentityContext(Guid TenantId, string? IdentitySubjectHash);

/// <summary>The verified WhatsApp identity hash of the caller; never the phone number.</summary>
public static class TrialIdentityHash
{
    private static readonly System.Text.RegularExpressions.Regex Pattern = new(
        "^[0-9a-fA-F]{64}$",
        System.Text.RegularExpressions.RegexOptions.Compiled
    );

    public static string? FromClaims(System.Security.Claims.ClaimsPrincipal user)
    {
        var channel = user.FindFirst("channel")?.Value;
        var hash = user.FindFirst("external_subject_hash")?.Value;
        return
            string.Equals(channel, "WHATSAPP", StringComparison.OrdinalIgnoreCase)
            && hash is not null
            && Pattern.IsMatch(hash)
            ? hash.ToLowerInvariant()
            : null;
    }
}

public sealed record PrTrialWorkflow(Guid TrialId, string WorkflowState, DateTimeOffset ExpiresAt);

public sealed record RelationshipTrialResult(
    Guid TrialId,
    DateTimeOffset StartsAt,
    DateTimeOffset ExpiresAt,
    string Status
);

public sealed record TrialAcquisitionCompletion(
    AdmitRelationshipResult Admission,
    RelationshipTrialResult Trial
);

public interface IRelationshipTrialOwnerGateway
{
    bool IsConfigured { get; }

    Task<WbeTrialEntitlement?> StartWbeTrialAsync(
        Guid customerId,
        string professionalType,
        string professionalVersion,
        Guid relationshipId,
        Guid correlationId,
        CancellationToken cancellationToken,
        TrialIdentityContext? context = null
    );
    Task<WbeTrialStatus?> GetWbeTrialStatusAsync(
        Guid customerId,
        Guid trialId,
        CancellationToken cancellationToken
    );
    Task<PrTrialWorkflow?> StartPrTrialAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid agentInstanceId,
        Guid professionalAdmissionId,
        string professionalType,
        string professionalVersion,
        Guid trialId,
        DateTimeOffset startsAt,
        DateTimeOffset expiresAt,
        Guid correlationId,
        CancellationToken cancellationToken
    );
}

public sealed class UnconfiguredRelationshipTrialOwnerGateway : IRelationshipTrialOwnerGateway
{
    public bool IsConfigured => false;

    public Task<WbeTrialEntitlement?> StartWbeTrialAsync(
        Guid customerId,
        string professionalType,
        string professionalVersion,
        Guid relationshipId,
        Guid correlationId,
        CancellationToken cancellationToken,
        TrialIdentityContext? context = null
    ) => Task.FromResult<WbeTrialEntitlement?>(null);

    public Task<WbeTrialStatus?> GetWbeTrialStatusAsync(
        Guid customerId,
        Guid trialId,
        CancellationToken cancellationToken
    ) => Task.FromResult<WbeTrialStatus?>(null);

    public Task<PrTrialWorkflow?> StartPrTrialAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid agentInstanceId,
        Guid professionalAdmissionId,
        string professionalType,
        string professionalVersion,
        Guid trialId,
        DateTimeOffset startsAt,
        DateTimeOffset expiresAt,
        Guid correlationId,
        CancellationToken cancellationToken
    ) => Task.FromResult<PrTrialWorkflow?>(null);
}

public sealed class HttpRelationshipTrialOwnerGateway : IRelationshipTrialOwnerGateway, IDisposable
{
    private const string PrRoute =
        "/api/v1/internal/relationships/{relationshipId}/evaluation-trial";
    private readonly IHttpClientFactory _httpClientFactory;
    private readonly WorkloadIdentityClient _identity;
    private readonly HttpClient _professionalRuntime;
    private readonly Microsoft.Extensions.Logging.ILogger? _logger;

    public bool IsConfigured => true;

    public HttpRelationshipTrialOwnerGateway(
        IHttpClientFactory httpClientFactory,
        WorkloadIdentityClient identity,
        Uri professionalRuntimeBaseAddress,
        Microsoft.Extensions.Logging.ILogger<HttpRelationshipTrialOwnerGateway>? logger = null
    )
    {
        _logger = logger;
        _httpClientFactory = httpClientFactory;
        _identity = identity;
        _professionalRuntime = identity.CreateClient(
            professionalRuntimeBaseAddress,
            "professional-runtime"
        );
    }

    public async Task<WbeTrialEntitlement?> StartWbeTrialAsync(
        Guid customerId,
        string professionalType,
        string professionalVersion,
        Guid relationshipId,
        Guid correlationId,
        CancellationToken cancellationToken,
        TrialIdentityContext? context = null
    )
    {
        try
        {
            var client = _httpClientFactory.CreateClient("WBE");
            using var response = await client.PostAsJsonAsync(
                "/trial/start",
                new
                {
                    customer_id = customerId,
                    agent_type = professionalType,
                    agent_version = professionalVersion,
                    phone_verified = true,
                    identity_subject_hash = context?.IdentitySubjectHash,
                    tenant_id = context?.TenantId,
                    relationship_id = context is null ? (Guid?)null : relationshipId,
                },
                cancellationToken
            );
            if (response.StatusCode == HttpStatusCode.Conflict)
            {
                using var statusResponse = await client.GetAsync(
                    $"/trial/status/{customerId}?agent_type={Uri.EscapeDataString(professionalType)}"
                        + $"&agent_version={Uri.EscapeDataString(professionalVersion)}",
                    cancellationToken
                );
                if (!statusResponse.IsSuccessStatusCode)
                    return null;
                using var statusDocument = await JsonDocument.ParseAsync(
                    await statusResponse.Content.ReadAsStreamAsync(cancellationToken),
                    cancellationToken: cancellationToken
                );
                var status = statusDocument.RootElement;
                if (
                    status.GetProperty("agent_type").GetString() != professionalType
                    || status.GetProperty("agent_version").GetString() != professionalVersion
                    || status.GetProperty("status").GetString() != "ACTIVE"
                )
                    return null;
                return ParseWbeEntitlement(status);
            }
            if (!response.IsSuccessStatusCode)
            {
                // The billing owner's answer is the cause of an unavailable Trial, so it is logged (status only, no body).
                _logger?.LogWarning(
                    "The billing owner refused the Trial start with status {StatusCode}.",
                    (int)response.StatusCode
                );
                return null;
            }
            using var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(cancellationToken),
                cancellationToken: cancellationToken
            );
            return ParseWbeEntitlement(document.RootElement);
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or TaskCanceledException
                        or JsonException
                        or InvalidOperationException
                        or FormatException
            )
        {
            _logger?.LogWarning(
                exception,
                "The billing owner could not be reached or answered unreadably for the Trial start."
            );
            return null;
        }
    }

    private static WbeTrialEntitlement ParseWbeEntitlement(JsonElement root) =>
        new(
            root.GetProperty("trial_id").GetGuid(),
            root.GetProperty("started_at").GetDateTimeOffset(),
            root.GetProperty("expires_at").GetDateTimeOffset()
        );

    public async Task<WbeTrialStatus?> GetWbeTrialStatusAsync(
        Guid customerId,
        Guid trialId,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var client = _httpClientFactory.CreateClient("WBE");
            using var response = await client.GetAsync(
                $"/trial/status/{customerId}?trial_id={trialId}",
                cancellationToken
            );
            if (!response.IsSuccessStatusCode)
                return null;
            using var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(cancellationToken),
                cancellationToken: cancellationToken
            );
            var root = document.RootElement;
            var returnedTrialId = root.GetProperty("trial_id").GetGuid();
            var status = root.GetProperty("status").GetString();
            return returnedTrialId == trialId && status is "ACTIVE" or "EXPIRED" or "CONVERTED"
                ? new WbeTrialStatus(returnedTrialId, status)
                : null;
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or TaskCanceledException
                        or JsonException
                        or InvalidOperationException
                        or FormatException
            )
        {
            return null;
        }
    }

    public async Task<PrTrialWorkflow?> StartPrTrialAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid agentInstanceId,
        Guid professionalAdmissionId,
        string professionalType,
        string professionalVersion,
        Guid trialId,
        DateTimeOffset startsAt,
        DateTimeOffset expiresAt,
        Guid correlationId,
        CancellationToken cancellationToken
    )
    {
        var route = PrRoute.Replace("{relationshipId}", relationshipId.ToString());
        var body = new SortedDictionary<string, object?>
        {
            ["agentInstanceId"] = agentInstanceId,
            ["credentialUseAllowed"] = false,
            ["expiresAt"] = expiresAt,
            ["externalActionsAllowed"] = false,
            ["inferenceTier"] = "LOCAL",
            ["paidProviderFallback"] = false,
            ["professionalAdmissionId"] = professionalAdmissionId,
            ["professionalType"] = professionalType,
            ["professionalVersion"] = professionalVersion,
            ["schemaVersion"] = "1.0",
            ["startsAt"] = startsAt,
            ["trialId"] = trialId,
        };
        var bodyJson = JsonSerializer.Serialize(body);
        var digest = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(bodyJson)));
        var context = new DelegatedRequestContext(
            ActorSubject: relationshipId.ToString(),
            EffectiveRole: "EVALUATOR",
            TenantId: tenantId.ToString(),
            RelationshipId: relationshipId.ToString(),
            Purpose: "startRelationshipTrial",
            SubjectReference: relationshipId.ToString(),
            CommandId: correlationId.ToString(),
            IdempotencyKey: null,
            ExpectedVersions: new Dictionary<string, string>(),
            CorrelationId: correlationId.ToString()
        );
        var envelope = _identity.Sign(
            context,
            _identity.GetAudience("professional-runtime"),
            HttpMethod.Post.Method,
            PrRoute,
            "startRelationshipTrial",
            1,
            digest,
            DateTimeOffset.UtcNow
        );
        using var request = new HttpRequestMessage(HttpMethod.Post, route)
        {
            Content = new StringContent(bodyJson, Encoding.UTF8, "application/json"),
        };
        request.Headers.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue(
            "Bearer",
            envelope
        );
        request.Headers.Add("X-Correlation-ID", correlationId.ToString());
        try
        {
            using var response = await _professionalRuntime.SendAsync(request, cancellationToken);
            if (!response.IsSuccessStatusCode)
                return null;
            using var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(cancellationToken),
                cancellationToken: cancellationToken
            );
            var root = document.RootElement;
            return new(
                root.GetProperty("trialId").GetGuid(),
                root.GetProperty("workflowState").GetString()!,
                root.GetProperty("expiresAt").GetDateTimeOffset()
            );
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or TaskCanceledException
                        or JsonException
                        or InvalidOperationException
                        or FormatException
            )
        {
            return null;
        }
    }

    public void Dispose() => _professionalRuntime.Dispose();
}

public sealed class RelationshipTrialService(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory,
    EmploymentRelationshipService relationships,
    IRelationshipTrialOwnerGateway owners
)
{
    public bool IsConfigured => owners.IsConfigured;

    public async Task<IReadOnlyDictionary<Guid, string>> GetAuthoritativeStatusesAsync(
        Guid tenantId,
        IReadOnlyCollection<Guid> relationshipIds,
        CancellationToken cancellationToken
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var bindings = await db
            .RelationshipTrialBindings.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId && relationshipIds.Contains(value.RelationshipId)
            )
            .ToArrayAsync(cancellationToken);
        var statuses = await Task.WhenAll(
            bindings.Select(async binding =>
            {
                if (binding.Status != "ACTIVE" || !binding.TrialId.HasValue)
                    return (binding.RelationshipId, binding.Status);
                var authoritative = await owners.GetWbeTrialStatusAsync(
                    tenantId,
                    binding.TrialId.Value,
                    cancellationToken
                );
                return (binding.RelationshipId, authoritative?.Status ?? "UNRESOLVED");
            })
        );
        return statuses.ToDictionary(value => value.RelationshipId, value => value.Item2);
    }

    // WC197-R005: the end date the billing owner recorded when the Trial started; nothing is derived from the clock.
    public async Task<IReadOnlyDictionary<Guid, DateTimeOffset>> GetTrialEndDatesAsync(
        Guid tenantId,
        IReadOnlyCollection<Guid> relationshipIds,
        CancellationToken cancellationToken
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var bindings = await db
            .RelationshipTrialBindings.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && relationshipIds.Contains(value.RelationshipId)
                && value.ExpiresAt != null
            )
            .Select(value => new { value.RelationshipId, ExpiresAt = value.ExpiresAt!.Value })
            .ToArrayAsync(cancellationToken);
        return bindings.ToDictionary(value => value.RelationshipId, value => value.ExpiresAt);
    }

    public async Task<RelationshipTrialResult> StartAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorParticipantId,
        Guid correlationId,
        CancellationToken cancellationToken,
        string? identitySubjectHash = null
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var relationship =
            await db.EmploymentRelationships.SingleOrDefaultAsync(
                item => item.TenantId == tenantId && item.RelationshipId == relationshipId,
                cancellationToken
            ) ?? throw new KeyNotFoundException("Relationship not found.");
        var binding = await db.RelationshipTrialBindings.SingleOrDefaultAsync(
            item => item.TenantId == tenantId && item.RelationshipId == relationshipId,
            cancellationToken
        );
        if (
            binding?.Status == "ACTIVE"
            && binding.TrialId.HasValue
            && binding.StartsAt.HasValue
            && binding.ExpiresAt.HasValue
        )
        {
            return new(
                binding.TrialId.Value,
                binding.StartsAt.Value,
                binding.ExpiresAt.Value,
                binding.Status
            );
        }
        if (relationship.State is not EmploymentRelationshipState.Interviewing)
        {
            throw new IllegalRelationshipTransitionException(
                relationship.State,
                EmploymentRelationshipState.TrialActive
            );
        }
        binding ??= new RelationshipTrialBinding
        {
            TenantId = tenantId,
            RelationshipId = relationshipId,
            CustomerId = relationship.InitiatingParticipantId,
            CorrelationId = correlationId,
        };
        if (db.Entry(binding).State == EntityState.Detached)
            db.RelationshipTrialBindings.Add(binding);
        await db.SaveChangesAsync(cancellationToken);

        var wbe =
            binding.TrialId.HasValue && binding.StartsAt.HasValue && binding.ExpiresAt.HasValue
                ? new WbeTrialEntitlement(
                    binding.TrialId.Value,
                    binding.StartsAt.Value,
                    binding.ExpiresAt.Value
                )
                : await owners.StartWbeTrialAsync(
                    tenantId,
                    relationship.ProfessionalType,
                    relationship.ProfessionalVersion
                        ?? throw new InvalidOperationException(
                            "Relationship has no admitted professional version."
                        ),
                    relationshipId,
                    binding.CorrelationId,
                    cancellationToken,
                    new TrialIdentityContext(tenantId, identitySubjectHash)
                );
        if (
            wbe is null
            || wbe.ExpiresAt <= wbe.StartsAt
            || wbe.ExpiresAt - wbe.StartsAt > TimeSpan.FromDays(90)
        )
        {
            binding.Status = "UNRESOLVED";
            binding.UnresolvedOwner = "WBE";
            binding.UpdatedAt = DateTimeOffset.UtcNow;
            await db.SaveChangesAsync(cancellationToken);
            throw new InvalidOperationException("WBE trial entitlement is unresolved or invalid.");
        }
        binding.TrialId = wbe.TrialId;
        binding.StartsAt = wbe.StartsAt;
        binding.ExpiresAt = wbe.ExpiresAt;
        await db.SaveChangesAsync(cancellationToken);

        var pr = await owners.StartPrTrialAsync(
            tenantId,
            relationshipId,
            relationship.AgentInstanceId,
            relationship.ProfessionalAdmissionId
                ?? throw new InvalidOperationException(
                    "Relationship has no admitted professional binding."
                ),
            relationship.ProfessionalType,
            relationship.ProfessionalVersion
                ?? throw new InvalidOperationException(
                    "Relationship has no admitted professional version."
                ),
            wbe.TrialId,
            wbe.StartsAt,
            wbe.ExpiresAt,
            binding.CorrelationId,
            cancellationToken
        );
        if (
            pr is null
            || pr.TrialId != wbe.TrialId
            || pr.ExpiresAt != wbe.ExpiresAt
            || pr.WorkflowState != "TRIAL_DEMONSTRATING"
        )
        {
            binding.Status = "UNRESOLVED";
            binding.UnresolvedOwner = "PR";
            binding.UpdatedAt = DateTimeOffset.UtcNow;
            await db.SaveChangesAsync(cancellationToken);
            throw new InvalidOperationException("PR trial workflow is unresolved or inconsistent.");
        }

        await relationships.TransitionAsync(
            tenantId,
            relationshipId,
            actorParticipantId,
            RelationshipParticipantRole.Evaluator,
            EmploymentRelationshipState.TrialActive,
            binding.CorrelationId,
            false,
            cancellationToken
        );
        binding.Status = "ACTIVE";
        binding.UnresolvedOwner = null;
        binding.UpdatedAt = DateTimeOffset.UtcNow;
        await db.SaveChangesAsync(cancellationToken);
        return new(wbe.TrialId, wbe.StartsAt, wbe.ExpiresAt, binding.Status);
    }

    public async Task<TrialAcquisitionCompletion> CompleteAcquisitionAsync(
        Guid tenantId,
        Guid customerId,
        Guid acquisitionIntentId,
        string professionalType,
        string professionalVersion,
        Guid professionalAdmissionId,
        Guid relationshipId,
        Guid agentInstanceId,
        Guid correlationId,
        RelationshipAcquisitionEvidence acquisitionEvidence,
        CancellationToken cancellationToken,
        string? identitySubjectHash = null
    )
    {
        // Billing files a Trial under the customer organisation, whose id is the tenant id.
        var wbe = await owners.StartWbeTrialAsync(
            tenantId,
            professionalType,
            professionalVersion,
            relationshipId,
            correlationId,
            cancellationToken,
            new TrialIdentityContext(tenantId, identitySubjectHash)
        );
        if (
            wbe is null
            || wbe.ExpiresAt <= wbe.StartsAt
            || wbe.ExpiresAt - wbe.StartsAt > TimeSpan.FromDays(90)
        )
            throw new InvalidOperationException("WBE trial entitlement is unresolved or invalid.");

        var pr = await owners.StartPrTrialAsync(
            tenantId,
            relationshipId,
            agentInstanceId,
            professionalAdmissionId,
            professionalType,
            professionalVersion,
            wbe.TrialId,
            wbe.StartsAt,
            wbe.ExpiresAt,
            correlationId,
            cancellationToken
        );
        if (
            pr is null
            || pr.TrialId != wbe.TrialId
            || pr.ExpiresAt != wbe.ExpiresAt
            || pr.WorkflowState != "TRIAL_DEMONSTRATING"
        )
            throw new InvalidOperationException("PR trial workflow is unresolved or inconsistent.");

        var admission = await relationships.AdmitPreparedFromAcquisitionAsync(
            tenantId,
            customerId,
            acquisitionIntentId,
            professionalType,
            professionalAdmissionId,
            professionalVersion,
            relationshipId,
            agentInstanceId,
            correlationId,
            acquisitionEvidence,
            cancellationToken
        );
        if (admission.Relationship.State == EmploymentRelationshipState.Discovered)
            await relationships.TransitionAsync(
                tenantId,
                relationshipId,
                customerId,
                RelationshipParticipantRole.Evaluator,
                EmploymentRelationshipState.Interviewing,
                correlationId,
                false,
                cancellationToken
            );
        if (
            admission.Relationship.State
            is EmploymentRelationshipState.Discovered
                or EmploymentRelationshipState.Interviewing
        )
            await relationships.TransitionAsync(
                tenantId,
                relationshipId,
                customerId,
                RelationshipParticipantRole.Evaluator,
                EmploymentRelationshipState.TrialActive,
                correlationId,
                false,
                cancellationToken
            );

        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var binding = await db.RelationshipTrialBindings.SingleOrDefaultAsync(
            item => item.TenantId == tenantId && item.RelationshipId == relationshipId,
            cancellationToken
        );
        binding ??= new RelationshipTrialBinding
        {
            TenantId = tenantId,
            RelationshipId = relationshipId,
            CustomerId = customerId,
            CorrelationId = correlationId,
        };
        binding.TrialId = wbe.TrialId;
        binding.StartsAt = wbe.StartsAt;
        binding.ExpiresAt = wbe.ExpiresAt;
        binding.Status = "ACTIVE";
        binding.UnresolvedOwner = null;
        binding.UpdatedAt = DateTimeOffset.UtcNow;
        if (db.Entry(binding).State == EntityState.Detached)
            db.RelationshipTrialBindings.Add(binding);
        await db.SaveChangesAsync(cancellationToken);
        return new(
            admission,
            new RelationshipTrialResult(wbe.TrialId, wbe.StartsAt, wbe.ExpiresAt, "ACTIVE")
        );
    }
}

// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C6-01, C6-02
// Constitutional basis: C-023, C-059, C-063, ADR-051

using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Workbench;

public sealed class WorkbenchOptions
{
    public const string SectionName = "Workbench";

    public bool Enabled { get; set; }
    public string HandoffBaseUrl { get; set; } = string.Empty;
    public int HandoffTtlSeconds { get; set; } = 900;
}

/// <summary>Identifies the admitted agent whose experience manifest a relationship is bound to.</summary>
public sealed record AdmittedManifestRequest(
    string AgentType,
    string AgentVersion,
    string ManifestVersion,
    string ActorSubject,
    string EffectiveRole,
    Guid TenantId,
    Guid RelationshipId,
    string CorrelationId
);

public interface IAdmittedExperienceManifestSource
{
    /// <summary>Returns the admitted manifest document, or null when the domain owner cannot supply it.</summary>
    Task<JsonDocument?> GetAsync(AdmittedManifestRequest request, CancellationToken ct);

    /// <summary>
    /// Same read, but says why there is no document: the owner does not hold this manifest version, or could not
    /// be reached or authorized (ADR-059 B.3). Callers go through <see cref="AdmittedManifestSourceExtensions.ReadOutcomeAsync"/>.
    /// </summary>
    Task<AdmittedManifestResult> ReadAsync(AdmittedManifestRequest request, CancellationToken ct);
}

/// <summary>Why a manifest read produced no document. The values are the reason codes a caller reports.</summary>
public static class AdmittedManifestReasons
{
    public const string Unavailable = "MANIFEST_UNAVAILABLE";
    public const string VersionUnsupported = "MANIFEST_VERSION_UNSUPPORTED";
}

/// <summary>A document, or the reason there is none. The document is shared and cached, so a caller never disposes it.</summary>
public sealed record AdmittedManifestResult(JsonDocument? Document, string? Reason)
{
    public static AdmittedManifestResult Found(JsonDocument document) => new(document, null);

    public static AdmittedManifestResult Unavailable { get; } =
        new(null, AdmittedManifestReasons.Unavailable);

    public static AdmittedManifestResult VersionUnsupported { get; } =
        new(null, AdmittedManifestReasons.VersionUnsupported);
}

public static class AdmittedManifestSourceExtensions
{
    /// <summary>
    /// Reads with a reason. A source that cannot say why (no answer from <c>ReadAsync</c>) is read through
    /// <c>GetAsync</c> and a missing document is reported as unavailable.
    /// </summary>
    public static async Task<AdmittedManifestResult> ReadOutcomeAsync(
        this IAdmittedExperienceManifestSource source,
        AdmittedManifestRequest request,
        CancellationToken ct
    )
    {
        var result = await source.ReadAsync(request, ct);
        if (result is not null)
            return result;
        var document = await source.GetAsync(request, ct);
        return document is null
            ? AdmittedManifestResult.Unavailable
            : AdmittedManifestResult.Found(document);
    }
}

public sealed class UnconfiguredAdmittedExperienceManifestSource : IAdmittedExperienceManifestSource
{
    public Task<JsonDocument?> GetAsync(AdmittedManifestRequest request, CancellationToken ct) =>
        Task.FromResult<JsonDocument?>(null);

    public Task<AdmittedManifestResult> ReadAsync(
        AdmittedManifestRequest request,
        CancellationToken ct
    ) => Task.FromResult(AdmittedManifestResult.Unavailable);
}

/// <summary>
/// Reads the admitted manifest from the domain adapter that owns it, through the workload identity channel.
/// A manifest version is immutable once admitted, so one successful read is cached for the process lifetime;
/// a failure is never cached.
/// </summary>
public sealed class DomainAdapterExperienceManifestSource
    : IAdmittedExperienceManifestSource,
        IDisposable
{
    private const string Route = "/internal/v1/employment-interface/manifest";
    private const string Operation = "getEmploymentInterfaceManifest";
    private const string UnsupportedCode = "DOMAIN_EMPLOYMENT_VERSION_UNSUPPORTED";
    private const int MaximumProblemBytes = 8192;
    private const string EmptyDigest =
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
    private static readonly TimeSpan GapLogInterval = TimeSpan.FromHours(1);

    private readonly WorkloadIdentityClient _identity;
    private readonly ILogger? _logger;
    private readonly TimeProvider _clock;
    private readonly HttpClient _client;
    private readonly ConcurrentDictionary<(string, string, string), JsonDocument> _cache = new();
    private readonly ConcurrentDictionary<(string, string, string), DateTimeOffset> _gapLoggedAt =
        new();

    public DomainAdapterExperienceManifestSource(
        WorkloadIdentityClient identity,
        Uri endpoint,
        ILogger<DomainAdapterExperienceManifestSource>? logger = null,
        TimeProvider? clock = null
    )
        : this(
            identity,
            identity.CreateClient(endpoint, WorkloadTargets.DomainAdapter),
            logger,
            clock
        ) { }

    internal DomainAdapterExperienceManifestSource(
        WorkloadIdentityClient identity,
        HttpClient client,
        ILogger? logger,
        TimeProvider? clock
    )
    {
        _identity = identity;
        _client = client;
        _logger = logger;
        _clock = clock ?? TimeProvider.System;
    }

    public async Task<JsonDocument?> GetAsync(
        AdmittedManifestRequest request,
        CancellationToken ct
    ) => (await ReadAsync(request, ct)).Document;

    public async Task<AdmittedManifestResult> ReadAsync(
        AdmittedManifestRequest request,
        CancellationToken ct
    )
    {
        var key = (request.AgentType, request.AgentVersion, request.ManifestVersion);
        if (_cache.TryGetValue(key, out var cached))
            return AdmittedManifestResult.Found(cached);
        // The adapter requires a UUID correlation id; a caller's trace id is not one, and only a success is cached.
        var correlationId = Guid.TryParse(request.CorrelationId, out var parsedCorrelation)
            ? parsedCorrelation.ToString("D")
            : Guid.NewGuid().ToString("D");
        var context = new DelegatedRequestContext(
            request.ActorSubject,
            request.EffectiveRole,
            request.TenantId.ToString("D"),
            request.RelationshipId.ToString("D"),
            Operation,
            request.RelationshipId.ToString("D"),
            Guid.NewGuid().ToString("D"),
            null,
            new Dictionary<string, string> { ["manifest"] = request.ManifestVersion },
            correlationId
        );
        var envelope = _identity.Sign(
            context,
            _identity.GetAudience(WorkloadTargets.DomainAdapter),
            HttpMethod.Get.Method,
            Route,
            Operation,
            1,
            EmptyDigest,
            DateTimeOffset.UtcNow
        );
        var query =
            $"?agentType={Uri.EscapeDataString(request.AgentType)}"
            + $"&agentVersion={Uri.EscapeDataString(request.AgentVersion)}"
            + $"&manifestVersion={Uri.EscapeDataString(request.ManifestVersion)}";
        using var message = new HttpRequestMessage(HttpMethod.Get, Route + query);
        message.Headers.Authorization = new AuthenticationHeaderValue("Bearer", envelope);
        message.Headers.Add("X-Correlation-ID", correlationId);
        try
        {
            using var response = await _client.SendAsync(message, ct);
            if (response.StatusCode == HttpStatusCode.Conflict)
            {
                if (!await IsUnsupportedVersionAsync(response, ct))
                    return AdmittedManifestResult.Unavailable;
                LogVersionGap(key);
                return AdmittedManifestResult.VersionUnsupported;
            }
            if (response.StatusCode == HttpStatusCode.UnprocessableEntity)
                _logger?.LogWarning(
                    "manifest_request_invalid status=422 dependency=IAdmittedExperienceManifestSource; the adapter rejected the request shape, no content logged"
                );
            if (response.StatusCode != HttpStatusCode.OK)
                return AdmittedManifestResult.Unavailable;
            var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(ct),
                cancellationToken: ct
            );
            _cache[key] = document;
            return AdmittedManifestResult.Found(document);
        }
        catch (Exception exception)
            when (exception is HttpRequestException or TaskCanceledException or JsonException)
        {
            return AdmittedManifestResult.Unavailable;
        }
    }

    private static async Task<bool> IsUnsupportedVersionAsync(
        HttpResponseMessage response,
        CancellationToken ct
    )
    {
        try
        {
            await using var body = await response.Content.ReadAsStreamAsync(ct);
            var buffer = new byte[MaximumProblemBytes];
            var length = await body.ReadAtLeastAsync(buffer, buffer.Length, false, ct);
            using var problem = JsonDocument.Parse(buffer.AsMemory(0, length));
            return problem.RootElement.ValueKind == JsonValueKind.Object
                && problem.RootElement.TryGetProperty("code", out var code)
                && code.ValueKind == JsonValueKind.String
                && code.GetString() == UnsupportedCode;
        }
        catch (JsonException)
        {
            return false;
        }
    }

    // A deployment defect, not a customer fault: one line per version per hour, never the document or a customer id.
    private void LogVersionGap((string AgentType, string AgentVersion, string ManifestVersion) key)
    {
        var now = _clock.GetUtcNow();
        var log = false;
        _gapLoggedAt.AddOrUpdate(
            key,
            _ =>
            {
                log = true;
                return now;
            },
            (_, last) =>
            {
                if (now - last < GapLogInterval)
                    return last;
                log = true;
                return now;
            }
        );
        if (log)
            _logger?.LogWarning(
                "configuration_gap dependency=IAdmittedExperienceManifestSource state=manifest_version_unsupported agentType={AgentType} agentVersion={AgentVersion} manifestVersion={ManifestVersion}; the adapter does not hold this manifest version, so no workspace content is created until the binding and the adapter agree",
                key.AgentType,
                key.AgentVersion,
                key.ManifestVersion
            );
    }

    public void Dispose()
    {
        _client.Dispose();
        foreach (var document in _cache.Values)
            document.Dispose();
        _cache.Clear();
    }
}

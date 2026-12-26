// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4 and §8 (customer context records, scope, provenance)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R029, WC213-R030, WC213-R032, WC213-R034
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22

using System.Text.Json;
using Microsoft.Extensions.Logging;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>The four provenance words of pack B section 4.1. A skill may only propose SAID or INFERRED; the platform writes OBSERVED; OWNER is the owner's own confirmation.</summary>
public static class ContextProvenance
{
    public const string Said = "SAID";
    public const string Observed = "OBSERVED";
    public const string Inferred = "INFERRED";
    public const string Owner = "OWNER";
}

public static class ContextKinds
{
    public const string Facts = "facts";
    public const string Profile = "profile";
    public const string Goals = "goals";
    public const string Connections = "connections";
    public const string ApprovedOffers = "approved_offers";
    public const string Brand = "brand";

    // WC-225 V1: served from the owner's approved PLAN_NODE items; no writer and no stored fact.
    public const string Workstreams = "workstreams";

    public static readonly IReadOnlyList<string> All =
    [
        Facts,
        Profile,
        Goals,
        Connections,
        ApprovedOffers,
        Brand,
        Workstreams,
    ];
}

/// <summary>Who is writing a context fact. An agent is not a writer: its way in is a proposal, which the owner decides.</summary>
public enum ContextWriter
{
    Platform,
    OwnerChat,
    Agent,
}

/// <summary>One stored fact. A Said and an Observed fact of one key are two records; neither replaces the other.</summary>
public sealed record ContextFact(
    string Key,
    string Provenance,
    JsonElement Value,
    string EvidenceRef,
    DateTimeOffset ObservedAt,
    bool GoogleDerived = false,
    int? RetentionDays = null,
    DateTimeOffset? ExpiresAt = null,
    string? SourceRef = null
)
{
    public string Source => SourceRef ?? EvidenceRef;
}

public sealed record ContextRetention(int? Days, string Reason);

public sealed record ContextEntry(
    string Id,
    string Kind,
    string Title,
    JsonElement Value,
    string Provenance,
    string? SourceRef,
    double? Confidence,
    string State,
    DateTimeOffset? ObservedAt,
    ContextRetention Retention,
    // WC228 S3: the link between a goal, its workstream and its skill, read from the owner's own Agent Operation records. Absent when no record links them.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] string? GoalRef = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? WorkstreamRef = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? Skill = null
);

/// <summary>Per kind, the entries of one relationship. Withheld counts entries left out because they looked like a credential.</summary>
public sealed record ContextReadResult(
    IReadOnlyDictionary<string, IReadOnlyList<ContextEntry>> Kinds,
    int Withheld
);

/// <summary>The relationship a signed call is for. A read or write for any other relationship is denied.</summary>
public readonly record struct ContextScope(Guid TenantId, Guid RelationshipId);

public sealed class MemoryScopeDeniedException() : Exception("scope_denied");

public sealed class ContextRequestException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

/// <summary>Where a denied cross-relationship request is recorded. It carries identifiers only, never customer content.</summary>
public interface IScopeDenialLog
{
    void Denied(
        string surface,
        Guid tenantId,
        Guid tokenRelationshipId,
        Guid requestedRelationshipId
    );
}

public sealed class LoggerScopeDenialLog(ILogger<LoggerScopeDenialLog> logger) : IScopeDenialLog
{
    public void Denied(
        string surface,
        Guid tenantId,
        Guid tokenRelationshipId,
        Guid requestedRelationshipId
    ) =>
        logger.LogWarning(
            "scope_denied on {Surface}: tenant {Tenant}, token relationship {Token}, requested relationship {Requested}",
            surface,
            tenantId,
            tokenRelationshipId,
            requestedRelationshipId
        );
}

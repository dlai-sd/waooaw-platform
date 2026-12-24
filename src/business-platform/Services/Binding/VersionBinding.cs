// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-24
// Constitutional basis: C-059 (Implementation Traceability)
using System.Text.Json.Serialization;

namespace Waooaw.BusinessPlatform.Services.Binding;

public sealed record PromptLayerPin(
    [property: JsonPropertyName("name")] string Name,
    [property: JsonPropertyName("version")] string Version,
    [property: JsonPropertyName("digest")] string? Digest
);

public sealed record DomainBlockPin(
    [property: JsonPropertyName("blockId")] string BlockId,
    [property: JsonPropertyName("version")] string Version,
    [property: JsonPropertyName("digest")] string? Digest
);

public sealed record ModelProfilePin(
    [property: JsonPropertyName("id")] string Id,
    [property: JsonPropertyName("digest")] string? Digest
);

/// <summary>
/// <c>waooaw.version-binding/v1</c>: what one relationship is pinned to. The admission elements come from the admission row; the
/// rest from the pins table. An element with no source is null, never invented; <see cref="IsFull"/> is true only when none is.
/// </summary>
public sealed record VersionBindingV1(
    [property: JsonPropertyName("professionalTypeId")] string ProfessionalTypeId,
    [property: JsonPropertyName("professionalVersion")] string ProfessionalVersion,
    [property: JsonPropertyName("admissionContentDigest")] string? AdmissionContentDigest,
    [property: JsonPropertyName("artifactDigest")] string? ArtifactDigest,
    [property: JsonPropertyName("policyVersion")] string? PolicyVersion,
    [property: JsonPropertyName("promptLayerPins")] IReadOnlyList<PromptLayerPin>? PromptLayerPins,
    [property: JsonPropertyName("domainBlockPins")] IReadOnlyList<DomainBlockPin>? DomainBlockPins,
    [property: JsonPropertyName("contextSchemaVersion")] string? ContextSchemaVersion,
    [property: JsonPropertyName("toolRegistryDigest")] string? ToolRegistryDigest,
    [property: JsonPropertyName("modelProfile")] ModelProfilePin? ModelProfile,
    [property: JsonPropertyName("costPolicyVersion")] string? CostPolicyVersion,
    [property: JsonPropertyName("pinnedAt")] DateTimeOffset PinnedAt,
    [property: JsonPropertyName("source")] string Source,
    [property: JsonPropertyName("missing")]
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
        IReadOnlyList<string>? Missing = null
)
{
    public const string Schema = "waooaw.version-binding/v1";

    /// <summary>The one completeness decision: true only when every element is non-null and non-empty.</summary>
    public bool IsFull() => MissingElements().Count == 0;

    /// <summary>The wire names of the elements that are null or empty, so a qualification can see exactly why FULL was not reached.</summary>
    public IReadOnlyList<string> MissingElements()
    {
        var missing = new List<string>();
        if (string.IsNullOrEmpty(AdmissionContentDigest))
            missing.Add("admissionContentDigest");
        if (string.IsNullOrEmpty(ArtifactDigest))
            missing.Add("artifactDigest");
        if (string.IsNullOrEmpty(PolicyVersion))
            missing.Add("policyVersion");
        if (PromptLayerPins is not { Count: > 0 })
            missing.Add("promptLayerPins");
        if (DomainBlockPins is not { Count: > 0 })
            missing.Add("domainBlockPins");
        if (string.IsNullOrEmpty(ContextSchemaVersion))
            missing.Add("contextSchemaVersion");
        if (string.IsNullOrEmpty(ToolRegistryDigest))
            missing.Add("toolRegistryDigest");
        if (ModelProfile is null || string.IsNullOrEmpty(ModelProfile.Id))
            missing.Add("modelProfile");
        if (string.IsNullOrEmpty(CostPolicyVersion))
            missing.Add("costPolicyVersion");
        return missing;
    }
}

public interface IEmploymentPinReader
{
    /// <summary>The relationship's binding, or null when it has no pins (the binding is then ADMISSION_ONLY).</summary>
    Task<VersionBindingV1?> ReadAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

/// <summary>One element to pin: the ref names it (<c>name@version</c>, an id or a version) and the digest proves it, when there is one.</summary>
public sealed record PinInput(string Element, string Ref, string? Digest);

public static class PinElements
{
    public const string PromptLayer = "PROMPT_LAYER";
    public const string DomainBlock = "DOMAIN_BLOCK";
    public const string ContextSchema = "CONTEXT_SCHEMA";
    public const string ToolRegistry = "TOOL_REGISTRY";
    public const string ModelProfile = "MODEL_PROFILE";
    public const string CostPolicy = "COST_POLICY";
}

public static class PinSources
{
    public const string Hire = "HIRE";
    public const string Upgrade = "UPGRADE";
    public const string Rollback = "ROLLBACK";
}

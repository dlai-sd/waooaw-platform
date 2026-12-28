// Implements: architecture/reference/product/ae01-solution-contract.md §Canonical API and Compatibility
// Constitutional basis: C-009, C-048, C-059, C-063

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.Extensions.Options;

namespace Waooaw.BusinessPlatform.Services;

/// <param name="ExperienceNotDeclared">
/// Set when the offer is closed only because the agent version has no experience declaration (WC180-R012); the
/// acquisition refuses it with its own plain reason. It is not part of the public contract.
/// </param>
public sealed record ProfessionalEligibility(
    bool Eligible,
    string Explanation,
    [property: JsonIgnore] bool ExperienceNotDeclared = false
);

public sealed record ProfessionalSkillDisclosure(
    string SkillId,
    string DisplayName,
    bool ApplicableInTrial,
    string? ActivationCondition
);

/// <summary>A capability the professional's declaration says it offers or plans, and the executor that must be present for it to exist. Without that executor it is disclosed before hire as not available yet.</summary>
public sealed record DeclaredCapabilityAvailability(
    string Capability,
    string Label,
    string Executor,
    string? WhatExistsToday
);

public sealed record ProfessionalTrialDisclosure(
    bool Available,
    int DurationDays,
    bool PaidApiCallsAllowed,
    bool ExternalActionsAllowed
);

public sealed record ProfessionalDisclosure(
    string ProfessionalType,
    string ProjectionVersion,
    string CustomerRouteSlug,
    string DisplayName,
    IReadOnlyList<string> Suitability,
    IReadOnlyList<ProfessionalSkillDisclosure> Skills,
    IReadOnlyList<string> Limitations,
    IReadOnlyList<string> AuthorityNeeds,
    IReadOnlyList<string> CustomerRights,
    ProfessionalTrialDisclosure Trial,
    string EvidencePosture,
    ProfessionalEligibility Eligibility
)
{
    public string DisclosureRevision => ProjectionVersion;
    public string TermsVersion => "2026-07-18";
}

public sealed record ProfessionalDiscoveryResult(
    string ProfessionalType,
    string ProjectionVersion,
    string DisplayName,
    IReadOnlyList<string> Suitability,
    ProfessionalEligibility Eligibility
);

public interface IProfessionalCatalog
{
    IReadOnlyList<ProfessionalDiscoveryResult> Discover(string outcome);

    ProfessionalDisclosure? GetDisclosure(string professionalType);

    IReadOnlyList<ProfessionalDisclosure> Browse(string? professionalType, string? query) => [];
}

public sealed class ProfessionalCatalog : IProfessionalCatalog
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
    };

    public const string NotOpenYetExplanation = "This professional is not open yet.";

    private readonly IReadOnlyList<ProfessionalCatalogManifest> _manifests;
    private readonly IOptions<EmploymentWorkspaceOptions>? _workspace;
    private readonly IReadOnlySet<string> _availableExecutors;

    /// <param name="workspace">
    /// The deployment's admitted-manifest bindings. When supplied, an agent version without a binding has no experience
    /// declaration to assure and is not offered (WC180-R012); when omitted, no binding rule applies.
    /// </param>
    public ProfessionalCatalog(
        IHostEnvironment environment,
        IOptions<EmploymentWorkspaceOptions>? workspace = null,
        Microsoft.Extensions.Configuration.IConfiguration? configuration = null
    )
    {
        _workspace = workspace;
        // The executors that actually exist in this deployment, by key (Capabilities:AvailableExecutors, comma separated). None named means none exists: a declared capability is then not
        // disclosed as available.
        _availableExecutors = (configuration?["Capabilities:AvailableExecutors"] ?? string.Empty)
            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .ToHashSet(StringComparer.OrdinalIgnoreCase);
        var roots = new List<string> { environment.ContentRootPath };
        if (File.Exists(Path.Combine(environment.ContentRootPath, "business-platform.csproj")))
        {
            roots.Add(AppContext.BaseDirectory);
        }

        _manifests = roots
            .Distinct(StringComparer.Ordinal)
            .Select(root => Path.Combine(root, "Catalog", "Professionals"))
            .Where(Directory.Exists)
            .SelectMany(directory =>
                Directory.EnumerateFiles(directory, "*.json", SearchOption.TopDirectoryOnly)
            )
            .OrderBy(path => path, StringComparer.Ordinal)
            .DistinctBy(Path.GetFileName, StringComparer.Ordinal)
            .Select(LoadManifest)
            .ToList();
    }

    public IReadOnlyList<ProfessionalDiscoveryResult> Discover(string outcome)
    {
        var normalizedOutcome = Normalize(outcome);
        if (normalizedOutcome.Length < 3)
        {
            return [];
        }

        return _manifests
            .Where(manifest => manifest.Active)
            .Where(manifest =>
                !manifest.ProhibitedOutcomeTerms.Any(term => ContainsTerm(normalizedOutcome, term))
            )
            .Where(manifest =>
                manifest.SupportedOutcomeTerms.Any(term => ContainsTerm(normalizedOutcome, term))
            )
            .Select(manifest => new ProfessionalDiscoveryResult(
                manifest.ProfessionalType,
                manifest.ProjectionVersion,
                manifest.DisplayName,
                manifest.Suitability,
                EligibilityFor(manifest)
            ))
            .ToList();
    }

    public ProfessionalDisclosure? GetDisclosure(string professionalType)
    {
        var manifest = _manifests.FirstOrDefault(candidate =>
            candidate.Active
            && string.Equals(
                candidate.ProfessionalType,
                professionalType,
                StringComparison.OrdinalIgnoreCase
            )
        );

        return manifest is null
            ? null
            : new ProfessionalDisclosure(
                manifest.ProfessionalType,
                manifest.ProjectionVersion,
                manifest.CustomerRouteSlug,
                manifest.DisplayName,
                manifest.Suitability,
                manifest.Skills,
                [.. manifest.Limitations, .. UnavailableCapabilityLines(manifest)],
                manifest.AuthorityNeeds,
                manifest.CustomerRights,
                manifest.Trial,
                manifest.EvidencePosture,
                EligibilityFor(manifest)
            );
    }

    /// <summary>One plain line, before hire, for each declared capability whose executor does not exist here. Nothing is said about a price or a date, and nothing is sold by it.</summary>
    private IEnumerable<string> UnavailableCapabilityLines(ProfessionalCatalogManifest manifest) =>
        (manifest.CapabilityAvailability ?? [])
            .Where(item => !_availableExecutors.Contains(item.Executor))
            .Select(item =>
                item.WhatExistsToday is { Length: > 0 } today
                    ? $"{item.Label} is not available yet. What exists today: {today}"
                    : $"{item.Label} is not available yet."
            );

    private ProfessionalEligibility EligibilityFor(ProfessionalCatalogManifest manifest) =>
        _workspace is not null
        && _workspace.Value.ResolveBinding(manifest.ProfessionalType, manifest.ProjectionVersion)
            is null
            ? new ProfessionalEligibility(false, NotOpenYetExplanation, true)
            : new ProfessionalEligibility(true, manifest.EligibilityExplanation);

    public IReadOnlyList<ProfessionalDisclosure> Browse(string? professionalType, string? query)
    {
        var normalizedType = professionalType?.Trim();
        var normalizedQuery = query?.Trim();
        return _manifests
            .Where(manifest => manifest.Active)
            .Where(manifest =>
                string.IsNullOrEmpty(normalizedType)
                || string.Equals(
                    manifest.ProfessionalType,
                    normalizedType,
                    StringComparison.OrdinalIgnoreCase
                )
            )
            .Where(manifest =>
                string.IsNullOrEmpty(normalizedQuery)
                || ContainsTerm(Normalize(manifest.DisplayName), normalizedQuery)
                || ContainsTerm(Normalize(manifest.ProfessionalType), normalizedQuery)
                || manifest.Suitability.Any(value =>
                    ContainsTerm(Normalize(value), normalizedQuery)
                )
            )
            .OrderBy(manifest => manifest.DisplayName, StringComparer.Ordinal)
            .Select(manifest => GetDisclosure(manifest.ProfessionalType)!)
            .ToArray();
    }

    private static ProfessionalCatalogManifest LoadManifest(string path)
    {
        using var stream = File.OpenRead(path);
        return JsonSerializer.Deserialize<ProfessionalCatalogManifest>(stream, JsonOptions)
            ?? throw new InvalidDataException(
                $"Professional catalog manifest is empty: {Path.GetFileName(path)}"
            );
    }

    private static string Normalize(string value) => value.Trim().ToLowerInvariant();

    private static bool ContainsTerm(string normalizedOutcome, string term) =>
        normalizedOutcome.Contains(Normalize(term), StringComparison.Ordinal);

    private sealed record ProfessionalCatalogManifest(
        string ProfessionalType,
        string ProjectionVersion,
        string CustomerRouteSlug,
        string DisplayName,
        bool Active,
        IReadOnlyList<string> SupportedOutcomeTerms,
        IReadOnlyList<string> ProhibitedOutcomeTerms,
        IReadOnlyList<string> Suitability,
        string EligibilityExplanation,
        IReadOnlyList<ProfessionalSkillDisclosure> Skills,
        IReadOnlyList<string> Limitations,
        IReadOnlyList<string> AuthorityNeeds,
        IReadOnlyList<string> CustomerRights,
        ProfessionalTrialDisclosure Trial,
        string EvidencePosture,
        IReadOnlyList<DeclaredCapabilityAvailability>? CapabilityAvailability = null
    );
}

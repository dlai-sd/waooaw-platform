// Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.6 (CS-10: requirement refs are read from the declared requirement set)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// One professional's own induction requirement set, copied beside the service from its declaration. The platform asks it for the
/// reference of a requirement by the requirement's declared label, so no requirement id is written in platform code.
/// </summary>
public sealed class DeclaredRequirementSet
{
    private static readonly Lazy<DeclaredRequirementSet> Admitted = new(() =>
        DeclaredProfessionals.Packaged.RequirementsForAdmitted()
    );

    private readonly IReadOnlyDictionary<string, string> refsByLabel;

    private DeclaredRequirementSet(
        string professionalType,
        IReadOnlyDictionary<string, string> refs
    )
    {
        ProfessionalType = professionalType;
        refsByLabel = refs;
    }

    public string ProfessionalType { get; }

    /// <summary>The requirement set this professional type declared; a type that declared none is refused.</summary>
    public static DeclaredRequirementSet For(string professionalType) =>
        DeclaredProfessionals.Packaged.RequirementsFor(professionalType);

    /// <summary>The declared reference, for the one professional type the platform admits, of the requirement with this label.</summary>
    public static string RefFor(string label) => Admitted.Value.RefOf(label);

    /// <summary>The declared reference of the requirement with this label (case-insensitive).</summary>
    public string RefOf(string label) =>
        refsByLabel.TryGetValue(label, out var reference)
            ? reference
            : throw new UndeclaredProfessionalException(
                $"The requirement set of '{ProfessionalType}' has no requirement labelled '{label}'."
            );

    internal static DeclaredRequirementSet Parse(string professionalType, byte[] json)
    {
        using var document = JsonDocument.Parse(json);
        var refs = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var item in document.RootElement.GetProperty("requirements").EnumerateArray())
            refs[item.GetProperty("label").GetString()!] = item.GetProperty("requirementRef")
                .GetString()!;
        return new DeclaredRequirementSet(professionalType, refs);
    }
}

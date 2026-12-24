// Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.6 (CS-10: requirement refs are read from the declared requirement set)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// The admitted professional's own induction requirement set, copied beside the service from the declaration. The platform asks it for the
/// reference of a requirement by the requirement's declared label, so no requirement id is written in platform code.
/// </summary>
public static class DeclaredRequirementSet
{
    public const string RelativePath = "Declared/induction-requirements.v1.json";

    private static readonly Lazy<IReadOnlyDictionary<string, string>> RefsByLabel = new(Load);

    /// <summary>The declared reference of the requirement with this label (case-insensitive).</summary>
    public static string RefFor(string label) =>
        RefsByLabel.Value.TryGetValue(label, out var reference)
            ? reference
            : throw new InvalidOperationException(
                $"The declared requirement set has no requirement labelled '{label}'."
            );

    private static IReadOnlyDictionary<string, string> Load()
    {
        var path = Path.Combine(AppContext.BaseDirectory, RelativePath);
        using var document = JsonDocument.Parse(File.ReadAllBytes(path));
        var refs = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var item in document.RootElement.GetProperty("requirements").EnumerateArray())
            refs[item.GetProperty("label").GetString()!] = item.GetProperty("requirementRef")
                .GetString()!;
        return refs;
    }
}

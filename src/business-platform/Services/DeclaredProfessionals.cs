// Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.6 (CS-10, 759-R01: declared data resolved per professional type)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>A professional type has no declared data of the kind the caller needs. Nothing is defaulted to another professional.</summary>
public sealed class UndeclaredProfessionalException(string message)
    : InvalidOperationException(message);

/// <summary>The name and picture of one professional, read from the identity it declared beside its contract.</summary>
public sealed record DeclaredExpertIdentity(string FamilyName, string? AvatarPath);

/// <summary>
/// What each admitted professional declared beside its contract, found by the professional type its planner declaration names. A
/// declared folder holds the planner declaration (which carries the type), and optionally an induction requirement set and an
/// expert identity. Packaging copies every such folder under <c>Declared/</c>; no professional is named here.
/// </summary>
public sealed class DeclaredProfessionals
{
    public const string FolderName = "Declared";
    public const string DeclarationFile = "planner-declaration.v1.json";
    public const string RequirementsFile = "induction-requirements.v1.json";
    public const string IdentityFile = "expert-identity.v1.json";
    public const string SkillBlocksFile = "skill-blocks.v1.json";

    private readonly string root;
    private readonly Lazy<IReadOnlyDictionary<string, string>> folders;

    public DeclaredProfessionals(string root)
    {
        this.root = root;
        folders = new(Scan);
    }

    /// <summary>The declared data packaged beside the service.</summary>
    public static DeclaredProfessionals Packaged { get; } =
        new(Path.Join(AppContext.BaseDirectory, FolderName));

    /// <summary>The professional types that declared data.</summary>
    public IReadOnlyCollection<string> Types => [.. folders.Value.Keys];

    /// <summary>The requirement set this professional declared, or a refusal when it declared none.</summary>
    public DeclaredRequirementSet RequirementsFor(string professionalType) =>
        DeclaredRequirementSet.Parse(
            professionalType,
            File.ReadAllBytes(
                FileOf(professionalType, RequirementsFile, "an induction requirement set")
            )
        );

    /// <summary>The expert identity this professional declared, or a refusal when it declared none.</summary>
    public DeclaredExpertIdentity IdentityFor(string professionalType)
    {
        using var document = JsonDocument.Parse(
            File.ReadAllBytes(FileOf(professionalType, IdentityFile, "an expert identity"))
        );
        var family = document.RootElement.TryGetProperty("familyName", out var name)
            ? name.GetString()
            : null;
        if (string.IsNullOrWhiteSpace(family))
            throw new UndeclaredProfessionalException(
                $"The expert identity declared for '{professionalType}' has no family name."
            );
        var avatar = document.RootElement.TryGetProperty("avatarPath", out var path)
            ? path.GetString()
            : null;
        return new DeclaredExpertIdentity(family, avatar);
    }

    /// <summary>
    /// The payload schema digests the one admitted professional declares for each proposal kind, from the skill manifest it shipped (a kind can have several payload types).
    /// Empty when it shipped none: nothing is then declared and nothing is checked against it.
    /// </summary>
    public IReadOnlyDictionary<string, IReadOnlySet<string>> ProposalSchemaDigestsForAdmitted()
    {
        var type = AdmittedType(AdmittedTypes(AppContext.BaseDirectory));
        var file = folders.Value.TryGetValue(type, out var folder)
            ? Path.Join(folder, SkillBlocksFile)
            : null;
        var result = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
        if (file is null || !File.Exists(file))
            return new Dictionary<string, IReadOnlySet<string>>();
        using var document = JsonDocument.Parse(File.ReadAllBytes(file));
        if (!document.RootElement.TryGetProperty("skills", out var skills))
            return new Dictionary<string, IReadOnlySet<string>>();
        foreach (var skill in skills.EnumerateArray())
        {
            if (!skill.TryGetProperty("proposalTypes", out var types))
                continue;
            foreach (var entry in types.EnumerateArray())
            {
                var kind = entry.TryGetProperty("kind", out var k) ? k.GetString() : null;
                var digest = entry.TryGetProperty("schemaDigest", out var d) ? d.GetString() : null;
                if (kind is null || digest is null)
                    continue;
                if (!result.TryGetValue(kind, out var set))
                    result[kind] = set = new HashSet<string>(StringComparer.Ordinal);
                set.Add(digest);
            }
        }
        return result.ToDictionary(pair => pair.Key, pair => (IReadOnlySet<string>)pair.Value);
    }

    /// <summary>The requirement set of the one professional type the platform admits; refused when none or several are admitted.</summary>
    public DeclaredRequirementSet RequirementsForAdmitted() =>
        RequirementsFor(AdmittedType(AdmittedTypes(AppContext.BaseDirectory)));

    /// <summary>The expert identity of the one professional type the platform admits; refused when none or several are admitted.</summary>
    public DeclaredExpertIdentity IdentityForAdmitted() =>
        IdentityFor(AdmittedType(AdmittedTypes(AppContext.BaseDirectory)));

    /// <summary>The professional types the platform admits, read from the admitted-manifest configuration rather than named in code.</summary>
    public static string[] AdmittedTypes(string directory)
    {
        var path = Path.Join(directory, "appsettings.json");
        if (!File.Exists(path))
            return [];
        using var document = JsonDocument.Parse(File.ReadAllBytes(path));
        if (
            !document.RootElement.TryGetProperty("EmploymentWorkspace", out var workspace)
            || !workspace.TryGetProperty("AdmittedManifests", out var admitted)
        )
            return [];
        return admitted
            .EnumerateArray()
            .Select(item => item.GetProperty("AgentType").GetString())
            .OfType<string>()
            .Distinct(StringComparer.Ordinal)
            .ToArray();
    }

    private static string AdmittedType(string[] admitted) =>
        admitted.Length == 1
            ? admitted[0]
            : throw new UndeclaredProfessionalException(
                $"The platform admits {admitted.Length} professional types; the caller must name the one it needs."
            );

    private string FileOf(string professionalType, string fileName, string what)
    {
        var file = folders.Value.TryGetValue(professionalType, out var folder)
            ? Path.Join(folder, fileName)
            : null;
        return file is not null && File.Exists(file)
            ? file
            : throw new UndeclaredProfessionalException(
                $"The professional type '{professionalType}' has not declared {what}."
            );
    }

    private Dictionary<string, string> Scan()
    {
        var found = new Dictionary<string, string>(StringComparer.Ordinal);
        if (!Directory.Exists(root))
            return found;
        foreach (
            var file in Directory.EnumerateFiles(root, DeclarationFile, SearchOption.AllDirectories)
        )
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(file));
            if (
                !document.RootElement.TryGetProperty("agentType", out var type)
                || type.GetString() is not { Length: > 0 } agentType
            )
                continue;
            if (!found.TryAdd(agentType, Path.GetDirectoryName(file)!))
                throw new InvalidOperationException(
                    $"The professional type '{agentType}' is declared in more than one folder."
                );
        }
        return found;
    }
}

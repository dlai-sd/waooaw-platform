// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.4 (WC229-R045: publication refuses an unsupported format, asset count or caption length before any provider call with a disclosed reason)
// Constitutional basis: C-023, C-049, C-059, C-063

using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Publication;

public sealed record FormatConstraint(
    string Id,
    string Path,
    string Kind,
    JsonElement Value,
    string Code
);

public sealed record FormatApplicability(
    string Family,
    string? Operation,
    string? Description,
    DateOnly? From,
    DateOnly? Until
);

public sealed record FormatSource(string? Ref, string? Version, DateOnly? RetrievedOn);

public sealed record FormatVerification(
    string? Status,
    string? VerifiedBy,
    DateOnly? VerifiedOn,
    string? Method,
    DateOnly? ExpiresOn
);

public sealed record FormatDefinition(
    string DefinitionId,
    string ConstraintsVersion,
    FormatApplicability Applicability,
    FormatSource Source,
    FormatVerification Verification,
    IReadOnlyList<FormatConstraint> Constraints
);

public sealed record FormatConstraintDocument(
    string Schema,
    string DocumentVersion,
    IReadOnlyList<FormatDefinition> Definitions
);

public static class FormatConstraintCodes
{
    public const string Invalid = "FORMAT_CONSTRAINTS_INVALID";
    public const string NotVerifiedDisclosure = "FORMAT_CONSTRAINTS_NOT_VERIFIED";
}

public sealed record FormatEvaluation(
    bool Passed,
    string? Code,
    IReadOnlyList<string> Disclosures,
    IReadOnlyList<string> Enforced
)
{
    public static FormatEvaluation Refuse(string code, IReadOnlyList<string>? disclosures = null) =>
        new(false, code, disclosures ?? [], []);
}

/// <summary>The versioned definitions the engine reads. <c>Invalid</c> is a document that was supplied and could not be read: the engine then fails closed.</summary>
public sealed record FormatConstraintLoad(FormatConstraintDocument? Document, bool Invalid);

public interface IFormatConstraintSource
{
    FormatConstraintLoad Current { get; }
}

/// <summary>Reads the definitions from a file each time it changes. A file that is missing, unreadable or of another schema is invalid (the engine fails closed).</summary>
public sealed class FileFormatConstraintSource(string path) : IFormatConstraintSource
{
    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web);
    private readonly object _gate = new();
    private DateTime _readAt = DateTime.MinValue;
    private FormatConstraintLoad _current = new(null, true);

    public FormatConstraintLoad Current
    {
        get
        {
            lock (_gate)
            {
                var changed = File.Exists(path)
                    ? File.GetLastWriteTimeUtc(path)
                    : DateTime.MinValue;
                if (changed != _readAt)
                {
                    _current = Parse(File.Exists(path) ? Read() : null);
                    _readAt = changed;
                }
                return _current;
            }
        }
    }

    private string? Read()
    {
        try
        {
            return File.ReadAllText(path);
        }
        catch (IOException)
        {
            return null;
        }
    }

    public static FormatConstraintLoad Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json))
            return new(null, true);
        try
        {
            var document = JsonSerializer.Deserialize<FormatConstraintDocument>(json, Options);
            return document is { Schema: "waooaw.format-constraints/v1", Definitions: not null }
                ? new(document, false)
                : new(null, true);
        }
        catch (Exception error) when (error is JsonException or NotSupportedException)
        {
            return new(null, true);
        }
    }
}

/// <summary>
/// The generic format check: it knows no channel, provider or format. A definition names a family (and optionally an operation) and lists constraints as data: a JSON pointer into the
/// rendering, one of a closed set of kinds, a value and the refusal code to raise. Only a definition whose verification is complete (status VERIFIED, who, when, how, a source
/// reference and version) and in date is enforced; others are disclosed as not verified and never enforced as official. A malformed definition makes the check refuse, so nothing
/// passes on a rule that cannot be read. It only restricts: it never edits a rendering and never approves.
/// </summary>
public static partial class FormatConstraintEngine
{
    public static readonly IReadOnlyList<string> Kinds =
    [
        "maxLength",
        "maxItems",
        "minItems",
        "allowedValues",
        "required",
        "maxNumber",
    ];

    [GeneratedRegex("^[A-Z][A-Z0-9_]{2,63}$")]
    private static partial Regex CodePattern();

    public static FormatEvaluation Evaluate(
        FormatConstraintLoad load,
        string family,
        string operation,
        JsonElement rendering,
        DateOnly today
    )
    {
        if (load.Invalid || load.Document is null)
            return FormatEvaluation.Refuse(FormatConstraintCodes.Invalid);
        if (load.Document.Definitions.Any(definition => Defect(definition) is not null))
            return FormatEvaluation.Refuse(FormatConstraintCodes.Invalid);
        var disclosures = new List<string>();
        var enforced = new List<string>();
        var applicable = load.Document.Definitions.Where(d =>
            d.Applicability.Family == family
            && (d.Applicability.Operation is null || d.Applicability.Operation == operation)
            && (d.Applicability.From is null || d.Applicability.From <= today)
            && (d.Applicability.Until is null || d.Applicability.Until >= today)
        );
        foreach (var definition in applicable)
        {
            if (!IsVerified(definition, today))
            {
                disclosures.Add(
                    $"{FormatConstraintCodes.NotVerifiedDisclosure}:{definition.DefinitionId}"
                );
                continue;
            }
            enforced.Add(definition.DefinitionId);
            foreach (var constraint in definition.Constraints)
                if (Violated(constraint, rendering))
                    return new FormatEvaluation(false, constraint.Code, disclosures, enforced);
        }
        return new FormatEvaluation(true, null, disclosures, enforced);
    }

    private static bool IsVerified(FormatDefinition definition, DateOnly today)
    {
        var v = definition.Verification;
        return v.Status == "VERIFIED"
            && !string.IsNullOrWhiteSpace(v.VerifiedBy)
            && v.VerifiedOn is not null
            && !string.IsNullOrWhiteSpace(v.Method)
            && !string.IsNullOrWhiteSpace(definition.Source.Ref)
            && !string.IsNullOrWhiteSpace(definition.Source.Version)
            && (v.ExpiresOn is null || v.ExpiresOn >= today);
    }

    /// <summary>Why a definition cannot be read, or null. A rule without a family, an id, a version or a source section, or with a kind, path, value or code outside the closed forms, is a defect.</summary>
    public static string? Defect(FormatDefinition definition)
    {
        if (
            string.IsNullOrWhiteSpace(definition.DefinitionId)
            || string.IsNullOrWhiteSpace(definition.ConstraintsVersion)
        )
            return "DEFINITION_UNIDENTIFIED";
        if (
            definition.Applicability is null
            || string.IsNullOrWhiteSpace(definition.Applicability.Family)
        )
            return "DEFINITION_WITHOUT_APPLICABILITY";
        if (definition.Source is null || definition.Verification is null)
            return "DEFINITION_WITHOUT_SOURCE_OR_VERIFICATION";
        if (definition.Constraints is null || definition.Constraints.Count == 0)
            return "DEFINITION_WITHOUT_CONSTRAINTS";
        foreach (var constraint in definition.Constraints)
        {
            if (
                !Kinds.Contains(constraint.Kind)
                || string.IsNullOrEmpty(constraint.Path)
                || !constraint.Path.StartsWith('/')
                || !CodePattern().IsMatch(constraint.Code ?? "")
            )
                return "CONSTRAINT_MALFORMED";
            var shaped = constraint.Kind switch
            {
                "allowedValues" => constraint.Value.ValueKind == JsonValueKind.Array
                    && constraint.Value.GetArrayLength() > 0,
                "required" => constraint.Value.ValueKind
                    is JsonValueKind.True
                        or JsonValueKind.False,
                _ => constraint.Value.ValueKind == JsonValueKind.Number,
            };
            if (!shaped)
                return "CONSTRAINT_MALFORMED";
        }
        return null;
    }

    private static JsonElement? At(JsonElement root, string pointer)
    {
        var current = root;
        foreach (var raw in pointer.Split('/').Skip(1))
        {
            var part = raw.Replace("~1", "/").Replace("~0", "~");
            if (
                current.ValueKind == JsonValueKind.Object
                && current.TryGetProperty(part, out var next)
            )
                current = next;
            else if (
                current.ValueKind == JsonValueKind.Array
                && int.TryParse(part, out var index)
                && index >= 0
                && index < current.GetArrayLength()
            )
                current = current[index];
            else
                return null;
        }
        return current;
    }

    private static bool Violated(FormatConstraint constraint, JsonElement rendering)
    {
        var found = At(rendering, constraint.Path);
        if (constraint.Kind == "required")
            return constraint.Value.ValueKind == JsonValueKind.True
                && (
                    found is null
                    || found.Value.ValueKind == JsonValueKind.Null
                    || (
                        found.Value.ValueKind == JsonValueKind.String
                        && string.IsNullOrWhiteSpace(found.Value.GetString())
                    )
                );
        if (found is null || found.Value.ValueKind == JsonValueKind.Null)
            return false; // a value that is not there cannot exceed a limit; a field that must be there says so with `required`
        var value = found.Value;
        return constraint.Kind switch
        {
            "maxLength" => value.ValueKind == JsonValueKind.String
                && value.GetString()!.Length > constraint.Value.GetDouble(),
            "maxItems" => value.ValueKind == JsonValueKind.Array
                && value.GetArrayLength() > constraint.Value.GetDouble(),
            "minItems" => value.ValueKind == JsonValueKind.Array
                && value.GetArrayLength() < constraint.Value.GetDouble(),
            "maxNumber" => value.ValueKind == JsonValueKind.Number
                && value.GetDouble() > constraint.Value.GetDouble(),
            "allowedValues" => Items(value)
                .Any(item =>
                    !constraint
                        .Value.EnumerateArray()
                        .Any(allowed =>
                            allowed.ValueKind == item.ValueKind
                            && allowed.GetRawText() == item.GetRawText()
                        )
                ),
            _ => false,
        };
    }

    private static IEnumerable<JsonElement> Items(JsonElement value) =>
        value.ValueKind == JsonValueKind.Array ? value.EnumerateArray() : [value];
}

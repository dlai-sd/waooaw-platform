// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// The shape of an output declaration and its fallback blocks as the Business Platform accepts them from the runtime event
/// <c>output.declared</c>. The component kind catalogue and its closed schema stay with the agent and the web renderer; this is only
/// the boundary check that keeps a malformed, oversized or action-carrying declaration off the timeline.
/// </summary>
public static class OutputDeclarationShape
{
    public const int MaximumDeclarationCharacters = 65_536;
    public const int MaximumFallbackBlocks = 8;
    public const int MaximumFallbackTextCharacters = 2_000;

    private static readonly Regex Kind = new(
        "^[A-Z][A-Z_]{0,39}$",
        RegexOptions.CultureInvariant | RegexOptions.Compiled,
        TimeSpan.FromMilliseconds(100)
    );

    private static readonly HashSet<string> Forbidden = new(StringComparer.OrdinalIgnoreCase)
    {
        "action",
        "actions",
        "button",
        "buttons",
        "script",
        "onclick",
        "html",
    };

    public static bool IsValid(JsonElement declaration, JsonElement fallback) =>
        DeclarationIsValid(declaration) && FallbackIsValid(fallback);

    /// <summary>The event with its optional full map of piece states: absent is fine, present must be the bounded shape.</summary>
    public static bool IsValid(JsonElement data)
    {
        if (
            data.ValueKind != JsonValueKind.Object
            || !data.TryGetProperty("declaration", out var declaration)
            || !data.TryGetProperty("fallback", out var fallback)
            || !IsValid(declaration, fallback)
        )
            return false;
        return !data.TryGetProperty("pieceStates", out var states) || PieceStatesAreValid(states);
    }

    public const int MaximumPieces = 64;
    public const int MaximumPieceStatesCharacters = 98_304;
    public const int MaximumStateWordCharacters = 16;
    public const int MaximumPieceValueCharacters = 600;
    public const int MaximumReferenceCharacters = 64;

    private static readonly Regex PieceId = new(
        "^[A-Za-z0-9_.-]{1,64}$",
        RegexOptions.CultureInvariant | RegexOptions.Compiled,
        TimeSpan.FromMilliseconds(100)
    );

    private static readonly HashSet<string> StateKeys =
    [
        "state",
        "value",
        "basis",
        "evidenceRef",
        "sourceKey",
        "pending",
        "asked",
    ];

    private static readonly HashSet<string> PendingKeys = ["value", "evidenceRef", "basis"];

    private static readonly HashSet<string> Bases = ["STATED", "INFERRED", "OBSERVED"];

    /// <summary>
    /// The agent's map of piece id to the state of that piece: a state word, or the full state (value, basis, evidence reference, source
    /// key, pending change, asked flag). Bounded in pieces, in every text and in total size; a map that breaks a bound is refused whole.
    /// </summary>
    public static bool PieceStatesAreValid(JsonElement states)
    {
        if (
            states.ValueKind != JsonValueKind.Object
            || states.GetRawText().Length > MaximumPieceStatesCharacters
        )
            return false;
        var count = 0;
        foreach (var piece in states.EnumerateObject())
            if (
                ++count > MaximumPieces
                || !PieceId.IsMatch(piece.Name)
                || !PieceStateIsValid(piece.Value)
            )
                return false;
        return true;
    }

    private static bool PieceStateIsValid(JsonElement state)
    {
        if (state.ValueKind == JsonValueKind.String)
            return Bounded(state, MaximumStateWordCharacters, nullable: false);
        if (state.ValueKind != JsonValueKind.Object)
            return false;
        var hasState = false;
        foreach (var property in state.EnumerateObject())
        {
            var valid = property.Name switch
            {
                "state" => hasState = Bounded(property.Value, MaximumStateWordCharacters, false),
                "value" => Bounded(property.Value, MaximumPieceValueCharacters, true),
                "basis" => BasisIsValid(property.Value),
                "evidenceRef" or "sourceKey" => Bounded(
                    property.Value,
                    MaximumReferenceCharacters,
                    true
                ),
                "pending" => PendingIsValid(property.Value),
                "asked" => property.Value.ValueKind is JsonValueKind.True or JsonValueKind.False,
                _ => false,
            };
            if (!valid)
                return false;
        }
        return hasState && state.EnumerateObject().All(property => StateKeys.Contains(property.Name));
    }

    private static bool PendingIsValid(JsonElement pending)
    {
        if (pending.ValueKind == JsonValueKind.Null)
            return true;
        if (pending.ValueKind != JsonValueKind.Object)
            return false;
        foreach (var property in pending.EnumerateObject())
            if (
                !PendingKeys.Contains(property.Name)
                || !(
                    property.Name switch
                    {
                        "value" => Bounded(property.Value, MaximumPieceValueCharacters, true),
                        "evidenceRef" => Bounded(property.Value, MaximumReferenceCharacters, true),
                        _ => BasisIsValid(property.Value),
                    }
                )
            )
                return false;
        return true;
    }

    private static bool BasisIsValid(JsonElement basis) =>
        basis.ValueKind == JsonValueKind.Null
        || basis.ValueKind == JsonValueKind.String && Bases.Contains(basis.GetString()!);

    private static bool Bounded(JsonElement value, int maximum, bool nullable) =>
        value.ValueKind == JsonValueKind.Null
            ? nullable
            : value.ValueKind == JsonValueKind.String
                && value.GetString() is { Length: > 0 } text
                && text.Length <= maximum
                && !text.Contains('\0');

    public static bool DeclarationIsValid(JsonElement declaration) =>
        declaration.ValueKind == JsonValueKind.Object
        && declaration.GetRawText().Length <= MaximumDeclarationCharacters
        && Text(declaration, "outputId", 128)
        && Text(declaration, "componentId", 128)
        && declaration.TryGetProperty("componentKind", out var kind)
        && kind.ValueKind == JsonValueKind.String
        && kind.GetString() is { } kindText
        && Kind.IsMatch(kindText)
        && declaration.TryGetProperty("kindVersion", out var version)
        && version.ValueKind == JsonValueKind.Number
        && version.TryGetInt32(out var kindVersion)
        && kindVersion >= 1
        && !CarriesForbiddenName(declaration);

    public static bool FallbackIsValid(JsonElement fallback)
    {
        if (
            fallback.ValueKind != JsonValueKind.Array
            || fallback.GetArrayLength() is < 1 or > MaximumFallbackBlocks
        )
            return false;
        foreach (var block in fallback.EnumerateArray())
        {
            if (
                block.ValueKind != JsonValueKind.Object
                || !block.TryGetProperty("type", out var type)
                || type.ValueKind != JsonValueKind.String
                || type.GetString() is not ("TEXT" or "LIST")
                || !block.TryGetProperty("data", out var data)
                || data.ValueKind != JsonValueKind.Object
                || CarriesForbiddenName(block)
            )
                return false;
            if (type.GetString() == "TEXT" && !Text(data, "text", MaximumFallbackTextCharacters))
                return false;
        }
        return true;
    }

    public static string KindOf(JsonElement declaration) =>
        declaration.GetProperty("componentKind").GetString()!;

    public static int KindVersionOf(JsonElement declaration) =>
        declaration.GetProperty("kindVersion").GetInt32();

    private static bool Text(JsonElement element, string name, int maximum) =>
        element.TryGetProperty(name, out var property)
        && property.ValueKind == JsonValueKind.String
        && property.GetString() is { Length: > 0 } text
        && text.Length <= maximum
        && !text.Contains('\0');

    private static bool CarriesForbiddenName(JsonElement element)
    {
        if (element.ValueKind == JsonValueKind.Object)
            foreach (var property in element.EnumerateObject())
                if (Forbidden.Contains(property.Name) || CarriesForbiddenName(property.Value))
                    return true;
        if (element.ValueKind == JsonValueKind.Array)
            foreach (var child in element.EnumerateArray())
                if (CarriesForbiddenName(child))
                    return true;
        return false;
    }
}

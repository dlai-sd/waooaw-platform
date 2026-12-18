// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R061)
// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R029, WC220-R030)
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
        if (data.TryGetProperty("goalState", out var goalState) && !GoalStateIsValid(goalState))
            return false;
        return !data.TryGetProperty("pieceStates", out var states) || PieceStatesAreValid(states);
    }

    public const int MaximumGoalStateCharacters = 131_072;

    private static readonly HashSet<string> GoalStateKeys =
    [
        "schemaVersion",
        "goals",
        "baselines",
        "awaiting",
        "profile",
        "reframed",
        "saidOnce",
        "learned",
        "calibrationLog",
        "previewDrafts",
        "corrections",
    ];

    private static readonly HashSet<string> GoalAwaiting =
    [
        "NONE",
        "CONFIRMATION",
        "CHANGE",
        "PROFILE_AGREEMENT",
    ];

    private static readonly HashSet<string> GoalProfile = ["NOT_OFFERED", "OFFERED", "RUN"];

    /// <summary>
    /// The agent's goal state after a goal turn (WC220-R029, R049), kept next to the piece states and handed back on the next turn: a closed set of
    /// keys, each collection bounded, and the whole bounded in size. A state that breaks a bound is refused whole, never trimmed.
    /// </summary>
    public static bool GoalStateIsValid(JsonElement state)
    {
        if (
            state.ValueKind != JsonValueKind.Object
            || state.GetRawText().Length > MaximumGoalStateCharacters
            || state.EnumerateObject().Any(property => !GoalStateKeys.Contains(property.Name))
        )
            return false;
        return ObjectWithin(state, "goals", 8)
            && ObjectWithin(state, "baselines", 8)
            && ObjectWithin(state, "previewDrafts", 3)
            && ArrayWithin(state, "reframed", 8)
            && ArrayWithin(state, "saidOnce", 24)
            && ArrayWithin(state, "learned", 12)
            && ArrayWithin(state, "calibrationLog", 100)
            && CorrectionsAreValid(state)
            && WordIn(state, "awaiting", GoalAwaiting)
            && WordIn(state, "profile", GoalProfile);
    }

    private static readonly HashSet<string> CorrectionKeys =
    [
        "correctionId",
        "goalId",
        "assumptionId",
        "pieceId",
        "text",
        "evidenceRef",
    ];

    // Each owner correction is a closed object of bounded words; the list holds at most twelve.
    private static bool CorrectionsAreValid(JsonElement state)
    {
        if (!state.TryGetProperty("corrections", out var list))
            return true;
        if (list.ValueKind != JsonValueKind.Array || list.GetArrayLength() > 12)
            return false;
        foreach (var item in list.EnumerateArray())
        {
            if (
                item.ValueKind != JsonValueKind.Object
                || item.EnumerateObject().Any(property => !CorrectionKeys.Contains(property.Name))
                || !CorrectionWord(item, "correctionId", 32, false)
                || !CorrectionWord(item, "goalId", 32, false)
                || !CorrectionWord(item, "assumptionId", 32, false)
                || !CorrectionWord(item, "pieceId", 32, true)
                || !CorrectionWord(item, "text", 200, false)
                || !CorrectionWord(item, "evidenceRef", 64, false)
            )
                return false;
        }
        return true;
    }

    private static bool CorrectionWord(JsonElement item, string name, int maximum, bool optional)
    {
        if (!item.TryGetProperty(name, out var value))
            return optional;
        if (value.ValueKind == JsonValueKind.Null)
            return optional;
        return value.ValueKind == JsonValueKind.String
            && value.GetString() is { Length: > 0 } text
            && text.Length <= maximum;
    }

    private static bool ObjectWithin(JsonElement state, string name, int maximum) =>
        !state.TryGetProperty(name, out var value)
        || value.ValueKind == JsonValueKind.Object && value.EnumerateObject().Count() <= maximum;

    private static bool ArrayWithin(JsonElement state, string name, int maximum) =>
        !state.TryGetProperty(name, out var value)
        || value.ValueKind == JsonValueKind.Array && value.GetArrayLength() <= maximum;

    private static bool WordIn(JsonElement state, string name, HashSet<string> words) =>
        !state.TryGetProperty(name, out var value)
        || value.ValueKind == JsonValueKind.String && words.Contains(value.GetString()!);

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
        return hasState
            && state.EnumerateObject().All(property => StateKeys.Contains(property.Name));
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
        && !CarriesForbiddenName(declaration)
        && AdditiveKindIsValid(declaration, kindText);

    // The output kinds added after the puzzle (pack 9 section 6.7): the states each may declare. The closed data shapes stay with the agent
    // and the web renderer; this is only the boundary rule that keeps a locked goal, a published preview or a unit-consuming preview off the timeline.
    private static readonly Dictionary<string, string[]> AdditiveKindStates = new()
    {
        ["GOALS"] = ["DRAFT"],
        ["PROFILE"] = ["DRAFT", "WAITING_ON_YOU"],
        ["PLAN"] = ["DRAFT"],
        ["PREVIEW"] = ["PREVIEW"],
    };

    /// <summary>
    /// GOALS, PROFILE, PLAN and PREVIEW (WC220-R029, WC220-R030): a data object, a state the kind may have, no goal or plan locked in a trial,
    /// and a preview that is never published and never uses a package unit. Any other kind is not judged here.
    /// </summary>
    public static bool AdditiveKindIsValid(JsonElement declaration, string kind)
    {
        if (!AdditiveKindStates.TryGetValue(kind, out var states))
            return true;
        if (
            !declaration.TryGetProperty("state", out var state)
            || state.ValueKind != JsonValueKind.String
            || !states.Contains(state.GetString())
            || !declaration.TryGetProperty("data", out var data)
            || data.ValueKind != JsonValueKind.Object
        )
            return false;
        return kind switch
        {
            "GOALS" => !data.TryGetProperty("goals", out var goals)
                || goals.ValueKind == JsonValueKind.Array
                    && goals
                        .EnumerateArray()
                        .All(goal =>
                            goal.ValueKind == JsonValueKind.Object && FlagIsFalse(goal, "locked")
                        ),
            "PLAN" => FlagIsFalse(data, "locked"),
            "PREVIEW" => FlagIsFalse(data, "published") && FlagIsFalse(data, "consumesUnit"),
            _ => true,
        };
    }

    private static bool FlagIsFalse(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.False;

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

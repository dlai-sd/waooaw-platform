// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.3 (WC216-R013)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>Reads of the rule-set body and of the artifact content: every miss is a null, never an exception.</summary>
internal static class PolicyJson
{
    public static bool TryObject(JsonElement parent, string name, out JsonElement value)
    {
        value = default;
        return parent.ValueKind == JsonValueKind.Object
            && parent.TryGetProperty(name, out value)
            && value.ValueKind == JsonValueKind.Object;
    }

    /// <summary>The named object section of a rule-set body; <c>default</c> (every read of it is a miss) when absent.</summary>
    public static JsonElement Section(JsonElement parent, string name) =>
        TryObject(parent, name, out var value) ? value : default;

    public static bool TryNumber(JsonElement parent, string name, out double value)
    {
        value = 0;
        return parent.ValueKind == JsonValueKind.Object
            && parent.TryGetProperty(name, out var element)
            && element.ValueKind == JsonValueKind.Number
            && element.TryGetDouble(out value);
    }

    public static string? String(JsonElement parent, string name)
    {
        if (
            parent.ValueKind == JsonValueKind.Object
            && parent.TryGetProperty(name, out var element)
            && element.ValueKind == JsonValueKind.String
        )
            return element.GetString();
        return null;
    }

    public static bool Bool(JsonElement parent, string name) =>
        parent.ValueKind == JsonValueKind.Object
        && parent.TryGetProperty(name, out var element)
        && element.ValueKind == JsonValueKind.True;

    /// <summary>The elements of an array property; a missing or non-array property is empty.</summary>
    public static IReadOnlyList<JsonElement> Items(JsonElement parent, string name) =>
        parent.ValueKind == JsonValueKind.Object
        && parent.TryGetProperty(name, out var element)
        && element.ValueKind == JsonValueKind.Array
            ? element.EnumerateArray().ToArray()
            : [];

    public static IReadOnlyList<string> Strings(JsonElement parent, string name) =>
        Items(parent, name)
            .Where(item => item.ValueKind == JsonValueKind.String)
            .Select(item => item.GetString() ?? string.Empty)
            .Where(item => item.Length > 0)
            .ToArray();

    public static bool HasProperty(JsonElement parent, string name) =>
        parent.ValueKind == JsonValueKind.Object && parent.TryGetProperty(name, out _);
}

internal static class PolicyRequests
{
    public const string Reply = "reply";
    public const string Marketing = "marketing";
    public const string Reminder = "reminder";
    public const string ReviewAsk = "review_ask";
    public const string IncompleteRuleSet = "rule_set_incomplete";

    public static bool Is(string? left, string right) =>
        string.Equals(left, right, StringComparison.OrdinalIgnoreCase);

    public static bool IsEmail(PolicyCheckRequest request) => Is(request.Channel, "email");

    /// <summary>A message to a business's own customer; a post or an owner-facing line is not one.</summary>
    public static bool IsCustomerMessage(PolicyCheckRequest request) =>
        !string.IsNullOrWhiteSpace(request.ContactId)
        || request.Kind.StartsWith("MESSAGE", StringComparison.OrdinalIgnoreCase)
        || Is(request.Purpose, Reply)
        || Is(request.Purpose, Marketing)
        || Is(request.Purpose, Reminder)
        || Is(request.Purpose, ReviewAsk);

    /// <summary>Email is marketing (interim rule, section 4.6); otherwise the purpose of the request, null when absent or unknown.</summary>
    public static string? EffectivePurpose(PolicyCheckRequest request)
    {
        if (IsEmail(request))
            return Marketing;
        foreach (var purpose in new[] { Reply, Marketing, Reminder, ReviewAsk })
            if (Is(request.Purpose, purpose))
                return purpose;
        return null;
    }

    public static bool OnPilotAllowList(PolicyCheckRequest request, PolicyRuleSet ruleSet) =>
        !string.IsNullOrWhiteSpace(request.ContactId)
        && PolicyJson
            .Strings(ruleSet.Body, "pilotAllowList")
            .Contains(request.ContactId, StringComparer.Ordinal);

    public static string? ContentString(PolicyCheckRequest request, string name) =>
        PolicyJson.String(request.Content, name);

    public static bool ContainsAny(string text, IEnumerable<string> phrases, out string? matched)
    {
        foreach (var phrase in phrases)
        {
            if (phrase.Length > 0 && text.Contains(phrase, StringComparison.OrdinalIgnoreCase))
            {
                matched = phrase;
                return true;
            }
        }
        matched = null;
        return false;
    }
}

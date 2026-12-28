// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (professional restrictions enforced at approval and at execution)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>restrictions.facts</c>: the restrictions a professional declares as data in the rule set's <c>restrictions</c> array, checked against what the
/// proposal's content says and the figures the owner has stated (<c>figure.*</c> facts held by the platform). The same engine runs when the item is checked
/// before the owner sees it and again, being dynamic, at dispatch, so a figure stated or changed after the proposal was made, and a rule set published
/// after it, are applied to the proposal as it stands: nothing is rewritten, the artifact, its evidence and every earlier verdict stay on record, and the
/// execution gate lets only an ALLOW through, so an owner's approval of an old proposal does not carry past a restriction that now applies.
/// The platform names no profession: every rule is the rule set's data. A figure that is missing, unitless where a unit is required, not said by the
/// owner, contradictory or retracted is unknown, and an unknown operand never makes an arithmetic restriction fire (a <c>requiresFact</c> entry is how a
/// needed figure is demanded). A malformed entry makes the check unavailable, which holds the item rather than allowing it.
/// Kinds: <c>arithmetic</c> (a signed sum of content fields, owner figures and constants compared with a constant), <c>requiresField</c> (a content field
/// that must be present), <c>requiresFact</c> (an owner figure that must be held). Outcomes: <c>REFUSE</c> blocks, <c>HOLD</c> holds for the owner.
/// </summary>
public sealed class RestrictionsFactsCheck(IContextFactStore? facts, TimeProvider clock)
    : IPolicyCheck
{
    public const string CheckId = "restrictions.facts";

    public string Id => CheckId;
    public bool Dynamic => true;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        var entries = PolicyJson.Items(ruleSet.Body, "restrictions");
        if (entries.Count == 0)
            return CheckOutcome.Pass(CheckId);
        var held = await Figures(request, ct);
        if (held is null)
            return CheckOutcome.Unavailable(CheckId, "figures_unavailable");
        var verdict = PolicyVerdict.Allow;
        var findings = new List<PolicyFinding>();
        foreach (var entry in entries)
        {
            bool? hit;
            try
            {
                hit = Evaluate(entry, request.Content, held);
            }
            catch (Exception error)
                when (error is InvalidOperationException or KeyNotFoundException or FormatException)
            {
                return CheckOutcome.Unavailable(CheckId, "restriction_malformed");
            }
            if (hit is not true)
                continue;
            var outcome = PolicyJson.String(entry, "outcome");
            var level = outcome == "REFUSE" ? PolicyVerdict.Block : PolicyVerdict.HoldForOwner;
            if (outcome is not ("REFUSE" or "HOLD"))
                return CheckOutcome.Unavailable(CheckId, "restriction_malformed");
            if (level > verdict)
                verdict = level;
            findings.Add(
                new PolicyFinding(
                    CheckId,
                    "fail",
                    PolicyJson.String(entry, "rule")
                        ?? PolicyJson.String(entry, "id")
                        ?? "professional restriction",
                    PolicyJson.String(entry, "suggestion"),
                    PolicyJson.String(entry, "code") ?? "restriction_applies"
                )
            );
        }
        return findings.Count == 0
            ? CheckOutcome.Pass(CheckId)
            : new CheckOutcome(CheckId, verdict, findings, [], []);
    }

    private async Task<Dictionary<string, (double Value, string? Unit)>?> Figures(
        PolicyCheckRequest request,
        CancellationToken ct
    )
    {
        IReadOnlyList<ContextFact> all;
        try
        {
            if (facts is null)
                return null;
            all = await facts.ListAsync(
                request.TenantId,
                request.RelationshipId,
                clock.GetUtcNow(),
                ct
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return null;
        }
        var result = new Dictionary<string, (double, string?)>(StringComparer.Ordinal);
        foreach (
            var group in all.Where(f =>
                    f.Key.StartsWith("figure.", StringComparison.Ordinal)
                    && f.Provenance == ContextProvenance.Said
                )
                .GroupBy(f => f.Key)
        )
        {
            var latest = group.Max(f => f.ObservedAt);
            var current = group.Where(f => f.ObservedAt == latest).ToArray();
            var parsed = current.Select(Parse).Distinct().ToArray();
            // a retraction, a malformed value, or two different statements at the same moment is unknown
            if (parsed.Length == 1 && parsed[0] is { } one)
                result[group.Key] = one;
        }
        return result;
    }

    private static (double Value, string? Unit)? Parse(ContextFact fact)
    {
        if (
            OwnerMemoryService.IsRetraction(fact.Value)
            || fact.Value.ValueKind != JsonValueKind.Object
        )
            return null;
        if (
            !PolicyJson.TryNumber(fact.Value, "value", out var number)
            || number < 0
            || double.IsNaN(number)
        )
            return null;
        return (number, PolicyJson.String(fact.Value, "unit"));
    }

    private static bool? Evaluate(
        JsonElement entry,
        JsonElement content,
        Dictionary<string, (double Value, string? Unit)> held
    )
    {
        // A restriction that is not well formed is never read as "does not apply": it makes the check unavailable, which holds the item.
        if (
            PolicyJson.String(entry, "outcome") is not ("REFUSE" or "HOLD")
            || PolicyJson.String(entry, "id") is null
        )
            throw new InvalidOperationException();
        switch (PolicyJson.String(entry, "kind"))
        {
            case "arithmetic":
                if (
                    PolicyJson.Items(entry, "expression").Count == 0
                    || !entry.TryGetProperty("fails", out var shape)
                    || shape.ValueKind != JsonValueKind.Object
                )
                    throw new InvalidOperationException();
                break;
            case "requiresField" when PolicyJson.String(entry, "path") is null:
            case "requiresFact" when PolicyJson.String(entry, "fact") is null:
            // the platform enforces prerequisites only: an entry that does not say it is MANDATORY is malformed here, never read as optional
            case "requiresFact" when PolicyJson.String(entry, "necessity") != "MANDATORY":
                throw new InvalidOperationException();
        }
        if (!Applies(entry, content))
            return null;
        switch (PolicyJson.String(entry, "kind"))
        {
            case "requiresField":
                return Missing(
                    Path(
                        content,
                        PolicyJson.String(entry, "path") ?? throw new InvalidOperationException()
                    )
                );
            case "requiresFact":
            {
                var key = PolicyJson.String(entry, "fact") ?? throw new InvalidOperationException();
                if (!held.TryGetValue(key, out var figure))
                    return true;
                if (PolicyJson.String(entry, "unit") is { } unit && figure.Unit != unit)
                    return true;
                return PolicyJson.Bool(entry, "anyUnit") && figure.Unit is null;
            }
            case "arithmetic":
            {
                double total = 0;
                foreach (var term in PolicyJson.Items(entry, "expression"))
                {
                    var parts = term.EnumerateArray().ToArray();
                    var value = Operand(parts[1], content, held);
                    if (value is null)
                        return false;
                    total += parts[0].GetString() == "+" ? value.Value : -value.Value;
                }
                var fails = entry.GetProperty("fails");
                var limit = fails.GetProperty("value").GetDouble();
                return fails.GetProperty("op").GetString() switch
                {
                    "<=" => total <= limit,
                    "<" => total < limit,
                    ">=" => total >= limit,
                    ">" => total > limit,
                    "==" => total == limit,
                    _ => throw new InvalidOperationException(),
                };
            }
            default:
                throw new InvalidOperationException();
        }
    }

    private static double? Operand(
        JsonElement operand,
        JsonElement content,
        Dictionary<string, (double Value, string? Unit)> held
    )
    {
        if (PolicyJson.String(operand, "path") is { } path)
            return Number(Path(content, path));
        if (PolicyJson.String(operand, "fact") is { } key)
        {
            if (!held.TryGetValue(key, out var figure))
                return null;
            return PolicyJson.String(operand, "unit") is { } unit && figure.Unit != unit
                ? null
                : figure.Value;
        }
        if (
            operand.ValueKind == JsonValueKind.Object
            && operand.TryGetProperty("effectivePrice", out var spec)
        )
        {
            var price = Operand(spec.GetProperty("price"), content, held);
            var discountSpec = spec.TryGetProperty("discount", out var d) ? d : default;
            if (
                discountSpec.ValueKind != JsonValueKind.Object
                || Missing(Path(content, PolicyJson.String(discountSpec, "path") ?? ""))
            )
                return price;
            var discount = Operand(discountSpec, content, held);
            var unitKey = PolicyJson.String(spec, "unitFact") ?? "";
            var unit = held.TryGetValue(unitKey, out var u) ? u.Unit : null;
            if (price is null || discount is null || unit is not ("INR" or "PERCENT"))
                return null;
            return unit == "PERCENT" ? price * (1 - discount / 100) : price - discount;
        }
        return PolicyJson.TryNumber(operand, "const", out var constant) ? constant : null;
    }

    private static bool Applies(JsonElement entry, JsonElement content)
    {
        var wanted = PolicyJson.String(entry, "payloadType");
        if (wanted is not (null or "*"))
        {
            var actual =
                PolicyJson.String(content, "type") ?? PolicyJson.String(content, "payloadType");
            if (!string.Equals(actual, wanted, StringComparison.OrdinalIgnoreCase))
                return false;
        }
        if (entry.TryGetProperty("when", out var when) && when.ValueKind == JsonValueKind.Object)
        {
            var value = Path(content, PolicyJson.String(when, "path") ?? "");
            if (
                when.TryGetProperty("in", out var allowed)
                && allowed.ValueKind == JsonValueKind.Array
            )
                return value is { } v
                    && allowed
                        .EnumerateArray()
                        .Any(a =>
                            a.ValueKind == JsonValueKind.String
                            && a.GetString()
                                == (
                                    v.ValueKind == JsonValueKind.String
                                        ? v.GetString()
                                        : v.GetRawText()
                                )
                        );
            return Missing(value)
                != (
                    !when.TryGetProperty("exists", out var exists)
                    || exists.ValueKind == JsonValueKind.True
                );
        }
        return true;
    }

    private static JsonElement? Path(JsonElement content, string dotted)
    {
        JsonElement current = content;
        foreach (var part in dotted.Split('.', StringSplitOptions.RemoveEmptyEntries))
        {
            if (
                current.ValueKind != JsonValueKind.Object
                || !current.TryGetProperty(part, out current)
            )
                return null;
        }
        return current;
    }

    private static bool Missing(JsonElement? value) =>
        value is null
        || value.Value.ValueKind is JsonValueKind.Null or JsonValueKind.Undefined
        || (
            value.Value.ValueKind == JsonValueKind.String
            && string.IsNullOrEmpty(value.Value.GetString())
        )
        || (value.Value.ValueKind == JsonValueKind.Array && value.Value.GetArrayLength() == 0);

    private static double? Number(JsonElement? value) =>
        value is { ValueKind: JsonValueKind.Number } n && n.TryGetDouble(out var d) ? d : null;
}

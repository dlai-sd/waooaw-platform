// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1 (the advisory model rule), §7 (ClaimsClassifierClient), §9 GI-R008, GI-R009, GI-R023 (WC216-R004, WC216-R020, WC216-R021)
// Constitutional basis: C-049, C-059, C-062, C-063

using System.Text;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>
/// One advisory finding of the model. <c>Raise</c> is the verdict the model asks for; the service clamps it to
/// <c>ALLOW_WITH_CHANGES</c> or <c>HOLD_FOR_OWNER</c> and it can only ever raise the deterministic verdict.
/// </summary>
public sealed record ClassifierFinding(string Rule, string? Suggestion, PolicyVerdict Raise);

/// <summary>A classifier answer. <c>RequestId</c> echoes the <c>policy.check</c> request it was made for (ADR-067): an answer for another request is discarded.</summary>
public sealed record ClassifierOutput(string RequestId, IReadOnlyList<ClassifierFinding> Findings);

/// <summary>Advisory only. Returns findings, or throws when the model cannot answer; the deterministic result then stands.</summary>
public interface IClaimsClassifier
{
    Task<ClassifierOutput> ClassifyAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    );
}

public sealed class ClaimsClassifierUnavailableException(string? detail = null)
    : Exception(detail ?? PolicyCodes.ModelUnavailable);

public sealed record ClaimsModelRequest(
    string RequestId,
    string? Domain,
    string Language,
    string Text
);

/// <summary>
/// The model transport. Pack D's <c>SKILL_COMPLETION</c> path is the intended implementation (local tier first); until that path is wired
/// for this caller the default port is unavailable and the classifier records <c>model_unavailable</c>.
/// </summary>
public interface IClaimsModelPort
{
    /// <summary>The raw model answer: untrusted text.</summary>
    Task<string> CompleteAsync(ClaimsModelRequest request, CancellationToken ct);
}

public sealed class UnconfiguredClaimsModelPort : IClaimsModelPort
{
    public Task<string> CompleteAsync(ClaimsModelRequest request, CancellationToken ct) =>
        Task.FromException<string>(new ClaimsClassifierUnavailableException());
}

/// <summary>
/// The advisory claims classifier. Model output is untrusted data (C-062): it is parsed against a fixed shape, every text is cut and
/// stripped of control characters, an unknown or lowering verdict is dropped, and nothing in it is ever executed or followed.
/// </summary>
public sealed class ClaimsClassifierClient(IClaimsModelPort port) : IClaimsClassifier
{
    private const int MaxFindings = 8;
    private const int MaxRuleLength = 200;
    private const int MaxSuggestionLength = 300;

    public async Task<ClassifierOutput> ClassifyAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        string raw;
        try
        {
            raw = await port.CompleteAsync(
                new ClaimsModelRequest(
                    request.RequestId,
                    request.Domain,
                    request.Language,
                    request.Text
                ),
                ct
            );
        }
        catch (Exception error)
            when (error is not ClaimsClassifierUnavailableException && !ct.IsCancellationRequested)
        {
            throw new ClaimsClassifierUnavailableException();
        }
        return Parse(raw);
    }

    /// <summary>The expected shape: <c>{"requestId": "...", "findings": [{"rule": "...", "suggestion": "...", "verdict": "ALLOW_WITH_CHANGES"}]}</c>.</summary>
    public static ClassifierOutput Parse(string raw)
    {
        try
        {
            using var document = JsonDocument.Parse(raw);
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                throw new ClaimsClassifierUnavailableException();
            var requestId = StringOf(root, "requestId") ?? string.Empty;
            var findings = new List<ClassifierFinding>();
            if (
                root.TryGetProperty("findings", out var list)
                && list.ValueKind == JsonValueKind.Array
            )
                foreach (var item in list.EnumerateArray().Take(MaxFindings))
                {
                    if (item.ValueKind != JsonValueKind.Object)
                        continue;
                    var rule = Clean(StringOf(item, "rule"), MaxRuleLength);
                    var raise = StringOf(item, "verdict") switch
                    {
                        "ALLOW_WITH_CHANGES" => PolicyVerdict.AllowWithChanges,
                        "HOLD_FOR_OWNER" or "BLOCK" => PolicyVerdict.HoldForOwner,
                        _ => PolicyVerdict.Allow,
                    };
                    if (string.IsNullOrEmpty(rule) || raise == PolicyVerdict.Allow)
                        continue;
                    findings.Add(
                        new ClassifierFinding(
                            rule,
                            Clean(StringOf(item, "suggestion"), MaxSuggestionLength)
                                is { Length: > 0 } suggestion
                                ? suggestion
                                : null,
                            raise
                        )
                    );
                }
            return new ClassifierOutput(Clean(requestId, 128) ?? string.Empty, findings);
        }
        catch (JsonException)
        {
            throw new ClaimsClassifierUnavailableException();
        }
    }

    private static string? StringOf(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static string? Clean(string? text, int limit)
    {
        if (text is null)
            return null;
        var builder = new StringBuilder(Math.Min(text.Length, limit));
        foreach (var character in text)
        {
            if (builder.Length >= limit)
                break;
            builder.Append(char.IsControl(character) ? ' ' : character);
        }
        return builder.ToString().Trim();
    }
}

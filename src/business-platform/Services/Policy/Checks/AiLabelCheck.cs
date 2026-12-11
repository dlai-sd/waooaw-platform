// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1 (WC216-R013)
// Constitutional basis: C-048, C-049, C-059, C-062

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>ai.label</c>: AI-generated video and audio carry a visible label and metadata, and audio a spoken prefix (the stricter reading of FD-19).
/// The content lists its media as <c>media: [{type, aiGenerated, visibleLabel, aiMetadata, spokenPrefix}]</c>, set by the platform that made
/// the asset. The rule set names the types that need a label (<c>aiLabel.requiredFor</c>) and the wording (<c>aiLabel.labelText</c>,
/// <c>aiLabel.spokenPrefixText</c>). A missing label is <c>ALLOW_WITH_CHANGES</c>.
/// </summary>
public sealed class AiLabelCheck : IPolicyCheck
{
    public const string CheckId = "ai.label";

    public string Id => CheckId;
    public bool Dynamic => false;

    public Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        var generated = PolicyJson
            .Items(request.Content, "media")
            .Where(media => PolicyJson.Bool(media, "aiGenerated"))
            .ToArray();
        if (generated.Length == 0)
            return Task.FromResult(CheckOutcome.Pass(CheckId));

        var label = PolicyJson.Section(ruleSet.Body, "aiLabel");
        var required = PolicyJson.Strings(label, "requiredFor");
        if (required.Count == 0)
            return Task.FromResult(
                CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet)
            );

        var findings = new List<PolicyFinding>();
        var changes = new List<RequiredChange>();
        foreach (var media in generated)
        {
            var type = PolicyJson.String(media, "type") ?? string.Empty;
            if (!required.Contains(type, StringComparer.OrdinalIgnoreCase))
                continue;
            if (!PolicyJson.Bool(media, "visibleLabel"))
                Missing(
                    findings,
                    changes,
                    $"AI-generated {type} needs a visible label",
                    "ai_label_missing",
                    PolicyJson.String(label, "labelText")
                );
            if (!PolicyJson.Bool(media, "aiMetadata"))
                Missing(
                    findings,
                    changes,
                    $"AI-generated {type} needs the AI metadata flag",
                    "ai_metadata_missing",
                    PolicyJson.String(label, "metadataText")
                );
            if (PolicyRequests.Is(type, "audio") && !PolicyJson.Bool(media, "spokenPrefix"))
                Missing(
                    findings,
                    changes,
                    "AI-generated audio needs a spoken prefix",
                    "ai_spoken_prefix_missing",
                    PolicyJson.String(label, "spokenPrefixText")
                );
        }

        return Task.FromResult(
            findings.Count == 0
                ? CheckOutcome.Pass(CheckId)
                : new CheckOutcome(CheckId, PolicyVerdict.AllowWithChanges, findings, changes, [])
        );
    }

    private static void Missing(
        List<PolicyFinding> findings,
        List<RequiredChange> changes,
        string rule,
        string code,
        string? wording
    )
    {
        findings.Add(new PolicyFinding(CheckId, "fail", rule, wording, code));
        if (!string.IsNullOrEmpty(wording))
            changes.Add(new RequiredChange(string.Empty, wording));
    }
}

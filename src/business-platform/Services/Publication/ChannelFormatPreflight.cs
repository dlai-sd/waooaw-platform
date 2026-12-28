// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.4 (WC229-R045: the channel matrix is bound to source; publication refuses unsupported format, asset count or caption length before any provider call with a disclosed reason)
// Constitutional basis: C-049, C-059, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Publication;

public sealed record ChannelFormatRule(
    string Channel,
    IReadOnlyList<string> AssetKinds,
    int MaxAssets,
    int MaxCaptionCharacters,
    string Source,
    string Verification
);

public sealed record PublicationItem(
    string Channel,
    IReadOnlyList<string> AssetKinds,
    string Caption,
    string ItemDigest,
    string ApprovedDigest
);

public static class FormatRefusals
{
    public const string ChannelNotAdmitted = "CHANNEL_NOT_ADMITTED";
    public const string FormatUnsupported = "FORMAT_UNSUPPORTED";
    public const string AssetCountExceeded = "ASSET_COUNT_EXCEEDED";
    public const string CaptionTooLong = "CAPTION_TOO_LONG";
    public const string NoAssets = "NO_ASSETS";
    public const string ApprovalVersionMismatch = "APPROVAL_VERSION_MISMATCH";
}

public sealed record FormatVerdict(
    bool Passed,
    IReadOnlyList<string> Reasons,
    IReadOnlyList<string> Disclosures
);

/// <summary>
/// The format check before any provider call. It refuses an item whose channel is not admitted, whose asset kind or count the channel does not accept, whose caption is too long, or
/// whose approval was given for another version of the item (an approval is never reused for a changed item). It only restricts; it never edits an item and never approves.
/// </summary>
public sealed class ChannelFormatPreflight(
    IReadOnlyList<ChannelFormatRule> rules,
    IReadOnlyList<string> admittedChannels
)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public static ChannelFormatPreflight FromJson(string json)
    {
        using var document = JsonDocument.Parse(json);
        var root = document.RootElement;
        return new ChannelFormatPreflight(
            root.GetProperty("rules").Deserialize<List<ChannelFormatRule>>(Json)!,
            root.GetProperty("channels").Deserialize<List<string>>(Json)!
        );
    }

    /// <summary>The matrix is whole only when every admitted channel has exactly one rule, and every rule names an admitted channel and a source. Returns what is wrong, by closed reason.</summary>
    public IReadOnlyList<string> Integrity()
    {
        var problems = new List<string>();
        foreach (var rule in rules)
        {
            if (!admittedChannels.Contains(rule.Channel))
                problems.Add($"RULE_CHANNEL_NOT_ADMITTED:{rule.Channel}");
            if (string.IsNullOrWhiteSpace(rule.Source))
                problems.Add($"RULE_UNBOUND_TO_SOURCE:{rule.Channel}");
            if (rule.MaxAssets < 1 || rule.MaxCaptionCharacters < 1 || rule.AssetKinds.Count == 0)
                problems.Add($"RULE_INCOMPLETE:{rule.Channel}");
        }
        problems.AddRange(
            admittedChannels
                .Where(c => rules.Count(r => r.Channel == c) != 1)
                .Select(c => $"CHANNEL_WITHOUT_ONE_RULE:{c}")
        );
        return problems;
    }

    public FormatVerdict Check(PublicationItem item)
    {
        var reasons = new List<string>();
        var disclosures = new List<string>();
        if (item.ItemDigest != item.ApprovedDigest)
            reasons.Add(FormatRefusals.ApprovalVersionMismatch);
        var rule = rules.FirstOrDefault(r => r.Channel == item.Channel);
        if (rule is null || Integrity().Count > 0)
        {
            // An unknown channel, or a matrix that is not whole, never lets anything through.
            reasons.Add(FormatRefusals.ChannelNotAdmitted);
            return new FormatVerdict(false, reasons, disclosures);
        }
        if (item.AssetKinds.Count == 0 && string.IsNullOrWhiteSpace(item.Caption))
            reasons.Add(FormatRefusals.NoAssets);
        if (item.AssetKinds.Any(kind => !rule.AssetKinds.Contains(kind)))
            reasons.Add(FormatRefusals.FormatUnsupported);
        if (item.AssetKinds.Count > rule.MaxAssets)
            reasons.Add(FormatRefusals.AssetCountExceeded);
        if (item.Caption.Length > rule.MaxCaptionCharacters)
            reasons.Add(FormatRefusals.CaptionTooLong);
        if (rule.Verification != "VERIFIED")
            disclosures.Add("RULE_PENDING_SOURCE_CHECK");
        return new FormatVerdict(reasons.Count == 0, reasons, disclosures);
    }
}

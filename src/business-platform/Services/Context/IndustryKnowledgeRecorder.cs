// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R020 (B7: acquired industry knowledge is written only at the level its risk requires)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>An acquired claim as the Professional Runtime offers it for storage. The platform re-checks every condition; nothing is trusted because the runtime said so.</summary>
public sealed record IndustryKnowledgeClaim(
    string Key,
    string Text,
    string Quote,
    string SourceUrl,
    DateOnly RetrievedOn,
    string ClaimKind,
    string Risk,
    int VerificationLevel,
    string Support,
    string KnowledgeClass,
    IReadOnlyList<string> CorroboratedBy
);

public interface IIndustryKnowledgeRecorder
{
    /// <summary>Stores the claim as an <c>Observed</c> fact written by the platform in the relationship that asked, or refuses it with a code. Returns whether a fact was written.</summary>
    Task<bool> RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        IndustryKnowledgeClaim claim,
        CancellationToken ct
    );
}

/// <summary>
/// The write boundary for acquired industry knowledge. A claim that is not at the verification level its risk requires (1 for lower risk, 2 with a corroborating
/// source for higher risk), whose support is not established, that comes from anything but a public HTTPS page, that is dated in the future, or that is not
/// public industry knowledge is refused: it never becomes an established fact. It reuses the one fact writer (platform writer, <c>Observed</c> provenance) and the
/// existing store; it adds no table and no service, and it is scoped to one tenant and relationship.
/// </summary>
public sealed partial class IndustryKnowledgeRecorder(ContextFactWriter writer, TimeProvider clock)
    : IIndustryKnowledgeRecorder
{
    public const string KeyPrefix = "industry.";
    public const string PublicIndustry = "PUBLIC_INDUSTRY";
    public const int MaximumTextCharacters = 400;
    public const int MinimumTextCharacters = 6;

    [GeneratedRegex(@"^industry\.[a-z][a-z_]{2,29}\.[0-9a-f]{10}$")]
    private static partial Regex KeyPattern();

    [GeneratedRegex(@"^[A-Z][A-Z_]{2,29}$")]
    private static partial Regex KindPattern();

    [GeneratedRegex(@"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")]
    private static partial Regex Email();

    [GeneratedRegex(@"(?<![\w])\+?\d[\d\s\-()]{6,}\d(?![\w])")]
    private static partial Regex Phone();

    public async Task<bool> RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        IndustryKnowledgeClaim claim,
        CancellationToken ct
    )
    {
        var refusal = Refusal(claim);
        if (refusal is not null)
            throw new ContextRequestException(refusal);
        var host = new Uri(claim.SourceUrl).Host.ToLowerInvariant();
        var value = ValueOf(claim);
        return await writer.RecordAsync(
            ContextWriter.Platform,
            new ContextScope(tenantId, relationshipId),
            claim.Key,
            ContextProvenance.Observed,
            value,
            $"knowledge:{host}:{claim.Key[^10..]}",
            clock.GetUtcNow(),
            retentionDays: 365,
            ct: ct
        );
    }

    /// <summary>The value a stored claim carries; the same function builds what is written and what a replay is compared with.</summary>
    public static JsonElement ValueOf(IndustryKnowledgeClaim claim) =>
        JsonSerializer.SerializeToElement(
            new
            {
                text = claim.Text.Trim(),
                quote = claim.Quote.Trim(),
                sourceUrl = claim.SourceUrl,
                retrievedOn = claim.RetrievedOn.ToString("yyyy-MM-dd"),
                claimKind = claim.ClaimKind,
                risk = claim.Risk,
                verificationLevel = claim.VerificationLevel,
                support = claim.Support,
                knowledgeClass = claim.KnowledgeClass,
                corroboratedBy = claim.CorroboratedBy,
            }
        );

    /// <summary>The first condition the claim fails, as a code, or null when it may be stored.</summary>
    public string? Refusal(IndustryKnowledgeClaim claim)
    {
        if (
            !KeyPattern().IsMatch(claim.Key)
            || !claim.Key.StartsWith(KeyPrefix, StringComparison.Ordinal)
        )
            return "knowledge_key_invalid";
        if (claim.KnowledgeClass != PublicIndustry)
            return "knowledge_class_invalid";
        if (!KindPattern().IsMatch(claim.ClaimKind) || claim.Risk is not ("HIGHER" or "LOWER"))
            return "knowledge_kind_invalid";
        var text = string.Join(
            ' ',
            (claim.Text ?? "").Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries)
        );
        if (
            text.Length is < MinimumTextCharacters or > MaximumTextCharacters
            || string.IsNullOrWhiteSpace(claim.Quote)
            || claim.Quote.Length > MaximumTextCharacters
            || Email().IsMatch(text)
            || Phone().IsMatch(text)
        )
            return "knowledge_text_invalid";
        if (
            !Uri.TryCreate(claim.SourceUrl, UriKind.Absolute, out var uri)
            || uri.Scheme != Uri.UriSchemeHttps
            || !string.IsNullOrEmpty(uri.UserInfo)
            || !uri.IsDefaultPort
            || uri.HostNameType != UriHostNameType.Dns
        )
            return "knowledge_source_invalid";
        if (claim.RetrievedOn > DateOnly.FromDateTime(clock.GetUtcNow().UtcDateTime))
            return "knowledge_date_in_future";
        if (claim.Support != "SUPPORTED")
            return "knowledge_support_not_established";
        var required = claim.Risk == "HIGHER" ? 2 : 1;
        if (claim.VerificationLevel < required)
            return "knowledge_level_insufficient";
        if (
            claim.Risk == "HIGHER"
            && (claim.CorroboratedBy is null || claim.CorroboratedBy.Count == 0)
        )
            return "knowledge_corroboration_missing";
        return null;
    }
}

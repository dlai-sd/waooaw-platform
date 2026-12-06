// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R015 (one shared profile field list)
// Constitutional basis: C-048, C-049, C-059, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// One field the platform needs to know about a customer's business. The chat, the Our Business rows, the profile pages and the
/// progress count all read this one list, and the readiness of the business profile is decided from it.
/// </summary>
/// <param name="FieldId">Stable id; a profile line carries it as payload.fieldId.</param>
/// <param name="Label">What the customer sees on the row and what the chat asks about.</param>
/// <param name="Group">The profile page the line belongs to: business, audience, sources or brand.</param>
/// <param name="Required">A required field must have a confirmed line before the profile is ready.</param>
/// <param name="AgentRef">The agent's own induction requirement this field answers, so the chat's question and its answer meet here.</param>
/// <param name="AgentLabel">The words the agent uses when it asks about this field (lower case, as in its question).</param>
/// <param name="Sensitive">A sensitive field is asked only after its purpose is explained (D06).</param>
public sealed record ProfileField(
    string FieldId,
    string Label,
    string Group,
    bool Required,
    string? AgentRef = null,
    string? AgentLabel = null,
    bool Sensitive = false
);

public static class ProfileFieldCatalog
{
    public const string GroupBusiness = "business";
    public const string GroupAudience = "audience";
    public const string GroupSources = "sources";
    public const string GroupBrand = "brand";

    // Order matters: it is the order of the rows, and the chat asks the fields that have an AgentRef in this order.
    public static readonly IReadOnlyList<ProfileField> Fields =
    [
        new(
            "outcomes",
            "Business outcomes",
            GroupBusiness,
            true,
            "DMA-IND-002",
            "selected business outcomes"
        ),
        new("accountmode", "Account mode", GroupBusiness, true, "DMA-IND-003", "account mode"),
        new(
            "identity",
            "Business identity",
            GroupBusiness,
            true,
            "DMA-IND-004",
            "business identity"
        ),
        new(
            "domain",
            "Domain and specialization",
            GroupBusiness,
            true,
            "DMA-IND-005",
            "business domain"
        ),
        new("location", "Primary location", GroupBusiness, true, "DMA-IND-006", "primary location"),
        new(
            "customers",
            "Prospective customers",
            GroupAudience,
            true,
            "DMA-IND-007",
            "prospective customers"
        ),
        new(
            "aspiration",
            "Three-month aspiration",
            GroupBusiness,
            true,
            "DMA-IND-008",
            "three-month aspiration"
        ),
        new("offering", "Offering and pricing", GroupBusiness, true),
        new("legal", "Legal form, PAN and compliance", GroupBusiness, true, null, null, true),
        new("competition", "Competition", GroupAudience, false, "DMA-IND-013", "known competitors"),
        new("financials", "Financials", GroupBusiness, false),
        new("website", "Website", GroupSources, false, "DMA-IND-009", "website url"),
        new("frequency", "Posting frequency", GroupSources, false),
        new("adbudget", "Advertising budget", GroupSources, false),
        new(
            "measurement",
            "Measurement and outcome sources",
            GroupSources,
            false,
            "DMA-IND-017",
            "measurement and outcome sources"
        ),
        new(
            "brand",
            "Brand and approved claims",
            GroupBrand,
            false,
            "DMA-IND-014",
            "brand and approved claims"
        ),
        new(
            "assets",
            "Content assets and rights",
            GroupBrand,
            false,
            "DMA-IND-015",
            "content assets and rights"
        ),
        new(
            "language",
            "Language and communication preference",
            GroupBrand,
            false,
            "DMA-IND-016",
            "language and communication preference"
        ),
    ];

    public static ProfileField? ById(string? fieldId) =>
        fieldId is null ? null : Fields.FirstOrDefault(field => field.FieldId == fieldId);

    public static ProfileField? ByAgentRef(string? agentRef) =>
        agentRef is null ? null : Fields.FirstOrDefault(field => field.AgentRef == agentRef);

    /// <summary>The field an agent question was about, read from the words of its question ("Please tell me about your primary location.").</summary>
    public static ProfileField? ByAgentQuestion(string? text)
    {
        if (string.IsNullOrWhiteSpace(text))
            return null;
        var lower = text.ToLowerInvariant();
        return Fields.FirstOrDefault(field =>
            field.AgentLabel is not null
            && lower.Contains($"tell me about your {field.AgentLabel}.", StringComparison.Ordinal)
        );
    }

    /// <summary>Which field a profile line belongs to: its own field id, or the requirement the agent proposed it for.</summary>
    public static ProfileField? FieldOf(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object)
            return null;
        if (
            payload.TryGetProperty("fieldId", out var id)
            && id.ValueKind == JsonValueKind.String
            && ById(id.GetString()) is { } byId
        )
            return byId;
        return
            payload.TryGetProperty("requirementRef", out var reference)
            && reference.ValueKind == JsonValueKind.String
            ? ByAgentRef(reference.GetString())
            : null;
    }

    /// <summary>The payload a profile line carries for its field.</summary>
    public static JsonElement PayloadFor(ProfileField field) =>
        JsonSerializer.SerializeToElement(
            new
            {
                fieldId = field.FieldId,
                group = GroupLabel(field.Group),
                requirementRef = field.AgentRef,
            }
        );

    // The words the profile pages group by (the web matches them to its six pages).
    public static string GroupLabel(string group) =>
        group switch
        {
            GroupAudience => "Audience",
            GroupSources => "Sources",
            GroupBrand => "Brand",
            _ => "Business",
        };
}

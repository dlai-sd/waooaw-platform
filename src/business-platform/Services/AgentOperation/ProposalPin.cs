// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.4 (WC229-R031; version pins held, changed payloads reapproved)
// Constitutional basis: C-049, C-059, C-063, C-090

using System.Text.Json;
using System.Text.Json.Nodes;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// The version a proposal was produced under: the skill version and the digest of the payload schema the professional's own declaration pinned for its kind. The platform stamps
/// it beside the payload when the proposal is stored (the payload schemas allow no extra field, so the professional cannot supply it inside the payload and the stamp can never
/// collide with one). It changes nothing about the payload.
/// </summary>
public sealed record ProposalPin(string? SkillVersion, string SchemaDigest)
{
    public const string Key = "platformPin";

    /// <summary>The payload with its pin laid beside it; the payload itself when the proposal named no schema digest (an unpinned proposal stays unpinned, never defaulted).</summary>
    public static JsonElement Stamp(JsonElement payload, string? skillVersion, string? schemaDigest)
    {
        if (string.IsNullOrWhiteSpace(schemaDigest) || payload.ValueKind != JsonValueKind.Object)
            return payload;
        var node = JsonNode.Parse(payload.GetRawText())!.AsObject();
        node[Key] = new JsonObject
        {
            ["skillVersion"] = skillVersion,
            ["schemaDigest"] = schemaDigest,
        };
        return JsonSerializer.SerializeToElement(node);
    }

    public static ProposalPin? Read(JsonElement payload) =>
        payload.ValueKind == JsonValueKind.Object
        && payload.TryGetProperty(Key, out var pin)
        && pin.ValueKind == JsonValueKind.Object
        && pin.TryGetProperty("schemaDigest", out var digest)
        && digest.ValueKind == JsonValueKind.String
        && digest.GetString() is { Length: > 0 } text
            ? new ProposalPin(
                pin.TryGetProperty("skillVersion", out var version)
                && version.ValueKind == JsonValueKind.String
                    ? version.GetString()
                    : null,
                text
            )
            : null;
}

/// <summary>The payload schema digests the admitted professional currently declares for a proposal kind, or null when none are declared (then nothing is checked).</summary>
public interface ICurrentProposalSchemas
{
    IReadOnlySet<string>? DigestsFor(string kind);
}

/// <summary>Reads them from the declaration the professional shipped beside its contract (the skill manifest), through the existing declared-data mechanism.</summary>
public sealed class DeclaredProposalSchemas(DeclaredProfessionals declared)
    : ICurrentProposalSchemas
{
    private readonly Lazy<IReadOnlyDictionary<string, IReadOnlySet<string>>> digests = new(() =>
    {
        try
        {
            return declared.ProposalSchemaDigestsForAdmitted();
        }
        catch (Exception error)
            when (error is InvalidOperationException or IOException or JsonException)
        {
            // No single admitted professional, or an unreadable manifest: nothing is declared, so nothing is checked (unknown is never a change).
            return new Dictionary<string, IReadOnlySet<string>>();
        }
    });

    public IReadOnlySet<string>? DigestsFor(string kind) =>
        digests.Value.TryGetValue(kind, out var set) ? set : null;
}

// Implements: architecture/reference/components/dma-group-d-inference-build-pack.md §6 and §7 (PromptLayerRegistry, PromptComposer)
// Implements: adr/ADR-064-skill-unit-standard-and-catalogue-authority.md section 3 (layers L1 to L6) and section 4 (replay gate)
// Constitutional basis: C-023, C-059, C-062, C-063
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.PromptLayers;

/// <summary>A refusal with a stable code; <c>prompt_version_unknown</c> means no model call is made.</summary>
public sealed class PromptLayerException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public sealed record PromptLayer(
    Guid LayerId,
    string Layer,
    string Name,
    int Version,
    string Text,
    string TextDigest,
    string Status,
    string Owner
)
{
    public string Pin => $"{Name}@{Version}";
}

public sealed record ReplayReport(string ReportDigest, bool Passed);

public interface IPromptLayerStore
{
    Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct);
    Task<PromptLayer?> FindByIdAsync(Guid layerId, CancellationToken ct);
    Task<PromptLayer?> CurrentPublishedAsync(string layer, CancellationToken ct);
    Task<int> NextVersionAsync(string name, CancellationToken ct);
    Task AddDraftAsync(PromptLayer layer, CancellationToken ct);
    Task MarkPublishedAsync(Guid layerId, CancellationToken ct);
    Task MarkRetiredAsync(Guid layerId, CancellationToken ct);
    Task<ReplayReport?> LatestReplayAsync(Guid layerId, CancellationToken ct);
    Task AddReplayAsync(Guid layerId, ReplayReport report, CancellationToken ct);
}

/// <summary>The layers a call names. L1 and L2 are optional echoes: Business Platform chooses them and refuses a different value.</summary>
public sealed record PromptLayerPins(string? L1, string? L2, string L3, string L4);

public sealed record ComposedPrompt(string SystemPrompt, string PromptVersion, string PromptDigest);

public static partial class PromptLayerRules
{
    public const string Unknown = "prompt_version_unknown";
    public const string CredentialLooking = "prompt_layer_credential_refused";
    public const string ReplayNotPassed = "prompt_layer_replay_not_passed";
    public const string ConversationRoute = "conversation.route";
    public const string ConversationCompose = "conversation.compose";

    [GeneratedRegex(
        @"(?i)(bearer\s+[a-z0-9._~+/=-]{16,}|sk-[a-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|(api[_-]?key|secret|token|password)\s*[:=]\s*\S{6,}|providers/platform/\S+)"
    )]
    private static partial Regex CredentialPattern();

    public static bool LooksLikeACredential(string text) => CredentialPattern().IsMatch(text);

    public static string Digest(string text) =>
        "sha256:" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));

    public static (string Name, int Version) ParsePin(string pin)
    {
        var at = pin.LastIndexOf('@');
        if (at <= 0 || !int.TryParse(pin[(at + 1)..], out var version) || version < 1)
            throw new PromptLayerException(Unknown);
        return (pin[..at], version);
    }
}

/// <summary>
/// Composes the one sealed system prompt of a call from L1 and L2 (current published, chosen here), and L3 and L4 (pinned).
/// An unpinned, unknown or unpublished layer is refused with no model call; the digest changes when any layer version changes.
/// </summary>
public sealed class PromptComposer(IPromptLayerStore store)
{
    public async Task<ComposedPrompt> ComposeAsync(
        PromptLayerPins pins,
        CancellationToken ct,
        bool servePinnedRetired = false
    )
    {
        var l1 =
            await store.CurrentPublishedAsync("L1", ct)
            ?? throw new PromptLayerException(PromptLayerRules.Unknown);
        var l2 =
            await store.CurrentPublishedAsync("L2", ct)
            ?? throw new PromptLayerException(PromptLayerRules.Unknown);
        // A skill image cannot pin a weaker house rule: an echo that differs is refused (GD-R014).
        if (
            (pins.L1 is not null && pins.L1 != l1.Pin) || (pins.L2 is not null && pins.L2 != l2.Pin)
        )
            throw new PromptLayerException(PromptLayerRules.Unknown);
        var l3 = await PinnedAsync(pins.L3, "L3", servePinnedRetired, ct);
        var l4 = await PinnedAsync(pins.L4, "L4", servePinnedRetired, ct);
        var layers = new[] { l1, l2, l3, l4 };
        var text = string.Join("\n\n", layers.Select(layer => layer.Text));
        return new ComposedPrompt(
            text,
            string.Join(",", layers.Select(layer => layer.Pin)),
            PromptLayerRules.Digest(text)
        );
    }

    /// <summary>The conversation layer: L4 is <c>conversation.route@v</c> or <c>conversation.compose@v</c> from the pinned conversation layer version.</summary>
    public Task<ComposedPrompt> ComposeConversationAsync(
        string purpose,
        int conversationLayerVersion,
        string domainLayerPin,
        CancellationToken ct
    )
    {
        var name = purpose switch
        {
            "ROUTE" => PromptLayerRules.ConversationRoute,
            "COMPOSE" => PromptLayerRules.ConversationCompose,
            _ => throw new PromptLayerException(PromptLayerRules.Unknown),
        };
        return ComposeAsync(
            new PromptLayerPins(null, null, domainLayerPin, $"{name}@{conversationLayerVersion}"),
            ct
        );
    }

    /// <summary>A retired version is still served to an engagement that pinned it, until that engagement is upgraded (SD-24); never to a new pin.</summary>
    private async Task<PromptLayer> PinnedAsync(
        string pin,
        string layer,
        bool servePinnedRetired,
        CancellationToken ct
    )
    {
        var (name, version) = PromptLayerRules.ParsePin(pin);
        var found = await store.FindAsync(name, version, ct);
        if (
            found is null
            || found.Layer != layer
            || (found.Status != "PUBLISHED" && !(servePinnedRetired && found.Status == "RETIRED"))
        )
            throw new PromptLayerException(PromptLayerRules.Unknown);
        return found;
    }
}

/// <summary>Publish, retire and release. The Founder-only rule is enforced by the controller that calls this service.</summary>
public sealed class PromptLayerService(IPromptLayerStore store)
{
    public async Task<PromptLayer> DraftAsync(
        string layer,
        string name,
        string text,
        string owner,
        CancellationToken ct
    )
    {
        if (PromptLayerRules.LooksLikeACredential(text))
            throw new PromptLayerException(PromptLayerRules.CredentialLooking);
        var version = await store.NextVersionAsync(name, ct);
        var created = new PromptLayer(
            Guid.NewGuid(),
            layer,
            name,
            version,
            text,
            PromptLayerRules.Digest(text),
            "DRAFT",
            owner
        );
        await store.AddDraftAsync(created, ct);
        return created;
    }

    /// <summary>
    /// A layer is published only after its replay set passed (ADR-064 section 4). The conversation layers and every L1 and L2
    /// change are gated the same way; a failing report blocks the publish and nothing moves.
    /// </summary>
    public async Task<PromptLayer> PublishAsync(
        Guid layerId,
        ReplayReport report,
        CancellationToken ct
    )
    {
        if (!report.Passed)
            throw new PromptLayerException(PromptLayerRules.ReplayNotPassed);
        await store.AddReplayAsync(layerId, report, ct);
        await store.MarkPublishedAsync(layerId, ct);
        return (await store.FindByIdAsync(layerId, ct))!;
    }

    public Task RetireAsync(Guid layerId, CancellationToken ct) =>
        store.MarkRetiredAsync(layerId, ct);
}

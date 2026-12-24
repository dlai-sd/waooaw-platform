// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-24
// Constitutional basis: C-059 (Implementation Traceability)
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.Binding;

/// <summary>The context schema a relationship is served: the context kinds and the entry shape version, so a new kind changes the pin.</summary>
public static class ContextSchemaPin
{
    public const string EntrySchemaVersion = "ctx-v1";

    public static string Current() =>
        $"{EntrySchemaVersion}:{Sha256Hex(string.Join(',', ContextKinds.All.Order(StringComparer.Ordinal)))}";

    private static string Sha256Hex(string text) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
}

/// <summary>
/// Pins from what the platform itself serves: the house layers (L1, L2) and the skill layers (L4) BP composes for its own passes, each
/// each only when current and published; the planner's model profile; and the context schema. L3 domain layers are named by the admitted
/// skill manifest, not here: <see cref="AdmittedSkillLayerPinSource"/> pins them.
/// </summary>
public sealed class PlatformHirePinSource(IPromptLayerStore layers) : IHirePinSource
{
    public static readonly string ModelProfileId =
        $"{TrialModelPassService.ModelPolicyRef}@{TrialModelPassService.ModelPolicyVersion}";

    private static readonly string[] SkillLayerNames =
    [
        TrialModelPassService.LayerName,
        TrialModelPassService.ReaderLayerName,
    ];

    public async Task<IReadOnlyList<PinInput>> CollectAsync(
        HirePinContext context,
        EmploymentRelationshipDbContext db,
        CancellationToken ct
    )
    {
        var pins = new List<PinInput>();
        foreach (var layer in new[] { "L1", "L2" })
            if (await layers.CurrentPublishedAsync(layer, ct) is { } current)
                pins.Add(new PinInput(PinElements.PromptLayer, current.Pin, current.TextDigest));
        foreach (var name in SkillLayerNames)
        {
            var latest = await layers.NextVersionAsync(name, ct) - 1;
            if (
                latest > 0
                && await layers.FindAsync(name, latest, ct)
                    is { Layer: "L4", Status: "PUBLISHED" } skill
            )
                pins.Add(new PinInput(PinElements.PromptLayer, skill.Pin, skill.TextDigest));
        }

        pins.Add(
            new PinInput(
                PinElements.ModelProfile,
                ModelProfileId,
                PromptLayerRules.Digest(ModelProfileId)
            )
        );
        var schema = ContextSchemaPin.Current();
        pins.Add(new PinInput(PinElements.ContextSchema, schema, PromptLayerRules.Digest(schema)));
        return pins;
    }
}

/// <summary>
/// The L3 domain layers the admitted skill manifest declares (<c>l3Layer</c>: name and integer version per skill). Each is resolved in the
/// layer store and pinned by its published version and text digest. A layer that is not published, or a skill that declares none, adds no
/// pin, so the binding names the missing element rather than inventing one. A retired layer is never pinned to a new engagement; an
/// engagement that already pinned it keeps being served it (see <c>PromptComposer</c>).
/// </summary>
public sealed class AdmittedSkillLayerPinSource(IPromptLayerStore layers) : IHirePinSource
{
    public async Task<IReadOnlyList<PinInput>> CollectAsync(
        HirePinContext context,
        EmploymentRelationshipDbContext db,
        CancellationToken ct
    )
    {
        var content = await EmploymentPinWriter.AdmissionContentJsonAsync(
            db,
            context.TenantId,
            context.AdmissionId,
            ct
        );
        if (content is null)
            return [];
        using var document = JsonDocument.Parse(content);
        var pins = new List<PinInput>();
        foreach (var (name, version) in DeclaredLayersOf(document.RootElement))
            if (
                await layers.FindAsync(name, version, ct) is
                { Layer: "L3", Status: "PUBLISHED" } layer
            )
                pins.Add(new PinInput(PinElements.PromptLayer, layer.Pin, layer.TextDigest));
        return pins;
    }

    public static IReadOnlyList<(string Name, int Version)> DeclaredLayersOf(JsonElement content)
    {
        if (
            content.ValueKind != JsonValueKind.Object
            || !content.TryGetProperty("skillManifest", out var skills)
            || skills.ValueKind != JsonValueKind.Array
        )
            return [];
        var declared = new SortedSet<(string, int)>();
        foreach (var layer in skills.EnumerateArray().Select(L3LayerOf).Where(l => l is not null))
            declared.Add(layer!.Value);
        return [.. declared];
    }

    private static (string Name, int Version)? L3LayerOf(JsonElement skill)
    {
        if (
            skill.ValueKind == JsonValueKind.Object
            && skill.TryGetProperty("l3Layer", out var layer)
            && layer.ValueKind == JsonValueKind.Object
            && layer.TryGetProperty("name", out var name)
            && name.ValueKind == JsonValueKind.String
            && !string.IsNullOrWhiteSpace(name.GetString())
            && layer.TryGetProperty("version", out var version)
            && version.TryGetInt32(out var number)
            && number >= 1
        )
            return (name.GetString()!, number);
        return null;
    }
}

/// <summary>The price version the customer accepted at hire: the quote version locked on the acquisition intent. No quote, no pin.</summary>
public sealed class AcquisitionQuoteCostPolicyPinSource : IHirePinSource
{
    public async Task<IReadOnlyList<PinInput>> CollectAsync(
        HirePinContext context,
        EmploymentRelationshipDbContext db,
        CancellationToken ct
    )
    {
        if (context.AcquisitionIntentId is not { } intentId)
            return [];
        var version = await db
            .AcquisitionIntents.AsNoTracking()
            .Where(intent =>
                intent.AcquisitionIntentId == intentId && intent.TenantId == context.TenantId
            )
            .Select(intent => intent.QuoteVersion)
            .SingleOrDefaultAsync(ct);
        return string.IsNullOrWhiteSpace(version)
            ? []
            : [new PinInput(PinElements.CostPolicy, $"hire-quote-v1:{version}", null)];
    }
}

/// <summary>Stands in for a source whose dependencies are not registered in this deployment; it contributes nothing.</summary>
public sealed class NoHirePinSource : IHirePinSource
{
    public Task<IReadOnlyList<PinInput>> CollectAsync(
        HirePinContext context,
        EmploymentRelationshipDbContext db,
        CancellationToken ct
    ) => Task.FromResult<IReadOnlyList<PinInput>>([]);
}

/// <summary>
/// The domain blocks the admitted experience declaration lists, read leniently from the admitted manifest the workspace already reads.
/// A block's own digest is used when it carries one; an older block without one is pinned by the canonical digest of its JSON.
/// </summary>
public sealed partial class ExperienceDomainBlockPinSource(
    IAdmittedExperienceManifestSource manifests,
    IOptions<EmploymentWorkspaceOptions> workspace
) : IHirePinSource
{
    [GeneratedRegex("^sha256:[0-9a-f]{64}$")]
    private static partial Regex DigestPattern();

    public async Task<IReadOnlyList<PinInput>> CollectAsync(
        HirePinContext context,
        EmploymentRelationshipDbContext db,
        CancellationToken ct
    )
    {
        var binding = workspace.Value.ResolveBinding(
            context.ProfessionalType,
            context.ProfessionalVersion
        );
        if (binding is null)
            return [];
        var read = await manifests.ReadOutcomeAsync(
            new AdmittedManifestRequest(
                context.ProfessionalType,
                context.ProfessionalVersion,
                binding.ManifestVersion,
                context.ParticipantId.ToString(),
                RelationshipRoleCodec.ToDatabase(RelationshipParticipantRole.Employer),
                context.TenantId,
                context.RelationshipId,
                Guid.NewGuid().ToString("D")
            ),
            ct
        );
        return read.Document is { } document ? DomainBlockPinsOf(document.RootElement) : [];
    }

    public static IReadOnlyList<PinInput> DomainBlockPinsOf(JsonElement manifest)
    {
        if (
            manifest.ValueKind != JsonValueKind.Object
            || !manifest.TryGetProperty("experience", out var section)
            || section.ValueKind != JsonValueKind.Object
            || !section.TryGetProperty("domainBlocks", out var blocks)
            || blocks.ValueKind != JsonValueKind.Array
        )
            return [];
        var pins = new List<PinInput>();
        foreach (var block in blocks.EnumerateArray())
        {
            if (
                block.ValueKind != JsonValueKind.Object
                || !block.TryGetProperty("blockId", out var id)
                || id.ValueKind != JsonValueKind.String
                || string.IsNullOrWhiteSpace(id.GetString())
            )
                continue;
            var version =
                block.TryGetProperty("version", out var raw)
                && raw.ValueKind == JsonValueKind.Number
                    ? raw.GetRawText()
                : block.TryGetProperty("version", out raw) && raw.ValueKind == JsonValueKind.String
                    ? raw.GetString()!
                : "0";
            var declared =
                block.TryGetProperty("digest", out var digest)
                && digest.ValueKind == JsonValueKind.String
                && DigestPattern().IsMatch(digest.GetString()!)
                    ? digest.GetString()!
                    : AgentAdmissionCanonicalizer.Digest(block);
            pins.Add(
                new PinInput(PinElements.DomainBlock, $"{id.GetString()}@{version}", declared)
            );
        }

        return pins;
    }
}

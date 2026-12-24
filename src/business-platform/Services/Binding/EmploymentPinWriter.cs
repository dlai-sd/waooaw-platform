// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-24
// Constitutional basis: C-059 (Implementation Traceability)
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Binding;

public sealed class EmploymentRelationshipPin
{
    public Guid PinId { get; init; } = Guid.NewGuid();
    public Guid TenantId { get; init; }
    public Guid RelationshipId { get; init; }
    public Guid PinSetId { get; init; }
    public string Element { get; init; } = string.Empty;
    public string Ref { get; init; } = string.Empty;
    public string? Digest { get; init; }
    public DateTimeOffset PinnedAt { get; init; } = DateTimeOffset.UtcNow;
    public string Source { get; init; } = PinSources.Hire;
}

public static class EmploymentPinModelConfiguration
{
    public static void Configure(ModelBuilder modelBuilder) =>
        modelBuilder.Entity<EmploymentRelationshipPin>(entity =>
        {
            entity.ToTable("employment_relationship_pins", "business");
            entity.HasKey(value => value.PinId);
            entity.Property(value => value.PinId).HasColumnName("pin_id");
            entity.Property(value => value.TenantId).HasColumnName("tenant_id");
            entity.Property(value => value.RelationshipId).HasColumnName("relationship_id");
            entity.Property(value => value.PinSetId).HasColumnName("pin_set_id");
            entity.Property(value => value.Element).HasColumnName("element");
            entity.Property(value => value.Ref).HasColumnName("ref");
            entity.Property(value => value.Digest).HasColumnName("digest");
            entity.Property(value => value.PinnedAt).HasColumnName("pinned_at");
            entity.Property(value => value.Source).HasColumnName("source");
            entity
                .HasOne<EmploymentRelationship>()
                .WithMany()
                .HasForeignKey(value => new { value.TenantId, value.RelationshipId })
                .HasPrincipalKey(value => new { value.TenantId, value.RelationshipId })
                .OnDelete(DeleteBehavior.Restrict);
        });
}

/// <summary>What a hire pin source needs to know about the hire being written. Synthetic identifiers only; no customer data.</summary>
public sealed record HirePinContext(
    Guid TenantId,
    Guid RelationshipId,
    Guid AdmissionId,
    Guid ParticipantId,
    Guid? AcquisitionIntentId,
    string ProfessionalType,
    string ProfessionalVersion
);

/// <summary>Where some of the pins that are not in the admission come from at hire. A source that has nothing returns nothing.</summary>
public interface IHirePinSource
{
    Task<IReadOnlyList<PinInput>> CollectAsync(
        HirePinContext context,
        EmploymentRelationshipDbContext db,
        CancellationToken ct
    );
}

public interface IEmploymentPinWriter
{
    /// <summary>
    /// Adds the HIRE pins to the hire's own context so they are saved in the same transaction as the relationship. Only elements that
    /// have a source are staged; nothing is invented.
    /// </summary>
    Task StageHirePinsAsync(
        EmploymentRelationshipDbContext db,
        HirePinContext context,
        CancellationToken ct
    );
}

public sealed class EmploymentPinWriter(
    IEnumerable<IHirePinSource> sources,
    TimeProvider? clock = null
) : IEmploymentPinWriter
{
    public async Task StageHirePinsAsync(
        EmploymentRelationshipDbContext db,
        HirePinContext context,
        CancellationToken ct
    )
    {
        var pins = new List<PinInput>();
        foreach (var source in sources)
        {
            try
            {
                pins.AddRange(await source.CollectAsync(context, db, ct));
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                // A source that cannot answer contributes no pin; the missing element is then named on the binding.
            }
        }

        var registry = await ToolRegistryPinAsync(db, context.TenantId, context.AdmissionId, ct);
        if (registry is not null)
            pins.Add(registry);
        var pinnedAt = (clock ?? TimeProvider.System).GetUtcNow();
        var setId = Guid.NewGuid();
        foreach (var pin in pins.DistinctBy(pin => (pin.Element, pin.Ref)))
            db.Set<EmploymentRelationshipPin>()
                .Add(
                    new EmploymentRelationshipPin
                    {
                        TenantId = context.TenantId,
                        RelationshipId = context.RelationshipId,
                        PinSetId = setId,
                        Element = pin.Element,
                        Ref = pin.Ref,
                        Digest = pin.Digest,
                        PinnedAt = pinnedAt,
                        Source = PinSources.Hire,
                    }
                );
    }

    /// <summary>
    /// The admission digest covers the whole admission content, which has no tool registry of its own; the tools its skills declare are the
    /// registry the engagement can use, so their digest is pinned separately.
    /// </summary>
    internal static async Task<PinInput?> ToolRegistryPinAsync(
        EmploymentRelationshipDbContext db,
        Guid tenantId,
        Guid admissionId,
        CancellationToken ct
    )
    {
        var content = await AdmissionContentJsonAsync(db, tenantId, admissionId, ct);
        return content is null ? null : ToolRegistryPinOf(content);
    }

    /// <summary>The current revision's admission content, the document the admitted skill manifest sits in.</summary>
    internal static Task<string?> AdmissionContentJsonAsync(
        EmploymentRelationshipDbContext db,
        Guid tenantId,
        Guid admissionId,
        CancellationToken ct
    ) =>
        db
            .AgentAdmissions.AsNoTracking()
            .Where(admission =>
                admission.TenantId == tenantId && admission.AdmissionId == admissionId
            )
            .Join(
                db.AgentAdmissionRevisions.AsNoTracking(),
                admission => new
                {
                    admission.TenantId,
                    admission.AdmissionId,
                    Revision = admission.CurrentRevision,
                },
                revision => new
                {
                    revision.TenantId,
                    revision.AdmissionId,
                    revision.Revision,
                },
                (admission, revision) => (string?)revision.AdmissionContentJson
            )
            .SingleOrDefaultAsync(ct);

    public static PinInput? ToolRegistryPinOf(string admissionContentJson)
    {
        using var document = JsonDocument.Parse(admissionContentJson);
        if (
            !document.RootElement.TryGetProperty("skillManifest", out var skills)
            || skills.ValueKind != JsonValueKind.Array
        )
            return null;
        var declared = new SortedDictionary<string, JsonElement>(StringComparer.Ordinal);
        foreach (var skill in skills.EnumerateArray())
        {
            if (
                skill.TryGetProperty("skillId", out var id)
                && id.ValueKind == JsonValueKind.String
                && skill.TryGetProperty("tools", out var tools)
                && tools.ValueKind == JsonValueKind.Array
                && tools.GetArrayLength() > 0
            )
                declared[id.GetString()!] = tools.Clone();
        }

        if (declared.Count == 0)
            return null;
        var registry = JsonSerializer.SerializeToElement(
            declared.Select(pair => new { skillId = pair.Key, tools = pair.Value })
        );
        return new PinInput(
            PinElements.ToolRegistry,
            "skillManifest.tools",
            AgentAdmissionCanonicalizer.Digest(registry)
        );
    }
}

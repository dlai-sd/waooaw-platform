// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md SD-24 (dispatch envelope: skills held by the Founder kill switch)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.TrialPass;

namespace Waooaw.BusinessPlatform.Services.Context;

public sealed record HeldSkill(
    string SkillId,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? SkillVersion = null
);

/// <summary>Skills of a professional type and version other than the mandate's own that the kill switch should be asked about. Throws when they cannot be read.</summary>
public interface IHeldSkillCandidates
{
    Task<IReadOnlyList<HeldSkill>> ForAsync(OperationalMandateV1 mandate, CancellationToken ct);
}

/// <summary>Every skill of the admitted professional version of the relationship: the <c>skillManifest</c> of its current admission revision.</summary>
public sealed class AdmittedSkillCandidates(
    IDbContextFactory<EmploymentRelationshipDbContext> contexts
) : IHeldSkillCandidates
{
    public async Task<IReadOnlyList<HeldSkill>> ForAsync(
        OperationalMandateV1 mandate,
        CancellationToken ct
    )
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        var admissionId = await db
            .EmploymentRelationships.AsNoTracking()
            .Where(row =>
                row.TenantId == mandate.TenantId && row.RelationshipId == mandate.RelationshipId
            )
            .Select(row => row.ProfessionalAdmissionId)
            .SingleOrDefaultAsync(ct);
        if (admissionId is null)
            return [];
        var content = await db
            .AgentAdmissions.AsNoTracking()
            .Where(admission =>
                admission.TenantId == mandate.TenantId && admission.AdmissionId == admissionId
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
                (admission, revision) => revision.AdmissionContentJson
            )
            .SingleOrDefaultAsync(ct);
        return content is null
            ? throw new InvalidOperationException("ADMISSION_UNREADABLE")
            : Parse(content);
    }

    public static IReadOnlyList<HeldSkill> Parse(string admissionContentJson)
    {
        using var document = JsonDocument.Parse(admissionContentJson);
        if (
            !document.RootElement.TryGetProperty("skillManifest", out var skills)
            || skills.ValueKind != JsonValueKind.Array
        )
            throw new InvalidOperationException("ADMISSION_UNREADABLE");
        return skills
            .EnumerateArray()
            .Where(skill =>
                skill.TryGetProperty("skillId", out var id) && id.ValueKind == JsonValueKind.String
            )
            .Select(skill => new HeldSkill(
                skill.GetProperty("skillId").GetString()!,
                skill.TryGetProperty("skillVersion", out var version)
                && version.ValueKind == JsonValueKind.String
                    ? version.GetString()
                    : null
            ))
            .ToArray();
    }
}

/// <summary><c>Skills</c> is null when nothing is to be said; <c>Unavailable</c> means the kill switch could not be read and the runtime must fail closed.</summary>
public sealed record HeldSkillsResult(
    IReadOnlyList<HeldSkill>? Skills,
    bool Unavailable,
    DateTimeOffset? At = null
);

public interface IHeldSkillsReader
{
    Task<HeldSkillsResult> ReadAsync(OperationalMandateV1 mandate, CancellationToken ct);
}

/// <summary>Reads the Founder's per-skill kill switch with the platform's own authority, only while the professional's loop switch is on.</summary>
public sealed class HeldSkillsReader(
    KillSwitchService killSwitch,
    IConfiguration configuration,
    IHeldSkillCandidates? candidates = null,
    TimeProvider? clock = null
) : IHeldSkillsReader
{
    public const int MaximumSkills = 64;
    public const int Parallelism = 4;

    public async Task<HeldSkillsResult> ReadAsync(
        OperationalMandateV1 mandate,
        CancellationToken ct
    )
    {
        if (!ProfessionalLoopSwitches.On(configuration, mandate.ProfessionalType))
            return new HeldSkillsResult(null, false);
        try
        {
            var asked = new List<HeldSkill> { new(mandate.SkillId, mandate.SkillVersion) };
            if (candidates is not null)
                asked.AddRange(await candidates.ForAsync(mandate, ct));
            var distinct = asked.DistinctBy(item => (item.SkillId, item.SkillVersion)).ToArray();
            // More skills than the bound is a failure to answer, never a silently shorter list.
            if (distinct.Length > MaximumSkills)
                throw new InvalidOperationException("TOO_MANY_SKILLS");
            using var gate = new SemaphoreSlim(Parallelism);
            var answers = await Task.WhenAll(
                distinct.Select(async skill =>
                {
                    await gate.WaitAsync(ct);
                    try
                    {
                        return await killSwitch.HeldAsync(
                            skill.SkillId,
                            mandate.RelationshipId,
                            ct
                        );
                    }
                    finally
                    {
                        gate.Release();
                    }
                })
            );
            return new HeldSkillsResult(
                distinct.Where((_, index) => answers[index]).ToList(),
                false,
                (clock ?? TimeProvider.System).GetUtcNow()
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            return new HeldSkillsResult(null, true, (clock ?? TimeProvider.System).GetUtcNow());
        }
    }
}

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005, EA-1 gate G1)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>What the platform already holds about one admitted skill of the relationship, stated in the dispatch envelope. It is a projection of existing records, not a decision.</summary>
public sealed record SkillAuthorityStatement(
    string SkillId,
    string SkillVersion,
    string AuthorityState,
    IReadOnlyList<string> PermittedActions,
    IReadOnlyList<string> Exclusions
);

public interface ISkillAuthorityReader
{
    /// <summary>Null when nothing can be stated (the runtime then treats every skill other than the mandate's own as not granted).</summary>
    Task<IReadOnlyList<SkillAuthorityStatement>?> ReadAsync(
        OperationalMandateV1 mandate,
        CancellationToken ct
    );
}

/// <summary>
/// The per-skill authority the mandate resolver already applies, stated for every accepted skill of the relationship: the accepted configuration's
/// authority state (GRANTED or CONSTRAINED, applicable, goal-bound, at the bound runtime version), the skill's own constitutional actions from the
/// admission manifest, and the exclusions every mandate carries. No constitutional decision, mandate or storage is created.
/// </summary>
public sealed class SkillAuthorityReader(
    IDbContextFactory<EmploymentRelationshipDbContext> contexts
) : ISkillAuthorityReader
{
    public const string NotGranted = "NOT_GRANTED";
    public const string UndeclaredAction = "UNDECLARED_ACTION";

    public async Task<IReadOnlyList<SkillAuthorityStatement>?> ReadAsync(
        OperationalMandateV1 mandate,
        CancellationToken ct
    )
    {
        try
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
                return null;
            var manifest = await db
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
            if (manifest is null)
                return null;
            var accepted = await db
                .RelationshipSkillConfigurations.AsNoTracking()
                .Where(value =>
                    value.TenantId == mandate.TenantId
                    && value.RelationshipId == mandate.RelationshipId
                    && value.Status == "ACCEPTED"
                )
                .ToListAsync(ct);
            var bound = await db
                .AgentSkillRuntimeBindings.AsNoTracking()
                .Where(value =>
                    value.TenantId == mandate.TenantId
                    && value.AdmissionId == admissionId
                    && value.SupersededAt == null
                )
                .Select(value => new { value.SkillId, value.SkillVersion })
                .ToListAsync(ct);
            return Project(
                accepted,
                bound.Select(value => (value.SkillId, value.SkillVersion)).ToHashSet(),
                manifest
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            return null;
        }
    }

    /// <summary>A skill is granted only when the resolver would accept it: applicable, goal-bound, GRANTED or CONSTRAINED, at the version the runtime binding holds. Every other accepted skill is stated NOT_GRANTED.</summary>
    public static IReadOnlyList<SkillAuthorityStatement> Project(
        IEnumerable<RelationshipSkillConfiguration> accepted,
        ISet<(string SkillId, string SkillVersion)> runtimeBound,
        string admissionContentJson
    )
    {
        using var document = JsonDocument.Parse(admissionContentJson);
        if (
            !document.RootElement.TryGetProperty("skillManifest", out var skills)
            || skills.ValueKind != JsonValueKind.Array
        )
            throw new InvalidOperationException("ADMISSION_UNREADABLE");
        var declared = new Dictionary<(string, string), string[]>();
        foreach (var skill in skills.EnumerateArray())
        {
            if (
                !skill.TryGetProperty("skillId", out var id)
                || !skill.TryGetProperty("skillVersion", out var version)
                || id.ValueKind != JsonValueKind.String
                || version.ValueKind != JsonValueKind.String
            )
                continue;
            declared[(id.GetString()!, version.GetString()!)] =
                skill.TryGetProperty("constitutionalActions", out var actions)
                && actions.ValueKind == JsonValueKind.Array
                    ? actions
                        .EnumerateArray()
                        .Where(value => value.ValueKind == JsonValueKind.String)
                        .Select(value => value.GetString()!)
                        .ToArray()
                    : [];
        }

        return accepted
            .Where(value => declared.ContainsKey((value.SkillId, value.SkillVersion)))
            .OrderBy(value => value.SkillId, StringComparer.Ordinal)
            .Select(value =>
            {
                var granted =
                    value.Applicability == "APPLICABLE"
                    && value.GoalId.HasValue
                    && (value.AuthorityState is "GRANTED" or "CONSTRAINED")
                    && runtimeBound.Contains((value.SkillId, value.SkillVersion));
                return new SkillAuthorityStatement(
                    value.SkillId,
                    value.SkillVersion,
                    granted ? value.AuthorityState : NotGranted,
                    declared[(value.SkillId, value.SkillVersion)],
                    [UndeclaredAction]
                );
            })
            .ToArray();
    }
}

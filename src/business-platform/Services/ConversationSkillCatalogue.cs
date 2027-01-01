// Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md C.2, C.3
// Implements: architecture/reference/conversational-employment-workspace.md §9B.3
// Constitutional basis: C-023, C-049, C-059, C-063, ADR-059

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services;

public static class ConversationSkillBasis
{
    public const string CustomerAccepted = "CUSTOMER_ACCEPTED";
    public const string TrialAdvisoryDefault = "TRIAL_ADVISORY_DEFAULT";
    public const string HireAdvisoryDefault = "HIRE_ADVISORY_DEFAULT";
}

/// <summary>Stable, privacy-safe reasons a conversation skill is not available (never a value, never a secret).</summary>
public static class ConversationSkillReason
{
    public const string NoAcceptedSkill = "NO_ACCEPTED_SKILL";
    public const string NotTrialActive = "NOT_TRIAL_ACTIVE";
    public const string NotHireActive = "NOT_HIRE_ACTIVE";
    public const string TrialBindingStillOpen = "TRIAL_BINDING_STILL_OPEN";
    public const string RelationshipStopped = "RELATIONSHIP_STOPPED";
    public const string TrialBindingInactive = "TRIAL_BINDING_INACTIVE";
    public const string TrialExpired = "TRIAL_EXPIRED";
    public const string AdmissionUnavailable = "ADMISSION_UNAVAILABLE";
    public const string ManifestNotBound = "MANIFEST_NOT_BOUND";
    public const string ManifestUnavailable = "MANIFEST_UNAVAILABLE";
    public const string ManifestIdentityMismatch = "MANIFEST_IDENTITY_MISMATCH";
    public const string NoInductionSkillDeclared = "NO_INDUCTION_SKILL_DECLARED";
    public const string SkillNotAdmitted = "SKILL_NOT_ADMITTED";
    public const string SkillNotBound = "SKILL_NOT_BOUND";
    public const string SkillVersionAmbiguous = "SKILL_VERSION_AMBIGUOUS";
    public const string SkillDeclaresTool = "SKILL_DECLARES_TOOL";
    public const string SkillToolsUndeclared = "SKILL_TOOLS_UNDECLARED";
    public const string SkillHasConversationOperation = "SKILL_HAS_CONVERSATION_OPERATION";
    public const string ConsequenceMapUndeclared = "CONSEQUENCE_MAP_UNDECLARED";
    public const string ConsequenceMapMismatch = "CONSEQUENCE_MAP_MISMATCH";
    public const string ActionNotAdvisory = "ACTION_NOT_ADVISORY";
}

public sealed record ConversationSkill(string SkillId, string SkillVersion, string Basis);

public sealed record ConversationSkillSet(
    IReadOnlyList<ConversationSkill> Skills,
    string? ReasonCode
);

public sealed record TrialConversationSkill(
    string SkillId,
    string SkillVersion,
    IReadOnlyList<string> AdvisoryActions
);

public sealed record TrialSkillDerivation(
    IReadOnlyList<TrialConversationSkill> Skills,
    string? ReasonCode
);

internal sealed record TrialLifecycle(string? ReasonCode, Guid BindingId);

internal sealed record TrialSkillEvaluation(
    TrialConversationSkill? Skill,
    string? ReasonCode,
    string? ConsequenceMapDigest
);

/// <summary>
/// The one rule for which skills a conversation message may name, for every channel (ADR-052, ADR-059 C.3).
/// A Trial conversation skill is derived, never stored as an acceptance, and fails closed on any unknown.
/// </summary>
public sealed class ConversationSkillCatalogue(
    IAdmittedExperienceManifestSource manifests,
    IOptions<EmploymentWorkspaceOptions> workspaceOptions
)
{
    public const string InductionTriggerPrefix = "ON_INDUCTION";

    /// <summary>
    /// The constitutional actions the admitted Decision Consequence Map classifies as informational: they present a
    /// proposal or report for the customer to decide on and have no external effect and no spend. Any other action,
    /// and any action not listed here, is unknown and is never advisory.
    /// </summary>
    internal static readonly IReadOnlySet<string> AdvisoryActions = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        "PRESENT_PROFILE_PROPOSAL",
        "PRESENT_RESEARCH_REPORT",
        "PRESENT_STRATEGY_PROPOSAL",
    };

    public async Task<ConversationSkillSet> ListAsync(
        EmploymentRelationshipDbContext db,
        EmploymentRelationship relationship,
        EmploymentWorkspaceCaller caller,
        CancellationToken cancellationToken
    )
    {
        var skills = await AcceptedSkillsAsync(db, relationship, cancellationToken);
        var reason = ConversationSkillReason.NoAcceptedSkill;
        // WC236-R003: a hire also has the advice-only profiling skill (understanding and advice need no verified goal); every other skill needs its acceptance.
        var hire = relationship.State == EmploymentRelationshipState.Active;
        if (relationship.State == EmploymentRelationshipState.TrialActive || hire)
        {
            var derivation = await DeriveTrialSkillsAsync(
                db,
                relationship,
                caller,
                cancellationToken
            );
            foreach (var skill in derivation.Skills)
            {
                if (skills.Any(value => value.SkillId == skill.SkillId))
                    continue;
                skills.Add(
                    new ConversationSkill(
                        skill.SkillId,
                        skill.SkillVersion,
                        hire
                            ? ConversationSkillBasis.HireAdvisoryDefault
                            : ConversationSkillBasis.TrialAdvisoryDefault
                    )
                );
            }
            reason = hire ? reason : derivation.ReasonCode ?? reason;
        }
        return new ConversationSkillSet(skills, skills.Count == 0 ? reason : null);
    }

    /// <summary>The skills the customer accepted and that currently carry operational authority.</summary>
    public static async Task<List<ConversationSkill>> AcceptedSkillsAsync(
        EmploymentRelationshipDbContext db,
        EmploymentRelationship relationship,
        CancellationToken cancellationToken
    )
    {
        var accepted = await db
            .RelationshipSkillConfigurations.AsNoTracking()
            .Where(value =>
                value.TenantId == relationship.TenantId
                && value.RelationshipId == relationship.RelationshipId
                && value.Status == "ACCEPTED"
                && value.Applicability == "APPLICABLE"
                && (value.AuthorityState == "GRANTED" || value.AuthorityState == "CONSTRAINED")
            )
            .OrderBy(value => value.CreatedAt)
            .ToListAsync(cancellationToken);
        return accepted
            .Where(value => !string.IsNullOrWhiteSpace(value.SkillId))
            .GroupBy(value => value.SkillId, StringComparer.Ordinal)
            .Select(group => new ConversationSkill(
                group.Key,
                group.First().SkillVersion,
                ConversationSkillBasis.CustomerAccepted
            ))
            .ToList();
    }

    public async Task<TrialSkillDerivation> DeriveTrialSkillsAsync(
        EmploymentRelationshipDbContext db,
        EmploymentRelationship relationship,
        EmploymentWorkspaceCaller caller,
        CancellationToken cancellationToken
    )
    {
        var lifecycle =
            relationship.State == EmploymentRelationshipState.Active
                ? await CheckHireAdvisoryLifecycleAsync(db, relationship, cancellationToken)
                : await CheckTrialLifecycleAsync(db, relationship, cancellationToken);
        if (lifecycle.ReasonCode is not null)
            return new TrialSkillDerivation([], lifecycle.ReasonCode);
        var (manifest, manifestReason) = await ReadManifestAsync(
            relationship,
            caller,
            cancellationToken
        );
        if (manifest is null)
            return new TrialSkillDerivation([], manifestReason);
        var declared = InductionSkillIds(manifest.RootElement);
        if (declared.Count == 0)
            return new TrialSkillDerivation([], ConversationSkillReason.NoInductionSkillDeclared);
        var derived = new List<TrialConversationSkill>();
        string? firstReason = null;
        foreach (var skillId in declared)
        {
            var evaluation = await EvaluateSkillAsync(db, relationship, skillId, cancellationToken);
            var reason = evaluation.ReasonCode;
            if (reason is null && !ManifestConsequenceMapMatches(manifest.RootElement, evaluation))
                reason = ConversationSkillReason.ConsequenceMapMismatch;
            if (reason is null && evaluation.Skill is not null)
                derived.Add(evaluation.Skill);
            else
                firstReason ??= reason;
        }
        return new TrialSkillDerivation(
            derived,
            derived.Count == 0 ? firstReason ?? ConversationSkillReason.SkillNotAdmitted : null
        );
    }

    /// <summary>Conditions (d): the Trial binding is active and unexpired and the relationship is not stopped.</summary>
    internal static async Task<TrialLifecycle> CheckTrialLifecycleAsync(
        EmploymentRelationshipDbContext db,
        EmploymentRelationship relationship,
        CancellationToken cancellationToken
    )
    {
        if (relationship.State != EmploymentRelationshipState.TrialActive)
            return new TrialLifecycle(ConversationSkillReason.NotTrialActive, Guid.Empty);
        if (relationship.StoppedAt.HasValue)
            return new TrialLifecycle(ConversationSkillReason.RelationshipStopped, Guid.Empty);
        var binding = await db
            .RelationshipTrialBindings.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == relationship.TenantId
                    && value.RelationshipId == relationship.RelationshipId,
                cancellationToken
            );
        if (binding is null || binding.Status != "ACTIVE" || !binding.ExpiresAt.HasValue)
            return new TrialLifecycle(ConversationSkillReason.TrialBindingInactive, Guid.Empty);
        return binding.ExpiresAt.Value <= DateTimeOffset.UtcNow
            ? new TrialLifecycle(ConversationSkillReason.TrialExpired, binding.BindingId)
            : new TrialLifecycle(null, binding.BindingId);
    }

    /// <summary>
    /// WC236-R003: the hire's advice-only envelope needs an Active relationship that is not stopped and holds no open Trial
    /// binding (a hire that still carries its trial lot is governed by the Trial lifecycle, never by both).
    /// </summary>
    internal static async Task<TrialLifecycle> CheckHireAdvisoryLifecycleAsync(
        EmploymentRelationshipDbContext db,
        EmploymentRelationship relationship,
        CancellationToken cancellationToken
    )
    {
        if (relationship.State != EmploymentRelationshipState.Active)
            return new TrialLifecycle(ConversationSkillReason.NotHireActive, Guid.Empty);
        if (relationship.StoppedAt.HasValue)
            return new TrialLifecycle(ConversationSkillReason.RelationshipStopped, Guid.Empty);
        var open = await db
            .RelationshipTrialBindings.AsNoTracking()
            .AnyAsync(
                value =>
                    value.TenantId == relationship.TenantId
                    && value.RelationshipId == relationship.RelationshipId
                    && value.Status == "ACTIVE",
                cancellationToken
            );
        return open
            ? new TrialLifecycle(ConversationSkillReason.TrialBindingStillOpen, Guid.Empty)
            : new TrialLifecycle(null, Guid.Empty);
    }

    /// <summary>
    /// Conditions (b) and (c) from the admitted record alone: the exact skill version is listed with an active runtime
    /// binding, declares no tool, and every constitutional action is advisory under a declared consequence map.
    /// </summary>
    internal static async Task<TrialSkillEvaluation> EvaluateSkillAsync(
        EmploymentRelationshipDbContext db,
        EmploymentRelationship relationship,
        string skillId,
        CancellationToken cancellationToken
    )
    {
        if (relationship.ProfessionalAdmissionId is not { } admissionId)
            return Rejected(ConversationSkillReason.AdmissionUnavailable);
        var admission = await db
            .AgentAdmissions.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == relationship.TenantId
                    && value.AdmissionId == admissionId
                    && value.State == AgentAdmissionState.Active,
                cancellationToken
            );
        var revision = admission is null
            ? null
            : await db
                .AgentAdmissionRevisions.AsNoTracking()
                .SingleOrDefaultAsync(
                    value =>
                        value.TenantId == relationship.TenantId
                        && value.AdmissionId == admission.AdmissionId
                        && value.Revision == admission.CurrentRevision,
                    cancellationToken
                );
        using var document = TryParse(revision?.AdmissionContentJson);
        if (
            admission is null
            || document is null
            || !document.RootElement.TryGetProperty("skillManifest", out var skillManifest)
            || skillManifest.ValueKind != JsonValueKind.Array
        )
            return Rejected(ConversationSkillReason.AdmissionUnavailable);
        var entries = skillManifest
            .EnumerateArray()
            .Where(value => Text(value, "skillId") == skillId)
            .ToList();
        if (entries.Count == 0)
            return Rejected(ConversationSkillReason.SkillNotAdmitted);
        var boundVersions = await db
            .AgentSkillRuntimeBindings.AsNoTracking()
            .Where(value =>
                value.TenantId == relationship.TenantId
                && value.AdmissionId == admission.AdmissionId
                && value.SkillId == skillId
                && value.SupersededAt == null
            )
            .Select(value => value.SkillVersion)
            .ToListAsync(cancellationToken);
        var bound = entries
            .Where(value =>
                Text(value, "skillVersion") is { } version && boundVersions.Contains(version)
            )
            .ToList();
        if (bound.Count == 0)
            return Rejected(ConversationSkillReason.SkillNotBound);
        if (bound.Count > 1)
            return Rejected(ConversationSkillReason.SkillVersionAmbiguous);
        var entry = bound[0];
        // A skill that declares a model operation is still advice-only in a Trial: the Trial mandate never carries the
        // operation, so Professional Runtime answers from the deterministic induction and no model is called (ADR-059
        // amendment accepted by the Founder, WC-188). Accepting the skill is what brings the operation in.
        if (!entry.TryGetProperty("tools", out var tools) || tools.ValueKind != JsonValueKind.Array)
            return Rejected(ConversationSkillReason.SkillToolsUndeclared);
        if (tools.GetArrayLength() > 0)
            return Rejected(ConversationSkillReason.SkillDeclaresTool);
        var digest = ConsequenceMapDigest(document.RootElement);
        if (digest is null)
            return Rejected(ConversationSkillReason.ConsequenceMapUndeclared);
        if (
            !entry.TryGetProperty("constitutionalActions", out var actionsJson)
            || actionsJson.ValueKind != JsonValueKind.Array
            || actionsJson.GetArrayLength() == 0
        )
            return Rejected(ConversationSkillReason.ActionNotAdvisory);
        var actions = actionsJson
            .EnumerateArray()
            .Select(value => value.ValueKind == JsonValueKind.String ? value.GetString() : null)
            .ToList();
        if (actions.Any(value => value is null || !AdvisoryActions.Contains(value)))
            return Rejected(ConversationSkillReason.ActionNotAdvisory);
        return new TrialSkillEvaluation(
            new TrialConversationSkill(
                skillId,
                Text(entry, "skillVersion")!,
                actions.Select(value => value!).Distinct(StringComparer.Ordinal).ToArray()
            ),
            null,
            digest
        );
    }

    // The single place that asks the manifest owner, so a change to how the source is addressed is one edit here.
    private async Task<(JsonDocument? Document, string? Reason)> ReadManifestAsync(
        EmploymentRelationship relationship,
        EmploymentWorkspaceCaller caller,
        CancellationToken cancellationToken
    )
    {
        var binding = workspaceOptions.Value.ResolveBinding(
            relationship.ProfessionalType,
            relationship.ProfessionalVersion
        );
        if (binding is null)
            return (null, ConversationSkillReason.ManifestNotBound);
        JsonDocument? manifest;
        try
        {
            manifest = await manifests.GetAsync(
                new AdmittedManifestRequest(
                    relationship.ProfessionalType,
                    relationship.ProfessionalVersion ?? string.Empty,
                    binding.ManifestVersion,
                    caller.ActorSubject,
                    caller.EffectiveRole,
                    relationship.TenantId,
                    relationship.RelationshipId,
                    caller.CorrelationId
                ),
                cancellationToken
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            manifest = null;
        }
        if (manifest is null)
            return (null, ConversationSkillReason.ManifestUnavailable);
        var root = manifest.RootElement;
        // The source caches and shares its documents, so this one is never disposed here.
        return
            Text(root, "agentType") == relationship.ProfessionalType
            && Text(root, "agentVersion") == relationship.ProfessionalVersion
            && Text(root, "manifestVersion") == binding.ManifestVersion
            ? (manifest, null)
            : (null, ConversationSkillReason.ManifestIdentityMismatch);
    }

    private static List<string> InductionSkillIds(JsonElement manifest)
    {
        var ids = new List<string>();
        if (
            !manifest.TryGetProperty("experience", out var experience)
            || experience.ValueKind != JsonValueKind.Object
            || !experience.TryGetProperty("operate", out var operate)
            || operate.ValueKind != JsonValueKind.Object
            || !operate.TryGetProperty("cadence", out var cadence)
            || cadence.ValueKind != JsonValueKind.Array
        )
            return ids;
        foreach (var item in cadence.EnumerateArray())
        {
            var skillId = Text(item, "skillId");
            var trigger = Text(item, "trigger");
            if (
                !string.IsNullOrWhiteSpace(skillId)
                && trigger is not null
                && trigger.StartsWith(InductionTriggerPrefix, StringComparison.Ordinal)
                && !ids.Contains(skillId)
            )
                ids.Add(skillId);
        }
        return ids;
    }

    private static bool ManifestConsequenceMapMatches(
        JsonElement manifest,
        TrialSkillEvaluation evaluation
    )
    {
        if (
            evaluation.ConsequenceMapDigest is not { } admitted
            || !manifest.TryGetProperty("governance", out var governance)
            || governance.ValueKind != JsonValueKind.Object
            || !governance.TryGetProperty("decisionConsequenceMap", out var map)
            || map.ValueKind != JsonValueKind.Object
        )
            return false;
        var declared = Text(map, "contractDigest");
        return !string.IsNullOrWhiteSpace(declared)
            && string.Equals(
                NormalizeDigest(declared),
                NormalizeDigest(admitted),
                StringComparison.OrdinalIgnoreCase
            );
    }

    private static string? ConsequenceMapDigest(JsonElement admission)
    {
        if (
            !admission.TryGetProperty("complianceDeclaration", out var compliance)
            || compliance.ValueKind != JsonValueKind.Object
            || !compliance.TryGetProperty("decisionConsequenceMap", out var map)
            || map.ValueKind != JsonValueKind.Object
            || string.IsNullOrWhiteSpace(Text(map, "version"))
        )
            return null;
        var digest = Text(map, "digest");
        return string.IsNullOrWhiteSpace(digest) ? null : digest;
    }

    private static string NormalizeDigest(string value) =>
        value.StartsWith("sha256:", StringComparison.OrdinalIgnoreCase) ? value[7..] : value;

    private static TrialSkillEvaluation Rejected(string reason) => new(null, reason, null);

    private static JsonDocument? TryParse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json))
            return null;
        try
        {
            return JsonDocument.Parse(json);
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private static string? Text(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object
        && element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

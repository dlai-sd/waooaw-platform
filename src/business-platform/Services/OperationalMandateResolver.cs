// Implements: work-contracts/WC-095-agent-employment-lifecycle-and-dma-customer-activation.md §6.3
// constitutional_basis: C-001, C-005, C-007, C-023, C-026, C-059, C-063, C-079

using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>The authority an autonomous mandate cites: the revision of the customer's delegation, recorded by Business Platform and never by the runtime.</summary>
public sealed record StandingAuthorityRef(Guid RelationshipId, int Revision)
{
    public string Reference => $"standing-authority:{RelationshipId:D}:{Revision}";
}

public interface IStandingMandateResolver
{
    Task<OperationalMandateV1> ResolveStandingAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid dispatchId,
        Guid constitutionalEvidenceId,
        string skillId,
        StandingAuthorityRef authority,
        CancellationToken cancellationToken
    );
}

public sealed class OperationalMandateResolver(
    IDbContextFactory<EmploymentRelationshipDbContext> relationshipFactory,
    ConversationSkillCatalogue? skillCatalogue = null,
    Waooaw.BusinessPlatform.Services.PlatformApprovals.IWorkspaceAdmissionRefresher? admissionRefresher =
        null
) : IOperationalMandateResolver, IStandingMandateResolver
{
    /// <summary>
    /// The Trial advisory profile (ADR-059 C.4). A Trial has no accepted contract, Decision Space, verified goal or
    /// skill decision, so none is invented. The Professional Runtime mandate validation requires every revision to be
    /// at least 1, so each counter carries this platform-defined profile revision, which is not a customer act.
    /// </summary>
    internal const int TrialAdvisoryProfileRevision = 1;
    internal const string TrialAdvisoryProfile = "TRIAL_ADVISORY";

    // Names the profile; it is not the digest of any customer contract.
    internal static readonly string TrialAdvisoryProfileDigest =
        $"sha256:{Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes($"waooaw:{TrialAdvisoryProfile.ToLowerInvariant()}-profile:{TrialAdvisoryProfileRevision}"))).ToLowerInvariant()}";

    /// <summary>
    /// WC236-R003: the hire's advice-only profile. Activity-specific authority: understanding and advice, observation, proposal and
    /// consequential execution have distinct prerequisites, and skill identity alone is never the goal gate. This profile carries
    /// understanding and advice only (no verified goal, no Decision Space, no spend outside the per-hire setup grant); every other
    /// skill, and every proposal or consequential action, still needs the accepted contract, the Decision Space and the verified goal.
    /// </summary>
    internal const int HireAdvisoryProfileRevision = 1;
    internal const string HireAdvisoryProfile = "HIRE_ADVISORY";

    /// <summary>The signed budget reference of a hire advisory mandate: the runtime and the reservation service recognise the envelope by it.</summary>
    public const string HireAdvisoryBudgetPrefix = "profile:HIRE_ADVISORY:";

    internal static readonly string HireAdvisoryProfileDigest =
        $"sha256:{Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes($"waooaw:{HireAdvisoryProfile.ToLowerInvariant()}-profile:{HireAdvisoryProfileRevision}"))).ToLowerInvariant()}";

    /// <summary>The refusals that mean "the governed (goal-verified) envelope is not available"; only these may fall back to advice.</summary>
    private static readonly IReadOnlySet<string> HireGovernedRefusals = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        ConversationRefusalReason.NoAcceptedSkill,
        ConversationRefusalReason.GoalNotVerified,
        ConversationRefusalReason.ContractMissing,
        ConversationRefusalReason.SkillNotCurrent,
    };

    /// <summary>
    /// WC-221 C-01: the purpose every conversation mandate carries. Customer text never enters the signed mandate, so
    /// the mandate digest cannot depend on how a character is escaped (the runtime recomputes it from the same fields).
    /// </summary>
    public const string ConversationPurpose = "CONVERSATION_MESSAGE";

    /// <summary>ADR-074 Amendment 2: the purpose of an autonomous turn under standing authority. Like the conversation purpose it is a fixed word, never caller text.</summary>
    public const string StandingEventPurpose = "STANDING_EVENT_REASONING";

    private static readonly string[] StandingActionPrefixes =
    [
        "READ_",
        "RESEARCH_",
        "PRESENT_",
        "PROPOSE_",
        "OBSERVE_",
    ];

    /// <summary>The actions standing authority can ever carry: reading and proposing, by their closed prefixes. Anything else an admitted skill declares (a tool use, a publication, a spend) is dropped.</summary>
    internal static string[] StandingActions(IEnumerable<string> declared) =>
        declared
            .Where(action =>
                StandingActionPrefixes.Any(prefix =>
                    action.StartsWith(prefix, StringComparison.Ordinal)
                )
            )
            .ToArray();

    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web);

    public async Task<OperationalMandateReadiness> GetReadinessAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await relationshipFactory.CreateDbContextAsync(cancellationToken);
        var relationship = await db
            .EmploymentRelationships.AsNoTracking()
            .SingleOrDefaultAsync(
                value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                cancellationToken
            );
        var participantExists = await db
            .RelationshipParticipants.AsNoTracking()
            .AnyAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ParticipantId == participantId
                    && value.Status == "ACTIVE",
                cancellationToken
            );
        var blocked = new List<string>();
        if (relationship is null || !participantExists)
            return new OperationalMandateReadiness(
                false,
                ["The relationship mandate identity is unavailable."]
            );
        if (!relationship.ProfessionalAdmissionId.HasValue)
            blocked.Add("The active professional admission is unavailable.");
        if (!relationship.AcceptedContractId.HasValue)
            blocked.Add("The accepted contract binding is unavailable.");
        if (!relationship.AuthoritySnapshotId.HasValue)
            blocked.Add("The current Decision Space snapshot is unavailable.");
        if (blocked.Count > 0)
            return new OperationalMandateReadiness(false, blocked);

        var admission = await db
            .AgentAdmissions.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == relationship.ProfessionalAdmissionId!.Value
                    && value.State == AgentAdmissionState.Active,
                cancellationToken
            );
        if (admission?.AdmissionContentDigest is null || admission.ArtifactDigest is null)
            blocked.Add("The admitted professional artifact coordinates are unavailable.");
        else if (
            !await db
                .AgentAdmissionRevisions.AsNoTracking()
                .AnyAsync(
                    value =>
                        value.TenantId == tenantId
                        && value.AdmissionId == admission.AdmissionId
                        && value.Revision == admission.CurrentRevision,
                    cancellationToken
                )
        )
            blocked.Add("The current admission revision is unavailable.");

        if (
            !await db
                .ContractAcceptances.AsNoTracking()
                .AnyAsync(
                    value =>
                        value.TenantId == tenantId
                        && value.RelationshipId == relationshipId
                        && value.ContractId == relationship.AcceptedContractId!.Value,
                    cancellationToken
                )
        )
            blocked.Add("The accepted contract evidence is unavailable.");
        if (
            !await db
                .DecisionSpaceSnapshots.AsNoTracking()
                .AnyAsync(
                    value =>
                        value.TenantId == tenantId
                        && value.SnapshotId == relationship.AuthoritySnapshotId!.Value,
                    cancellationToken
                )
        )
            blocked.Add("The current Decision Space evidence is unavailable.");

        var skills = await db
            .RelationshipSkillConfigurations.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.Status == "ACCEPTED"
            )
            .ToListAsync(cancellationToken);
        foreach (var skill in skills)
        {
            if (skill.AuthorityState is not ("GRANTED" or "CONSTRAINED"))
                blocked.Add($"Skill {skill.SkillId} lacks current operational authority.");
            var bindingReady =
                admission is not null
                && await db
                    .AgentSkillRuntimeBindings.AsNoTracking()
                    .AnyAsync(
                        value =>
                            value.TenantId == tenantId
                            && value.AdmissionId == admission.AdmissionId
                            && value.SkillId == skill.SkillId
                            && value.SkillVersion == skill.SkillVersion
                            && value.SupersededAt == null,
                        cancellationToken
                    );
            if (!bindingReady)
                blocked.Add($"Skill {skill.SkillId} lacks an exact active runtime binding.");
        }
        return new OperationalMandateReadiness(blocked.Count == 0, blocked);
    }

    public async Task<OperationalMandateV1> ResolveAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid idempotencyKey,
        Guid constitutionalEvidenceId,
        string skillId,
        string operationalPurpose,
        CancellationToken cancellationToken
    )
    {
        if (constitutionalEvidenceId == Guid.Empty)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.EvidenceMissing
            );
        await using var db = await relationshipFactory.CreateDbContextAsync(cancellationToken);
        return await ResolveCoreAsync(
            db,
            tenantId,
            participantId,
            relationshipId,
            idempotencyKey,
            constitutionalEvidenceId,
            skillId,
            operationalPurpose,
            requireExisting: false,
            skillCatalogue,
            admissionRefresher,
            cancellationToken
        );
    }

    /// <summary>
    /// The mandate of an autonomous turn. The participant is the owner who delegated (recorded on the standing authority); the idempotency identity is the dispatch
    /// id; the evidence is the Constitutional Engine record of the EMPLOYED_EVENT_TURN admission. Never for a Trial, which has no accepted contract to delegate under.
    /// </summary>
    public async Task<OperationalMandateV1> ResolveStandingAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid dispatchId,
        Guid constitutionalEvidenceId,
        string skillId,
        StandingAuthorityRef authority,
        CancellationToken cancellationToken
    )
    {
        if (constitutionalEvidenceId == Guid.Empty || dispatchId == Guid.Empty)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.EvidenceMissing
            );
        await using var db = await relationshipFactory.CreateDbContextAsync(cancellationToken);
        return await ResolveCoreAsync(
            db,
            tenantId,
            participantId,
            relationshipId,
            dispatchId,
            constitutionalEvidenceId,
            skillId,
            StandingEventPurpose,
            requireExisting: false,
            skillCatalogue,
            null,
            cancellationToken,
            authority
        );
    }

    internal Task<OperationalMandateV1> ValidateExistingAsync(
        EmploymentRelationshipDbContext db,
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid idempotencyKey,
        Guid constitutionalEvidenceId,
        string skillId,
        string operationalPurpose,
        CancellationToken cancellationToken
    ) =>
        ResolveCoreAsync(
            db,
            tenantId,
            participantId,
            relationshipId,
            idempotencyKey,
            constitutionalEvidenceId,
            skillId,
            operationalPurpose,
            requireExisting: true,
            skillCatalogue,
            null,
            cancellationToken
        );

    /// <summary>
    /// WC236-R003: the governed envelope first (accepted skill, verified goal, Decision Space, accepted contract). Only when it is
    /// refused for want of those, and the named skill is the admitted advice-only skill, a live hire gets the advisory profile.
    /// A refusal for any other reason, or for any other skill, stands.
    /// </summary>
    private static async Task<OperationalMandateV1> ResolveCoreAsync(
        EmploymentRelationshipDbContext db,
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid idempotencyKey,
        Guid constitutionalEvidenceId,
        string skillId,
        string operationalPurpose,
        bool requireExisting,
        ConversationSkillCatalogue? catalogue,
        Waooaw.BusinessPlatform.Services.PlatformApprovals.IWorkspaceAdmissionRefresher? refresher,
        CancellationToken cancellationToken,
        StandingAuthorityRef? standing = null
    )
    {
        try
        {
            return await ResolveGovernedAsync(
                db,
                tenantId,
                participantId,
                relationshipId,
                idempotencyKey,
                constitutionalEvidenceId,
                skillId,
                operationalPurpose,
                requireExisting,
                catalogue,
                refresher,
                cancellationToken,
                standing
            );
        }
        catch (OperationalMandateUnavailableException refusal)
            when (standing is null && HireGovernedRefusals.Contains(refusal.Reason))
        {
            var advisory = await TryResolveHireAdvisoryAsync(
                db,
                catalogue,
                tenantId,
                participantId,
                relationshipId,
                idempotencyKey,
                constitutionalEvidenceId,
                skillId,
                requireExisting,
                refresher,
                cancellationToken
            );
            if (advisory is null)
                throw;
            return advisory;
        }
    }

    private static async Task<OperationalMandateV1?> TryResolveHireAdvisoryAsync(
        EmploymentRelationshipDbContext db,
        ConversationSkillCatalogue? catalogue,
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid idempotencyKey,
        Guid constitutionalEvidenceId,
        string skillId,
        bool requireExisting,
        Waooaw.BusinessPlatform.Services.PlatformApprovals.IWorkspaceAdmissionRefresher? refresher,
        CancellationToken cancellationToken
    )
    {
        var relationship = await db.EmploymentRelationships.SingleOrDefaultAsync(
            value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
            cancellationToken
        );
        var participant = await db
            .RelationshipParticipants.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ParticipantId == participantId
                    && value.Status == "ACTIVE",
                cancellationToken
            );
        if (
            relationship is null
            || participant is null
            || relationship.State != EmploymentRelationshipState.Active
            || relationship.StoppedAt.HasValue
            || !relationship.ProfessionalAdmissionId.HasValue
        )
            return null;
        var replay = await db
            .OperationalMandateSnapshots.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.IdempotencyIdentity == idempotencyKey,
                cancellationToken
            );
        var replayMandate =
            replay is null
                ? null
                : JsonSerializer.Deserialize<OperationalMandateV1>(replay.MandateJson, JsonOptions);
        if (replay is not null && replayMandate is null)
            return null;
        try
        {
            return await ResolveTrialAdvisoryAsync(
                db,
                catalogue,
                relationship,
                participant,
                replay,
                replayMandate,
                requireExisting,
                idempotencyKey,
                constitutionalEvidenceId,
                skillId,
                ConversationPurpose,
                refresher,
                cancellationToken,
                hire: true
            );
        }
        catch (OperationalMandateUnavailableException)
        {
            // Not the advice-only skill, or the lifecycle does not allow it: the governed refusal stands.
            return null;
        }
    }

    private static async Task<OperationalMandateV1> ResolveGovernedAsync(
        EmploymentRelationshipDbContext db,
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Guid idempotencyKey,
        Guid constitutionalEvidenceId,
        string skillId,
        string operationalPurpose,
        bool requireExisting,
        ConversationSkillCatalogue? catalogue,
        Waooaw.BusinessPlatform.Services.PlatformApprovals.IWorkspaceAdmissionRefresher? refresher,
        CancellationToken cancellationToken,
        StandingAuthorityRef? standing = null
    )
    {
        // The argument is kept for caller compatibility only; no caller can put customer text in the mandate.
        operationalPurpose = standing is null ? ConversationPurpose : StandingEventPurpose;
        var replay = await db
            .OperationalMandateSnapshots.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.IdempotencyIdentity == idempotencyKey,
                cancellationToken
            );
        if (requireExisting && replay is null)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.MandateReplayInvalid
            );
        OperationalMandateV1? replayMandate = null;
        if (replay is not null)
        {
            replayMandate =
                JsonSerializer.Deserialize<OperationalMandateV1>(replay.MandateJson, JsonOptions)
                ?? throw new OperationalMandateUnavailableException(
                    ConversationRefusalReason.MandateReplayInvalid
                );
            // A mandate stored before WC-221 carries the customer's text as its purpose; the purpose is no longer a
            // customer field, so replay is matched on actor and skill (message identity is bound by the request hash).
            if (
                replayMandate.ActorId != participantId
                || !string.Equals(replayMandate.SkillId, skillId, StringComparison.Ordinal)
            )
            {
                throw new ConversationIdempotencyConflictException();
            }
        }

        var relationship = await db.EmploymentRelationships.SingleOrDefaultAsync(
            value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
            cancellationToken
        );
        var participant = await db
            .RelationshipParticipants.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ParticipantId == participantId
                    && value.Status == "ACTIVE",
                cancellationToken
            );
        if (
            relationship is null
            || participant is null
            || relationship.State
                is not (
                    EmploymentRelationshipState.Active
                    or EmploymentRelationshipState.TrialActive
                )
            || relationship.StoppedAt.HasValue
            || !relationship.ProfessionalAdmissionId.HasValue
        )
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.RelationshipNotActive
            );
        }

        // A Trial has no accepted contract to delegate under, so standing authority never applies to it.
        if (standing is not null && relationship.State != EmploymentRelationshipState.Active)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.RelationshipNotActive
            );
        // A Trial customer who has not accepted this skill talks to the agent only through the advisory profile.
        if (
            relationship.State == EmploymentRelationshipState.TrialActive
            && !await db
                .RelationshipSkillConfigurations.AsNoTracking()
                .AnyAsync(
                    value =>
                        value.TenantId == tenantId
                        && value.RelationshipId == relationshipId
                        && value.SkillId == skillId
                        && value.Status == "ACCEPTED",
                    cancellationToken
                )
        )
        {
            return await ResolveTrialAdvisoryAsync(
                db,
                catalogue,
                relationship,
                participant,
                replay,
                replayMandate,
                requireExisting,
                idempotencyKey,
                constitutionalEvidenceId,
                skillId,
                operationalPurpose,
                refresher,
                cancellationToken
            );
        }

        if (!relationship.AcceptedContractId.HasValue || !relationship.AuthoritySnapshotId.HasValue)
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.ContractMissing
            );
        }

        if (refresher is not null)
            await refresher.RefreshAsync(
                tenantId,
                relationship.ProfessionalAdmissionId.Value,
                cancellationToken
            );
        var admission = await db
            .AgentAdmissions.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == relationship.ProfessionalAdmissionId.Value
                    && value.State == AgentAdmissionState.Active,
                cancellationToken
            );
        if (admission?.AdmissionContentDigest is null || admission.ArtifactDigest is null)
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.AdmissionInactive
            );
        }

        var admissionRevision = await db
            .AgentAdmissionRevisions.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == admission.AdmissionId
                    && value.Revision == admission.CurrentRevision,
                cancellationToken
            );
        var runtimeBinding = await db
            .AgentSkillRuntimeBindings.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == admission.AdmissionId
                    && value.SkillId == skillId
                    && value.SupersededAt == null,
                cancellationToken
            );
        var skill = await db
            .RelationshipSkillConfigurations.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.SkillId == skillId
                    && value.Status == "ACCEPTED",
                cancellationToken
            );
        if (skill is null)
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.NoAcceptedSkill
            );
        }
        if (admissionRevision is null || runtimeBinding is null)
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.NoRuntimeBinding
            );
        }
        if (
            skill.SkillVersion != runtimeBinding.SkillVersion
            || skill.Applicability != "APPLICABLE"
            || skill.AuthorityState is not ("GRANTED" or "CONSTRAINED")
            || !skill.GoalId.HasValue
        )
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.SkillNotCurrent
            );
        }

        var goal = await db
            .RelationshipGoals.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.GoalId == skill.GoalId.Value
                    && value.Status == "ACCEPTED",
                cancellationToken
            );
        var goalDecision = await db
            .RelationshipGoalDecisions.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.GoalId == skill.GoalId.Value
            )
            .OrderByDescending(value => value.OccurredAt)
            .ThenByDescending(value => value.DecisionId)
            .FirstOrDefaultAsync(cancellationToken);
        var contextRevision = await db
            .ContextConfirmationEvents.AsNoTracking()
            .CountAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.Action == "CONFIRMED",
                cancellationToken
            );
        var configurationRevision = await db
            .RelationshipSkillDecisions.AsNoTracking()
            .CountAsync(
                value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                cancellationToken
            );
        var goalRevision = await db
            .RelationshipGoalDecisions.AsNoTracking()
            .CountAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.GoalId == skill.GoalId,
                cancellationToken
            );
        var decisionSpace = await db
            .DecisionSpaceSnapshots.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.SnapshotId == relationship.AuthoritySnapshotId.Value,
                cancellationToken
            );
        var acceptance = await db
            .ContractAcceptances.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ContractId == relationship.AcceptedContractId.Value,
                cancellationToken
            );
        if (
            goal is null
            || goalDecision?.Decision != "VERIFIED"
            || goalDecision.SkillId != skillId
            || goalDecision.GoalVersion != RelationshipConfigurationService.GetGoalVersion(goal)
            || contextRevision == 0
            || configurationRevision == 0
            || goalRevision == 0
            || decisionSpace is null
            || acceptance is null
        )
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.GoalNotVerified
            );
        }

        using var document = JsonDocument.Parse(admissionRevision.AdmissionContentJson);
        var root = document.RootElement;
        var identity = root.GetProperty("professionalIdentity");
        var compliance = root.GetProperty("complianceDeclaration");
        var adapter = root.GetProperty("runtimeAdapter");
        var admittedSkill = root.GetProperty("skillManifest")
            .EnumerateArray()
            .SingleOrDefault(value =>
                value.GetProperty("skillId").GetString() == skillId
                && value.GetProperty("skillVersion").GetString() == skill.SkillVersion
            );
        if (admittedSkill.ValueKind == JsonValueKind.Undefined)
        {
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.SkillNotAdmitted
            );
        }

        ConversationOperationBindingV1? conversationOperation = null;
        if (admittedSkill.TryGetProperty("conversationOperation", out var operationJson))
        {
            try
            {
                conversationOperation = ConversationOperationBindingV1.Parse(operationJson);
            }
            catch (JsonException)
            {
                throw new OperationalMandateUnavailableException(
                    ConversationRefusalReason.OperationInvalid
                );
            }
        }

        // An autonomous turn is not a conversation: it carries no conversation operation, and its actions are the reading and proposing subset.
        if (standing is not null)
            conversationOperation = null;
        var mandateId = Guid.NewGuid();
        var deadline = NewDeadline();
        var permittedActions = admittedSkill
            .GetProperty("constitutionalActions")
            .EnumerateArray()
            .Select(value => value.GetString()!)
            .ToArray();
        if (standing is not null)
        {
            permittedActions = StandingActions(permittedActions);
            if (permittedActions.Length == 0)
                throw new OperationalMandateUnavailableException(
                    ConversationRefusalReason.OperationInvalid
                );
        }
        var draft = new OperationalMandateV1(
            "1.0",
            mandateId,
            string.Empty,
            tenantId,
            relationshipId,
            relationship.AgentInstanceId,
            participantId,
            RelationshipRoleCodec.ToDatabase(participant.Role),
            RelationshipStateCodec.ToDatabase(relationship.State),
            relationship.State == EmploymentRelationshipState.TrialActive ? "TRIAL" : "LIVE",
            admission.ProfessionalTypeId,
            runtimeBinding.ReleaseSequence,
            admission.ProfessionalVersion,
            runtimeBinding.SpecificationRevision,
            runtimeBinding.SpecificationDigest,
            admission.CurrentRevision,
            admission.AdmissionContentDigest,
            admission.ArtifactDigest,
            compliance.GetProperty("agentBaseSpec").GetProperty("version").GetString()!,
            compliance.GetProperty("constitutionalDna").GetProperty("version").GetString()!,
            compliance
                .GetProperty("platformAgentContract")
                .GetProperty("schemaVersion")
                .GetString()!,
            adapter.GetProperty("protocolVersion").GetString()!,
            acceptance.ContractHash,
            skill.SkillId,
            skill.SkillVersion,
            runtimeBinding.InputSchemaDigest,
            runtimeBinding.OutputSchemaDigest,
            runtimeBinding.PromptVersion,
            runtimeBinding.PromptDigest,
            contextRevision,
            configurationRevision,
            goalRevision,
            decisionSpace.Version,
            $"decision-space:{decisionSpace.SnapshotId:D}:budget",
            admission.CurrentRevision,
            standing is null
                ?
                [
                    $"contract-acceptance:{acceptance.AcceptanceId:D}",
                    $"goal-decision:{goalDecision.DecisionId:D}",
                ]
                :
                [
                    $"contract-acceptance:{acceptance.AcceptanceId:D}",
                    $"goal-decision:{goalDecision.DecisionId:D}",
                    standing.Reference,
                ],
            false,
            null,
            operationalPurpose,
            permittedActions,
            ["UNDECLARED_ACTION"],
            deadline,
            idempotencyKey,
            $"ce-decision:{constitutionalEvidenceId:D}",
            $"ce-evidence:{constitutionalEvidenceId:D}",
            null,
            null,
            conversationOperation
        );
        if (
            conversationOperation is not null
            && !conversationOperation.Matches(
                draft.PermittedActions,
                draft.Exclusions,
                draft.InputSchemaDigest,
                draft.OutputSchemaDigest,
                draft.PromptVersion,
                draft.PromptDigest
            )
        )
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.OperationInvalid
            );
        return await FinalizeAsync(
            db,
            draft,
            replay,
            replayMandate,
            relationship.AgentInstanceId,
            constitutionalEvidenceId,
            new MandateAnchors(
                admission.AdmissionId,
                runtimeBinding.BindingId,
                acceptance.ContractId,
                decisionSpace.SnapshotId
            ),
            cancellationToken
        );
    }

    private static DateTimeOffset NewDeadline()
    {
        var deadline = DateTimeOffset.UtcNow.AddMinutes(5);
        return new DateTimeOffset(
            deadline.Year,
            deadline.Month,
            deadline.Day,
            deadline.Hour,
            deadline.Minute,
            deadline.Second,
            TimeSpan.Zero
        );
    }

    private sealed record MandateAnchors(
        Guid AdmissionId,
        Guid RuntimeBindingId,
        Guid ContractId,
        Guid DecisionSpaceSnapshotId
    );

    /// <summary>Validates a replay against the rebuilt mandate or persists a new one; shared by every profile.</summary>
    private static async Task<OperationalMandateV1> FinalizeAsync(
        EmploymentRelationshipDbContext db,
        OperationalMandateV1 draft,
        OperationalMandateSnapshot? replay,
        OperationalMandateV1? replayMandate,
        Guid agentInstanceId,
        Guid constitutionalEvidenceId,
        MandateAnchors anchors,
        CancellationToken cancellationToken
    )
    {
        if (replayMandate is not null && replay is not null)
        {
            var current = draft with
            {
                MandateId = replayMandate.MandateId,
                OperationalPurpose = replayMandate.OperationalPurpose,
                Deadline = replayMandate.Deadline,
                ConstitutionalDecisionRef = replayMandate.ConstitutionalDecisionRef,
                ConstitutionalEvidenceRef = replayMandate.ConstitutionalEvidenceRef,
            };
            if (
                replayMandate.Deadline <= DateTimeOffset.UtcNow
                || replay.MandateId != replayMandate.MandateId
                || replay.MandateDigest != replayMandate.MandateDigest
                || replay.Deadline != replayMandate.Deadline
                || replay.ActorParticipantId != draft.ActorId
                || replay.AgentInstanceId != agentInstanceId
                || replay.AdmissionId != anchors.AdmissionId
                || replay.RuntimeBindingId != anchors.RuntimeBindingId
                || replay.ContractId != anchors.ContractId
                || replay.DecisionSpaceSnapshotId != anchors.DecisionSpaceSnapshotId
                || replay.ConstitutionalEvidenceId == Guid.Empty
                || replayMandate.ConstitutionalDecisionRef
                    != $"ce-decision:{replay.ConstitutionalEvidenceId:D}"
                || replayMandate.ConstitutionalEvidenceRef
                    != $"ce-evidence:{replay.ConstitutionalEvidenceId:D}"
                || !DigestMatches(replayMandate, replayMandate.MandateDigest)
                || !DigestMatches(current, replayMandate.MandateDigest)
            )
                throw new OperationalMandateUnavailableException(
                    ConversationRefusalReason.MandateReplayInvalid
                );
            return replayMandate;
        }
        var mandate = draft with { MandateDigest = Digest(draft) };
        var mandateJson = JsonSerializer.Serialize(mandate, JsonOptions);
        db.OperationalMandateSnapshots.Add(
            new OperationalMandateSnapshot
            {
                MandateId = draft.MandateId,
                TenantId = draft.TenantId,
                RelationshipId = draft.RelationshipId,
                AgentInstanceId = agentInstanceId,
                ActorParticipantId = draft.ActorId,
                AdmissionId = anchors.AdmissionId,
                RuntimeBindingId = anchors.RuntimeBindingId,
                ContractId = anchors.ContractId,
                DecisionSpaceSnapshotId = anchors.DecisionSpaceSnapshotId,
                ConstitutionalEvidenceId = constitutionalEvidenceId,
                IdempotencyIdentity = draft.IdempotencyIdentity,
                SkillId = draft.SkillId,
                MandateDigest = mandate.MandateDigest,
                MandateJson = mandateJson,
                Deadline = draft.Deadline,
            }
        );
        await db.SaveChangesAsync(cancellationToken);
        return mandate;
    }

    private static async Task<OperationalMandateV1> ResolveTrialAdvisoryAsync(
        EmploymentRelationshipDbContext db,
        ConversationSkillCatalogue? catalogue,
        EmploymentRelationship relationship,
        RelationshipParticipant participant,
        OperationalMandateSnapshot? replay,
        OperationalMandateV1? replayMandate,
        bool requireExisting,
        Guid idempotencyKey,
        Guid constitutionalEvidenceId,
        string skillId,
        string operationalPurpose,
        Waooaw.BusinessPlatform.Services.PlatformApprovals.IWorkspaceAdmissionRefresher? refresher,
        CancellationToken cancellationToken,
        bool hire = false
    )
    {
        var lifecycle = hire
            ? await ConversationSkillCatalogue.CheckHireAdvisoryLifecycleAsync(
                db,
                relationship,
                cancellationToken
            )
            : await ConversationSkillCatalogue.CheckTrialLifecycleAsync(
                db,
                relationship,
                cancellationToken
            );
        if (lifecycle.ReasonCode is not null)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.TrialLifecycle
            );
        TrialConversationSkill? derived;
        if (requireExisting)
        {
            // The mandate already exists: re-check it against the admitted record and the lifecycle only.
            derived = (
                await ConversationSkillCatalogue.EvaluateSkillAsync(
                    db,
                    relationship,
                    skillId,
                    cancellationToken
                )
            ).Skill;
        }
        else
        {
            if (catalogue is null)
                throw new OperationalMandateUnavailableException(
                    ConversationRefusalReason.TrialSkillUnavailable
                );
            var derivation = await catalogue.DeriveTrialSkillsAsync(
                db,
                relationship,
                new EmploymentWorkspaceCaller(
                    participant.ParticipantId.ToString("D"),
                    RelationshipRoleCodec.ToDatabase(participant.Role),
                    idempotencyKey.ToString("D")
                ),
                cancellationToken
            );
            derived = derivation.Skills.SingleOrDefault(value =>
                string.Equals(value.SkillId, skillId, StringComparison.Ordinal)
            );
        }
        if (derived is null)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.TrialSkillUnavailable
            );

        var tenantId = relationship.TenantId;
        if (refresher is not null)
            await refresher.RefreshAsync(
                tenantId,
                relationship.ProfessionalAdmissionId!.Value,
                cancellationToken
            );
        var admission = await db
            .AgentAdmissions.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == relationship.ProfessionalAdmissionId!.Value
                    && value.State == AgentAdmissionState.Active,
                cancellationToken
            );
        if (admission?.AdmissionContentDigest is null || admission.ArtifactDigest is null)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.AdmissionInactive
            );
        var admissionRevision = await db
            .AgentAdmissionRevisions.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == admission.AdmissionId
                    && value.Revision == admission.CurrentRevision,
                cancellationToken
            );
        var runtimeBinding = await db
            .AgentSkillRuntimeBindings.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == admission.AdmissionId
                    && value.SkillId == skillId
                    && value.SkillVersion == derived.SkillVersion
                    && value.SupersededAt == null,
                cancellationToken
            );
        if (admissionRevision is null || runtimeBinding is null)
            throw new OperationalMandateUnavailableException(
                ConversationRefusalReason.NoRuntimeBinding
            );

        using var document = JsonDocument.Parse(admissionRevision.AdmissionContentJson);
        var root = document.RootElement;
        var compliance = root.GetProperty("complianceDeclaration");
        var adapter = root.GetProperty("runtimeAdapter");
        var draft = new OperationalMandateV1(
            "1.0",
            Guid.NewGuid(),
            string.Empty,
            tenantId,
            relationship.RelationshipId,
            relationship.AgentInstanceId,
            participant.ParticipantId,
            RelationshipRoleCodec.ToDatabase(participant.Role),
            RelationshipStateCodec.ToDatabase(relationship.State),
            hire ? "LIVE" : "TRIAL",
            admission.ProfessionalTypeId,
            runtimeBinding.ReleaseSequence,
            admission.ProfessionalVersion,
            runtimeBinding.SpecificationRevision,
            runtimeBinding.SpecificationDigest,
            admission.CurrentRevision,
            admission.AdmissionContentDigest,
            admission.ArtifactDigest,
            compliance.GetProperty("agentBaseSpec").GetProperty("version").GetString()!,
            compliance.GetProperty("constitutionalDna").GetProperty("version").GetString()!,
            compliance
                .GetProperty("platformAgentContract")
                .GetProperty("schemaVersion")
                .GetString()!,
            adapter.GetProperty("protocolVersion").GetString()!,
            hire ? HireAdvisoryProfileDigest : TrialAdvisoryProfileDigest,
            derived.SkillId,
            derived.SkillVersion,
            runtimeBinding.InputSchemaDigest,
            runtimeBinding.OutputSchemaDigest,
            runtimeBinding.PromptVersion,
            runtimeBinding.PromptDigest,
            hire ? HireAdvisoryProfileRevision : TrialAdvisoryProfileRevision,
            hire ? HireAdvisoryProfileRevision : TrialAdvisoryProfileRevision,
            hire ? HireAdvisoryProfileRevision : TrialAdvisoryProfileRevision,
            hire ? HireAdvisoryProfileRevision : TrialAdvisoryProfileRevision,
            hire
                ? $"{HireAdvisoryBudgetPrefix}{relationship.RelationshipId:D}:setup-grant"
                : $"profile:{TrialAdvisoryProfile}:{relationship.RelationshipId:D}:no-spend",
            admission.CurrentRevision,
            hire
                ? [$"hire-advisory:{relationship.RelationshipId:D}"]
                : [$"trial-binding:{lifecycle.BindingId:D}"],
            false,
            null,
            operationalPurpose,
            derived.AdvisoryActions,
            hire ? ["UNDECLARED_ACTION", "CONSEQUENTIAL_EXECUTION"] : ["UNDECLARED_ACTION"],
            NewDeadline(),
            idempotencyKey,
            $"ce-decision:{constitutionalEvidenceId:D}",
            $"ce-evidence:{constitutionalEvidenceId:D}",
            null,
            null,
            null
        );
        // A Trial has no accepted contract or Decision Space; the snapshot records that honestly as empty.
        return await FinalizeAsync(
            db,
            draft,
            replay,
            replayMandate,
            relationship.AgentInstanceId,
            constitutionalEvidenceId,
            new MandateAnchors(
                admission.AdmissionId,
                runtimeBinding.BindingId,
                Guid.Empty,
                Guid.Empty
            ),
            cancellationToken
        );
    }

    private static bool DigestMatches(OperationalMandateV1 mandate, string stored) =>
        string.Equals(Digest(mandate), stored, StringComparison.Ordinal)
        // A mandate stored before WC-221 was signed with the platform's default JSON escaping.
        || string.Equals(LegacyDigest(mandate), stored, StringComparison.Ordinal);

    /// <summary>
    /// The mandate digest. The Professional Runtime's <c>_mandate_digest</c> (Python json.dumps with ensure_ascii=False,
    /// compact separators and sorted keys) is the reference; the bytes written here must equal it for every string.
    /// </summary>
    internal static string Digest(OperationalMandateV1 mandate) =>
        $"sha256:{Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(Canonical(mandate)))).ToLowerInvariant()}";

    internal static string Canonical(OperationalMandateV1 mandate)
    {
        var normalized = NormalizedMandate(mandate);
        using var document = JsonDocument.Parse(normalized.ToJsonString());
        var builder = new StringBuilder();
        AppendCanonical(builder, document.RootElement);
        return builder.ToString();
    }

    private static JsonObject NormalizedMandate(OperationalMandateV1 mandate)
    {
        var canonical = JsonSerializer.Serialize(
            mandate with
            {
                MandateDigest = string.Empty,
            },
            JsonOptions
        );
        var normalized =
            JsonNode.Parse(canonical)?.AsObject()
            ?? throw new OperationalMandateUnavailableException();
        normalized.Remove("mandateDigest");
        normalized["deadline"] = mandate.Deadline.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'");
        return normalized;
    }

    private static void AppendCanonical(StringBuilder builder, JsonElement element)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Object:
                builder.Append('{');
                var separator = string.Empty;
                foreach (
                    var property in element
                        .EnumerateObject()
                        .OrderBy(value => value.Name, StringComparer.Ordinal)
                )
                {
                    builder.Append(separator);
                    AppendCanonicalString(builder, property.Name);
                    builder.Append(':');
                    AppendCanonical(builder, property.Value);
                    separator = ",";
                }
                builder.Append('}');
                break;
            case JsonValueKind.Array:
                builder.Append('[');
                var itemSeparator = string.Empty;
                foreach (var item in element.EnumerateArray())
                {
                    builder.Append(itemSeparator);
                    AppendCanonical(builder, item);
                    itemSeparator = ",";
                }
                builder.Append(']');
                break;
            case JsonValueKind.String:
                AppendCanonicalString(builder, element.GetString()!);
                break;
            case JsonValueKind.True:
                builder.Append("true");
                break;
            case JsonValueKind.False:
                builder.Append("false");
                break;
            case JsonValueKind.Null:
                builder.Append("null");
                break;
            default:
                builder.Append(element.GetRawText());
                break;
        }
    }

    // Python json.dumps(ensure_ascii=False): only the quote, the backslash and C0 controls are escaped.
    private static void AppendCanonicalString(StringBuilder builder, string value)
    {
        builder.Append('"');
        foreach (var character in value)
        {
            switch (character)
            {
                case '"':
                    builder.Append("\\\"");
                    break;
                case '\\':
                    builder.Append("\\\\");
                    break;
                case '\b':
                    builder.Append("\\b");
                    break;
                case '\f':
                    builder.Append("\\f");
                    break;
                case '\n':
                    builder.Append("\\n");
                    break;
                case '\r':
                    builder.Append("\\r");
                    break;
                case '\t':
                    builder.Append("\\t");
                    break;
                default:
                    if (character < 0x20)
                        builder
                            .Append("\\u")
                            .Append(((int)character).ToString("x4", CultureInfo.InvariantCulture));
                    else
                        builder.Append(character);
                    break;
            }
        }
        builder.Append('"');
    }

    // The digest as computed before WC-221 (default .NET escaping, nested keys unsorted); replay verification only.
    internal static string LegacyDigest(OperationalMandateV1 mandate)
    {
        var normalized = NormalizedMandate(mandate);
        using var document = JsonDocument.Parse(normalized.ToJsonString());
        var properties = document
            .RootElement.EnumerateObject()
            .OrderBy(property => property.Name, StringComparer.Ordinal);
        var builder = new StringBuilder("{");
        var separator = string.Empty;
        foreach (var property in properties)
        {
            builder
                .Append(separator)
                .Append(JsonSerializer.Serialize(property.Name))
                .Append(':')
                .Append(property.Value.GetRawText());
            separator = ",";
        }
        builder.Append('}');
        return $"sha256:{Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(builder.ToString()))).ToLowerInvariant()}";
    }

    #region WC-236 R021: readiness of the purchased capabilities, read before payment is taken

    /// <summary>
    /// The existing mandate readiness (admission, its current revision, contract and decision evidence, operational authority and an exact active runtime binding
    /// for every accepted skill) plus what a purchase adds: at least one purchased skill, the exact binding of each (for the asset check), and the commercial
    /// configuration of the accepted contract. It reads only; the goal predicate is not consulted.
    /// </summary>
    public async Task<PurchaseReadiness> GetPurchaseReadinessAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var baseline = await GetReadinessAsync(
            tenantId,
            participantId,
            relationshipId,
            cancellationToken
        );
        var blocked = baseline.BlockedReasons.ToList();
        await using var db = await relationshipFactory.CreateDbContextAsync(cancellationToken);
        var relationship = await db
            .EmploymentRelationships.AsNoTracking()
            .SingleOrDefaultAsync(
                value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                cancellationToken
            );
        if (
            relationship?.AcceptedContractId is not { } contractId
            || relationship.ProfessionalAdmissionId is not { } admissionId
        )
            return new PurchaseReadiness(false, blocked, []);
        var skills = await db
            .RelationshipSkillConfigurations.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.Status == "ACCEPTED"
            )
            .ToListAsync(cancellationToken);
        if (skills.Count == 0)
            blocked.Add("No purchased capability is configured for this hire.");
        var bindings = new List<PurchasedSkillBinding>();
        foreach (var skill in skills)
        {
            var binding = await db
                .AgentSkillRuntimeBindings.AsNoTracking()
                .FirstOrDefaultAsync(
                    value =>
                        value.TenantId == tenantId
                        && value.AdmissionId == admissionId
                        && value.SkillId == skill.SkillId
                        && value.SkillVersion == skill.SkillVersion
                        && value.SupersededAt == null,
                    cancellationToken
                );
            if (binding is not null)
                bindings.Add(
                    new PurchasedSkillBinding(
                        skill.SkillId,
                        skill.SkillVersion,
                        binding.PromptVersion,
                        binding.PromptDigest
                    )
                );
        }
        var contract = await db
            .EmploymentContractVersions.AsNoTracking()
            .FirstOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ContractId == contractId,
                cancellationToken
            );
        EmploymentContractCommercialTerms? terms = null;
        try
        {
            terms =
                contract is null
                    ? null
                    : JsonSerializer.Deserialize<EmploymentContractCommercialTerms>(
                        contract.PriceTaxSummaryJson,
                        JsonOptions
                    );
        }
        catch (JsonException)
        {
            // An unreadable configuration is a commercial configuration that is not available.
        }
        if (
            terms is null
            || terms.GrossAmountInrPaise <= 0
            || !string.Equals(terms.Currency, "INR", StringComparison.Ordinal)
            || string.IsNullOrWhiteSpace(terms.OfferingId)
            || string.IsNullOrWhiteSpace(terms.BundleTier)
        )
            blocked.Add("The commercial configuration of the accepted offering is unavailable.");
        return new PurchaseReadiness(blocked.Count == 0, blocked.Distinct().ToArray(), bindings);
    }

    #endregion
}

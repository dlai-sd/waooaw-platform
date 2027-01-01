// Implements: architecture/reference/product/ae01-solution-contract.md § Canonical API and Compatibility
// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-04
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R011
// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R049 (R127 gap: one named delegate per relationship)
// constitutional_basis: C-005, C-023, C-026, C-059

using System.Security.Cryptography;
using System.Text;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Binding;
using Waooaw.BusinessPlatform.Services.Connections;

namespace Waooaw.BusinessPlatform.Services;

public sealed record AdmitRelationshipResult(EmploymentRelationship Relationship, bool Created);

public sealed record RelationshipAcquisitionEvidence(
    Guid AcquisitionIntentId,
    string Intent,
    string DisclosureRevision,
    string TermsVersion,
    string ContractHash,
    DateTimeOffset AcceptedAt
);

public sealed record EmploymentRelationshipListItem(
    EmploymentRelationship Relationship,
    string? CurrentGoalSummary,
    string? TrialStatus,
    int EnabledSkillCount,
    int PendingSkillCount
);

public sealed record EmploymentRelationshipListPage(
    IReadOnlyList<EmploymentRelationshipListItem> Items,
    string? NextCursor
);

public sealed record EmergencyStopReleaseAuthorization(
    bool IsPortalContext,
    string AuthenticationAssurance,
    DateTimeOffset AuthenticatedAt,
    Guid OriginatingStopEvidenceId,
    Guid OriginatingStopCorrelationId,
    string Confirmation,
    string Justification
);

public sealed class IllegalRelationshipTransitionException(
    EmploymentRelationshipState current,
    EmploymentRelationshipState target
) : Exception($"Transition from {current} to {target} is not permitted.");

public sealed class ProfessionalAdmissionBindingException()
    : Exception(
        "The selected professional admission is not active or does not match the requested type and version."
    );

public sealed class EmploymentRelationshipService
{
    private static readonly IReadOnlyDictionary<
        EmploymentRelationshipState,
        ISet<EmploymentRelationshipState>
    > LegalTransitions = new Dictionary<
        EmploymentRelationshipState,
        ISet<EmploymentRelationshipState>
    >
    {
        [EmploymentRelationshipState.Discovered] = Set(
            EmploymentRelationshipState.Interviewing,
            EmploymentRelationshipState.StoppedEmergency
        ),
        [EmploymentRelationshipState.Interviewing] = Set(
            EmploymentRelationshipState.TrialActive,
            EmploymentRelationshipState.Configuring,
            EmploymentRelationshipState.StoppedEmergency
        ),
        [EmploymentRelationshipState.TrialActive] = Set(
            EmploymentRelationshipState.Configuring,
            EmploymentRelationshipState.StoppedEmergency
        ),
        [EmploymentRelationshipState.Configuring] = Set(
            EmploymentRelationshipState.ContractPendingAcceptance,
            EmploymentRelationshipState.StoppedEmergency
        ),
        [EmploymentRelationshipState.ContractPendingAcceptance] = Set(
            EmploymentRelationshipState.ContractAcceptedPendingPayment,
            EmploymentRelationshipState.StoppedEmergency
        ),
        [EmploymentRelationshipState.ContractAcceptedPendingPayment] = Set(
            EmploymentRelationshipState.ActivationPending,
            EmploymentRelationshipState.StoppedEmergency
        ),
        [EmploymentRelationshipState.ActivationPending] = Set(
            EmploymentRelationshipState.Active,
            EmploymentRelationshipState.StoppedEmergency
        ),
        [EmploymentRelationshipState.Active] = Set(
            EmploymentRelationshipState.Paused,
            EmploymentRelationshipState.StoppedEmergency,
            EmploymentRelationshipState.Terminated
        ),
        [EmploymentRelationshipState.Paused] = Set(
            EmploymentRelationshipState.Active,
            EmploymentRelationshipState.StoppedEmergency,
            EmploymentRelationshipState.Terminated
        ),
        [EmploymentRelationshipState.StoppedEmergency] = Set(
            EmploymentRelationshipState.Paused,
            EmploymentRelationshipState.Active,
            EmploymentRelationshipState.Terminated
        ),
        [EmploymentRelationshipState.Terminated] = Set(),
    };

    private readonly IDbContextFactory<EmploymentRelationshipDbContext> _dbFactory;
    private readonly IRelationshipConstitutionalGateway _constitutionalGateway;
    private readonly ILogger<EmploymentRelationshipService> _logger;
    private readonly IPlatformAccountGateway? _platformAccounts;
    private readonly IProviderConnectionPurge? _connectionPurge;
    private readonly IServiceProvider? _services;
    private readonly IEmploymentPinWriter? _pinWriter;

    public EmploymentRelationshipService(
        IDbContextFactory<EmploymentRelationshipDbContext> dbFactory,
        IRelationshipConstitutionalGateway constitutionalGateway,
        ILogger<EmploymentRelationshipService> logger,
        IPlatformAccountGateway? platformAccounts = null,
        IProviderConnectionPurge? connectionPurge = null,
        IEmploymentPinWriter? pinWriter = null,
        IServiceProvider? services = null
    )
    {
        _services = services;
        _dbFactory = dbFactory;
        _constitutionalGateway = constitutionalGateway;
        _logger = logger;
        _platformAccounts = platformAccounts;
        _connectionPurge = connectionPurge;
        _pinWriter = pinWriter;
    }

    /// <summary>One setup grant per relationship: the key is derived from the relationship, so a replay creates none.</summary>
    internal static Guid SetupGrantKey(Guid relationshipId) =>
        new(SHA256.HashData(Encoding.UTF8.GetBytes($"setup-grant:{relationshipId:D}"))[..16]);

    private async Task OpenSetupGrantAsync(
        EmploymentRelationship relationship,
        Guid participantId,
        CancellationToken cancellationToken
    )
    {
        if (_platformAccounts is null || string.IsNullOrEmpty(relationship.ProfessionalVersion))
            return;
        try
        {
            await _platformAccounts.OpenSetupGrantAsync(
                relationship.TenantId,
                participantId,
                relationship.RelationshipId,
                relationship.ProfessionalType,
                relationship.ProfessionalVersion,
                SetupGrantKey(relationship.RelationshipId),
                cancellationToken
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The grant is also opened by the first onboarding draw, so a failure here never blocks admission.
            _logger.LogWarning(
                exception,
                "Setup grant could not be opened for relationship {RelationshipId}",
                relationship.RelationshipId
            );
        }
    }

    public async Task<AdmitRelationshipResult> AdmitAsync(
        Guid tenantId,
        Guid participantId,
        Guid evaluationIntentId,
        string professionalType,
        Guid correlationId,
        CancellationToken cancellationToken
    ) =>
        await AdmitCoreAsync(
            tenantId,
            participantId,
            evaluationIntentId,
            professionalType,
            null,
            null,
            correlationId,
            null,
            cancellationToken
        );

    public async Task<AdmitRelationshipResult> AdmitAsync(
        Guid tenantId,
        Guid participantId,
        Guid evaluationIntentId,
        string professionalType,
        Guid professionalAdmissionId,
        string professionalVersion,
        Guid correlationId,
        CancellationToken cancellationToken
    ) =>
        await AdmitCoreAsync(
            tenantId,
            participantId,
            evaluationIntentId,
            professionalType,
            professionalAdmissionId,
            professionalVersion,
            correlationId,
            null,
            cancellationToken
        );

    public async Task<AdmitRelationshipResult> AdmitFromAcquisitionAsync(
        Guid tenantId,
        Guid participantId,
        Guid evaluationIntentId,
        string professionalType,
        Guid professionalAdmissionId,
        string professionalVersion,
        Guid correlationId,
        RelationshipAcquisitionEvidence acquisitionEvidence,
        CancellationToken cancellationToken
    ) =>
        await AdmitCoreAsync(
            tenantId,
            participantId,
            evaluationIntentId,
            professionalType,
            professionalAdmissionId,
            professionalVersion,
            correlationId,
            acquisitionEvidence,
            cancellationToken
        );

    public async Task<AdmitRelationshipResult> AdmitPreparedFromAcquisitionAsync(
        Guid tenantId,
        Guid participantId,
        Guid evaluationIntentId,
        string professionalType,
        Guid professionalAdmissionId,
        string professionalVersion,
        Guid relationshipId,
        Guid agentInstanceId,
        Guid correlationId,
        RelationshipAcquisitionEvidence acquisitionEvidence,
        CancellationToken cancellationToken
    ) =>
        await AdmitCoreAsync(
            tenantId,
            participantId,
            evaluationIntentId,
            professionalType,
            professionalAdmissionId,
            professionalVersion,
            correlationId,
            acquisitionEvidence,
            cancellationToken,
            relationshipId,
            agentInstanceId
        );

    private async Task<AdmitRelationshipResult> AdmitCoreAsync(
        Guid tenantId,
        Guid participantId,
        Guid evaluationIntentId,
        string professionalType,
        Guid? professionalAdmissionId,
        string? professionalVersion,
        Guid correlationId,
        RelationshipAcquisitionEvidence? acquisitionEvidence,
        CancellationToken cancellationToken,
        Guid? preparedRelationshipId = null,
        Guid? preparedAgentInstanceId = null
    )
    {
        var normalizedProfessionalType = professionalType.Trim().ToUpperInvariant();
        if (
            normalizedProfessionalType.Length is < 3 or > 64
            || normalizedProfessionalType[0] is < 'A' or > 'Z'
            || normalizedProfessionalType[1..]
                .Any(value =>
                    value is not (>= 'A' and <= 'Z') and not (>= '0' and <= '9') and not '_'
                )
        )
        {
            throw new ArgumentException(
                "Professional type must be an uppercase identifier of 3 to 64 characters.",
                nameof(professionalType)
            );
        }

        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        var existing = await FindByAdmissionKeyAsync(
            db,
            tenantId,
            participantId,
            evaluationIntentId,
            normalizedProfessionalType,
            cancellationToken
        );
        if (existing is not null)
        {
            EnsureBindingMatches(existing, professionalAdmissionId, professionalVersion);
            return new AdmitRelationshipResult(existing, false);
        }

        var normalizedProfessionalVersion = professionalVersion?.Trim();
        if (professionalAdmissionId.HasValue)
        {
            if (
                professionalAdmissionId == Guid.Empty
                || string.IsNullOrWhiteSpace(normalizedProfessionalVersion)
                || normalizedProfessionalVersion.Length > 64
                || !IsCoreSemanticVersion(normalizedProfessionalVersion)
                || !await IsActiveProfessionalAdmissionAsync(
                    db,
                    professionalAdmissionId.Value,
                    normalizedProfessionalType,
                    normalizedProfessionalVersion,
                    cancellationToken
                )
            )
            {
                throw new ProfessionalAdmissionBindingException();
            }
        }
        else if (normalizedProfessionalVersion is not null)
        {
            throw new ProfessionalAdmissionBindingException();
        }

        var relationshipId = preparedRelationshipId ?? Guid.NewGuid();
        var agentInstanceId = preparedAgentInstanceId ?? Guid.NewGuid();
        if (relationshipId == Guid.Empty || agentInstanceId == Guid.Empty)
            throw new ArgumentException("Prepared relationship identities must not be empty.");
        var actionParameters = acquisitionEvidence is null
            ? (object)
                new
                {
                    evaluation_intent_id = evaluationIntentId,
                    initiating_participant_id = participantId,
                    agent_instance_id = agentInstanceId,
                    professional_admission_id = professionalAdmissionId,
                    professional_type = normalizedProfessionalType,
                    professional_version = normalizedProfessionalVersion,
                    target_state = "DISCOVERED",
                }
            : new
            {
                evaluation_intent_id = evaluationIntentId,
                initiating_participant_id = participantId,
                agent_instance_id = agentInstanceId,
                professional_admission_id = professionalAdmissionId,
                professional_type = normalizedProfessionalType,
                professional_version = normalizedProfessionalVersion,
                target_state = "DISCOVERED",
                acquisition_intent_id = acquisitionEvidence.AcquisitionIntentId,
                acquisition_intent = acquisitionEvidence.Intent,
                disclosure_revision = acquisitionEvidence.DisclosureRevision,
                terms_version = acquisitionEvidence.TermsVersion,
                contract_hash = acquisitionEvidence.ContractHash,
                disclosure_accepted_at = acquisitionEvidence.AcceptedAt,
            };
        var evidenceId = await _constitutionalGateway.AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            normalizedProfessionalType,
            "ADMIT_EMPLOYMENT_RELATIONSHIP",
            correlationId,
            actionParameters,
            cancellationToken
        );

        var relationship = new EmploymentRelationship
        {
            RelationshipId = relationshipId,
            TenantId = tenantId,
            AgentInstanceId = agentInstanceId,
            ProfessionalAdmissionId = professionalAdmissionId,
            ProfessionalType = normalizedProfessionalType,
            ProfessionalVersion = normalizedProfessionalVersion,
            AcquisitionMode = acquisitionEvidence?.Intent,
            AcquisitionIntentId = acquisitionEvidence?.AcquisitionIntentId,
            AcquisitionContractVersion = acquisitionEvidence?.TermsVersion,
            AcquisitionContractHash = acquisitionEvidence?.ContractHash,
            AcquisitionContractAcceptedAt = acquisitionEvidence?.AcceptedAt,
            EvaluationIntentId = evaluationIntentId,
            InitiatingParticipantId = participantId,
        };
        var participantRole = string.Equals(
            acquisitionEvidence?.Intent,
            "HIRE",
            StringComparison.Ordinal
        )
            ? RelationshipParticipantRole.Employer
            : RelationshipParticipantRole.Evaluator;
        db.EmploymentRelationships.Add(relationship);
        db.RelationshipParticipants.Add(
            new RelationshipParticipant
            {
                TenantId = tenantId,
                RelationshipId = relationshipId,
                ParticipantId = participantId,
                Role = participantRole,
                BoundEvidenceId = evidenceId,
            }
        );
        db.RelationshipStateHistory.Add(
            new RelationshipStateHistory
            {
                TenantId = tenantId,
                RelationshipId = relationshipId,
                StateVersion = 0,
                ToState = EmploymentRelationshipState.Discovered,
                ActorParticipantId = participantId,
                ActorRole = participantRole,
                CorrelationId = correlationId,
                EvidenceId = evidenceId,
            }
        );

        try
        {
            if (
                _pinWriter is not null
                && professionalAdmissionId.HasValue
                && string.Equals(acquisitionEvidence?.Intent, "HIRE", StringComparison.Ordinal)
            )
            {
                try
                {
                    await _pinWriter.StageHirePinsAsync(
                        db,
                        new HirePinContext(
                            tenantId,
                            relationshipId,
                            professionalAdmissionId.Value,
                            participantId,
                            acquisitionEvidence!.AcquisitionIntentId,
                            normalizedProfessionalType,
                            normalizedProfessionalVersion!
                        ),
                        cancellationToken
                    );
                }
                catch (Exception exception) when (exception is not OperationCanceledException)
                {
                    // Nothing is staged until every source has answered, so a failed source leaves no pin and the hire proceeds.
                    _logger.LogWarning(exception, "Hire pins unavailable; none written");
                }
            }

            await db.SaveChangesAsync(cancellationToken);
            await OpenSetupGrantAsync(relationship, participantId, cancellationToken);
            return new AdmitRelationshipResult(relationship, true);
        }
        catch (DbUpdateException)
        {
            _logger.LogInformation("Concurrent first admission detected");

            await using var replayDb = await _dbFactory.CreateDbContextAsync(cancellationToken);
            var replay = await FindByAdmissionKeyAsync(
                replayDb,
                tenantId,
                participantId,
                evaluationIntentId,
                normalizedProfessionalType,
                cancellationToken
            );
            if (replay is null)
            {
                throw;
            }

            EnsureBindingMatches(replay, professionalAdmissionId, normalizedProfessionalVersion);
            return new AdmitRelationshipResult(replay, false);
        }
    }

    private static bool IsCoreSemanticVersion(string value)
    {
        var components = value.Split('.');
        return components.Length == 3
            && components.All(component =>
                component.Length > 0
                && component.All(char.IsAsciiDigit)
                && (component.Length == 1 || component[0] != '0')
            );
    }

    private static void EnsureBindingMatches(
        EmploymentRelationship relationship,
        Guid? professionalAdmissionId,
        string? professionalVersion
    )
    {
        if (
            professionalAdmissionId.HasValue
            && (
                relationship.ProfessionalAdmissionId != professionalAdmissionId
                || !string.Equals(
                    relationship.ProfessionalVersion,
                    professionalVersion?.Trim(),
                    StringComparison.Ordinal
                )
            )
        )
        {
            throw new ProfessionalAdmissionBindingException();
        }
    }

    private static async Task<bool> IsActiveProfessionalAdmissionAsync(
        EmploymentRelationshipDbContext db,
        Guid admissionId,
        string professionalType,
        string professionalVersion,
        CancellationToken cancellationToken
    )
    {
        if (!db.Database.IsRelational())
        {
            return await db
                .AgentAdmissions.AsNoTracking()
                .AnyAsync(
                    value =>
                        value.AdmissionId == admissionId
                        && value.ProfessionalTypeId == professionalType
                        && value.ProfessionalVersion == professionalVersion
                        && value.State == AgentAdmissionState.Active,
                    cancellationToken
                );
        }

        var connection = db.Database.GetDbConnection();
        if (connection.State != System.Data.ConnectionState.Open)
            await connection.OpenAsync(cancellationToken);
        await using var command = connection.CreateCommand();
        command.CommandText =
            "SELECT business.is_active_professional_admission(@admission_id, @professional_type, @professional_version)";
        foreach (
            var (name, value) in new[]
            {
                ("admission_id", (object)admissionId),
                ("professional_type", professionalType),
                ("professional_version", professionalVersion),
            }
        )
        {
            var parameter = command.CreateParameter();
            parameter.ParameterName = name;
            parameter.Value = value;
            command.Parameters.Add(parameter);
        }
        return await command.ExecuteScalarAsync(cancellationToken) is true;
    }

    public Task<AdmitRelationshipResult> AdmitLegacyAsync(
        Guid tenantId,
        Guid participantId,
        string legacyIdentity,
        string professionalType,
        Guid correlationId,
        CancellationToken cancellationToken
    ) =>
        AdmitAsync(
            tenantId,
            participantId,
            DeriveLegacyEvaluationIntent(legacyIdentity),
            professionalType,
            correlationId,
            cancellationToken
        );

    public async Task<EmploymentRelationship?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        return await db
            .EmploymentRelationships.AsNoTracking()
            .SingleOrDefaultAsync(
                value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                cancellationToken
            );
    }

    public async Task<EmploymentRelationshipListPage> ListAuthorizedAsync(
        Guid tenantId,
        Guid participantId,
        string? cursor,
        int limit,
        CancellationToken cancellationToken
    )
    {
        Guid? afterRelationshipId = null;
        if (!string.IsNullOrWhiteSpace(cursor))
        {
            try
            {
                var decoded = Encoding.UTF8.GetString(Convert.FromBase64String(cursor));
                afterRelationshipId = Guid.Parse(decoded);
            }
            catch (FormatException)
            {
                throw new ArgumentException("Cursor is invalid.", nameof(cursor));
            }
        }

        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        var authorizedIds = db
            .RelationshipParticipants.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.ParticipantId == participantId
                && value.Status == "ACTIVE"
            )
            .Select(value => value.RelationshipId);
        var relationships = await db
            .EmploymentRelationships.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId && authorizedIds.Contains(value.RelationshipId)
            )
            .OrderByDescending(value => value.UpdatedAt)
            .ThenBy(value => value.RelationshipId)
            .ToListAsync(cancellationToken);

        var start = 0;
        if (afterRelationshipId.HasValue)
        {
            var cursorIndex = relationships.FindIndex(value =>
                value.RelationshipId == afterRelationshipId.Value
            );
            if (cursorIndex < 0)
                throw new ArgumentException("Cursor is invalid.", nameof(cursor));
            start = cursorIndex + 1;
        }

        var page = relationships.Skip(start).Take(limit + 1).ToArray();
        var selected = page.Take(limit).ToArray();
        var selectedIds = selected.Select(value => value.RelationshipId).ToArray();
        var goals = await db
            .RelationshipGoals.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId && selectedIds.Contains(value.RelationshipId)
            )
            .OrderByDescending(value => value.UpdatedAt)
            .ToListAsync(cancellationToken);
        var trialStatuses = await db
            .RelationshipTrialBindings.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId && selectedIds.Contains(value.RelationshipId)
            )
            .ToDictionaryAsync(
                value => value.RelationshipId,
                value => value.Status,
                cancellationToken
            );
        var skills = await db
            .RelationshipSkillConfigurations.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId && selectedIds.Contains(value.RelationshipId)
            )
            .GroupBy(value => value.RelationshipId)
            .Select(group => new
            {
                RelationshipId = group.Key,
                Enabled = group.Count(value =>
                    value.Status == "ACTIVE"
                    || value.Status == "ENABLED"
                    || value.Status == "APPROVED"
                ),
                Pending = group.Count(value =>
                    value.Status != "ACTIVE"
                    && value.Status != "ENABLED"
                    && value.Status != "APPROVED"
                ),
            })
            .ToDictionaryAsync(value => value.RelationshipId, cancellationToken);
        var items = selected
            .Select(relationship => new EmploymentRelationshipListItem(
                relationship,
                goals
                    .FirstOrDefault(goal =>
                        goal.RelationshipId == relationship.RelationshipId
                        && goal.Status is not ("RETIRED" or "SUPERSEDED")
                    )
                    ?.Goal,
                trialStatuses.GetValueOrDefault(relationship.RelationshipId),
                skills.GetValueOrDefault(relationship.RelationshipId)?.Enabled ?? 0,
                skills.GetValueOrDefault(relationship.RelationshipId)?.Pending ?? 0
            ))
            .ToArray();
        var nextCursor =
            page.Length > limit
                ? Convert.ToBase64String(
                    Encoding.UTF8.GetBytes(selected[^1].RelationshipId.ToString())
                )
                : null;
        return new EmploymentRelationshipListPage(items, nextCursor);
    }

    public async Task<bool> IsActiveParticipantAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        return await db
            .RelationshipParticipants.AsNoTracking()
            .AnyAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ParticipantId == participantId
                    && value.Status == "ACTIVE",
                cancellationToken
            );
    }

    public async Task<RelationshipParticipantRole?> GetActiveRoleAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        var role = await db
            .RelationshipParticipants.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.ParticipantId == participantId
                && value.Status == "ACTIVE"
            )
            .OrderBy(value => value.Role == RelationshipParticipantRole.Employer ? 0 : 1)
            .Select(value => (RelationshipParticipantRole?)value.Role)
            .FirstOrDefaultAsync(cancellationToken);
        if (role != RelationshipParticipantRole.RelationshipManager)
            return role;
        // One named delegate per client (FD-5): with two active delegates none is named, so neither has standing (fails closed).
        var delegates = await db
            .RelationshipParticipants.AsNoTracking()
            .CountAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.Role == RelationshipParticipantRole.RelationshipManager
                    && value.Status == "ACTIVE",
                cancellationToken
            );
        return delegates > 1 ? null : role;
    }

    public async Task<bool> EnsureHireEmployerRoleAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        Guid correlationId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        var relationship = await db.EmploymentRelationships.SingleOrDefaultAsync(
            value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
            cancellationToken
        );
        if (relationship is null)
            throw new KeyNotFoundException("Relationship not found.");
        var bindings = await db
            .RelationshipParticipants.Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.ParticipantId == participantId
                && value.Status == "ACTIVE"
            )
            .ToListAsync(cancellationToken);
        if (bindings.Any(value => value.Role == RelationshipParticipantRole.Employer))
            return false;
        var evaluator = bindings.SingleOrDefault(value =>
            value.Role == RelationshipParticipantRole.Evaluator
        );
        if (
            evaluator is null
            || relationship.InitiatingParticipantId != participantId
            || relationship.State != EmploymentRelationshipState.Configuring
            || !string.Equals(relationship.AcquisitionMode, "HIRE", StringComparison.Ordinal)
        )
            throw new ConstitutionalActionDeniedException(
                "Employer authority requires an active Hire relationship binding."
            );

        var evidenceId = await _constitutionalGateway.AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            relationship.ProfessionalType,
            "REPAIR_HIRE_EMPLOYER_BINDING",
            correlationId,
            new
            {
                participant_id = participantId,
                prior_role = RelationshipRoleCodec.ToDatabase(evaluator.Role),
                target_role = RelationshipRoleCodec.ToDatabase(
                    RelationshipParticipantRole.Employer
                ),
                prior_binding_evidence_id = evaluator.BoundEvidenceId,
            },
            cancellationToken
        );
        evaluator.Status = "REVOKED";
        evaluator.RevokedEvidenceId = evidenceId;
        evaluator.RevokedAt = DateTimeOffset.UtcNow;
        db.RelationshipParticipants.Add(
            new RelationshipParticipant
            {
                TenantId = tenantId,
                RelationshipId = relationshipId,
                ParticipantId = participantId,
                Role = RelationshipParticipantRole.Employer,
                BoundEvidenceId = evidenceId,
            }
        );
        await db.SaveChangesAsync(cancellationToken);
        return true;
    }

    public async Task<IReadOnlyList<RelationshipStateHistory>> GetTimelineAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        return await db
            .RelationshipStateHistory.AsNoTracking()
            .Where(value => value.TenantId == tenantId && value.RelationshipId == relationshipId)
            .OrderBy(value => value.StateVersion)
            .ToListAsync(cancellationToken);
    }

    public async Task<EmploymentRelationship?> TransitionAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorParticipantId,
        RelationshipParticipantRole actorRole,
        EmploymentRelationshipState targetState,
        Guid correlationId,
        bool explicitEmergencyRelease,
        CancellationToken cancellationToken,
        EmergencyStopReleaseAuthorization? emergencyReleaseAuthorization = null
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        var relationship = await db.EmploymentRelationships.SingleOrDefaultAsync(
            value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
            cancellationToken
        );
        if (relationship is null)
        {
            return null;
        }

        if (!LegalTransitions[relationship.State].Contains(targetState))
        {
            throw new IllegalRelationshipTransitionException(relationship.State, targetState);
        }

        var hasActiveRoleBinding = await db.RelationshipParticipants.AnyAsync(
            value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.ParticipantId == actorParticipantId
                && value.Role == actorRole
                && value.Status == "ACTIVE",
            cancellationToken
        );
        if (!hasActiveRoleBinding)
        {
            throw new ConstitutionalActionDeniedException(
                "Transition authority requires an active same-tenant participant-role binding."
            );
        }

        RelationshipStateHistory? originatingStop = null;
        if (
            relationship.State == EmploymentRelationshipState.StoppedEmergency
            && targetState
                is EmploymentRelationshipState.Active
                    or EmploymentRelationshipState.Paused
        )
        {
            originatingStop = await db
                .RelationshipStateHistory.AsNoTracking()
                .Where(value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ToState == EmploymentRelationshipState.StoppedEmergency
                )
                .OrderByDescending(value => value.StateVersion)
                .FirstOrDefaultAsync(cancellationToken);
            ValidateEmergencyRelease(
                actorRole,
                explicitEmergencyRelease,
                emergencyReleaseAuthorization,
                originatingStop
            );
        }
        else if (
            explicitEmergencyRelease
            && targetState
                is EmploymentRelationshipState.Active
                    or EmploymentRelationshipState.Paused
        )
        {
            // A stop still pending reconciliation (the relationship never reached StoppedEmergency) is completed or retried, never released as an ordinary transition.
            throw new ConstitutionalActionDeniedException(
                "Emergency Stop release requires a completed Stop."
            );
        }

        var actionType = originatingStop is null
            ? "TRANSITION_EMPLOYMENT_RELATIONSHIP"
            : "RELEASE_EMERGENCY_STOP";
        var evidenceId = await _constitutionalGateway.AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            relationship.ProfessionalType,
            actionType,
            correlationId,
            new
            {
                from_state = RelationshipStateCodec.ToDatabase(relationship.State),
                to_state = RelationshipStateCodec.ToDatabase(targetState),
                actor_participant_id = actorParticipantId,
                actor_role = RelationshipRoleCodec.ToDatabase(actorRole),
                explicit_emergency_release = explicitEmergencyRelease,
                originating_stop_evidence_id = originatingStop?.EvidenceId,
                originating_stop_correlation_id = originatingStop?.CorrelationId,
                constitutional_basis = originatingStop is null
                    ? null
                    : $"EMERGENCY_STOP_RELEASE:{originatingStop.EvidenceId:D}",
                release_justification = emergencyReleaseAuthorization?.Justification.Trim(),
            },
            cancellationToken
        );

        var previousState = relationship.State;
        relationship.State = targetState;
        relationship.StateVersion += 1;
        relationship.UpdatedAt = DateTimeOffset.UtcNow;
        relationship.StoppedAt =
            targetState == EmploymentRelationshipState.StoppedEmergency ? DateTimeOffset.UtcNow
            : originatingStop is not null ? null
            : relationship.StoppedAt;
        db.RelationshipStateHistory.Add(
            new RelationshipStateHistory
            {
                TenantId = tenantId,
                RelationshipId = relationshipId,
                StateVersion = relationship.StateVersion,
                FromState = previousState,
                ToState = targetState,
                ActorParticipantId = actorParticipantId,
                ActorRole = actorRole,
                AuthoritySnapshotId = relationship.AuthoritySnapshotId,
                CorrelationId = correlationId,
                EvidenceId = evidenceId,
            }
        );

        // A release appends a RELEASED effective stop state in the same transaction as the relationship transition: dispatch is restored, the
        // halted work is not re-authorised (stopped executions stay terminal), and the latch, the fence row and earlier versions are untouched.
        await using var releaseTransaction =
            originatingStop is not null && db.Database.IsNpgsql()
                ? await db.Database.BeginTransactionAsync(cancellationToken)
                : null;
        await db.SaveChangesAsync(cancellationToken);
        if (originatingStop is not null)
        {
            await EmploymentEffectiveStopState.RecordAsync(
                db.Database,
                tenantId,
                relationshipId,
                EmploymentEffectiveStopState.Released,
                evidenceId.ToString("D"),
                originatingStop.EvidenceId.ToString("D"),
                cancellationToken
            );
            if (releaseTransaction is not null)
                await releaseTransaction.CommitAsync(cancellationToken);
        }
        if (targetState == EmploymentRelationshipState.Terminated)
        {
            await PurgeConnectionsAfterTerminationAsync(
                db,
                tenantId,
                relationshipId,
                cancellationToken
            );
            await TellOwnerHireEndedAsync(tenantId, relationshipId, cancellationToken);
        }
        return relationship;
    }

    /// <summary>
    /// The platform's own notice that the hire has ended. Resolved when needed so the employment service does not depend on the conversation stack, and best
    /// effort: the termination is already committed and the notice never changes it. It states only what the lifecycle already guarantees (nothing new is produced,
    /// scheduled or published, and a stopped relationship cannot publish what was scheduled); it makes no retention, export or refund promise.
    /// </summary>
    private async Task TellOwnerHireEndedAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        try
        {
            if (
                _services?.GetService(typeof(PlatformNotices.IPlatformNotices))
                is PlatformNotices.IPlatformNotices notices
            )
                await notices.PostOnceAsync(
                    tenantId,
                    relationshipId,
                    PlatformNotices.PlatformNoticeKinds.HireEnded,
                    relationshipId.ToString("N"),
                    cancellationToken
                );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            _logger.LogWarning(
                "The hire-ended notice was not posted: relationship={RelationshipId} reason={Reason}",
                relationshipId,
                exception.GetType().Name
            );
        }
    }

    /// <summary>
    /// WC213-R011: when a hire ends and the customer has no other live hire, the customer's provider secrets and connection rows
    /// are removed. A connection belongs to the customer, not to one hire, so a customer who still has another hire keeps it.
    /// </summary>
    private async Task PurgeConnectionsAfterTerminationAsync(
        EmploymentRelationshipDbContext db,
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (_connectionPurge is null)
            return;
        try
        {
            var otherLiveHire = await db.EmploymentRelationships.AnyAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId != relationshipId
                    && value.State != EmploymentRelationshipState.Terminated,
                cancellationToken
            );
            if (!otherLiveHire)
                await _connectionPurge.PurgeTenantConnectionsAsync(
                    tenantId,
                    relationshipId,
                    cancellationToken
                );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The termination is already committed; the purge is repeated by the next one or by an operator.
            _logger.LogWarning(
                "Provider connections were not purged after termination: relationship={RelationshipId} reason={Reason}",
                relationshipId,
                exception.GetType().Name
            );
        }
    }

    public async Task<EmploymentRelationship?> CommitEmergencyStopAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorParticipantId,
        RelationshipParticipantRole actorRole,
        Guid correlationId,
        Guid stopEvidenceId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(cancellationToken);
        await using var transaction = db.Database.IsNpgsql()
            ? await db.Database.BeginTransactionAsync(cancellationToken)
            : null;
        if (transaction is not null)
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"SELECT relationship_id FROM business.employment_relationships WHERE tenant_id = {tenantId} AND relationship_id = {relationshipId} FOR UPDATE",
                cancellationToken
            );
        var relationship = await db.EmploymentRelationships.SingleOrDefaultAsync(
            value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
            cancellationToken
        );
        if (relationship is null)
            return null;
        if (relationship.State == EmploymentRelationshipState.StoppedEmergency)
            return relationship;
        if (
            await db.RelationshipStateHistory.AnyAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ToState == EmploymentRelationshipState.StoppedEmergency
                    && value.EvidenceId == stopEvidenceId,
                cancellationToken
            )
        )
            throw new ConstitutionalActionDeniedException(
                "Emergency Stop evidence cannot be reused after a relationship transition."
            );
        if (
            !LegalTransitions[relationship.State]
                .Contains(EmploymentRelationshipState.StoppedEmergency)
        )
            throw new IllegalRelationshipTransitionException(
                relationship.State,
                EmploymentRelationshipState.StoppedEmergency
            );
        if (transaction is not null)
        {
            var role = RelationshipRoleCodec.ToDatabase(actorRole);
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"SELECT binding_id FROM business.relationship_participants WHERE tenant_id = {tenantId} AND relationship_id = {relationshipId} AND participant_id = {actorParticipantId} AND role = {role} AND status = 'ACTIVE' FOR UPDATE",
                cancellationToken
            );
        }
        var bound = await db.RelationshipParticipants.AnyAsync(
            value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.ParticipantId == actorParticipantId
                && value.Role == actorRole
                && value.Status == "ACTIVE",
            cancellationToken
        );
        if (!bound)
            throw new ConstitutionalActionDeniedException(
                "Emergency Stop requires an active same-tenant participant binding."
            );

        var previousState = relationship.State;
        relationship.State = EmploymentRelationshipState.StoppedEmergency;
        relationship.StateVersion += 1;
        relationship.StoppedAt = DateTimeOffset.UtcNow;
        relationship.UpdatedAt = relationship.StoppedAt.Value;
        db.RelationshipStateHistory.Add(
            new RelationshipStateHistory
            {
                TenantId = tenantId,
                RelationshipId = relationshipId,
                StateVersion = relationship.StateVersion,
                FromState = previousState,
                ToState = EmploymentRelationshipState.StoppedEmergency,
                ActorParticipantId = actorParticipantId,
                ActorRole = actorRole,
                AuthoritySnapshotId = relationship.AuthoritySnapshotId,
                CorrelationId = correlationId,
                EvidenceId = stopEvidenceId,
            }
        );
        await db.SaveChangesAsync(cancellationToken);
        if (transaction is not null)
            await transaction.CommitAsync(cancellationToken);
        return relationship;
    }

    private static void ValidateEmergencyRelease(
        RelationshipParticipantRole actorRole,
        bool explicitEmergencyRelease,
        EmergencyStopReleaseAuthorization? authorization,
        RelationshipStateHistory? originatingStop
    )
    {
        var freshAuthentication =
            authorization is not null
            && authorization.AuthenticatedAt <= DateTimeOffset.UtcNow
            && DateTimeOffset.UtcNow - authorization.AuthenticatedAt <= TimeSpan.FromMinutes(5);
        if (
            !explicitEmergencyRelease
            || actorRole != RelationshipParticipantRole.Employer
            || authorization is null
            || !authorization.IsPortalContext
            || authorization.AuthenticationAssurance != "TIER_4_PORTAL_FRESH"
            || !freshAuthentication
            || authorization.Confirmation != "RELEASE_EMERGENCY_STOP"
            || string.IsNullOrWhiteSpace(authorization.Justification)
            || authorization.Justification.Trim().Length > 500
            || originatingStop is null
            || authorization.OriginatingStopEvidenceId != originatingStop.EvidenceId
            || authorization.OriginatingStopCorrelationId != originatingStop.CorrelationId
        )
        {
            throw new ConstitutionalActionDeniedException(
                "Emergency Stop release requires fresh Tier-4 portal EMPLOYER authorization linked to the active Stop."
            );
        }
    }

    private static Task<EmploymentRelationship?> FindByAdmissionKeyAsync(
        EmploymentRelationshipDbContext db,
        Guid tenantId,
        Guid participantId,
        Guid evaluationIntentId,
        string professionalType,
        CancellationToken cancellationToken
    ) =>
        db
            .EmploymentRelationships.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.InitiatingParticipantId == participantId
                    && value.EvaluationIntentId == evaluationIntentId
                    && value.ProfessionalType == professionalType,
                cancellationToken
            );

    private static ISet<EmploymentRelationshipState> Set(
        params EmploymentRelationshipState[] states
    ) => new HashSet<EmploymentRelationshipState>(states);

    private static Guid DeriveLegacyEvaluationIntent(string legacyIdentity)
    {
        var digest = SHA256.HashData(Encoding.UTF8.GetBytes($"WC057:LEGACY:{legacyIdentity}"));
        return new Guid(digest.AsSpan(0, 16));
    }
}

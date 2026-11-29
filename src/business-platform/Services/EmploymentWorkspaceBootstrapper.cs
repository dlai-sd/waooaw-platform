// Implements: architecture/reference/conversational-employment-workspace.md §9A.2 Creation
// Implements: architecture/reference/conversational-employment-workspace.md §9A.3 Self-healing
// Constitutional basis: C-059 (Implementation Traceability), C-049, C-063, ADR-051, ADR-057

using System.Text.Json;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>The manifest version a Business Platform deployment is bound to for one admitted agent version.</summary>
public sealed class AdmittedManifestBinding
{
    public string AgentType { get; set; } = string.Empty;
    public string AgentVersion { get; set; } = string.Empty;
    public string ManifestVersion { get; set; } = string.Empty;
}

public sealed class EmploymentWorkspaceOptions
{
    public const string SectionName = "EmploymentWorkspace";

    /// <summary>
    /// The admission contract carries no manifest version, so the deployment names the manifest each admitted agent
    /// version was qualified with (the agent's compatibility tuple). An agent version without a binding gets no workspace.
    /// </summary>
    public List<AdmittedManifestBinding> AdmittedManifests { get; set; } = [];

    /// <summary>
    /// The latest approved manifest wins (Founder decision 2026-11-29): several bindings for one agent version resolve to
    /// the highest manifest version. Null means the deployment has no manifest for that agent version.
    /// </summary>
    public AdmittedManifestBinding? ResolveBinding(string? agentType, string? agentVersion) =>
        string.IsNullOrWhiteSpace(agentType) || string.IsNullOrWhiteSpace(agentVersion)
            ? null
            : AdmittedManifests
                .Where(item =>
                    string.Equals(item.AgentType, agentType, StringComparison.Ordinal)
                    && string.Equals(item.AgentVersion, agentVersion, StringComparison.Ordinal)
                    && !string.IsNullOrWhiteSpace(item.ManifestVersion)
                )
                .OrderByDescending(
                    item =>
                        Version.TryParse(item.ManifestVersion, out var parsed)
                            ? parsed
                            : new Version(0, 0),
                    Comparer<Version>.Default
                )
                .ThenByDescending(item => item.ManifestVersion, StringComparer.Ordinal)
                .FirstOrDefault();
}

/// <summary>
/// Whether an agent version carries the experience declaration that is its assurance contract (WC180-R012).
/// Unknown is a transient fault (the manifest owner could not be reached) and never refuses anyone.
/// </summary>
public enum ExperienceDeclarationState
{
    Declared,
    NotDeclared,
    Unknown,
}

/// <summary>Who asks the manifest owner for the admitted manifest; the owner signs the call for this actor.</summary>
public sealed record EmploymentWorkspaceCaller(
    string ActorSubject,
    string EffectiveRole,
    string CorrelationId
);

public enum EmploymentWorkspaceEnsureStatus
{
    AlreadyExists,
    Created,
    NotCreated,
}

public sealed record EmploymentWorkspaceEnsureOutcome(
    EmploymentWorkspaceEnsureStatus Status,
    string Reason
);

/// <summary>
/// Creates workspace version 1 for a relationship exactly once. It derives the version only from the admitted agent
/// version's manifest, never overwrites an existing version and never fabricates content when the manifest declares no
/// experience (ADR-057, specification §9A).
/// </summary>
public sealed class EmploymentWorkspaceBootstrapper(
    ConversationalEmploymentService employment,
    IAdmittedExperienceManifestSource manifests,
    IOptions<EmploymentWorkspaceOptions> options,
    TimeProvider clock,
    ILogger<EmploymentWorkspaceBootstrapper> logger
)
{
    public const string Admission = "ADMISSION";
    public const string SelfHeal = "SELF_HEAL";
    public const string FirstWorkspaceVersion = "ws-1";
    public const string ProtocolContractVersion = "1.0-candidate";
    public const string UnobservedWbeSourceVersion = "wbe-not-observed";

    private const string TrialMode = "TRIAL_ADVISORY";
    private static readonly TimeSpan NotCreatedWarningInterval = TimeSpan.FromHours(1);
    private static readonly System.Collections.Concurrent.ConcurrentDictionary<
        string,
        DateTimeOffset
    > WarnedAt = new();
    private const string HireMode = "ACTIVE_BOUNDED";
    private const int MaximumSkillRefLength = 128;

    public async Task<EmploymentWorkspaceEnsureOutcome> EnsureAsync(
        EmploymentRelationship relationship,
        EmploymentWorkspaceCaller caller,
        string trigger,
        CancellationToken ct
    )
    {
        var tenantHash = WorkbenchProjectionService.Hash(relationship.TenantId);
        var relationshipHash = WorkbenchProjectionService.Hash(relationship.RelationshipId);
        try
        {
            var existing = employment.GetWorkspace(
                relationship.TenantId,
                relationship.RelationshipId
            );
            if (existing is not null)
                return new(EmploymentWorkspaceEnsureStatus.AlreadyExists, "EXISTS");
            var read = await ReadDeclarationAsync(relationship, caller, ct);
            if (read.Declaration is null || read.ManifestVersion is null)
                return NotCreated(trigger, tenantHash, relationshipHash, read.Reason);
            var snapshot = Build(
                relationship,
                read.ManifestVersion,
                read.Declaration,
                clock.GetUtcNow(),
                FirstWorkspaceVersion
            );
            try
            {
                employment.RegisterWorkspace(snapshot);
            }
            catch (EmploymentProtocolException conflict)
                when (conflict.Code == "EMPLOYMENT_VERSION_CONFLICT")
            {
                // A concurrent admission or another replica already wrote version 1; it stays untouched.
                return new(EmploymentWorkspaceEnsureStatus.AlreadyExists, "EXISTS");
            }
            if (trigger == SelfHeal)
                logger.LogWarning(
                    "employment_workspace_repaired tenant={TenantHash} relationship={RelationshipHash} version={Version}",
                    tenantHash,
                    relationshipHash,
                    snapshot.WorkspaceVersion
                );
            else
                logger.LogInformation(
                    "employment_workspace_created tenant={TenantHash} relationship={RelationshipHash} version={Version}",
                    tenantHash,
                    relationshipHash,
                    snapshot.WorkspaceVersion
                );
            return new(EmploymentWorkspaceEnsureStatus.Created, "CREATED");
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            var kind = exception is EmploymentProtocolException protocol
                ? protocol.Code
                : exception.GetType().Name;
            logger.LogWarning(
                "employment_workspace_ensure_failed trigger={Trigger} tenant={TenantHash} relationship={RelationshipHash} kind={Kind}",
                trigger,
                tenantHash,
                relationshipHash,
                kind
            );
            return new(EmploymentWorkspaceEnsureStatus.NotCreated, "FAILED");
        }
    }

    private EmploymentWorkspaceEnsureOutcome NotCreated(
        string trigger,
        string tenantHash,
        string relationshipHash,
        string reason
    )
    {
        // Every page read retries the repair, so one broken relationship would log on each read.
        var now = clock.GetUtcNow();
        var key = relationshipHash + ":" + reason;
        if (WarnedAt.Count > 10_000)
            WarnedAt.Clear();
        var due =
            !WarnedAt.TryGetValue(key, out var last) || now - last >= NotCreatedWarningInterval;
        if (due)
            WarnedAt[key] = now;
        logger.Log(
            due ? LogLevel.Warning : LogLevel.Debug,
            "employment_workspace_not_created trigger={Trigger} tenant={TenantHash} relationship={RelationshipHash} reason={Reason}",
            trigger,
            tenantHash,
            relationshipHash,
            reason
        );
        return new(EmploymentWorkspaceEnsureStatus.NotCreated, reason);
    }

    /// <summary>
    /// Answers whether the agent version can be assured to a customer, before any relationship exists. The signed
    /// manifest call needs a relationship and tenant, so the caller passes the ones the acquisition plans to create.
    /// </summary>
    public async Task<ExperienceDeclarationState> ProbeAsync(
        string agentType,
        string agentVersion,
        Guid tenantId,
        Guid relationshipId,
        EmploymentWorkspaceCaller caller,
        CancellationToken ct
    )
    {
        try
        {
            var read = await ReadDeclarationAsync(
                agentType,
                agentVersion,
                tenantId,
                relationshipId,
                caller,
                ct
            );
            logger.LogInformation(
                "employment_experience_probe tenant={TenantHash} state={State} reason={Reason}",
                WorkbenchProjectionService.Hash(tenantId),
                read.State,
                read.Reason
            );
            return read.State;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger.LogWarning(
                "employment_experience_probe_failed tenant={TenantHash} kind={Kind}",
                WorkbenchProjectionService.Hash(tenantId),
                exception.GetType().Name
            );
            return ExperienceDeclarationState.Unknown;
        }
    }

    private sealed record ManifestRead(
        ExperienceDeclaration? Declaration,
        string? ManifestVersion,
        string Reason,
        ExperienceDeclarationState State
    );

    private Task<ManifestRead> ReadDeclarationAsync(
        EmploymentRelationship relationship,
        EmploymentWorkspaceCaller caller,
        CancellationToken ct
    ) =>
        ReadDeclarationAsync(
            relationship.ProfessionalType,
            relationship.ProfessionalVersion,
            relationship.TenantId,
            relationship.RelationshipId,
            caller,
            ct
        );

    private async Task<ManifestRead> ReadDeclarationAsync(
        string agentType,
        string? agentVersion,
        Guid tenantId,
        Guid relationshipId,
        EmploymentWorkspaceCaller caller,
        CancellationToken ct
    )
    {
        if (string.IsNullOrWhiteSpace(agentType) || string.IsNullOrWhiteSpace(agentVersion))
            return new(null, null, "AGENT_VERSION_UNKNOWN", ExperienceDeclarationState.NotDeclared);
        // A newer manifest later adds a workspace version, it never rewrites version 1.
        var binding = options.Value.ResolveBinding(agentType, agentVersion);
        if (binding is null)
            return new(null, null, "MANIFEST_NOT_BOUND", ExperienceDeclarationState.NotDeclared);
        // The manifest source caches and shares its documents, so this one is never disposed here.
        var read = await manifests.ReadOutcomeAsync(
            new AdmittedManifestRequest(
                agentType,
                agentVersion,
                binding.ManifestVersion,
                caller.ActorSubject,
                caller.EffectiveRole,
                tenantId,
                relationshipId,
                caller.CorrelationId
            ),
            ct
        );
        // Unknown, never NotDeclared: neither an outage nor an unsupported version may refuse a Trial (WC180-R012).
        if (read.Document is not { } manifest)
            return new(
                null,
                null,
                read.Reason ?? AdmittedManifestReasons.Unavailable,
                ExperienceDeclarationState.Unknown
            );
        var root = manifest.RootElement;
        if (
            Text(root, "agentType") != agentType
            || Text(root, "agentVersion") != agentVersion
            || Text(root, "manifestVersion") != binding.ManifestVersion
        )
            return new(
                null,
                null,
                "MANIFEST_IDENTITY_MISMATCH",
                ExperienceDeclarationState.NotDeclared
            );
        var scan = ExperienceManifestScanner.Scan(root);
        if (scan.ExperienceCapable)
            return new(
                scan.Declaration,
                binding.ManifestVersion,
                "DECLARED",
                ExperienceDeclarationState.Declared
            );
        return new(
            null,
            null,
            scan.State == ExperienceScanResult.NotDeclared
                ? "EXPERIENCE_NOT_DECLARED"
                : "EXPERIENCE_INCOMPATIBLE",
            ExperienceDeclarationState.NotDeclared
        );
    }

    private static string? Text(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object
        && element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    /// <summary>
    /// Version 1 states only what the Business Platform knows at admission: induction not started, no plan,
    /// operations locked, performance not established. Every declared Skill is locked until induction and a plan allow it.
    /// </summary>
    public static EmploymentWorkspaceSnapshot Build(
        EmploymentRelationship relationship,
        string manifestVersion,
        ExperienceDeclaration declaration,
        DateTimeOffset now,
        string workspaceVersion
    )
    {
        var skillRefs = declaration
            .Cadence.Select(item => item.SkillId)
            .Concat(declaration.Components.Select(item => item.SkillId ?? string.Empty))
            .Where(item => !string.IsNullOrWhiteSpace(item) && item.Length <= MaximumSkillRefLength)
            .Distinct(StringComparer.Ordinal)
            .Order(StringComparer.Ordinal)
            .ToArray();
        var ownSource = JsonSerializer.SerializeToElement(
            new
            {
                owner = "BP",
                contractVersion = ProtocolContractVersion,
                sourceVersion = workspaceVersion,
                state = "CURRENT",
                observedAt = now,
            }
        );
        var commercialSource = JsonSerializer.SerializeToElement(
            new
            {
                owner = "WBE",
                contractVersion = ProtocolContractVersion,
                sourceVersion = UnobservedWbeSourceVersion,
                state = "UNKNOWN",
                observedAt = now,
                limitation = "Commercial state has not been read for this workspace yet.",
            }
        );
        JsonElement Phase(string phase) =>
            JsonSerializer.SerializeToElement(
                new
                {
                    phase,
                    status = "NOT_STARTED",
                    progress = new
                    {
                        mandatoryTotal = 0,
                        mandatoryCompleted = 0,
                        optionalTotal = 0,
                        optionalCompleted = 0,
                        blockedCount = 0,
                        deferredCount = 0,
                    },
                    completedItems = Array.Empty<object>(),
                    inProgressItems = Array.Empty<object>(),
                    pendingItems = Array.Empty<object>(),
                    blockers = Array.Empty<object>(),
                    assumptions = Array.Empty<string>(),
                    dependencies = Array.Empty<object>(),
                    milestones = Array.Empty<object>(),
                    calendarCommitments = Array.Empty<object>(),
                    evidenceState = "CURRENT",
                    sourceFreshness = now,
                    limitations = Array.Empty<string>(),
                    availableCommands = Array.Empty<object>(),
                    sources = new[] { ownSource },
                }
            );
        var phases = new Dictionary<string, JsonElement>(StringComparer.Ordinal)
        {
            ["INDUCTION"] = Phase("INDUCTION"),
            ["PLANNING"] = Phase("PLANNING"),
            ["OPERATIONS"] = Phase("OPERATIONS"),
        };
        var readiness = JsonSerializer.SerializeToElement(
            new
            {
                induction = "NOT_STARTED",
                plan = "NO_PLAN",
                operations = "LOCKED",
                performance = "NOT_ESTABLISHED",
                eligibleSkillRefs = Array.Empty<string>(),
                lockedSkillRefs = skillRefs,
                unmetConditions = new[] { "Induction has not started." },
                sources = new[] { ownSource },
            }
        );
        var trial =
            relationship.State == EmploymentRelationshipState.TrialActive
            || string.Equals(relationship.AcquisitionMode, "TRIAL", StringComparison.Ordinal);
        var workspace = JsonSerializer.SerializeToElement(
            new
            {
                schemaVersion = "1.0",
                protocolVersion = "1.0-candidate",
                relationshipId = relationship.RelationshipId,
                workspaceVersion,
                agentType = relationship.ProfessionalType,
                agentVersion = relationship.ProfessionalVersion,
                manifestVersion,
                readiness,
                phases = new[] { phases["INDUCTION"], phases["PLANNING"], phases["OPERATIONS"] },
                operations = new
                {
                    mode = trial ? TrialMode : HireMode,
                    eligibility = "LOCKED",
                    eligibleSkillRefs = Array.Empty<string>(),
                    lockedSkillRefs = skillRefs,
                    permittedOperationClasses = Array.Empty<string>(),
                    stopReachable = true,
                    commercialSource,
                },
                sources = new[] { ownSource },
                limitations = Array.Empty<string>(),
                availableCommands = Array.Empty<object>(),
                authoritativeCursor = workspaceVersion,
                producedAt = now,
            }
        );
        return new EmploymentWorkspaceSnapshot(
            relationship.TenantId,
            relationship.RelationshipId,
            workspaceVersion,
            manifestVersion,
            workspace,
            phases,
            readiness,
            new Dictionary<string, JsonElement>(),
            null,
            1,
            UnobservedWbeSourceVersion
        );
    }
}

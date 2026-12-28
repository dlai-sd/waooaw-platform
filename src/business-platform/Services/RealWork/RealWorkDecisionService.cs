// Implements: architecture/reference/product/ae02-real-work-solution-contract.md DC-3 Decision steps (WC170-R006)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R063
// Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R019, WC215-R021, WC215-R025, WC215-R026, WC215-R027, WC215-R031
// Constitutional basis: C-001, C-005, C-023, C-059, C-063
// IB: IB-170

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Services.RealWork;

public static class DecisionKinds
{
    public const string Approval = "APPROVAL";
    public const string ScopeConfirmation = "SCOPE_CONFIRMATION";
    public const string AcceptArtifactVersion = "ACCEPT_ARTIFACT_VERSION";
    public const string ConfirmScopeBoundary = "CONFIRM_SCOPE_BOUNDARY";

    public static bool IsDecisionCommand(string commandKind) =>
        commandKind is AcceptArtifactVersion or ConfirmScopeBoundary;
}

/// <summary>Where and when the owner confirmed an artifact may publish: platform, the connected account and the scheduled window (C5).</summary>
public sealed record ScopeBinding(
    string Platform,
    string AccountId,
    DateOnly WindowStart,
    DateOnly WindowEnd
);

public sealed record DecisionView(
    string Kind,
    Guid ArtifactId,
    string ArtifactDigest,
    Guid EvidenceId,
    Guid ActorId,
    long? DecisionSpaceVersion,
    DateTimeOffset DecidedAt,
    ScopeBinding? Scope = null
);

/// <summary>
/// Approval expiry (pack F, F2). Off by default: <c>Enabled</c> is <c>SkillEngine:ApprovalExpiryEnabled</c>. When on, an approval
/// or a scope confirmation older than the window of its artifact type does not authorise anything, and a missing window refuses.
/// </summary>
public sealed record ApprovalExpiryPolicy(bool Enabled, IApprovalWindows Windows);

/// <summary>
/// The two customer decisions as two steps, two labels and two evidence records. A consequential step is executable
/// only when the artifact is locked, not superseded, and BOTH records exist for its exact digest.
/// </summary>
public sealed record ArtifactDecisionState(
    Guid ArtifactId,
    string ArtifactDigest,
    string ArtifactStatus,
    DecisionView? Approval,
    DecisionView? ScopeConfirmation,
    bool Executable,
    string? BlockedReason
);

/// <summary>The Decision Space version a relationship is governed by now. A scope confirmation given under an older one is stale.</summary>
public interface IDecisionSpaceVersions
{
    long? Current(Guid tenantId, Guid relationshipId);
}

public sealed class WorkspaceDecisionSpaceVersions(ConversationalEmploymentService employment)
    : IDecisionSpaceVersions
{
    public long? Current(Guid tenantId, Guid relationshipId) =>
        employment.GetWorkspace(tenantId, relationshipId)?.DecisionSpaceVersion;
}

public sealed class RealWorkDecisionService(
    IRealWorkLedger ledger,
    RealWorkArtifactService artifacts,
    IRelationshipConstitutionalGateway constitutional,
    TimeProvider clock,
    IDecisionSpaceVersions? versions = null,
    ApprovalDecidedNotifier? notifier = null,
    ApprovalExpiryPolicy? expiry = null,
    IApprovalPolicyRecheck? policyRecheck = null,
    Autonomous.IStandingEffectGate? standing = null
)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private sealed record Entry(long Sequence, DecisionView View);

    /// <summary>"Do you approve this exact version?" The caller's participant check has already run; CE re-checks.</summary>
    public async Task<DecisionView> ApproveAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorId,
        string professionalType,
        Guid artifactId,
        string artifactDigest,
        Guid commandId,
        long decisionSpaceVersion,
        CancellationToken cancellationToken
    )
    {
        var artifact = BindExactVersion(tenantId, relationshipId, artifactId, artifactDigest);
        if (artifact.Status is not (ArtifactStatus.Proposed or ArtifactStatus.Locked))
            throw new RealWorkConflictException("REAL_WORK_ARTIFACT_STATE_CONFLICT");
        artifacts.RefuseChangedPin(artifact);
        var priorApprovals = All(tenantId, relationshipId, DecisionKinds.Approval, artifactId);
        var existing = priorApprovals.LastOrDefault()?.View;
        // An approval past its window is not an approval: a fresh owner act records a new one (F2).
        if (existing is not null && !Elapsed(existing, artifact.ArtifactType))
        {
            artifacts.Lock(
                tenantId,
                relationshipId,
                artifactId,
                artifactDigest,
                existing.EvidenceId
            );
            return existing;
        }
        await RefuseIfRestrictedNowAsync(
            tenantId,
            relationshipId,
            artifact,
            commandId,
            cancellationToken
        );
        await RefuseIfPendingRecheckAsync(tenantId, relationshipId, artifactId, cancellationToken);
        var evidenceId = await constitutional.AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            professionalType,
            $"EMPLOYMENT_{DecisionKinds.AcceptArtifactVersion}",
            commandId,
            new
            {
                relationshipId,
                artifactId,
                artifactDigest,
                artifactType = artifact.ArtifactType,
                artifactVersion = artifact.Version,
                actorId,
            },
            checked((int)decisionSpaceVersion),
            cancellationToken
        );
        if (evidenceId == Guid.Empty)
            throw new RealWorkConflictException("REAL_WORK_APPROVAL_EVIDENCE_REQUIRED");
        var decision = Record(
            tenantId,
            relationshipId,
            DecisionKinds.Approval,
            artifactId,
            artifactDigest,
            evidenceId,
            actorId,
            null,
            priorApprovals.Count
        );
        artifacts.Lock(tenantId, relationshipId, artifactId, artifactDigest, evidenceId);
        Announce(tenantId, relationshipId, decision);
        return decision;
    }

    /// <summary>"Is it within what this agent may do for you, and who may do it?" Needs the approved exact version first.</summary>
    public Task<DecisionView> ConfirmScopeAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorId,
        string professionalType,
        Guid artifactId,
        string artifactDigest,
        Guid commandId,
        long decisionSpaceVersion,
        CancellationToken cancellationToken
    ) =>
        ConfirmScopeAsync(
            tenantId,
            relationshipId,
            actorId,
            professionalType,
            artifactId,
            artifactDigest,
            commandId,
            decisionSpaceVersion,
            null,
            cancellationToken
        );

    /// <summary>
    /// The scope act with its target (C5). A confirmation for another target, another Decision Space version or older than the
    /// current approval is a new record; the same target and version again returns the record that stands.
    /// </summary>
    public async Task<DecisionView> ConfirmScopeAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorId,
        string professionalType,
        Guid artifactId,
        string artifactDigest,
        Guid commandId,
        long decisionSpaceVersion,
        ScopeBinding? binding,
        CancellationToken cancellationToken
    )
    {
        var artifact = BindExactVersion(tenantId, relationshipId, artifactId, artifactDigest);
        artifacts.RefuseChangedPin(artifact);
        var approval = All(tenantId, relationshipId, DecisionKinds.Approval, artifactId)
            .LastOrDefault();
        if (
            artifact.Status != ArtifactStatus.Locked
            || approval is null
            || Elapsed(approval.View, artifact.ArtifactType)
        )
            throw new RealWorkConflictException("REAL_WORK_APPROVAL_REQUIRED_FIRST");
        var priorScopes = All(
            tenantId,
            relationshipId,
            DecisionKinds.ScopeConfirmation,
            artifactId
        );
        var existing = priorScopes.LastOrDefault(entry => entry.Sequence > approval.Sequence)?.View;
        if (
            existing is not null
            && (
                binding is null
                || (
                    existing.Scope == binding
                    && existing.DecisionSpaceVersion == decisionSpaceVersion
                    && !Elapsed(existing, artifact.ArtifactType)
                )
            )
        )
            return existing;
        var parameters = new Dictionary<string, object?>
        {
            ["relationshipId"] = relationshipId,
            ["artifactId"] = artifactId,
            ["artifactDigest"] = artifactDigest,
            ["artifactType"] = artifact.ArtifactType,
            ["decisionSpaceVersion"] = decisionSpaceVersion,
            ["actorId"] = actorId,
        };
        if (binding is not null)
        {
            parameters["platform"] = binding.Platform;
            parameters["accountId"] = binding.AccountId;
            parameters["windowStart"] = binding.WindowStart.ToString("O");
            parameters["windowEnd"] = binding.WindowEnd.ToString("O");
        }
        var evidenceId = await constitutional.AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            professionalType,
            $"EMPLOYMENT_{DecisionKinds.ConfirmScopeBoundary}",
            commandId,
            parameters,
            checked((int)decisionSpaceVersion),
            cancellationToken
        );
        if (evidenceId == Guid.Empty)
            throw new RealWorkConflictException("REAL_WORK_SCOPE_EVIDENCE_REQUIRED");
        var confirmed = Record(
            tenantId,
            relationshipId,
            DecisionKinds.ScopeConfirmation,
            artifactId,
            artifactDigest,
            evidenceId,
            actorId,
            decisionSpaceVersion,
            priorScopes.Count,
            binding
        );
        Announce(tenantId, relationshipId, confirmed);
        return confirmed;
    }

    public ArtifactDecisionState Check(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string? artifactDigest
    )
    {
        var artifact = artifacts.Get(tenantId, relationshipId, artifactId);
        if (artifact is null)
            return new(
                artifactId,
                artifactDigest ?? "",
                "UNKNOWN",
                null,
                null,
                false,
                "ARTIFACT_NOT_FOUND"
            );
        var approvalEntry = All(tenantId, relationshipId, DecisionKinds.Approval, artifactId)
            .LastOrDefault();
        var approval = approvalEntry?.View;
        // A scope confirmation older than the approval stood behind an approval that is gone.
        var scope = All(tenantId, relationshipId, DecisionKinds.ScopeConfirmation, artifactId)
            .LastOrDefault(entry =>
                approvalEntry is not null && entry.Sequence > approvalEntry.Sequence
            )
            ?.View;
        var current = versions?.Current(tenantId, relationshipId);
        var reason =
            artifact.Status != ArtifactStatus.Locked ? $"ARTIFACT_{artifact.Status}"
            : artifacts.PinRefusal(artifact) is { } pinRefusal ? pinRefusal
            : !string.Equals(artifact.Digest, artifactDigest, StringComparison.Ordinal)
                ? "DIGEST_MISMATCH"
            : approval is null || approval.ArtifactDigest != artifact.Digest ? "APPROVAL_MISSING"
            : ExpiryReason(artifact.ArtifactType, approval, null) is { } approvalExpiry
                ? approvalExpiry
            : scope is null || scope.ArtifactDigest != artifact.Digest
                ? "SCOPE_CONFIRMATION_MISSING"
            : ExpiryReason(artifact.ArtifactType, approval, scope)
                ?? (
                    current is not null && scope.DecisionSpaceVersion != current
                        ? "SCOPE_CONFIRMATION_STALE"
                        : null
                );
        // An expired approval is evaluated, not stored: the artifact is shown as back to PROPOSED for a fresh decision (F2).
        var status = reason is "APPROVAL_EXPIRED" or "SCOPE_CONFIRMATION_EXPIRED"
            ? ArtifactStatus.Proposed
            : artifact.Status;
        return new(artifactId, artifact.Digest, status, approval, scope, reason is null, reason);
    }

    private string? ExpiryReason(string artifactType, DecisionView approval, DecisionView? scope)
    {
        if (expiry is not { Enabled: true })
            return null;
        if (expiry.Windows.HoursFor(artifactType) is not { } hours)
            return "APPROVAL_WINDOW_NOT_CONFIGURED";
        if (Past(approval, hours))
            return "APPROVAL_EXPIRED";
        return scope is not null && Past(scope, hours) ? "SCOPE_CONFIRMATION_EXPIRED" : null;
    }

    private bool Past(DecisionView decision, int hours) =>
        clock.GetUtcNow() - decision.DecidedAt > TimeSpan.FromHours(hours);

    /// <summary>True only when expiry is on, a window exists for the type and the decision is older than it.</summary>
    private bool Elapsed(DecisionView decision, string artifactType) =>
        expiry is { Enabled: true }
        && expiry.Windows.HoursFor(artifactType) is { } hours
        && Past(decision, hours);

    // WC213-R063: tell the dispatcher once per recorded decision; the push never blocks or fails the owner's act.
    private void Announce(Guid tenantId, Guid relationshipId, DecisionView decision) =>
        notifier?.Dispatch(
            new ApprovalDecidedNotice(
                tenantId,
                relationshipId,
                decision.ArtifactId,
                decision.ArtifactDigest,
                decision.Kind,
                decision.EvidenceId,
                decision.DecidedAt
            )
        );

    /// <summary>
    /// ADR-074 Amendment 2 decision 10: an output of an autonomous turn whose standing authority was paused or revoked is pending re-evaluation and cannot be approved;
    /// an output whose dispatch cannot be found fails closed. The owner's own earlier decisions, and outputs of turns that finished under valid authority, are untouched.
    /// </summary>
    private async Task RefuseIfPendingRecheckAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        CancellationToken ct
    )
    {
        if (artifacts.OriginOf(tenantId, relationshipId, artifactId) is not { } origin)
            return;
        var effect = standing is null
            ? Autonomous.StandingEffect.Unknown
            : await standing.EvaluateAsync(
                new Autonomous.AutonomousScope(tenantId, relationshipId),
                origin,
                ct
            );
        if (effect is Autonomous.StandingEffect.Revoked or Autonomous.StandingEffect.Unknown)
            throw new RealWorkConflictException("REAL_WORK_PENDING_RECHECK");
    }

    private async Task RefuseIfRestrictedNowAsync(
        Guid tenantId,
        Guid relationshipId,
        ArtifactView artifact,
        Guid commandId,
        CancellationToken ct
    )
    {
        if (policyRecheck is null)
            return;
        var verdict = await policyRecheck.RecheckRestrictionsAsync(
            new PolicyCheckRequest(
                tenantId,
                relationshipId,
                artifact.ArtifactId,
                artifact.Digest,
                commandId.ToString("N"),
                "APPROVAL",
                "approval",
                null,
                "und",
                artifact.PlainLanguageSummary,
                null,
                null,
                null,
                clock.GetUtcNow(),
                artifact.Content
            ),
            ct
        );
        if (verdict.Verdict != Policy.PolicyVerdict.Allow)
            throw new RealWorkConflictException(
                verdict.Verdict == Policy.PolicyVerdict.Block
                    ? "REAL_WORK_APPROVAL_RESTRICTION_REFUSED"
                    : "REAL_WORK_APPROVAL_RESTRICTION_HELD"
            );
    }

    private ArtifactView BindExactVersion(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string artifactDigest
    )
    {
        var artifact =
            artifacts.Get(tenantId, relationshipId, artifactId)
            ?? throw new RealWorkConflictException("REAL_WORK_ARTIFACT_NOT_FOUND");
        if (!string.Equals(artifact.Digest, artifactDigest, StringComparison.Ordinal))
            throw new RealWorkConflictException("REAL_WORK_DIGEST_MISMATCH");
        return artifact;
    }

    private DecisionView Record(
        Guid tenantId,
        Guid relationshipId,
        string kind,
        Guid artifactId,
        string digest,
        Guid evidenceId,
        Guid actorId,
        long? decisionSpaceVersion,
        int earlierOfKind = 0,
        ScopeBinding? scope = null
    )
    {
        var now = clock.GetUtcNow();
        var key = $"{kind}:{artifactId:N}";
        var view = new DecisionView(
            kind,
            artifactId,
            digest,
            evidenceId,
            actorId,
            decisionSpaceVersion,
            now,
            scope
        );
        var record = ledger.Append(
            tenantId,
            relationshipId,
            RealWorkKinds.Decision,
            earlierOfKind == 0 ? key : $"{key}:{earlierOfKind}",
            JsonSerializer.SerializeToElement(view, Json),
            now
        );
        return record.Payload.Deserialize<DecisionView>(Json)!;
    }

    /// <summary>Every decision of one kind on one artifact, oldest first, with its place in the ledger.</summary>
    private IReadOnlyList<Entry> All(
        Guid tenantId,
        Guid relationshipId,
        string kind,
        Guid artifactId
    ) =>
        ledger
            .List(tenantId, relationshipId, RealWorkKinds.Decision)
            .Select(record => new Entry(
                record.Sequence,
                record.Payload.Deserialize<DecisionView>(Json)!
            ))
            .Where(entry => entry.View.Kind == kind && entry.View.ArtifactId == artifactId)
            .ToArray();
}

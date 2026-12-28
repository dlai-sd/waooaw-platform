// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.1 (WC229-R014: an edited, converted or stale version is refused at dispatch; an expired approval or scope confirmation is returned for a fresh decision)
// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, Publish evidence guard (WC215-R029, WC215-R030, WC215-R042, WC215-R044, WC215-R045)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063

using System.Security.Cryptography;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>The approved artifact a content item stands behind: its id, exact digest and type.</summary>
public sealed record ApprovedArtifactLink(
    Guid ArtifactId,
    string ArtifactDigest,
    string ArtifactType
);

/// <summary>Finds the artifact that the owner approved for one exact approved version of one item; null when there is none.</summary>
public interface IApprovedArtifactLinks
{
    Task<ApprovedArtifactLink?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    );
}

/// <summary>The approval window in whole hours for an artifact type; null when none is configured, so the guard refuses.</summary>
public interface IApprovalWindows
{
    int? HoursFor(string artifactType);
}

/// <summary><c>DecisionRef</c> is the Constitutional Engine reference of an allowed execute step; the publication executors cite it (WC217-R023).</summary>
public sealed record PublishGuardVerdict(bool Allowed, string? Reason, Guid? DecisionRef = null);

public interface IPublishEvidenceGuard
{
    bool Enabled { get; }

    /// <summary>
    /// Order: link lookup, <c>RealWorkDecisionService.Check</c>, then the Constitutional Engine execute step with both
    /// evidence ids. A null Decision Space version is read on the server; the caller never supplies a client value.
    /// </summary>
    Task<PublishGuardVerdict> VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        CancellationToken ct
    );

    /// <summary>
    /// The same check, with the closed <c>operation</c> the execute step must carry (U11, WC217-R017). A guard that does not implement it
    /// refuses.
    /// </summary>
    Task<PublishGuardVerdict> VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        string operation,
        CancellationToken ct
    ) => Task.FromResult(new PublishGuardVerdict(false, PublishGuardReasons.OperationNotSupported));

    /// <summary>Records a grant or revoke of publish authority as Constitutional Engine evidence; a denial or an outage throws.</summary>
    Task RecordPublishAuthorityAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        Guid actorId,
        bool granted,
        long? decisionSpaceVersion,
        CancellationToken ct
    ) =>
        throw new ConstitutionalActionDeniedException(
            PublishGuardReasons.AuthorityEvidenceUnsupported
        );

    /// <summary>
    /// True only when the engine DENIED an execute step built from random evidence ids because it could not find that
    /// evidence. An engine that allows it, denies it for another reason or cannot be reached proves nothing.
    /// </summary>
    Task<bool> CanaryDeniesFabricatedEvidenceAsync(CancellationToken ct) => Task.FromResult(false);
}

public static class PublishGuardReasons
{
    public const string LinkMissing = "APPROVED_ARTIFACT_LINK_MISSING";
    public const string LinkUnavailable = "APPROVED_ARTIFACT_LINK_UNAVAILABLE";
    public const string WindowNotConfigured = "APPROVAL_WINDOW_NOT_CONFIGURED";
    public const string DecisionSpaceVersionUnknown = "DECISION_SPACE_VERSION_UNKNOWN";
    public const string EngineUnavailable = "CONSTITUTIONAL_ENGINE_UNAVAILABLE";
    public const string NotExecutable = "ARTIFACT_NOT_EXECUTABLE";
    public const string AuthorityEvidenceUnsupported = "PUBLISH_AUTHORITY_EVIDENCE_UNSUPPORTED";
    public const string EvidenceNotFound = "EVIDENCE_NOT_FOUND";
    public const string OperationNotSupported = "EXECUTE_OPERATION_NOT_SUPPORTED";
}

public static class PublishGuardActions
{
    public const string GrantPublishAuthority = "EMPLOYMENT_GRANT_PUBLISH_AUTHORITY";
    public const string RevokePublishAuthority = "EMPLOYMENT_REVOKE_PUBLISH_AUTHORITY";
}

/// <summary>Stable codes the Agent Operation service returns when the guard or the settings lift guard refuses.</summary>
public static class PublishGuardCodes
{
    public const string EvidenceRefused = "OPERATION_PUBLISH_EVIDENCE_REFUSED";
    public const string AuthorityEvidenceRefused = "OPERATION_PUBLISH_AUTHORITY_EVIDENCE_REFUSED";
    public const string EvidenceVerificationRequired = "CE_EVIDENCE_VERIFICATION_REQUIRED";
}

/// <summary>Configuration key <c>PublishGuard:Enabled</c>; absent means off.</summary>
public sealed record PublishGuardOptions(bool Enabled)
{
    public static PublishGuardOptions From(IConfiguration configuration) =>
        new(
            string.Equals(
                configuration["PublishGuard:Enabled"],
                "true",
                StringComparison.OrdinalIgnoreCase
            )
        );
}

public sealed class PublishEvidenceGuard(
    IApprovedArtifactLinks links,
    IApprovalWindows windows,
    RealWorkDecisionService decisions,
    IRelationshipConstitutionalGateway constitutional,
    IDecisionSpaceVersions versions,
    PublishGuardOptions options
) : IPublishEvidenceGuard
{
    private const int MinimumWindowHours = 1;
    private const int MaximumWindowHours = 72;

    public bool Enabled => options.Enabled;

    public Task<PublishGuardVerdict> VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        CancellationToken ct
    ) =>
        VerifyCoreAsync(
            tenantId,
            relationshipId,
            itemId,
            approvedVersionNo,
            decisionSpaceVersion,
            null,
            ct
        );

    public Task<PublishGuardVerdict> VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        string operation,
        CancellationToken ct
    ) =>
        VerifyCoreAsync(
            tenantId,
            relationshipId,
            itemId,
            approvedVersionNo,
            decisionSpaceVersion,
            operation,
            ct
        );

    private async Task<PublishGuardVerdict> VerifyCoreAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        string? operation,
        CancellationToken ct
    )
    {
        if (!Enabled)
            return new PublishGuardVerdict(true, null);
        ApprovedArtifactLink? link;
        try
        {
            link = await links.FindAsync(tenantId, relationshipId, itemId, approvedVersionNo, ct);
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return Refuse(PublishGuardReasons.LinkUnavailable);
        }
        if (link is null)
            return Refuse(PublishGuardReasons.LinkMissing);

        var state = decisions.Check(tenantId, relationshipId, link.ArtifactId, link.ArtifactDigest);
        if (!state.Executable || state.Approval is null || state.ScopeConfirmation is null)
            return Refuse(state.BlockedReason ?? PublishGuardReasons.NotExecutable);

        var hours = windows.HoursFor(link.ArtifactType);
        if (hours is not (>= MinimumWindowHours and <= MaximumWindowHours))
            return Refuse(PublishGuardReasons.WindowNotConfigured);
        var current = decisionSpaceVersion ?? versions.Current(tenantId, relationshipId);
        if (current is null)
            return Refuse(PublishGuardReasons.DecisionSpaceVersionUnknown);

        try
        {
            var decision = operation is null
                ? await constitutional.ValidateExecuteStepAsync(
                    tenantId,
                    relationshipId,
                    link.ArtifactId,
                    state.ArtifactDigest,
                    state.ArtifactStatus,
                    state.Approval.EvidenceId,
                    state.ScopeConfirmation.EvidenceId,
                    hours.Value,
                    current.Value,
                    ct
                )
                : await constitutional.ValidateExecuteStepAsync(
                    tenantId,
                    relationshipId,
                    link.ArtifactId,
                    state.ArtifactDigest,
                    state.ArtifactStatus,
                    state.Approval.EvidenceId,
                    state.ScopeConfirmation.EvidenceId,
                    hours.Value,
                    current.Value,
                    operation,
                    ct
                );
            return new PublishGuardVerdict(true, null, decision);
        }
        catch (ConstitutionalActionDeniedException denied)
        {
            return Refuse(denied.Message);
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return Refuse(PublishGuardReasons.EngineUnavailable);
        }
    }

    public async Task RecordPublishAuthorityAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        Guid actorId,
        bool granted,
        long? decisionSpaceVersion,
        CancellationToken ct
    )
    {
        var current =
            decisionSpaceVersion
            ?? versions.Current(tenantId, relationshipId)
            ?? throw new ConstitutionalActionDeniedException(
                PublishGuardReasons.DecisionSpaceVersionUnknown
            );
        await constitutional.AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            professionalType,
            granted
                ? PublishGuardActions.GrantPublishAuthority
                : PublishGuardActions.RevokePublishAuthority,
            Guid.NewGuid(),
            new
            {
                relationshipId,
                actorId,
                granted,
            },
            checked((int)current),
            ct
        );
    }

    public async Task<bool> CanaryDeniesFabricatedEvidenceAsync(CancellationToken ct)
    {
        if (!Enabled)
            return false;
        try
        {
            await constitutional.ValidateExecuteStepAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(32)),
                "LOCKED",
                Guid.NewGuid(),
                Guid.NewGuid(),
                MinimumWindowHours,
                1,
                ct
            );
            return false;
        }
        catch (ConstitutionalActionDeniedException denied)
        {
            return denied.Message.Contains(
                PublishGuardReasons.EvidenceNotFound,
                StringComparison.Ordinal
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return false;
        }
    }

    private static PublishGuardVerdict Refuse(string reason) => new(false, reason);
}

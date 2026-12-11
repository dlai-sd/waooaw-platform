// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §2a (Owner approves, Scope), §4.1, §4.3, §9 GF-R015, GF-R017, GF-R018, GF-R019, GF-R020, GF-R024, GF-R027, GF-R029 (WC215-R024 to WC215-R028, WC215-R032, WC215-R036, WC215-R038)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.RealWork;

public static class ApprovalActCodes
{
    public const string ActorNotPermitted = "REAL_WORK_ACT_NOT_PERMITTED";
    public const string KindUnknown = "REAL_WORK_KIND_UNKNOWN";
    public const string KindNotEnabled = "KIND_NOT_ENABLED";
    public const string KindNotApprovable = "REAL_WORK_KIND_NOT_APPROVABLE";
    public const string DecisionSpaceUnknown = "REAL_WORK_DECISION_SPACE_UNKNOWN";
    public const string MediaInvalid = "REAL_WORK_MEDIA_INVALID";
    public const string ScopeTargetChanged = "SCOPE_TARGET_CHANGED";
}

/// <summary>Configuration key <c>PublishGuard:Enabled</c>; absent means off. Approving then records the artifact, the link and the APPROVAL evidence.</summary>
public sealed record ApprovalArtifactOptions(bool Enabled)
{
    public static ApprovalArtifactOptions From(IConfiguration configuration) =>
        new(
            string.Equals(
                configuration["PublishGuard:Enabled"],
                "true",
                StringComparison.OrdinalIgnoreCase
            )
        );
}

/// <summary>Who is acting, as the platform read it from the session (never from the request body).</summary>
public sealed record ApprovalActor(
    Guid TenantId,
    Guid RelationshipId,
    Guid ParticipantId,
    string Audience,
    string ProfessionalType
);

/// <summary>The stored approved row: everything the executor will send is read from it, nothing from the client.</summary>
public sealed record ApprovedItemFacts(
    Guid ItemId,
    string Kind,
    string Title,
    string? Body,
    string? PlatformId,
    JsonElement Payload,
    int ApprovedVersionNo
);

/// <summary>The target of one scope confirmation: this approved version, on this platform, account and day.</summary>
public sealed record ScopeTarget(
    Guid ItemId,
    int ApprovedVersionNo,
    Guid SlotId,
    string PlatformId,
    string AccountId,
    DateOnly WindowStart,
    DateOnly WindowEnd
);

public sealed record ScopeTargetVerdict(bool Unchanged, string? Reason);

/// <summary>What the policy check said about one exact digest (group I). Only <c>ALLOW</c> carries nothing for the owner to read first.</summary>
public sealed record PolicyVerdict(string Outcome, string RuleSetVersion);

public static class PolicyOutcomes
{
    public const string Allow = "ALLOW";
    public const string AllowWithChanges = "ALLOW_WITH_CHANGES";
    public const string Block = "BLOCK";

    /// <summary>A hold the owner cannot approve away: the policy service could not answer (ADR-067).</summary>
    public const string HoldSystem = "HOLD_SYSTEM";
}

/// <summary>The verdict stored against an artifact digest. A text change is a new digest, so a stale verdict never covers an edited text.</summary>
public interface IArtifactPolicyVerdicts
{
    PolicyVerdict? For(Guid tenantId, Guid relationshipId, Guid artifactId, string digest);
}

/// <summary>
/// The owner's two acts as two records (pack F section 2a). Act 1 turns the approved row of an item into the exact artifact, stores the
/// link and records <c>APPROVAL</c>; act 2 records <c>SCOPE_CONFIRMATION</c> for one platform, account and window. Only the owner or the
/// named delegate may do either, never an agent, a steward or the system, and no value from the client reaches a digest or a version.
/// </summary>
public class ApprovalArtifactService(
    RealWorkArtifactService artifacts,
    RealWorkDecisionService decisions,
    IApprovedArtifactLinkStore links,
    IApprovedOfferStore offers,
    IDecisionSpaceVersions versions,
    TimeProvider clock,
    ApprovalArtifactOptions options,
    IArtifactPolicyVerdicts? policy = null
)
{
    private const string Boundary =
        "Only this exact content, to the platform and account confirmed when it is scheduled.";

    public virtual bool Enabled => options.Enabled;

    /// <summary>
    /// F: an artifact whose policy verdict is <c>ALLOW_WITH_CHANGES</c> or <c>BLOCK</c> is not shown as ready to approve and cannot be
    /// approved. No stored verdict is group I's own question and does not block here.
    /// </summary>
    public virtual bool ReadyToApprove(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string digest
    ) =>
        policy?.For(tenantId, relationshipId, artifactId, digest)?.Outcome
            is not (
                PolicyOutcomes.AllowWithChanges
                or PolicyOutcomes.Block
                or PolicyOutcomes.HoldSystem
            );

    /// <summary>
    /// Act 1. Idempotent and replay-safe: the artifact is found by its digest, the evidence by a deterministic command id and the link
    /// by its key, so a retry after a failure in the Constitutional Engine returns the same artifact and evidence.
    /// </summary>
    public virtual async Task<ApprovedArtifactLink> RecordApprovalAsync(
        ApprovalActor actor,
        ApprovedItemFacts item,
        CancellationToken ct
    )
    {
        RequireHumanDecider(actor);
        var kind =
            ApprovalClasses.Find(item.Kind)
            ?? throw new RealWorkConflictException(ApprovalActCodes.KindUnknown);
        if (kind.Dormant)
            throw new RealWorkConflictException(ApprovalActCodes.KindNotEnabled);
        if (!kind.ApprovedAsArtifact)
            throw new RealWorkConflictException(ApprovalActCodes.KindNotApprovable);

        var content = ExactContent(item);
        var artifact = artifacts.Propose(
            actor.TenantId,
            actor.RelationshipId,
            new ArtifactProposal(item.Kind, content, SummaryOf(item), [], Boundary)
        );
        var stored = await links.FindAsync(
            actor.TenantId,
            actor.RelationshipId,
            item.ItemId,
            item.ApprovedVersionNo,
            ct
        );
        if (stored is not null)
            return
                stored.ArtifactId == artifact.ArtifactId && stored.ArtifactDigest == artifact.Digest
                ? new ApprovedArtifactLink(
                    stored.ArtifactId,
                    stored.ArtifactDigest,
                    stored.ArtifactType
                )
                : throw new RealWorkConflictException("REAL_WORK_APPROVED_LINK_CONFLICT");
        if (
            !ReadyToApprove(
                actor.TenantId,
                actor.RelationshipId,
                artifact.ArtifactId,
                artifact.Digest
            )
        )
            throw new RealWorkConflictException("REAL_WORK_POLICY_NOT_ALLOWED");

        var space = DecisionSpace(actor);
        var approval = await decisions.ApproveAsync(
            actor.TenantId,
            actor.RelationshipId,
            actor.ParticipantId,
            actor.ProfessionalType,
            artifact.ArtifactId,
            artifact.Digest,
            Derive(
                actor.RelationshipId,
                "approval",
                $"{item.ItemId:N}:{item.ApprovedVersionNo}:{artifact.ArtifactId:N}"
            ),
            space,
            ct
        );
        var row = await links.RecordAsync(
            new ApprovedArtifactLinkRow(
                actor.TenantId,
                actor.RelationshipId,
                item.ItemId,
                item.ApprovedVersionNo,
                artifact.ArtifactId,
                artifact.Digest,
                artifact.ArtifactType,
                approval.EvidenceId,
                actor.ParticipantId,
                clock.GetUtcNow()
            ),
            ct
        );
        // WC215-R038: only the platform writes this, in the owner's act; a changed offer is a new approval and a new entry.
        if (kind.WritesApprovedOffer)
            await offers.RecordAsync(
                new ApprovedOffer(
                    actor.TenantId,
                    actor.RelationshipId,
                    artifact.ArtifactId,
                    item.ItemId,
                    item.ApprovedVersionNo,
                    artifact.Digest,
                    artifact.Content,
                    approval.EvidenceId,
                    actor.ParticipantId,
                    approval.DecidedAt
                ),
                ct
            );
        return new ApprovedArtifactLink(row.ArtifactId, row.ArtifactDigest, row.ArtifactType);
    }

    public virtual async Task<ApprovedArtifactLink?> FindLinkAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    )
    {
        var row = await links.FindAsync(tenantId, relationshipId, itemId, approvedVersionNo, ct);
        return row is null
            ? null
            : new ApprovedArtifactLink(row.ArtifactId, row.ArtifactDigest, row.ArtifactType);
    }

    /// <summary>
    /// Act 2. One record per artifact and target: the same target again returns the record that stands, another account, platform or
    /// window is a fresh confirmation (C5). The Decision Space version is read here, on the server.
    /// </summary>
    public virtual async Task<DecisionView> ConfirmScopeAsync(
        ApprovalActor actor,
        ScopeTarget target,
        CancellationToken ct
    )
    {
        RequireHumanDecider(actor);
        var link =
            await links.FindAsync(
                actor.TenantId,
                actor.RelationshipId,
                target.ItemId,
                target.ApprovedVersionNo,
                ct
            ) ?? throw new RealWorkConflictException("REAL_WORK_APPROVAL_REQUIRED_FIRST");
        if (target.WindowEnd < target.WindowStart)
            throw new RealWorkConflictException("REAL_WORK_INVALID_REQUEST");
        var space = DecisionSpace(actor);
        var binding = new ScopeBinding(
            target.PlatformId,
            target.AccountId,
            target.WindowStart,
            target.WindowEnd
        );
        return await decisions.ConfirmScopeAsync(
            actor.TenantId,
            actor.RelationshipId,
            actor.ParticipantId,
            actor.ProfessionalType,
            link.ArtifactId,
            link.ArtifactDigest,
            Derive(
                actor.RelationshipId,
                "scope",
                $"{target.SlotId:N}:{link.ArtifactId:N}:{target.PlatformId}:{target.AccountId}:{target.WindowStart:O}:{target.WindowEnd:O}:{space}"
            ),
            space,
            binding,
            ct
        );
    }

    /// <summary>
    /// At dispatch: the confirmation must still stand for this account, this platform and a day inside its window. A reconnect to another
    /// account or a slot moved out of the window gives <c>SCOPE_TARGET_CHANGED</c> and needs a fresh owner act; every other refusal is the
    /// binding check's own reason (expired, stale, missing).
    /// </summary>
    public virtual async Task<ScopeTargetVerdict> CheckScopeTargetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        string platformId,
        string accountId,
        DateOnly day,
        CancellationToken ct
    )
    {
        var link = await links.FindAsync(tenantId, relationshipId, itemId, approvedVersionNo, ct);
        if (link is null)
            return new ScopeTargetVerdict(false, PublishGuardReasons.LinkMissing);
        var state = decisions.Check(tenantId, relationshipId, link.ArtifactId, link.ArtifactDigest);
        if (!state.Executable || state.ScopeConfirmation is null)
            return new ScopeTargetVerdict(
                false,
                state.BlockedReason ?? "SCOPE_CONFIRMATION_MISSING"
            );
        var scope = state.ScopeConfirmation.Scope;
        var unchanged =
            scope is not null
            && string.Equals(scope.Platform, platformId, StringComparison.Ordinal)
            && string.Equals(scope.AccountId, accountId, StringComparison.Ordinal)
            && day >= scope.WindowStart
            && day <= scope.WindowEnd;
        return unchanged
            ? new ScopeTargetVerdict(true, null)
            : new ScopeTargetVerdict(false, ApprovalActCodes.ScopeTargetChanged);
    }

    /// <summary>The state of the two steps of one approved version, for the card: approved, and confirmed to publish where and when.</summary>
    public virtual async Task<ApprovalSteps> StepsAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    )
    {
        var link = await links.FindAsync(tenantId, relationshipId, itemId, approvedVersionNo, ct);
        if (link is null)
            return new ApprovalSteps(false, null, null);
        var state = decisions.Check(tenantId, relationshipId, link.ArtifactId, link.ArtifactDigest);
        var approved = state.Approval is not null && state.BlockedReason != "APPROVAL_EXPIRED";
        var confirmed = state.Executable ? state.ScopeConfirmation : null;
        return new ApprovalSteps(approved, confirmed?.Scope, state.BlockedReason);
    }

    private long DecisionSpace(ApprovalActor actor) =>
        versions.Current(actor.TenantId, actor.RelationshipId)
        ?? throw new RealWorkConflictException(ApprovalActCodes.DecisionSpaceUnknown);

    /// <summary>C3: the owner or the named delegate only; an agent, a steward, a beneficiary or the system never decides.</summary>
    private static void RequireHumanDecider(ApprovalActor actor)
    {
        if (!WorkbenchAudiences.MayDecide(actor.Audience) || actor.ParticipantId == Guid.Empty)
            throw new RealWorkConflictException(ApprovalActCodes.ActorNotPermitted);
    }

    /// <summary>
    /// The canonical JSON of exactly what the executor will send: the text, the platform and every media asset as <c>{assetId, digest}</c>.
    /// It also names the item, so two items with the same words are two artifacts (a cross-post is two items).
    /// </summary>
    public static JsonElement ExactContent(ApprovedItemFacts item)
    {
        var media = new JsonArray();
        if (
            item.Payload.ValueKind == JsonValueKind.Object
            && item.Payload.TryGetProperty("media", out var assets)
        )
        {
            if (assets.ValueKind != JsonValueKind.Array)
                throw new RealWorkConflictException(ApprovalActCodes.MediaInvalid);
            foreach (var asset in assets.EnumerateArray())
            {
                if (
                    asset.ValueKind != JsonValueKind.Object
                    || !TryText(asset, "assetId", out var assetId)
                    || !TryText(asset, "digest", out var digest)
                )
                    throw new RealWorkConflictException(ApprovalActCodes.MediaInvalid);
                media.Add(new JsonObject { ["assetId"] = assetId, ["digest"] = digest });
            }
        }
        string? payloadType = null;
        if (
            item.Payload.ValueKind == JsonValueKind.Object
            && TryText(item.Payload, "payloadType", out var declared)
        )
            payloadType = declared;
        var content = new JsonObject
        {
            ["itemId"] = item.ItemId.ToString("D"),
            ["kind"] = item.Kind,
            ["payloadType"] = payloadType,
            ["text"] = item.Body ?? item.Title,
            ["platform"] = item.PlatformId,
            ["media"] = media,
        };
        return JsonSerializer.SerializeToElement(content);
    }

    private static bool TryText(JsonElement owner, string name, out string text)
    {
        text = "";
        if (
            !owner.TryGetProperty(name, out var value)
            || value.ValueKind != JsonValueKind.String
            || string.IsNullOrWhiteSpace(value.GetString())
        )
            return false;
        text = value.GetString()!;
        return true;
    }

    private static string SummaryOf(ApprovedItemFacts item) => item.Title.Trim();

    /// <summary>A command id that is the same for the same act, so the engine returns the same evidence on a retry.</summary>
    internal static Guid Derive(Guid relationshipId, string purpose, string key) =>
        new(
            SHA256
                .HashData(Encoding.UTF8.GetBytes($"{relationshipId:N}|wc215-{purpose}|{key}"))
                .AsSpan(0, 16)
        );
}

/// <summary>The two labelled steps of one card: "Approved" and "Confirmed to publish on (account) at (time)".</summary>
public sealed record ApprovalSteps(bool Approved, ScopeBinding? ConfirmedTo, string? Blocked);

// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §3, §6, §8 (WC217-R001, WC217-R012, WC217-R017, WC217-R018; the real ports behind the pre-flight)
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.RealWork;
using PolicyVerdictKind = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>The approved version of an item and the artifact the owner approved for it, read from the Agent Operation store and the approval links.</summary>
public sealed class OperationApprovalReader(
    IAgentOperationStore store,
    IApprovedArtifactLinks links
) : IPublicationApprovalReader
{
    public async Task<PublicationApprovalFacts> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    )
    {
        var item = await store.GetAsync(tenantId, relationshipId, itemId, ct);
        if (item is null)
            return new PublicationApprovalFacts(false, 0, null, null);
        var link = await links.FindAsync(tenantId, relationshipId, itemId, itemVersion, ct);
        return new PublicationApprovalFacts(
            item.IsApproved && item.ApprovedVersionNo == itemVersion,
            item.ApprovedVersionNo,
            link?.ArtifactId,
            link?.ArtifactDigest
        );
    }
}

/// <summary>Check 2 over the policy service: the dynamic checks run again at dispatch for the digest that was checked before. With the service off, the engine answers alone, as it does today.</summary>
public sealed class PolicyRecheckPort(
    IPolicyCheckService policy,
    IPublicationApprovalReader approvals,
    TimeProvider clock
) : IPublicationPolicyPort
{
    public async Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        if (!policy.Enabled)
            return PreflightResult.Pass;
        var facts = await approvals.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.ItemId,
            request.ItemVersion,
            ct
        );
        if (facts.ArtifactId is not { } artifactId || facts.ArtifactDigest is null)
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        var rendering = InstagramRendering.Read(request.Rendering);
        var result = await policy.RecheckAsync(
            new PolicyCheckRequest(
                request.TenantId,
                request.RelationshipId,
                artifactId,
                facts.ArtifactDigest,
                request.IdempotencyKey,
                "POST",
                "instagram",
                null,
                "und",
                rendering?.Caption ?? string.Empty,
                null,
                null,
                request.Operation,
                clock.GetUtcNow(),
                request.Rendering
            ),
            ct
        );
        return result.Verdict == PolicyVerdictKind.Allow
            ? PreflightResult.Pass
            : PreflightResult.Refuse(PublicationCodes.PolicyBlocked);
    }
}

/// <summary>Nothing admitted today spends money, so an operation passes; a spending effect class has no reservation yet and is refused.</summary>
public sealed class NoCostReservation : ICostReservationPort
{
    public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(
            ExecutorOperations.EffectClassOf.GetValueOrDefault(request.Operation)
            == EffectClasses.Spend
                ? PreflightResult.Refuse(MetaPublishCodes.AllowanceReached)
                : PreflightResult.Pass
        );
}

/// <summary><c>PublishAuthority</c> of the relationship, read from the store at dispatch and never cached.</summary>
public sealed class OperationPublishAuthorityReader(IAgentOperationStore store, TimeProvider clock)
    : IPublishAuthorityReader
{
    public async Task<bool> IsGrantedAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        (
            await store.GetStateAsync(tenantId, relationshipId, clock.GetUtcNow(), ct)
        ).PublishAuthority;
}

/// <summary>The scope target of the approved item: the same platform, the same connected account and a day inside the confirmed window.</summary>
public sealed partial class ApprovalScopeTargetReader(ApprovalArtifactService approvals)
    : IScopeTargetReader
{
    [GeneratedRegex("^[A-Za-z0-9_]{1,64}$")]
    private static partial Regex ReasonPattern();

    public async Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        if (!approvals.Enabled)
            return PreflightResult.Refuse(MetaPublishCodes.EvidenceVerificationRequired);
        var rendering = InstagramRendering.Read(request.Rendering);
        if (
            rendering is null
            || rendering.PlatformId.Length == 0
            || !DateOnly.TryParseExact(
                rendering.SlotDate,
                "yyyy-MM-dd",
                CultureInfo.InvariantCulture,
                DateTimeStyles.None,
                out var day
            )
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);
        var verdict = await approvals.CheckScopeTargetAsync(
            request.TenantId,
            request.RelationshipId,
            request.ItemId,
            request.ItemVersion,
            rendering.PlatformId,
            request.TargetRef,
            day,
            ct
        );
        if (verdict.Unchanged)
            return PreflightResult.Pass;
        return PreflightResult.Refuse(
            verdict.Reason is { } reason && ReasonPattern().IsMatch(reason)
                ? reason
                : PublicationCodes.ScopeTargetChanged
        );
    }
}

/// <summary>
/// Check 6 over the kill switch and the emergency stop. The kill switch is read per operation and per family (skill ids
/// <c>INSTAGRAM_POST_CONTENT</c> and <c>PUBLICATION_META_PUBLISH</c> for the first operation); a read that fails is "unknown", never "not
/// held". An emergency stop that cannot be read counts as set.
/// </summary>
public sealed class KillSwitchStopReader(
    KillSwitchService killSwitch,
    ConversationStopFence fence,
    IDbContextFactory<EmploymentRelationshipDbContext>? relationships = null
) : IPublicationStopReader
{
    public static IReadOnlyList<string> SkillIdsOf(string family, string operation) =>
        [
            operation.ToUpperInvariant().Replace('.', '_'),
            $"PUBLICATION_{family.ToUpperInvariant()}",
        ];

    public async Task<PublicationStopState> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        CancellationToken ct
    )
    {
        var held = false;
        var unknown = false;
        foreach (var skillId in SkillIdsOf(family, operation))
            try
            {
                held |= await killSwitch.HeldAsync(skillId, relationshipId, ct);
            }
            catch (Exception) when (!ct.IsCancellationRequested)
            {
                unknown = true;
            }
        bool stop;
        try
        {
            stop = await fence.IsLatchedAsync(tenantId, relationshipId, ct);
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            stop = true;
        }
        // A paused or ended relationship publishes nothing, including what was scheduled before (CT-E02): the relationship's own state is read at the moment of dispatch. A state that
        // cannot be read counts as stopped, like the latch.
        if (!stop && relationships is not null)
            try
            {
                await using var db = await relationships.CreateDbContextAsync(ct);
                var state = await db
                    .EmploymentRelationships.AsNoTracking()
                    .Where(value =>
                        value.TenantId == tenantId && value.RelationshipId == relationshipId
                    )
                    .Select(value => (EmploymentRelationshipState?)value.State)
                    .SingleOrDefaultAsync(ct);
                stop =
                    state
                        is EmploymentRelationshipState.Paused
                            or EmploymentRelationshipState.Terminated
                            or EmploymentRelationshipState.StoppedEmergency;
            }
            catch (Exception) when (!ct.IsCancellationRequested)
            {
                stop = true;
            }
        return new PublicationStopState(held, unknown, stop);
    }
}

/// <summary>When no stop reader is wired, nothing can be proved clear, so the kill switch counts as unknown and publication stops.</summary>
public sealed class UnreadableStopReader : IPublicationStopReader
{
    public Task<PublicationStopState> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        CancellationToken ct
    ) => Task.FromResult(new PublicationStopState(false, true, false));
}

/// <summary>What the worker changes on the owner's slot after reconciliation: published, or failed. A slot that moved on already is left alone.</summary>
public sealed class OperationItemSettler(IAgentOperationStore store, TimeProvider clock)
    : IPublicationItemSettler
{
    public const string Actor = "PUBLICATION";

    public async Task SettleAsync(PublicationSettlement settlement, CancellationToken ct)
    {
        var slot = await store.GetAsync(
            settlement.TenantId,
            settlement.RelationshipId,
            settlement.SlotId,
            ct
        );
        if (slot is null || slot.State != OperationVocabulary.States.Scheduled)
            return;
        var now = clock.GetUtcNow();
        var version =
            slot.Payload.ValueKind == JsonValueKind.Object
            && slot.Payload.TryGetProperty("contentVersion", out var scheduled)
            && scheduled.TryGetInt32(out var number)
                ? number
                : -1;
        var published = settlement.ItemState == PublicationItemStates.Published;
        if (!published && settlement.ItemState != PublicationItemStates.PublishFailed)
            return;
        var next = slot with
        {
            State = published
                ? OperationVocabulary.States.Published
                : OperationVocabulary.States.PublishFailed,
            Payload = published
                ? JsonSerializer.SerializeToElement(
                    new
                    {
                        contentVersion = version,
                        providerPostId = settlement.PublicationRef,
                        publishedAt = settlement.PublishedAt ?? now,
                        receiptDigest = settlement.ReceiptDigest,
                    }
                )
                : slot.Payload,
            VersionNo = slot.VersionNo + 1,
            UpdatedAt = now,
            UpdatedBy = Actor,
        };
        if (!await store.UpdateAsync(next, slot.VersionNo, ct))
            return;
        await store.CountAsync(
            DateOnly.FromDateTime(now.UtcDateTime),
            OperationMetrics.RefOf(settlement.RelationshipId),
            published ? OperationMetrics.Published : OperationMetrics.PublishFailed,
            1,
            ct
        );
    }
}

/// <summary>
/// The receipt on the owner's timeline through the real-work timeline. A failure to write it never changes the publication result: the
/// intent history stays the record.
/// </summary>
public sealed class RealWorkPublicationTimeline(
    RealWorkTimelineService timeline,
    ILogger<RealWorkPublicationTimeline>? logger = null
) : IPublicationTimeline
{
    public const string WorkItemType = "INSTAGRAM_POST";

    public Task RecordAsync(PublicationTimelineEntry entry, CancellationToken ct)
    {
        (string? State, string? Reason) outcome = entry.State switch
        {
            PublicationStates.Published => (TimelineStates.Completed, null),
            PublicationStates.Failed => (
                TimelineStates.Failed,
                entry.Code == MetaPublishCodes.ContentRejected
                    ? TimelineReasons.ProviderRejected
                    : TimelineReasons.UnknownOutcome
            ),
            PublicationStates.Stopped => (TimelineStates.Halted, TimelineReasons.EmergencyStop),
            PublicationStates.OutcomeUnknown or PublicationStates.Reconciling => (
                TimelineStates.Executing,
                TimelineReasons.UnknownOutcome
            ),
            _ => (null, null),
        };
        var (state, reason) = outcome;
        if (state is null)
            return Task.CompletedTask;
        try
        {
            timeline.Ingest(
                entry.TenantId,
                entry.RelationshipId,
                new TimelineEventInput(
                    entry.EntryId,
                    entry.ItemId,
                    WorkItemType,
                    state,
                    entry.At,
                    entry.ArtifactId,
                    entry.ArtifactDigest,
                    false,
                    null,
                    reason,
                    false,
                    entry.PublicationRef
                )
            );
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning(
                "publication_timeline_not_written item={ItemId} reason={Reason}",
                entry.ItemId,
                exception.GetType().Name
            );
        }
        return Task.CompletedTask;
    }
}

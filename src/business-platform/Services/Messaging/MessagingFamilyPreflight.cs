// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.2 (WC229-R015, AC029: an unconfigured channel or target is refused before any provider call and is never committed as automatic delivery)
// Implements: architecture/reference/components/dma-executors-pack.md §7.3, §7.6 checks 4 and 5, §7.7, §7.11 GX-MSG-R002, GX-MSG-R003, GX-MSG-R010, GX-MSG-R013 (WC219-R038, WC219-R039, WC219-R046, WC219-R049, WC219-R050)
// Constitutional basis: C-023, C-041, C-043, C-056, C-059, C-063, ADR-068, ADR-069

using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>
/// The family part of the pre-flight for E5. Check 4: the executor is on, the channel's client is connected, the connection is ready with
/// the scopes it needs, and a WhatsApp number is the business's own and never one of WAOOAW's environment numbers. Check 5: the target is
/// the account or number and the one comment, thread or contact the owner confirmed (act 2), <c>SandboxGuard.Check(MESSAGING, ...)</c>
/// allows it before any client call, the content equals what act 1 approved, no standing rule and no system actor stands behind either
/// act, and a tag never carries a promotion. A guard that cannot answer refuses.
/// </summary>
public sealed class MessagingFamilyPreflight(
    ISandboxGuard guard,
    IMessagingConnectionReadiness readiness,
    IEnvironmentNumberDirectory numbers,
    IMessagingApprovalReader approvals,
    IMetaMessagingClient meta,
    IWhatsAppBusinessClient whatsApp,
    MessagingOptions options
) : IFamilyPreflight
{
    public string Family => SandboxFamilies.Messaging;

    public async Task<PreflightResult> CheckConnectionAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (!options.Enabled || !MessagingOperations.Contains(request.Operation))
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);
        var isWhatsApp = MessagingOperations.IsWhatsApp(request.Operation);
        var mode = isWhatsApp ? whatsApp.Mode : meta.Mode;
        if (mode is not ("TEST" or "LIVE"))
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);
        var rendering = MessagingRendering.TryParse(request.Rendering);
        if (rendering?.Channel is not { } channel)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);

        MessagingConnectionFacts facts;
        try
        {
            facts = await readiness.GetFactsAsync(
                request.TenantId,
                request.RelationshipId,
                channel,
                request.TargetRef,
                request.Operation,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        }
        switch (facts.State)
        {
            case MessagingConnectionStates.Ready:
                break;
            case MessagingConnectionStates.NeedsRepair:
                return PreflightResult.Refuse(PublicationCodes.NeedsRepair);
            case MessagingConnectionStates.ScopeMissing:
                return PreflightResult.Refuse(PublicationCodes.ScopeMissing);
            default:
                return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        }
        if (!isWhatsApp)
            return PreflightResult.Pass;
        // A WhatsApp connection is the business's own number only (pack 7.6 check 4).
        if (!facts.BusinessOwned)
            return PreflightResult.Refuse(PublicationCodes.AccountUnsupported);
        return await OwnNumberAsync(facts.SenderNumberRef ?? request.TargetRef, ct);
    }

    public async Task<PreflightResult> CheckTargetAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (
            !MessagingOperations.Contains(request.Operation)
            || request.TargetKind != MessagingOperations.TargetKindOf(request.Operation)
            || !MessagingRendering.IsRef(request.TargetRef)
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);
        var rendering = MessagingRendering.TryParse(request.Rendering);
        if (rendering is null || !rendering.IsWellFormed(request.Operation))
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        if (MessagingOperations.IsWhatsApp(request.Operation))
        {
            var own = await OwnNumberAsync(request.TargetRef, ct);
            if (!own.Passed)
                return own;
        }
        var sandbox = await SandboxAsync(request, ct);
        if (!sandbox.Passed)
            return sandbox;
        if (
            rendering.Tag is not null
            && (
                rendering.EffectivePurpose != MessagingPurposes.Reply
                || MessagingOperations.IsTemplate(request.Operation)
            )
        )
            return PreflightResult.Refuse(MessagingCodes.ContentRejected);
        return await CheckApprovalAsync(request, rendering, ct);
    }

    private async Task<PreflightResult> OwnNumberAsync(string numberRef, CancellationToken ct)
    {
        bool? own;
        try
        {
            own = await numbers.IsEnvironmentNumberAsync(numberRef, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            own = null;
        }
        return own switch
        {
            true => PreflightResult.Refuse(MessagingCodes.OwnNumberNotAllowed),
            false => PreflightResult.Pass,
            null => PreflightResult.Refuse(PublicationCodes.NotConfigured),
        };
    }

    private async Task<PreflightResult> SandboxAsync(ExecutorRequest request, CancellationToken ct)
    {
        SandboxVerdict verdict;
        try
        {
            verdict = await guard.CheckAsync(
                SandboxFamilies.Messaging,
                request.TargetKind,
                request.TargetRef,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.SandboxOnly);
        }
        return verdict.Allowed
            ? PreflightResult.Pass
            : PreflightResult.Refuse(verdict.Code ?? PublicationCodes.SandboxOnly);
    }

    /// <summary>Both owner acts are recorded, neither rides on a standing rule or a system actor, and the content and the target are exactly the approved ones (WC219-R038, WC219-R039).</summary>
    private async Task<PreflightResult> CheckApprovalAsync(
        ExecutorRequest request,
        MessagingRendering rendering,
        CancellationToken ct
    )
    {
        // No kind may be approved by a standing rule at launch, and a first message never will be (FD-3): a fixed rule, not a setting.
        if (
            ApprovalClasses.StandingRuleEligible("MESSAGE_REPLY")
            || !ApprovalClasses.NeverEligibleForStandingRule("MESSAGE_OUTBOUND")
        )
            return PreflightResult.Refuse(MessagingCodes.StandingRuleRefused);
        MessagingApproval? approval;
        try
        {
            approval = await approvals.ReadAsync(
                request.TenantId,
                request.RelationshipId,
                request.ItemId,
                request.ItemVersion,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        }
        if (approval is null || !approval.OwnerActsRecorded)
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        if (approval.ViaStandingRule)
            return PreflightResult.Refuse(MessagingCodes.StandingRuleRefused);
        if (approval.SystemActorRecordedAct)
            return PreflightResult.Refuse(MessagingCodes.SystemActorRefused);
        if (
            !string.Equals(
                approval.ArtifactDigest,
                request.ArtifactDigest,
                StringComparison.Ordinal
            ) || !string.Equals(approval.Operation, request.Operation, StringComparison.Ordinal)
        )
            return PreflightResult.Refuse(PublicationCodes.DigestMismatch);
        if (
            !string.Equals(approval.Channel, rendering.Channel, StringComparison.Ordinal)
            || !string.Equals(approval.AccountRef, request.TargetRef, StringComparison.Ordinal)
            || !string.Equals(
                approval.TargetRef,
                rendering.TargetOf(request.Operation),
                StringComparison.Ordinal
            )
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);
        // Only the exact approved text, or the exact approved template and values, is sent.
        var same = MessagingOperations.IsTemplate(request.Operation)
            ? approval.Template?.SameAs(rendering.Template) == true
            : string.Equals(approval.Text, rendering.Text, StringComparison.Ordinal);
        return same
            ? PreflightResult.Pass
            : PreflightResult.Refuse(PublicationCodes.DigestMismatch);
    }
}

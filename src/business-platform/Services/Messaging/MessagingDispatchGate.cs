// Implements: architecture/reference/components/dma-executors-pack.md §7.4 facts 2 and 7, §7.6 check 2, §7.11 GX-MSG-R006, GX-MSG-R007, GX-MSG-R008, GX-MSG-R009, GX-MSG-R011 (WC219-R042, WC219-R043, WC219-R044, WC219-R045, WC219-R047)
// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.4 (the dynamic rechecks at dispatch)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063, ADR-053, ADR-067, ADR-068

using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>
/// The dynamic rechecks of E5 at dispatch (pack 7.6 check 2). It reads the thread, the consent entries, the inbox facts and the published
/// rule set now, never a cached answer, and answers with the first refusing code or null. The checks of the policy service are the same
/// objects it runs elsewhere: <c>consent.optin</c>, <c>quiet_hours</c> and <c>ai.disclosure</c> over the pack J readers. The windows are
/// computed here because the policy check does not cover Messenger and counts an Instagram direct message as a private reply. A reader
/// that cannot answer is a refusal, never a pass. <c>ALLOW_WITH_CHANGES</c> at execution is not sent.
/// </summary>
public sealed class MessagingDispatchGate(
    IConsentReader consent,
    IContactThreadReader threads,
    IMessagingTargetReader targets,
    IMessagingRuleSetSource rules,
    IMessagingTemplateRegistry templates,
    TimeProvider clock
)
{
    private readonly ConsentOptInCheck _consent = new(consent, threads);
    private readonly QuietHoursCheck _quietHours = new(threads);
    private readonly AiDisclosureCheck _disclosure = new(threads);

    /// <summary>The checks of check 2: every dynamic recheck and the disclosure of the first reply. Null when the send may go.</summary>
    public Task<string?> CheckAsync(
        ExecutorRequest request,
        MessagingRendering rendering,
        CancellationToken ct
    ) => RunAsync(request, rendering, final: false, ct);

    /// <summary>
    /// The last look before the provider call: the owner may have typed in the thread, the customer may have written STOP, or the inbox may
    /// have classified the message since the first check, so the thread is read once more (WC219-R045).
    /// </summary>
    public Task<string?> FinalAsync(
        ExecutorRequest request,
        MessagingRendering rendering,
        CancellationToken ct
    ) => RunAsync(request, rendering, final: true, ct);

    private async Task<string?> RunAsync(
        ExecutorRequest request,
        MessagingRendering rendering,
        bool final,
        CancellationToken ct
    )
    {
        var operation = request.Operation;
        var channel = rendering.Channel ?? string.Empty;
        var target = rendering.TargetOf(operation);
        if (target is null)
            return PublicationCodes.InvalidRequest;
        var facts = await targets.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            channel,
            operation,
            target,
            ct
        );
        if (facts is null)
            return MessagingCodes.TargetUnavailable;
        var comment = MessagingOperations.IsComment(operation);
        if (comment && !facts.Replyable)
            return MessagingCodes.CommentNotReplyable;
        if (
            facts.ContactRef is not null
            && rendering.ContactRef is not null
            && !string.Equals(facts.ContactRef, rendering.ContactRef, StringComparison.Ordinal)
        )
            return PublicationCodes.ScopeTargetChanged;

        var contact = rendering.ContactRef ?? facts.ContactRef;
        ContactThread? thread = null;
        if (contact is not null)
        {
            thread = await threads.ReadAsync(request.TenantId, request.RelationshipId, contact, ct);
            if (thread is null)
                return MessagingCodes.ThreadUnavailable;
            // After STOP nothing goes out, not even a reply: the stricter reading until counsel answers.
            if (thread.StopReceived)
                return MessagingCodes.Suppressed;
            if (facts.ThreadMuted || thread.InOwnerHandover)
                return MessagingCodes.ThreadMuted;
        }
        else if (facts.ThreadMuted)
            return MessagingCodes.ThreadMuted;
        if (!string.IsNullOrWhiteSpace(facts.TakeoverClass))
            return MessagingCodes.TakeoverRequired;
        if (facts.ApparentMinor)
            return MessagingCodes.ApparentMinor;
        if (comment)
            return null;
        if (contact is null || thread is null)
            return MessagingCodes.ContactMissing;
        if (operation == ExecutorOperations.MetaPrivateReplySend && facts.PrivateReplySent)
            return MessagingCodes.PrivateReplyAlreadySent;
        if (final)
            return null;

        var ruleSet = await rules.ReadAsync(request.TenantId, request.RelationshipId, ct);
        if (ruleSet is null)
            return MessagingCodes.RuleSetIncomplete;
        var template = await FindTemplateAsync(request, rendering, ct);
        if (MessagingOperations.IsTemplate(operation) && template is null)
            return MessagingCodes.TemplateNotApproved;

        if (WindowClosed(operation, ruleSet, thread, facts) is { } windowCode)
            return windowCode;
        var purpose = MessagingUnitSelector.IsMarketing(template, rendering.EffectivePurpose)
            ? MessagingPurposes.Marketing
            : rendering.EffectivePurpose;
        if (
            MessagingOperations.IsTemplate(operation)
            && string.IsNullOrWhiteSpace(rendering.Template?.OptInEvidenceRef)
        )
            return MessagingCodes.ConsentMissing;
        var policyRequest = BuildPolicyRequest(request, rendering, contact, purpose, null);
        foreach (var check in new IPolicyCheck[] { _consent, _quietHours, _disclosure })
        {
            var outcome = await check.CheckAsync(policyRequest, ruleSet, ct);
            if (outcome.Verdict != PolicyVerdict.Allow)
                return CodeOf(outcome);
        }
        return null;
    }

    private async Task<ApprovedMessagingTemplate?> FindTemplateAsync(
        ExecutorRequest request,
        MessagingRendering rendering,
        CancellationToken ct
    )
    {
        if (
            !MessagingOperations.IsTemplate(request.Operation) || rendering.Template is not { } sent
        )
            return null;
        var template = await templates.FindAsync(
            request.TenantId,
            request.RelationshipId,
            sent.Name,
            sent.Locale,
            ct
        );
        return template is not null && MessagingTemplateRules.Matches(template, sent)
            ? template
            : null;
    }

    /// <summary>
    /// A free-form WhatsApp reply needs the customer's last message inside the service window; a Messenger or Instagram direct message
    /// inside the direct-message window; a private reply inside the comment's private-reply window. All lengths are rule-set data. A
    /// template send is allowed outside any window. The Messenger window is not verified (D-MSG-3), so an absent length refuses.
    /// </summary>
    private string? WindowClosed(
        string operation,
        PolicyRuleSet ruleSet,
        ContactThread thread,
        MessagingTargetFacts facts
    )
    {
        if (MessagingOperations.IsTemplate(operation))
            return null;
        var windows = PolicyJson.Section(ruleSet.Body, "channelWindows");
        var (name, since) = operation switch
        {
            ExecutorOperations.WhatsAppSessionReply => ("whatsappHours", thread.LastInboundAt),
            ExecutorOperations.MetaPrivateReplySend => (
                "instagramPrivateReplyHours",
                facts.CommentedAt
            ),
            _ => ("directMessageHours", thread.LastInboundAt),
        };
        if (!PolicyJson.TryNumber(windows, name, out var hours))
            return MessagingCodes.RuleSetIncomplete;
        var now = clock.GetUtcNow();
        return since is { } start && now >= start && now - start <= TimeSpan.FromHours(hours)
            ? null
            : MessagingCodes.WindowClosed;
    }

    private static string CodeOf(CheckOutcome outcome) =>
        outcome.Findings.FirstOrDefault(finding => finding.Result != "pass")?.Code
        ?? outcome.CheckId;

    /// <summary>The request the policy checks and the policy service read for a message; the content is the approved rendering itself.</summary>
    public PolicyCheckRequest BuildPolicyRequest(
        ExecutorRequest request,
        MessagingRendering rendering,
        string? contact,
        string purpose,
        Guid? artifactId
    ) =>
        new(
            request.TenantId,
            request.RelationshipId,
            artifactId ?? Guid.Empty,
            request.ArtifactDigest,
            request.IdempotencyKey,
            purpose == MessagingPurposes.Reply ? "MESSAGE_REPLY" : "MESSAGE_OUTBOUND",
            rendering.Channel ?? string.Empty,
            contact,
            "und",
            rendering.Text ?? string.Empty,
            null,
            purpose,
            request.Operation,
            clock.GetUtcNow(),
            request.Rendering
        );
}

/// <summary>
/// Check 2 for the messaging family: the dispatch gate first, and then the policy service's own recheck for the digest when the service
/// is on (an <c>ALLOW_WITH_CHANGES</c> or a hold at execution is not sent). Every other family goes to the port registered before.
/// </summary>
public sealed class MessagingPolicyPort(
    IPublicationPolicyPort inner,
    MessagingDispatchGate gate,
    IPolicyCheckService? policy,
    IPublicationApprovalReader approvals
) : IPublicationPolicyPort
{
    public async Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        if (request.Family != SandboxFamilies.Messaging)
            return await inner.CheckAsync(request, ct);
        var rendering = MessagingRendering.TryParse(request.Rendering);
        if (rendering is null)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        if (await gate.CheckAsync(request, rendering, ct) is { } code)
            return PreflightResult.Refuse(code);
        if (policy is not { Enabled: true })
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
        PolicyCheckResult result;
        try
        {
            result = await policy.RecheckAsync(
                gate.BuildPolicyRequest(
                    request,
                    rendering,
                    rendering.ContactRef,
                    rendering.EffectivePurpose,
                    artifactId
                ) with
                {
                    ArtifactDigest = facts.ArtifactDigest,
                },
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.PolicyBlocked);
        }
        return result.Verdict == PolicyVerdict.Allow
            ? PreflightResult.Pass
            : PreflightResult.Refuse(PublicationCodes.PolicyBlocked);
    }
}

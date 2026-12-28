// Implements: architecture/reference/components/dma-executors-pack.md §7.3, §7.5, §7.6, §7.7, §7.11 (WC219-R037 to WC219-R050)
// Constitutional basis: C-023, C-041, C-048, C-049, C-059, C-062, C-063, ADR-053, ADR-068, ADR-069

using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>The refusals a provider may give that name a rule; any other failure code is reported as <c>PROVIDER_UNAVAILABLE</c>.</summary>
public static class MessagingProviderCodes
{
    private static readonly HashSet<string> Known = new(StringComparer.Ordinal)
    {
        MessagingCodes.CommentNotReplyable,
        MessagingCodes.ContentRejected,
        MessagingCodes.WindowClosed,
        MessagingCodes.PrivateReplyAlreadySent,
        MessagingCodes.TemplateNotApproved,
        MessagingCodes.ConsentMissing,
        MessagingCodes.OwnNumberNotAllowed,
        PublicationCodes.RateLimited,
    };

    public static string Map(string code) =>
        Known.Contains(code) ? code : PublicationCodes.ProviderUnavailable;
}

/// <summary>
/// The replies and messages executor (E5). Every operation is one pass: the closed operation is checked, the shared pre-flight runs (the
/// approved version, the engine decision, the dispatch rechecks, the unit reservation, the connection, the sandbox guard, the kill switch
/// and the emergency stop), the thread is read once more, the intent is recorded once, and only then is the provider called. Nothing is
/// automatic and nothing is sent twice: a timeout enters <c>RECONCILING</c> and the provider is read, never written, until it answers; a
/// WhatsApp template is costed, so it is never retried; a comment or direct-message reply may retry once on <c>RATE_LIMITED</c>. The
/// executor never reads inbound text, so nothing a customer wrote can change what is sent or to whom (TB-12).
/// </summary>
public sealed class MessagingExecutor(
    IExecutorPreflight preflight,
    IPublicationIntentStore intents,
    IMetaMessagingClient meta,
    IWhatsAppBusinessClient whatsApp,
    MessagingDispatchGate gate,
    IMessagingTemplateRegistry templates,
    IMessagingUnitReservations reservations,
    IQueuedMessageCanceller canceller,
    MessagingOptions options,
    TimeProvider clock,
    ILogger<MessagingExecutor>? logger = null,
    Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder? executions = null
) : IMessagingConnection
{
    private const int MaxClaimAttempts = 5;

    private static readonly string[] CommentOperations =
    [
        ExecutorOperations.InstagramCommentReply,
        ExecutorOperations.FacebookCommentReply,
    ];

    private static readonly string[] DirectOperations =
    [
        ExecutorOperations.InstagramDmReply,
        ExecutorOperations.FacebookMessengerReply,
    ];

    public Task<MessagingExecutorResult> ExecuteAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) =>
        MessagingOperations.Contains(request.Operation)
            ? RunAsync(request, [request.Operation], ct)
            : Task.FromResult(
                MessagingExecutorResult.Refused(PublicationCodes.OperationNotAdmitted)
            );

    public Task<MessagingExecutorResult> ReplyToCommentAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) => RunAsync(request, CommentOperations, ct);

    public Task<MessagingExecutorResult> SendPrivateReplyAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) => RunAsync(request, [ExecutorOperations.MetaPrivateReplySend], ct);

    public Task<MessagingExecutorResult> ReplyToMessageAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) => RunAsync(request, DirectOperations, ct);

    public Task<MessagingExecutorResult> SendWhatsAppSessionReplyAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) => RunAsync(request, [ExecutorOperations.WhatsAppSessionReply], ct);

    public Task<MessagingExecutorResult> SendWhatsAppTemplateAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) => RunAsync(request, [ExecutorOperations.WhatsAppTemplateSend], ct);

    public async Task<string> GetMessageStatusAsync(
        Guid tenantId,
        string operation,
        string targetRef,
        string artifactDigest,
        CancellationToken ct
    )
    {
        if (!options.Enabled || !MessagingOperations.Contains(operation))
            return MessageStatuses.NotFoundUnproven;
        var intent = await intents.FindAsync(
            tenantId,
            MessagingIdempotency.KeyFor(operation, targetRef, artifactDigest),
            ct
        );
        return intent?.State switch
        {
            null => MessageStatuses.NotFoundUnproven,
            PublicationStates.Published => MessageStatuses.Published,
            PublicationStates.Failed or PublicationStates.Blocked or PublicationStates.Stopped =>
                MessageStatuses.Failed,
            PublicationStates.OutcomeUnknown => MessageStatuses.OutcomeUnknown,
            _ => MessageStatuses.Processing,
        };
    }

    private async Task<MessagingExecutorResult> RunAsync(
        ExecutorRequest request,
        string[] allowed,
        CancellationToken ct
    )
    {
        if (
            !allowed.Contains(request.Operation, StringComparer.Ordinal)
            || !ExecutorOperations.IsAdmitted(request.Operation)
            || !MessagingOperations.Contains(request.Operation)
            || request.Family != SandboxFamilies.Messaging
        )
            return MessagingExecutorResult.Refused(PublicationCodes.OperationNotAdmitted);
        if (!options.Enabled)
            return MessagingExecutorResult.Refused(PublicationCodes.NotConfigured);
        var rendering = MessagingRendering.TryParse(request.Rendering);
        if (rendering is null || !rendering.IsWellFormed(request.Operation))
            return MessagingExecutorResult.Refused(PublicationCodes.InvalidRequest);
        var target = rendering.TargetOf(request.Operation)!;
        // One reply per (target, digest): the key is the pair, so a caller cannot make two replies of one approval.
        if (
            !string.Equals(
                request.IdempotencyKey,
                MessagingIdempotency.KeyFor(request.Operation, target, request.ArtifactDigest),
                StringComparison.Ordinal
            )
        )
            return MessagingExecutorResult.Refused(PublicationCodes.InvalidRequest);
        // The same request again is answered from its stored receipt; it changes nothing, so it needs no new pre-flight.
        var existing = await intents.FindAsync(request.TenantId, request.IdempotencyKey, ct);
        if (
            existing is not null
            && existing.Operation == request.Operation
            && existing.RequestDigest == request.CanonicalRequestDigest
            && Replay(existing) is { } replayed
        )
            return replayed;

        var (clearance, refusal) = await AdmitAsync(request, rendering, ct);
        if (clearance is null)
            return refusal!;
        var (intent, created, conflict) = await BeginAsync(request, ct);
        if (intent is null)
            return conflict!;
        if (!created && Replay(intent) is { } stored)
            return stored;
        // A request that was in flight when the host stopped may already have gone: read the provider, never send a second one.
        if (!created && intent.State == PublicationStates.Dispatching)
            return await FinishAsync(
                intent,
                PublicationStates.Reconciling,
                PublicationCodes.OutcomeUnknown,
                null,
                ct
            );
        // The same request is being worked on by another caller right now: only one of them may send.
        if (
            !created
            && intent.State == PublicationStates.Requested
            && clock.GetUtcNow() - intent.UpdatedAt < options.InFlightWindow
        )
            return MessagingExecutorResult.Refused(MessagingCodes.RequestInFlight);

        var claim = await ClaimAsync(request, target, ct);
        if (claim.Refusal is { } claimed)
            return await FinishAsync(intent, PublicationStates.Failed, claimed, null, ct);

        var find = new MessagingFindCall(
            request.TenantId,
            request.RelationshipId,
            request.TargetRef,
            target,
            request.Operation
        );
        if (MessagingOperations.IsComment(request.Operation))
        {
            MessagingProviderMessage? carried;
            try
            {
                carried = await meta.FindOurReplyAsync(clearance, find, ct);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                await FailClaimAsync(claim.Row, ct);
                return await FinishAsync(
                    intent,
                    PublicationStates.Failed,
                    PublicationCodes.ProviderUnavailable,
                    null,
                    ct
                );
            }
            // A comment that already carries our reply gets none; the same reply found there is this one, already sent.
            if (carried is not null)
            {
                if (
                    string.Equals(
                        carried.ContentDigest,
                        rendering.ContentDigest(),
                        StringComparison.Ordinal
                    )
                )
                    return await FinishSentAsync(intent, claim.Row, carried, request, ct);
                await FailClaimAsync(claim.Row, ct);
                return await FinishAsync(
                    intent,
                    PublicationStates.Failed,
                    MessagingCodes.CommentAlreadyReplied,
                    null,
                    ct
                );
            }
        }

        // The owner may have typed in the thread since the first check: it is read once more, right before the call.
        string? lastMinute;
        try
        {
            lastMinute = await gate.FinalAsync(request, rendering, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            lastMinute = PublicationCodes.NotConfigured;
        }
        if (lastMinute is not null)
        {
            await ReleaseAsync(request, ct);
            await FailClaimAsync(claim.Row, ct);
            var cancelled =
                lastMinute == MessagingCodes.Suppressed && rendering.ContactRef is { } contact
                    ? await CancelQueuedAsync(request, contact, ct)
                    : 0;
            var blocked = await FinishAsync(
                intent,
                PublicationStates.Blocked,
                lastMinute,
                null,
                ct
            );
            return blocked with { QueuedCancelled = cancelled };
        }

        var step = SendStep.Format(
            clearance.DecisionRef,
            request.TargetRef,
            target,
            rendering.ContentDigest(),
            claim.Row?.IdempotencyKey ?? string.Empty
        );
        var now = clock.GetUtcNow();
        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.Dispatching,
                StepRef = step,
                UpdatedAt = now,
            },
            ct
        );
        intent = intent with { StepRef = step };
        if (claim.Row is { } row)
            await intents.SaveAsync(
                row with
                {
                    State = PublicationStates.Dispatching,
                    StepRef = request.ArtifactDigest,
                    UpdatedAt = now,
                },
                ct
            );

        var retriable = !MessagingOperations.IsTemplate(request.Operation);
        for (var attempt = 0; ; attempt++)
        {
            try
            {
                using var deadline = CancellationTokenSource.CreateLinkedTokenSource(ct);
                var remaining = request.Deadline - clock.GetUtcNow();
                if (remaining > TimeSpan.Zero)
                    deadline.CancelAfter(remaining);
                var sent = await SendAsync(
                    clearance,
                    request,
                    rendering,
                    target,
                    intent.IntentId,
                    deadline.Token
                );
                if (sent.State == ProviderMessageStates.Failed)
                {
                    await ReleaseAsync(request, ct);
                    await FailClaimAsync(claim.Row, ct);
                    return await FinishAsync(
                        intent,
                        PublicationStates.Failed,
                        PublicationCodes.ProviderUnavailable,
                        null,
                        ct
                    );
                }
                return await FinishSentAsync(intent, claim.Row, sent, request, ct);
            }
            catch (MessagingProviderRejectedException rejected)
            {
                // A refusal is proof that nothing was sent: the one retry is for a rate limit on a reply that costs nothing.
                if (retriable && attempt == 0 && rejected.Code == PublicationCodes.RateLimited)
                {
                    await Task.Delay(options.RateLimitRetryDelay, ct);
                    continue;
                }
                await ReleaseAsync(request, ct);
                await FailClaimAsync(claim.Row, ct);
                return await FinishAsync(
                    intent,
                    PublicationStates.Failed,
                    MessagingProviderCodes.Map(rejected.Code),
                    null,
                    ct
                );
            }
            catch (Exception exception)
                when (!(exception is OperationCanceledException && ct.IsCancellationRequested))
            {
                // A timeout or any failure that does not prove "nothing was sent" enters RECONCILING and is never resent.
                logger?.LogWarning(
                    "A message send ended with an unknown outcome: {Type}.",
                    exception.GetType().Name
                );
                return await FinishAsync(
                    intent,
                    PublicationStates.Reconciling,
                    PublicationCodes.OutcomeUnknown,
                    null,
                    ct
                );
            }
        }
    }

    private async Task<MessagingProviderMessage> SendAsync(
        ExecutorClearance clearance,
        ExecutorRequest request,
        MessagingRendering rendering,
        string target,
        Guid intentId,
        CancellationToken ct
    )
    {
        var reference = intentId.ToString("N");
        var call = new MessagingSendCall(
            request.TenantId,
            request.RelationshipId,
            request.TargetRef,
            target,
            rendering.Text ?? string.Empty,
            reference
        );
        switch (request.Operation)
        {
            case ExecutorOperations.InstagramCommentReply
            or ExecutorOperations.FacebookCommentReply:
                return await meta.ReplyToCommentAsync(clearance, call, ct);
            case ExecutorOperations.MetaPrivateReplySend:
                return await meta.SendPrivateReplyAsync(clearance, call, ct);
            case ExecutorOperations.InstagramDmReply or ExecutorOperations.FacebookMessengerReply:
                return await meta.ReplyToMessageAsync(clearance, call, ct);
            case ExecutorOperations.WhatsAppSessionReply:
                return await whatsApp.SendSessionReplyAsync(clearance, call, ct);
            default:
                var sent = rendering.Template!;
                // Mixed content is marketing; a template the registry no longer knows is treated as marketing too, the stricter class.
                var approved = await templates.FindAsync(
                    request.TenantId,
                    request.RelationshipId,
                    sent.Name,
                    sent.Locale,
                    ct
                );
                var marketing =
                    approved is null
                    || MessagingUnitSelector.IsMarketing(approved, rendering.EffectivePurpose);
                return await whatsApp.SendTemplateAsync(
                    clearance,
                    new WhatsAppTemplateCall(
                        request.TenantId,
                        request.RelationshipId,
                        request.TargetRef,
                        target,
                        sent.Name,
                        sent.Locale,
                        sent.Variables,
                        marketing ? TemplateCategories.Marketing : TemplateCategories.Utility,
                        reference
                    ),
                    ct
                );
        }
    }

    /// <summary>The pre-flight and the clearance it minted. A provider call needs the engine reference, so a pass without one refuses.</summary>
    private async Task<(ExecutorClearance? Clearance, MessagingExecutorResult? Refusal)> AdmitAsync(
        ExecutorRequest request,
        MessagingRendering rendering,
        CancellationToken ct
    )
    {
        PreflightResult verdict;
        ExecutorClearance? clearance = null;
        try
        {
            if (preflight is IClearingPreflight clearing)
            {
                var outcome = await clearing.RunWithClearanceAsync(request, ct);
                verdict = outcome.Result;
                clearance = outcome.Clearance;
            }
            else
                verdict = await preflight.RunAsync(request, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // A pre-flight that cannot answer (an unreadable kill switch, for one) refuses.
            verdict = PreflightResult.Refuse(PublicationCodes.KillSwitchUnknown);
        }
        if (verdict.Passed && clearance is not null && clearance.Operation == request.Operation)
            return (clearance, null);
        if (verdict.Passed)
            return (
                null,
                MessagingExecutorResult.Refused(MetaPublishCodes.EvidenceVerificationRequired)
            );

        var code = verdict.Code ?? PublicationCodes.NotApproved;
        await ReleaseAsync(request, ct);
        var cancelled = 0;
        if (code == MessagingCodes.Suppressed && rendering.ContactRef is { } contact)
            cancelled = await CancelQueuedAsync(request, contact, ct);
        var offer =
            code == MessagingCodes.WindowClosed
            && request.Operation == ExecutorOperations.WhatsAppSessionReply;
        return (null, MessagingExecutorResult.Refused(code, offer, cancelled));
    }

    /// <summary>After STOP the contact's queued marketing is cancelled locally; the provider is not called.</summary>
    private async Task<int> CancelQueuedAsync(
        ExecutorRequest request,
        string contact,
        CancellationToken ct
    )
    {
        try
        {
            return await canceller.CancelMarketingAsync(
                request.TenantId,
                request.RelationshipId,
                contact,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return 0;
        }
    }

    private async Task<(
        PublicationIntent? Intent,
        bool Created,
        MessagingExecutorResult? Refusal
    )> BeginAsync(ExecutorRequest request, CancellationToken ct)
    {
        try
        {
            var (intent, created) = await intents.BeginAsync(
                request.TenantId,
                request.RelationshipId,
                SandboxFamilies.Messaging,
                request.Operation,
                request.IdempotencyKey,
                request.CanonicalRequestDigest,
                ct
            );
            return (intent, created, null);
        }
        catch (IdempotencyConflictException)
        {
            return (
                null,
                false,
                MessagingExecutorResult.Refused(PublicationCodes.IdempotencyConflict)
            );
        }
    }

    /// <summary>
    /// A comment carries one reply of ours, and a comment gets one private reply: a durable claim per target in the same intent store. Each
    /// try inserts its own numbered claim. A claim whose send failed frees the target for the next number; a sent or unknown one blocks a
    /// replacement; one being worked on by another caller blocks until it is old enough to be called abandoned.
    /// </summary>
    private async Task<(PublicationIntent? Row, string? Refusal)> ClaimAsync(
        ExecutorRequest request,
        string target,
        CancellationToken ct
    )
    {
        if (MessagingIdempotency.ClaimKey(request.Operation, target, 0).Length == 0)
            return (null, null);
        for (var attempt = 0; attempt < MaxClaimAttempts; attempt++)
        {
            var (row, created) = await intents.BeginAsync(
                request.TenantId,
                request.RelationshipId,
                SandboxFamilies.Messaging,
                request.Operation,
                MessagingIdempotency.ClaimKey(request.Operation, target, attempt),
                MessagingIdempotency.ClaimDigest(target),
                ct
            );
            if (created)
                return (row, null);
            switch (row.State)
            {
                case PublicationStates.Failed:
                    continue;
                case PublicationStates.Requested
                    when clock.GetUtcNow() - row.UpdatedAt >= options.InFlightWindow:
                    return (row, null);
                case PublicationStates.Requested:
                    return (null, MessagingCodes.RequestInFlight);
                case PublicationStates.Published:
                    return (
                        null,
                        request.Operation == ExecutorOperations.MetaPrivateReplySend
                            ? MessagingCodes.PrivateReplyAlreadySent
                            : MessagingCodes.CommentAlreadyReplied
                    );
                default:
                    return (null, PublicationCodes.OutcomeUnknown);
            }
        }
        return (null, PublicationCodes.ProviderUnavailable);
    }

    private async Task FailClaimAsync(PublicationIntent? claim, CancellationToken ct)
    {
        if (claim is not null)
            await intents.SaveAsync(
                claim with
                {
                    State = PublicationStates.Failed,
                    UpdatedAt = clock.GetUtcNow(),
                },
                ct
            );
    }

    private async Task ReleaseAsync(ExecutorRequest request, CancellationToken ct)
    {
        if (!MessagingOperations.IsWhatsApp(request.Operation))
            return;
        try
        {
            await reservations.ReleaseAsync(
                request.TenantId,
                request.RelationshipId,
                request.IdempotencyKey,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "A unit reservation could not be released and is retried: {Type}.",
                exception.GetType().Name
            );
        }
    }

    private async Task<MessagingExecutorResult> FinishSentAsync(
        PublicationIntent intent,
        PublicationIntent? claim,
        MessagingProviderMessage sent,
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (MessagingOperations.IsWhatsApp(request.Operation))
        {
            try
            {
                await reservations.SettleAsync(
                    request.TenantId,
                    request.RelationshipId,
                    request.IdempotencyKey,
                    ct
                );
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning(
                    "A unit reservation could not be settled and is retried: {Type}.",
                    exception.GetType().Name
                );
            }
        }
        if (claim is not null)
            await intents.SaveAsync(
                claim with
                {
                    State = PublicationStates.Published,
                    PublicationRef = sent.ProviderRef,
                    UpdatedAt = clock.GetUtcNow(),
                },
                ct
            );
        // The provider accepted and returned its own reference: the approved message was actually sent.
        if (executions is not null)
            await executions.RecordByDigestAsync(
                request.TenantId,
                request.RelationshipId,
                request.ArtifactDigest,
                "accepted:" + (sent.ProviderRef ?? intent.IntentId.ToString("N")),
                ct
            );
        return await FinishAsync(intent, PublicationStates.Published, null, sent.ProviderRef, ct);
    }

    private async Task<MessagingExecutorResult> FinishAsync(
        PublicationIntent intent,
        string state,
        string? code,
        string? messageRef,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var result = Build(intent.IntentId, state, code, messageRef, now);
        await intents.SaveAsync(
            intent with
            {
                State = state,
                Code = code,
                ProviderCorrelation = messageRef,
                PublicationRef = messageRef,
                ReceiptDigest = result.Receipt.ReceiptDigest,
                UpdatedAt = now,
            },
            ct
        );
        logger?.LogInformation(
            "Messaging operation {Operation} ended in state {State} with code {Code}.",
            intent.Operation,
            state,
            code ?? "none"
        );
        return result;
    }

    /// <summary>The same request again returns what the first one did, and calls nothing. Whatever stopped a request after its intent was written (a thread muted in the last moment, for one) stays stopped for that digest: a changed proposal is a new one.</summary>
    private MessagingExecutorResult? Replay(PublicationIntent intent) =>
        intent.State
            is PublicationStates.Published
                or PublicationStates.Failed
                or PublicationStates.Blocked
                or PublicationStates.Stopped
                or PublicationStates.OutcomeUnknown
                or PublicationStates.Reconciling
            ? new MessagingExecutorResult(
                new ExecutorReceipt(
                    intent.State,
                    intent.ProviderCorrelation,
                    intent.PublicationRef,
                    intent.State == PublicationStates.Published ? intent.UpdatedAt : null,
                    intent.ReceiptDigest,
                    intent.Code
                ),
                intent.PublicationRef,
                false,
                0
            )
            : null;

    private MessagingExecutorResult Build(
        Guid intentId,
        string state,
        string? code,
        string? messageRef,
        DateTimeOffset now
    )
    {
        var digest = Convert.ToHexStringLower(
            SHA256.HashData(Encoding.UTF8.GetBytes($"{intentId:N}|{state}|{messageRef}|{code}"))
        );
        return new MessagingExecutorResult(
            new ExecutorReceipt(
                state,
                messageRef,
                messageRef,
                state == PublicationStates.Published ? now : null,
                digest,
                code
            ),
            messageRef,
            false,
            0
        );
    }
}

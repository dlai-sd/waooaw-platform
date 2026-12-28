// Implements: architecture/reference/components/dma-executors-pack.md §4.3 to §4.9 (WC219-R023, WC219-R024, WC219-R025, WC219-R026, WC219-R027, WC219-R028, WC219-R030, WC219-R032, WC219-R033, WC219-R034, WC219-R035, WC219-R036)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Email;

/// <summary>
/// One send of one approved email. <c>CeDecisionId</c> is the Constitutional Engine decision that allowed the execute step with the
/// closed <c>operation</c> <c>email.send</c>; without it nothing reaches the provider. <c>DispatchRecipients</c> is the set sent to now (a
/// subset of the approved set); null means the whole approved set.
/// </summary>
public sealed record EmailExecuteCommand(
    ExecutorRequest Request,
    Guid? CeDecisionId,
    IReadOnlyList<string>? DispatchRecipients = null
);

public static class EmailRecipientStatuses
{
    public const string Sent = "SENT";
    public const string Duplicate = "DUPLICATE";
    public const string Dropped = "DROPPED";
    public const string Held = "HELD";
    public const string Reconciling = "RECONCILING";
    public const string Unknown = "OUTCOME_UNKNOWN";
    public const string Failed = "FAILED";
    public const string Stopped = "STOPPED";
    public const string Blocked = "BLOCKED";
}

/// <summary>What became of one recipient. It holds the contact reference, the hash and the masked address, never the address.</summary>
public sealed record EmailRecipientOutcome(
    string ContactId,
    string? AddressHash,
    string? MaskedAddress,
    string Status,
    string? Code,
    DateTimeOffset? NotBefore,
    ExecutorReceipt? Receipt
);

public sealed record EmailSendResult(
    ExecutorReceipt Summary,
    IReadOnlyList<EmailRecipientOutcome> Recipients
)
{
    /// <summary>Recipients the provider accepted for this digest, including those a repeat found already sent.</summary>
    public int Accepted =>
        Recipients.Count(recipient =>
            recipient.Status is EmailRecipientStatuses.Sent or EmailRecipientStatuses.Duplicate
        );
}

/// <summary>
/// The email executor (E2): the only code that calls <see cref="IEmailProviderClient.SendEmailAsync"/>. A send is a fan-out of one child
/// intent per recipient, keyed by <c>(artifact digest, recipient hash)</c>. Every child runs the seven pre-flight checks with the
/// recipient's own consent, sandbox and window; a recipient that fails is dropped and the others go on, a refusal about the whole send
/// stops the fan-out. A timeout is never sent again.
/// </summary>
public sealed class EmailExecutor(
    IExecutorPreflight preflight,
    IPublicationIntentStore intents,
    ISandboxGuard guard,
    IEmailProviderClient client,
    IEmailRecipientDirectory directory,
    IEmailApprovalReader approvals,
    IEmailThreadCatalogUnits units,
    IEmailSpendReservations reservations,
    IEmailOfferTerms offers,
    EmailUnsubscribeLinks links,
    EmailRecheckNotes notes,
    EmailOptions options,
    TimeProvider clock,
    ILogger<EmailExecutor>? logger = null,
    Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder? executions = null
)
{
    private sealed class FanOut
    {
        public List<EmailRecipientOutcome> Outcomes { get; } = [];
        public string? StopCode { get; set; }
        public int Sent { get; set; }
    }

    public async Task<EmailSendResult> ExecuteAsync(
        EmailExecuteCommand command,
        CancellationToken ct
    )
    {
        var request = command.Request;
        var (rendering, refusal) = await ValidateAsync(command, ct);
        if (rendering is null)
            return Whole(refusal!);

        var dispatch = (command.DispatchRecipients ?? rendering.Recipients).ToArray();
        if (!await UnitRegisteredAsync(ct))
            return Whole(EmailCodes.PriceUnknown);
        var reservation = await reservations.ReserveAsync(request, dispatch.Length, ct);
        if (!reservation.Reserved)
            return Whole(reservation.Code ?? EmailCodes.PriceUnknown);

        var run = new FanOut();
        try
        {
            foreach (var contactId in dispatch)
            {
                if (run.StopCode is { } stopped)
                    run.Outcomes.Add(Remaining(contactId, stopped));
                else
                    await SendOneAsync(command, rendering, contactId, run, ct);
            }
        }
        finally
        {
            // The reservation settles from what the provider accepted; the rest is released.
            if (reservation.ReservationId is { } reservationId)
                await reservations.SettleAsync(reservationId, run.Sent, CancellationToken.None);
        }

        // The provider accepted at least one send: the approved email was actually sent. This is acceptance by the provider; delivery, opens and replies are outcomes observed later and
        // are never what is recorded here.
        if (
            executions is not null
            && run.Sent > 0
            && run.Outcomes.FirstOrDefault(outcome => outcome.Status == EmailRecipientStatuses.Sent)
                is { Receipt: { } sentReceipt }
        )
            await executions.RecordByDigestAsync(
                request.TenantId,
                request.RelationshipId,
                request.ArtifactDigest,
                "accepted:" + (sentReceipt.ReceiptDigest ?? sentReceipt.PublicationRef ?? "email"),
                ct
            );
        var result = new EmailSendResult(Summarise(run), run.Outcomes);
        logger?.LogInformation(
            "email_executor tenant={TenantId} item={ItemId} accepted={Accepted} recipients={Recipients} state={State} code={Code}",
            request.TenantId,
            request.ItemId,
            result.Accepted,
            run.Outcomes.Count,
            result.Summary.State,
            result.Summary.Code
        );
        return result;
    }

    private async Task<(EmailRendering? Rendering, string? Code)> ValidateAsync(
        EmailExecuteCommand command,
        CancellationToken ct
    )
    {
        var request = command.Request;
        if (!options.Enabled)
            return (null, PublicationCodes.NotConfigured);
        if (
            !ExecutorOperations.IsAdmitted(request.Operation)
            || request.Operation != ExecutorOperations.EmailSend
        )
            return (null, PublicationCodes.OperationNotAdmitted);
        if (command.CeDecisionId is null || command.CeDecisionId == Guid.Empty)
            return (null, PublicationCodes.NotApproved);
        if (request.Family != SandboxFamilies.Email)
            return (null, PublicationCodes.InvalidRequest);
        var (rendering, code) = EmailRendering.Parse(request.Rendering);
        if (rendering is null)
            return (null, code ?? PublicationCodes.InvalidRequest);

        // Only the exact approved subject, body, media and sender are sent: any change is refused before any call.
        if (
            !string.Equals(
                rendering.ComputedArtifactDigest,
                request.ArtifactDigest,
                StringComparison.Ordinal
            )
            || !string.Equals(
                EmailDigests.RecipientSet(rendering.Recipients),
                rendering.RecipientSetDigest,
                StringComparison.Ordinal
            )
        )
            return (null, PublicationCodes.DigestMismatch);

        // The recipients of this dispatch are a subset of the approved set, never a superset.
        var dispatch = command.DispatchRecipients ?? rendering.Recipients;
        if (
            dispatch.Count == 0
            || dispatch.Distinct(StringComparer.Ordinal).Count() != dispatch.Count
            || dispatch.Any(contact =>
                !rendering.Recipients.Contains(contact, StringComparer.Ordinal)
            )
        )
            return (
                null,
                dispatch.Count == 0
                    ? PublicationCodes.InvalidRequest
                    : EmailCodes.RecipientSetExceedsApproval
            );

        var now = clock.GetUtcNow();
        if (now < rendering.Window.Start || now > rendering.Window.End)
            return (null, EmailCodes.WindowClosed);

        // Pre-flight 1: both owner acts exist and neither is older than the 24 hours of an email send (D-EML-3).
        var approval = await ReadApprovalAsync(request, ct);
        if (approval is null)
            return (null, PublicationCodes.NotApproved);
        if (
            now - approval.ApprovedAt > options.ApprovalWindow
            || now - approval.ScopeConfirmedAt > options.ApprovalWindow
        )
            return (null, EmailCodes.ApprovalExpired);

        // A sequence send is approved by itself and the offer is read again now (offer.terms, BA record 2).
        if (
            (rendering.SequencePlan || rendering.OfferRef is not null)
            && !await OfferCurrentAsync(request, rendering, ct)
        )
            return (null, EmailCodes.OfferTermsChanged);

        // Without an unsubscribe link no marketing email goes out.
        return links.UrlFor(request.TenantId, request.RelationshipId, dispatch[0]) is null
            ? (null, PublicationCodes.NotConfigured)
            : (rendering, null);
    }

    private async Task<EmailApproval?> ReadApprovalAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        try
        {
            return await approvals.ReadAsync(request, ct);
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return null;
        }
    }

    private async Task<bool> OfferCurrentAsync(
        ExecutorRequest request,
        EmailRendering rendering,
        CancellationToken ct
    )
    {
        if (rendering.OfferRef is not { } offerRef)
            return false;
        try
        {
            return await offers.IsCurrentAsync(
                request.TenantId,
                request.RelationshipId,
                offerRef,
                ct
            )
                is true;
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return false;
        }
    }

    private async Task<bool> UnitRegisteredAsync(CancellationToken ct)
    {
        try
        {
            return await units.IsRegisteredAsync(EmailUnits.Message, ct);
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return false;
        }
    }

    private async Task SendOneAsync(
        EmailExecuteCommand command,
        EmailRendering rendering,
        string contactId,
        FanOut run,
        CancellationToken ct
    )
    {
        var request = command.Request;
        EmailRecipient? recipient;
        try
        {
            recipient = await directory.ResolveAsync(
                request.TenantId,
                request.RelationshipId,
                contactId,
                ct
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            recipient = null;
        }
        if (recipient is null)
        {
            run.Outcomes.Add(
                Outcome(
                    contactId,
                    null,
                    EmailRecipientStatuses.Dropped,
                    EmailCodes.RecipientUnavailable
                )
            );
            return;
        }
        // The guard runs for this recipient before anything else is done for it; a guard that cannot answer refuses.
        if (!await SandboxAllowsAsync(recipient, ct))
        {
            run.Outcomes.Add(
                Outcome(
                    contactId,
                    recipient,
                    EmailRecipientStatuses.Dropped,
                    PublicationCodes.SandboxOnly
                )
            );
            return;
        }

        var key = EmailDigests.IdempotencyKey(request.ArtifactDigest, recipient.AddressHash);
        var child = request with
        {
            TargetKind = SandboxTargetKinds.AddressHash,
            TargetRef = recipient.AddressHash,
            IdempotencyKey = key,
            CanonicalRequestDigest = EmailDigests.RequestDigest(
                request.ArtifactDigest,
                recipient.AddressHash
            ),
            Rendering = EmailRendering.WithRecipient(request.Rendering, recipient.Reference),
        };

        PublicationIntent intent;
        bool created;
        try
        {
            (intent, created) = await intents.BeginAsync(
                request.TenantId,
                request.RelationshipId,
                request.Family,
                request.Operation,
                key,
                child.CanonicalRequestDigest,
                ct
            );
        }
        catch (IdempotencyConflictException)
        {
            run.StopCode = PublicationCodes.IdempotencyConflict;
            run.Outcomes.Add(
                Outcome(
                    contactId,
                    recipient,
                    EmailRecipientStatuses.Blocked,
                    PublicationCodes.IdempotencyConflict
                )
            );
            return;
        }

        // The same recipient and digest again returns the original receipt and sends nothing; a blocked or slipped intent sent nothing and may go on.
        if (
            !created
            && intent.State
                is not (
                    PublicationStates.Requested
                    or PublicationStates.Validating
                    or PublicationStates.Blocked
                    or PublicationStates.Accepted
                )
        )
        {
            // A call that was under way when the process stopped is unknown, so it is settled by a read and never sent again.
            if (intent.State == PublicationStates.Dispatching)
                intent = await SaveAsync(
                    intent with
                    {
                        State = PublicationStates.Reconciling,
                        Code = null,
                    },
                    ct
                );
            run.Outcomes.Add(ExistingOutcome(contactId, recipient, intent));
            return;
        }

        var verdict = await preflight.RunAsync(child, ct);
        if (!verdict.Passed)
        {
            await RefusedAsync(contactId, recipient, intent, verdict.Code, run, ct);
            return;
        }

        var url = links.UrlFor(request.TenantId, request.RelationshipId, contactId);
        if (url is null)
        {
            await RefusedAsync(
                contactId,
                recipient,
                intent,
                PublicationCodes.NotConfigured,
                run,
                ct
            );
            return;
        }
        intent = await SaveAsync(
            intent with
            {
                State = PublicationStates.Dispatching,
                StepRef = $"email:{rendering.SenderIdentityRef}",
                Code = null,
            },
            ct
        );
        var call = new EmailSendCall(
            request.TenantId,
            rendering.SenderIdentityRef,
            rendering.From,
            recipient.AddressForSend(),
            recipient.MaskedAddress,
            recipient.AddressHash,
            rendering.Subject,
            rendering.Body,
            rendering.Media,
            url,
            key,
            EmailEventParser.TagFor(request.TenantId, request.RelationshipId, contactId, key),
            command.CeDecisionId!.Value
        );
        try
        {
            var receipt = await client.SendEmailAsync(call, ct);
            await CompleteAsync(contactId, recipient, intent, receipt, run, ct);
        }
        catch (EmailClientException failure)
        {
            await FailedAsync(contactId, recipient, intent, failure.Failure, run, ct);
        }
    }

    private async Task RefusedAsync(
        string contactId,
        EmailRecipient recipient,
        PublicationIntent intent,
        string? refusal,
        FanOut run,
        CancellationToken ct
    )
    {
        var code = refusal ?? PublicationCodes.PolicyBlocked;
        var stopped =
            code
            is PublicationCodes.KillSwitch
                or PublicationCodes.KillSwitchUnknown
                or PublicationCodes.Stopped;
        await SaveAsync(
            intent with
            {
                State =
                    code == PublicationCodes.Stopped
                        ? PublicationStates.Stopped
                        : PublicationStates.Blocked,
                Code = code,
            },
            ct
        );
        if (EmailCodes.RecipientScoped.Contains(code))
        {
            // Quiet hours move the recipient to the next allowed time; every other recipient code drops the recipient. Nothing is sent now.
            var notBefore =
                code == EmailCodes.QuietHours ? notes.Take(recipient.AddressHash) : null;
            run.Outcomes.Add(
                Outcome(
                    contactId,
                    recipient,
                    code == EmailCodes.QuietHours
                        ? EmailRecipientStatuses.Held
                        : EmailRecipientStatuses.Dropped,
                    code,
                    notBefore
                )
            );
            return;
        }
        // A refusal about the whole send stops the fan-out: the next recipient would only meet the same one.
        run.StopCode = code;
        run.Outcomes.Add(
            Outcome(
                contactId,
                recipient,
                stopped ? EmailRecipientStatuses.Stopped : EmailRecipientStatuses.Blocked,
                code
            )
        );
    }

    private async Task CompleteAsync(
        string contactId,
        EmailRecipient recipient,
        PublicationIntent intent,
        EmailSendReceipt receipt,
        FanOut run,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        // An acceptance that lands after a stop is evidence only; the intent stays stopped and the provider's acceptance is still counted.
        var current = await intents.FindAsync(intent.TenantId, intent.IdempotencyKey, ct);
        var stopped = current is { State: PublicationStates.Stopped };
        var reference =
            receipt.ProviderMessageRef.Length <= 128 ? receipt.ProviderMessageRef : null;
        var next = intent with
        {
            State = stopped ? PublicationStates.Stopped : PublicationStates.Published,
            ProviderCorrelation = reference,
            PublicationRef = reference,
            ReceiptDigest = EmailDigests.Sha256Hex(
                $"{ExecutorOperations.EmailSend}|{reference}|{intent.RequestDigest}"
            ),
            Code = stopped ? MetaPublishCodes.LateSuccessEvidence : null,
            UpdatedAt = now,
        };
        await intents.SaveAsync(next, ct);
        run.Sent++;
        run.Outcomes.Add(
            Outcome(
                contactId,
                recipient,
                EmailRecipientStatuses.Sent,
                next.Code,
                receipt: ReceiptOf(next)
            )
        );
        logger?.LogDebug(
            "email_recipient hash={Hash} masked={Masked} status={Status}",
            recipient.AddressHash,
            recipient.MaskedAddress,
            EmailRecipientStatuses.Sent
        );
    }

    private async Task FailedAsync(
        string contactId,
        EmailRecipient recipient,
        PublicationIntent intent,
        EmailClientFailure failure,
        FanOut run,
        CancellationToken ct
    )
    {
        PublicationIntent next;
        string status;
        string? code = null;
        switch (failure)
        {
            case EmailClientFailure.RateLimited:
                // The provider says nothing was sent; the recipient waits and the rest of the fan-out waits with it.
                next = intent with
                {
                    State = PublicationStates.Accepted,
                    Code = PublicationCodes.RateLimited,
                };
                status = EmailRecipientStatuses.Held;
                code = PublicationCodes.RateLimited;
                run.StopCode = PublicationCodes.RateLimited;
                break;
            case EmailClientFailure.Rejected:
                next = intent with
                {
                    State = PublicationStates.Failed,
                    Code = EmailCodes.ContentRejected,
                };
                status = EmailRecipientStatuses.Failed;
                code = EmailCodes.ContentRejected;
                break;
            case EmailClientFailure.NotConfigured:
                next = intent with
                {
                    State = PublicationStates.Blocked,
                    Code = PublicationCodes.NotConfigured,
                };
                status = EmailRecipientStatuses.Blocked;
                code = PublicationCodes.NotConfigured;
                run.StopCode = PublicationCodes.NotConfigured;
                break;
            default:
                // A timeout or an unclear failure: whether the provider sent it is not known, so it is never sent again.
                next = intent with
                {
                    State = PublicationStates.Reconciling,
                    Code = null,
                };
                status = EmailRecipientStatuses.Reconciling;
                break;
        }
        await SaveAsync(next, ct);
        run.Outcomes.Add(Outcome(contactId, recipient, status, code, receipt: ReceiptOf(next)));
        logger?.LogDebug(
            "email_recipient hash={Hash} masked={Masked} status={Status} code={Code}",
            recipient.AddressHash,
            recipient.MaskedAddress,
            status,
            code
        );
    }

    private async Task<bool> SandboxAllowsAsync(EmailRecipient recipient, CancellationToken ct)
    {
        try
        {
            return (
                    await guard.CheckAsync(
                        SandboxFamilies.Email,
                        SandboxTargetKinds.RecipientDomain,
                        recipient.Domain,
                        ct
                    )
                ).Allowed
                || (
                    await guard.CheckAsync(
                        SandboxFamilies.Email,
                        SandboxTargetKinds.AddressHash,
                        recipient.AddressHash,
                        ct
                    )
                ).Allowed;
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return false;
        }
    }

    private async Task<PublicationIntent> SaveAsync(PublicationIntent intent, CancellationToken ct)
    {
        var next = intent with { UpdatedAt = clock.GetUtcNow() };
        await intents.SaveAsync(next, ct);
        return next;
    }

    private static EmailRecipientOutcome Outcome(
        string contactId,
        EmailRecipient? recipient,
        string status,
        string? code,
        DateTimeOffset? notBefore = null,
        ExecutorReceipt? receipt = null
    ) =>
        new(
            contactId,
            recipient?.AddressHash,
            recipient?.MaskedAddress,
            status,
            code,
            notBefore,
            receipt
        );

    private static EmailRecipientOutcome Remaining(string contactId, string code) =>
        Outcome(
            contactId,
            null,
            code
                    is PublicationCodes.KillSwitch
                        or PublicationCodes.KillSwitchUnknown
                        or PublicationCodes.Stopped
                    ? EmailRecipientStatuses.Stopped
                : code == PublicationCodes.RateLimited ? EmailRecipientStatuses.Held
                : EmailRecipientStatuses.Blocked,
            code
        );

    private static EmailRecipientOutcome ExistingOutcome(
        string contactId,
        EmailRecipient recipient,
        PublicationIntent intent
    ) =>
        Outcome(
            contactId,
            recipient,
            intent.State switch
            {
                PublicationStates.Published => EmailRecipientStatuses.Duplicate,
                PublicationStates.Reconciling => EmailRecipientStatuses.Reconciling,
                PublicationStates.OutcomeUnknown => EmailRecipientStatuses.Unknown,
                PublicationStates.Stopped => EmailRecipientStatuses.Stopped,
                _ => EmailRecipientStatuses.Failed,
            },
            intent.Code,
            receipt: ReceiptOf(intent)
        );

    private ExecutorReceipt Summarise(FanOut run)
    {
        var outcomes = run.Outcomes;
        var now = clock.GetUtcNow();
        var digest = EmailDigests.Sha256Hex(
            string.Join(
                '\n',
                outcomes.Select(outcome => $"{outcome.AddressHash}:{outcome.Status}:{outcome.Code}")
            )
        );
        var accepted = outcomes.Count(outcome =>
            outcome.Status is EmailRecipientStatuses.Sent or EmailRecipientStatuses.Duplicate
        );
        if (accepted == outcomes.Count)
            return new ExecutorReceipt(PublicationStates.Published, null, null, now, digest, null);
        if (accepted > 0)
            // Partial completion is never retried for a recipient that was accepted.
            return new ExecutorReceipt(
                PublicationStates.Published,
                null,
                null,
                now,
                digest,
                EmailCodes.PartialFailure
            );
        if (outcomes.Any(outcome => outcome.Status == EmailRecipientStatuses.Reconciling))
            return new ExecutorReceipt(
                PublicationStates.Reconciling,
                null,
                null,
                null,
                digest,
                null
            );
        return new ExecutorReceipt(
            run.StopCode == PublicationCodes.Stopped
                ? PublicationStates.Stopped
                : PublicationStates.Blocked,
            null,
            null,
            null,
            digest,
            run.StopCode ?? outcomes.FirstOrDefault()?.Code ?? EmailCodes.NoEligibleRecipient
        );
    }

    private static EmailSendResult Whole(string code) =>
        new(new ExecutorReceipt(PublicationStates.Blocked, null, null, null, null, code), []);

    private static ExecutorReceipt ReceiptOf(PublicationIntent intent) =>
        new(
            intent.State,
            intent.ProviderCorrelation,
            intent.PublicationRef,
            intent.State == PublicationStates.Published ? intent.UpdatedAt : null,
            intent.ReceiptDigest,
            intent.Code
        );
}

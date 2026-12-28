// Implements: architecture/reference/components/dma-executors-pack.md §3.3 to §3.8 (WC217-R031, WC217-R032, WC217-R033, WC217-R034, WC217-R035, WC217-R036, WC217-R038, WC217-R039, WC217-R040, WC217-R041, WC217-R042)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// One Google request with the Constitutional Engine decision id that allowed it. The CE action is <c>REAL_WORK_EXECUTE_STEP</c> with
/// the closed <c>operation</c>; without a decision id nothing reaches Google.
/// </summary>
public sealed record GbpExecuteCommand(ExecutorRequest Request, Guid? CeDecisionId);

/// <summary>
/// The Google Business Profile executor (E1): the only code that calls the write methods of <see cref="IGoogleBusinessClient"/>.
/// It sends exactly the approved content, once per idempotency key, and keeps only ids and digests.
/// </summary>
public sealed class GbpExecutor(
    IExecutorPreflight preflight,
    IPublicationIntentStore intents,
    ISandboxGuard guard,
    IGoogleProfileConnection connection,
    IGoogleBusinessClient client,
    IGbpOwnerNotifier notifier,
    IGoogleDerivedStore derived,
    GbpWritePacer pacer,
    IGbpDelay delay,
    GoogleOptions options,
    TimeProvider clock,
    ILogger<GbpExecutor> logger,
    Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder? executions = null
)
{
    private sealed record DispatchContext(
        ExecutorRequest Request,
        GbpParsedRequest Parsed,
        GoogleCallContext Call,
        bool PreviouslySlipped
    );

    private sealed record WriteOutcome(GbpWriteReceipt? Written, ExecutorReceipt? Final);

    public async Task<ExecutorReceipt> ExecuteAsync(GbpExecuteCommand command, CancellationToken ct)
    {
        var request = command.Request;
        if (!options.PublicationEnabled || !options.GbpExecutorEnabled)
            return Refused(PublicationCodes.NotConfigured);
        if (
            !ExecutorOperations.IsAdmitted(request.Operation)
            || !GbpOperations.IsGbp(request.Operation)
        )
            return Refused(PublicationCodes.OperationNotAdmitted);
        if (command.CeDecisionId is null || command.CeDecisionId == Guid.Empty)
            return Refused(PublicationCodes.NotApproved);
        if (
            request.Family != SandboxFamilies.GoogleProfile
            || request.TargetKind != SandboxTargetKinds.GbpLocation
        )
            return Refused(PublicationCodes.InvalidRequest);
        var (parsed, parseCode) = GbpRenderingParser.Parse(request);
        if (parsed is null)
            return Refused(parseCode ?? PublicationCodes.InvalidRequest);
        // Only the exact approved content is sent: any change is refused before any call.
        if (
            !string.Equals(
                parsed.ComputedArtifactDigest,
                request.ArtifactDigest,
                StringComparison.Ordinal
            )
        )
            return Refused(PublicationCodes.DigestMismatch);

        PublicationIntent intent;
        bool created;
        try
        {
            (intent, created) = await intents.BeginAsync(
                request.TenantId,
                request.RelationshipId,
                request.Family,
                request.Operation,
                request.IdempotencyKey,
                request.CanonicalRequestDigest,
                ct
            );
        }
        catch (IdempotencyConflictException)
        {
            return Refused(PublicationCodes.IdempotencyConflict);
        }
        // The same key again returns the original outcome; a blocked or slipped intent has sent nothing and may go on.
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
            return ReceiptOf(intent);
        var previouslySlipped = intent.Code == PublicationCodes.RateLimited;

        var verdict = await preflight.RunAsync(request, ct);
        if (!verdict.Passed)
            return await BlockAsync(intent, verdict.Code ?? PublicationCodes.PolicyBlocked, ct);

        var facts = await connection.GetFactsAsync(request.TenantId, ct);
        if (facts is null)
            return await BlockAsync(intent, GoogleCodes.NeedsConnection, ct);
        if (!await SandboxAllowsAsync(request, ct))
            return await BlockAsync(intent, PublicationCodes.SandboxOnly, ct);

        var context = new DispatchContext(
            request,
            parsed,
            new GoogleCallContext(request.TenantId, facts.ConnectionId, request.TargetRef),
            previouslySlipped
        );
        intent = intent with
        {
            State = PublicationStates.Dispatching,
            StepRef = new GbpStepHint(
                request.Operation,
                request.TargetRef,
                parsed.Subject,
                parsed.ExpectedReadbackDigest
            ).Format(),
            Code = null,
            UpdatedAt = clock.GetUtcNow(),
        };
        await intents.SaveAsync(intent, ct);

        var receipt = request.Operation switch
        {
            ExecutorOperations.GbpPostCreate => await PostAsync(intent, context, ct),
            ExecutorOperations.GbpProfileUpdate => await UpdateAsync(intent, context, ct),
            _ => await ReplyAsync(intent, context, ct),
        };
        logger.LogInformation(
            "gbp_executor operation={Operation} tenant={TenantId} item={ItemId} state={State} code={Code}",
            request.Operation,
            request.TenantId,
            request.ItemId,
            receipt.State,
            receipt.Code
        );
        return receipt;
    }

    private async Task<ExecutorReceipt> PostAsync(
        PublicationIntent intent,
        DispatchContext d,
        CancellationToken ct
    )
    {
        var outcome = await WriteAsync(
            intent,
            d,
            () => client.CreatePostAsync(d.Call, d.Parsed.Post!, d.Request.IdempotencyKey, ct),
            ct
        );
        if (outcome.Final is not null)
            return outcome.Final;
        var written = outcome.Written!;
        var readback = await TryReadAsync(() => client.GetPostAsync(d.Call, written.Ref, ct));
        var proven =
            readback is { Exists: true }
            && readback.ContentDigest == d.Parsed.ExpectedReadbackDigest;
        return await CompleteWriteAsync(intent, d, written, proven, readback?.ContentDigest, ct);
    }

    private async Task<ExecutorReceipt> UpdateAsync(
        PublicationIntent intent,
        DispatchContext d,
        CancellationToken ct
    )
    {
        var (live, final) = await ReadAsync(
            intent,
            d,
            () => client.GetProfileFieldAsync(d.Call, d.Parsed.Field!, ct),
            ct
        );
        if (final is not null)
            return final;
        // The approved edit was made against one before value; if the live value moved, nothing is written and the owner sees both.
        if (live!.ValueDigest != d.Parsed.BeforeDigest)
        {
            await derived.AddAsync(
                d.Request.TenantId,
                "live_value_digest",
                live.ValueDigest,
                clock.GetUtcNow(),
                ct
            );
            await notifier.NotifyBeforeValueChangedAsync(
                new GbpBeforeValueNotice(
                    d.Request.TenantId,
                    d.Request.ItemId,
                    d.Parsed.BeforeDigest!,
                    live.ValueDigest,
                    live.LiveValueForDisplay,
                    d.Request.RelationshipId
                ),
                ct
            );
            return await BlockAsync(intent, GoogleCodes.BeforeValueChanged, ct);
        }

        var outcome = await WriteAsync(
            intent,
            d,
            () =>
                client.UpdateProfileFieldAsync(
                    d.Call,
                    d.Parsed.Field!,
                    d.Parsed.Value!.Value,
                    d.Request.IdempotencyKey,
                    ct
                ),
            ct
        );
        if (outcome.Final is not null)
            return outcome.Final;
        var written = outcome.Written!;
        var readback = await TryReadAsync(() =>
            client.GetProfileFieldAsync(d.Call, d.Parsed.Field!, ct)
        );
        var proven = readback?.ValueDigest == d.Parsed.ExpectedReadbackDigest;
        return await CompleteWriteAsync(intent, d, written, proven, readback?.ValueDigest, ct);
    }

    private async Task<ExecutorReceipt> ReplyAsync(
        PublicationIntent intent,
        DispatchContext d,
        CancellationToken ct
    )
    {
        var (review, final) = await ReadAsync(
            intent,
            d,
            () => client.GetReviewAsync(d.Call, d.Parsed.ReviewRef!, ct),
            ct
        );
        if (final is not null)
            return final;
        if (!review!.Exists)
            return await FailAsync(intent, GoogleCodes.NotAccessible, ct);
        // A review that already has a reply gets no second write; the owner is told.
        if (review.HasReply)
        {
            await notifier.NotifyReviewAlreadyRepliedAsync(
                d.Request.TenantId,
                d.Request.RelationshipId,
                d.Request.ItemId,
                ct
            );
            return await BlockAsync(intent, GoogleCodes.VersionConflict, ct);
        }
        await derived.AddAsync(
            d.Request.TenantId,
            "review_ref_digest",
            GbpDigests.Sha256Hex(d.Parsed.ReviewRef!),
            clock.GetUtcNow(),
            ct
        );

        var outcome = await WriteAsync(
            intent,
            d,
            () =>
                client.ReplyToReviewAsync(
                    d.Call,
                    d.Parsed.ReviewRef!,
                    d.Parsed.ReplyText!,
                    d.Parsed.Language!,
                    d.Request.IdempotencyKey,
                    ct
                ),
            ct
        );
        if (outcome.Final is not null)
            return outcome.Final;
        var written = outcome.Written!;
        var readback = await TryReadAsync(() =>
            client.GetReviewAsync(d.Call, d.Parsed.ReviewRef!, ct)
        );
        var proven =
            readback is { HasReply: true }
            && readback.ReplyDigest == d.Parsed.ExpectedReadbackDigest;
        return await CompleteWriteAsync(intent, d, written, proven, readback?.ReplyDigest, ct);
    }

    private async Task<WriteOutcome> WriteAsync(
        PublicationIntent intent,
        DispatchContext d,
        Func<Task<GbpWriteReceipt>> write,
        CancellationToken ct
    )
    {
        // An emergency stop that landed since pre-flight stops the dispatch before the write.
        var current = await intents.FindAsync(d.Request.TenantId, d.Request.IdempotencyKey, ct);
        if (current is { State: PublicationStates.Stopped })
            return new WriteOutcome(null, ReceiptOf(current));
        for (var attempt = 0; ; attempt++)
        {
            if (!pacer.TryAcquire(d.Request.TargetRef))
                return new WriteOutcome(null, await SlipAsync(intent, d, ct));
            try
            {
                return new WriteOutcome(await write(), null);
            }
            catch (GoogleClientException failure)
            {
                switch (failure.Failure)
                {
                    // Rate limiting spends nothing, so it is retried once only, then the item slips.
                    case GoogleClientFailure.RateLimited when attempt == 0:
                        await delay.WaitAsync(options.RateLimitRetryDelay, ct);
                        continue;
                    case GoogleClientFailure.RateLimited:
                        return new WriteOutcome(null, await SlipAsync(intent, d, ct));
                    case GoogleClientFailure.InvalidGrant:
                        return new WriteOutcome(null, await NeedsRepairAsync(intent, d, ct));
                    case GoogleClientFailure.ContentRejected:
                        return new WriteOutcome(
                            null,
                            await FailAsync(intent, GoogleCodes.ContentRejected, ct)
                        );
                    case GoogleClientFailure.NotAccessible:
                        return new WriteOutcome(
                            null,
                            await FailAsync(intent, GoogleCodes.NotAccessible, ct)
                        );
                    case GoogleClientFailure.NotConfigured:
                        return new WriteOutcome(
                            null,
                            await BlockAsync(intent, PublicationCodes.NotConfigured, ct)
                        );
                    default:
                        // A timeout or an unclear failure: whether Google applied it is unknown, so it is never written again.
                        return new WriteOutcome(null, await ReconcilingAsync(intent, ct));
                }
            }
        }
    }

    private async Task<(T? Value, ExecutorReceipt? Final)> ReadAsync<T>(
        PublicationIntent intent,
        DispatchContext d,
        Func<Task<T>> read,
        CancellationToken ct
    )
        where T : class
    {
        try
        {
            return (await read(), null);
        }
        catch (GoogleClientException failure)
        {
            return (
                null,
                failure.Failure switch
                {
                    GoogleClientFailure.InvalidGrant => await NeedsRepairAsync(intent, d, ct),
                    GoogleClientFailure.NotConfigured => await BlockAsync(
                        intent,
                        PublicationCodes.NotConfigured,
                        ct
                    ),
                    GoogleClientFailure.NotAccessible => await FailAsync(
                        intent,
                        GoogleCodes.NotAccessible,
                        ct
                    ),
                    _ => await BlockAsync(intent, PublicationCodes.ProviderUnavailable, ct),
                }
            );
        }
    }

    private static async Task<T?> TryReadAsync<T>(Func<Task<T>> read)
        where T : class
    {
        try
        {
            return await read();
        }
        catch (GoogleClientException)
        {
            return null;
        }
    }

    private async Task<ExecutorReceipt> CompleteWriteAsync(
        PublicationIntent intent,
        DispatchContext d,
        GbpWriteReceipt written,
        bool proven,
        string? readbackDigest,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        if (readbackDigest is not null)
            await derived.AddAsync(d.Request.TenantId, "readback_digest", readbackDigest, now, ct);
        // A success that lands after a stop is recorded as evidence only; the intent stays stopped.
        var current = await intents.FindAsync(d.Request.TenantId, d.Request.IdempotencyKey, ct);
        var stopped = current is { State: PublicationStates.Stopped };
        var next = intent with
        {
            State =
                stopped ? PublicationStates.Stopped
                : proven ? PublicationStates.Published
                : PublicationStates.Reconciling,
            ProviderCorrelation = written.ProviderCorrelation,
            PublicationRef = written.Ref,
            ReceiptDigest = proven
                ? GbpDigests.Sha256Hex(
                    $"{d.Request.Operation}|{written.Ref}|{d.Parsed.ExpectedReadbackDigest}"
                )
                : null,
            Code = stopped ? GoogleCodes.LateSuccessEvidenceOnly : null,
            UpdatedAt = now,
        };
        await intents.SaveAsync(next, ct);
        // The provider's write is read back and proven: the approved work was actually executed.
        if (executions is not null && next.State == PublicationStates.Published)
            await executions.RecordByDigestAsync(
                d.Request.TenantId,
                d.Request.RelationshipId,
                d.Request.ArtifactDigest,
                "verified:" + (next.ReceiptDigest ?? next.IntentId.ToString("N")),
                ct
            );
        return ReceiptOf(next);
    }

    private async Task<ExecutorReceipt> SlipAsync(
        PublicationIntent intent,
        DispatchContext d,
        CancellationToken ct
    )
    {
        var next = intent with
        {
            State = PublicationStates.Accepted,
            Code = PublicationCodes.RateLimited,
            UpdatedAt = clock.GetUtcNow(),
        };
        await intents.SaveAsync(next, ct);
        if (!d.PreviouslySlipped)
            await notifier.NotifyRateSlippedAsync(
                d.Request.TenantId,
                d.Request.RelationshipId,
                d.Request.ItemId,
                ct
            );
        return ReceiptOf(next);
    }

    private async Task<ExecutorReceipt> NeedsRepairAsync(
        PublicationIntent intent,
        DispatchContext d,
        CancellationToken ct
    )
    {
        await connection.MarkNeedsRepairAsync(d.Request.TenantId, d.Call.ConnectionId, ct);
        await notifier.NotifyNeedsRepairAsync(
            d.Request.TenantId,
            d.Request.RelationshipId,
            d.Request.ItemId,
            ct
        );
        return await BlockAsync(intent, PublicationCodes.CredentialExpired, ct);
    }

    private Task<ExecutorReceipt> ReconcilingAsync(
        PublicationIntent intent,
        CancellationToken ct
    ) => SaveAsync(intent with { State = PublicationStates.Reconciling, Code = null }, ct);

    private Task<ExecutorReceipt> FailAsync(
        PublicationIntent intent,
        string code,
        CancellationToken ct
    ) => SaveAsync(intent with { State = PublicationStates.Failed, Code = code }, ct);

    private Task<ExecutorReceipt> BlockAsync(
        PublicationIntent intent,
        string code,
        CancellationToken ct
    ) =>
        SaveAsync(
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

    private async Task<ExecutorReceipt> SaveAsync(PublicationIntent intent, CancellationToken ct)
    {
        var next = intent with { UpdatedAt = clock.GetUtcNow() };
        await intents.SaveAsync(next, ct);
        return ReceiptOf(next);
    }

    private async Task<bool> SandboxAllowsAsync(ExecutorRequest request, CancellationToken ct)
    {
        // The guard runs before any client call; absent or unreadable means on, so a failure is a refusal.
        try
        {
            return (
                await guard.CheckAsync(
                    SandboxFamilies.GoogleProfile,
                    SandboxTargetKinds.GbpLocation,
                    request.TargetRef,
                    ct
                )
            ).Allowed;
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return false;
        }
    }

    private static ExecutorReceipt Refused(string code) =>
        new(PublicationStates.Blocked, null, null, null, null, code);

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

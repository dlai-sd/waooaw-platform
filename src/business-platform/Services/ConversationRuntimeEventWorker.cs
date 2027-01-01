// Implements: WC-134 R006/R007; tenant-scoped recoverable runtime consumption.
// constitutional_basis: C-001, C-005, C-023, C-059, C-063
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed class ConversationRuntimeEventWorker(
    IDbContextFactory<ConversationStoreDbContext> conversations,
    ConversationRuntimeEventIngestion ingestion,
    IConversationExecutionEventSource source,
    WhatsAppTenantExecutionScope tenantScope,
    IOptions<Wc120ConversationOptions> options,
    TimeProvider clock,
    ILogger<ConversationRuntimeEventWorker> logger,
    ConversationRuntimeWorkScope? runtimeScope = null,
    TrialPass.IProfessionalReasoningReservations? allowance = null,
    Context.IOwnerStatementRecorder? ownerStatements = null,
    Context.IMessageReferenceWriter? messageReferences = null
)
{
    // H5: the owner's message and the professional's reply of this execution are tied to the goal and workstream the relationship already has for the
    // conversation's skill, where an authoritative record names one. A failure here never stops event ingestion.
    private async Task RecordMessageReferencesAsync(
        ConversationStoreDbContext db,
        ConversationRuntimeSource origin,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var input = await db
                .Messages.AsNoTracking()
                .Where(message =>
                    message.TenantId == origin.Caller.TenantId
                    && message.MessageId == origin.MessageId
                )
                .Select(message => message.SkillId)
                .FirstOrDefaultAsync(cancellationToken);
            var reply = await db
                .Executions.AsNoTracking()
                .Where(row =>
                    row.TenantId == origin.Caller.TenantId && row.ExecutionId == origin.ExecutionId
                )
                .Select(row => row.RuntimeReplyMessageId)
                .FirstOrDefaultAsync(cancellationToken);
            var ids = new List<Guid> { origin.MessageId };
            if (reply is { } replyId)
                ids.Add(replyId);
            await messageReferences!.WriteAsync(
                db,
                origin.Caller.TenantId,
                origin.Caller.RelationshipId,
                input ?? "",
                ids,
                cancellationToken
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger.LogWarning(
                "Message references were not recorded: {Type}.",
                error.GetType().Name
            );
        }
    }

    // Founder decision D1: what the owner explicitly said that the reasoner proposed to remember. A failure here never stops event ingestion.
    private async Task RecordOwnerStatementsAsync(
        ConversationStoreDbContext db,
        ConversationRuntimeSource origin,
        System.Text.Json.JsonElement data,
        CancellationToken cancellationToken
    )
    {
        if (
            data.ValueKind != System.Text.Json.JsonValueKind.Object
            || !data.TryGetProperty("ownerPoints", out _)
        )
            return;
        try
        {
            var content = await db
                .Messages.AsNoTracking()
                .Where(message =>
                    message.TenantId == origin.Caller.TenantId
                    && message.MessageId == origin.MessageId
                )
                .Select(message => message.ContentJson)
                .FirstOrDefaultAsync(cancellationToken);
            await ownerStatements!.RecordAsync(
                origin.Caller.TenantId,
                origin.Caller.RelationshipId,
                origin.MessageId,
                Context.ConversationHistoryReader.TextOf(content ?? "[]"),
                data,
                cancellationToken
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger.LogWarning("Owner statements were not recorded: {Type}.", error.GetType().Name);
        }
    }

    // WC-221 C-04: consecutive "the runtime does not know this execution" answers after which the execution is closed.
    internal const int MaximumUnknownExecutionAnswers = 5;
    internal const string ExecutionUnknownSignal = "RUNTIME_EXECUTION_UNKNOWN";

    // Process-local count: a restart only restarts the count, so closing stays bounded.
    private static readonly System.Collections.Concurrent.ConcurrentDictionary<
        Guid,
        int
    > UnknownAnswers = new();

    public async Task<bool> ProcessOneAsync(CancellationToken cancellationToken)
    {
        if (!options.Value.Enabled || !options.Value.RuntimeEventIngestionEnabled)
            return false;
        var work = runtimeScope?.Current;
        var tenantId =
            work?.TenantId
            ?? tenantScope.CurrentTenantId
            ?? throw new InvalidOperationException(
                "Runtime recovery requires current tenant authority."
            );
        RequireAuthority();
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var now = clock.GetUtcNow();
        var execution = await (
            from row in StartedCandidates(db)
            join input in db.Messages on row.MessageId equals input.MessageId
            where
                row.TenantId == tenantId
                && input.TenantId == tenantId
                && input.Environment == options.Value.Environment
                && !row.RuntimeTerminal
                && (work == null || row.ExecutionId == work.ExecutionId)
                && row.ProcessingState != "STOPPED"
                && row.ProcessingState != "CANCELLED"
                && (row.RuntimeNextAttemptAt == null || row.RuntimeNextAttemptAt <= now)
            orderby row.RuntimeNextAttemptAt, row.CreatedAt, row.ExecutionId
            select row
        ).FirstOrDefaultAsync(cancellationToken);
        if (execution is null)
            return false;
        execution.RuntimeNextAttemptAt = now.AddSeconds(45);
        await db.SaveChangesAsync(cancellationToken);
        var unknown = false;
        try
        {
            var origin = await ingestion.GetSourceAsync(
                tenantId,
                execution.ExecutionId,
                cancellationToken
            );
            await foreach (
                var value in source.ReadEventsAsync(
                    origin.ConversationId,
                    origin.MessageId,
                    origin.Caller,
                    origin.IdempotencyKey,
                    origin.AfterSequence,
                    cancellationToken
                )
            )
            {
                RequireAuthority();
                // The allowance closes before the runtime terminal state is written: a close that cannot reach billing leaves the execution
                // non-terminal, so the worker repeats it from the original reservation (idempotent by reservation identity).
                if (
                    allowance is not null
                    && value.EventType
                        is "execution.completed"
                            or "execution.failed"
                            or "execution.cancelled"
                            or "execution.stopped"
                )
                {
                    var (spend, malformed) = TrialPass.ReasoningSpend.Read(value.Data);
                    if (malformed)
                    {
                        TrialPass.ReasoningMeteringAnomalies.Record(
                            TrialPass.ReasoningMeteringAnomalies.Malformed
                        );
                        logger.LogWarning(
                            "Reasoning spend could not be read. Code={Code}",
                            TrialPass.ReasoningMeteringAnomalies.Malformed
                        );
                    }
                    await allowance.CloseRetryableAsync(
                        origin.Caller.TenantId,
                        origin.Caller.RelationshipId,
                        origin.IdempotencyKey,
                        origin.Caller.RuntimeExecutionId,
                        spend,
                        cancellationToken
                    );
                }
                await ingestion.ApplyAsync(origin, value, cancellationToken);
                if (ownerStatements is not null && value.EventType == "execution.completed")
                    await RecordOwnerStatementsAsync(db, origin, value.Data, cancellationToken);
                if (messageReferences is not null && value.EventType == "execution.completed")
                    await RecordMessageReferencesAsync(db, origin, cancellationToken);
            }
        }
        catch (ConversationStoppedException)
        {
            await SignalAsync(db, tenantId, "RUNTIME_STOP_FENCED", cancellationToken);
        }
        catch (ConversationCursorExpiredException)
        {
            await SignalAsync(
                db,
                tenantId,
                "RUNTIME_CURSOR_RECONCILIATION_REQUIRED",
                cancellationToken
            );
        }
        catch (ConversationNotAccessibleException)
        {
            await SignalAsync(
                db,
                tenantId,
                "RUNTIME_AUTHORITY_RECONCILIATION_REQUIRED",
                cancellationToken
            );
        }
        catch (ConversationExecutionUnavailableException failure)
            when (failure.Reason == ConversationRefusalReason.ExecutionUnknown)
        {
            unknown = true;
            await CountUnknownAnswerAsync(db, tenantId, execution, cancellationToken);
        }
        catch (Exception failure)
            when (failure
                    is ConversationExecutionUnavailableException
                        or ConversationStateConflictException
                        or ConversationIdempotencyConflictException
                        or TrialPass.ReasoningCloseIncompleteException
                        or System.Text.Json.JsonException
            )
        {
            logger.LogWarning(
                "Runtime ingestion deferred. FailureType={FailureType}",
                failure.GetType().Name
            );
            await SignalAsync(
                db,
                tenantId,
                "RUNTIME_EVENT_RECONCILIATION_REQUIRED",
                cancellationToken
            );
        }
        if (!unknown)
            UnknownAnswers.TryRemove(execution.ExecutionId, out _);
        return true;

        void RequireAuthority()
        {
            if (work is null)
                tenantScope.RequireUnchangedAuthority();
            else if (runtimeScope?.Current != work)
                throw new ConversationNotAccessibleException();
        }
    }

    internal static IQueryable<ConversationExecution> StartedCandidates(
        ConversationStoreDbContext db
    ) =>
        db.Executions.Where(row =>
            !db.PendingStarts.Any(pending =>
                pending.TenantId == row.TenantId && pending.ExecutionId == row.ExecutionId
            )
        );

    private async Task CountUnknownAnswerAsync(
        ConversationStoreDbContext db,
        Guid tenantId,
        ConversationExecution execution,
        CancellationToken cancellationToken
    )
    {
        var answers = UnknownAnswers.AddOrUpdate(execution.ExecutionId, 1, (_, count) => count + 1);
        if (answers < MaximumUnknownExecutionAnswers)
        {
            logger.LogWarning(
                "Runtime does not know this execution. Answers={Answers} Maximum={Maximum}",
                answers,
                MaximumUnknownExecutionAnswers
            );
            await SignalAsync(
                db,
                tenantId,
                "RUNTIME_EVENT_RECONCILIATION_REQUIRED",
                cancellationToken
            );
            return;
        }

        UnknownAnswers.TryRemove(execution.ExecutionId, out _);
        var now = clock.GetUtcNow();
        var input = await db.Messages.SingleOrDefaultAsync(
            row => row.TenantId == tenantId && row.MessageId == execution.MessageId,
            cancellationToken
        );
        // The stored completion reasons are a closed set; PARTIAL_FAILURE is the one a FAILED execution carries.
        execution.RuntimeTerminal = true;
        execution.ProcessingState = "FAILED";
        execution.Partial = false;
        execution.CompletionReason = "PARTIAL_FAILURE";
        execution.UpdatedAt = now;
        if (input is not null)
        {
            input.ProcessingState = "FAILED";
            input.Partial = false;
            input.CompletionReason = "PARTIAL_FAILURE";
            input.CompletedAt = now;
        }
        await db.SaveChangesAsync(cancellationToken);
        await SignalAsync(db, tenantId, ExecutionUnknownSignal, cancellationToken);
    }

    private async Task SignalAsync(
        ConversationStoreDbContext db,
        Guid tenantId,
        string code,
        CancellationToken cancellationToken
    )
    {
        logger.LogWarning("Runtime recovery requires attention. Code={Code}", code);
        if (
            await db.OperationalSignals.AnyAsync(
                signal =>
                    signal.Environment == options.Value.Environment
                    && signal.Category == "RUNTIME"
                    && signal.Code == code
                    && signal.State == "OPEN",
                cancellationToken
            )
        )
            return;
        db.OperationalSignals.Add(
            new()
            {
                Environment = options.Value.Environment,
                Category = "RUNTIME",
                Code = code,
                OccurredAt = clock.GetUtcNow(),
            }
        );
        await db.SaveChangesAsync(cancellationToken);
    }
}

public sealed class ConversationRuntimeEventHostedService(
    IServiceScopeFactory scopes,
    ConversationRuntimeWorkScope tenantScope,
    TimeProvider clock,
    ILogger<ConversationRuntimeEventHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(1), clock);
        while (await timer.WaitForNextTickAsync(stoppingToken))
        {
            try
            {
                await using var scope = scopes.CreateAsyncScope();
                var work = await scope
                    .ServiceProvider.GetRequiredService<ConversationRuntimeWorkDirectory>()
                    .ClaimAsync(stoppingToken);
                if (work is null)
                    continue;
                using var tenant = tenantScope.Begin(work);
                await scope
                    .ServiceProvider.GetRequiredService<ConversationRuntimeEventWorker>()
                    .ProcessOneAsync(stoppingToken);
            }
            catch (WhatsAppCapabilityUnavailableException failure)
            {
                logger.LogWarning(
                    "Runtime worker authority fenced: {ReasonCode}",
                    failure.ReasonCode
                );
            }
            catch (Exception failure)
                when (failure
                        is ConversationStateConflictException
                            or ConversationNotAccessibleException
                            or ConversationExecutionUnavailableException
                )
            {
                logger.LogWarning(
                    "Runtime work recovery deferred. FailureType={FailureType}",
                    failure.GetType().Name
                );
            }
            catch (Exception failure) when (failure is DbUpdateException or Npgsql.NpgsqlException)
            {
                logger.LogError(
                    "Runtime worker database unavailable; committed cursor retained. FailureType={FailureType}",
                    failure.GetType().Name
                );
            }
        }
    }
}

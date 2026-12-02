// Implements: work-contracts/WC-191-professional-reply-evidence-recorded-by-the-constitutional-engine.md WC191-R001 to R005
// constitutional_basis: C-005, C-023, C-026, C-059, C-063
using System.Security.Cryptography;
using System.Text;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed record ReplyEvidenceWork(
    Guid MessageId,
    Guid TenantId,
    Guid RelationshipId,
    int Attempts
);

public enum ReplyEvidenceOutcome
{
    Recorded,
    AlreadyRecorded,
    NotRecordable,
}

/// <summary>Takes one entry at a time from the owner-only work list kept by the database.</summary>
public sealed class ConversationReplyEvidenceDirectory(
    IDbContextFactory<ConversationStoreDbContext> conversations,
    IOptions<Wc120ConversationOptions> options
)
{
    public async Task<ReplyEvidenceWork?> ClaimAsync(CancellationToken cancellationToken)
    {
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var claimed = await db
            .Database.SqlQuery<WorkRow>(
                $"""
                SELECT message_id AS "MessageId", tenant_id AS "TenantId",
                       relationship_id AS "RelationshipId", attempts AS "Attempts"
                FROM business.claim_conversation_reply_evidence_work({options.Value.Environment})
                """
            )
            .ToListAsync(cancellationToken);
        return claimed.Count switch
        {
            0 => null,
            1 => new ReplyEvidenceWork(
                claimed[0].MessageId,
                claimed[0].TenantId,
                claimed[0].RelationshipId,
                claimed[0].Attempts
            ),
            _ => throw new InvalidOperationException(
                "Reply evidence claim returned more than one entry."
            ),
        };
    }

    private sealed class WorkRow
    {
        public Guid MessageId { get; init; }
        public Guid TenantId { get; init; }
        public Guid RelationshipId { get; init; }
        public int Attempts { get; init; }
    }
}

/// <summary>
/// Asks the Constitutional Engine to record one finished professional reply, then marks the message recorded.
/// Runs inside the tenant of the work entry and never inside the customer's request.
/// </summary>
public sealed class ConversationReplyEvidenceService(
    IDbContextFactory<ConversationStoreDbContext> conversations,
    IDbContextFactory<EmploymentRelationshipDbContext> relationships,
    IReplyEvidenceGateway gateway,
    WorkflowTenantScope tenantScope,
    ILogger<ConversationReplyEvidenceService> logger
)
{
    public const string ActionType = "PROFESSIONAL_REPLY";

    public async Task<ReplyEvidenceOutcome> RecordAsync(
        ReplyEvidenceWork work,
        CancellationToken cancellationToken
    )
    {
        using var tenant = tenantScope.Begin(work.TenantId);
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var reply = await db.Messages.SingleOrDefaultAsync(
            row =>
                row.TenantId == work.TenantId
                && row.MessageId == work.MessageId
                && row.RelationshipId == work.RelationshipId,
            cancellationToken
        );
        if (reply is null || reply.Actor != "PROFESSIONAL")
            return ReplyEvidenceOutcome.NotRecordable;
        if (reply.EvidenceState == "RECORDED")
            return ReplyEvidenceOutcome.AlreadyRecorded;
        if (
            reply.ProcessingState is not ("COMPLETED" or "FAILED")
            || reply.EvidenceState != "PENDING"
        )
            return ReplyEvidenceOutcome.NotRecordable;

        await using var relationshipDb = await relationships.CreateDbContextAsync(
            cancellationToken
        );
        var professionalType = await relationshipDb
            .EmploymentRelationships.AsNoTracking()
            .Where(row =>
                row.TenantId == work.TenantId && row.RelationshipId == work.RelationshipId
            )
            .Select(row => row.ProfessionalType)
            .SingleOrDefaultAsync(cancellationToken);
        if (string.IsNullOrWhiteSpace(professionalType))
            return ReplyEvidenceOutcome.NotRecordable;

        // The reply text stays in the conversation; the ledger holds only a fingerprint of it.
        var evidenceId = await gateway.RecordExecutedAsync(
            work.TenantId,
            work.RelationshipId,
            professionalType,
            ActionType,
            reply.MessageId,
            new
            {
                message_id = reply.MessageId,
                conversation_id = reply.ConversationId,
                processing_state = reply.ProcessingState,
                completion_reason = reply.CompletionReason,
                partial = reply.Partial,
                content_sha256 = Convert.ToHexString(
                    SHA256.HashData(Encoding.UTF8.GetBytes(reply.ContentJson))
                ),
                completed_at = reply.CompletedAt,
            },
            cancellationToken
        );
        reply.EvidenceState = "RECORDED";
        reply.EvidenceRecordId = evidenceId;
        await db.SaveChangesAsync(cancellationToken);
        logger.LogInformation(
            "Professional reply evidence recorded. MessageId={MessageId} EvidenceRecordId={EvidenceRecordId} Attempts={Attempts}",
            reply.MessageId,
            evidenceId,
            work.Attempts
        );
        return ReplyEvidenceOutcome.Recorded;
    }
}

public sealed class ConversationReplyEvidenceHostedService(
    IServiceScopeFactory scopes,
    IOptions<Wc120ConversationOptions> options,
    TimeProvider clock,
    ILogger<ConversationReplyEvidenceHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(5), clock);
        while (await timer.WaitForNextTickAsync(stoppingToken))
        {
            if (!options.Value.Enabled || !options.Value.RuntimeEventIngestionEnabled)
                continue;
            try
            {
                while (await ProcessOneAsync(stoppingToken)) { }
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                return;
            }
            catch (Exception failure) when (failure is DbUpdateException or Npgsql.NpgsqlException)
            {
                logger.LogError(
                    "Reply evidence worker database unavailable. FailureType={FailureType}",
                    failure.GetType().Name
                );
            }
        }
    }

    public async Task<bool> ProcessOneAsync(CancellationToken cancellationToken)
    {
        await using var scope = scopes.CreateAsyncScope();
        var work = await scope
            .ServiceProvider.GetRequiredService<ConversationReplyEvidenceDirectory>()
            .ClaimAsync(cancellationToken);
        if (work is null)
            return false;
        try
        {
            await scope
                .ServiceProvider.GetRequiredService<ConversationReplyEvidenceService>()
                .RecordAsync(work, cancellationToken);
        }
        catch (Exception failure) when (!cancellationToken.IsCancellationRequested)
        {
            // The claim already moved the next attempt out; the reply and its label are unchanged.
            logger.LogWarning(
                "Professional reply evidence not recorded; will retry. MessageId={MessageId} Attempts={Attempts} FailureType={FailureType}",
                work.MessageId,
                work.Attempts,
                failure.GetType().Name
            );
        }
        return true;
    }
}

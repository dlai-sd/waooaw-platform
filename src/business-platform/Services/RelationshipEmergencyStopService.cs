// Implements: work-contracts/WC-060-goal005-ae01-continuity-evidence-stop.md § WC060-07
// constitutional_basis: C-001, C-005, C-023, C-024, C-059

using Grpc.Core;
using Grpc.Net.Client;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.ConstitutionalEngine.Grpc;

namespace Waooaw.BusinessPlatform.Services;

public sealed record RelationshipEmergencyStopDispatch(Guid EvidenceId, DateTimeOffset ConfirmedAt);

/// <summary>Undispatched outbox rows suppressed by a stop, and the rows already handed to the provider (dispatching, uncertain) which a stop cannot recall.</summary>
public sealed record EmergencyStopOutboxReport(
    int SuppressedUndispatched,
    int AlreadyDispatching,
    int UncertainAtProvider
);

public sealed class EmergencyStopReconciliationPendingException(Exception innerException)
    : Exception("Emergency Stop is latched locally; reconciliation is pending.", innerException);

public interface IRelationshipEmergencyStopGateway
{
    Task<RelationshipEmergencyStopDispatch> StopAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        IReadOnlyCollection<Guid> executionIds,
        CancellationToken cancellationToken
    );
}

public sealed class GrpcRelationshipEmergencyStopGateway(IConfiguration configuration)
    : IRelationshipEmergencyStopGateway
{
    public async Task<RelationshipEmergencyStopDispatch> StopAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        IReadOnlyCollection<Guid> executionIds,
        CancellationToken cancellationToken
    )
    {
        var endpoint =
            configuration["ConstitutionalEngine:GrpcUrl"]
            ?? throw new InvalidOperationException(
                "ConstitutionalEngine:GrpcUrl is not configured."
            );
        using var channel = GrpcChannel.ForAddress(endpoint);
        var client = new ConstitutionalService.ConstitutionalServiceClient(channel);
        var request = new EmergencyStopRequest
        {
            ContractId = relationshipId.ToString("D"),
            StoppedBy = participantId.ToString("D"),
        };
        request.ActiveSessionIds.Add(executionIds.Select(value => value.ToString("D")));
        var response = await client.TriggerEmergencyStopAsync(
            request,
            new Metadata { { "x-tenant-id", tenantId.ToString("D") } },
            deadline: DateTime.UtcNow.AddMilliseconds(200),
            cancellationToken: cancellationToken
        );
        var evidenceId = ParseEvidenceRecordId(response.EmergencyStopRecordId);
        if (response.PendingSessions.Count > 0)
            throw new RpcException(
                new Status(
                    StatusCode.Unavailable,
                    "Emergency Stop is recorded; runtime propagation remains pending."
                )
            );
        if (response.RecordedAt is null)
            throw new InvalidOperationException(
                "Constitutional Engine returned no Stop evidence timestamp."
            );
        return new RelationshipEmergencyStopDispatch(
            evidenceId,
            response.RecordedAt.ToDateTimeOffset()
        );
    }

    internal static Guid ParseEvidenceRecordId(string recordId)
    {
        const string prefix = "EMERGENCY_STOP:";
        if (
            !recordId.StartsWith(prefix, StringComparison.Ordinal)
            || !Guid.TryParseExact(recordId.AsSpan(prefix.Length), "D", out var evidenceId)
            || evidenceId == Guid.Empty
        )
            throw new InvalidOperationException(
                "Constitutional Engine returned an invalid Stop evidence identifier."
            );
        return evidenceId;
    }
}

public sealed class RelationshipEmergencyStopService(
    IDbContextFactory<ConversationStoreDbContext> conversationFactory,
    EmploymentRelationshipService relationships,
    IRelationshipEmergencyStopGateway gateway,
    IOptions<Wc120ConversationOptions> conversationOptions,
    ILogger<RelationshipEmergencyStopService> logger
)
{
    public RelationshipEmergencyStopService(
        IDbContextFactory<ConversationStoreDbContext> conversationFactory,
        EmploymentRelationshipService relationships,
        IRelationshipEmergencyStopGateway gateway
    )
        : this(
            conversationFactory,
            relationships,
            gateway,
            Options.Create(new Wc120ConversationOptions { Environment = "legacy" }),
            NullLogger<RelationshipEmergencyStopService>.Instance
        ) { }

    public async Task<EmploymentRelationship?> StopAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        RelationshipParticipantRole participantRole,
        Guid correlationId,
        CancellationToken cancellationToken
    )
    {
        var existing = await relationships.GetAsync(tenantId, relationshipId, cancellationToken);
        if (existing is null || existing.State == EmploymentRelationshipState.StoppedEmergency)
            return existing;
        await using var conversations = await conversationFactory.CreateDbContextAsync(
            cancellationToken
        );
        var latch = await conversations.EmergencyStopLatches.SingleOrDefaultAsync(
            value =>
                value.Environment == conversationOptions.Value.Environment
                && value.TenantId == tenantId
                && value.RelationshipId == relationshipId,
            cancellationToken
        );
        if (latch is null)
        {
            latch = new RelationshipEmergencyStopLatch
            {
                Environment = conversationOptions.Value.Environment,
                TenantId = tenantId,
                RelationshipId = relationshipId,
                StoppedByParticipantId = participantId,
                CorrelationId = correlationId,
                LatchedAt = DateTimeOffset.UtcNow,
            };
            conversations.EmergencyStopLatches.Add(latch);
            try
            {
                await conversations.SaveChangesAsync(cancellationToken);
            }
            catch (DbUpdateException exception)
                when (exception.InnerException
                        is Npgsql.PostgresException
                        {
                            SqlState: Npgsql.PostgresErrorCodes.UniqueViolation,
                            ConstraintName: "relationship_emergency_stop_latch_unique",
                        }
                )
            {
                conversations.ChangeTracker.Clear();
                latch = await conversations.EmergencyStopLatches.SingleAsync(
                    value =>
                        value.Environment == conversationOptions.Value.Environment
                        && value.TenantId == tenantId
                        && value.RelationshipId == relationshipId,
                    cancellationToken
                );
            }
        }
        var rearmed = false;
        if (latch.State == "EVIDENCE_CONFIRMED" && conversations.Database.IsRelational())
        {
            rearmed = await RearmLatchAfterReleaseAsync(conversations, latch, cancellationToken);
            if (rearmed)
                await conversations.Entry(latch).ReloadAsync(cancellationToken);
        }
        if (!rearmed && latch.StoppedByParticipantId != participantId)
            throw new ConstitutionalActionDeniedException(
                "Emergency Stop reconciliation requires the original participant."
            );
        await ApplyStopToOutboxAsync(conversations, tenantId, relationshipId, cancellationToken);
        if (latch.State == "EVIDENCE_CONFIRMED")
        {
            if (
                latch.EvidenceId is null
                || latch.EvidenceId == Guid.Empty
                || latch.EvidenceConfirmedAt is null
            )
                throw new ConstitutionalActionDeniedException(
                    "Emergency Stop evidence cannot be replayed for this participant."
                );
            return await relationships.CommitEmergencyStopAsync(
                tenantId,
                relationshipId,
                participantId,
                participantRole,
                latch.CorrelationId,
                latch.EvidenceId.Value,
                cancellationToken
            );
        }

        var terminalStates = new[] { "COMPLETED", "CANCELLED", "STOPPED" };
        var executions = await conversations
            .Executions.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && !terminalStates.Contains(value.ProcessingState)
            )
            .ToListAsync(cancellationToken);
        var localExecutionIds = executions.Select(value => value.ExecutionId).ToArray();
        var origins = await conversations
            .IdempotencyOutcomes.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == relationshipId
                && value.OperationFamily == "SEND"
                && value.ExecutionId != null
                && localExecutionIds.Contains(value.ExecutionId.Value)
            )
            .ToListAsync(cancellationToken);
        var executionIds = new HashSet<Guid>();
        foreach (var execution in executions)
        {
            var executionOrigins = origins
                .Where(value =>
                    value.ExecutionId == execution.ExecutionId
                    && value.MessageId == execution.MessageId
                )
                .ToList();
            if (executionOrigins.Count == 0)
                executionIds.Add(execution.ExecutionId);
            foreach (var origin in executionOrigins)
            {
                executionIds.Add(
                    ConversationExecutionIdentity.Create(
                        tenantId,
                        relationshipId,
                        origin.ActorParticipantId,
                        execution.ConversationId,
                        origin.IdempotencyKey
                    )
                );
            }
        }
        RelationshipEmergencyStopDispatch dispatch;
        try
        {
            dispatch = await gateway.StopAsync(
                tenantId,
                relationshipId,
                participantId,
                executionIds,
                cancellationToken
            );
        }
        catch (RpcException exception)
        {
            logger.LogWarning(
                "Emergency Stop latched locally; constitutional evidence reconciliation remains pending. Status: {StatusCode}",
                exception.StatusCode
            );
            await RecordPendingEvidenceSignalAsync(conversations, exception, cancellationToken);
            throw new EmergencyStopReconciliationPendingException(exception);
        }
        catch (TimeoutException exception)
        {
            logger.LogWarning(
                "Emergency Stop latched locally; constitutional evidence reconciliation timed out."
            );
            await RecordPendingEvidenceSignalAsync(conversations, exception, cancellationToken);
            throw new EmergencyStopReconciliationPendingException(exception);
        }
        if (dispatch.EvidenceId == Guid.Empty || dispatch.ConfirmedAt == default)
            throw new InvalidOperationException("Emergency Stop returned invalid evidence.");
        if (conversations.Database.IsRelational())
        {
            await conversations
                .EmergencyStopLatches.Where(value =>
                    value.LatchId == latch.LatchId
                    && value.Environment == latch.Environment
                    && value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.StoppedByParticipantId == participantId
                    && value.State == "LATCHED"
                )
                .ExecuteUpdateAsync(
                    updates =>
                        updates
                            .SetProperty(value => value.State, "EVIDENCE_CONFIRMED")
                            .SetProperty(value => value.EvidenceId, dispatch.EvidenceId)
                            .SetProperty(value => value.EvidenceConfirmedAt, dispatch.ConfirmedAt),
                    cancellationToken
                );
            await conversations.Entry(latch).ReloadAsync(cancellationToken);
            if (
                conversations.Entry(latch).State == EntityState.Detached
                || latch.State != "EVIDENCE_CONFIRMED"
                || latch.StoppedByParticipantId != participantId
                || latch.EvidenceId is null
                || latch.EvidenceId == Guid.Empty
                || latch.EvidenceConfirmedAt is null
            )
                throw new InvalidOperationException(
                    "Emergency Stop evidence reconciliation failed."
                );
        }
        else
        {
            latch.State = "EVIDENCE_CONFIRMED";
            latch.EvidenceId = dispatch.EvidenceId;
            latch.EvidenceConfirmedAt = dispatch.ConfirmedAt;
            await conversations.SaveChangesAsync(cancellationToken);
        }
        return await relationships.CommitEmergencyStopAsync(
            tenantId,
            relationshipId,
            participantId,
            participantRole,
            latch.CorrelationId,
            latch.EvidenceId!.Value,
            cancellationToken
        );
    }

    // The latch is insert-only per relationship, so a second emergency after a release re-arms the same row (state, evidence reference and confirmation are
    // the columns the runtime login may update) and appends a new STOPPED effective version before anything else, so the fence is closed first. Returns
    // false when the latest effective state is not RELEASED (an ordinary reconciliation or replay).
    private async Task<bool> RearmLatchAfterReleaseAsync(
        ConversationStoreDbContext conversations,
        RelationshipEmergencyStopLatch latch,
        CancellationToken cancellationToken
    )
    {
        await using var transaction = await conversations.Database.BeginTransactionAsync(
            cancellationToken
        );
        await conversations.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT set_config('app.current_tenant_id', {latch.TenantId.ToString("D")}, true)",
            cancellationToken
        );
        await conversations.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT ai_runtime.lock_employment_dispatch({latch.TenantId}, {latch.RelationshipId.ToString("D")})",
            cancellationToken
        );
        if (
            !await EmploymentEffectiveStopState.IsReleasedAsync(
                conversations.Database,
                latch.TenantId,
                latch.RelationshipId,
                cancellationToken
            )
        )
            return false;
        var updated = await conversations
            .EmergencyStopLatches.Where(value =>
                value.LatchId == latch.LatchId && value.State == "EVIDENCE_CONFIRMED"
            )
            .ExecuteUpdateAsync(
                updates =>
                    updates
                        .SetProperty(value => value.State, "LATCHED")
                        .SetProperty(value => value.EvidenceId, (Guid?)null)
                        .SetProperty(value => value.EvidenceConfirmedAt, (DateTimeOffset?)null),
                cancellationToken
            );
        if (updated != 1)
            return false;
        await EmploymentEffectiveStopState.RecordAsync(
            conversations.Database,
            latch.TenantId,
            latch.RelationshipId,
            EmploymentEffectiveStopState.Stopped,
            $"{latch.LatchId:D}:rearm:{Guid.NewGuid():N}",
            null,
            cancellationToken
        );
        await transaction.CommitAsync(cancellationToken);
        return true;
    }

    /// <summary>
    /// What a stop did to the relationship's WhatsApp outbox, by what it could and could not recall. Suppressed work was never handed to the provider.
    /// Dispatching and uncertain work was (or may have been) handed to the provider: it cannot be recalled, is never resent, and is resolved only from
    /// the provider's own status evidence through the original outbox identity.
    /// </summary>
    public async Task<EmergencyStopOutboxReport> ApplyStopToOutboxAsync(
        ConversationStoreDbContext conversations,
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (!conversations.Database.IsRelational())
            return new EmergencyStopOutboxReport(0, 0, 0);
        try
        {
            await using var transaction = await conversations.Database.BeginTransactionAsync(
                cancellationToken
            );
            await EmploymentEffectiveStopState.LockDispatchAsync(
                conversations.Database,
                tenantId,
                relationshipId,
                cancellationToken
            );
            var environment = conversationOptions.Value.Environment;
            var now = DateTimeOffset.UtcNow;
            // Only rows no worker holds are suppressed here; a leased row is caught by the dispatch decision, which reads the same stop under the same lock.
            var suppressed = await conversations
                .ConversationOutbox.Where(value =>
                    value.Environment == environment
                    && value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.PortalContextId == null
                    && value.State == "PENDING"
                )
                .ExecuteUpdateAsync(
                    updates =>
                        updates
                            .SetProperty(value => value.State, "BLOCKED")
                            .SetProperty(
                                value => value.BlockedReason,
                                WhatsAppOutboxService.StopSuppressedReason
                            )
                            .SetProperty(value => value.UpdatedAt, now),
                    cancellationToken
                );
            var dispatching = await conversations.ConversationOutbox.CountAsync(
                value =>
                    value.Environment == environment
                    && value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.State == "DISPATCHING",
                cancellationToken
            );
            var uncertain = await conversations.ConversationOutbox.CountAsync(
                value =>
                    value.Environment == environment
                    && value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.State == "UNRESOLVED",
                cancellationToken
            );
            await transaction.CommitAsync(cancellationToken);
            logger.LogInformation(
                "Emergency Stop outbox: {Suppressed} undispatched suppressed; {Dispatching} dispatching and {Uncertain} uncertain cannot be recalled and are reconciled from provider evidence only.",
                suppressed,
                dispatching,
                uncertain
            );
            return new EmergencyStopOutboxReport(suppressed, dispatching, uncertain);
        }
        catch (Exception exception) when (exception is DbUpdateException or Npgsql.NpgsqlException)
        {
            // The fence is already closed; the dispatch decision suppresses any row this did not reach.
            logger.LogWarning(exception, "Emergency Stop outbox report could not be produced.");
            return new EmergencyStopOutboxReport(0, 0, 0);
        }
    }

    private async Task RecordPendingEvidenceSignalAsync(
        ConversationStoreDbContext conversations,
        Exception gatewayFailure,
        CancellationToken cancellationToken
    )
    {
        conversations.OperationalSignals.Add(
            PendingEvidenceSignal(conversationOptions.Value.Environment)
        );
        try
        {
            await conversations.SaveChangesAsync(cancellationToken);
        }
        catch (DbUpdateException signalFailure)
        {
            logger.LogError(
                "Emergency Stop reconciliation signal could not be persisted; the local latch remains active."
            );
            throw new EmergencyStopReconciliationPendingException(
                new AggregateException(gatewayFailure, signalFailure)
            );
        }
    }

    private static ConversationOperationalSignal PendingEvidenceSignal(string environment) =>
        new()
        {
            Environment = environment,
            Category = "EMERGENCY_STOP",
            Code = "EVIDENCE_RECONCILIATION_PENDING",
            OccurredAt = DateTimeOffset.UtcNow,
        };
}

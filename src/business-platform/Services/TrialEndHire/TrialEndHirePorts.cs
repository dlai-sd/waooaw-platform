// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.7, §6.8 and architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.6 (WC220-R031 to WC220-R035, WC220-R048, WC220-R055)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>The trial of one relationship as the Business Platform bound it, with the professional it is for.</summary>
public sealed record TrialBinding(
    Guid TenantId,
    Guid RelationshipId,
    Guid CustomerId,
    Guid TrialId,
    string ProfessionalType,
    string? ProfessionalVersion,
    DateTimeOffset? StartsAt,
    DateTimeOffset? ExpiresAt
);

public interface ITrialBindingLookup
{
    Task<TrialBinding?> ByRelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );

    Task<TrialBinding?> ByTrialAsync(
        Guid tenantId,
        Guid trialId,
        CancellationToken cancellationToken
    );
}

/// <summary>Reuses the delivered trial binding and relationship records; nothing is written.</summary>
public sealed class EfTrialBindingLookup(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory
) : ITrialBindingLookup
{
    public Task<TrialBinding?> ByRelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) => FindAsync(tenantId, relationshipId, null, cancellationToken);

    public Task<TrialBinding?> ByTrialAsync(
        Guid tenantId,
        Guid trialId,
        CancellationToken cancellationToken
    ) => FindAsync(tenantId, null, trialId, cancellationToken);

    private async Task<TrialBinding?> FindAsync(
        Guid tenantId,
        Guid? relationshipId,
        Guid? trialId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var row = await (
            from binding in db.RelationshipTrialBindings.AsNoTracking()
            join relationship in db.EmploymentRelationships.AsNoTracking()
                on new { binding.TenantId, binding.RelationshipId } equals new
                {
                    relationship.TenantId,
                    relationship.RelationshipId,
                }
            where
                binding.TenantId == tenantId
                && binding.TrialId != null
                && (relationshipId == null || binding.RelationshipId == relationshipId)
                && (trialId == null || binding.TrialId == trialId)
            select new
            {
                binding.RelationshipId,
                binding.CustomerId,
                TrialId = binding.TrialId!.Value,
                relationship.ProfessionalType,
                relationship.ProfessionalVersion,
                binding.StartsAt,
                binding.ExpiresAt,
            }
        ).FirstOrDefaultAsync(cancellationToken);
        return row is null
            ? null
            : new TrialBinding(
                tenantId,
                row.RelationshipId,
                row.CustomerId,
                row.TrialId,
                row.ProfessionalType,
                row.ProfessionalVersion,
                row.StartsAt,
                row.ExpiresAt
            );
    }
}

public static class TrialHireLinkKinds
{
    public const string Conversion = "TRIAL_CONVERSION";
    public const string Return = "RETURN_WITHIN_RETENTION";
}

public sealed record TrialHireLink(
    Guid TenantId,
    Guid HireRelationshipId,
    Guid TrialId,
    Guid TrialRelationshipId,
    string LinkKind,
    DateTimeOffset LinkedAt,
    DateTimeOffset? CarryCompletedAt = null,
    Guid? AcquisitionIntentId = null
);

/// <summary>The hire relationship that came from a trial. One row per hire relationship and one per trial, written once.</summary>
public interface ITrialHireLinkStore
{
    /// <summary>
    /// False when the hire relationship already had its link (an idempotent replay) or when another hire already holds the trial (the
    /// claim of a trial is unique); the caller reads the hire's own link to tell the two apart.
    /// </summary>
    Task<bool> AddAsync(TrialHireLink link, CancellationToken cancellationToken);

    /// <summary>Records that the carry-over of this hire finished. False when it was already recorded.</summary>
    Task<bool> MarkCarryCompletedAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        DateTimeOffset at,
        CancellationToken cancellationToken
    );

    /// <summary>Links whose carry-over has not finished, oldest first, so a retry can heal them.</summary>
    Task<IReadOnlyList<TrialHireLink>> PendingCarryAsync(
        int limit,
        CancellationToken cancellationToken
    );

    Task<TrialHireLink?> ByHireAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    );

    Task<TrialHireLink?> ByTrialAsync(
        Guid tenantId,
        Guid trialId,
        CancellationToken cancellationToken
    );

    /// <summary>Every link made in the window, for the Founder board.</summary>
    Task<IReadOnlyList<TrialHireLink>> ListAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    );
}

public static class CarryOverKinds
{
    public const string Fact = "FACT";
    public const string Preview = "PREVIEW";
    public const string Lesson = "LESSON";
}

/// <summary>What was carried from the trial relationship into the hire relationship, one row per item, so a retry copies nothing twice.</summary>
public interface ICarryOverStore
{
    /// <summary>False when this item was already carried.</summary>
    Task<bool> RecordAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        Guid hireRelationshipId,
        string itemKind,
        string sourceRef,
        DateTimeOffset at,
        CancellationToken cancellationToken
    );

    Task<IReadOnlyList<(string Kind, string SourceRef)>> ListAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    );
}

public static class TrialRetentionStates
{
    public const string Retained = "RETAINED";
    public const string Hired = "HIRED";
    public const string Purged = "PURGED";
}

public sealed record TrialRetentionMark(
    Guid TenantId,
    Guid TrialRelationshipId,
    Guid TrialId,
    DateTimeOffset EndsAt,
    DateTimeOffset RetainUntil,
    string State,
    DateTimeOffset? PurgedAt
);

public interface ITrialRetentionStore
{
    /// <summary>False when the trial already had its mark (a trial ends once).</summary>
    Task<bool> MarkAsync(TrialRetentionMark mark, CancellationToken cancellationToken);

    Task<TrialRetentionMark?> GetAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        CancellationToken cancellationToken
    );

    Task<TrialRetentionMark?> GetByTrialAsync(
        Guid tenantId,
        Guid trialId,
        CancellationToken cancellationToken
    );

    Task SetStateAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        string state,
        DateTimeOffset at,
        CancellationToken cancellationToken
    );

    /// <summary>Marks still RETAINED whose retention has ended, oldest first.</summary>
    Task<IReadOnlyList<TrialRetentionMark>> DueAsync(
        DateTimeOffset now,
        int limit,
        CancellationToken cancellationToken
    );
}

public static class TrialQueueReasons
{
    public const string CeilingReached = "CEILING_REACHED";
    public const string Paused = "PAUSED";
    public const string CeilingUnreadable = "CEILING_UNREADABLE";
}

public static class TrialQueueStatuses
{
    public const string Queued = "QUEUED";
    public const string Ready = "READY";
    public const string Admitted = "ADMITTED";
    public const string Ended = "ENDED";
}

public sealed record TrialQueueEntry(
    Guid QueueId,
    Guid TenantId,
    Guid IntentId,
    string ProfessionalType,
    string Reason,
    string Status,
    DateTimeOffset QueuedAt,
    DateTimeOffset ExpiresAt
);

/// <summary>A trial start held back by the ceiling or the pause, in order. It holds no business content.</summary>
public interface ITrialQueueStore
{
    Task<TrialQueueEntry?> GetByIntentAsync(Guid intentId, CancellationToken cancellationToken);

    /// <summary>Adds the entry, or returns the one already queued for the same intent.</summary>
    Task<TrialQueueEntry> EnqueueAsync(TrialQueueEntry entry, CancellationToken cancellationToken);

    /// <summary>1 for the oldest entry that is still QUEUED.</summary>
    Task<int> PositionAsync(Guid intentId, CancellationToken cancellationToken);

    Task<int> CountWaitingAsync(CancellationToken cancellationToken);

    /// <summary>Entries released from the queue whose owner has not begun yet; each holds one first slice of today's room.</summary>
    Task<int> CountReadyAsync(CancellationToken cancellationToken);

    Task<IReadOnlyList<TrialQueueEntry>> OldestQueuedAsync(
        int limit,
        CancellationToken cancellationToken
    );

    /// <summary>QUEUED entries whose waiting limit has passed.</summary>
    Task<IReadOnlyList<TrialQueueEntry>> ExpiredAsync(
        DateTimeOffset now,
        int limit,
        CancellationToken cancellationToken
    );

    Task MarkAsync(
        Guid queueId,
        string status,
        DateTimeOffset at,
        CancellationToken cancellationToken
    );
}

public sealed record FunnelCount(string EventName, string Step, string? PathTag, long Count);

public interface ITrialFunnelStore
{
    Task AppendAsync(
        string eventName,
        string step,
        string? domainTag,
        string? pathTag,
        DateTimeOffset at,
        CancellationToken cancellationToken
    );

    Task<IReadOnlyList<FunnelCount>> CountAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    );
}

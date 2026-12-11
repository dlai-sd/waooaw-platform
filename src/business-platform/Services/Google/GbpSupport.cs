// Implements: architecture/reference/components/dma-executors-pack.md §3.4 facts 5, 9, §3.5, §3.6, §3.7, §3.8 (WC217-R034, WC217-R037, WC217-R041, WC217-R042)
// Constitutional basis: C-023, C-041, C-059, C-063

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// What the owner has recorded for one request: approval of the exact text or value (act 1), confirmation of this location and time
/// (act 2) and the per-action-type opt-in. There is no standing rule: every item needs both acts, and the opt-in is a permission gate
/// re-read at dispatch (WC217-R037).
/// </summary>
public sealed record GbpOwnerActs(
    bool ApprovalRecorded,
    bool ScopeConfirmed,
    IReadOnlySet<string> OptedInOperations
)
{
    public static GbpOwnerActs None { get; } = new(false, false, new HashSet<string>());
}

public interface IGbpOwnerActs
{
    Task<GbpOwnerActs> ReadAsync(ExecutorRequest request, CancellationToken ct);
}

/// <summary>Fail-closed default: no act and no opt-in is known until the evidence-backed reader is registered.</summary>
public sealed class DenyAllGbpOwnerActs : IGbpOwnerActs
{
    public Task<GbpOwnerActs> ReadAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(GbpOwnerActs.None);
}

/// <summary>
/// Both values the owner is shown when a field changed under an approved edit. <c>LiveValueForDisplay</c> is Google-derived: it goes to
/// the owner's screen and is never stored.
/// </summary>
public sealed record GbpBeforeValueNotice(
    Guid TenantId,
    Guid ItemId,
    string ApprovedBeforeDigest,
    string LiveDigest,
    string LiveValueForDisplay,
    Guid? RelationshipId = null
);

/// <summary>
/// The plain notices of the Google executor. Each is sent once per cause; none carries a key. The overloads that take the relationship are
/// the ones the executor calls: a notifier that needs it (the owner alert) overrides them, and one that does not keeps the original members.
/// </summary>
public interface IGbpOwnerNotifier
{
    Task NotifyRateSlippedAsync(Guid tenantId, Guid itemId, CancellationToken ct);

    Task NotifyBeforeValueChangedAsync(GbpBeforeValueNotice notice, CancellationToken ct);

    Task NotifyReviewAlreadyRepliedAsync(Guid tenantId, Guid itemId, CancellationToken ct);

    Task NotifyNeedsRepairAsync(Guid tenantId, Guid itemId, CancellationToken ct);

    Task NotifyRateSlippedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        CancellationToken ct
    ) => NotifyRateSlippedAsync(tenantId, itemId, ct);

    Task NotifyReviewAlreadyRepliedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        CancellationToken ct
    ) => NotifyReviewAlreadyRepliedAsync(tenantId, itemId, ct);

    Task NotifyNeedsRepairAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        CancellationToken ct
    ) => NotifyNeedsRepairAsync(tenantId, itemId, ct);
}

/// <summary>Default notifier: it records the cause with ids only until the owner-notice route is wired.</summary>
public sealed class LoggingGbpOwnerNotifier(ILogger<LoggingGbpOwnerNotifier> logger)
    : IGbpOwnerNotifier
{
    public Task NotifyRateSlippedAsync(Guid tenantId, Guid itemId, CancellationToken ct) =>
        Log("rate_slipped", tenantId, itemId);

    public Task NotifyBeforeValueChangedAsync(GbpBeforeValueNotice notice, CancellationToken ct) =>
        Log("before_value_changed", notice.TenantId, notice.ItemId);

    public Task NotifyReviewAlreadyRepliedAsync(Guid tenantId, Guid itemId, CancellationToken ct) =>
        Log("review_already_replied", tenantId, itemId);

    public Task NotifyNeedsRepairAsync(Guid tenantId, Guid itemId, CancellationToken ct) =>
        Log("needs_repair", tenantId, itemId);

    private Task Log(string cause, Guid tenantId, Guid itemId)
    {
        logger.LogInformation(
            "gbp_owner_notice cause={Cause} tenant={TenantId} item={ItemId}",
            cause,
            tenantId,
            itemId
        );
        return Task.CompletedTask;
    }
}

public interface IGbpDelay
{
    Task WaitAsync(TimeSpan delay, CancellationToken ct);
}

public sealed class TimeProviderGbpDelay(TimeProvider clock) : IGbpDelay
{
    public Task WaitAsync(TimeSpan delay, CancellationToken ct) => Task.Delay(delay, clock, ct);
}

/// <summary>
/// Paces writes under the provider's edit limit (10 a minute per profile, fact 5): the pace is always below it. A denied write has not
/// reached Google, so it spends nothing.
/// </summary>
public sealed class GbpWritePacer(TimeProvider clock, GoogleOptions options)
{
    private static readonly TimeSpan Window = TimeSpan.FromMinutes(1);
    private readonly object _gate = new();
    private readonly Dictionary<string, Queue<DateTimeOffset>> _writes = new(
        StringComparer.Ordinal
    );

    public bool TryAcquire(string locationRef)
    {
        var now = clock.GetUtcNow();
        lock (_gate)
        {
            if (!_writes.TryGetValue(locationRef, out var times))
                _writes[locationRef] = times = new Queue<DateTimeOffset>();
            while (times.Count > 0 && now - times.Peek() >= Window)
                times.Dequeue();
            if (times.Count >= options.EditsPerMinute)
                return false;
            times.Enqueue(now);
            return true;
        }
    }
}

/// <summary>A stored trace of Google-derived data: a digest and a kind, never the content. It carries the tag and a 30-day purge.</summary>
public sealed record GoogleDerivedRecord(
    Guid Id,
    Guid TenantId,
    string Kind,
    string Digest,
    string Tag,
    DateTimeOffset StoredAt,
    DateTimeOffset PurgeAfter
);

public interface IGoogleDerivedStore
{
    Task AddAsync(
        Guid tenantId,
        string kind,
        string digest,
        DateTimeOffset now,
        CancellationToken ct
    );

    /// <summary>Removes every record past its purge time and returns how many went.</summary>
    Task<int> PurgeExpiredAsync(DateTimeOffset now, CancellationToken ct);

    Task<IReadOnlyList<GoogleDerivedRecord>> ListAsync(CancellationToken ct);
}

public sealed class InMemoryGoogleDerivedStore : IGoogleDerivedStore
{
    private readonly object _gate = new();
    private readonly List<GoogleDerivedRecord> _records = [];

    public Task AddAsync(
        Guid tenantId,
        string kind,
        string digest,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        lock (_gate)
            _records.Add(
                new GoogleDerivedRecord(
                    Guid.NewGuid(),
                    tenantId,
                    kind,
                    digest,
                    GoogleDerived.Tag,
                    now,
                    now.AddDays(GoogleDerived.RetentionDays)
                )
            );
        return Task.CompletedTask;
    }

    public Task<int> PurgeExpiredAsync(DateTimeOffset now, CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult(_records.RemoveAll(r => r.PurgeAfter <= now));
    }

    public Task<IReadOnlyList<GoogleDerivedRecord>> ListAsync(CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<GoogleDerivedRecord>>([.. _records]);
    }
}

/// <summary>
/// What the intent keeps in <c>StepRef</c> so the worker can read Google without the content: the operation, the location, the field or
/// review reference and the digest the read-back must equal. Ids and digests only.
/// </summary>
public sealed record GbpStepHint(
    string Operation,
    string LocationRef,
    string Subject,
    string ExpectedDigest
)
{
    public string Format() => string.Join('|', Operation, LocationRef, Subject, ExpectedDigest);

    public static GbpStepHint? Parse(string? value)
    {
        var parts = value?.Split('|');
        return
            parts is { Length: 4 }
            && GbpOperations.IsGbp(parts[0])
            && GbpRenderingParser.IsValidRef(parts[1])
            && (parts[2].Length == 0 || GbpRenderingParser.IsValidRef(parts[2]))
            && GbpRenderingParser.IsValidRef(parts[3])
            ? new GbpStepHint(parts[0], parts[1], parts[2], parts[3])
            : null;
    }
}

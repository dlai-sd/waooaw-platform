// Implements: architecture/reference/components/dma-executors-pack.md §6.7 (WC217-R059: the only way a booking reaches a customer is a queued notice; the consent, window and quiet-hours re-check applies at release) (WC-218 package I)
// Constitutional basis: C-001, C-023, C-041, C-048, C-049, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Services.Booking;

public static class BookingNoticeStates
{
    public const string Pending = "PENDING";
    public const string Released = "RELEASED";
}

public static class BookingNoticeCodes
{
    public const string NotFound = "NOTICE_NOT_FOUND";
    public const string NotPending = "NOTICE_NOT_PENDING";
    public const string Expired = "NOTICE_EXPIRED";
    public const string PolicyUnavailable = "POLICY_UNAVAILABLE";
    public const string PolicyNotAllowed = "POLICY_NOT_ALLOWED";
}

/// <summary>
/// A booking notice waiting to go out: the confirmation or the payment link and the reference of the contact it is for. It holds no message
/// text, no amount and no secret; the link reference is opaque. One notice stands for one booking and kind.
/// </summary>
public sealed record QueuedBookingNotice(
    Guid NoticeId,
    Guid TenantId,
    Guid RelationshipId,
    string Kind,
    string ContactRef,
    Guid BookingRef,
    string? LinkRef,
    DateTimeOffset? ExpiresAt,
    string? ArtifactDigest,
    string State,
    DateTimeOffset QueuedAt,
    DateTimeOffset? ReleasedAt
);

/// <summary>The durable store of the queue, scoped by tenant and relationship the way the Contact Book is.</summary>
public interface IBookingNoticeStore
{
    /// <summary>False when a notice for the same booking and kind is already stored; the first one stands.</summary>
    Task<bool> AddAsync(QueuedBookingNotice notice, CancellationToken ct);

    Task<QueuedBookingNotice?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
        CancellationToken ct
    );

    Task<IReadOnlyList<QueuedBookingNotice>> ListPendingAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );

    /// <summary>Moves a pending notice to released once; false when it was not pending.</summary>
    Task<bool> TryReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
        DateTimeOffset releasedAt,
        CancellationToken ct
    );
}

public sealed record BookingNoticeRelease(
    bool Released,
    string? Code,
    QueuedBookingNotice? Notice,
    string? Verdict
);

/// <summary>
/// What the message executors read. A notice leaves the queue only through <see cref="ReleaseAsync"/>, which asks the policy service for
/// the dynamic checks (consent, channel window, quiet hours) for the contact and the channel the sender names, now. The queue sends nothing:
/// a released notice is the sender's cue, and it carries no text.
/// </summary>
public interface IBookingNoticeRelease
{
    Task<IReadOnlyList<QueuedBookingNotice>> ListPendingAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );

    Task<BookingNoticeRelease> ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
        string channel,
        string language,
        CancellationToken ct
    );
}

public sealed class InMemoryBookingNoticeStore : IBookingNoticeStore
{
    private readonly object gate = new();
    private readonly Dictionary<Guid, QueuedBookingNotice> rows = [];

    public Task<bool> AddAsync(QueuedBookingNotice notice, CancellationToken ct)
    {
        lock (gate)
        {
            if (
                rows.Values.Any(row =>
                    row.TenantId == notice.TenantId
                    && row.RelationshipId == notice.RelationshipId
                    && row.BookingRef == notice.BookingRef
                    && row.Kind == notice.Kind
                )
            )
                return Task.FromResult(false);
            rows[notice.NoticeId] = notice;
            return Task.FromResult(true);
        }
    }

    public Task<QueuedBookingNotice?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                rows.TryGetValue(noticeId, out var row)
                && row.TenantId == tenantId
                && row.RelationshipId == relationshipId
                    ? row
                    : null
            );
    }

    public Task<IReadOnlyList<QueuedBookingNotice>> ListPendingAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<QueuedBookingNotice>>(
                rows.Values.Where(row =>
                        row.TenantId == tenantId
                        && row.RelationshipId == relationshipId
                        && row.State == BookingNoticeStates.Pending
                    )
                    .OrderBy(row => row.QueuedAt)
                    .ToList()
            );
    }

    public Task<bool> TryReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
        DateTimeOffset releasedAt,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (
                !rows.TryGetValue(noticeId, out var row)
                || row.TenantId != tenantId
                || row.RelationshipId != relationshipId
                || row.State != BookingNoticeStates.Pending
            )
                return Task.FromResult(false);
            rows[noticeId] = row with
            {
                State = BookingNoticeStates.Released,
                ReleasedAt = releasedAt,
            };
            return Task.FromResult(true);
        }
    }
}

/// <summary>
/// The durable queue behind <see cref="IBookingOutboundQueue"/>. It stays closed while the executor is off (<c>BookingExecutor:Enabled</c>)
/// and answers false for anything it cannot store, so the executor reports the notice as not queued. Queuing the same booking and kind
/// again is a no-op that answers true.
/// </summary>
public sealed partial class DurableBookingOutboundQueue(
    IBookingNoticeStore store,
    IPolicyCheckService? policy,
    BookingOptions options,
    TimeProvider clock,
    ILogger<DurableBookingOutboundQueue>? logger = null
) : IBookingOutboundQueue, IBookingNoticeRelease
{
    private const int MaximumReference = 128;

    private static readonly JsonElement NoContent = JsonSerializer.SerializeToElement(new { });

    [GeneratedRegex("^[0-9a-f]{64}$")]
    private static partial Regex DigestPattern();

    public async Task<bool> QueueAsync(BookingNotice notice, CancellationToken ct)
    {
        if (!options.Enabled || !Valid(notice))
            return false;
        try
        {
            await store.AddAsync(
                new QueuedBookingNotice(
                    IdOf(notice),
                    notice.TenantId,
                    notice.RelationshipId,
                    notice.Kind,
                    notice.ContactRef,
                    notice.BookingRef,
                    notice.LinkRef,
                    notice.ExpiresAt,
                    notice.ArtifactDigest is { } digest && DigestPattern().IsMatch(digest)
                        ? digest
                        : null,
                    BookingNoticeStates.Pending,
                    clock.GetUtcNow(),
                    null
                ),
                ct
            );
            return true;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "A booking notice could not be stored: {Type}.",
                exception.GetType().Name
            );
            return false;
        }
    }

    public async Task<IReadOnlyList<QueuedBookingNotice>> ListPendingAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => options.Enabled ? await store.ListPendingAsync(tenantId, relationshipId, ct) : [];

    public async Task<BookingNoticeRelease> ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
        string channel,
        string language,
        CancellationToken ct
    )
    {
        var notice = options.Enabled
            ? await store.GetAsync(tenantId, relationshipId, noticeId, ct)
            : null;
        if (notice is null)
            return Held(BookingNoticeCodes.NotFound, null, null);
        if (notice.State != BookingNoticeStates.Pending)
            return Held(BookingNoticeCodes.NotPending, notice, null);
        var now = clock.GetUtcNow();
        if (notice.ExpiresAt is { } expiry && expiry <= now)
            return Held(BookingNoticeCodes.Expired, notice, null);
        if (
            policy is not { Enabled: true }
            || notice.ArtifactDigest is null
            || string.IsNullOrWhiteSpace(channel)
            || string.IsNullOrWhiteSpace(language)
        )
            return Held(BookingNoticeCodes.PolicyUnavailable, notice, null);

        PolicyCheckResult verdict;
        try
        {
            verdict = await policy.RecheckAsync(
                new PolicyCheckRequest(
                    tenantId,
                    relationshipId,
                    Guid.Empty,
                    notice.ArtifactDigest,
                    $"booking-notice-{noticeId:N}",
                    "MESSAGE_REPLY",
                    channel,
                    notice.ContactRef,
                    language,
                    string.Empty,
                    null,
                    "reply",
                    null,
                    now,
                    NoContent
                ),
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "A booking notice could not be re-checked: {Type}.",
                exception.GetType().Name
            );
            return Held(BookingNoticeCodes.PolicyUnavailable, notice, null);
        }
        if (verdict.Verdict != PolicyVerdict.Allow)
            return Held(BookingNoticeCodes.PolicyNotAllowed, notice, verdict.Verdict.ToString());
        try
        {
            return await store.TryReleaseAsync(tenantId, relationshipId, noticeId, now, ct)
                ? new BookingNoticeRelease(
                    true,
                    null,
                    notice with
                    {
                        State = BookingNoticeStates.Released,
                        ReleasedAt = now,
                    },
                    verdict.Verdict.ToString()
                )
                : Held(BookingNoticeCodes.NotPending, notice, verdict.Verdict.ToString());
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "A booking notice could not be released: {Type}.",
                exception.GetType().Name
            );
            return Held(BookingNoticeCodes.PolicyUnavailable, notice, null);
        }
    }

    private static BookingNoticeRelease Held(
        string code,
        QueuedBookingNotice? notice,
        string? verdict
    ) => new(false, code, notice, verdict);

    private static bool Valid(BookingNotice notice) =>
        notice.Kind is BookingNoticeKinds.Confirmation or BookingNoticeKinds.PaymentLink
        && notice.TenantId != Guid.Empty
        && notice.RelationshipId != Guid.Empty
        && notice.BookingRef != Guid.Empty
        && !string.IsNullOrWhiteSpace(notice.ContactRef)
        && notice.ContactRef.Length <= MaximumReference
        && (
            notice.Kind == BookingNoticeKinds.Confirmation
            || (!string.IsNullOrWhiteSpace(notice.LinkRef) && notice.LinkRef.Length <= 500)
        );

    /// <summary>The same booking and kind always map to the same id, so a repeat finds the notice already stored.</summary>
    private static Guid IdOf(BookingNotice notice) =>
        new(
            SHA256
                .HashData(
                    Encoding.UTF8.GetBytes(
                        $"wc218-booking-notice|{notice.TenantId:N}|{notice.RelationshipId:N}|{notice.BookingRef:N}|{notice.Kind}"
                    )
                )
                .AsSpan(0, 16)
        );
}

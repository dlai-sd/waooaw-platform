// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (a corrected figure the owner was shown is disclosed with its reason)
// Constitutional basis: C-002, C-049, C-059, C-063

using System.Globalization;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>One correction the owner is owed: a figure they were shown has a governed successor. Built only from ledger records; nothing is invented.</summary>
public sealed record CorrectionDisclosure(
    string SuccessorReconciliationId,
    string OriginalReconciliationId,
    string Metric,
    string Unit,
    decimal Was,
    decimal Now,
    string Reason
);

/// <summary>One attempt to tell the owner: DELIVERED only after the notice was really accepted, FAILED when the attempt did not complete, REFUSED when the machinery declined it.</summary>
public sealed record CorrectionAttempt(
    string SuccessorReconciliationId,
    string Outcome,
    string? ErrorCode,
    string? AlertRef,
    DateTimeOffset At
);

public static class CorrectionOutcomes
{
    public const string Delivered = "DELIVERED";
    public const string Failed = "FAILED";
    public const string Refused = "REFUSED";
}

/// <summary>What a sink says happened. Delivered is true only when the notice exists for the owner (created, or already there from an earlier attempt).</summary>
public sealed record CorrectionDelivery(
    bool Delivered,
    string? ErrorCode = null,
    string? AlertRef = null,
    bool Refused = false
)
{
    public static CorrectionDelivery Done(string? alertRef) => new(true, null, alertRef);

    public static CorrectionDelivery Failed(string code) => new(false, code);

    public static CorrectionDelivery Declined(string code) => new(false, code, null, true);
}

/// <summary>A correction still owed: its relationship, which correction, and how many attempts have been made.</summary>
public sealed record PendingCorrection(
    LedgerScope Scope,
    string SuccessorReconciliationId,
    int Attempts
);

/// <summary>Lists the corrections still owed across relationships, for the delivery worker that has no relationship in hand. Identifiers only.</summary>
public interface ICorrectionObligationDirectory
{
    Task<IReadOnlyList<PendingCorrection>> PendingAsync(
        int limit,
        TimeSpan retryAfter,
        DateTimeOffset now,
        CancellationToken ct
    );
}

/// <summary>Where a correction is told to the owner. It composes the wording itself in the owner's language and reports honestly whether the notice exists.</summary>
public interface ICorrectionNoticeSink
{
    Task<CorrectionDelivery> DeliverAsync(
        LedgerScope scope,
        CorrectionDisclosure correction,
        CancellationToken ct
    );
}

/// <summary>The worker's view of what is owed across relationships, through the database function that returns identifiers only (as the retention job does).</summary>
public sealed class PostgresCorrectionDirectory(string connectionString)
    : ICorrectionObligationDirectory
{
    public async Task<IReadOnlyList<PendingCorrection>> PendingAsync(
        int limit,
        TimeSpan retryAfter,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        await using var connection = new Npgsql.NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new Npgsql.NpgsqlCommand(
            "SELECT tenant_id, relationship_id, successor_reconciliation_id, attempts FROM business.wc231_pending_correction_obligations(@limit, @retry)",
            connection
        );
        command.Parameters.AddWithValue("limit", limit);
        command.Parameters.AddWithValue("retry", retryAfter);
        var rows = new List<PendingCorrection>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(
                new PendingCorrection(
                    new LedgerScope(reader.GetGuid(0), reader.GetGuid(1)),
                    reader.GetString(2),
                    (int)reader.GetInt64(3)
                )
            );
        return rows;
    }
}

/// <summary>The words of a correction notice in the owner's language, in plain terms: what the figure was, what it is now, and why.</summary>
public static class CorrectionNotice
{
    public const int MaximumLength = 240;

    public static (string Text, string Language) Compose(
        CorrectionDisclosure correction,
        string? language
    )
    {
        var tag = (language ?? "en-IN").Trim().Split('-', '_')[0].ToLowerInvariant();
        var metric = correction.Metric.Replace('_', ' ');
        var unit = correction.Unit;
        var was = correction.Was.ToString("0.##", CultureInfo.InvariantCulture);
        var now = correction.Now.ToString("0.##", CultureInfo.InvariantCulture);
        string Build(string reason) =>
            tag switch
            {
                "hi" =>
                    $"पहले दिखाया गया एक आँकड़ा सुधारा गया है: {metric} {was} {unit} था, अब {now} {unit} है। कारण: {reason}",
                "mr" =>
                    $"आधी दाखवलेला एक आकडा दुरुस्त केला आहे: {metric} {was} {unit} होता, आता {now} {unit} आहे. कारण: {reason}",
                _ =>
                    $"A figure I showed you earlier has been corrected: {metric} was {was} {unit}, and is now {now} {unit}. Reason: {reason}",
            };
        var language1 = tag is "hi" or "mr" ? tag + "-IN" : "en-IN";
        var reason = string.Join(
            ' ',
            correction.Reason.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries)
        );
        // A reason that carries a contact detail or a link is replaced, never forwarded (the same rule the alert titles follow).
        if (
            System.Text.RegularExpressions.Regex.IsMatch(
                reason,
                @"(@|https?:|www\.|\+\d)",
                System.Text.RegularExpressions.RegexOptions.IgnoreCase
            )
        )
            reason = tag switch
            {
                "hi" => "आपके द्वारा स्वीकृत सुधार",
                "mr" => "तुम्ही मान्य केलेली दुरुस्ती",
                _ => "a correction you approved",
            };
        var text = Build(reason);
        // The figures are never cut: only the reason is shortened, and a reason that cannot fit is cut at a word.
        while (text.Length > MaximumLength && reason.Length > 12)
        {
            var cut = reason[..Math.Max(12, reason.Length - 10)];
            var space = cut.LastIndexOf(' ');
            reason = (space > 8 ? cut[..space] : cut).TrimEnd() + "…";
            text = Build(reason);
        }
        return (text, language1);
    }
}

/// <summary>
/// Tells the owner about the corrections they are owed. A correction is an obligation that is recorded before any attempt and survives every failure: an
/// attempt is logged with its outcome, only a sink that reports the notice really exists makes it DELIVERED (generated wording is never delivery), a failed or
/// declined attempt leaves it pending for a retry with growing waits, and the one logical notice cannot be delivered twice (a database rule, and the alert's
/// own deduplication key is the correction id). With no sink wired nothing is attempted and the obligation stays pending.
/// </summary>
public sealed class CorrectionDisclosureService(
    ImprovementLedgerService ledger,
    ILedgerStore store,
    TimeProvider clock,
    ICorrectionNoticeSink? sink = null
)
{
    public static readonly TimeSpan FirstRetry = TimeSpan.FromMinutes(1);
    public static readonly TimeSpan LongestWait = TimeSpan.FromHours(6);

    /// <summary>The wait before the next attempt after this many have been made: one minute, doubling, never more than six hours.</summary>
    public static TimeSpan WaitAfter(int attempts) =>
        attempts <= 0
            ? TimeSpan.Zero
            : TimeSpan.FromTicks(
                Math.Min(LongestWait.Ticks, FirstRetry.Ticks << Math.Min(attempts - 1, 20))
            );

    /// <summary>Records what is owed for this relationship, then tries each pending correction whose wait has passed. Returns how many were delivered now.</summary>
    public async Task<int> DeliverPendingAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        CancellationToken ct
    )
    {
        var pending = await ledger.PendingCorrectionsAsync(scope, requestedRelationshipId, ct);
        if (sink is null || pending.Count == 0)
            return 0;
        var attempts = await store.CorrectionAttemptsAsync(scope, ct);
        var now = clock.GetUtcNow();
        var delivered = 0;
        foreach (var correction in pending)
        {
            var mine = attempts
                .Where(a => a.SuccessorReconciliationId == correction.SuccessorReconciliationId)
                .ToArray();
            if (mine.Length > 0 && mine.Max(a => a.At) + WaitAfter(mine.Length) > now)
                continue;
            CorrectionDelivery result;
            try
            {
                result = await sink.DeliverAsync(scope, correction, ct);
            }
            catch (Exception error) when (error is not OperationCanceledException)
            {
                result = CorrectionDelivery.Failed("SINK_EXCEPTION");
            }
            var outcome =
                result.Delivered ? CorrectionOutcomes.Delivered
                : result.Refused ? CorrectionOutcomes.Refused
                : CorrectionOutcomes.Failed;
            var recorded = await store.AddCorrectionAttemptAsync(
                scope,
                new CorrectionAttempt(
                    correction.SuccessorReconciliationId,
                    outcome,
                    result.ErrorCode,
                    result.AlertRef,
                    now
                ),
                ct
            );
            if (recorded && result.Delivered)
                delivered++;
        }
        return delivered;
    }

    /// <summary>One pass of the worker: the corrections owed across relationships, each tried inside its own relationship's scope.</summary>
    public async Task<int> RunPassAsync(
        ICorrectionObligationDirectory directory,
        int limit,
        CancellationToken ct
    )
    {
        var delivered = 0;
        foreach (
            var scope in (await directory.PendingAsync(limit, FirstRetry, clock.GetUtcNow(), ct))
                .Select(p => p.Scope)
                .Distinct()
        )
            delivered += await DeliverPendingAsync(scope, scope.RelationshipId, ct);
        return delivered;
    }
}

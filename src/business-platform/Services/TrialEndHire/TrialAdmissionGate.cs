// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.6 (WC220-R048)
// Constitutional basis: C-001, C-059, C-101

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>One trial start that is waiting, shown to the owner with its place in line and honest words, never a countdown.</summary>
public sealed record TrialQueuedAdmission(
    Guid IntentId,
    string Status,
    string Reason,
    DateTimeOffset QueuedAt,
    DateTimeOffset ExpiresAt,
    int Position,
    string MessageKey,
    string PlainMessage
);

public sealed record TrialAdmissionDecision(bool Admit, TrialQueuedAdmission? Queued)
{
    public static readonly TrialAdmissionDecision Admitted = new(true, null);
}

public static class TrialQueueWords
{
    public const string MessageKey = "trial.queue.limited_daily_starts";

    public static string For(string reason, string status) =>
        status == TrialQueueStatuses.Ended
            ? "We could not begin your trial in time. You are welcome to ask again whenever you like, and we will be glad to start it."
            : reason switch
            {
                TrialQueueReasons.Paused =>
                    "We have paused new trial starts for a short while. You are in line, and we will begin yours when we open again.",
                TrialQueueReasons.CeilingUnreadable =>
                    "We could not check today's room just now. You are in line, and we will begin yours as soon as we can.",
                _ =>
                    "We start a limited number of trials a day so each one gets our full attention. You are in line, and we will begin yours as soon as there is room.",
            };
}

/// <summary>
/// The platform-wide daily trial spend ceiling and the Founder pause switch, for new starts only (WC220-R048). A trial that has started is
/// never cut by it. When the ceiling is reached or the pause is on, the start is queued in order with an honest message and never refused
/// silently; nothing is created and nothing is spent. The ceiling and the first slice are the Founder's settings; the day is India time and
/// is computed by billing, which owns the spend. With the Founder switch off every start is admitted, as delivered.
/// </summary>
public sealed class TrialAdmissionGate(
    ITrialQueueStore queue,
    ITrialBillingReader billing,
    IConfiguration configuration,
    TimeProvider clock,
    TrialFunnelService funnel
)
{
    public async Task<TrialAdmissionDecision> DecideAsync(
        Guid tenantId,
        Guid intentId,
        string professionalType,
        CancellationToken cancellationToken
    )
    {
        if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.DailyCeilingKey))
            return TrialAdmissionDecision.Admitted;
        var now = clock.GetUtcNow();
        var existing = await queue.GetByIntentAsync(intentId, cancellationToken);
        switch (existing?.Status)
        {
            case TrialQueueStatuses.Ready:
                await queue.MarkAsync(
                    existing.QueueId,
                    TrialQueueStatuses.Admitted,
                    now,
                    cancellationToken
                );
                return TrialAdmissionDecision.Admitted;
            case TrialQueueStatuses.Admitted:
                return TrialAdmissionDecision.Admitted;
            case TrialQueueStatuses.Ended:
                return Held(existing, 0);
        }

        var paused = TrialEndHireSwitches.On(
            configuration,
            TrialEndHireSwitches.AdmissionPausedKey
        );
        var slots = paused ? 0 : await FreeSlotsAsync(cancellationToken);
        if (existing is not null)
        {
            // The owner came back: the oldest waiting start is admitted as soon as there is room, without waiting for the next release.
            var oldest = (await queue.OldestQueuedAsync(1, cancellationToken)).FirstOrDefault();
            if (slots is >= 1 && oldest?.IntentId == intentId)
            {
                await queue.MarkAsync(
                    existing.QueueId,
                    TrialQueueStatuses.Admitted,
                    now,
                    cancellationToken
                );
                return TrialAdmissionDecision.Admitted;
            }
            return Held(existing, await queue.PositionAsync(intentId, cancellationToken));
        }

        string? reason = null;
        if (paused)
            reason = TrialQueueReasons.Paused;
        else if (slots is null)
            reason = TrialQueueReasons.CeilingUnreadable;
        else if (slots < 1 || await queue.CountWaitingAsync(cancellationToken) > 0)
            reason = TrialQueueReasons.CeilingReached;
        if (reason is null)
            return TrialAdmissionDecision.Admitted;

        var entry = await queue.EnqueueAsync(
            new TrialQueueEntry(
                Guid.NewGuid(),
                tenantId,
                intentId,
                professionalType,
                reason,
                TrialQueueStatuses.Queued,
                now,
                now.AddHours(
                    TrialEndHireSwitches.Number(
                        configuration,
                        TrialEndHireSwitches.QueueHoursKey,
                        TrialEndHireSwitches.DefaultQueueHours
                    )
                )
            ),
            cancellationToken
        );
        await funnel.TryRecordAsync("trial_queued", null, null, cancellationToken);
        return Held(entry, await queue.PositionAsync(intentId, cancellationToken));
    }

    /// <summary>The state of one waiting trial start, for the card to show its place in line. Null when the start was never queued.</summary>
    public async Task<TrialQueuedAdmission?> StateAsync(
        Guid tenantId,
        Guid intentId,
        CancellationToken cancellationToken
    )
    {
        var entry = await queue.GetByIntentAsync(intentId, cancellationToken);
        return entry is null || entry.TenantId != tenantId
            ? null
            : ViewOf(entry, await queue.PositionAsync(intentId, cancellationToken));
    }

    /// <summary>How many more first slices today's room covers, or null when billing's spend cannot be read (the start is then queued).</summary>
    public async Task<long?> FreeSlotsAsync(CancellationToken cancellationToken)
    {
        var slice = TrialEndHireSwitches.Number(
            configuration,
            TrialEndHireSwitches.FirstSlicePaiseKey,
            0
        );
        var ceiling = TrialEndHireSwitches.Number(
            configuration,
            TrialEndHireSwitches.DailyPaiseKey,
            0
        );
        if (slice <= 0)
            return null;
        var usage = await billing.GetCeilingAsync(ceiling, slice, cancellationToken);
        if (usage is null)
            return null;
        return Math.Max(
            0,
            usage.RemainingTodayPaise / slice - await queue.CountReadyAsync(cancellationToken)
        );
    }

    private static TrialAdmissionDecision Held(TrialQueueEntry entry, int position) =>
        new(false, ViewOf(entry, position));

    private static TrialQueuedAdmission ViewOf(TrialQueueEntry entry, int position) =>
        new(
            entry.IntentId,
            entry.Status,
            entry.Reason,
            entry.QueuedAt,
            entry.ExpiresAt,
            position,
            TrialQueueWords.MessageKey,
            TrialQueueWords.For(entry.Reason, entry.Status)
        );
}

/// <summary>
/// Releases waiting starts oldest first each time room returns, and ends a start that waited past its limit with a kind message and an
/// open invitation. A released start is admitted when its owner next presses Begin (the continuation is the owner's own request); this
/// job never starts a trial by itself.
/// </summary>
public sealed class TrialQueueService(
    ITrialQueueStore queue,
    TrialAdmissionGate gate,
    IConfiguration configuration,
    TimeProvider clock,
    TrialFunnelService funnel
)
{
    private const int BatchSize = 100;

    public async Task<int> DrainAsync(CancellationToken cancellationToken)
    {
        if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.DailyCeilingKey))
            return 0;
        var now = clock.GetUtcNow();
        foreach (var expired in await queue.ExpiredAsync(now, BatchSize, cancellationToken))
            await queue.MarkAsync(
                expired.QueueId,
                TrialQueueStatuses.Ended,
                now,
                cancellationToken
            );
        if (TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.AdmissionPausedKey))
            return 0;
        var slots = await gate.FreeSlotsAsync(cancellationToken);
        if (slots is not > 0)
            return 0;
        var released = 0;
        foreach (
            var entry in await queue.OldestQueuedAsync(
                (int)Math.Min(slots.Value, BatchSize),
                cancellationToken
            )
        )
        {
            await queue.MarkAsync(entry.QueueId, TrialQueueStatuses.Ready, now, cancellationToken);
            await funnel.TryRecordAsync("trial_queue_released", null, null, cancellationToken);
            released++;
        }
        return released;
    }
}

public sealed class TrialQueueHostedService(
    IServiceScopeFactory scopes,
    ILogger<TrialQueueHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromMinutes(1));
        do
        {
            try
            {
                await using var scope = scopes.CreateAsyncScope();
                await scope
                    .ServiceProvider.GetRequiredService<TrialQueueService>()
                    .DrainAsync(stoppingToken);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger.LogError(
                    exception,
                    "Releasing the waiting trial starts failed; it is retried."
                );
            }
        } while (await timer.WaitForNextTickAsync(stoppingToken));
    }
}

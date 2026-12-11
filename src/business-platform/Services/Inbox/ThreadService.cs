// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §3, §4 (take-over), §5, §5.2 HANDOVER (WC219-R005, WC219-R013, WC219-R016)
// Constitutional basis: C-001, C-023, C-048, C-059, C-063, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

public sealed record ReplyAcceptance(Guid ThreadId, DateTimeOffset At);

/// <summary>
/// The threads of the Contact Book. The one rule that matters: the thread is muted <b>before</b> the next reply of the agent is accepted.
/// Every acceptance and every mute is a conditional change of the stored thread state, so of two callers racing for one thread exactly one
/// goes first and the other sees its result. The owner's take-over and a hand-over proposal both mute; only the owner hands back.
/// </summary>
public sealed class ThreadService(
    IInboxStore store,
    LeadCaseService leads,
    IInboxOwnerNotifier notifier,
    InboxEventPublisher events,
    TimeProvider clock
)
{
    private static readonly string[] MutableStates = [ThreadStates.Open, ThreadStates.WaitingOwner];

    private async Task<ThreadRecord> RequireAsync(
        InboxScope scope,
        Guid threadId,
        CancellationToken ct
    ) =>
        await store.GetThreadAsync(scope, threadId, ct)
        ?? throw new InboxException(InboxCodes.ThreadNotFound);

    /// <summary>
    /// The agent wants to answer. Accepted only while the thread is <c>OPEN</c> and the case is not one of the seven takeover classes; the
    /// acceptance is recorded as a send of purpose <c>reply</c> in the same step. A prohibited commitment is never accepted.
    /// </summary>
    public async Task<ReplyAcceptance> AcceptAgentReplyAsync(
        InboxScope scope,
        Guid threadId,
        string? commitment,
        CancellationToken ct
    )
    {
        var thread = await RequireAsync(scope, threadId, ct);
        var lead = await store.GetLeadAsync(scope, thread.ContactId, ct);
        if (
            lead?.Classification is { } takeoverClass
            && LeadRules.TakeoverClasses.Contains(takeoverClass)
        )
            throw new InboxException(InboxCodes.TakeoverRequired);
        LeadCaseService.RequireCommitmentAllowed(commitment);
        var now = clock.GetUtcNow();
        // The conditional change from OPEN to OPEN is the gate: it succeeds only while no mute has happened.
        if (
            !await store.TryChangeThreadStateAsync(
                scope,
                threadId,
                [ThreadStates.Open],
                ThreadStates.Open,
                null,
                now,
                ct
            )
        )
        {
            var current = await RequireAsync(scope, threadId, ct);
            throw new InboxException(
                current.State == ThreadStates.Closed
                    ? InboxCodes.WindowClosed
                    : InboxCodes.ThreadMuted
            );
        }
        await store.AppendSendAsync(scope, thread.ContactId, ConsentPurposes.Reply, now, ct);
        return new ReplyAcceptance(threadId, now);
    }

    /// <summary>The owner types in the thread (or takes it over in the portal): the thread is muted and the agent is refused with <c>thread_muted</c>.</summary>
    public async Task<ThreadRecord> TakeOverAsync(
        InboxScope scope,
        Guid threadId,
        CancellationToken ct
    )
    {
        var thread = await RequireAsync(scope, threadId, ct);
        if (thread.State == ThreadStates.MutedByOwner)
            return thread;
        var changed = await store.TryChangeThreadStateAsync(
            scope,
            threadId,
            MutableStates,
            ThreadStates.MutedByOwner,
            null,
            clock.GetUtcNow(),
            ct
        );
        var after = await RequireAsync(scope, threadId, ct);
        if (!changed && after.State != ThreadStates.MutedByOwner)
            throw new InboxException(InboxCodes.WindowClosed);
        if (changed)
        {
            if (thread.State == ThreadStates.WaitingOwner)
                await notifier.HandoverClosedAsync(scope, after, ct);
            await events.PublishAsync(
                scope,
                InboxEventTypes.ThreadTakenOver,
                thread.ContactId,
                threadId,
                new { threadId, contactId = thread.ContactId },
                ct
            );
        }
        return after;
    }

    /// <summary>
    /// The owner hands the thread back. A case the lead state machine holds in <c>HUMAN_TAKEOVER</c> has no exit until the contract lists one,
    /// so it cannot be handed back (<c>takeover_required</c>); a takeover-class case never goes back to the agent.
    /// </summary>
    public async Task<ThreadRecord> HandBackAsync(
        InboxScope scope,
        Guid threadId,
        CancellationToken ct
    )
    {
        var thread = await RequireAsync(scope, threadId, ct);
        var lead = await store.GetLeadAsync(scope, thread.ContactId, ct);
        if (
            lead is not null
            && (
                lead.State == LeadStates.HumanTakeover
                || (
                    lead.Classification is { } takeoverClass
                    && LeadRules.TakeoverClasses.Contains(takeoverClass)
                )
            )
        )
            throw new InboxException(InboxCodes.TakeoverRequired);
        if (thread.State == ThreadStates.Open)
            return thread;
        var changed = await store.TryChangeThreadStateAsync(
            scope,
            threadId,
            [ThreadStates.MutedByOwner, ThreadStates.WaitingOwner],
            ThreadStates.Open,
            null,
            clock.GetUtcNow(),
            ct
        );
        if (!changed)
            throw new InboxException(InboxCodes.WindowClosed);
        await events.PublishAsync(
            scope,
            InboxEventTypes.ThreadHandedBack,
            thread.ContactId,
            threadId,
            new { threadId, contactId = thread.ContactId },
            ct
        );
        return await RequireAsync(scope, threadId, ct);
    }

    /// <summary>
    /// A HANDOVER proposal: the thread waits for the owner before the next reply is accepted, an owner item and an alert are raised, and the
    /// case moves to <c>HUMAN_TAKEOVER</c> when the contract allows it. A takeover class, when given, is recorded and forces the hand-over.
    /// </summary>
    public async Task<ThreadRecord> HandoverAsync(
        InboxScope scope,
        Guid threadId,
        string summary,
        string? takeoverClass,
        CancellationToken ct
    )
    {
        var thread = await RequireAsync(scope, threadId, ct);
        if (string.IsNullOrWhiteSpace(summary))
            throw new InboxException(InboxCodes.RequestInvalid);
        var text = InboxText.Scrub(summary, 1000);
        var now = clock.GetUtcNow();
        var changed = await store.TryChangeThreadStateAsync(
            scope,
            threadId,
            [ThreadStates.Open],
            ThreadStates.WaitingOwner,
            text,
            now,
            ct
        );
        if (takeoverClass is not null)
            await leads.ApplyTakeoverClassAsync(scope, thread.ContactId, takeoverClass, ct);
        else if (changed)
        {
            var lead = await store.GetLeadAsync(scope, thread.ContactId, ct);
            if (lead is not null && LeadStates.IsLegal(lead.State, LeadStates.HumanTakeover))
                await leads.TransitionAsync(
                    scope,
                    thread.ContactId,
                    LeadStates.HumanTakeover,
                    lead.State,
                    ct
                );
        }
        var after = await RequireAsync(scope, threadId, ct);
        if (changed)
            await notifier.HandoverOpenedAsync(scope, after, ct);
        return after;
    }

    /// <summary>The owner closes the thread.</summary>
    public async Task<ThreadRecord> CloseAsync(
        InboxScope scope,
        Guid threadId,
        CancellationToken ct
    )
    {
        var thread = await RequireAsync(scope, threadId, ct);
        if (thread.State != ThreadStates.Closed)
            await store.TryChangeThreadStateAsync(
                scope,
                threadId,
                [thread.State],
                ThreadStates.Closed,
                null,
                clock.GetUtcNow(),
                ct
            );
        return await RequireAsync(scope, threadId, ct);
    }

    /// <summary>An executor records that it sent a message of this purpose, so the caps of the policy checks can count it.</summary>
    public async Task RecordSendAsync(
        InboxScope scope,
        Guid contactId,
        string purpose,
        CancellationToken ct
    )
    {
        if (!ConsentPurposes.All.Contains(purpose))
            throw new InboxException(InboxCodes.RequestInvalid);
        if (await store.GetContactAsync(scope, contactId, ct) is null)
            throw new InboxException(InboxCodes.ContactNotFound);
        await store.AppendSendAsync(scope, contactId, purpose, clock.GetUtcNow(), ct);
    }
}

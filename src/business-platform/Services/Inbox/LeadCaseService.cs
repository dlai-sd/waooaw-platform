// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §3, §5.2, §7 LeadCaseService (WC219-R006, WC219-R016, WC219-R020)
// Constitutional basis: C-001, C-041, C-059, C-063, C-078, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// Enforces the legal states of contract 7.5 and nothing else: a proposed target is applied only if the contract lists it from the current
/// state, a takeover class forces the hand-over and stops every autonomous answer, and a prohibited commitment is refused. It writes internal
/// state only (the lead version, the contact's stage, the derived thread state); it sends nothing.
/// </summary>
public sealed class LeadCaseService(IInboxStore store, TimeProvider clock)
{
    public LeadCaseRecord NewCase(Guid contactId, Guid threadId, string sourceRef) =>
        new(
            Guid.NewGuid(),
            1,
            contactId,
            threadId,
            LeadStates.Captured,
            null,
            sourceRef,
            clock.GetUtcNow()
        );

    public async Task<LeadCaseRecord> RequireAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    ) =>
        await store.GetLeadAsync(scope, contactId, ct)
        ?? throw new InboxException(InboxCodes.ContactNotFound);

    /// <summary>The current version of a lead by its id; a lead of another relationship is <c>contact_not_found</c>.</summary>
    public async Task<LeadCaseRecord> GetByIdAsync(
        InboxScope scope,
        Guid leadId,
        CancellationToken ct
    ) =>
        await store.GetLeadByIdAsync(scope, leadId, ct)
        ?? throw new InboxException(InboxCodes.ContactNotFound);

    /// <summary>A price, legal, clinical, inventory, eligibility, credit or service guarantee is never made by the agent.</summary>
    public static void RequireCommitmentAllowed(string? commitment)
    {
        if (commitment is not null && LeadRules.ProhibitedCommitments.Contains(commitment))
            throw new InboxException(InboxCodes.ProhibitedCommitment);
    }

    /// <summary>
    /// Applies a LEAD_TRANSITION proposal. <paramref name="fromState"/>, when given, must still be the current state (a stale proposal is
    /// refused, never merged into a different state).
    /// </summary>
    public async Task<LeadCaseRecord> TransitionAsync(
        InboxScope scope,
        Guid contactId,
        string target,
        string? fromState,
        CancellationToken ct
    )
    {
        if (!LeadStates.IsKnown(target))
            throw new InboxException(InboxCodes.RequestInvalid);
        var current = await RequireAsync(scope, contactId, ct);
        if (fromState is not null && fromState != current.State)
            throw new InboxException(InboxCodes.IllegalTransition);
        if (!LeadStates.IsLegal(current.State, target))
            throw new InboxException(InboxCodes.IllegalTransition);
        if (
            current.Classification is not null
            && LeadRules.TakeoverClasses.Contains(current.Classification)
            && !LeadRules.TakeoverSafeTargets.Contains(target)
        )
            throw new InboxException(InboxCodes.TakeoverRequired);
        if (target == LeadStates.Suppressed && !await HasSuppressionAsync(scope, contactId, ct))
            throw new InboxException(InboxCodes.IllegalTransition);
        return await AppendAsync(scope, current, target, current.Classification, ct);
    }

    /// <summary>
    /// A takeover class (sensitive, disputed, high value, complaint, apparent minor, unsupported domain, outside authority) forces the hand-over:
    /// the class is recorded, the case walks the contract's own path to <c>HUMAN_TAKEOVER</c> when it has one, and the thread waits for the owner
    /// either way. No autonomous reply is accepted for the case any more.
    /// </summary>
    public async Task<LeadCaseRecord> ApplyTakeoverClassAsync(
        InboxScope scope,
        Guid contactId,
        string takeoverClass,
        CancellationToken ct
    )
    {
        if (!LeadRules.TakeoverClasses.Contains(takeoverClass))
            throw new InboxException(InboxCodes.RequestInvalid);
        var current = await RequireAsync(scope, contactId, ct);
        var lead = await AppendAsync(scope, current, current.State, takeoverClass, ct);
        foreach (var step in PathToTakeover(lead.State))
            lead = await AppendAsync(scope, lead, step, takeoverClass, ct);
        // A case the contract gives no path to the hand-over still waits for the owner and is never answered autonomously.
        if (lead.State != LeadStates.HumanTakeover && lead.ThreadId is { } threadId)
            await store.TryChangeThreadStateAsync(
                scope,
                threadId,
                [ThreadStates.Open],
                ThreadStates.WaitingOwner,
                null,
                clock.GetUtcNow(),
                ct
            );
        return lead;
    }

    /// <summary>The states the contract passes through from <paramref name="state"/> to <c>HUMAN_TAKEOVER</c>, empty when it is already there or has no path.</summary>
    public static IReadOnlyList<string> PathToTakeover(string state)
    {
        if (state == LeadStates.HumanTakeover)
            return [];
        var previous = new Dictionary<string, string>();
        var queue = new Queue<string>([state]);
        while (queue.Count > 0)
        {
            var node = queue.Dequeue();
            if (!LeadStates.Transitions.TryGetValue(node, out var targets))
                continue;
            foreach (var next in targets.Where(t => LeadRules.TakeoverSafeTargets.Contains(t)))
            {
                if (next == state || previous.ContainsKey(next))
                    continue;
                previous[next] = node;
                if (next == LeadStates.HumanTakeover)
                    return Unwind(previous, state);
                queue.Enqueue(next);
            }
        }
        return [];
    }

    private static List<string> Unwind(Dictionary<string, string> previous, string start)
    {
        var path = new List<string>();
        for (var node = LeadStates.HumanTakeover; node != start; node = previous[node])
            path.Insert(0, node);
        return path;
    }

    /// <summary>
    /// The thread state a lead state implies, keeping an owner's active take-over (<c>MUTED_BY_OWNER</c>) in place until she hands back.
    /// </summary>
    public static string ThreadStateAfter(string leadState, string currentThreadState)
    {
        var mapped = LeadThreadMap.ThreadStateFor(leadState);
        return mapped switch
        {
            ThreadStates.Closed => ThreadStates.Closed,
            ThreadStates.WaitingOwner when currentThreadState == ThreadStates.MutedByOwner =>
                ThreadStates.MutedByOwner,
            ThreadStates.Open
                when currentThreadState is ThreadStates.MutedByOwner or ThreadStates.WaitingOwner =>
                currentThreadState,
            _ => mapped,
        };
    }

    private async Task<LeadCaseRecord> AppendAsync(
        InboxScope scope,
        LeadCaseRecord current,
        string target,
        string? classification,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var next = current with
        {
            Version = current.Version + 1,
            State = target,
            Classification = classification,
            RecordedAt = now,
        };
        if (!await store.AppendLeadVersionAsync(scope, next, current.Version, ct))
            throw new InboxException(InboxCodes.IdempotencyConflict);
        await store.UpdateContactAsync(
            scope,
            current.ContactId,
            null,
            null,
            target.ToLowerInvariant(),
            null,
            now,
            ct
        );
        if (
            current.ThreadId is { } threadId
            && await store.GetThreadAsync(scope, threadId, ct) is { } thread
        )
        {
            var wanted = ThreadStateAfter(target, thread.State);
            if (wanted != thread.State)
                await store.TryChangeThreadStateAsync(
                    scope,
                    threadId,
                    [thread.State],
                    wanted,
                    null,
                    now,
                    ct
                );
        }
        return next;
    }

    private async Task<bool> HasSuppressionAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    )
    {
        foreach (var identity in await store.ListIdentitiesAsync(scope, contactId, ct))
            if (await store.IsSuppressedAsync(scope, identity.Channel, identity.IdentityHash, ct))
                return true;
        return false;
    }
}

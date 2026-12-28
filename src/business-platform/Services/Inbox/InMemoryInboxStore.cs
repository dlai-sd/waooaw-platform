// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §3, §6 (WC219-R002, WC219-R004, WC219-R011, WC219-R013, WC219-R015, WC219-R017)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>The same rules as the database, in memory, for tests and for a host without PostgreSQL. Each relationship has its own book.</summary>
public sealed class InMemoryInboxStore : IInboxStore
{
    private sealed class Book
    {
        public readonly Dictionary<Guid, ContactRecord> Contacts = [];
        public readonly Dictionary<(string Channel, string Hash), Guid> Identities = [];
        public readonly Dictionary<Guid, List<ContactIdentity>> IdentityRows = [];
        public readonly List<(Guid ContactId, ContactField Field)> Fields = [];
        public readonly Dictionary<Guid, ThreadRecord> Threads = [];
        public readonly List<ConsentRecord> Consents = [];
        public readonly HashSet<(string Channel, string Hash)> Suppressions = [];
        public readonly Dictionary<Guid, MergeProposalRecord> Merges = [];
        public readonly List<LeadCaseRecord> Leads = [];
        public readonly Dictionary<(string Channel, string EventId), string> Webhooks = [];
        public readonly List<(Guid ContactId, string Purpose, DateTimeOffset At)> Sends = [];
        public readonly List<(InboxEvent Event, bool Delivered)> Outbox = [];
    }

    private readonly object gate = new();
    private readonly Dictionary<InboxScope, Book> books = [];

    /// <summary>The deletion records the erasure wrote: scope, contact, requester and time (never the contact's data).</summary>
    public List<(
        InboxScope Scope,
        Guid ContactId,
        string RequestedBy,
        DateTimeOffset At
    )> Deletions { get; } = [];

    private Book BookOf(InboxScope scope)
    {
        if (!books.TryGetValue(scope, out var book))
            books[scope] = book = new Book();
        return book;
    }

    private static IEnumerable<Guid> Family(Book book, Guid contactId) =>
        book
            .Contacts.Values.Where(c => c.MergedInto == contactId)
            .Select(c => c.ContactId)
            .Append(contactId);

    public Task<ContactRecord?> GetContactAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(BookOf(scope).Contacts.GetValueOrDefault(contactId));
    }

    public Task<IReadOnlyList<ContactRecord>> ListContactsAsync(
        InboxScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<ContactRecord>>([
                .. BookOf(scope).Contacts.Values.OrderBy(c => c.CreatedAt),
            ]);
    }

    public Task<ContactRecord?> FindContactByIdentityAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            return Task.FromResult(
                book.Identities.TryGetValue((channel, identityHash), out var id)
                    ? book.Contacts.GetValueOrDefault(id)
                    : null
            );
        }
    }

    public Task<IReadOnlyList<ContactIdentity>> ListIdentitiesAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<ContactIdentity>>(
                BookOf(scope).IdentityRows.GetValueOrDefault(contactId)?.ToList() ?? []
            );
    }

    public Task CreateContactAsync(
        InboxScope scope,
        ContactRecord contact,
        ContactIdentity identity,
        ThreadRecord thread,
        ConsentRecord consent,
        LeadCaseRecord lead,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (book.Identities.ContainsKey((identity.Channel, identity.IdentityHash)))
                throw new InboxException(InboxCodes.IdempotencyConflict);
            book.Contacts[contact.ContactId] = contact;
            book.Identities[(identity.Channel, identity.IdentityHash)] = contact.ContactId;
            book.IdentityRows[contact.ContactId] = [identity];
            book.Threads[thread.ThreadId] = thread;
            book.Consents.Add(consent);
            book.Leads.Add(lead);
        }
        return Task.CompletedTask;
    }

    public Task AddIdentityAsync(
        InboxScope scope,
        Guid contactId,
        ContactIdentity identity,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (book.Identities.ContainsKey((identity.Channel, identity.IdentityHash)))
                throw new InboxException(InboxCodes.IdempotencyConflict);
            book.Identities[(identity.Channel, identity.IdentityHash)] = contactId;
            if (!book.IdentityRows.TryGetValue(contactId, out var rows))
                book.IdentityRows[contactId] = rows = [];
            rows.Add(identity);
        }
        return Task.CompletedTask;
    }

    public Task UpdateContactAsync(
        InboxScope scope,
        Guid contactId,
        string? displayName,
        string? language,
        string? stage,
        string? lostReason,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (book.Contacts.TryGetValue(contactId, out var current))
                book.Contacts[contactId] = current with
                {
                    DisplayName = displayName ?? current.DisplayName,
                    Language = language ?? current.Language,
                    Stage = stage ?? current.Stage,
                    LostReason = lostReason ?? current.LostReason,
                    UpdatedAt = at,
                };
        }
        return Task.CompletedTask;
    }

    public Task<ThreadRecord?> GetThreadAsync(InboxScope scope, Guid threadId, CancellationToken ct)
    {
        lock (gate)
            return Task.FromResult(BookOf(scope).Threads.GetValueOrDefault(threadId));
    }

    public Task<ThreadRecord?> FindThreadAsync(
        InboxScope scope,
        Guid contactId,
        string? channel,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                BookOf(scope)
                    .Threads.Values.Where(t =>
                        t.ContactId == contactId && (channel is null || t.Channel == channel)
                    )
                    .OrderByDescending(t => t.UpdatedAt)
                    .FirstOrDefault()
            );
    }

    public Task AddThreadAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct)
    {
        lock (gate)
            BookOf(scope).Threads[thread.ThreadId] = thread;
        return Task.CompletedTask;
    }

    public Task<bool> TryChangeThreadStateAsync(
        InboxScope scope,
        Guid threadId,
        IReadOnlyCollection<string> from,
        string to,
        string? handoverSummary,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (!book.Threads.TryGetValue(threadId, out var thread) || !from.Contains(thread.State))
                return Task.FromResult(false);
            book.Threads[threadId] = thread with
            {
                State = to,
                HandoverSummary = handoverSummary ?? thread.HandoverSummary,
                UpdatedAt = at,
            };
            return Task.FromResult(true);
        }
    }

    public Task RecordInboundAsync(
        InboxScope scope,
        Guid threadId,
        DateTimeOffset at,
        string? summary,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (book.Threads.TryGetValue(threadId, out var thread))
                book.Threads[threadId] = thread with
                {
                    LastInboundAt = at,
                    Summary = summary ?? thread.Summary,
                    UpdatedAt = at,
                };
        }
        return Task.CompletedTask;
    }

    public Task MarkAssistantIntroducedAsync(InboxScope scope, Guid threadId, CancellationToken ct)
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (book.Threads.TryGetValue(threadId, out var thread))
                book.Threads[threadId] = thread with { AssistantIntroduced = true };
        }
        return Task.CompletedTask;
    }

    public Task AppendConsentAsync(InboxScope scope, ConsentRecord consent, CancellationToken ct)
    {
        lock (gate)
            BookOf(scope).Consents.Add(consent);
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<ConsentRecord>> ListConsentAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            var family = Family(book, contactId).ToHashSet();
            return Task.FromResult<IReadOnlyList<ConsentRecord>>([
                .. book
                    .Consents.Where(c => family.Contains(c.ContactId))
                    .OrderBy(c => c.RecordedAt),
            ]);
        }
    }

    public Task<int> RevokeConsentAsync(
        InboxScope scope,
        Guid contactId,
        IReadOnlyCollection<string> purposes,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            var family = Family(book, contactId).ToHashSet();
            var changed = 0;
            for (var i = 0; i < book.Consents.Count; i++)
            {
                var entry = book.Consents[i];
                if (
                    family.Contains(entry.ContactId)
                    && entry.Live
                    && purposes.Contains(entry.Purpose)
                )
                {
                    book.Consents[i] = entry with { RevokedAt = at };
                    changed++;
                }
            }
            return Task.FromResult(changed);
        }
    }

    public Task AddSuppressionAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        string wording,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
            BookOf(scope).Suppressions.Add((channel, identityHash));
        return Task.CompletedTask;
    }

    public Task<bool> IsSuppressedAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(BookOf(scope).Suppressions.Contains((channel, identityHash)));
    }

    public Task AppendFieldAsync(
        InboxScope scope,
        Guid contactId,
        ContactField field,
        CancellationToken ct
    )
    {
        lock (gate)
            BookOf(scope).Fields.Add((contactId, field));
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<ContactField>> ListCurrentFieldsAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            var family = Family(book, contactId).ToHashSet();
            return Task.FromResult<IReadOnlyList<ContactField>>([
                .. book
                    .Fields.Where(f => family.Contains(f.ContactId))
                    .Select(f => f.Field)
                    .GroupBy(f => f.Key)
                    .Select(g => g.OrderByDescending(f => f.RecordedAt).First())
                    .OrderBy(f => f.Key, StringComparer.Ordinal),
            ]);
        }
    }

    public Task AddMergeProposalAsync(
        InboxScope scope,
        MergeProposalRecord proposal,
        CancellationToken ct
    )
    {
        lock (gate)
            BookOf(scope).Merges[proposal.ProposalId] = proposal;
        return Task.CompletedTask;
    }

    public Task<MergeProposalRecord?> GetMergeProposalAsync(
        InboxScope scope,
        Guid proposalId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(BookOf(scope).Merges.GetValueOrDefault(proposalId));
    }

    public Task<IReadOnlyList<MergeProposalRecord>> ListMergeProposalsAsync(
        InboxScope scope,
        string? state,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<MergeProposalRecord>>([
                .. BookOf(scope)
                    .Merges.Values.Where(m => state is null || m.State == state)
                    .OrderBy(m => m.CreatedAt),
            ]);
    }

    public Task SetMergeProposalStateAsync(
        InboxScope scope,
        Guid proposalId,
        string state,
        string decidedBy,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (book.Merges.TryGetValue(proposalId, out var proposal))
                book.Merges[proposalId] = proposal with
                {
                    State = state,
                    DecidedBy = decidedBy,
                    DecidedAt = at,
                };
        }
        return Task.CompletedTask;
    }

    public Task MergeContactsAsync(
        InboxScope scope,
        Guid kept,
        Guid absorbed,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            foreach (
                var key in book
                    .Identities.Where(i => i.Value == absorbed)
                    .Select(i => i.Key)
                    .ToList()
            )
                book.Identities[key] = kept;
            if (book.IdentityRows.Remove(absorbed, out var moved))
            {
                if (!book.IdentityRows.TryGetValue(kept, out var rows))
                    book.IdentityRows[kept] = rows = [];
                rows.AddRange(moved);
            }
            foreach (var thread in book.Threads.Values.Where(t => t.ContactId == absorbed).ToList())
                book.Threads[thread.ThreadId] = thread with { ContactId = kept, UpdatedAt = at };
            for (var i = 0; i < book.Consents.Count; i++)
                if (book.Consents[i].ContactId == absorbed)
                    book.Consents[i] = book.Consents[i] with { ContactId = kept };
            for (var i = 0; i < book.Sends.Count; i++)
                if (book.Sends[i].ContactId == absorbed)
                    book.Sends[i] = book.Sends[i] with { ContactId = kept };
            if (book.Contacts.TryGetValue(absorbed, out var tombstone))
                book.Contacts[absorbed] = tombstone with { MergedInto = kept, UpdatedAt = at };
        }
        return Task.CompletedTask;
    }

    public Task<LeadCaseRecord?> GetLeadAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            var family = Family(book, contactId).ToHashSet();
            return Task.FromResult(book.Leads.LastOrDefault(l => family.Contains(l.ContactId)));
        }
    }

    public Task StartLeadAsync(InboxScope scope, LeadCaseRecord lead, CancellationToken ct)
    {
        lock (gate)
            BookOf(scope).Leads.Add(lead);
        return Task.CompletedTask;
    }

    public Task<LeadCaseRecord?> GetLeadByIdAsync(
        InboxScope scope,
        Guid leadId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(BookOf(scope).Leads.LastOrDefault(l => l.LeadId == leadId));
    }

    public Task<bool> AppendLeadVersionAsync(
        InboxScope scope,
        LeadCaseRecord next,
        int expectedVersion,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            var latest = book
                .Leads.Where(l => l.LeadId == next.LeadId)
                .OrderByDescending(l => l.Version)
                .FirstOrDefault();
            if (
                latest is null
                || latest.Version != expectedVersion
                || next.Version != expectedVersion + 1
            )
                return Task.FromResult(false);
            book.Leads.Add(next);
            return Task.FromResult(true);
        }
    }

    public Task<WebhookEventOutcome> RecordWebhookEventAsync(
        InboxScope scope,
        string channel,
        string eventId,
        string payloadDigest,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (!book.Webhooks.TryGetValue((channel, eventId), out var prior))
            {
                book.Webhooks[(channel, eventId)] = payloadDigest;
                return Task.FromResult(WebhookEventOutcome.New);
            }
            return Task.FromResult(
                prior == payloadDigest ? WebhookEventOutcome.Replay : WebhookEventOutcome.Conflict
            );
        }
    }

    public Task AppendSendAsync(
        InboxScope scope,
        Guid contactId,
        string purpose,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
            BookOf(scope).Sends.Add((contactId, purpose, at));
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<(string Purpose, DateTimeOffset At)>> ListSendsAsync(
        InboxScope scope,
        Guid contactId,
        DateTimeOffset since,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            var family = Family(book, contactId).ToHashSet();
            return Task.FromResult<IReadOnlyList<(string Purpose, DateTimeOffset At)>>([
                .. book
                    .Sends.Where(s => family.Contains(s.ContactId) && s.At >= since)
                    .OrderBy(s => s.At)
                    .Select(s => (s.Purpose, s.At)),
            ]);
        }
    }

    public Task<bool> EraseContactAsync(
        InboxScope scope,
        Guid contactId,
        string requestedBy,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (!book.Contacts.ContainsKey(contactId))
                return Task.FromResult(false);
            var family = Family(book, contactId).ToHashSet();
            foreach (var id in family)
            {
                book.Contacts.Remove(id);
                book.IdentityRows.Remove(id);
            }
            foreach (
                var key in book
                    .Identities.Where(i => family.Contains(i.Value))
                    .Select(i => i.Key)
                    .ToList()
            )
                book.Identities.Remove(key);
            book.Fields.RemoveAll(f => family.Contains(f.ContactId));
            foreach (
                var thread in book.Threads.Values.Where(t => family.Contains(t.ContactId)).ToList()
            )
                book.Threads.Remove(thread.ThreadId);
            book.Consents.RemoveAll(c => family.Contains(c.ContactId));
            book.Leads.RemoveAll(l => family.Contains(l.ContactId));
            book.Sends.RemoveAll(s => family.Contains(s.ContactId));
            foreach (
                var m in book
                    .Merges.Values.Where(m =>
                        family.Contains(m.ContactA) || family.Contains(m.ContactB)
                    )
                    .ToList()
            )
                book.Merges.Remove(m.ProposalId);
            Deletions.Add((scope, contactId, requestedBy, at));
            return Task.FromResult(true);
        }
    }

    public Task AppendEventAsync(InboxScope scope, InboxEvent inboxEvent, CancellationToken ct)
    {
        lock (gate)
        {
            var book = BookOf(scope);
            if (book.Outbox.All(o => o.Event.EventId != inboxEvent.EventId))
                book.Outbox.Add((inboxEvent, false));
        }
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<InboxEvent>> ListEventsAsync(
        InboxScope scope,
        bool pendingOnly,
        int take,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<InboxEvent>>([
                .. BookOf(scope)
                    .Outbox.Where(o => !pendingOnly || !o.Delivered)
                    .Select(o => o.Event)
                    .Take(take),
            ]);
    }

    public Task MarkEventDeliveredAsync(
        InboxScope scope,
        Guid eventId,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = BookOf(scope);
            var index = book.Outbox.FindIndex(o => o.Event.EventId == eventId);
            if (index >= 0)
                book.Outbox[index] = (book.Outbox[index].Event, true);
        }
        return Task.CompletedTask;
    }
}

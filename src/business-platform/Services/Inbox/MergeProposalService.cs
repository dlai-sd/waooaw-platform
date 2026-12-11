// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §4 (merge, D11), §5 (merge proposals) (WC219-R012)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// One piece of evidence for a merge. <c>typed_link</c> means she typed the link herself (her own number in the chat): it carries the
/// channel and the raw identity she typed, which the service hashes and checks against the other contact. <c>same_date</c> and
/// <c>similar_name</c> are weak. <c>contradiction</c> is evidence against (a different name she said, a different person).
/// </summary>
public sealed record MergeEvidence(
    string Kind,
    string? Channel = null,
    string? Identity = null,
    Guid? InContact = null
);

public sealed record MergeOutcome(MergeProposalRecord Proposal, Guid? MergedInto);

/// <summary>
/// Two contacts merge automatically only when the person typed the link herself (D11); every other evidence produces a proposal the owner
/// confirms. A conflict between evidences keeps the contacts apart (<c>merge_conflict</c>). Both contacts must belong to this relationship.
/// </summary>
public sealed class MergeProposalService(
    IInboxStore store,
    IdentityHasher hasher,
    TimeProvider clock
)
{
    public const string TypedLink = "typed_link";
    public const string SameDate = "same_date";
    public const string SimilarName = "similar_name";
    public const string Contradiction = "contradiction";
    private const string AutoActor = "platform:typed_link";

    private static readonly IReadOnlySet<string> Kinds = new HashSet<string>
    {
        TypedLink,
        SameDate,
        SimilarName,
        Contradiction,
    };

    public async Task<MergeOutcome> ProposeAsync(
        InboxScope scope,
        Guid contactA,
        Guid contactB,
        IReadOnlyList<MergeEvidence> evidence,
        CancellationToken ct
    )
    {
        if (
            contactA == contactB
            || evidence.Count is 0 or > 5
            || evidence.Any(e => !Kinds.Contains(e.Kind))
        )
            throw new InboxException(InboxCodes.RequestInvalid);
        var a =
            await store.GetContactAsync(scope, contactA, ct)
            ?? throw new InboxException(InboxCodes.ContactNotFound);
        var b =
            await store.GetContactAsync(scope, contactB, ct)
            ?? throw new InboxException(InboxCodes.ContactNotFound);
        if (a.MergedInto is not null || b.MergedInto is not null)
            throw new InboxException(InboxCodes.RequestInvalid);
        var now = clock.GetUtcNow();
        var summary = string.Join(", ", evidence.Select(e => e.Kind).Distinct());

        if (evidence.Any(e => e.Kind == Contradiction))
        {
            var conflict = Proposal(
                a,
                b,
                summary,
                MergeConfidences.Conflict,
                MergeStates.Conflict,
                now
            );
            await store.AddMergeProposalAsync(scope, conflict, ct);
            throw new InboxException(InboxCodes.MergeConflict);
        }
        if (await VerifiedTypedLinkAsync(scope, a, b, evidence, ct))
        {
            var merged = Proposal(
                a,
                b,
                summary,
                MergeConfidences.TypedLink,
                MergeStates.Merged,
                now
            ) with
            {
                DecidedAt = now,
                DecidedBy = AutoActor,
            };
            await store.AddMergeProposalAsync(scope, merged, ct);
            var kept = await MergeAsync(scope, a, b, now, ct);
            return new MergeOutcome(merged, kept);
        }
        // A typed link that does not match, or weak evidence only: the owner decides.
        var proposal = Proposal(a, b, summary, MergeConfidences.Weak, MergeStates.Proposed, now);
        await store.AddMergeProposalAsync(scope, proposal, ct);
        return new MergeOutcome(proposal, null);
    }

    /// <summary>The owner confirms or rejects a proposal. A proposal already decided stays as it was.</summary>
    public async Task<MergeOutcome> DecideAsync(
        InboxScope scope,
        Guid proposalId,
        bool accept,
        string ownerRef,
        CancellationToken ct
    )
    {
        var proposal =
            await store.GetMergeProposalAsync(scope, proposalId, ct)
            ?? throw new InboxException(InboxCodes.RequestInvalid);
        if (proposal.State != MergeStates.Proposed)
            return new MergeOutcome(proposal, null);
        var now = clock.GetUtcNow();
        if (!accept)
        {
            await store.SetMergeProposalStateAsync(
                scope,
                proposalId,
                MergeStates.Rejected,
                ownerRef,
                now,
                ct
            );
            return new MergeOutcome(
                proposal with
                {
                    State = MergeStates.Rejected,
                    DecidedBy = ownerRef,
                    DecidedAt = now,
                },
                null
            );
        }
        var a =
            await store.GetContactAsync(scope, proposal.ContactA, ct)
            ?? throw new InboxException(InboxCodes.ContactNotFound);
        var b =
            await store.GetContactAsync(scope, proposal.ContactB, ct)
            ?? throw new InboxException(InboxCodes.ContactNotFound);
        var kept = await MergeAsync(scope, a, b, now, ct);
        await store.SetMergeProposalStateAsync(
            scope,
            proposalId,
            MergeStates.Merged,
            ownerRef,
            now,
            ct
        );
        return new MergeOutcome(
            proposal with
            {
                State = MergeStates.Merged,
                DecidedBy = ownerRef,
                DecidedAt = now,
            },
            kept
        );
    }

    public Task<IReadOnlyList<MergeProposalRecord>> ListOpenAsync(
        InboxScope scope,
        CancellationToken ct
    ) => store.ListMergeProposalsAsync(scope, MergeStates.Proposed, ct);

    private async Task<bool> VerifiedTypedLinkAsync(
        InboxScope scope,
        ContactRecord a,
        ContactRecord b,
        IReadOnlyList<MergeEvidence> evidence,
        CancellationToken ct
    )
    {
        foreach (var link in evidence.Where(e => e.Kind == TypedLink))
        {
            if (
                link.Channel is null
                || link.Identity is null
                || !InboxChannels.All.Contains(link.Channel)
            )
                continue;
            var hash = hasher.Hash(
                scope.RelationshipId,
                link.Channel,
                IdentityHasher.Normalize(link.Channel, link.Identity)
            );
            var owner = await store.FindContactByIdentityAsync(scope, link.Channel, hash, ct);
            // She typed it in one contact's chat and it is the other contact's identity: her own link between the two.
            if (
                owner is not null
                && link.InContact is { } typedIn
                && typedIn != owner.ContactId
                && (typedIn == a.ContactId || typedIn == b.ContactId)
                && (owner.ContactId == a.ContactId || owner.ContactId == b.ContactId)
            )
                return true;
        }
        return false;
    }

    /// <summary>The older contact is kept; the other becomes a pointer to it. Returns the kept contact.</summary>
    private async Task<Guid> MergeAsync(
        InboxScope scope,
        ContactRecord a,
        ContactRecord b,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        var (kept, absorbed) = a.CreatedAt <= b.CreatedAt ? (a, b) : (b, a);
        await store.MergeContactsAsync(scope, kept.ContactId, absorbed.ContactId, now, ct);
        return kept.ContactId;
    }

    private static MergeProposalRecord Proposal(
        ContactRecord a,
        ContactRecord b,
        string evidence,
        string confidence,
        string state,
        DateTimeOffset now
    ) =>
        new(Guid.NewGuid(), a.ContactId, b.ContactId, evidence, confidence, state, now, null, null);
}

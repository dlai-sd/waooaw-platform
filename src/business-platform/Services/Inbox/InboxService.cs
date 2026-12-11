// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §4 (created on first message, merge, STOP), §5 (webhook inbox) (WC219-R011, WC219-R012, WC219-R014, WC219-R017)
// Constitutional basis: C-023, C-048, C-059, C-062, C-063, FD-22, ADR-068

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Inbox;

public sealed record InboundMessage(
    InboxScope Scope,
    string Channel,
    string Identity,
    string Text,
    string? SourceType = null,
    string? Campaign = null,
    string? TypedLinkChannel = null,
    string? TypedLinkIdentity = null,
    string? DisplayName = null
);

public sealed record InboundResult(
    Guid ContactId,
    Guid ThreadId,
    bool NewContact,
    bool StopHandled,
    Guid? MergeProposalId,
    bool Merged
);

/// <summary>
/// What happens when a customer's message arrives. The contact and the thread are created from the first message with the source or campaign
/// tag; the first consent entry is <b>reply to that enquiry only</b>, never marketing. The identity is stored as a keyed hash plus a masked
/// form and the message is kept only as a scrubbed one-line summary. A typed link to another contact of this relationship goes to the merge
/// service; a STOP goes to the consent ledger.
/// </summary>
public sealed class InboxService(
    IInboxStore store,
    IdentityHasher hasher,
    LeadCaseService leads,
    ConsentLedger consent,
    MergeProposalService merges,
    InboxEventPublisher events,
    TimeProvider clock
)
{
    private const int SummaryLength = 200;

    public async Task<InboundResult> ReceiveAsync(InboundMessage message, CancellationToken ct)
    {
        var scope = message.Scope;
        if (!InboxChannels.All.Contains(message.Channel) || string.IsNullOrWhiteSpace(message.Text))
            throw new InboxException(InboxCodes.RequestInvalid);
        var identity = hasher.Create(
            scope.RelationshipId,
            message.Channel,
            message.Identity,
            Provenances.Observed
        );
        var now = clock.GetUtcNow();
        var summary = InboxText.Scrub(message.Text, SummaryLength);

        var contact = await store.FindContactByIdentityAsync(
            scope,
            identity.Channel,
            identity.IdentityHash,
            ct
        );
        var created = false;
        ThreadRecord thread;
        if (contact is null)
        {
            (contact, thread, created) = await CreateAsync(message, identity, summary, now, ct);
        }
        else
        {
            thread = await ThreadForAsync(scope, contact, message.Channel, now, ct);
        }
        await store.RecordInboundAsync(scope, thread.ThreadId, now, summary, ct);

        Guid? proposalId = null;
        var merged = false;
        var contactId = contact.ContactId;
        if (message.TypedLinkChannel is not null && message.TypedLinkIdentity is not null)
        {
            var other = await store.FindContactByIdentityAsync(
                scope,
                message.TypedLinkChannel,
                hasher.Hash(
                    scope.RelationshipId,
                    message.TypedLinkChannel,
                    IdentityHasher.Normalize(message.TypedLinkChannel, message.TypedLinkIdentity)
                ),
                ct
            );
            if (other is not null && other.ContactId != contact.ContactId)
            {
                var outcome = await merges.ProposeAsync(
                    scope,
                    contact.ContactId,
                    other.ContactId,
                    [
                        new MergeEvidence(
                            MergeProposalService.TypedLink,
                            message.TypedLinkChannel,
                            message.TypedLinkIdentity,
                            contact.ContactId
                        ),
                    ],
                    ct
                );
                proposalId = outcome.Proposal.ProposalId;
                merged = outcome.MergedInto is not null;
                contactId = outcome.MergedInto ?? contactId;
            }
        }

        var stop = InboxText.StopKeyword(message.Text);
        if (stop is not null)
            await consent.HandleStopAsync(
                scope,
                contactId,
                message.Channel,
                identity.IdentityHash,
                stop,
                ct
            );

        await events.PublishAsync(
            scope,
            InboxEventTypes.MessageReceived,
            contactId,
            thread.ThreadId,
            new
            {
                contactId,
                threadId = thread.ThreadId,
                channel = message.Channel,
                newContact = created,
            },
            ct
        );
        return new InboundResult(
            contactId,
            thread.ThreadId,
            created,
            stop is not null,
            proposalId,
            merged
        );
    }

    private async Task<(ContactRecord Contact, ThreadRecord Thread, bool Created)> CreateAsync(
        InboundMessage message,
        ContactIdentity identity,
        string summary,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        var scope = message.Scope;
        var contactId = Guid.NewGuid();
        var threadId = Guid.NewGuid();
        var lead = leads.NewCase(
            contactId,
            threadId,
            message.Campaign ?? message.SourceType ?? "direct"
        );
        var contact = new ContactRecord(
            contactId,
            string.IsNullOrWhiteSpace(message.DisplayName)
                ? null
                : InboxText.Scrub(message.DisplayName, 200),
            "en-IN",
            LeadStates.Captured.ToLowerInvariant(),
            null,
            Normal(message.SourceType),
            string.IsNullOrWhiteSpace(message.Campaign)
                ? null
                : InboxText.Scrub(message.Campaign, 128),
            null,
            now,
            now
        );
        var thread = new ThreadRecord(
            threadId,
            contactId,
            message.Channel,
            ThreadStates.Open,
            now,
            summary,
            false,
            null,
            now
        );
        try
        {
            await store.CreateContactAsync(
                scope,
                contact,
                identity,
                thread,
                consent.NewEnquiryConsent(contactId, message.Channel, lead.LeadId),
                lead,
                ct
            );
            return (contact, thread, true);
        }
        catch (InboxException error) when (error.Code == InboxCodes.IdempotencyConflict)
        {
            // Two messages of one new customer raced: the other one created her; this one belongs to her thread.
            var existing =
                await store.FindContactByIdentityAsync(
                    scope,
                    identity.Channel,
                    identity.IdentityHash,
                    ct
                ) ?? throw new InboxException(InboxCodes.ContactNotFound);
            return (
                existing,
                await ThreadForAsync(scope, existing, message.Channel, now, ct),
                false
            );
        }
    }

    /// <summary>The thread of the contact on this channel. A thread closed by the end of an earlier enquiry reopens with a new lead case; a muted one stays muted.</summary>
    private async Task<ThreadRecord> ThreadForAsync(
        InboxScope scope,
        ContactRecord contact,
        string channel,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        var thread = await store.FindThreadAsync(scope, contact.ContactId, channel, ct);
        if (thread is null)
        {
            thread = new ThreadRecord(
                Guid.NewGuid(),
                contact.ContactId,
                channel,
                ThreadStates.Open,
                now,
                null,
                false,
                null,
                now
            );
            await store.AddThreadAsync(scope, thread, ct);
            return thread;
        }
        if (thread.State != ThreadStates.Closed)
            return thread;
        var lead = leads.NewCase(
            contact.ContactId,
            thread.ThreadId,
            contact.SourceRef ?? contact.SourceType
        );
        await store.StartLeadAsync(scope, lead, ct);
        await store.AppendConsentAsync(
            scope,
            consent.NewEnquiryConsent(contact.ContactId, channel, lead.LeadId),
            ct
        );
        await store.TryChangeThreadStateAsync(
            scope,
            thread.ThreadId,
            [ThreadStates.Closed],
            ThreadStates.Open,
            null,
            now,
            ct
        );
        await store.UpdateContactAsync(
            scope,
            contact.ContactId,
            null,
            null,
            LeadStates.Captured.ToLowerInvariant(),
            null,
            now,
            ct
        );
        return thread with { State = ThreadStates.Open };
    }

    private static string Normal(string? sourceType) =>
        sourceType is "ad" or "organic" or "owner" ? sourceType : "direct";
}

/// <summary>
/// The signed, idempotent intake of a channel's messages (the <c>WebhookInbox</c> semantics of the lead contract): the signature over the
/// raw body is checked before anything is parsed, a repeat is ignored, and the same event id with a different digest is
/// <c>IDEMPOTENCY_CONFLICT</c>. Only the fake channel has a receiver; every other channel answers <c>channel_not_connected</c> until the
/// Founder connects it. The signing secret comes from configuration and is never logged.
/// </summary>
public sealed class ChannelWebhookReceiver(
    IConfiguration configuration,
    IInboxStore store,
    InboxService inbox,
    TimeProvider clock
)
{
    public const int MaxBodyBytes = 65_536;

    public static string Sign(string secret, ReadOnlySpan<byte> body) =>
        Convert.ToHexStringLower(HMACSHA256.HashData(Encoding.UTF8.GetBytes(secret), body));

    public async Task<(string Status, InboundResult? Result)> ReceiveAsync(
        string channel,
        byte[] body,
        string? signature,
        CancellationToken ct
    )
    {
        if (!InboxSettings.On(configuration))
            throw new InboxException(InboxCodes.NotEnabled);
        var secret =
            channel == InboxChannels.Fake
                ? configuration[$"{InboxSettings.ChannelSecretPrefix}{channel}:SigningSecret"]
                : null;
        if (string.IsNullOrWhiteSpace(secret))
            throw new InboxException(InboxCodes.ChannelNotConnected);
        if (body.Length is 0 or > MaxBodyBytes || !SignatureMatches(secret, body, signature))
            throw new InboxException(InboxCodes.AuthorityDenied);

        InboundMessage message;
        string eventId;
        try
        {
            using var document = JsonDocument.Parse(body);
            var root = document.RootElement;
            eventId = Required(root, "eventId");
            var scope = new InboxScope(
                Guid.Parse(Required(root, "tenantId")),
                Guid.Parse(Required(root, "relationshipId"))
            );
            if (
                scope.TenantId == Guid.Empty
                || scope.RelationshipId == Guid.Empty
                || eventId.Length > 128
            )
                throw new InboxException(InboxCodes.RequestInvalid);
            string? linkChannel = null;
            string? linkIdentity = null;
            if (
                root.TryGetProperty("typedLink", out var link)
                && link.ValueKind == JsonValueKind.Object
            )
            {
                linkChannel = Optional(link, "channel");
                linkIdentity = Optional(link, "identity");
            }
            message = new InboundMessage(
                scope,
                channel,
                Required(root, "from"),
                Required(root, "text"),
                Optional(root, "sourceType"),
                Optional(root, "campaign"),
                linkChannel,
                linkIdentity,
                Optional(root, "displayName")
            );
        }
        catch (Exception error)
            when (error is JsonException or FormatException or InvalidOperationException)
        {
            throw new InboxException(InboxCodes.RequestInvalid);
        }

        var digest = Convert.ToHexStringLower(SHA256.HashData(body));
        var outcome = await store.RecordWebhookEventAsync(
            message.Scope,
            channel,
            eventId,
            digest,
            clock.GetUtcNow(),
            ct
        );
        return outcome switch
        {
            WebhookEventOutcome.Conflict => throw new InboxException(
                InboxCodes.IdempotencyConflict
            ),
            WebhookEventOutcome.Replay => ("ignored", null),
            _ => ("accepted", await inbox.ReceiveAsync(message, ct)),
        };
    }

    private static bool SignatureMatches(string secret, byte[] body, string? signature)
    {
        if (string.IsNullOrEmpty(signature))
            return false;
        var expected = Encoding.ASCII.GetBytes(Sign(secret, body));
        var given = Encoding.ASCII.GetBytes(signature.Trim().ToLowerInvariant());
        return CryptographicOperations.FixedTimeEquals(expected, given);
    }

    private static string Required(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
        && value.GetString() is { Length: > 0 } text
            ? text
            : throw new InboxException(InboxCodes.RequestInvalid);

    private static string? Optional(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

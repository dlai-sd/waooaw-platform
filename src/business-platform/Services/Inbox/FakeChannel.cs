// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5, §7, §12 (WC219-R017, WC219-R022; no channel is connected in this pack)
// Constitutional basis: C-023, C-048, C-059, C-063, ADR-068

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// The fake channel: it reaches no network and no real number. It keeps what it was asked to send so a test or the acceptance replay can
/// read it, and it signs a synthetic inbound message the way a real channel would, so the receiver is exercised end to end.
/// </summary>
public sealed class FakeChannel : IInboxChannelSender
{
    private readonly object gate = new();
    private readonly List<(InboxScope Scope, Guid ContactId, string Text)> sent = [];

    public IReadOnlyList<(InboxScope Scope, Guid ContactId, string Text)> Sent
    {
        get
        {
            lock (gate)
                return [.. sent];
        }
    }

    public bool CanSend(string channel) => channel == InboxChannels.Fake;

    public Task SendAsync(
        InboxScope scope,
        string channel,
        Guid contactId,
        string text,
        CancellationToken ct
    )
    {
        lock (gate)
            sent.Add((scope, contactId, text));
        return Task.CompletedTask;
    }

    /// <summary>
    /// The body and signature of a synthetic inbound message. <paramref name="secret"/> is the fake channel's own signing secret, supplied by
    /// the caller (a test); the receiver reads the same secret from configuration.
    /// </summary>
    public static (byte[] Body, string Signature) Inbound(
        string secret,
        InboxScope scope,
        string eventId,
        string identity,
        string text,
        string? sourceType = null,
        string? campaign = null,
        (string Channel, string Identity)? typedLink = null,
        string? displayName = null
    )
    {
        var body = JsonSerializer.SerializeToUtf8Bytes(
            new
            {
                eventId,
                tenantId = scope.TenantId,
                relationshipId = scope.RelationshipId,
                from = identity,
                text,
                sourceType,
                campaign,
                typedLink = typedLink is { } link
                    ? new { channel = link.Channel, identity = link.Identity }
                    : null,
                displayName,
            }
        );
        return (body, ChannelWebhookReceiver.Sign(secret, body));
    }
}

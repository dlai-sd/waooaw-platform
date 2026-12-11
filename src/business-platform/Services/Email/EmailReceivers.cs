// Implements: architecture/reference/components/dma-executors-pack.md §4.3 (provider events), §4.8, §4.11 GX-EML-R006, GX-EML-R009 (WC219-R028, WC219-R031)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Email;

public static class EmailReceiverStatuses
{
    public const string Refused = "REFUSED";
    public const string Invalid = "INVALID";
    public const string Ignored = "IGNORED";
    public const string Duplicate = "DUPLICATE";
    public const string Conflict = "CONFLICT";
    public const string Applied = "APPLIED";
    public const string Unavailable = "UNAVAILABLE";
}

public sealed record EmailReceiverOutcome(string Status, string? Code);

/// <summary>
/// The unsubscribe click. The token is checked first; a bad token changes nothing. The STOP goes to the consent ledger and is recorded
/// once per contact: a repeat answers <c>DUPLICATE</c> and changes nothing, and a ledger that failed is retried by the next click, so a
/// click is never lost (GX-EML-R006). A click works while the executor is off, because a STOP is never refused.
/// </summary>
public sealed class EmailUnsubscribeReceiver(
    EmailUnsubscribeTokens tokens,
    IEmailConsentLedgerWriter ledger,
    IPublicationIntentStore intents,
    TimeProvider clock,
    ILogger<EmailUnsubscribeReceiver>? logger = null
)
{
    public async Task<EmailReceiverOutcome> UnsubscribeAsync(string? token, CancellationToken ct)
    {
        var claim = tokens.Read(token);
        if (claim is null)
            return new EmailReceiverOutcome(
                EmailReceiverStatuses.Refused,
                PublicationCodes.InvalidRequest
            );
        var key = $"email-stop:{EmailDigests.Sha256Hex($"{claim.TenantId:N}|{claim.ContactId}")}";
        try
        {
            var (intent, created) = await intents.BeginAsync(
                claim.TenantId,
                claim.RelationshipId,
                SandboxFamilies.Email,
                EmailBookkeeping.Stop,
                key,
                EmailDigests.Sha256Hex(key),
                ct
            );
            if (!created && intent.State == PublicationStates.Published)
                return new EmailReceiverOutcome(EmailReceiverStatuses.Duplicate, null);
            await ledger.RecordStopAsync(
                claim.TenantId,
                claim.RelationshipId,
                claim.ContactId,
                EmailStopSources.UnsubscribeLink,
                ct
            );
            await intents.SaveAsync(
                intent with
                {
                    State = PublicationStates.Published,
                    UpdatedAt = clock.GetUtcNow(),
                },
                ct
            );
            return new EmailReceiverOutcome(EmailReceiverStatuses.Applied, null);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The click is not lost: the person sees "try again" and the next click records it.
            logger?.LogWarning(
                "An unsubscribe could not be recorded: {Kind}.",
                exception.GetType().Name
            );
            return new EmailReceiverOutcome(
                EmailReceiverStatuses.Unavailable,
                PublicationCodes.NotConfigured
            );
        }
    }
}

public sealed record EmailProviderEvent(
    string EventId,
    string Type,
    string? MessageRef,
    string Tag,
    string? BounceKind,
    DateTimeOffset? OccurredAt
);

/// <summary>
/// The neutral event envelope <c>{id, type, messageRef, tag, bounceKind, occurredAt}</c> with <c>type</c> one of <c>email.delivered</c>,
/// <c>email.bounced</c> or <c>email.complained</c>. The provider's own shape and event identifier are unverified (pack 4.4 fact 4): a
/// provider-specific parser replaces this one when the provider confirms them in writing. The <c>tag</c> is the opaque correlation the
/// executor gave the provider: tenant, relationship, contact reference and the message's idempotency key.
/// </summary>
public static class EmailEventParser
{
    public const string Delivered = "email.delivered";
    public const string Bounced = "email.bounced";
    public const string Complained = "email.complained";

    public static EmailProviderEvent? TryParse(byte[] rawBody)
    {
        try
        {
            using var document = JsonDocument.Parse(rawBody);
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                return null;
            var id = Text(root, "id");
            var type = Text(root, "type");
            var tag = Text(root, "tag");
            if (id is null || type is null || tag is null)
                return null;
            DateTimeOffset? occurred =
                Text(root, "occurredAt") is { } text
                && DateTimeOffset.TryParse(
                    text,
                    System.Globalization.CultureInfo.InvariantCulture,
                    System.Globalization.DateTimeStyles.AssumeUniversal,
                    out var parsed
                )
                    ? parsed
                    : null;
            return new EmailProviderEvent(
                id,
                type,
                Text(root, "messageRef"),
                tag,
                Text(root, "bounceKind"),
                occurred
            );
        }
        catch (JsonException)
        {
            return null;
        }
    }

    /// <summary>The tag the executor hands the provider so an event finds its message again.</summary>
    public static string TagFor(Guid tenantId, Guid relationshipId, string contactId, string key) =>
        $"{tenantId:N}|{relationshipId:N}|{contactId}|{key}";

    public static (Guid TenantId, Guid RelationshipId, string ContactId, string Key)? ReadTag(
        string tag
    ) =>
        tag.Split('|') is [var tenant, var relationship, var contact, var key]
        && Guid.TryParseExact(tenant, "N", out var tenantId)
        && Guid.TryParseExact(relationship, "N", out var relationshipId)
        && EmailRendering.IsValidReference(contact)
            ? (tenantId, relationshipId, contact, key)
            : null;

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

/// <summary>
/// Delivery, bounce and complaint events. Order of work, and nothing changes before step 1 passes: (1) the raw body is checked against its
/// signature; (2) the event is parsed and its tag read; (3) the message must be one of ours; (4) the event is recorded once as an
/// observation under its provider event id (a repeat is ignored, the same id with another body is <c>IDEMPOTENCY_CONFLICT</c>); (5) a hard
/// bounce or a complaint adds the contact to suppression. The send intent of the message is never read for write: provider acceptance,
/// delivery and complaint are independent states and never rewrite it (ADR-053 decision 7).
/// </summary>
public sealed class EmailEventReceiver(
    IEmailEventVerifier verifier,
    IPublicationIntentStore intents,
    IEmailConsentLedgerWriter ledger,
    EmailOptions options,
    TimeProvider clock,
    ILogger<EmailEventReceiver>? logger = null
)
{
    public async Task<EmailReceiverOutcome> ReceiveAsync(
        byte[] rawBody,
        string? signature,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return new EmailReceiverOutcome(
                EmailReceiverStatuses.Refused,
                PublicationCodes.NotConfigured
            );
        bool verified;
        try
        {
            verified = verifier.Verify(rawBody, signature);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            verified = false;
        }
        if (!verified)
        {
            logger?.LogWarning("An email event was refused: {Code}.", PublicationCodes.NotApproved);
            return new EmailReceiverOutcome(
                EmailReceiverStatuses.Refused,
                PublicationCodes.NotApproved
            );
        }

        var received = EmailEventParser.TryParse(rawBody);
        if (received is null || EmailEventParser.ReadTag(received.Tag) is not { } tag)
            return new EmailReceiverOutcome(
                EmailReceiverStatuses.Invalid,
                PublicationCodes.InvalidRequest
            );
        if (
            received.Type
            is not (
                EmailEventParser.Delivered
                or EmailEventParser.Bounced
                or EmailEventParser.Complained
            )
        )
            return new EmailReceiverOutcome(EmailReceiverStatuses.Ignored, null);

        var message = await intents.FindAsync(tag.TenantId, tag.Key, ct);
        if (message is null || message.RelationshipId != tag.RelationshipId)
            return new EmailReceiverOutcome(EmailReceiverStatuses.Ignored, "unknown_message");

        var key = $"email-event:{EmailDigests.Sha256Hex(received.EventId)}";
        PublicationIntent observation;
        bool created;
        try
        {
            (observation, created) = await intents.BeginAsync(
                tag.TenantId,
                tag.RelationshipId,
                SandboxFamilies.Email,
                EmailBookkeeping.ProviderEvent,
                key,
                Convert.ToHexStringLower(SHA256.HashData(rawBody)),
                ct
            );
        }
        catch (IdempotencyConflictException)
        {
            return new EmailReceiverOutcome(
                EmailReceiverStatuses.Conflict,
                PublicationCodes.IdempotencyConflict
            );
        }
        if (!created && observation.State == PublicationStates.Published)
            return new EmailReceiverOutcome(EmailReceiverStatuses.Duplicate, null);

        try
        {
            if (received.Type == EmailEventParser.Complained)
                await ledger.RecordStopAsync(
                    tag.TenantId,
                    tag.RelationshipId,
                    tag.ContactId,
                    EmailStopSources.Complaint,
                    ct
                );
            else if (
                received.Type == EmailEventParser.Bounced
                && !string.Equals(received.BounceKind, "soft", StringComparison.Ordinal)
            )
                await ledger.SuppressAsync(
                    tag.TenantId,
                    tag.RelationshipId,
                    tag.ContactId,
                    EmailStopSources.Bounce,
                    ct
                );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The observation stays open, so the provider's retry of the same event applies the suppression.
            logger?.LogWarning(
                "An email event could not be applied: {Kind}.",
                exception.GetType().Name
            );
            return new EmailReceiverOutcome(
                EmailReceiverStatuses.Unavailable,
                PublicationCodes.NotConfigured
            );
        }

        await intents.SaveAsync(
            observation with
            {
                State = PublicationStates.Published,
                StepRef = received.Type,
                ProviderCorrelation = received.MessageRef is { Length: <= 128 } reference
                    ? reference
                    : null,
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );
        return new EmailReceiverOutcome(EmailReceiverStatuses.Applied, null);
    }
}

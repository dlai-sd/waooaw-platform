// Implements: architecture/reference/components/dma-executors-pack.md §6.5 (signature, webhook idempotency), §6.11 GX-BKP-R005, GX-BKP-R006, GX-BKP-R008 (WC217-R050, WC217-R051, WC217-R053)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

public static class WebhookStatuses
{
    public const string Refused = "REFUSED";
    public const string Invalid = "INVALID";
    public const string Ignored = "IGNORED";
    public const string Held = "HELD";
    public const string Duplicate = "DUPLICATE";
    public const string Conflict = "CONFLICT";
    public const string Applied = "APPLIED";
}

public sealed record WebhookOutcome(string Status, string? Code);

/// <summary>
/// HMAC-SHA256 over the raw body, compared in constant time with the signature the provider sent (lower-case hex). The signing secret is read
/// at the moment of use from the platform's own configuration and never leaves this class; with none set, or a signature that is absent
/// or malformed, nothing verifies. There is no setting that turns verification off in any environment (the hire flow's bypass is not
/// copied, pack 6.2).
/// </summary>
public sealed class ConfiguredPaymentWebhookVerifier(IConfiguration configuration)
    : IPaymentWebhookVerifier
{
    public const string SigningSetting = "BookingExecutor:WebhookSecret";

    public bool Verify(byte[] rawBody, string? signature)
    {
        var secret = configuration[SigningSetting];
        if (string.IsNullOrEmpty(secret) || string.IsNullOrWhiteSpace(signature))
            return false;
        var expected = Convert.ToHexStringLower(
            HMACSHA256.HashData(Encoding.UTF8.GetBytes(secret), rawBody)
        );
        return CryptographicOperations.FixedTimeEquals(
            Encoding.ASCII.GetBytes(expected),
            Encoding.ASCII.GetBytes(signature.Trim().ToLowerInvariant())
        );
    }
}

/// <summary>
/// The neutral event envelope <c>{id, type, paymentRef, amountMinor, currency, occurredAt}</c> with <c>type</c> one of
/// <c>payment.paid</c>, <c>payment.failed</c> or <c>payment.expired</c>. The provider's own event shape and event identifier are unverified
/// (pack 6.4 fact 5): a provider-specific parser replaces this one when the provider confirms them in writing.
/// </summary>
public sealed class NeutralPaymentEventParser : IPaymentEventParser
{
    public const string Paid = "payment.paid";
    public const string Failed = "payment.failed";
    public const string Expired = "payment.expired";

    public PaymentEvent? TryParse(byte[] rawBody)
    {
        try
        {
            using var document = JsonDocument.Parse(rawBody);
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                return null;
            var id = Text(root, "id");
            var type = Text(root, "type");
            var paymentRef = Text(root, "paymentRef");
            if (id is null || type is null || paymentRef is null)
                return null;
            long? amount =
                root.TryGetProperty("amountMinor", out var amountValue)
                && amountValue.ValueKind == JsonValueKind.Number
                    ? amountValue.GetInt64()
                    : null;
            DateTimeOffset? occurred = Text(root, "occurredAt") is { } text
                ? DateTimeOffset.Parse(
                    text,
                    CultureInfo.InvariantCulture,
                    DateTimeStyles.AssumeUniversal
                )
                : null;
            return new PaymentEvent(id, type, paymentRef, amount, Text(root, "currency"), occurred);
        }
        catch (Exception exception)
            when (exception is JsonException or FormatException or InvalidOperationException)
        {
            return null;
        }
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

/// <summary>
/// The inbound side of E4. Order of work, and nothing changes before step 2 passes: (1) the raw body is verified against its signature
/// before it is parsed; (2) the event is parsed; (3) the payment must be recorded, or the event is held and the sweep settles the payment
/// (an event for a payment not yet recorded never confirms anything); (4) the event is recorded once, keyed by the provider's event
/// identifier and the payment reference, a repeat is ignored and the same identifier with another body digest is
/// <c>IDEMPOTENCY_CONFLICT</c>; (5) the observation is applied by <see cref="BookingSettlement"/>. A kill switch does not stop step 5:
/// a captured payment is recorded as evidence and never reversed.
/// </summary>
public sealed class PaymentWebhookReceiver(
    IPaymentWebhookVerifier verifier,
    IPaymentEventParser parser,
    IBookingHoldStore holds,
    IPublicationIntentStore intents,
    BookingSettlement settlement,
    BookingOptions options,
    TimeProvider clock,
    ILogger<PaymentWebhookReceiver>? logger = null
)
{
    public async Task<WebhookOutcome> ReceiveAsync(
        byte[] rawBody,
        string? signature,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return new WebhookOutcome(WebhookStatuses.Refused, PublicationCodes.NotConfigured);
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
            logger?.LogWarning(
                "A payment webhook was refused: {Code}.",
                BookingCodes.AuthorityDenied
            );
            return new WebhookOutcome(WebhookStatuses.Refused, BookingCodes.AuthorityDenied);
        }

        var received = parser.TryParse(rawBody);
        if (received is null)
            return new WebhookOutcome(WebhookStatuses.Invalid, PublicationCodes.InvalidRequest);
        var status = received.Type switch
        {
            NeutralPaymentEventParser.Paid => ProviderPaymentStatuses.Paid,
            NeutralPaymentEventParser.Failed => ProviderPaymentStatuses.Failed,
            NeutralPaymentEventParser.Expired => ProviderPaymentStatuses.Expired,
            _ => null,
        };
        if (status is null)
            return new WebhookOutcome(WebhookStatuses.Ignored, null);

        var reference = await holds.FindByPaymentRefAsync(received.PaymentRef, ct);
        if (reference is null)
            return new WebhookOutcome(WebhookStatuses.Held, "payment_not_recorded");

        var digest = Convert.ToHexString(SHA256.HashData(rawBody));
        PublicationIntent intent;
        bool created;
        try
        {
            (intent, created) = await intents.BeginAsync(
                reference.TenantId,
                reference.RelationshipId,
                SandboxFamilies.Payment,
                BookingOperations.PaymentWebhookEvent,
                $"payment-event:{received.EventId}:{received.PaymentRef}",
                digest,
                ct
            );
        }
        catch (IdempotencyConflictException)
        {
            return new WebhookOutcome(
                WebhookStatuses.Conflict,
                PublicationCodes.IdempotencyConflict
            );
        }
        if (!created && intent.State == PublicationStates.Published)
            return new WebhookOutcome(WebhookStatuses.Duplicate, null);

        await settlement.ApplyAsync(
            reference,
            new PaymentObservation(
                status,
                received.AmountMinor,
                received.Currency,
                received.OccurredAt
            ),
            ct
        );
        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.Published,
                ReceiptDigest = digest,
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );
        return new WebhookOutcome(WebhookStatuses.Applied, null);
    }
}

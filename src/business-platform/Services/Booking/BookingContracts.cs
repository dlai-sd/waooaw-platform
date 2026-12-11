// Implements: architecture/reference/components/dma-executors-pack.md §6.3, §6.5 (WC217-R046, WC217-R047, WC217-R060)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Globalization;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>Booking states, executor-owned (pack 6.5). <c>REQUESTED</c> and <c>HELD</c> are lead <c>BOOKING_PENDING</c>; <c>CONFIRMED</c> is <c>BOOKED</c>.</summary>
public static class BookingStates
{
    public const string Requested = "REQUESTED";
    public const string Held = "HELD";
    public const string Confirmed = "CONFIRMED";
    public const string Cancelled = "CANCELLED";
    public const string Expired = "EXPIRED";
    public const string Failed = "FAILED";
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";

    /// <summary>A live booking keeps its slot; the database allows one live row per owner and slot.</summary>
    public static bool IsLive(string state) =>
        state is Requested or Held or Confirmed or OutcomeUnknown;
}

/// <summary>Payment states of a booking (pack 6.5), with the order in which an observation may move the status.</summary>
public static class PaymentStatuses
{
    public const string LinkIssued = "LINK_ISSUED";
    public const string Paid = "PAID";
    public const string Failed = "FAILED";
    public const string Expired = "EXPIRED";
    public const string Reconciling = "RECONCILING";

    /// <summary>
    /// A status only moves up this order, so duplicated and shuffled provider events end in the same status. A captured payment outranks a
    /// failure or an expiry that arrived first, and a payment under reconciliation stays there until the owner decides.
    /// </summary>
    public static int Rank(string? status) =>
        status switch
        {
            LinkIssued => 1,
            Failed => 2,
            Expired => 3,
            Paid => 4,
            Reconciling => 5,
            _ => 0,
        };
}

/// <summary>The statuses a provider can report for a payment (<c>payment.get_status</c>).</summary>
public static class ProviderPaymentStatuses
{
    public const string Pending = "PENDING";
    public const string Paid = "PAID";
    public const string Failed = "FAILED";
    public const string Expired = "EXPIRED";
    public const string NotFoundUnproven = "NOT_FOUND_UNPROVEN";
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";
}

/// <summary>The codes this executor adds to the shared set (pack 6.3). A tenant-visible code names a rule, never a secret.</summary>
public static class BookingCodes
{
    public const string SlotUnavailable = "SLOT_UNAVAILABLE";
    public const string VersionConflict = "VERSION_CONFLICT";
    public const string AmountMismatch = "AMOUNT_MISMATCH";
    public const string PaymentAccountNotReady = "PAYMENT_ACCOUNT_NOT_READY";
    public const string AuthorityDenied = "AUTHORITY_DENIED";
    public const string OfferTerms = "offer.terms";
    public const string PaymentAlreadyIssued = "PAYMENT_ALREADY_ISSUED";
    public const string GatewayModeUnknown = "GATEWAY_MODE_UNKNOWN";
    public const string GatewayModeEnvironmentMismatch = "GATEWAY_MODE_ENVIRONMENT_MISMATCH";
    public const string GatewayProviderModeMismatch = "GATEWAY_PROVIDER_MODE_MISMATCH";
}

/// <summary>The four operations of E4 that this executor runs, each admitted by name and effect class (ADR-069 decision 1).</summary>
public static class BookingOperations
{
    public static readonly IReadOnlyList<string> All =
    [
        ExecutorOperations.BookingHold,
        ExecutorOperations.BookingConfirm,
        ExecutorOperations.BookingCancel,
        ExecutorOperations.PaymentLinkCreate,
    ];

    /// <summary>The operation name the webhook receiver records in the shared intent store; it is an inbound observation, not an executor step.</summary>
    public const string PaymentWebhookEvent = "payment.webhook.event";

    public static bool Contains(string? operation) =>
        operation is not null && All.Contains(operation, StringComparer.Ordinal);
}

/// <summary>The Contact Book row of a booking (<c>booking_holds</c>). It holds no credential and no payment secret.</summary>
public sealed record BookingHold(
    Guid HoldId,
    Guid TenantId,
    Guid RelationshipId,
    string ContactRef,
    string? LeadCaseRef,
    string Service,
    DateTimeOffset SlotStart,
    DateTimeOffset SlotEnd,
    string State,
    DateTimeOffset HoldExpiresAt,
    string? PaymentRef,
    string? PaymentStatus,
    long? ApprovedAmountMinor,
    string? ApprovedCurrency,
    int Version,
    DateTimeOffset CreatedAt,
    DateTimeOffset UpdatedAt
);

/// <summary>Where a hold lives, found without a scope. It is identifiers only; the hold itself is read inside its own tenant and relationship scope.</summary>
public sealed record BookingHoldRef(Guid TenantId, Guid RelationshipId, Guid HoldId);

/// <summary>One price the owner approved (<c>offer.terms</c>): a reference, an amount in minor units and a currency. No price is defined here.</summary>
public sealed record ApprovedPrice(string PriceRef, long AmountMinor, string Currency);

/// <summary>What the owner approved in the two acts: the exact customer, service, slot, price and payee account, and the owner's approved price list.</summary>
public sealed record ApprovedBookingTerms(
    string ContactRef,
    string? LeadCaseRef,
    string Service,
    DateTimeOffset SlotStart,
    DateTimeOffset SlotEnd,
    ApprovedPrice Price,
    string PayeeAccountRef,
    DateTimeOffset HoldExpiresAt,
    string ArtifactDigest,
    IReadOnlyList<ApprovedPrice> OwnerPriceList
);

/// <summary>
/// The approved content of a booking request as the artifact digest covers it (pack 6.6 check 1). A field that is missing or of the wrong
/// type makes the whole request invalid, so nothing is guessed.
/// </summary>
public sealed record BookingRendering(
    string? ContactRef,
    string? LeadCaseRef,
    string? Service,
    DateTimeOffset? SlotStart,
    DateTimeOffset? SlotEnd,
    string? PriceRef,
    long? AmountMinor,
    string? Currency,
    string? PayeeAccountRef,
    DateTimeOffset? HoldExpiresAt,
    Guid? BookingRef,
    int? Version,
    string? Reason
)
{
    public static BookingRendering? TryParse(JsonElement rendering)
    {
        if (rendering.ValueKind != JsonValueKind.Object)
            return null;
        try
        {
            return new BookingRendering(
                Text(rendering, "contactRef"),
                Text(rendering, "leadCaseRef"),
                Text(rendering, "service"),
                Time(rendering, "slotStart"),
                Time(rendering, "slotEnd"),
                Text(rendering, "priceRef"),
                Number(rendering, "amountMinor"),
                Text(rendering, "currency"),
                Text(rendering, "payeeAccountRef"),
                Time(rendering, "holdExpiresAt"),
                Identifier(rendering, "bookingRef"),
                (int?)Number(rendering, "version"),
                Text(rendering, "reason")
            );
        }
        catch (Exception exception) when (exception is FormatException or InvalidOperationException)
        {
            return null;
        }
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind != JsonValueKind.Null
            ? value.GetString()
            : null;

    private static long? Number(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind != JsonValueKind.Null
            ? value.GetInt64()
            : null;

    private static DateTimeOffset? Time(JsonElement element, string name) =>
        Text(element, name) is { } text
            ? DateTimeOffset.Parse(
                text,
                CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal
            )
            : null;

    private static Guid? Identifier(JsonElement element, string name) =>
        Text(element, name) is { } text ? Guid.Parse(text) : null;
}

/// <summary>The result of an E4 operation: the shared receipt plus the opaque references a caller may show. Nothing here is a secret.</summary>
public sealed record BookingExecutorResult(
    ExecutorReceipt Receipt,
    Guid? BookingRef,
    string? BookingState,
    string? PaymentStatus,
    string? PaymentRef,
    string? LinkRef,
    DateTimeOffset? ExpiresAt,
    bool NoticeQueued
)
{
    public bool Succeeded => Receipt.State == PublicationStates.Published;

    public string? Code => Receipt.Code;

    public static BookingExecutorResult Refused(string code) =>
        new(
            new ExecutorReceipt(PublicationStates.Blocked, null, null, null, null, code),
            null,
            null,
            null,
            null,
            null,
            null,
            false
        );
}

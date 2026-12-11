// Implements: architecture/reference/components/dma-executors-pack.md §6.2, §6.3, §6.6, §6.7 (WC217-R046, WC217-R053, WC217-R059, WC217-R060)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// A payment link to create in the owner's own merchant account. The provider looks the owner's account up through custody; no credential
/// is passed. <c>DecisionRef</c> is the Constitutional Engine decision the pre-flight cited, when the chain mints one.
/// </summary>
public sealed record PaymentLinkRequest(
    Guid TenantId,
    Guid RelationshipId,
    string IntentReference,
    long AmountMinor,
    string Currency,
    string PayeeAccountRef,
    DateTimeOffset ExpiresAt,
    Guid? DecisionRef = null
);

/// <summary>An opaque payment reference and an opaque link reference. The link reference is never a secret.</summary>
public sealed record PaymentLinkResult(
    string PaymentRef,
    string LinkRef,
    DateTimeOffset ExpiresAt,
    long AmountMinor,
    string Currency
);

/// <summary>What the provider says about a payment. <c>OccurredAt</c> is the provider's own time of the capture, when it states one.</summary>
public sealed record PaymentStatusResult(
    string Status,
    long? AmountMinor,
    string? Currency,
    DateTimeOffset? OccurredAt
);

/// <summary>The provider refused the request outright, so nothing was created. A timeout or any other failure is not a refusal: the outcome is unknown.</summary>
public sealed class PaymentProviderRejectedException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public sealed class PaymentProviderTimeoutException() : Exception("PAYMENT_PROVIDER_TIMEOUT");

public sealed class PaymentProviderNotConfiguredException()
    : Exception(PublicationCodes.NotConfigured);

/// <summary>
/// The payment provider as the executor sees it. The provider custody is behind it: the client finds the owner's merchant account itself,
/// so no member takes or returns a key, a secret or a webhook secret (WC217-R053). There is no refund and no capture member: the platform
/// never moves money back (pack 6.3). <see cref="Mode"/> is <c>TEST</c> or <c>LIVE</c>, or <c>NONE</c> when nothing is connected.
/// </summary>
public interface IPaymentProviderClient
{
    string Mode { get; }

    Task<PaymentLinkResult> CreatePaymentLinkAsync(
        PaymentLinkRequest request,
        CancellationToken ct
    );

    /// <summary>Finds a link by the intent reference it was created with; null means the provider has none (not proven absent).</summary>
    Task<PaymentLinkResult?> FindPaymentLinkByIntentAsync(
        Guid tenantId,
        Guid relationshipId,
        string intentReference,
        CancellationToken ct
    );

    Task<PaymentStatusResult> GetPaymentStatusAsync(
        Guid tenantId,
        Guid relationshipId,
        string paymentRef,
        CancellationToken ct
    );
}

/// <summary>Until a provider is connected, every call fails closed and the mode is <c>NONE</c>, which no environment accepts.</summary>
public sealed class UnconfiguredPaymentProviderClient : IPaymentProviderClient
{
    public string Mode => "NONE";

    public Task<PaymentLinkResult> CreatePaymentLinkAsync(
        PaymentLinkRequest request,
        CancellationToken ct
    ) => Task.FromException<PaymentLinkResult>(new PaymentProviderNotConfiguredException());

    public Task<PaymentLinkResult?> FindPaymentLinkByIntentAsync(
        Guid tenantId,
        Guid relationshipId,
        string intentReference,
        CancellationToken ct
    ) => Task.FromException<PaymentLinkResult?>(new PaymentProviderNotConfiguredException());

    public Task<PaymentStatusResult> GetPaymentStatusAsync(
        Guid tenantId,
        Guid relationshipId,
        string paymentRef,
        CancellationToken ct
    ) => Task.FromException<PaymentStatusResult>(new PaymentProviderNotConfiguredException());
}

/// <summary>
/// The family interface of E4 (executors pack 2.2, XD-1): the four admitted operations and the read of a payment status. Each executor
/// operation takes the shared <see cref="ExecutorRequest"/>, so it runs only after the pre-flight, and no member returns a credential.
/// </summary>
public interface IBookingPaymentConnection
{
    Task<BookingExecutorResult> HoldBookingAsync(ExecutorRequest request, CancellationToken ct);

    Task<BookingExecutorResult> ConfirmBookingAsync(ExecutorRequest request, CancellationToken ct);

    Task<BookingExecutorResult> CancelBookingAsync(ExecutorRequest request, CancellationToken ct);

    Task<BookingExecutorResult> CreatePaymentLinkAsync(
        ExecutorRequest request,
        CancellationToken ct
    );

    /// <summary>The read-only <c>payment.get_status</c>: not an executor step, so it takes no request.</summary>
    Task<PaymentStatusResult?> GetPaymentStatusAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid bookingRef,
        CancellationToken ct
    );
}

/// <summary>The approved terms of one item version, read from the approved artifact and the owner's price list. Nothing approved reads as null.</summary>
public interface IApprovedBookingTermsReader
{
    Task<ApprovedBookingTerms?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    );
}

public sealed class UnconfiguredApprovedBookingTermsReader : IApprovedBookingTermsReader
{
    public Task<ApprovedBookingTerms?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) => Task.FromResult<ApprovedBookingTerms?>(null);
}

public static class PaymentAccountStates
{
    public const string Ready = "READY";
    public const string NeedsConnection = "NEEDS_CONNECTION";
    public const string NeedsRepair = "NEEDS_REPAIR";
    public const string ScopeMissing = "SCOPE_MISSING";
}

/// <summary>Connector <c>PAYMENT_ACCOUNT</c> readiness for check 4: the owner's merchant account is connected, healthy and holds the scope.</summary>
public interface IPaymentAccountReadiness
{
    Task<string> GetStateAsync(
        Guid tenantId,
        Guid relationshipId,
        string payeeAccountRef,
        string operation,
        CancellationToken ct
    );
}

public sealed class UnconfiguredPaymentAccountReadiness : IPaymentAccountReadiness
{
    public Task<string> GetStateAsync(
        Guid tenantId,
        Guid relationshipId,
        string payeeAccountRef,
        string operation,
        CancellationToken ct
    ) => Task.FromResult(PaymentAccountStates.NeedsConnection);
}

public static class BookingNoticeKinds
{
    public const string Confirmation = "BOOKING_CONFIRMATION";
    public const string PaymentLink = "PAYMENT_LINK";
}

/// <summary>
/// What the customer should be told. The executor only queues it; E5 or E2 decide whether and when it goes out. <c>ArtifactDigest</c> is
/// the approved artifact the booking stands on, so the policy recheck at release can find the verdict it was checked against.
/// </summary>
public sealed record BookingNotice(
    Guid TenantId,
    Guid RelationshipId,
    string Kind,
    string ContactRef,
    Guid BookingRef,
    string? LinkRef,
    DateTimeOffset? ExpiresAt,
    string? ArtifactDigest = null
);

/// <summary>
/// The only way a booking reaches a customer (WC217-R059). The implementation belongs to E5 or E2 and applies their consent, window and
/// quiet-hours checks; this executor has no message-sending path of its own. False means the notice was not queued.
/// </summary>
public interface IBookingOutboundQueue
{
    Task<bool> QueueAsync(BookingNotice notice, CancellationToken ct);
}

public sealed class UnconfiguredBookingOutboundQueue : IBookingOutboundQueue
{
    public Task<bool> QueueAsync(BookingNotice notice, CancellationToken ct) =>
        Task.FromResult(false);
}

public static class BookingAlertCodes
{
    public const string AmountMismatch = "payment_amount_mismatch";
    public const string PaymentAfterExpiry = "payment_after_expiry";
    public const string CancelledWithCapturedPayment = "cancelled_with_captured_payment";
    public const string LinkOutcomeUnknown = "payment_link_outcome_unknown";
    public const string LinkAmountMismatch = "payment_link_amount_mismatch";

    /// <summary>A captured payment matched the approved terms and the hold waits for the owner's one tap (the payment alone never confirms).</summary>
    public const string PaidAwaitingConfirm = "paid_hold_awaiting_confirm";
}

public sealed record BookingAlert(Guid TenantId, Guid RelationshipId, string Code, Guid BookingRef);

/// <summary>Tells the owner a booking needs her decision. The alert names a rule and a booking reference, never a payment detail.</summary>
public interface IBookingOwnerAlerts
{
    Task AlertAsync(BookingAlert alert, CancellationToken ct);
}

public sealed class UnconfiguredBookingOwnerAlerts : IBookingOwnerAlerts
{
    public Task AlertAsync(BookingAlert alert, CancellationToken ct) => Task.CompletedTask;
}

/// <summary>Verifies a provider event against its signature over the raw body. No member returns the secret that signs it.</summary>
public interface IPaymentWebhookVerifier
{
    bool Verify(byte[] rawBody, string? signature);
}

/// <summary>A provider event reduced to what the receiver needs. The provider-specific shape is mapped by an <see cref="IPaymentEventParser"/>.</summary>
public sealed record PaymentEvent(
    string EventId,
    string Type,
    string PaymentRef,
    long? AmountMinor,
    string? Currency,
    DateTimeOffset? OccurredAt
);

public interface IPaymentEventParser
{
    /// <summary>Null when the body is not an event this receiver understands.</summary>
    PaymentEvent? TryParse(byte[] rawBody);
}

/// <summary>The Contact Book store of <c>booking_holds</c>, the only booking store (WC217-R060).</summary>
public interface IBookingHoldStore
{
    /// <summary>Inserts the hold. The same hold id twice returns the first; a second live hold for the owner and slot is <see cref="HoldInsertResult.SlotTaken"/>.</summary>
    Task<HoldInsertResult> TryHoldAsync(BookingHold hold, CancellationToken ct);

    Task<BookingHold?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid holdId,
        CancellationToken ct
    );

    Task<bool> IsSlotFreeAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset slotStart,
        CancellationToken ct
    );

    /// <summary>Writes the state, payment and version columns when the stored version is still <paramref name="expectedVersion"/>, and bumps the version.</summary>
    Task<bool> TrySaveAsync(BookingHold updated, int expectedVersion, CancellationToken ct);

    Task<BookingHoldRef?> FindByPaymentRefAsync(string paymentRef, CancellationToken ct);

    Task<IReadOnlyList<BookingHoldRef>> ListOpenPaymentsAsync(CancellationToken ct);

    Task<IReadOnlyList<BookingHoldRef>> ListExpiredUnpaidAsync(
        DateTimeOffset asOf,
        CancellationToken ct
    );
}

public sealed record HoldInsertResult(BookingHold? Hold, bool Created, bool SlotTaken);

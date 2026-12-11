// Implements: architecture/reference/components/dma-executors-pack.md §2.2, §4.3, §4.4, §4.6, §4.9 (WC219-R023, WC219-R026, WC219-R029, WC219-R034, WC219-R035, WC219-R036)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Text;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Email;

public enum EmailClientFailure
{
    /// <summary>The call timed out or the answer was lost: whether the provider accepted the message is not known.</summary>
    Timeout,

    RateLimited,

    /// <summary>The provider refused the message or the address for good: nothing was sent.</summary>
    Rejected,

    Unavailable,

    /// <summary>No live provider is wired (the default: the provider is a Founder decision, executors pack D-EML-1).</summary>
    NotConfigured,
}

/// <summary>An email provider failure. The message is fixed text: a provider body or an address is never copied into it.</summary>
public sealed class EmailClientException(EmailClientFailure failure)
    : Exception($"Email provider call failed: {failure}")
{
    public EmailClientFailure Failure { get; } = failure;
}

/// <summary>
/// One send to one recipient. <c>To</c> is the only place an address goes and it goes only to the provider; the text form of the record
/// shows the masked address and the hash, never the address, the subject or the body. <c>CeDecisionId</c> is the engine decision that
/// allowed the call; a client refuses an empty one.
/// </summary>
public sealed record EmailSendCall(
    Guid TenantId,
    string SenderIdentityRef,
    string From,
    string To,
    string MaskedTo,
    string AddressHash,
    string Subject,
    string Body,
    IReadOnlyList<EmailMedia> Media,
    string UnsubscribeUrl,
    string IdempotencyKey,
    string EventTag,
    Guid CeDecisionId
)
{
    private bool PrintMembers(StringBuilder builder)
    {
        builder
            .Append("MaskedTo = ")
            .Append(MaskedTo)
            .Append(", AddressHash = ")
            .Append(AddressHash);
        return true;
    }
}

/// <summary>An opaque provider message reference and the time the provider accepted the message.</summary>
public sealed record EmailSendReceipt(string ProviderMessageRef, DateTimeOffset AcceptedAt);

public enum EmailLookupState
{
    Processing,
    Accepted,
    Failed,
    NotFoundUnproven,
    Unknown,
}

public sealed record EmailStatusQuery(
    Guid TenantId,
    string SenderIdentityRef,
    string IdempotencyKey,
    string? ProviderCorrelation
);

public sealed record EmailStatusReadback(EmailLookupState State, string? ProviderMessageRef);

public static class EmailSenderStates
{
    public const string Ready = "READY";
    public const string NeedsOwnerAction = "NEEDS_OWNER_ACTION";
    public const string Failed = "FAILED";
}

/// <summary>The state of a sender identity and the domain it was authenticated for (SPF, DKIM and DMARC are the provider's to answer).</summary>
public sealed record EmailSenderVerification(string State, string? Domain);

/// <summary>Read operations: they never send, and the reconciliation worker and the sender check may use only these.</summary>
public interface IEmailProviderReader
{
    /// <summary>False when the provider offers no message lookup; an unknown outcome is then never settled by a read and never resent.</summary>
    bool SupportsLookup { get; }

    Task<EmailStatusReadback> GetEmailStatusAsync(EmailStatusQuery query, CancellationToken ct);

    Task<EmailSenderVerification> VerifySenderIdentityAsync(
        Guid tenantId,
        string senderIdentityRef,
        CancellationToken ct
    );
}

/// <summary>
/// The email provider client. <see cref="SendEmailAsync"/> is reachable only through <see cref="EmailExecutor"/>. No member takes or
/// returns a key: the provider key is a platform secret the live client reads inside itself.
/// </summary>
public interface IEmailProviderClient : IEmailProviderReader
{
    Task<EmailSendReceipt> SendEmailAsync(EmailSendCall call, CancellationToken ct);
}

/// <summary>Every call refuses until the Founder chooses and opens a provider and the live client exists.</summary>
public sealed class UnconfiguredEmailProviderClient : IEmailProviderClient
{
    public bool SupportsLookup => false;

    public Task<EmailStatusReadback> GetEmailStatusAsync(
        EmailStatusQuery query,
        CancellationToken ct
    ) => throw new EmailClientException(EmailClientFailure.NotConfigured);

    public Task<EmailSenderVerification> VerifySenderIdentityAsync(
        Guid tenantId,
        string senderIdentityRef,
        CancellationToken ct
    ) => throw new EmailClientException(EmailClientFailure.NotConfigured);

    public Task<EmailSendReceipt> SendEmailAsync(EmailSendCall call, CancellationToken ct) =>
        throw new EmailClientException(EmailClientFailure.NotConfigured);
}

/// <summary>
/// One recipient read from the Contact Book at dispatch: the keyed hash and masked form of pack J and the address itself. The text form
/// is the masked address, so a log line that prints the object leaks nothing.
/// </summary>
public sealed class EmailRecipient(
    string contactId,
    string addressHash,
    string domain,
    string maskedAddress,
    string address
)
{
    public string ContactId { get; } = contactId;
    public string AddressHash { get; } = addressHash;
    public string Domain { get; } = domain;
    public string MaskedAddress { get; } = maskedAddress;

    /// <summary>The address, for the provider call only.</summary>
    public string AddressForSend() => address;

    public EmailRecipientRef Reference => new(ContactId, AddressHash, Domain);

    public override string ToString() => MaskedAddress;
}

/// <summary>Resolves a contact reference to its email identity (pack J); null when the contact has none. Implemented by the Contact Book.</summary>
public interface IEmailRecipientDirectory
{
    Task<EmailRecipient?> ResolveAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    );
}

public sealed class UnconfiguredEmailRecipientDirectory : IEmailRecipientDirectory
{
    public Task<EmailRecipient?> ResolveAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    ) => Task.FromResult<EmailRecipient?>(null);
}

/// <summary>Check 4 of the pre-flight: the sender identity is the owner's and authenticated (<c>email.sender.verify</c>).</summary>
public interface IEmailSenderVerifier
{
    Task<EmailSenderVerification> VerifyAsync(
        Guid tenantId,
        string senderIdentityRef,
        CancellationToken ct
    );
}

/// <summary>Asks the provider, through its read-only side, whether the owner's sending domain is authenticated.</summary>
public sealed class ProviderEmailSenderVerifier(IEmailProviderReader reader) : IEmailSenderVerifier
{
    public Task<EmailSenderVerification> VerifyAsync(
        Guid tenantId,
        string senderIdentityRef,
        CancellationToken ct
    ) => reader.VerifySenderIdentityAsync(tenantId, senderIdentityRef, ct);
}

/// <summary>What the owner's two acts recorded for one approved version: when each was made and the sender and days confirmed (pack 4.7).</summary>
public sealed record EmailApproval(
    DateTimeOffset ApprovedAt,
    DateTimeOffset ScopeConfirmedAt,
    string SenderIdentityRef,
    DateOnly WindowStart,
    DateOnly WindowEnd
);

public interface IEmailApprovalReader
{
    /// <summary>Null when the version has no approval and scope confirmation for this digest.</summary>
    Task<EmailApproval?> ReadAsync(ExecutorRequest request, CancellationToken ct);
}

public sealed class UnconfiguredEmailApprovalReader : IEmailApprovalReader
{
    public Task<EmailApproval?> ReadAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult<EmailApproval?>(null);
}

/// <summary>Reads both owner acts from the platform's decision record: the approval, and the scope confirmation (account = sender identity).</summary>
public sealed class RealWorkEmailApprovalReader(
    IApprovedArtifactLinks links,
    RealWorkDecisionService decisions
) : IEmailApprovalReader
{
    public async Task<EmailApproval?> ReadAsync(ExecutorRequest request, CancellationToken ct)
    {
        var link = await links.FindAsync(
            request.TenantId,
            request.RelationshipId,
            request.ItemId,
            request.ItemVersion,
            ct
        );
        if (link is null || link.ArtifactDigest != request.ArtifactDigest)
            return null;
        var state = decisions.Check(
            request.TenantId,
            request.RelationshipId,
            link.ArtifactId,
            link.ArtifactDigest
        );
        return
            state is { Approval: { } approval, ScopeConfirmation: { Scope: { } scope } confirmed }
            ? new EmailApproval(
                approval.DecidedAt,
                confirmed.DecidedAt,
                scope.AccountId,
                scope.WindowStart,
                scope.WindowEnd
            )
            : null;
    }
}

/// <summary>Whether the Thread Catalog has the <c>email.message</c> unit registered. A missing unit is <c>price_unknown</c> (pack 4.9).</summary>
public interface IEmailThreadCatalogUnits
{
    Task<bool> IsRegisteredAsync(string unit, CancellationToken ct);
}

public sealed class UnregisteredEmailThreadCatalogUnits : IEmailThreadCatalogUnits
{
    public Task<bool> IsRegisteredAsync(string unit, CancellationToken ct) =>
        Task.FromResult(false);
}

public sealed record EmailReservation(bool Reserved, string? Code, string? ReservationId);

/// <summary>
/// The cost reservation of a send. <c>ReserveAsync</c> runs once before the fan-out for the recipients that may be sent;
/// <c>SettleAsync</c> settles from the number the provider accepted and releases the rest; <c>IsReservedAsync</c> is what check 3 reads.
/// </summary>
public interface IEmailSpendReservations
{
    Task<EmailReservation> ReserveAsync(
        ExecutorRequest request,
        int recipients,
        CancellationToken ct
    );

    Task<bool> IsReservedAsync(ExecutorRequest request, CancellationToken ct);

    Task SettleAsync(string reservationId, int accepted, CancellationToken ct);
}

/// <summary>Nothing can be reserved until the credit guard of pack M is wired, so a costed send is <c>price_unknown</c>.</summary>
public sealed class UnconfiguredEmailSpendReservations : IEmailSpendReservations
{
    public Task<EmailReservation> ReserveAsync(
        ExecutorRequest request,
        int recipients,
        CancellationToken ct
    ) => Task.FromResult(new EmailReservation(false, EmailCodes.PriceUnknown, null));

    public Task<bool> IsReservedAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(false);

    public Task SettleAsync(string reservationId, int accepted, CancellationToken ct) =>
        Task.CompletedTask;
}

/// <summary>
/// The consent ledger side the unsubscribe click and the provider events write to (pack J). Both calls are idempotent: a repeat for the
/// same contact changes nothing. A STOP revokes marketing consent for the contact on every channel and cancels queued items.
/// </summary>
public interface IEmailConsentLedgerWriter
{
    Task RecordStopAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        string source,
        CancellationToken ct
    );

    Task SuppressAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        string reason,
        CancellationToken ct
    );
}

public static class EmailStopSources
{
    public const string UnsubscribeLink = "UNSUBSCRIBE_LINK";
    public const string Complaint = "COMPLAINT";
    public const string Bounce = "BOUNCE";
}

/// <summary>With no consent ledger wired a STOP cannot be recorded, so the receiver answers "not available" and the click is retried.</summary>
public sealed class UnconfiguredEmailConsentLedgerWriter : IEmailConsentLedgerWriter
{
    public Task RecordStopAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        string source,
        CancellationToken ct
    ) => Task.FromException(new InvalidOperationException("NOT_CONFIGURED"));

    public Task SuppressAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        string reason,
        CancellationToken ct
    ) => Task.FromException(new InvalidOperationException("NOT_CONFIGURED"));
}

/// <summary>Whether the offer a sequence send was approved with is still the owner's current approved offer (<c>offer.terms</c>, pack 4.7).</summary>
public interface IEmailOfferTerms
{
    /// <summary>True when current, false when changed or withdrawn, null when it cannot be read.</summary>
    Task<bool?> IsCurrentAsync(
        Guid tenantId,
        Guid relationshipId,
        string offerRef,
        CancellationToken ct
    );
}

public sealed class UnavailableEmailOfferTerms : IEmailOfferTerms
{
    public Task<bool?> IsCurrentAsync(
        Guid tenantId,
        Guid relationshipId,
        string offerRef,
        CancellationToken ct
    ) => Task.FromResult<bool?>(null);
}

/// <summary>The offer is current when it is in the approved list and no later approved version of its item exists.</summary>
public sealed class ApprovedOfferEmailTerms(IApprovedOfferStore offers) : IEmailOfferTerms
{
    public async Task<bool?> IsCurrentAsync(
        Guid tenantId,
        Guid relationshipId,
        string offerRef,
        CancellationToken ct
    )
    {
        if (!Guid.TryParse(offerRef, out var offerId))
            return false;
        var approved = await offers.ListAsync(tenantId, relationshipId, ct);
        var offer = approved.FirstOrDefault(entry => entry.OfferId == offerId);
        return offer is not null
            && !approved.Any(entry =>
                entry.ItemId == offer.ItemId && entry.ApprovedVersionNo > offer.ApprovedVersionNo
            );
    }
}

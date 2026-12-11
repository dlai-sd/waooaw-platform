// Implements: architecture/reference/components/dma-executors-pack.md §4.3, §4.5, §4.6, §4.7 (WC219-R023, WC219-R024, WC219-R025, WC219-R027, WC219-R036)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Email;

/// <summary>The codes of the email executor beyond the shared closed set (executors pack section 4.3).</summary>
public static class EmailCodes
{
    public const string ConsentMissing = "consent_missing";
    public const string ConsentUnavailable = "consent_unavailable";
    public const string Suppressed = "SUPPRESSED";
    public const string SenderNotAuthenticated = "SENDER_NOT_AUTHENTICATED";
    public const string RecipientSetExceedsApproval = "RECIPIENT_SET_EXCEEDS_APPROVAL";
    public const string WindowClosed = "window_closed";
    public const string QuietHours = "quiet_hours";
    public const string CapReached = "cap_reached";
    public const string PriceUnknown = "price_unknown";
    public const string ApprovalExpired = "APPROVAL_EXPIRED";
    public const string PartialFailure = "partial_failure";
    public const string RecipientUnavailable = "recipient_unavailable";
    public const string OfferTermsChanged = "offer_terms_changed";
    public const string NoEligibleRecipient = "NO_ELIGIBLE_RECIPIENT";
    public const string ContentRejected = "content_rejected";

    /// <summary>The interim stricter defaults of the rule set while counsel has not reviewed it (policy checks <c>consent.optin</c> and <c>quiet_hours</c>).</summary>
    public const string InterimNoEmail = "interim_no_email";

    public const string InterimMarketingOff = "interim_marketing_off";

    /// <summary>
    /// Codes that stop one recipient and let the others go on. Every other refusal is about the whole send (the approval, the sender, the
    /// switch, the policy service) and stops the fan-out.
    /// </summary>
    public static readonly IReadOnlySet<string> RecipientScoped = new HashSet<string>(
        [
            ConsentMissing,
            ConsentUnavailable,
            Suppressed,
            PublicationCodes.SandboxOnly,
            QuietHours,
            CapReached,
            RecipientUnavailable,
            InterimNoEmail,
            InterimMarketingOff,
        ],
        StringComparer.Ordinal
    );
}

/// <summary>The Thread Catalog unit of the email send: one email accepted by the provider for one recipient (pack 4.9). It carries no value here.</summary>
public static class EmailUnits
{
    public const string Message = "email.message";
}

public static class EmailPurposes
{
    public const string Marketing = "marketing";
    public const string Reminder = "reminder";
    public const string ReviewAsk = "review_ask";

    public static bool IsKnown(string? purpose) => purpose is Marketing or Reminder or ReviewAsk;
}

/// <summary>The names the email executor keeps its own bookkeeping intents under; none of them is an admitted operation.</summary>
public static class EmailBookkeeping
{
    public const string ProviderEvent = "email.event";
    public const string Stop = "email.stop";
}

/// <summary>
/// <c>EmailExecutor:Enabled</c> is the one switch (default off). The approval window is the decided 24 hours of D-EML-3, the same for
/// every email send. The unsubscribe base URL is read from <c>EmailExecutor:UnsubscribeBaseUrl</c>; no secret is held here.
/// </summary>
public sealed record EmailOptions(
    bool Enabled,
    TimeSpan ApprovalWindow,
    TimeSpan ReconcileWindow,
    TimeSpan SweepInterval,
    string? UnsubscribeBaseUrl
)
{
    public const string EnabledKey = "EmailExecutor:Enabled";
    public const string UnsubscribeBaseUrlKey = "EmailExecutor:UnsubscribeBaseUrl";

    public static EmailOptions From(IConfiguration configuration) =>
        new(
            string.Equals(configuration[EnabledKey], "true", StringComparison.OrdinalIgnoreCase),
            TimeSpan.FromHours(24),
            TimeSpan.FromHours(24),
            TimeSpan.FromMinutes(1),
            configuration[UnsubscribeBaseUrlKey]
        );
}

public static class EmailDigests
{
    public static string Sha256Hex(string text) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));

    /// <summary>Digest of a recipient set: the sorted contact references, so the order of the list never changes it.</summary>
    public static string RecipientSet(IEnumerable<string> contactIds) =>
        Sha256Hex(string.Join('\n', contactIds.Order(StringComparer.Ordinal)));

    /// <summary>One email per <c>(artifact digest, recipient hash)</c> (pack 4.5), shaped to the intent store's key length.</summary>
    public static string IdempotencyKey(string artifactDigest, string addressHash) =>
        $"email:{Sha256Hex($"{artifactDigest}|{addressHash}")}";

    public static string RequestDigest(string artifactDigest, string addressHash) =>
        Sha256Hex($"{ExecutorOperations.EmailSend}|{artifactDigest}|{addressHash}");
}

public sealed record EmailMedia(string Ref, string Digest);

public sealed record EmailSendWindow(DateTimeOffset Start, DateTimeOffset End);

/// <summary>The recipient a per-recipient request is for: opaque references and the hash, never the address.</summary>
public sealed record EmailRecipientRef(string ContactId, string AddressHash, string Domain);

/// <summary>
/// The approved content of one email send. <c>Recipients</c> are opaque contact references; the address of one is read from the
/// Contact Book at dispatch and goes only to the provider call. A per-recipient request carries <c>Recipient</c>.
/// </summary>
public sealed partial record EmailRendering(
    string Subject,
    string Body,
    IReadOnlyList<EmailMedia> Media,
    string SenderIdentityRef,
    string From,
    string Purpose,
    IReadOnlyList<string> Recipients,
    string RecipientSetDigest,
    EmailSendWindow Window,
    string? OfferRef,
    bool SequencePlan,
    EmailRecipientRef? Recipient
)
{
    private const int MaxSubject = 998;
    private const int MaxBody = 200_000;

    private static readonly (EmailRendering?, string?) Invalid = (
        null,
        PublicationCodes.InvalidRequest
    );

    [GeneratedRegex(@"^[A-Za-z0-9_.:\-]{1,64}$")]
    private static partial Regex ReferencePattern();

    [GeneratedRegex(@"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")]
    private static partial Regex AddressPattern();

    /// <summary>Subject, body, media digests, sender identity and the recipient set digest (pack 4.6, check 1).</summary>
    public string ComputedArtifactDigest =>
        EmailDigests.Sha256Hex(
            string.Join(
                '\n',
                "email.v1",
                Subject,
                Body,
                string.Join(',', Media.Select(media => media.Digest).Order(StringComparer.Ordinal)),
                SenderIdentityRef,
                From,
                RecipientSetDigest
            )
        );

    public string SenderDomain => From[(From.LastIndexOf('@') + 1)..];

    public static bool IsValidReference(string? value) =>
        value is not null && ReferencePattern().IsMatch(value);

    /// <summary>Reads the rendering; the second value is the refusal code when it cannot be read.</summary>
    public static (EmailRendering? Rendering, string? Code) Parse(JsonElement element)
    {
        try
        {
            return ParseCore(element);
        }
        catch (Exception exception)
            when (exception is InvalidOperationException or FormatException or JsonException)
        {
            return Invalid;
        }
    }

    private static (EmailRendering?, string?) ParseCore(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Object)
            return Invalid;
        var subject = Text(element, "subject");
        var body = Text(element, "body");
        var sender = Text(element, "senderIdentityRef");
        var from = Text(element, "from");
        var purpose = Text(element, "purpose") ?? EmailPurposes.Marketing;
        if (
            string.IsNullOrWhiteSpace(subject)
            || subject.Length > MaxSubject
            || string.IsNullOrWhiteSpace(body)
            || body.Length > MaxBody
            || !IsValidReference(sender)
            || from is null
            || !AddressPattern().IsMatch(from)
            || !EmailPurposes.IsKnown(purpose)
        )
            return Invalid;

        var media = new List<EmailMedia>();
        if (element.TryGetProperty("media", out var mediaValue))
        {
            if (mediaValue.ValueKind != JsonValueKind.Array)
                return Invalid;
            foreach (var item in mediaValue.EnumerateArray())
            {
                var reference = Text(item, "ref");
                var digest = Text(item, "digest");
                if (!IsValidReference(reference) || string.IsNullOrWhiteSpace(digest))
                    return Invalid;
                media.Add(new EmailMedia(reference!, digest));
            }
        }

        var recipients = new List<string>();
        if (
            !element.TryGetProperty("recipients", out var recipientValue)
            || recipientValue.ValueKind != JsonValueKind.Array
        )
            return Invalid;
        foreach (var item in recipientValue.EnumerateArray())
        {
            var contact = item.ValueKind == JsonValueKind.String ? item.GetString() : null;
            if (!IsValidReference(contact) || recipients.Contains(contact!, StringComparer.Ordinal))
                return Invalid;
            recipients.Add(contact!);
        }
        var setDigest = Text(element, "recipientSetDigest");
        if (recipients.Count == 0 || string.IsNullOrWhiteSpace(setDigest))
            return Invalid;

        if (
            !element.TryGetProperty("sendWindow", out var windowValue)
            || !TryTime(windowValue, "start", out var start)
            || !TryTime(windowValue, "end", out var end)
            || end <= start
        )
            return Invalid;

        EmailRecipientRef? recipient = null;
        if (element.TryGetProperty("recipient", out var recipientNode))
        {
            var contact = Text(recipientNode, "contactId");
            var hash = Text(recipientNode, "addressHash");
            var domain = Text(recipientNode, "domain");
            if (!IsValidReference(contact) || hash is null || domain is null)
                return Invalid;
            recipient = new EmailRecipientRef(contact!, hash, domain);
        }

        var sequence =
            element.TryGetProperty("sequencePlan", out var sequenceValue)
            && sequenceValue.ValueKind == JsonValueKind.True;
        return (
            new EmailRendering(
                subject,
                body,
                media,
                sender!,
                from,
                purpose,
                recipients,
                setDigest,
                new EmailSendWindow(start, end),
                Text(element, "offerRef"),
                sequence,
                recipient
            ),
            null
        );
    }

    /// <summary>The same rendering with the recipient of one call added; nothing else in it changes.</summary>
    public static JsonElement WithRecipient(JsonElement rendering, EmailRecipientRef recipient)
    {
        var node = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        foreach (var property in rendering.EnumerateObject())
            if (property.Name != "recipient")
                node[property.Name] = property.Value.Clone();
        node["recipient"] = JsonSerializer.SerializeToElement(
            new
            {
                contactId = recipient.ContactId,
                addressHash = recipient.AddressHash,
                domain = recipient.Domain,
            }
        );
        return JsonSerializer.SerializeToElement(node);
    }

    private static string? Text(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object
        && element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static bool TryTime(JsonElement element, string name, out DateTimeOffset value)
    {
        value = default;
        return Text(element, name) is { } text
            && DateTimeOffset.TryParse(
                text,
                CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal,
                out value
            );
    }
}

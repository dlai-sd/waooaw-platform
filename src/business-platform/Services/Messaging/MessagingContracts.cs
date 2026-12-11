// Implements: architecture/reference/components/dma-executors-pack.md §7.3, §7.5, §7.6, §7.11 (WC219-R037, WC219-R038, WC219-R040, WC219-R043, WC219-R044)
// Constitutional basis: C-023, C-041, C-048, C-049, C-059, C-062, C-063, ADR-053, ADR-068, ADR-069

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>The codes of the messaging executor beyond the shared set (executors pack section 7.3). A code names a rule, never a secret.</summary>
public static class MessagingCodes
{
    public const string CommentNotReplyable = "COMMENT_NOT_REPLYABLE";
    public const string CommentAlreadyReplied = "COMMENT_ALREADY_REPLIED";
    public const string PrivateReplyAlreadySent = "PRIVATE_REPLY_ALREADY_SENT";
    public const string ContentRejected = "content_rejected";
    public const string ThreadMuted = "thread_muted";
    public const string TakeoverRequired = "takeover_required";
    public const string ApparentMinor = "APPARENT_MINOR";
    public const string WindowClosed = "window_closed";
    public const string ConsentMissing = "consent_missing";
    public const string Suppressed = "SUPPRESSED";
    public const string OwnNumberNotAllowed = "OWN_NUMBER_NOT_ALLOWED";
    public const string TemplateNotApproved = "TEMPLATE_NOT_APPROVED";
    public const string PriceUnknown = "price_unknown";
    public const string StandingRuleRefused = "STANDING_RULE_REFUSED";
    public const string SystemActorRefused = "SYSTEM_ACTOR_REFUSED";
    public const string RuleSetIncomplete = "rule_set_incomplete";
    public const string TargetUnavailable = "target_unavailable";
    public const string ThreadUnavailable = "contact_thread_unavailable";
    public const string ContactMissing = "contact_missing";
    public const string RequestInFlight = "REQUEST_IN_FLIGHT";
}

public static class MessagingChannels
{
    public const string Instagram = "instagram";
    public const string Facebook = "facebook";
    public const string WhatsApp = "whatsapp";
}

/// <summary>The purpose of a message as the policy checks read it. Mixed content is <see cref="Marketing"/> (ADR-053 decision 8).</summary>
public static class MessagingPurposes
{
    public const string Reply = "reply";
    public const string Marketing = "marketing";
    public const string Reminder = "reminder";
}

public static class TemplateCategories
{
    public const string Utility = "UTILITY";
    public const string Marketing = "MARKETING";
}

/// <summary>The cost units of a WhatsApp send (ADR-066 decision 7; executors pack 7.9). No amount is named here: the Thread Catalog owns it.</summary>
public static class MessagingUnits
{
    public const string TemplateUtility = "whatsapp.template_utility";
    public const string TemplateMarketing = "whatsapp.template_marketing";
    public const string ServiceReply = "whatsapp.service_reply";
}

/// <summary>The states of the read-only <c>message.get_status</c>. Provider acceptance, delivery and read never rewrite the intent state (ADR-053 decision 7).</summary>
public static class MessageStatuses
{
    public const string Processing = "PROCESSING";
    public const string Published = "PUBLISHED";
    public const string Failed = "FAILED";
    public const string NotFoundUnproven = "NOT_FOUND_UNPROVEN";
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";
}

/// <summary>The seven operations of E5, each admitted by name and effect class in <see cref="ExecutorOperations"/> (ADR-069 decision 1).</summary>
public static class MessagingOperations
{
    public static readonly IReadOnlyList<string> All =
    [
        ExecutorOperations.InstagramCommentReply,
        ExecutorOperations.FacebookCommentReply,
        ExecutorOperations.MetaPrivateReplySend,
        ExecutorOperations.InstagramDmReply,
        ExecutorOperations.FacebookMessengerReply,
        ExecutorOperations.WhatsAppSessionReply,
        ExecutorOperations.WhatsAppTemplateSend,
    ];

    public static bool Contains(string? operation) =>
        operation is not null && All.Contains(operation, StringComparer.Ordinal);

    public static bool IsComment(string operation) =>
        operation
            is ExecutorOperations.InstagramCommentReply
                or ExecutorOperations.FacebookCommentReply;

    public static bool IsWhatsApp(string operation) =>
        operation
            is ExecutorOperations.WhatsAppSessionReply
                or ExecutorOperations.WhatsAppTemplateSend;

    public static bool IsTemplate(string operation) =>
        operation == ExecutorOperations.WhatsAppTemplateSend;

    /// <summary>The channel an operation belongs to; <c>meta.private_reply.send</c> is both Instagram and Facebook, so the rendering says which.</summary>
    public static string? ChannelOf(string operation) =>
        operation switch
        {
            ExecutorOperations.InstagramCommentReply or ExecutorOperations.InstagramDmReply =>
                MessagingChannels.Instagram,
            ExecutorOperations.FacebookCommentReply or ExecutorOperations.FacebookMessengerReply =>
                MessagingChannels.Facebook,
            ExecutorOperations.WhatsAppSessionReply or ExecutorOperations.WhatsAppTemplateSend =>
                MessagingChannels.WhatsApp,
            _ => null,
        };

    public static string TargetKindOf(string operation) =>
        IsWhatsApp(operation) ? SandboxTargetKinds.Number : SandboxTargetKinds.Account;
}

/// <summary>An approved template with its variable values, exactly as the owner approved it (executors pack 7.3).</summary>
public sealed record MessagingTemplateRef(
    string Name,
    string Locale,
    IReadOnlyDictionary<string, string> Variables,
    string? OptInEvidenceRef
)
{
    public bool SameAs(MessagingTemplateRef? other) =>
        other is not null
        && string.Equals(Name, other.Name, StringComparison.Ordinal)
        && string.Equals(Locale, other.Locale, StringComparison.Ordinal)
        && string.Equals(OptInEvidenceRef, other.OptInEvidenceRef, StringComparison.Ordinal)
        && Variables.Count == other.Variables.Count
        && Variables.All(pair =>
            other.Variables.TryGetValue(pair.Key, out var value)
            && string.Equals(pair.Value, value, StringComparison.Ordinal)
        );
}

/// <summary>
/// The approved content of a message as the artifact digest covers it (pack 7.6 check 1): the contact, the channel, the one comment,
/// thread or contact it goes to, the exact text or the exact template with its variable values. A field of the wrong type makes the whole
/// request invalid, so nothing is guessed.
/// </summary>
public sealed partial record MessagingRendering(
    string? ContactRef,
    string? Channel,
    string? ThreadRef,
    string? CommentRef,
    string? Text,
    string? Purpose,
    string? EnquiryRef,
    string? Tag,
    MessagingTemplateRef? Template
)
{
    private const int MaxText = 4096;

    [GeneratedRegex("^[A-Za-z0-9_.:@+-]{1,128}$")]
    private static partial Regex RefPattern();

    public static bool IsRef(string? value) => value is not null && RefPattern().IsMatch(value);

    public static MessagingRendering? TryParse(JsonElement rendering)
    {
        if (rendering.ValueKind != JsonValueKind.Object)
            return null;
        try
        {
            MessagingTemplateRef? template = null;
            if (
                rendering.TryGetProperty("template", out var node)
                && node.ValueKind == JsonValueKind.Object
            )
            {
                var variables = new SortedDictionary<string, string>(StringComparer.Ordinal);
                if (
                    node.TryGetProperty("variables", out var values)
                    && values.ValueKind == JsonValueKind.Object
                )
                    foreach (var value in values.EnumerateObject())
                        variables[value.Name] = value.Value.GetString() ?? string.Empty;
                template = new MessagingTemplateRef(
                    Str(node, "name") ?? string.Empty,
                    Str(node, "locale") ?? string.Empty,
                    variables,
                    Str(node, "optInEvidenceRef")
                );
            }
            return new MessagingRendering(
                Str(rendering, "contactRef"),
                Str(rendering, "channel"),
                Str(rendering, "threadRef"),
                Str(rendering, "commentRef"),
                Str(rendering, "text"),
                Str(rendering, "purpose"),
                Str(rendering, "enquiryRef"),
                Str(rendering, "tag"),
                template
            );
        }
        catch (Exception exception) when (exception is InvalidOperationException or FormatException)
        {
            return null;
        }
    }

    private static string? Str(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind != JsonValueKind.Null
            ? value.GetString()
            : null;

    /// <summary>The one comment, thread or contact the operation answers; the executor never reads another.</summary>
    public string? TargetOf(string operation) =>
        operation switch
        {
            ExecutorOperations.InstagramCommentReply
            or ExecutorOperations.FacebookCommentReply
            or ExecutorOperations.MetaPrivateReplySend => CommentRef,
            ExecutorOperations.WhatsAppTemplateSend => ContactRef,
            _ => ThreadRef,
        };

    public string EffectivePurpose => Purpose ?? MessagingPurposes.Reply;

    /// <summary>The structure every request needs before any check reads it: the references are plain ids and the text is bounded.</summary>
    public bool IsWellFormed(string operation)
    {
        if (
            MessagingOperations.ChannelOf(operation) is { } channel
            && !string.Equals(Channel, channel, StringComparison.Ordinal)
        )
            return false;
        if (
            operation == ExecutorOperations.MetaPrivateReplySend
            && Channel is not (MessagingChannels.Instagram or MessagingChannels.Facebook)
        )
            return false;
        return IsRef(TargetOf(operation))
            && (ContactRef is null || IsRef(ContactRef))
            && ContentWellFormed(operation);
    }

    private bool ContentWellFormed(string operation)
    {
        if (MessagingOperations.IsTemplate(operation))
            return Template is { } template
                && IsRef(template.Name)
                && template.Locale.Length is > 0 and <= 16
                && template.Variables.Keys.All(IsRef);
        return !string.IsNullOrWhiteSpace(Text) && Text.Length <= MaxText;
    }

    /// <summary>A stable digest of what is sent, the text or the template with its values; the provider read matches a reply by it.</summary>
    public string ContentDigest()
    {
        var content = Template is { } template
            ? $"template|{template.Name}|{template.Locale}|"
                + string.Join(
                    ";",
                    template
                        .Variables.OrderBy(pair => pair.Key, StringComparer.Ordinal)
                        .Select(pair => $"{pair.Key}={pair.Value}")
                )
            : $"text|{Text}";
        return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(content)));
    }
}

/// <summary>Builds the approved content as the artifact would carry it. Used by the proposal route that produces the item and by tests.</summary>
public static class MessagingRenderings
{
    public static JsonElement Render(
        string channel,
        string? contactRef,
        string? threadRef,
        string? commentRef,
        string? text,
        string purpose = MessagingPurposes.Reply,
        string? enquiryRef = null,
        string? tag = null,
        MessagingTemplateRef? template = null
    ) =>
        JsonSerializer.SerializeToElement(
            new
            {
                channel,
                contactRef,
                threadRef,
                commentRef,
                text,
                purpose,
                enquiryRef,
                tag,
                template = template is null
                    ? null
                    : new
                    {
                        name = template.Name,
                        locale = template.Locale,
                        variables = template.Variables,
                        optInEvidenceRef = template.OptInEvidenceRef,
                    },
            }
        );
}

/// <summary>
/// The key of one reply: <c>(thread or comment reference, artifact digest)</c> (pack 7.5). One approved digest is one reply, so the same
/// request again finds the first receipt and a different digest to the same target is a different request.
/// </summary>
public static class MessagingIdempotency
{
    public static string KeyFor(string operation, string targetRef, string artifactDigest) =>
        $"msg|{Hash($"{operation}|{targetRef}|{artifactDigest}")}";

    /// <summary>
    /// One claim per target and class of send: a comment carries one reply of ours, and a comment gets one private reply. The attempt number
    /// makes each try an atomic insert of its own, so a failed send frees the target for the next try and two requests never share one.
    /// </summary>
    public static string ClaimKey(string operation, string targetRef, int attempt) =>
        operation switch
        {
            ExecutorOperations.MetaPrivateReplySend =>
                $"msg-claim|private|{Hash(targetRef)}|{attempt}",
            ExecutorOperations.InstagramCommentReply or ExecutorOperations.FacebookCommentReply =>
                $"msg-claim|comment|{Hash(targetRef)}|{attempt}",
            _ => string.Empty,
        };

    public static string ClaimDigest(string targetRef) => Hash($"claim|{targetRef}");

    // The keys are stored in a bounded column, so a long reference is kept as its digest.
    private static string Hash(string value) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
}

/// <summary>The result of an E5 operation: the shared receipt plus the opaque reference a caller may show. Nothing here is a secret.</summary>
public sealed record MessagingExecutorResult(
    ExecutorReceipt Receipt,
    string? MessageRef,
    bool OfferTemplate,
    int QueuedCancelled
)
{
    public bool Succeeded => Receipt.State == PublicationStates.Published;

    public string? Code => Receipt.Code;

    public static MessagingExecutorResult Refused(
        string code,
        bool offerTemplate = false,
        int cancelled = 0
    ) =>
        new(
            new ExecutorReceipt(PublicationStates.Blocked, null, null, null, null, code),
            null,
            offerTemplate,
            cancelled
        );
}

// Implements: architecture/reference/components/dma-executors-pack.md §2.2, §7.2, §7.3, §7.6, §7.7 (WC219-R037, WC219-R039, WC219-R046, WC219-R050)
// Constitutional basis: C-023, C-041, C-048, C-049, C-059, C-062, C-063, ADR-068, ADR-069

using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>What a provider send names: the confirmed account or number, the one target, the exact text, and the intent reference it was made for. No credential is passed: custody finds it.</summary>
public sealed record MessagingSendCall(
    Guid TenantId,
    Guid RelationshipId,
    string AccountRef,
    string TargetRef,
    string Text,
    string IntentReference
);

/// <summary>An approved template send: the number, the contact, the template with its variable values.</summary>
public sealed record WhatsAppTemplateCall(
    Guid TenantId,
    Guid RelationshipId,
    string NumberRef,
    string ContactRef,
    string TemplateName,
    string Locale,
    IReadOnlyDictionary<string, string> Variables,
    string Category,
    string IntentReference
);

/// <summary>The provider read a reconciliation makes first: any reply of ours of this operation's kind on one target.</summary>
public sealed record MessagingFindCall(
    Guid TenantId,
    Guid RelationshipId,
    string AccountRef,
    string TargetRef,
    string Operation
);

public static class ProviderMessageStates
{
    public const string Accepted = "ACCEPTED";
    public const string Processing = "PROCESSING";
    public const string Failed = "FAILED";
}

/// <summary>An opaque provider reference and the provider's own state. <c>ContentDigest</c> lets the executor tell its own reply from another.</summary>
public sealed record MessagingProviderMessage(
    string ProviderRef,
    string State,
    string? ContentDigest,
    DateTimeOffset? At
);

/// <summary>The provider refused the request outright, so nothing was sent. A timeout or any other failure is not a refusal: the outcome is unknown.</summary>
public sealed class MessagingProviderRejectedException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public sealed class MessagingProviderTimeoutException() : Exception("MESSAGING_PROVIDER_TIMEOUT");

public sealed class MessagingNotConfiguredException() : Exception(PublicationCodes.NotConfigured);

/// <summary>
/// The Instagram and Facebook half of E5. Custody is behind it: the client finds the connection itself, so no member takes or returns a
/// key, a token or a webhook secret. Every member takes the engine clearance first, so none runs outside the executor path (WC219-R037).
/// <see cref="Mode"/> is <c>TEST</c> or <c>LIVE</c>, or <c>NONE</c> when nothing is connected.
/// </summary>
public interface IMetaMessagingClient
{
    string Mode { get; }

    Task<MessagingProviderMessage> ReplyToCommentAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    );

    Task<MessagingProviderMessage> SendPrivateReplyAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    );

    Task<MessagingProviderMessage> ReplyToMessageAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    );

    /// <summary>Any reply of ours on the comment or thread; null means the provider shows none (not proven absent).</summary>
    Task<MessagingProviderMessage?> FindOurReplyAsync(
        ExecutorClearance clearance,
        MessagingFindCall call,
        CancellationToken ct
    );
}

/// <summary>The business-owned WhatsApp half of E5. It stays on a fake channel until the transport decision (D-MSG-1).</summary>
public interface IWhatsAppBusinessClient
{
    string Mode { get; }

    Task<MessagingProviderMessage> SendSessionReplyAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    );

    Task<MessagingProviderMessage> SendTemplateAsync(
        ExecutorClearance clearance,
        WhatsAppTemplateCall call,
        CancellationToken ct
    );

    Task<MessagingProviderMessage?> FindOurReplyAsync(
        ExecutorClearance clearance,
        MessagingFindCall call,
        CancellationToken ct
    );
}

/// <summary>Until a transport is decided and connected, every call fails closed and the mode is <c>NONE</c>.</summary>
public sealed class UnconfiguredMetaMessagingClient : IMetaMessagingClient
{
    public string Mode => "NONE";

    public Task<MessagingProviderMessage> ReplyToCommentAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    ) => Task.FromException<MessagingProviderMessage>(new MessagingNotConfiguredException());

    public Task<MessagingProviderMessage> SendPrivateReplyAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    ) => Task.FromException<MessagingProviderMessage>(new MessagingNotConfiguredException());

    public Task<MessagingProviderMessage> ReplyToMessageAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    ) => Task.FromException<MessagingProviderMessage>(new MessagingNotConfiguredException());

    public Task<MessagingProviderMessage?> FindOurReplyAsync(
        ExecutorClearance clearance,
        MessagingFindCall call,
        CancellationToken ct
    ) => Task.FromException<MessagingProviderMessage?>(new MessagingNotConfiguredException());
}

public sealed class UnconfiguredWhatsAppBusinessClient : IWhatsAppBusinessClient
{
    public string Mode => "NONE";

    public Task<MessagingProviderMessage> SendSessionReplyAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    ) => Task.FromException<MessagingProviderMessage>(new MessagingNotConfiguredException());

    public Task<MessagingProviderMessage> SendTemplateAsync(
        ExecutorClearance clearance,
        WhatsAppTemplateCall call,
        CancellationToken ct
    ) => Task.FromException<MessagingProviderMessage>(new MessagingNotConfiguredException());

    public Task<MessagingProviderMessage?> FindOurReplyAsync(
        ExecutorClearance clearance,
        MessagingFindCall call,
        CancellationToken ct
    ) => Task.FromException<MessagingProviderMessage?>(new MessagingNotConfiguredException());
}

/// <summary>
/// The family interface of E5 (executors pack 2.2, XD-1): the seven admitted operations and the read of a message status. Each executor
/// operation takes the shared <see cref="ExecutorRequest"/>, so it runs only after the pre-flight, and no member returns a credential.
/// </summary>
public interface IMessagingConnection
{
    Task<MessagingExecutorResult> ReplyToCommentAsync(
        ExecutorRequest request,
        CancellationToken ct
    );

    Task<MessagingExecutorResult> SendPrivateReplyAsync(
        ExecutorRequest request,
        CancellationToken ct
    );

    Task<MessagingExecutorResult> ReplyToMessageAsync(
        ExecutorRequest request,
        CancellationToken ct
    );

    Task<MessagingExecutorResult> SendWhatsAppSessionReplyAsync(
        ExecutorRequest request,
        CancellationToken ct
    );

    Task<MessagingExecutorResult> SendWhatsAppTemplateAsync(
        ExecutorRequest request,
        CancellationToken ct
    );

    /// <summary>The read-only <c>message.get_status</c>: not an executor step, so it takes no request and reads only our own intent.</summary>
    Task<string> GetMessageStatusAsync(
        Guid tenantId,
        string operation,
        string targetRef,
        string artifactDigest,
        CancellationToken ct
    );
}

/// <summary>
/// What the owner approved, exactly: the operation, the channel, the confirmed account or number, the one comment, thread or contact and
/// the exact text or template (act 1 and act 2 of pack 7.7). Nothing approved reads as null.
/// </summary>
public sealed record MessagingApproval(
    string ArtifactDigest,
    string Operation,
    string Channel,
    string AccountRef,
    string TargetRef,
    string? Text,
    MessagingTemplateRef? Template,
    bool OwnerActsRecorded,
    bool ViaStandingRule,
    bool SystemActorRecordedAct
);

public interface IMessagingApprovalReader
{
    Task<MessagingApproval?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    );
}

public sealed class UnconfiguredMessagingApprovalReader : IMessagingApprovalReader
{
    public Task<MessagingApproval?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) => Task.FromResult<MessagingApproval?>(null);
}

/// <summary>
/// The facts about one comment, thread or contact that only the inbox knows (pack J): whether a comment can still be replied to, when it
/// was made, whether its private reply has gone, whether the owner muted the thread, whether the inbound text belongs to a takeover class
/// and whether the sender looks like a minor. It holds no inbound text.
/// </summary>
public sealed record MessagingTargetFacts(
    bool Replyable,
    DateTimeOffset? CommentedAt,
    bool PrivateReplySent,
    bool ThreadMuted,
    string? TakeoverClass,
    bool ApparentMinor,
    string? ContactRef
);

public interface IMessagingTargetReader
{
    /// <summary>Null means the inbox cannot answer; the executor then sends nothing.</summary>
    Task<MessagingTargetFacts?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string channel,
        string operation,
        string targetRef,
        CancellationToken ct
    );
}

public sealed class UnavailableMessagingTargetReader : IMessagingTargetReader
{
    public Task<MessagingTargetFacts?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string channel,
        string operation,
        string targetRef,
        CancellationToken ct
    ) => Task.FromResult<MessagingTargetFacts?>(null);
}

/// <summary>A template the owner approved: its name, locale, the variables it takes, the purpose and category, and whether its content promotes anything.</summary>
public sealed record ApprovedMessagingTemplate(
    string Name,
    string Locale,
    IReadOnlyList<string> Variables,
    string Purpose,
    string Category,
    bool ContainsPromotion,
    bool Approved
)
{
    /// <summary>Mixed content is classified marketing (ADR-053 decision 8).</summary>
    public bool IsMarketing =>
        ContainsPromotion
        || string.Equals(Category, TemplateCategories.Marketing, StringComparison.Ordinal)
        || string.Equals(Purpose, MessagingPurposes.Marketing, StringComparison.Ordinal);
}

public interface IMessagingTemplateRegistry
{
    Task<ApprovedMessagingTemplate?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        string locale,
        CancellationToken ct
    );
}

public sealed class UnconfiguredMessagingTemplateRegistry : IMessagingTemplateRegistry
{
    public Task<ApprovedMessagingTemplate?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        string locale,
        CancellationToken ct
    ) => Task.FromResult<ApprovedMessagingTemplate?>(null);
}

public static class MessagingConnectionStates
{
    public const string Ready = "READY";
    public const string NeedsConnection = "NEEDS_CONNECTION";
    public const string NeedsRepair = "NEEDS_REPAIR";
    public const string ScopeMissing = "SCOPE_MISSING";
}

/// <summary>Connector readiness for check 4: <c>BusinessOwned</c> is true only for a number the business owns; <c>SenderNumberRef</c> is the opaque number the connection sends from.</summary>
public sealed record MessagingConnectionFacts(
    string State,
    bool BusinessOwned,
    string? SenderNumberRef
);

public interface IMessagingConnectionReadiness
{
    Task<MessagingConnectionFacts> GetFactsAsync(
        Guid tenantId,
        Guid relationshipId,
        string channel,
        string accountRef,
        string operation,
        CancellationToken ct
    );
}

public sealed class UnconfiguredMessagingConnectionReadiness : IMessagingConnectionReadiness
{
    public Task<MessagingConnectionFacts> GetFactsAsync(
        Guid tenantId,
        Guid relationshipId,
        string channel,
        string accountRef,
        string operation,
        CancellationToken ct
    ) =>
        Task.FromResult(
            new MessagingConnectionFacts(MessagingConnectionStates.NeedsConnection, false, null)
        );
}

/// <summary>Whether a number is one of WAOOAW's own environment numbers, which are never an end-customer channel (ADR-068 decision 3). Null means unknown, and the executor then refuses.</summary>
public interface IEnvironmentNumberDirectory
{
    Task<bool?> IsEnvironmentNumberAsync(string numberRef, CancellationToken ct);
}

public sealed class UnconfiguredEnvironmentNumberDirectory : IEnvironmentNumberDirectory
{
    public Task<bool?> IsEnvironmentNumberAsync(string numberRef, CancellationToken ct) =>
        Task.FromResult<bool?>(null);
}

/// <summary>
/// Reads the environment's own sender number from the existing owner-channel sender binding, so the same number can never be offered as
/// a business's customer channel. It reads only identifiers; the credential behind the binding is never touched.
/// </summary>
public sealed class SenderBindingEnvironmentNumbers(IWhatsAppWebhookCredentials binding)
    : IEnvironmentNumberDirectory
{
    public async Task<bool?> IsEnvironmentNumberAsync(string numberRef, CancellationToken ct)
    {
        try
        {
            var sender = await binding.ReadSenderBindingAsync(ct);
            return string.Equals(sender.PhoneNumberId, numberRef, StringComparison.Ordinal)
                || string.Equals(sender.WabaId, numberRef, StringComparison.Ordinal);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return null;
        }
    }
}

/// <summary>The published rule set the dynamic checks read (windows, send windows, caps, disclosure markers). Null means none is available.</summary>
public interface IMessagingRuleSetSource
{
    Task<PolicyRuleSet?> ReadAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

public sealed class UnavailableMessagingRuleSetSource : IMessagingRuleSetSource
{
    public Task<PolicyRuleSet?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult<PolicyRuleSet?>(null);
}

public sealed class PolicyMessagingRuleSetSource(RuleSetRepository rules) : IMessagingRuleSetSource
{
    public async Task<PolicyRuleSet?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        try
        {
            return await rules.GetPublishedAsync(tenantId, relationshipId, ct);
        }
        catch (Exception exception)
            when (exception is RuleSetRefusedException or InvalidOperationException)
        {
            return null;
        }
    }
}

/// <summary>Cancels the queued marketing sends of one contact locally, with no provider call; returns how many were cancelled (WC219-R042).</summary>
public interface IQueuedMessageCanceller
{
    Task<int> CancelMarketingAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactRef,
        CancellationToken ct
    );
}

public sealed class NoQueuedMessages : IQueuedMessageCanceller
{
    public Task<int> CancelMarketingAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactRef,
        CancellationToken ct
    ) => Task.FromResult(0);
}

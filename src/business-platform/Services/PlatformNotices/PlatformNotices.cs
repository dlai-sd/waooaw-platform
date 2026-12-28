// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.9 (WC229-R051; CT-K03), ADR-074 Amendment 1 decisions 1 and 4
// Constitutional basis: C-049, C-059, C-063, C-088

using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services.PlatformNotices;

/// <summary>The closed set of notices the platform itself writes to an owner. A new notice is a new row in <see cref="PlatformNoticeCatalogue"/>, not new code.</summary>
public static class PlatformNoticeKinds
{
    /// <summary>The conversation allowance and the continuity reserve are both spent (CT-K03).</summary>
    public const string AllowanceExhausted = "ALLOWANCE_EXHAUSTED";

    /// <summary>The conversation allowance is spent and replies now come from the bounded continuity reserve (ADR-074 Amendment 1 decision 1).</summary>
    public const string ContinuityActive = "CONTINUITY_ACTIVE";

    /// <summary>The hire has ended at the customer's request (P6.6). Said once, when the relationship becomes Terminated.</summary>
    public const string HireEnded = "HIRE_ENDED";
}

/// <summary>One catalogue row: the fixed words, their version and the dialogue act. Composition is a lookup; nothing is generated.</summary>
public sealed record PlatformNoticeTemplate(
    string Kind,
    int Version,
    string DialogueAct,
    string Text
);

/// <summary>
/// The platform's own words. They name no profession, promise no date or amount, and use operational language (never capacity, unit or credit terms). The owner's
/// controls (opt-out, emergency stop, pause, resume, end the hire, approve, reject, status) are stated because they stay available whatever the allowance.
/// </summary>
public static class PlatformNoticeCatalogue
{
    private static readonly PlatformNoticeTemplate[] Templates =
    [
        new(
            PlatformNoticeKinds.AllowanceExhausted,
            2,
            "DISCLOSE_LIMITATION",
            "Your professional has used its conversation allowance for this period, so it cannot reply in conversation for now. You can still stop messages, "
                + "use the emergency stop, pause, resume or end the hire, approve or reject what is waiting for you, and check status at any time. To ask for help, use Ask for help in your account, or reply ESCALATE on WhatsApp. Conversation "
                + "resumes when the allowance renews."
        ),
        new(
            PlatformNoticeKinds.ContinuityActive,
            2,
            "DISCLOSE_LIMITATION",
            "Your professional has used its usual conversation allowance for this period. Until it renews, replies are shorter and limited to essential help. "
                + "Your controls and approvals are not affected, and you can ask for help in your account or by replying ESCALATE on WhatsApp."
        ),
        new(
            PlatformNoticeKinds.HireEnded,
            1,
            "INFORM",
            "Your hire has ended as you asked. Nothing new will be produced, scheduled or published, and posts that were scheduled will not go out."
        ),
    ];

    public static PlatformNoticeTemplate? Find(string kind) =>
        Templates.FirstOrDefault(template => template.Kind == kind);
}

public interface IPlatformNotices
{
    /// <summary>Writes the notice into the relationship's conversation once for the key. True when it is there (a replay of the same key is the same message).</summary>
    Task<bool> PostOnceAsync(
        Guid tenantId,
        Guid relationshipId,
        string kind,
        string onceKey,
        CancellationToken ct
    );
}

/// <summary>
/// A reusable, profession-neutral platform communication. Authorship is explicit (the message actor is SYSTEM); the words are a catalogue lookup with no model
/// call; it goes through the canonical conversation outbound contribution under the relationship's own active participant; the payload reference names the kind and
/// version, so each message is traceable to the catalogue row; the key is derived from the relationship, kind, version and once-key, so a repeat is the same
/// message. It reserves nothing and settles nothing: a notice never takes from the customer's professional capacity, and it books no cost because composing
/// fixed words has none.
/// </summary>
public sealed class PlatformNoticeService(
    ConversationOperationNotice conversation,
    ILogger<PlatformNoticeService> logger
) : IPlatformNotices
{
    public async Task<bool> PostOnceAsync(
        Guid tenantId,
        Guid relationshipId,
        string kind,
        string onceKey,
        CancellationToken ct
    )
    {
        if (
            PlatformNoticeCatalogue.Find(kind) is not { } template
            || string.IsNullOrWhiteSpace(onceKey)
        )
            return false;
        var key = AgentOperationService.Derive(
            relationshipId,
            "platform-notice",
            $"{template.Kind}:{template.Version}:{onceKey}"
        );
        var posted = await conversation.PostAsync(
            tenantId,
            relationshipId,
            template.Text,
            template.DialogueAct,
            key,
            $"platform-notice:{template.Kind}:v{template.Version}:{key:D}",
            ct
        );
        logger.LogInformation(
            "platform_notice kind={Kind} version={Version} relationship={RelationshipHash} posted={Posted}",
            template.Kind,
            template.Version,
            OperationMetrics.RefOf(relationshipId),
            posted
        );
        return posted;
    }
}

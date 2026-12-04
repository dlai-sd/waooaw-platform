// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R001, R002, R008
// Constitutional basis: C-023, C-048, C-059, C-063, ADR-052

using System.Security.Cryptography;
using System.Text;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// One plan item as a channel shows it. The number is the item's place among all of the relationship's plan nodes and
/// content, oldest first. Items are never deleted, so a number never moves and never names another item.
/// </summary>
public sealed record PlanSnapshotItem(
    int Number,
    Guid ItemId,
    string Kind,
    string Title,
    string Head,
    int VersionNo,
    string State,
    bool NeedsApproval,
    string UpdatedChannel
);

/// <summary>
/// What the agent and every channel read of the plan: readiness, what waits for the customer, what the customer last
/// approved and what the customer changed. It is bounded, carries heads and never credentials or sensitive items.
/// </summary>
public sealed record OperationPlanSnapshot(
    string SchemaVersion,
    string Version,
    bool Available,
    bool ProfileReady,
    bool Stopped,
    int WaitingCount,
    IReadOnlyList<PlanSnapshotItem> Waiting,
    IReadOnlyList<PlanSnapshotItem> Approved,
    IReadOnlyList<PlanSnapshotItem> CustomerEdits
)
{
    public static OperationPlanSnapshot Unavailable { get; } =
        new("1.0", "unavailable", false, false, false, 0, [], [], []);
}

/// <summary>What a channel needs to read the plan; the platform owns the state, a channel only shows it (WC196-R001).</summary>
public interface IPlanSnapshotSource
{
    Task<OperationPlanSnapshot> GetAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>The rules that turn items into the snapshot, kept pure so both channels and the agent share one reading.</summary>
public static class OperationPlanRules
{
    public const int WaitingLimit = 5;
    public const int ApprovedLimit = 5;
    public const int EditLimit = 5;
    public const int TitleLimit = 80;
    public const int HeadLimit = 120;
    public const string WhatsAppChannel = "WHATSAPP";
    public const string WebChannel = "WEB";

    private static readonly IReadOnlySet<string> Closed = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        OperationVocabulary.States.Approved,
        OperationVocabulary.States.Rejected,
        OperationVocabulary.States.Hidden,
        OperationVocabulary.States.Scheduled,
        OperationVocabulary.States.Published,
        OperationVocabulary.States.PublishFailed,
    };

    public static bool IsPlanItem(OperationItem item) =>
        item.Kind is OperationVocabulary.Kinds.PlanNode or OperationVocabulary.Kinds.Content;

    /// <summary>A plan item the customer has not yet approved and has not turned down.</summary>
    public static bool IsWaiting(OperationItem item) =>
        IsPlanItem(item) && !item.IsApproved && !Closed.Contains(item.State);

    /// <summary>ADR-023: a content item is Tier 1 (phone identity); a month plan or campaign brief is Tier 2 (an explicit YES).</summary>
    public static int TierOf(OperationItem item) =>
        item.Kind == OperationVocabulary.Kinds.Content ? 1 : 2;

    public static IReadOnlyDictionary<Guid, int> Number(IEnumerable<OperationItem> items) =>
        items
            .Where(IsPlanItem)
            .OrderBy(item => item.CreatedAt)
            .ThenBy(item => item.ItemId)
            .Select((item, index) => (item.ItemId, Number: index + 1))
            .ToDictionary(pair => pair.ItemId, pair => pair.Number);

    /// <summary>The evidence actor of a decision: the participant, the channel and, for WhatsApp, the provider message.</summary>
    public static string Actor(Guid participantId, string channel, string? providerMessageId)
    {
        if (channel != WhatsAppChannel)
            return participantId.ToString("D");
        var prefix = $"{participantId:D}|{WhatsAppChannel}|";
        var reference = string.IsNullOrWhiteSpace(providerMessageId) ? "-" : providerMessageId;
        if (prefix.Length + reference.Length > 128)
            reference = Convert.ToHexStringLower(
                SHA256.HashData(Encoding.UTF8.GetBytes(reference))
            )[..32];
        return prefix + reference;
    }

    public static string ChannelOf(string updatedBy)
    {
        var parts = updatedBy.Split('|');
        return parts.Length >= 2 && parts[1] == WhatsAppChannel ? WhatsAppChannel : WebChannel;
    }

    public static string Clip(string? text, int limit)
    {
        var value = (text ?? string.Empty).Replace('\n', ' ').Trim();
        return value.Length <= limit ? value : value[..Math.Max(0, limit - 1)].TrimEnd() + "…";
    }

    public static OperationPlanSnapshot Build(
        IReadOnlyList<OperationItem> items,
        bool profileReady,
        bool stopped
    )
    {
        var numbers = Number(items);
        PlanSnapshotItem Show(OperationItem item) =>
            new(
                numbers[item.ItemId],
                item.ItemId,
                item.Kind,
                Clip(item.Title, TitleLimit),
                Clip(item.Body, HeadLimit),
                item.VersionNo,
                item.State,
                IsWaiting(item),
                ChannelOf(item.UpdatedBy)
            );

        var waiting = items
            .Where(IsWaiting)
            .OrderBy(item => item.StartDate ?? DateOnly.MaxValue)
            .ThenBy(item => numbers[item.ItemId])
            .ToArray();
        var approved = items
            .Where(item => IsPlanItem(item) && item.IsApproved)
            .OrderByDescending(item => item.UpdatedAt)
            .Take(ApprovedLimit)
            .Select(Show)
            .ToArray();
        var edits = items
            .Where(item =>
                IsPlanItem(item)
                && item.AuthorState == OperationVocabulary.AuthorStates.CustomerEdited
            )
            .OrderByDescending(item => item.UpdatedAt)
            .Take(EditLimit)
            .Select(Show)
            .ToArray();
        var next = waiting.Take(WaitingLimit).Select(Show).ToArray();
        var digest = Convert.ToHexStringLower(
            SHA256.HashData(
                Encoding.UTF8.GetBytes(
                    string.Join(
                        '|',
                        items
                            .Where(IsPlanItem)
                            .OrderBy(item => numbers[item.ItemId])
                            .Select(item =>
                                $"{item.ItemId:N}:{item.VersionNo}:{item.ApprovedVersionNo}:{item.State}"
                            )
                            .Append(profileReady ? "ready" : "open")
                            .Append(stopped ? "stopped" : "live")
                    )
                )
            )
        )[..16];
        return new OperationPlanSnapshot(
            "1.0",
            digest,
            true,
            profileReady,
            stopped,
            waiting.Length,
            next,
            approved,
            edits
        );
    }
}

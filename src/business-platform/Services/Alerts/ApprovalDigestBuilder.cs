// Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §5 N2 (WC213-R050, WC213-R055)
// Constitutional basis: C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Alerts;

public sealed record ApprovalDigestItem(Guid ItemId, string Kind, string Title);

public sealed record ApprovalDigest(
    int Count,
    int EstimatedMinutes,
    string Period,
    AlertBody Body,
    IReadOnlyList<ApprovalDigestItem> Items
);

/// <summary>The things waiting for the owner's approval, read from Business Platform's own records, never from the producer.</summary>
public interface IApprovalDigestSource
{
    Task<IReadOnlyList<ApprovalDigestItem>> ListWaitingAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );
}

/// <summary>The owner's language, from her profile. Unknown means English; nothing here guesses.</summary>
public interface IOwnerLanguageSource
{
    Task<string?> GetAsync(
        Guid tenantId,
        Guid? relationshipId,
        CancellationToken cancellationToken
    );
}

public sealed class UnknownOwnerLanguageSource : IOwnerLanguageSource
{
    public Task<string?> GetAsync(
        Guid tenantId,
        Guid? relationshipId,
        CancellationToken cancellationToken
    ) => Task.FromResult<string?>(null);
}

/// <summary>The proposed artifacts of a relationship are the items waiting for her decision.</summary>
public sealed class ArtifactApprovalDigestSource(RealWorkArtifactService artifacts)
    : IApprovalDigestSource
{
    public Task<IReadOnlyList<ApprovalDigestItem>> ListWaitingAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) =>
        Task.FromResult<IReadOnlyList<ApprovalDigestItem>>(
            artifacts
                .List(tenantId, relationshipId)
                .Where(item => item.Status == ArtifactStatus.Proposed)
                .Select(item => new ApprovalDigestItem(
                    item.ArtifactId,
                    item.ArtifactType,
                    item.PlainLanguageSummary
                ))
                .ToArray()
        );
}

/// <summary>
/// Builds the one digest for a relationship and a day from the items that wait. It names counts and titles only; a title that
/// belongs to a message to or from a customer is replaced by a generic phrase, so no customer text or contact detail can leave
/// through an alert (C-063).
/// </summary>
public sealed class ApprovalDigestBuilder(
    IApprovalDigestSource source,
    IOwnerLanguageSource languages
)
{
    private const int ItemsPerMinute = 3;

    private static readonly IReadOnlySet<string> CustomerMessageKinds = new HashSet<string>(
        ["MESSAGE_REPLY", "MESSAGE_OUTBOUND"],
        StringComparer.Ordinal
    );

    public static int EstimateMinutes(int count) =>
        count <= 0 ? 0 : (count + ItemsPerMinute - 1) / ItemsPerMinute;

    public async Task<ApprovalDigest?> BuildAsync(
        Guid tenantId,
        Guid relationshipId,
        string period,
        CancellationToken cancellationToken
    )
    {
        var waiting = await source.ListWaitingAsync(tenantId, relationshipId, cancellationToken);
        if (waiting.Count == 0)
            return null;
        var language = await languages.GetAsync(tenantId, relationshipId, cancellationToken);
        return Compose(waiting, period, language);
    }

    public static ApprovalDigest Compose(
        IReadOnlyList<ApprovalDigestItem> waiting,
        string period,
        string? language
    )
    {
        var (resolved, _) = AlertBodyComposer.Resolve(language);
        var minutes = EstimateMinutes(waiting.Count);
        var body = AlertBodyComposer.Compose(
            new AlertBodyInput(
                AlertSignals.ApprovalsWaiting,
                language,
                waiting.Count,
                minutes,
                waiting
                    .Select(item => new AlertBodyItem(TitleOf(item, resolved), item.ItemId))
                    .ToArray()
            )
        );
        return new ApprovalDigest(waiting.Count, minutes, period, body, waiting);
    }

    private static string TitleOf(ApprovalDigestItem item, string language) =>
        CustomerMessageKinds.Contains(item.Kind)
            ? language switch
            {
                AlertBodyComposer.Hindi => "ग्राहक संदेश",
                AlertBodyComposer.Marathi => "ग्राहक संदेश",
                _ => "a customer message",
            }
            : item.Title;
}

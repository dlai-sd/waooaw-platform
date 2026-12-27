// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (a corrected figure the owner was shown is disclosed with its reason)
// Constitutional basis: C-002, C-049, C-059, C-063

using System.Globalization;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>One correction the owner is owed: a figure they were shown has a governed successor. Built only from ledger records; nothing is invented.</summary>
public sealed record CorrectionDisclosure(
    string SuccessorReconciliationId,
    string OriginalReconciliationId,
    string Metric,
    string Unit,
    decimal Was,
    decimal Now,
    string Reason
);

/// <summary>Where a correction is told to the owner (an in-app notice or a message in the conversation). True only when it was really delivered.</summary>
public interface ICorrectionNoticeSink
{
    Task<bool> DeliverAsync(
        LedgerScope scope,
        CorrectionDisclosure correction,
        string body,
        string language,
        CancellationToken ct
    );
}

/// <summary>The words of a correction notice in the owner's language, in plain terms: what the figure was, what it is now, and why.</summary>
public static class CorrectionNotice
{
    public const int MaximumLength = 240;

    public static (string Text, string Language) Compose(CorrectionDisclosure correction, string? language)
    {
        var tag = (language ?? "en-IN").Trim().Split('-', '_')[0].ToLowerInvariant();
        var metric = correction.Metric.Replace('_', ' ');
        var unit = correction.Unit;
        var was = correction.Was.ToString("0.##", CultureInfo.InvariantCulture);
        var now = correction.Now.ToString("0.##", CultureInfo.InvariantCulture);
        string Build(string reason) =>
            tag switch
            {
                "hi" =>
                    $"पहले दिखाया गया एक आँकड़ा सुधारा गया है: {metric} {was} {unit} था, अब {now} {unit} है। कारण: {reason}",
                "mr" =>
                    $"आधी दाखवलेला एक आकडा दुरुस्त केला आहे: {metric} {was} {unit} होता, आता {now} {unit} आहे. कारण: {reason}",
                _ =>
                    $"A figure I showed you earlier has been corrected: {metric} was {was} {unit}, and is now {now} {unit}. Reason: {reason}",
            };
        var language1 = tag is "hi" or "mr" ? tag + "-IN" : "en-IN";
        var reason = string.Join(' ', correction.Reason.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries));
        var text = Build(reason);
        // The figures are never cut: only the reason is shortened, and a reason that cannot fit is cut at a word.
        while (text.Length > MaximumLength && reason.Length > 12)
        {
            var cut = reason[..Math.Max(12, reason.Length - 10)];
            var space = cut.LastIndexOf(' ');
            reason = (space > 8 ? cut[..space] : cut).TrimEnd() + "…";
            text = Build(reason);
        }
        return (text, language1);
    }
}

/// <summary>Tells the owner about the corrections they are owed, once each, through whatever sink is wired. With no sink nothing is delivered and nothing is marked told.</summary>
public sealed class CorrectionDisclosureService(
    ImprovementLedgerService ledger,
    ILedgerStore store,
    ICorrectionNoticeSink? sink = null
)
{
    public async Task<int> DeliverDueAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string? language,
        CancellationToken ct
    )
    {
        if (sink is null)
            return 0;
        var delivered = 0;
        foreach (var due in await ledger.CorrectionDisclosuresDueAsync(scope, requestedRelationshipId, ct))
        {
            var (text, tag) = CorrectionNotice.Compose(due, language);
            if (!await sink.DeliverAsync(scope, due, text, tag, ct))
                continue;
            if (await store.AddCorrectionDisclosedAsync(scope, due.SuccessorReconciliationId, ct))
                delivered++;
        }
        return delivered;
    }
}

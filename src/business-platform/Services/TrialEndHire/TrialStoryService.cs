// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.3 (WC220-R032)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

public sealed record ObservedItem(
    string Label,
    string? Summary,
    string EvidenceRef,
    DateTimeOffset AsOf
);

public sealed record PreparedItem(
    string Kind,
    string? Title,
    string EvidenceRef,
    DateTimeOffset AsOf
);

/// <summary>What the story is made from: records the platform already holds, each with its own evidence reference.</summary>
public sealed record StoryEvidence(
    IReadOnlyList<ObservedItem> Observed,
    IReadOnlyList<PreparedItem> Prepared,
    IReadOnlyList<string> NextStages
);

public interface IStoryEvidenceSource
{
    Task<StoryEvidence> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );
}

public sealed record StoryLine(string Kind, string Text, string EvidenceRef);

public sealed record StorySource(string Label, string AsOf, string EvidenceRef);

public sealed record TrialStory(
    string Phase,
    IReadOnlyList<StoryLine> Lines,
    IReadOnlyList<string> Next,
    IReadOnlyList<string> Limits,
    IReadOnlyList<StorySource> Sources
);

/// <summary>
/// The patterns a dark pattern would use (C-048, C-049): countdowns, scarcity or urgency, loss framing, invented social proof and
/// pre-ticked or buried choices. The story, the end alert and the hire step are scanned against it; a hit fails the test. This is the
/// pack 6 pressure-pattern list as data of the Business Platform; days left stay a plain truthful field, never copy.
/// </summary>
public static class TrialPressurePatterns
{
    public static readonly IReadOnlyList<string> Banned =
    [
        @"\blast chance\b",
        @"\bhurry\b",
        @"\bonly\b",
        @"\bact now\b",
        @"\bdon'?t miss\b",
        @"\bmiss out\b",
        @"\bbefore it'?s too late\b",
        @"\brunning out\b",
        @"\bending soon\b",
        @"\btoday only\b",
        @"\blimited (time|offer|spots|seats|stock)\b",
        @"\b(hours|minutes|seconds) left\b",
        @"\bcountdown\b",
        @"\bexpires? (in|today|tonight|soon)\b",
        @"\byou will lose\b",
        @"\byou'?ll lose\b",
        @"\blose (access|everything|your)\b",
        @"\b(thousands|hundreds|millions) of (owners|businesses|people)\b",
        @"\beveryone (is|has)\b",
        @"\bpre-?ticked\b",
    ];

    private static readonly Regex[] Compiled = Banned
        .Select(pattern => new Regex(
            pattern,
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant
        ))
        .ToArray();

    /// <summary>The patterns found in the text; empty means the text holds no pressure pattern.</summary>
    public static IReadOnlyList<string> Scan(string text) =>
        Banned.Where((_, index) => Compiled[index].IsMatch(text)).ToArray();
}

/// <summary>
/// Builds the "what we did together" story deterministically from stored records, never from a new model claim. Every line carries the
/// evidence reference of the record it came from, and a line without one is refused (Evidence First). Words are in the shared-team voice
/// (I, we, our) and plain; limits are stated, not hidden.
/// </summary>
public static class TrialStoryBuilder
{
    public const int MaxSawLines = 6;
    public const int MaxPreparedLines = 4;
    public const int MaxNext = 3;

    public static readonly IReadOnlyList<string> PlainLimits =
    [
        "I read public pages and prepare drafts for us to look at; I do not publish, send or spend anything until you confirm that exact item.",
        "Nothing is charged until you hire me, and what you see here is what we did together in our trial.",
    ];

    public static TrialStory Build(StoryEvidence evidence, string phase)
    {
        var lines = new List<StoryLine>();
        lines.AddRange(
            evidence
                .Observed.Where(item => !string.IsNullOrWhiteSpace(item.EvidenceRef))
                .OrderByDescending(item => item.AsOf)
                .Take(MaxSawLines)
                .Select(item => new StoryLine(
                    "SAW",
                    string.IsNullOrWhiteSpace(item.Summary)
                        ? $"I read our {item.Label} and kept what it showed."
                        : $"I read our {item.Label} and noted: {Trim(item.Summary!)}",
                    item.EvidenceRef
                ))
        );
        lines.AddRange(
            evidence
                .Prepared.Where(item => !string.IsNullOrWhiteSpace(item.EvidenceRef))
                .OrderByDescending(item => item.AsOf)
                .Take(MaxPreparedLines)
                .Select(item => new StoryLine(
                    "PREPARED",
                    string.IsNullOrWhiteSpace(item.Title)
                        ? $"I prepared our {Humanize(item.Kind)} for us to read."
                        : $"I prepared {Trim(item.Title!)} for us to read.",
                    item.EvidenceRef
                ))
        );
        var next = evidence
            .NextStages.Where(stage => !string.IsNullOrWhiteSpace(stage))
            .Take(MaxNext)
            .Select(
                (stage, index) =>
                    index == 0
                        ? $"In our first month I would start with {Humanize(stage)} and watch the rest."
                        : $"After that I would work on {Humanize(stage)}."
            )
            .ToArray();
        var sources = evidence
            .Observed.Where(item => !string.IsNullOrWhiteSpace(item.EvidenceRef))
            .OrderByDescending(item => item.AsOf)
            .Take(MaxSawLines)
            .Select(item => new StorySource(
                Humanize(item.Label),
                item.AsOf.ToString("yyyy-MM-dd"),
                item.EvidenceRef
            ))
            .ToArray();
        return new TrialStory(phase, lines, next, PlainLimits, sources);
    }

    public static string Humanize(string value) =>
        value.Replace('_', ' ').Replace('.', ' ').Replace('-', ' ').Trim().ToLowerInvariant();

    private static string Trim(string value) =>
        value.Length <= 200 ? value.Trim() : value[..200].Trim();
}

/// <summary>Reuses the owner's context facts and the recorded output declarations of the trial relationship; nothing is written.</summary>
public sealed class StoreStoryEvidenceSource(
    IContextFactStore facts,
    IDbContextFactory<ConversationStoreDbContext> conversations,
    TimeProvider clock
) : IStoryEvidenceSource
{
    private const int LookBack = 100;

    public async Task<StoryEvidence> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var observed = (
            await facts.ListAsync(tenantId, relationshipId, clock.GetUtcNow(), cancellationToken)
        )
            .Where(fact => fact.Provenance == "OBSERVED")
            .Select(fact => new ObservedItem(
                TrialStoryBuilder.Humanize(fact.Key),
                SummaryOf(fact.Value),
                fact.EvidenceRef,
                fact.ObservedAt
            ))
            .ToArray();

        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var rows = await db
            .OutputDeclarations.AsNoTracking()
            .Where(row => row.TenantId == tenantId && row.RelationshipId == relationshipId)
            .OrderByDescending(row => row.DeclaredAt)
            .ThenByDescending(row => row.Sequence)
            .Take(LookBack)
            .ToListAsync(cancellationToken);
        var latest = rows.GroupBy(row => row.ComponentId, StringComparer.Ordinal)
            .Select(group => group.First())
            .ToArray();
        var prepared = latest
            .Where(row =>
                row.ComponentKind.Contains("PREVIEW", StringComparison.Ordinal)
                || row.ComponentKind.Contains("PLAN", StringComparison.Ordinal)
            )
            .Select(row => new PreparedItem(
                row.ComponentKind,
                DataString(row.DeclarationJson, "title"),
                row.OutputId,
                row.DeclaredAt
            ))
            .ToArray();
        var stages = latest
            .Where(row => row.ComponentKind == "PLAN_WITH_RANGE")
            .SelectMany(row => TrackStages(row.DeclarationJson))
            .ToArray();
        return new StoryEvidence(observed, prepared, stages);
    }

    private static string? SummaryOf(JsonElement value) =>
        value.ValueKind == JsonValueKind.Object
        && value.TryGetProperty("summary", out var summary)
        && summary.ValueKind == JsonValueKind.String
            ? summary.GetString()
            : null;

    private static string? DataString(string declarationJson, string name)
    {
        using var document = JsonDocument.Parse(declarationJson);
        return
            document.RootElement.TryGetProperty("data", out var data)
            && data.ValueKind == JsonValueKind.Object
            && data.TryGetProperty(name, out var value)
            && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
    }

    private static IEnumerable<string> TrackStages(string declarationJson)
    {
        using var document = JsonDocument.Parse(declarationJson);
        var stages = new List<string>();
        if (
            document.RootElement.TryGetProperty("data", out var data)
            && data.ValueKind == JsonValueKind.Object
            && data.TryGetProperty("tracks", out var tracks)
            && tracks.ValueKind == JsonValueKind.Array
        )
            foreach (var track in tracks.EnumerateArray())
                if (
                    track.ValueKind == JsonValueKind.Object
                    && track.TryGetProperty("stage", out var stage)
                    && stage.ValueKind == JsonValueKind.String
                    && stage.GetString() is { Length: > 0 } name
                )
                    stages.Add(name);
        return stages;
    }
}

public sealed record TrialStoryView(
    Guid RelationshipId,
    bool Available,
    string? Phase,
    TrialStory? Story,
    int? DaysLeft,
    DateTimeOffset? EndsAt,
    HireStepView HireStep
);

/// <summary>
/// Produces the story at about day 10 (billing reports 4 days or fewer left) and at the end of the trial. Before that it says it is not
/// ready, and it never invents a date: the days left and the end are billing's.
/// </summary>
public sealed class TrialStoryService(
    TrialStatusService status,
    IStoryEvidenceSource evidence,
    TrialFunnelService funnel
)
{
    public const int DayTenDaysLeft = 4;
    public const string PhaseDayTen = "DAY_10";
    public const string PhaseEnd = "END";

    public async Task<TrialStoryView?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var view = await status.GetAsync(tenantId, relationshipId, cancellationToken);
        if (view is null)
            return null;
        string? phase = view.Status switch
        {
            "EXPIRED" or "CONVERTED" => PhaseEnd,
            "ACTIVE" when view.DaysLeft is { } left && left <= DayTenDaysLeft => PhaseDayTen,
            _ => null,
        };
        if (phase is null)
            return new TrialStoryView(
                relationshipId,
                false,
                null,
                null,
                view.DaysLeft,
                view.EndsAt,
                view.HireStep
            );
        var story = TrialStoryBuilder.Build(
            await evidence.ReadAsync(tenantId, relationshipId, cancellationToken),
            phase
        );
        await funnel.TryRecordAsync("trial_story_shown", null, "TRIAL_ENDING", cancellationToken);
        if (view.HireStep.Offered)
            await funnel.TryRecordAsync("hire_step_shown", null, "TRIAL_ENDING", cancellationToken);
        return new TrialStoryView(
            relationshipId,
            true,
            phase,
            story,
            view.DaysLeft,
            view.EndsAt,
            view.HireStep
        );
    }
}

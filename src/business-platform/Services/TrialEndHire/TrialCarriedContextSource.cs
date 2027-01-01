// Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R005 (finding F9)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>
/// What a hire relationship carries from its trial, as the readers of the hire's decisions need it: which stored facts and lessons were carried,
/// where the trial's profiling stood, and the freshness rules applied when they are used. Nothing here is a copy; it is read from the link and
/// the carry records the conversion wrote.
/// </summary>
public sealed record CarriedContext(
    Guid TrialId,
    Guid TrialRelationshipId,
    DateTimeOffset LinkedAt,
    bool CarryFinished,
    IReadOnlySet<string> FactRefs,
    IReadOnlySet<string> LessonIds,
    IReadOnlyList<string> PreviewRefs,
    int FreshObservedDays,
    int ReconfirmSaidDays
);

/// <summary>How an entry carried from a trial is labelled when the hire's context is read.</summary>
public static class CarriedStates
{
    public const string FromTrial = "CARRIED_FROM_TRIAL";

    /// <summary>A told fact past the reconfirmation period: ask the owner to confirm it before relying on it.</summary>
    public const string Reconfirm = "CARRIED_RECONFIRM";

    /// <summary>A public observation past the freshness window: observe it again before relying on it.</summary>
    public const string Reobserve = "CARRIED_REOBSERVE";
}

/// <summary>The single read of carried understanding, used by the context read, the dispatch snapshot and the profiling gateway.</summary>
public interface ICarriedContextSource
{
    /// <summary>Null when the hire did not come from a trial. An unfinished carry-over is finished first (best effort) and the read serves what is in.</summary>
    Task<CarriedContext?> ForHireAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    );

    /// <summary>
    /// The profiling progress the trial reached, as the piece states the profiling skill already understands: a piece the owner told stays told, a
    /// public observation older than the freshness window is left out (it is observed again), and a change still waiting for the owner's decision is not
    /// consumed. Null when the hire did not come from a trial or the trial left no progress.
    /// </summary>
    Task<IReadOnlyDictionary<string, JsonElement>?> PieceStatesAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    );
}

public sealed class TrialCarriedContextSource(
    ITrialHireLinkStore links,
    ICarryOverStore carry,
    TrialHireLinkService linkService,
    IDbContextFactory<ConversationStoreDbContext> conversations,
    IConfiguration configuration,
    TimeProvider clock
) : ICarriedContextSource
{
    /// <summary>A carried fact the owner SAID that is older than this many days is served as needing the owner's confirmation. 0 (the default) leaves it off; the period is the Founder's to set.</summary>
    public const string ReconfirmSaidDaysKey = "TrialEndHire:CarriedSaidReconfirmDays";

    public async Task<CarriedContext?> ForHireAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        var link = await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken);
        if (link is null)
            return null;
        if (link.CarryCompletedAt is null)
        {
            try
            {
                await linkService.ResumeCarryOverAsync(
                    tenantId,
                    hireRelationshipId,
                    cancellationToken
                );
                link =
                    await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken)
                    ?? link;
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                // The link stays unfinished and the next read or sweep tries again; what is already carried is still served.
            }
        }
        var items = await carry.ListAsync(tenantId, hireRelationshipId, cancellationToken);
        return new CarriedContext(
            link.TrialId,
            link.TrialRelationshipId,
            link.LinkedAt,
            link.CarryCompletedAt is not null,
            items
                .Where(item => item.Kind == CarryOverKinds.Fact)
                .Select(item => item.SourceRef)
                .ToHashSet(StringComparer.Ordinal),
            items
                .Where(item => item.Kind == CarryOverKinds.Lesson)
                .Select(item => item.SourceRef)
                .ToHashSet(StringComparer.Ordinal),
            items
                .Where(item => item.Kind == CarryOverKinds.Preview)
                .Select(item => item.SourceRef)
                .ToArray(),
            FreshObservedDays(),
            (int)TrialEndHireSwitches.Number(configuration, ReconfirmSaidDaysKey, 0)
        );
    }

    public async Task<IReadOnlyDictionary<string, JsonElement>?> PieceStatesAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        var link = await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken);
        if (link is null)
            return null;
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var row = await db
            .OutputDeclarations.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.RelationshipId == link.TrialRelationshipId
                && value.PieceStatesJson != null
            )
            .OrderByDescending(value => value.DeclaredAt)
            .ThenByDescending(value => value.Sequence)
            .Select(value => new { value.PieceStatesJson, value.DeclaredAt })
            .FirstOrDefaultAsync(cancellationToken);
        if (row?.PieceStatesJson is null)
            return null;
        using var document = JsonDocument.Parse(row.PieceStatesJson);
        if (!OutputDeclarationShape.PieceStatesAreValid(document.RootElement))
            return null;
        var stale = row.DeclaredAt < clock.GetUtcNow().AddDays(-FreshObservedDays());
        var states = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        foreach (var piece in document.RootElement.EnumerateObject())
            if (Consumable(piece.Value, stale) is { } state)
                states[piece.Name] = state;
        return states.Count == 0 ? null : states;
    }

    private int FreshObservedDays() =>
        (int)
            TrialEndHireSwitches.Number(
                configuration,
                TrialHireLinkService.FreshObservedDaysKey,
                TrialHireLinkService.DefaultFreshObservedDays
            );

    private static JsonElement? Consumable(JsonElement state, bool stale)
    {
        if (state.ValueKind == JsonValueKind.String)
            return state.Clone();
        if (
            stale
            && state.TryGetProperty("basis", out var basis)
            && basis.ValueKind == JsonValueKind.String
            && basis.GetString() == "OBSERVED"
        )
            return null;
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            foreach (var property in state.EnumerateObject())
            {
                // A change still waiting for the owner's decision is not the owner's word; a question that was asked is asked again in the hire.
                if (property.Name is "pending" or "asked")
                    continue;
                property.WriteTo(writer);
            }
            writer.WriteEndObject();
        }
        using var copy = JsonDocument.Parse(stream.ToArray());
        return copy.RootElement.Clone();
    }
}

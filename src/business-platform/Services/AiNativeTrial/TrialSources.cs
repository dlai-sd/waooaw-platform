// Implements: architecture/reference/components/ai-native-trial-workspace-and-output-renderer-build-pack.md §6.2 (WC220-R067, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

using System.Globalization;
using System.Text.Json;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.TrialPlanner;

namespace Waooaw.BusinessPlatform.Services.AiNativeTrial;

/// <summary>One place the agent looks for the owner's business, and where it stands. <c>AsOf</c> is the date of the read or of the check; absent when not read.</summary>
public sealed record TrialSource(string SourceId, string Label, string State, DateTimeOffset? AsOf);

public static class TrialSourceStates
{
    public const string Read = "READ";
    public const string Connected = "CONNECTED";
    public const string Blocked = "BLOCKED";
    public const string NotRead = "NOT_READ";
    public const string Reading = "READING";
}

/// <summary>
/// The places the agent reads for any business, as generic words (sources.v1): the owner's website, Google page and video channel, and the nearby
/// businesses the owner confirmed. No domain word is written here. The identifiers are the ones the planner keeps its read state under.
/// </summary>
public static class TrialSourceCatalogue
{
    public const string StatePrefix = "source_state:";

    public static readonly IReadOnlyList<(string SourceId, string Label)> Sources =
    [
        ("site", "Our website"),
        ("google", "Our Google page"),
        ("youtube", "Our YouTube channel"),
        ("nearby", "Nearby businesses"),
    ];
}

/// <summary>
/// What the owner's board says about each source (WC220-R067): CONNECTED when the owner's own Google connection is usable, READ with its date from what
/// the planner kept, BLOCKED when the last read carried a refusal reason, otherwise NOT_READ. A failure to read any of it leaves the source NOT_READ and
/// never fails the answer. Nothing a source returned is read here: only the state, the date and the reason the planner kept.
/// </summary>
public sealed class TrialSourcesReader(
    ITrialPlannerStore? store = null,
    IGoogleProfileConnection? google = null,
    TimeProvider? clock = null
)
{
    public async Task<IReadOnlyList<TrialSource>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var connectedAt = await ConnectedAtAsync(tenantId, cancellationToken);
        var sources = new List<TrialSource>();
        foreach (var (sourceId, label) in TrialSourceCatalogue.Sources)
        {
            if (sourceId == "google" && connectedAt is { } at)
            {
                sources.Add(new TrialSource(sourceId, label, TrialSourceStates.Connected, at));
                continue;
            }
            sources.Add(
                await KeptAsync(tenantId, relationshipId, sourceId, label, cancellationToken)
            );
        }
        return sources;
    }

    /// <summary>The same test the planner's own Google read applies: a connection that is not revoked, not in need of repair and holds the business profile permission.</summary>
    public static bool IsUsable(GoogleConnectionFacts? facts) =>
        facts is not null
        && facts.Status
            is not (CustomerConnectionStatuses.Revoked or CustomerConnectionStatuses.NeedsRepair)
        && facts.Health != ConnectionHealth.NeedsRepair
        && facts.ScopeGroups.Contains(GoogleScopeGroups.BusinessProfile, StringComparer.Ordinal);

    private async Task<DateTimeOffset?> ConnectedAtAsync(
        Guid tenantId,
        CancellationToken cancellationToken
    )
    {
        if (google is null)
            return null;
        try
        {
            var facts = await google.GetFactsAsync(tenantId, cancellationToken);
            return IsUsable(facts)
                ? facts!.LastVerifiedAt ?? (clock ?? TimeProvider.System).GetUtcNow()
                : null;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return null;
        }
    }

    private async Task<TrialSource> KeptAsync(
        Guid tenantId,
        Guid relationshipId,
        string sourceId,
        string label,
        CancellationToken cancellationToken
    )
    {
        if (store is null)
            return new TrialSource(sourceId, label, TrialSourceStates.NotRead, null);
        try
        {
            var kept = await store.GetFactAsync(
                tenantId,
                relationshipId,
                TrialSourceCatalogue.StatePrefix + sourceId,
                cancellationToken
            );
            return Interpret(sourceId, label, kept);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return new TrialSource(sourceId, label, TrialSourceStates.NotRead, null);
        }
    }

    /// <summary>A kept state is one closed word (READ, BLOCKED or READING) with a date; anything else, or nothing kept, is NOT_READ.</summary>
    public static TrialSource Interpret(string sourceId, string label, JsonElement? kept)
    {
        if (kept is not { ValueKind: JsonValueKind.Object } value)
            return new TrialSource(sourceId, label, TrialSourceStates.NotRead, null);
        var state =
            value.TryGetProperty("state", out var word) && word.ValueKind == JsonValueKind.String
                ? word.GetString()
                : null;
        if (
            state
            is not (
                TrialSourceStates.Read
                or TrialSourceStates.Blocked
                or TrialSourceStates.Reading
            )
        )
            return new TrialSource(sourceId, label, TrialSourceStates.NotRead, null);
        DateTimeOffset? asOf =
            value.TryGetProperty("asOf", out var date)
            && date.ValueKind == JsonValueKind.String
            && DateTimeOffset.TryParse(
                date.GetString(),
                CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal,
                out var parsed
            )
                ? parsed
                : null;
        return new TrialSource(sourceId, label, state, asOf);
    }
}

// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4 (provenance mapping, context.read kinds, scope) and §8
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R029, WC213-R032, WC213-R033, WC213-R034
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>The same shapes the tool catalogue refuses in a tool's arguments (pack A section 7): no credential-like value leaves the platform in a context read.</summary>
public static partial class ContextCredentialScan
{
    [GeneratedRegex(
        @"(bearer\s+[a-z0-9._~+/=-]{16,}|sk-[a-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|(?:api[_-]?key|secret|token|password|vault[_-]?path)\s*[:=]\s*\S{6,}|providers/platform/\S+)",
        RegexOptions.IgnoreCase
    )]
    private static partial Regex Pattern();

    public static bool LooksLikeCredential(string? text) =>
        !string.IsNullOrEmpty(text) && Pattern().IsMatch(text);
}

/// <summary>
/// The platform's one read of what it knows about a relationship, for the skill that asks (tool context.read). It answers for
/// the relationship in the signed call only; another relationship is denied and logged. Facts keep Said and Observed side by side;
/// profile, goals, brand and approved offers come from the owner's Agent Operation items as they stand now, so what the owner
/// corrected, confirmed or hid is what is read, never the earlier proposal.
/// </summary>
public sealed class ContextReadService(
    IContextFactStore facts,
    IObservationFactSource observed,
    IAgentOperationStore items,
    ICustomerConnectionInterface connections,
    IScopeDenialLog denials,
    TimeProvider clock,
    TrialEndHire.ICarriedContextSource? carried = null
)
{
    private const string LifeOfRelationship = "relationship_life_plus_90_days";
    private static readonly IReadOnlySet<string> Visible = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        OperationVocabulary.States.Suggested,
        OperationVocabulary.States.Accepted,
        OperationVocabulary.States.CustomerAdded,
        OperationVocabulary.States.Proposed,
        OperationVocabulary.States.Draft,
        OperationVocabulary.States.Approved,
        OperationVocabulary.States.Inferred,
        OperationVocabulary.States.Confirmed,
        OperationVocabulary.States.PendingConfirmation,
        OperationVocabulary.States.Scheduled,
        OperationVocabulary.States.Published,
    };

    public async Task<ContextReadResult> ReadAsync(
        ContextScope scope,
        Guid requestedRelationshipId,
        IReadOnlyList<string> kinds,
        CancellationToken ct
    )
    {
        if (requestedRelationshipId != scope.RelationshipId)
        {
            denials.Denied(
                "context.read",
                scope.TenantId,
                scope.RelationshipId,
                requestedRelationshipId
            );
            throw new MemoryScopeDeniedException();
        }
        if (
            kinds.Count == 0
            || kinds.Distinct(StringComparer.Ordinal).Count() != kinds.Count
            || kinds.Any(kind => !ContextKinds.All.Contains(kind))
        )
            throw new ContextRequestException("kinds_invalid");
        var now = clock.GetUtcNow();
        var withheld = 0;
        var result = new Dictionary<string, IReadOnlyList<ContextEntry>>(StringComparer.Ordinal);
        IReadOnlyList<OperationItem>? current = null;
        async Task<IReadOnlyList<OperationItem>> ItemsAsync() =>
            current ??= (await items.ListAsync(scope.TenantId, scope.RelationshipId, ct))
                .Where(item => Visible.Contains(item.State))
                .ToArray();

        foreach (var kind in kinds)
        {
            IEnumerable<ContextEntry> entries = kind switch
            {
                ContextKinds.Facts => await FactEntriesAsync(scope, now, ct),
                ContextKinds.Profile => (await ItemsAsync())
                    .Where(item => item.Kind == OperationVocabulary.Kinds.ProfileLabel)
                    .Select(item => ItemEntry(kind, item)),
                ContextKinds.Goals => await GoalEntriesAsync(ItemsAsync),
                ContextKinds.Brand => (await ItemsAsync())
                    .Where(item =>
                        item.Kind == OperationVocabulary.Kinds.ProfileLabel
                        && FieldOf(item)?.Group == ProfileFieldCatalog.GroupBrand
                    )
                    .Select(item => ItemEntry(kind, item)),
                ContextKinds.ApprovedOffers => (await ItemsAsync())
                    .Where(item =>
                        item.Kind == OperationVocabulary.Kinds.ProfileLabel
                        && FieldOf(item)?.FieldId == "offering"
                        && item.State == OperationVocabulary.States.Confirmed
                    )
                    .Select(item => ItemEntry(kind, item)),
                ContextKinds.Workstreams => WorkstreamEntries(await ItemsAsync()),
                _ => await ConnectionEntriesAsync(scope, ct),
            };
            var kept = new List<ContextEntry>();
            foreach (var entry in entries)
                if (Clean(entry))
                    kept.Add(entry);
                else
                    withheld++;
            result[kind] = kept;
        }
        return new ContextReadResult(result, withheld);
    }

    private async Task<IEnumerable<ContextEntry>> FactEntriesAsync(
        ContextScope scope,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        var said = await facts.ListAsync(scope.TenantId, scope.RelationshipId, now, ct);
        // WC228-R006: whatever was said under a key before the owner retracted it is never read again, only what the owner said afterwards; the retraction marker itself is not a fact.
        var retractedAt = said.Where(fact => OwnerMemoryService.IsRetraction(fact.Value))
            .GroupBy(fact => fact.Key, StringComparer.Ordinal)
            .ToDictionary(
                group => group.Key,
                group => group.Max(fact => fact.ObservedAt),
                StringComparer.Ordinal
            );
        said = said.Where(fact =>
                !OwnerMemoryService.IsRetraction(fact.Value)
                && !fact.Key.StartsWith(Alerts.EngagementRecord.KeyPrefix, StringComparison.Ordinal)
                && !(retractedAt.TryGetValue(fact.Key, out var cutoff) && fact.ObservedAt <= cutoff)
            )
            .ToList();
        var seen = await observed.ListAsync(scope.TenantId, scope.RelationshipId, now, ct);
        var carriedFrom =
            carried is null
                ? null
                : await carried.ForHireAsync(scope.TenantId, scope.RelationshipId, ct);
        return said.Concat(seen)
            .GroupBy(fact => (fact.Key, fact.Provenance, fact.Source))
            .Select(group => group.First())
            .OrderByDescending(fact => fact.ObservedAt)
            .ThenBy(fact => fact.Key, StringComparer.Ordinal)
            .Select(fact => new ContextEntry(
                IdOf("facts", $"{fact.Provenance}|{fact.Key}|{fact.Source}"),
                ContextKinds.Facts,
                fact.Key,
                fact.Value,
                fact.Provenance,
                fact.Source,
                null,
                CarriedState(fact, carriedFrom, now),
                fact.ObservedAt,
                new ContextRetention(
                    fact.RetentionDays,
                    fact.GoogleDerived ? "google_derived" : LifeOfRelationship
                )
            ));
    }

    /// <summary>
    /// A fact copied from the trial keeps its provenance and date and is served as carried, so the professional knows it came from the trial. A told
    /// fact older than the reconfirmation period (off by default) is served as needing the owner's confirmation, and a public observation older than the
    /// freshness window as needing a new look: neither is used as current without the owner's renewed say or a new observation.
    /// </summary>
    private static string CarriedState(
        ContextFact fact,
        TrialEndHire.CarriedContext? carriedFrom,
        DateTimeOffset now
    )
    {
        if (carriedFrom is null)
            return "RECORDED";
        var carriedRef = $"{fact.Key}:{fact.Provenance}:{fact.EvidenceRef}";
        if (
            !carriedFrom.FactRefs.Contains(
                carriedRef.Length > 256 ? carriedRef[..256] : carriedRef
            )
        )
            return "RECORDED";
        if (
            fact.Provenance == ContextProvenance.Observed
            && fact.ObservedAt < now.AddDays(-carriedFrom.FreshObservedDays)
        )
            return TrialEndHire.CarriedStates.Reobserve;
        if (
            carriedFrom.ReconfirmSaidDays > 0
            && fact.Provenance == ContextProvenance.Said
            && fact.ObservedAt < now.AddDays(-carriedFrom.ReconfirmSaidDays)
        )
            return TrialEndHire.CarriedStates.Reconfirm;
        return TrialEndHire.CarriedStates.FromTrial;
    }

    /// <summary>Only an approved PLAN_NODE the owner's approval still stands on is a workstream. A change of state is a newer approved item of the same workstream: the latest is served as it is, earlier ones are labelled SUPERSEDED.</summary>
    private static IEnumerable<ContextEntry> WorkstreamEntries(
        IReadOnlyList<OperationItem> items
    ) => WorkstreamEntries(items, new ContextLinks(items));

    private static async Task<IEnumerable<ContextEntry>> GoalEntriesAsync(
        Func<Task<IReadOnlyList<OperationItem>>> itemsAsync
    )
    {
        var items = await itemsAsync();
        var links = new ContextLinks(items);
        return items
            .Where(item => item.Kind == OperationVocabulary.Kinds.Goal)
            .Select(item => ItemEntry(ContextKinds.Goals, item, links))
            .ToArray();
    }

    private static IEnumerable<ContextEntry> WorkstreamEntries(
        IReadOnlyList<OperationItem> items,
        ContextLinks links
    ) =>
        items
            .Where(item =>
                item.Kind == OperationVocabulary.Kinds.PlanNode
                && item.State == OperationVocabulary.States.Approved
                && item.IsApproved
            )
            .GroupBy(WorkstreamIdOf, StringComparer.Ordinal)
            .SelectMany(group =>
            {
                var ordered = group
                    .OrderByDescending(item => item.UpdatedAt)
                    .ThenByDescending(item => item.CreatedAt)
                    .ThenBy(item => item.ItemId)
                    .ToArray();
                return ordered.Select(
                    (item, index) =>
                        ItemEntry(ContextKinds.Workstreams, item, links) with
                        {
                            State = index == 0 ? item.State : "SUPERSEDED",
                        }
                );
            })
            .OrderBy(entry => entry.Title, StringComparer.Ordinal)
            .ThenByDescending(entry => entry.ObservedAt);

    private static string WorkstreamIdOf(OperationItem item) =>
        item.Payload.ValueKind == JsonValueKind.Object
        && item.Payload.TryGetProperty("workstreamId", out var id)
        && id.ValueKind == JsonValueKind.String
        && !string.IsNullOrWhiteSpace(id.GetString())
            ? id.GetString()!
            : item.ItemId.ToString("N");

    private async Task<IEnumerable<ContextEntry>> ConnectionEntriesAsync(
        ContextScope scope,
        CancellationToken ct
    ) =>
        (await connections.ListAsync(scope.TenantId, ct)).Select(connection => new ContextEntry(
            IdOf("connections", connection.ConnectionId.ToString("N")),
            ContextKinds.Connections,
            connection.Connector,
            JsonSerializer.SerializeToElement(
                new
                {
                    connector = connection.Connector,
                    status = connection.Status,
                    accountName = connection.AccountName,
                }
            ),
            ContextProvenance.Observed,
            "connection:" + connection.ConnectionId.ToString("N"),
            null,
            connection.Status,
            null,
            new ContextRetention(null, LifeOfRelationship)
        ));

    private static ContextEntry ItemEntry(
        string kind,
        OperationItem item,
        ContextLinks? links = null
    )
    {
        var (goalRef, workstreamRef, skill) = links?.Of(item) ?? default;
        return new ContextEntry(
            IdOf(kind, item.ItemId.ToString("N")),
            kind,
            item.Title,
            ValueOf(item, kind == ContextKinds.Goals ? workstreamRef : null),
            ProvenanceOf(item),
            item.SourceRef,
            item.Confidence,
            item.State,
            item.UpdatedAt,
            new ContextRetention(null, LifeOfRelationship),
            goalRef,
            workstreamRef,
            skill
        );
    }

    /// <summary>The owner's words are SAID; what she confirmed or corrected is OWNER; what an agent proposed is what it declared, else INFERRED. An agent item is never OBSERVED: only the platform observes.</summary>
    internal static string ProvenanceOf(OperationItem item)
    {
        if (item.Origin == OperationVocabulary.Origins.Customer)
            return ContextProvenance.Said;
        if (
            item.State == OperationVocabulary.States.Confirmed
            || item.AuthorState
                is OperationVocabulary.AuthorStates.CustomerEdited
                    or OperationVocabulary.AuthorStates.CustomerOwned
                    or OperationVocabulary.AuthorStates.ApprovedVersion
        )
            return ContextProvenance.Owner;
        return
            item.Payload.ValueKind == JsonValueKind.Object
            && item.Payload.TryGetProperty("provenance", out var declared)
            && declared.ValueKind == JsonValueKind.String
            && declared.GetString() == ContextProvenance.Said
            ? ContextProvenance.Said
            : ContextProvenance.Inferred;
    }

    private static ProfileField? FieldOf(OperationItem item) =>
        ProfileFieldCatalog.FieldOf(item.Payload);

    /// <summary>
    /// A goal's value also carries, where the owner's goal item holds them, its definition and standing: skill, unit, deadline, priority, the
    /// revision (the item's version unless the payload names one), when it was confirmed and its workstream. Each is left out when no record holds it.
    /// </summary>
    private static JsonElement ValueOf(OperationItem item, string? goalWorkstreamRef = null)
    {
        var value = new Dictionary<string, object?> { ["text"] = item.Body ?? item.Title };
        if (item.Kind == OperationVocabulary.Kinds.Goal)
            AddGoalDefinition(value, item, goalWorkstreamRef);
        if (item.Payload.ValueKind == JsonValueKind.Object)
            foreach (
                var name in new[]
                {
                    "fieldId",
                    "skillId",
                    "measure",
                    "baseline",
                    "asOf",
                    "source",
                    "direction",
                    "workstreamId",
                }
            )
                if (item.Payload.TryGetProperty(name, out var property))
                    value[name] = property.Clone();
        return JsonSerializer.SerializeToElement(value);
    }

    private static void AddGoalDefinition(
        Dictionary<string, object?> value,
        OperationItem item,
        string? workstreamRef
    )
    {
        if (ContextLinks.SkillOf(item) is { } skill)
            value["skill"] = skill;
        var standing = ContextLinks.IsStanding(item);
        // What a goal aims for and how often it is reviewed is served only once the owner stands behind it; a proposal does not expose them.
        if (item.Payload.ValueKind == JsonValueKind.Object)
            foreach (
                var name in standing
                    ? new[] { "target", "cadence", "unit", "deadline", "priority" }
                    : ["unit", "deadline", "priority"]
            )
                if (item.Payload.TryGetProperty(name, out var property))
                    value[name] = property.Clone();
        value["revision"] =
            item.Payload.ValueKind == JsonValueKind.Object
            && item.Payload.TryGetProperty("revision", out var revision)
                ? revision.Clone()
                : item.VersionNo;
        if (standing)
            value["confirmedAt"] = ContextLinks.Text(item.Payload, "confirmedAt") is { } confirmed
                ? confirmed
                : item.UpdatedAt;
        if (workstreamRef is not null)
            value["workstreamRef"] = workstreamRef;
    }

    private static bool Clean(ContextEntry entry) =>
        !ContextCredentialScan.LooksLikeCredential(entry.Title)
        && !ContextCredentialScan.LooksLikeCredential(entry.SourceRef)
        && !ContextCredentialScan.LooksLikeCredential(entry.Value.GetRawText());

    internal static string IdOf(string kind, string key) =>
        "fact_"
        + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes($"{kind}|{key}")))[..16];
}

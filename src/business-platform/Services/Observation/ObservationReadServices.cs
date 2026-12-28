// Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §1a U3b, U7 and §4 (Places in Business Platform; connected reads on the family interface)
// Implements: work-contracts/WC-212-skill-engine.md WC212-R092, WC212-R095, WC212-R107, WC212-R109
// Constitutional basis: C-023, C-041, C-062, C-063, C-091
using System.Text.Json;
using Npgsql;

namespace Waooaw.BusinessPlatform.Services.Observation;

public sealed record ObservationReadResult(
    string Status,
    string? ErrorCode,
    IReadOnlyList<ObservationFact> Facts,
    string? ObservationId
);

/// <summary>
/// A source is enabled only when its registry row has the observation kind and names the cost unit. The unit's own state (active and
/// Founder-authorised) is enforced where the read is paid for: the credit reserve resolves only an active, authorised unit.
/// </summary>
public interface IObservationSourceGate
{
    Task<bool> EnabledAsync(string providerName, string costComponent, CancellationToken ct);
}

public sealed class SqlObservationSourceGate(string connectionString) : IObservationSourceGate
{
    public async Task<bool> EnabledAsync(
        string providerName,
        string costComponent,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT EXISTS (SELECT 1 FROM business.provider_configs p WHERE p.tenant_id IS NULL AND p.provider_name=@p AND p.provider_kind='observation' "
                + "AND p.source_policy->>'costComponent'=@c)",
            connection
        );
        command.Parameters.AddWithValue("p", providerName);
        command.Parameters.AddWithValue("c", costComponent);
        return (bool)(await command.ExecuteScalarAsync(ct))!;
    }
}

public sealed record PlaceRecord(
    double? Rating,
    int? ReviewCount,
    bool? HoursPresent,
    bool? ServiceAreaPresent,
    IReadOnlyList<string> Reviews
);

/// <summary>The Places call. The key is the registry row `provider-google-places` in the vault and never reaches a caller; until the Founder enters it the client is unconfigured.</summary>
public interface IPlacesClient
{
    Task<PlaceRecord> ReadPlaceAsync(string placeId, CancellationToken ct);
}

public sealed class PlacesUnavailableException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public sealed class UnconfiguredPlacesClient : IPlacesClient
{
    public Task<PlaceRecord> ReadPlaceAsync(string placeId, CancellationToken ct) =>
        Task.FromException<PlaceRecord>(new PlacesUnavailableException("places_key_not_entered"));
}

public sealed class PlacesReadService(
    IObservationSourceGate gate,
    IPlacesClient places,
    PostgresObservationStore store
)
{
    public const string Provider = "google-places";
    public const string Unit = "observation.read.google_place";

    /// <param name="targetClass">Supplied by the platform: the owner's own place, or a place the owner named or confirmed. A caller cannot assert it.</param>
    public async Task<ObservationReadResult> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string placeId,
        string targetClass,
        int monthlyBudget,
        bool termsBlocked,
        CancellationToken ct
    )
    {
        if (!await gate.EnabledAsync(Provider, Unit, ct))
            return Refused("source_not_enabled");
        if (
            targetClass
            is not (ObservationPolicy.OwnPresence or ObservationPolicy.OwnerNamedCompetitor)
        )
            return Refused("target_forbidden");
        // The one-time terms check of a named third-party place (pack C section 6) fails closed.
        if (termsBlocked && targetClass == ObservationPolicy.OwnerNamedCompetitor)
            return Refused("terms_blocked");
        if (
            !await store.TryReserveReadAsync(
                tenantId,
                relationshipId,
                "google.place_public",
                monthlyBudget,
                ct
            )
        )
            return Refused("read_budget_reached");
        PlaceRecord place;
        try
        {
            place = await places.ReadPlaceAsync(placeId, ct);
        }
        catch (PlacesUnavailableException failure)
        {
            await store.MarkFailedAsync(
                tenantId,
                relationshipId,
                "google.place_public",
                failure.Code,
                ct
            );
            return new("source_unavailable", "source_unavailable", [], null);
        }
        var facts = new List<ObservationFact>();
        void Add(string key, object? value)
        {
            if (value is not null)
                facts.Add(
                    new(
                        key,
                        JsonSerializer.SerializeToElement(value),
                        $"places:{placeId}#{key}",
                        true,
                        ObservationPolicy.GoogleRetentionDays
                    )
                );
        }
        void AddRecord(string measure, string unit, object? value)
        {
            if (value is not null)
                Add(
                    $"record_{measure}",
                    new
                    {
                        subject = "listing",
                        measure,
                        value,
                        unit,
                        sourceKind = "google.place_public",
                    }
                );
        }
        Add("rating", place.Rating);
        Add("review_count", place.ReviewCount);
        // WC229-R013: the same two figures as structured records (subject, measure, value, unit, source kind), which is all the served observation record accepts. They are
        // additional facts under their own keys, so no reader of the plain figures changes, and the competitor's name is still never part of a fact.
        AddRecord("rating", "stars", place.Rating);
        AddRecord("review_count", "reviews", place.ReviewCount);
        Add("hours_present", place.HoursPresent);
        Add("service_area_present", place.ServiceAreaPresent);
        for (var index = 0; index < Math.Min(place.Reviews.Count, 5); index++)
            Add(
                $"review_{index + 1}",
                place.Reviews[index][..Math.Min(place.Reviews[index].Length, 200)]
            );
        var id = "obs_" + Guid.NewGuid().ToString("N")[..8];
        var hash = Convert.ToHexStringLower(
            System.Security.Cryptography.SHA256.HashData(
                System.Text.Encoding.UTF8.GetBytes(placeId)
            )
        );
        // Stored against the requesting relationship only; the competitor's name is never part of a fact.
        await store.StoreAsync(
            tenantId,
            relationshipId,
            id,
            "google.place_public",
            hash,
            "customer_profiling",
            targetClass,
            facts.Count == 0 ? "partial" : "ok",
            0m,
            24,
            facts,
            ct
        );
        return new(facts.Count == 0 ? "partial" : "ok", null, facts, id);
    }

    private static ObservationReadResult Refused(string code) => new("refused", code, [], null);
}

/// <summary>The read side of the family interface for owner-connected sources. It has no write method: a connected read writes nothing to the provider.</summary>
public interface IConnectedFamily
{
    Task<IReadOnlyList<ObservationFact>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string source,
        CancellationToken ct
    );
}

public sealed class ConnectedReadService(
    IObservationSourceGate gate,
    IConnectedFamily family,
    PostgresObservationStore store
)
{
    private static readonly Dictionary<
        string,
        (string Provider, string Unit, bool Google)
    > Sources = new()
    {
        ["google.business_profile"] = (
            "google-business-profile",
            "observation.read.google_business_profile",
            true
        ),
        ["search_console"] = ("google-search-console", "observation.read.search_console", true),
        ["analytics"] = ("google-analytics", "observation.read.analytics", true),
        ["meta.page_insights"] = (
            "meta-page-insights",
            "observation.read.meta_page_insights",
            false
        ),
    };

    public async Task<ObservationReadResult> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string source,
        int monthlyBudget,
        CancellationToken ct
    )
    {
        if (
            !Sources.TryGetValue(source, out var known)
            || !await gate.EnabledAsync(known.Provider, known.Unit, ct)
        )
            return new("refused", "source_not_enabled", [], null);
        if (!await store.TryReserveReadAsync(tenantId, relationshipId, source, monthlyBudget, ct))
            return new("refused", "read_budget_reached", [], null);
        IReadOnlyList<ObservationFact> read;
        try
        {
            read = await family.ReadAsync(tenantId, relationshipId, source, ct);
        }
        catch (Exception)
        {
            await store.MarkFailedAsync(tenantId, relationshipId, source, "source_unavailable", ct);
            return new("source_unavailable", "source_unavailable", [], null);
        }
        // Google data is tagged google_derived and kept at most 30 days; the tag is set here, never by the family.
        var facts = read.Select(f =>
                f with
                {
                    GoogleDerived = known.Google,
                    RetentionDays = ObservationPolicy.Retention(known.Google, f.RetentionDays),
                }
            )
            .ToList();
        var id = "obs_" + Guid.NewGuid().ToString("N")[..8];
        await store.StoreAsync(
            tenantId,
            relationshipId,
            id,
            source,
            Convert.ToHexStringLower(
                System.Security.Cryptography.SHA256.HashData(
                    System.Text.Encoding.UTF8.GetBytes(source)
                )
            ),
            "performance_review",
            ObservationPolicy.OwnPresence,
            facts.Count == 0 ? "partial" : "ok",
            0m,
            24,
            facts,
            ct
        );
        return new(facts.Count == 0 ? "partial" : "ok", null, facts, id);
    }
}

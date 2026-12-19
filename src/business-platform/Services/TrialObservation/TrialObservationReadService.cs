// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R067, WC220-R058)
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using System.Text.Json;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.Observation;

namespace Waooaw.BusinessPlatform.Services.TrialObservation;

public sealed class TrialObservationException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public static class TrialObservationSources
{
    public const string GoogleConnected = "google.connected";
    public const string PlacePublic = "google.place_public";
    public const string YouTubePublic = "youtube.public";

    public static readonly IReadOnlySet<string> All = new HashSet<string>(
        [GoogleConnected, PlacePublic, YouTubePublic],
        StringComparer.Ordinal
    );
}

public static class TrialObservationStatuses
{
    public const string Ok = "OK";
    public const string ConnectionAbsent = "CONNECTION_ABSENT";
    public const string SourceUnavailable = "SOURCE_UNAVAILABLE";
}

public sealed record TrialObservationCall(
    Guid TenantId,
    Guid RelationshipId,
    string Source,
    string? PlaceId,
    string? TargetClass,
    string? Channel
);

/// <summary>The closed answer of a read. Facts are small plain values; nothing Google returns is stored here, so every value is live only.</summary>
public sealed record TrialObservationResult(
    string Source,
    string Status,
    string? Code,
    DateTimeOffset RetrievedAt,
    string? Attribution,
    IReadOnlyDictionary<string, object?> Facts,
    IReadOnlyList<string> Reviews,
    IReadOnlyList<string> NotReadable
);

/// <summary>Reads a closed call from the wire. Anything outside the closed shape is refused.</summary>
public static class TrialObservationParser
{
    public const string RequestInvalid = "TRIAL_OBSERVATION_REQUEST_INVALID";

    private static readonly IReadOnlySet<string> Allowed = new HashSet<string>(
        ["schemaVersion", "tenantId", "relationshipId", "source", "target"],
        StringComparer.Ordinal
    );

    private static readonly IReadOnlySet<string> AllowedTarget = new HashSet<string>(
        ["placeId", "targetClass", "channel"],
        StringComparer.Ordinal
    );

    public static TrialObservationCall Parse(JsonElement body)
    {
        if (body.ValueKind != JsonValueKind.Object)
            throw new TrialObservationException(RequestInvalid);
        foreach (var property in body.EnumerateObject())
            if (!Allowed.Contains(property.Name))
                throw new TrialObservationException(RequestInvalid);
        if (
            Text(body, "schemaVersion") != "1.0"
            || !Guid.TryParse(Text(body, "tenantId"), out var tenantId)
            || !Guid.TryParse(Text(body, "relationshipId"), out var relationshipId)
            || tenantId == Guid.Empty
            || relationshipId == Guid.Empty
            || Text(body, "source") is not { } source
            || !TrialObservationSources.All.Contains(source)
        )
            throw new TrialObservationException(RequestInvalid);
        string? placeId = null;
        string? targetClass = null;
        string? channel = null;
        if (body.TryGetProperty("target", out var target))
        {
            if (target.ValueKind != JsonValueKind.Object)
                throw new TrialObservationException(RequestInvalid);
            foreach (var property in target.EnumerateObject())
                if (!AllowedTarget.Contains(property.Name))
                    throw new TrialObservationException(RequestInvalid);
            placeId = Text(target, "placeId");
            targetClass = Text(target, "targetClass");
            channel = Text(target, "channel");
        }
        if (
            (
                source == TrialObservationSources.PlacePublic
                && (placeId is null || placeId.Length > 300)
            )
            || (
                source == TrialObservationSources.YouTubePublic
                && (channel is null || channel.Length > 200)
            )
            || (
                targetClass is not null
                && targetClass
                    is not (ObservationPolicy.OwnPresence or ObservationPolicy.OwnerNamedCompetitor)
            )
        )
            throw new TrialObservationException(RequestInvalid);
        return new TrialObservationCall(
            tenantId,
            relationshipId,
            source,
            placeId,
            targetClass,
            channel
        );
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

/// <summary>
/// The planner's reads that run in Business Platform: the owner's own Google page through their connection, a public Google place and a public
/// video channel. Nothing is stored (WC220-R058: Google content is live only), no token or key is returned, and a missing connection is the closed
/// answer CONNECTION_ABSENT, never an error. Only what the delivered readers can really return is returned; the rest is named in NotReadable.
/// </summary>
public sealed class TrialObservationReadService(
    IGoogleProfileConnection connection,
    IGoogleBusinessReader reader,
    IPlacesClient places,
    IYouTubePublicReadService youtube,
    TimeProvider clock
)
{
    public const string Attribution = "Google";

    /// <summary>What the owner's connected page cannot yet tell us, because no delivered reader returns it; each is named, never guessed.</summary>
    public static readonly IReadOnlyList<string> UnreadableThroughConnection =
    [
        "rating",
        "review_count",
        "latest_review_at",
        "reply_rate",
        "posts_last_30_days",
        "call_clicks_30d",
        "direction_requests_30d",
    ];

    public async Task<TrialObservationResult> ReadAsync(
        TrialObservationCall call,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        return call.Source switch
        {
            TrialObservationSources.GoogleConnected => await ReadConnectedAsync(call, now, ct),
            TrialObservationSources.PlacePublic => await ReadPlaceAsync(call, now, ct),
            TrialObservationSources.YouTubePublic => await ReadYouTubeAsync(call, now, ct),
            _ => throw new TrialObservationException(TrialObservationParser.RequestInvalid),
        };
    }

    private async Task<TrialObservationResult> ReadConnectedAsync(
        TrialObservationCall call,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        var facts = await connection.GetFactsAsync(call.TenantId, ct);
        if (
            facts is null
            || facts.Status
                is CustomerConnectionStatuses.Revoked
                    or CustomerConnectionStatuses.NeedsRepair
            || facts.Health == ConnectionHealth.NeedsRepair
            || !facts.ScopeGroups.Contains(
                GoogleScopeGroups.BusinessProfile,
                StringComparer.Ordinal
            )
        )
            return Result(
                call,
                TrialObservationStatuses.ConnectionAbsent,
                null,
                now,
                null,
                new Dictionary<string, object?>(),
                []
            );
        var values = new Dictionary<string, object?>(StringComparer.Ordinal)
        {
            ["location_count"] = facts.Locations.Count,
        };
        var unread = new List<string>(UnreadableThroughConnection);
        // The Business Profile read runs only where the Founder's approval and a single confirmed location exist; a refusal is a limitation, not a failure.
        if (facts.ApiAccess == GoogleApiAccess.Approved && facts.Locations.Count == 1)
        {
            var context = new GoogleCallContext(
                call.TenantId,
                facts.ConnectionId,
                facts.Locations[0].Ref
            );
            await TryFieldAsync(
                context,
                GbpProfileFields.Hours,
                "hours_present",
                values,
                unread,
                ct
            );
            await TryFieldAsync(
                context,
                GbpProfileFields.Services,
                "services_present",
                values,
                unread,
                ct
            );
        }
        else
        {
            unread.AddRange(["hours_present", "services_present"]);
        }
        return Result(
            call,
            TrialObservationStatuses.Ok,
            null,
            now,
            Attribution,
            values,
            [],
            unread
        );
    }

    private async Task TryFieldAsync(
        GoogleCallContext context,
        string field,
        string key,
        Dictionary<string, object?> values,
        List<string> unread,
        CancellationToken ct
    )
    {
        try
        {
            var read = await reader.GetProfileFieldAsync(context, field, ct);
            // Only whether the field is filled in; the value itself is Google's content and never leaves the adapter.
            values[key] = !string.IsNullOrWhiteSpace(read.LiveValueForDisplay);
        }
        catch (GoogleClientException)
        {
            unread.Add(key);
        }
    }

    private async Task<TrialObservationResult> ReadPlaceAsync(
        TrialObservationCall call,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        try
        {
            var place = await places.ReadPlaceAsync(call.PlaceId!, ct);
            var values = new Dictionary<string, object?>(StringComparer.Ordinal);
            if (place.Rating is { } rating)
                values["rating"] = rating;
            if (place.ReviewCount is { } count)
                values["review_count"] = count;
            if (place.HoursPresent is { } hours)
                values["hours_present"] = hours;
            if (place.ServiceAreaPresent is { } area)
                values["service_area_present"] = area;
            var reviews = place
                .Reviews.Take(5)
                .Select(text => text.Length > 200 ? text[..200] : text)
                .ToList();
            return Result(
                call,
                TrialObservationStatuses.Ok,
                null,
                now,
                Attribution,
                values,
                reviews
            );
        }
        catch (PlacesUnavailableException failure)
        {
            return Result(
                call,
                TrialObservationStatuses.SourceUnavailable,
                failure.Code,
                now,
                null,
                new Dictionary<string, object?>(),
                []
            );
        }
    }

    private async Task<TrialObservationResult> ReadYouTubeAsync(
        TrialObservationCall call,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        try
        {
            var read = await youtube.ReadAsync(call.TenantId, call.Channel, ct);
            var values = new Dictionary<string, object?>(StringComparer.Ordinal)
            {
                ["latest_video_count"] = read.Posts.Count,
                ["latest_views_total"] = read.Posts.Sum(post => post.Views ?? 0),
                ["latest_comments_total"] = read.Posts.Sum(post => post.Comments ?? 0),
            };
            var dates = read
                .Posts.Where(post => post.PublishedAt is not null)
                .Select(post => post.PublishedAt!.Value)
                .ToList();
            if (dates.Count > 0)
                values["latest_video_at"] = dates.Max().UtcDateTime.ToString("yyyy-MM-dd");
            return Result(call, TrialObservationStatuses.Ok, null, now, null, values, []);
        }
        catch (ProviderConnectionException failure)
        {
            return Result(
                call,
                TrialObservationStatuses.SourceUnavailable,
                failure.Code,
                now,
                null,
                new Dictionary<string, object?>(),
                []
            );
        }
    }

    private static TrialObservationResult Result(
        TrialObservationCall call,
        string status,
        string? code,
        DateTimeOffset now,
        string? attribution,
        IReadOnlyDictionary<string, object?> facts,
        IReadOnlyList<string> reviews,
        IReadOnlyList<string>? notReadable = null
    ) => new(call.Source, status, code, now, attribution, facts, reviews, notReadable ?? []);
}

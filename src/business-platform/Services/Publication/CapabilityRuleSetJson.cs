// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §4.3 step 1, U4 (WC218-R034)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>
/// The capability rule set as data: a JSON document with the date the limits were read and an expiry. A document that is missing,
/// unreadable or incomplete is a set that has already expired, so publication raises <c>CAPABILITY_STALE</c> instead of deciding on a
/// guess. Configuration key <c>Publication:CapabilityRulesFile</c>; absent means the seed set of the build.
/// </summary>
public static class CapabilityRuleSetJson
{
    public const string FileKey = "Publication:CapabilityRulesFile";

    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web);

    /// <summary>The set used when nothing valid can be read: it expired before it began.</summary>
    public static CapabilityRuleSet Stale { get; } =
        CapabilityRuleSet.Seed with
        {
            FetchedOn = DateOnly.MinValue,
            ExpiresOn = DateOnly.MinValue,
        };

    public static CapabilityRuleSet Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json))
            return Stale;
        try
        {
            var rules = JsonSerializer.Deserialize<CapabilityRuleSet>(json, Options);
            return
                rules is { ImageContentTypes.Count: > 0 }
                && rules.FetchedOn != default
                && rules.ExpiresOn >= rules.FetchedOn
                && rules.MaxImageBytes > 0
                && rules.MaxCaptionCharacters > 0
                ? rules
                : Stale;
        }
        catch (Exception exception) when (exception is JsonException or NotSupportedException)
        {
            return Stale;
        }
    }
}

/// <summary>Reads the rule set from a file each time the file changes; a file that cannot be read gives the stale set.</summary>
public sealed class FileCapabilityRuleSource(string path) : ICapabilityRuleSource
{
    private readonly object _gate = new();
    private DateTime _readAt = DateTime.MinValue;
    private CapabilityRuleSet _current = CapabilityRuleSetJson.Stale;

    public CapabilityRuleSet Current
    {
        get
        {
            lock (_gate)
            {
                var changed = File.Exists(path)
                    ? File.GetLastWriteTimeUtc(path)
                    : DateTime.MinValue;
                if (changed != _readAt)
                {
                    _current = CapabilityRuleSetJson.Parse(Read());
                    _readAt = changed;
                }
                return _current;
            }
        }
    }

    private string? Read()
    {
        try
        {
            return File.ReadAllText(path);
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }
}

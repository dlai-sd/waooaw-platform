// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.1
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R017, WC225-R022
// Constitutional basis: C-049, C-059, C-063

using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.QualityThresholds;

/// <summary>One value the Founder may tune: its range, step, unit, basis and which way is stricter. It names no professional.</summary>
public sealed record ThresholdTunable(
    string Key,
    string Label,
    string Unit,
    decimal Initial,
    decimal Min,
    decimal Max,
    decimal Step,
    string Direction,
    string Basis,
    bool Provisional,
    bool PerLanguage
)
{
    public const string HigherIsStricter = "HIGHER_IS_STRICTER";
    public const string LowerIsStricter = "LOWER_IS_STRICTER";

    /// <summary>True when <paramref name="candidate"/> asks for less than <paramref name="reference"/> in the stricter direction.</summary>
    public bool IsLooserThan(decimal candidate, decimal reference) =>
        Direction == HigherIsStricter ? candidate < reference : candidate > reference;

    public bool Allows(decimal value) =>
        value >= Min && value <= Max && decimal.Remainder(value - Min, Step) == 0m;
}

/// <summary>A value that never changes through the screen: the reason is shown beside it.</summary>
public sealed record ThresholdFloor(string Key, string Label, string Value, string LockedReason);

/// <summary>The versioned threshold catalogue (data). Its digest binds every snapshot to the catalogue it was set under.</summary>
public sealed class QualityThresholdCatalogue
{
    public const string AllTypes = "*";
    public const string AllLanguages = "*";
    public static readonly IReadOnlyList<string> Languages = ["en", "hi", "mr"];

    private readonly Dictionary<string, ThresholdTunable> _tunables;
    private readonly Dictionary<string, ThresholdFloor> _floors;

    private QualityThresholdCatalogue(
        IReadOnlyList<ThresholdTunable> tunables,
        IReadOnlyList<ThresholdFloor> floors,
        string digest
    )
    {
        Tunables = tunables;
        Floors = floors;
        Digest = digest;
        _tunables = tunables.ToDictionary(item => item.Key, StringComparer.Ordinal);
        _floors = floors.ToDictionary(item => item.Key, StringComparer.Ordinal);
    }

    public IReadOnlyList<ThresholdTunable> Tunables { get; }

    public IReadOnlyList<ThresholdFloor> Floors { get; }

    /// <summary>Lower-case hex SHA-256 of the catalogue file bytes (the evaluation harness recomputes it from the repository file).</summary>
    public string Digest { get; }

    public ThresholdTunable? Tunable(string key) => _tunables.GetValueOrDefault(key);

    public ThresholdFloor? Floor(string key) => _floors.GetValueOrDefault(key);

    public static QualityThresholdCatalogue Load(string path) => FromBytes(File.ReadAllBytes(path));

    public static string DefaultPath =>
        Path.Combine(
            AppContext.BaseDirectory,
            "Catalog",
            "QualityThresholds",
            "quality-thresholds.v1.json"
        );

    public static QualityThresholdCatalogue FromBytes(byte[] bytes)
    {
        using var document = JsonDocument.Parse(bytes);
        var root = document.RootElement;
        var tunables = root.GetProperty("tunables")
            .EnumerateArray()
            .Select(item => new ThresholdTunable(
                item.GetProperty("id").GetString()!,
                item.GetProperty("label").GetString()!,
                item.GetProperty("unit").GetString()!,
                item.GetProperty("initial").GetDecimal(),
                item.GetProperty("min").GetDecimal(),
                item.GetProperty("max").GetDecimal(),
                item.GetProperty("step").GetDecimal(),
                item.GetProperty("direction").GetString()!,
                item.GetProperty("basis").GetString()!,
                item.GetProperty("provisional").GetBoolean(),
                item.GetProperty("perLanguage").GetBoolean()
            ))
            .ToList();
        var floors = root.GetProperty("floors")
            .EnumerateArray()
            .Select(item => new ThresholdFloor(
                item.GetProperty("id").GetString()!,
                item.GetProperty("label").GetString()!,
                item.GetProperty("value").GetString()!,
                item.GetProperty("lockedReason").GetString()!
            ))
            .ToList();
        return new QualityThresholdCatalogue(
            tunables,
            floors,
            Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant()
        );
    }

    /// <summary>The runs an ordinary scenario must pass: ceil(f x N), exact in decimal so a float never crosses a boundary.</summary>
    public static int RequiredPasses(int runs, decimal fraction) =>
        (int)Math.Ceiling(fraction * runs);

    public static string CanonicalNumber(decimal? value) =>
        value is null
            ? string.Empty
            : value.Value.ToString("0.############################", CultureInfo.InvariantCulture);
}

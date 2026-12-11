// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the runtime overlay of the Business Platform configuration, package F)
// Constitutional basis: C-023, C-059, C-063, FD-24

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;

namespace Waooaw.BusinessPlatform.Services.FounderSwitches;

/// <summary>
/// Overlays the Founder's runtime switch values onto the Business Platform configuration, above the settings values. It reloads every
/// fifteen seconds. It never fails open: a key outside the catalogue, a locked key, a value the key does not allow, or a Production-locked
/// key in Production is ignored; and when a reload fails it keeps only the off or refuse values it already held, so an ON runtime value
/// falls back to the settings value while an OFF runtime value stays off. It holds no secret: a closed key and a closed value only.
/// </summary>
public sealed class RuntimeSwitchConfigurationSource(
    Func<CancellationToken, Task<IReadOnlyList<SwitchOverride>>> loader,
    string environment,
    TimeSpan interval,
    ILogger? logger = null
) : IConfigurationSource
{
    public static readonly TimeSpan DefaultInterval = TimeSpan.FromSeconds(15);

    public IConfigurationProvider Build(IConfigurationBuilder builder) =>
        new RuntimeSwitchConfigurationProvider(loader, environment, interval, logger);
}

public sealed class RuntimeSwitchConfigurationProvider : ConfigurationProvider, IDisposable
{
    private static readonly TimeSpan FirstLoadLimit = TimeSpan.FromSeconds(5);
    private readonly Func<CancellationToken, Task<IReadOnlyList<SwitchOverride>>> _loader;
    private readonly string _environment;
    private readonly TimeSpan _interval;
    private readonly ILogger? _logger;
    private readonly SemaphoreSlim _refresh = new(1, 1);
    private IReadOnlyList<SwitchOverride> _held = [];
    private Timer? _timer;

    public RuntimeSwitchConfigurationProvider(
        Func<CancellationToken, Task<IReadOnlyList<SwitchOverride>>> loader,
        string environment,
        TimeSpan interval,
        ILogger? logger = null
    )
    {
        _loader = loader;
        _environment = environment;
        _interval = interval;
        _logger = logger;
    }

    public override void Load()
    {
        try
        {
            using var limit = new CancellationTokenSource(FirstLoadLimit);
            RefreshAsync(limit.Token).GetAwaiter().GetResult();
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            _logger?.LogWarning(
                "Runtime switch values could not be loaded; the settings values apply."
            );
        }

        if (_interval > TimeSpan.Zero && _timer is null)
            _timer = new Timer(_ => _ = TickAsync(), null, _interval, _interval);
    }

    /// <summary>One reload. A failed load keeps only the off values already held and reports the change to the configuration root.</summary>
    public async Task RefreshAsync(CancellationToken ct = default)
    {
        await _refresh.WaitAsync(ct);
        try
        {
            IReadOnlyList<SwitchOverride> next;
            try
            {
                next = await _loader(ct);
            }
            catch (Exception error) when (error is not OutOfMemoryException)
            {
                _logger?.LogWarning(
                    "Runtime switch reload failed; only off values are kept and the settings values apply to the rest."
                );
                next =
                [
                    .. _held.Where(item =>
                        FounderSwitchCatalogue.IsSafeValue(item.Key, item.Value)
                    ),
                ];
            }

            var data = Overlay(next);
            _held = next;
            if (!SameData(Data, data))
            {
                Data = data;
                OnReload();
            }
        }
        finally
        {
            _refresh.Release();
        }
    }

    private async Task TickAsync()
    {
        try
        {
            await RefreshAsync();
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            _logger?.LogWarning("Runtime switch tick failed; the last good values stay.");
        }
    }

    private Dictionary<string, string?> Overlay(IReadOnlyList<SwitchOverride> overrides)
    {
        var data = new Dictionary<string, string?>(StringComparer.OrdinalIgnoreCase);
        foreach (var item in overrides)
        {
            var definition = FounderSwitchCatalogue.Find(item.Key);
            if (
                definition is null
                || definition.Locked
                || !definition.Allows(item.Value)
                || (FounderSwitchService.IsProduction(_environment) && definition.ProdLocked)
            )
                continue;
            foreach (var key in definition.BpConfigKeys)
                data[key] = item.Value;
        }

        return data;
    }

    private static bool SameData(IDictionary<string, string?> a, IDictionary<string, string?> b) =>
        a.Count == b.Count
        && a.All(pair => b.TryGetValue(pair.Key, out var value) && value == pair.Value);

    public void Dispose()
    {
        _timer?.Dispose();
        _refresh.Dispose();
    }
}
